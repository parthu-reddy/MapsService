package areas

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"math"
	"regexp"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"

	"mapsservice.local/maps/internal/platform/httpapi"
)

const validationPolicy = "area-v1:2d-wgs84:ogc-valid:explicit-closure:ccw-shells:cw-holes:whole-covers:no-buffer:no-repair"

var coverageUUID = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)
var coverageSHA = regexp.MustCompile(`^[0-9a-f]{64}$`)

// CoverageCells bounds the product-coverage cells one validator freezes. Each
// cell is already bounded by the schema (10,000 points), so the coverage a
// validator can hold is bounded without holding any of it in memory.
const CoverageCells = 4096

// CoverageKinds are the postal release source kinds a configuration may name.
var CoverageKinds = map[string]bool{"synthetic": true, "admitted": true}

// coverageCell is a frozen product-coverage cell: its region, the SHA-256 of
// its canonical NDR EWKB, and its bounding box as PostGIS reports it (equal to
// or wider than the exact extent, so a bbox filter never misses a cell).
type coverageCell struct {
	id                     string
	hash                   []byte
	minX, minY, maxX, maxY float64
}

// Validator checks a geometry against a frozen product-coverage snapshot. The
// snapshot is the ordered cell hashes; each validation re-reads only the cells
// whose bounds meet the geometry and refuses unless they still hash the same.
// Reuse one instance per composition: its two slots bound all validation work.
type Validator struct {
	db                                 *pgxpool.Pool
	cells                              []coverageCell
	snapshot, release, coverageRelease string
	slots                              chan struct{}
}

type GeometrySummary struct {
	ShapeSHA256      string  `json:"shape_sha256"`
	CoverageSnapshot string  `json:"coverage_snapshot"`
	SourceRelease    string  `json:"source_release"`
	CoverageRelease  string  `json:"coverage_release"`
	Policy           string  `json:"policy"`
	AreaM2           float64 `json:"area_m2"`
	PerimeterM       float64 `json:"perimeter_m"`
	Parts            int     `json:"parts"`
	Holes            int     `json:"holes"`
	Vertices         int     `json:"vertices"`
}

// Validation is a read-only result, not a saved revision or permission token.
// EWKB contains full IEEE-754 coordinates in a fixed little-endian encoding;
// GeoJSON is generated from those exact doubles with Go's round-trip encoder.
type Validation struct {
	ewkb, geometry []byte
	summary        GeometrySummary
}

func (v Validation) EWKB() []byte             { return bytes.Clone(v.ewkb) }
func (v Validation) Geometry() []byte         { return bytes.Clone(v.geometry) }
func (v Validation) Summary() GeometrySummary { return v.summary }

func validationUnavailable(ctx context.Context, stage httpapi.DiagnosticStage, started time.Time, err error) error {
	httpapi.DependencyFailure(ctx, stage, started, err)
	return issue(503, "VALIDATION_UNAVAILABLE")
}

func validationTx(ctx context.Context, db *pgxpool.Pool) (pgx.Tx, error) {
	started := time.Now()
	if db == nil {
		return nil, validationUnavailable(ctx, httpapi.ValidationConfiguration, started, nil)
	}
	tx, err := db.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly})
	if err != nil {
		return nil, validationUnavailable(ctx, httpapi.ValidationBegin, started, err)
	}
	if _, err = tx.Exec(ctx, `SET LOCAL ROLE maps_spatial; SET LOCAL search_path=pg_catalog; SET LOCAL statement_timeout='750ms'; SET LOCAL lock_timeout='250ms'`); err != nil {
		rollbackValidation(tx)
		return nil, validationUnavailable(ctx, httpapi.ValidationSettings, started, err)
	}
	return tx, nil
}

func rollbackValidation(tx pgx.Tx) {
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	_ = tx.Rollback(ctx)
}

// NewCandidateValidator freezes the coverage cell identities and source context
// in one repeatable-read transaction. kind is the configured source kind and
// must equal the release's. Missing context is never an outside result.
func NewCandidateValidator(parent context.Context, db *pgxpool.Pool, release, kind string) (*Validator, error) {
	started := time.Now()
	unavailable := func(stage httpapi.DiagnosticStage, err error) (*Validator, error) {
		httpapi.DependencyFailure(parent, stage, started, err)
		return nil, issue(503, "COVERAGE_UNAVAILABLE")
	}
	if !coverageUUID.MatchString(release) || !CoverageKinds[kind] {
		return unavailable(httpapi.ValidationConfiguration, nil)
	}
	ctx, cancel := context.WithTimeout(parent, 2*time.Second)
	defer cancel()
	tx, err := validationTx(ctx, db)
	if err != nil {
		return nil, issue(503, "COVERAGE_UNAVAILABLE")
	}
	defer rollbackValidation(tx)
	var found, coverageRelease, sourceID, sourceSHA string
	err = tx.QueryRow(ctx, `SELECT r.source_kind,r.coverage_release_id::text,s.source_id,s.source_sha256 FROM spatial.postal_releases r JOIN spatial.postal_sources s ON s.release_id=r.id AND s.role='coverage' WHERE r.id=$1 AND r.country_iso='IN'`, release).Scan(&found, &coverageRelease, &sourceID, &sourceSHA)
	if err != nil || found != kind || !coverageUUID.MatchString(coverageRelease) || sourceID == "" || len(sourceID) > 256 || !coverageSHA.MatchString(sourceSHA) {
		return unavailable(httpapi.CoverageContext, err)
	}
	rows, err := tx.Query(ctx, `SELECT region_id,sha256(public.ST_AsEWKB(canonical,'NDR')),public.ST_XMin(canonical),public.ST_YMin(canonical),public.ST_XMax(canonical),public.ST_YMax(canonical) FROM spatial.postal_coverage WHERE release_id=$1 AND purpose='product_supported' ORDER BY region_id LIMIT $2`, release, CoverageCells+1)
	if err != nil {
		return unavailable(httpapi.CoverageInventory, err)
	}
	cells := make([]coverageCell, 0, 64)
	identity := []any{validationPolicy, release, coverageRelease, sourceID, sourceSHA}
	for rows.Next() {
		var c coverageCell
		if err = rows.Scan(&c.id, &c.hash, &c.minX, &c.minY, &c.maxX, &c.maxY); err != nil {
			break
		}
		if len(c.hash) != sha256.Size || !(c.minX >= -180 && c.minX <= c.maxX && c.maxX <= 180 && c.minY >= -90 && c.minY <= c.maxY && c.maxY <= 90) {
			err = fmt.Errorf("invalid coverage cell")
			break
		}
		cells = append(cells, c)
		identity = append(identity, c.id, hex.EncodeToString(c.hash))
	}
	rows.Close()
	if err == nil {
		err = rows.Err()
	}
	if err != nil || len(cells) < 1 || len(cells) > CoverageCells || ctx.Err() != nil {
		return unavailable(httpapi.CoverageInventory, err)
	}
	encoded, _ := json.Marshal(identity)
	h := sha256.Sum256(encoded)
	return &Validator{db: db, cells: cells, snapshot: "sha256:" + hex.EncodeToString(h[:]), release: release, coverageRelease: coverageRelease, slots: make(chan struct{}, 2)}, nil
}

// cellCoverage defines u(same,cov) from $2 (release), $3 (candidate region IDs)
// and $4 (their frozen hashes): same is false when a candidate cell is missing
// or no longer hashes as frozen; cov collects the candidate cells. GEOS's
// relate evaluates a collection of polygons as their union, so a geometry
// across a seam is covered without dissolving the cells first
// (TestAdmittedCoverageCoversAcrossCellSeams; a union step was seen redundant).
const cellCoverage = `f AS (SELECT * FROM unnest($3::text[],$4::bytea[]) AS f(id,h)), c AS (SELECT f.h,p.canonical FROM f LEFT JOIN spatial.postal_coverage p ON p.release_id=$2 AND p.purpose='product_supported' AND p.region_id=f.id), u AS (SELECT coalesce(bool_and(canonical IS NOT NULL AND sha256(public.ST_AsEWKB(canonical,'NDR'))=h),true) same,public.ST_Collect(canonical) cov FROM c)`

// candidates returns the frozen cells whose bounds meet the box, inclusively.
// A cell that intersects the geometry always meets its bounding box.
func (v *Validator) candidates(minX, minY, maxX, maxY float64) (ids []string, hashes [][]byte) {
	ids, hashes = []string{}, [][]byte{}
	for _, c := range v.cells {
		if c.minX <= maxX && minX <= c.maxX && c.minY <= maxY && minY <= c.maxY {
			ids, hashes = append(ids, c.id), append(hashes, c.hash)
		}
	}
	return ids, hashes
}

// Validate validates the whole canonical geometry. It never clips, repairs,
// simplifies, snaps, fills holes, merges parts or writes a database record.
func (v *Validator) Validate(parent context.Context, d Document) (Validation, error) {
	started := time.Now()
	if parent.Err() != nil {
		return Validation{}, validationUnavailable(parent, httpapi.ValidationContext, started, parent.Err())
	}
	valid, err := Decode(bytes.NewReader(d.raw))
	if err != nil {
		return Validation{}, err
	}
	input, err := preflight(valid)
	if err != nil {
		return Validation{}, err
	}
	if v == nil || v.db == nil || len(v.cells) == 0 || v.slots == nil {
		return Validation{}, validationUnavailable(parent, httpapi.ValidationConfiguration, started, nil)
	}
	if parent.Err() != nil {
		return Validation{}, validationUnavailable(parent, httpapi.ValidationContext, started, parent.Err())
	}
	select {
	case v.slots <- struct{}{}:
		defer func() { <-v.slots }()
	default:
		return Validation{}, issue(429, "VALIDATION_BUSY")
	}
	ctx, cancel := context.WithTimeout(parent, 2*time.Second)
	defer cancel()
	tx, err := validationTx(ctx, v.db)
	if err != nil {
		return Validation{}, err
	}
	defer rollbackValidation(tx)
	var isValid bool
	var reason string
	var location []byte
	err = tx.QueryRow(ctx, `WITH g AS (SELECT public.ST_SetSRID(public.ST_GeomFromGeoJSON($1::text),4326) g), d AS (SELECT public.ST_IsValidDetail(g,0) d FROM g) SELECT (d).valid,coalesce((d).reason,''),public.ST_AsGeoJSON((d).location,17,0)::bytea FROM d`, string(input.raw)).Scan(&isValid, &reason, &location)
	if err != nil || ctx.Err() != nil {
		return Validation{}, validationUnavailable(ctx, httpapi.GeometryTopology, started, err)
	}
	if !isValid {
		e := &GeometryIssue{Status: 422, Code: "INVALID_GEOMETRY", Field: "geometry", Reason: reason}
		var point struct {
			Coordinates []float64 `json:"coordinates"`
		}
		if json.Unmarshal(location, &point) == nil && len(point.Coordinates) == 2 {
			e.Location = &[2]float64{point.Coordinates[0], point.Coordinates[1]}
		}
		return Validation{}, e
	}
	var cellsSame, covered bool
	var ewkb []byte
	var area, perimeter float64
	ids, hashes := v.candidates(input.minX, input.minY, input.maxX, input.maxY)
	// Only the frozen cells whose bounds meet the geometry are read, by primary
	// key; each must still hash as frozen, or the snapshot is unavailable.
	err = tx.QueryRow(ctx, `WITH g AS (SELECT public.ST_ForcePolygonCCW(public.ST_SetSRID(public.ST_GeomFromGeoJSON($1::text),4326)) g), `+cellCoverage+` SELECT u.same,coalesce(public.ST_Covers(u.cov,g.g),false),public.ST_AsEWKB(g.g,'NDR'),public.ST_Area(g.g::public.geography,true),public.ST_Perimeter(g.g::public.geography,true) FROM g,u`, string(input.raw), v.release, ids, hashes).Scan(&cellsSame, &covered, &ewkb, &area, &perimeter)
	if err != nil || ctx.Err() != nil || !finitePositive(area) || !finitePositive(perimeter) {
		return Validation{}, validationUnavailable(ctx, httpapi.GeometryMeasurement, started, err)
	}
	if !cellsSame {
		httpapi.DependencyFailure(ctx, httpapi.CoverageUnion, started, nil)
		return Validation{}, issue(503, "COVERAGE_UNAVAILABLE")
	}
	if !covered {
		return Validation{}, geometryIssue(422, "OUT_OF_COVERAGE", "geometry", "Entire geometry must be covered by the selected product-coverage snapshot; no clipping was applied")
	}
	geometry, err := geometryFromEWKB(ewkb)
	if err != nil {
		return Validation{}, validationUnavailable(ctx, httpapi.GeometryEncoding, started, err)
	}
	// Independently assert exported positions reconstitute identical EWKB; no
	// decimal rounding in an exporter may change the authoritative shape.
	var same bool
	err = tx.QueryRow(ctx, `SELECT public.ST_AsEWKB(public.ST_SetSRID(public.ST_GeomFromGeoJSON($1::text),4326),'NDR')=$2::bytea`, string(geometry), ewkb).Scan(&same)
	if err != nil || !same || ctx.Err() != nil {
		return Validation{}, validationUnavailable(ctx, httpapi.GeometryRoundTrip, started, err)
	}
	h := sha256.Sum256(ewkb)
	return Validation{ewkb: bytes.Clone(ewkb), geometry: geometry, summary: GeometrySummary{ShapeSHA256: "sha256:" + hex.EncodeToString(h[:]), CoverageSnapshot: v.snapshot, SourceRelease: v.release, CoverageRelease: v.coverageRelease, Policy: validationPolicy, AreaM2: area, PerimeterM: perimeter, Parts: input.parts, Holes: input.holes, Vertices: input.vertices}}, nil
}

func finitePositive(f float64) bool { return f > 0 && !math.IsNaN(f) && !math.IsInf(f, 0) }

// Decode only bounded, 2D little-endian polygonal EWKB returned by our SQL.
// JSON numeric output uses encoding/json's shortest round-trip float encoding.
func geometryFromEWKB(raw []byte) ([]byte, error) {
	r := bytes.NewReader(raw)
	bad := fmt.Errorf("unexpected canonical EWKB")
	read32 := func() (uint32, error) { var n uint32; e := binary.Read(r, binary.LittleEndian, &n); return n, e }
	header := func(want uint32, root bool) error {
		order, e := r.ReadByte()
		if e != nil || order != 1 {
			return bad
		}
		typ, e := read32()
		if e != nil || typ & ^uint32(0x20000000) != want {
			return bad
		}
		if typ&0x20000000 != 0 {
			srid, e := read32()
			if e != nil || srid != 4326 {
				return bad
			}
		} else if root {
			return bad
		}
		return nil
	}
	if len(raw) < 9 {
		return nil, bad
	}
	typ := binary.LittleEndian.Uint32(raw[1:5]) & ^uint32(0x20000000)
	if typ != 3 && typ != 6 {
		return nil, bad
	}
	if e := header(typ, true); e != nil {
		return nil, e
	}
	parts := uint32(1)
	if typ == 6 {
		var e error
		parts, e = read32()
		if e != nil || parts == 0 || parts > GeometryParts {
			return nil, bad
		}
	}
	polygons := make([][][][2]float64, 0, parts)
	vertices, holes := 0, 0
	for p := uint32(0); p < parts; p++ {
		if typ == 6 {
			if e := header(3, false); e != nil {
				return nil, e
			}
		}
		rings, e := read32()
		if e != nil || rings == 0 || rings > GeometryHoles+1 {
			return nil, bad
		}
		holes += int(rings) - 1
		if holes > GeometryHoles {
			return nil, bad
		}
		polygon := make([][][2]float64, 0, rings)
		for ring := uint32(0); ring < rings; ring++ {
			n, e := read32()
			if e != nil || n < 4 || n > GeometryVertices {
				return nil, bad
			}
			vertices += int(n)
			if vertices > GeometryVertices {
				return nil, bad
			}
			points := make([][2]float64, n)
			for i := range points {
				for axis := range points[i] {
					var bits uint64
					if e = binary.Read(r, binary.LittleEndian, &bits); e != nil {
						return nil, e
					}
					f := math.Float64frombits(bits)
					if math.IsNaN(f) || math.IsInf(f, 0) || axis == 0 && math.Abs(f) > 180 || axis == 1 && math.Abs(f) > 90 {
						return nil, bad
					}
					points[i][axis] = f
				}
			}
			if points[0] != points[len(points)-1] {
				return nil, bad
			}
			polygon = append(polygon, points)
		}
		polygons = append(polygons, polygon)
	}
	if _, e := r.ReadByte(); e != io.EOF {
		return nil, bad
	}
	if typ == 3 {
		return json.Marshal(struct {
			Type        string         `json:"type"`
			Coordinates [][][2]float64 `json:"coordinates"`
		}{"Polygon", polygons[0]})
	}
	return json.Marshal(struct {
		Type        string           `json:"type"`
		Coordinates [][][][2]float64 `json:"coordinates"`
	}{"MultiPolygon", polygons})
}

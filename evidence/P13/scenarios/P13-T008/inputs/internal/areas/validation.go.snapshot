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

// Validator is an unmounted engineering composition with a frozen synthetic
// product-coverage snapshot. It neither reads active pointers nor admits data.
// Reuse one instance per composition: its two slots bound all validation work.
type Validator struct {
	db                                 *pgxpool.Pool
	coverage                           []byte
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

// NewCandidateValidator freezes canonical coverage and its source context in
// one repeatable-read transaction. Missing context is never an outside result.
func NewCandidateValidator(parent context.Context, db *pgxpool.Pool, release string) (*Validator, error) {
	started := time.Now()
	unavailable := func(stage httpapi.DiagnosticStage, err error) (*Validator, error) {
		httpapi.DependencyFailure(parent, stage, started, err)
		return nil, issue(503, "COVERAGE_UNAVAILABLE")
	}
	if !coverageUUID.MatchString(release) {
		return unavailable(httpapi.ValidationConfiguration, nil)
	}
	ctx, cancel := context.WithTimeout(parent, 2*time.Second)
	defer cancel()
	tx, err := validationTx(ctx, db)
	if err != nil {
		return nil, issue(503, "COVERAGE_UNAVAILABLE")
	}
	defer rollbackValidation(tx)
	var kind, coverageRelease, sourceID, sourceSHA string
	err = tx.QueryRow(ctx, `SELECT r.source_kind,r.coverage_release_id::text,s.source_id,s.source_sha256 FROM spatial.postal_releases r JOIN spatial.postal_sources s ON s.release_id=r.id AND s.role='coverage' WHERE r.id=$1 AND r.country_iso='IN'`, release).Scan(&kind, &coverageRelease, &sourceID, &sourceSHA)
	if err != nil || kind != "synthetic" || !coverageUUID.MatchString(coverageRelease) || sourceID == "" || len(sourceID) > 256 || !coverageSHA.MatchString(sourceSHA) {
		return unavailable(httpapi.CoverageContext, err)
	}
	var regions, points int
	err = tx.QueryRow(ctx, `SELECT count(*),coalesce(sum(public.ST_NPoints(canonical)),0) FROM spatial.postal_coverage WHERE release_id=$1 AND purpose='product_supported'`, release).Scan(&regions, &points)
	if err != nil || regions < 1 || regions > 64 || points < 4 || points > 10000 {
		return unavailable(httpapi.CoverageInventory, err)
	}
	var coverage []byte
	var valid bool
	err = tx.QueryRow(ctx, `WITH c AS (SELECT public.ST_UnaryUnion(public.ST_Collect(canonical ORDER BY region_id)) g FROM spatial.postal_coverage WHERE release_id=$1 AND purpose='product_supported') SELECT coalesce(public.ST_IsValid(g) AND NOT public.ST_IsEmpty(g) AND public.ST_XMin(g)>=-180 AND public.ST_XMax(g)<=180 AND public.ST_YMin(g)>=-90 AND public.ST_YMax(g)<=90,false),public.ST_AsEWKB(g,'NDR') FROM c`, release).Scan(&valid, &coverage)
	if err != nil || !valid || len(coverage) == 0 || len(coverage) > 1<<20 || ctx.Err() != nil {
		return unavailable(httpapi.CoverageUnion, err)
	}
	identity, _ := json.Marshal([]any{validationPolicy, release, coverageRelease, sourceID, sourceSHA, coverage})
	h := sha256.Sum256(identity)
	return &Validator{db: db, coverage: bytes.Clone(coverage), snapshot: "sha256:" + hex.EncodeToString(h[:]), release: release, coverageRelease: coverageRelease, slots: make(chan struct{}, 2)}, nil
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
	if v == nil || v.db == nil || len(v.coverage) == 0 || v.slots == nil {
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
	var covered bool
	var ewkb []byte
	var area, perimeter float64
	err = tx.QueryRow(ctx, `WITH g AS (SELECT public.ST_ForcePolygonCCW(public.ST_SetSRID(public.ST_GeomFromGeoJSON($2::text),4326)) g), c AS (SELECT public.ST_GeomFromEWKB($1) c) SELECT public.ST_Covers(c,g),public.ST_AsEWKB(g,'NDR'),public.ST_Area(g::public.geography,true),public.ST_Perimeter(g::public.geography,true) FROM g,c`, v.coverage, string(input.raw)).Scan(&covered, &ewkb, &area, &perimeter)
	if err != nil || ctx.Err() != nil || !finitePositive(area) || !finitePositive(perimeter) {
		return Validation{}, validationUnavailable(ctx, httpapi.GeometryMeasurement, started, err)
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

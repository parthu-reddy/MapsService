// Package quality produces bounded, immutable review evidence. It never stages,
// publishes, replaces source geometry or grants production admission.
package quality

import (
	"context"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"math"
	"regexp"
	"sort"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

const FeatureLimit = 32 // At most 496 pair diagnostics, not a national QA budget.
const ReportLimit = 8 << 20
const Algorithm = "quality-v1/postgis-makevalid-linework/wgs84-spheroid/planar-closest-gap/display-grid-0.0001deg"

var Strata = []string{"metro", "peri_urban", "rural", "mountain", "international_border", "coastal", "island"}
var identifier = regexp.MustCompile(`^[a-zA-Z0-9][a-zA-Z0-9_-]{0,79}$`)
var pin = regexp.MustCompile(`^[0-9]{6}$`)

type Shape struct {
	Type      string   `json:"type"`
	Valid     bool     `json:"valid"`
	Empty     bool     `json:"empty"`
	Reason    string   `json:"reason"`
	Parts     int      `json:"parts"`
	Holes     int      `json:"holes"`
	Vertices  int      `json:"vertices"`
	EWKB      string   `json:"ewkb_hex"`
	SHA256    string   `json:"ewkb_sha256"`
	Area      *float64 `json:"area_m2"`
	Perimeter *float64 `json:"perimeter_m"`
}

func (s Shape) Polygon() bool {
	return s.Valid && !s.Empty && (s.Type == "POLYGON" || s.Type == "MULTIPOLYGON")
}

type Display struct {
	Algorithm   string  `json:"algorithm"`
	GridDegrees float64 `json:"grid_degrees"`
	InputSHA256 string  `json:"input_canonical_sha256"`
	Shape       Shape   `json:"shape"`
}
type Feature struct {
	ID                string   `json:"source_feature_id"`
	PIN               string   `json:"postal_code"`
	State             string   `json:"state_id"`
	Stratum           string   `json:"review_stratum"`
	Ordinal           int      `json:"ordinal"`
	OriginalGeometry  string   `json:"source_geometry_json"`
	Properties        string   `json:"source_properties_json"`
	SourceGeometrySHA string   `json:"source_geometry_sha256"`
	Canonical         Shape    `json:"canonical"`
	Display           *Display `json:"display,omitempty"`
	Quarantined       bool     `json:"quarantined"`
	Findings          []string `json:"findings"`
	Repair            *Shape   `json:"repair_preview,omitempty"`
	StructureChanged  bool     `json:"repair_structure_changed"`
	RepairReviewable  bool     `json:"repair_reviewable"`
	// An invalid original has no meaningful area or topology delta. A preview's
	// absolute metrics and structure are shown; the null delta is deliberate.
	AreaDelta *float64 `json:"repair_area_delta_m2"`
}
type Finding struct {
	Code      string `json:"code"`
	FeatureID string `json:"source_feature_id"`
	Before    string `json:"before,omitempty"`
	After     string `json:"after,omitempty"`
}
type Pair struct {
	A              string  `json:"a"`
	B              string  `json:"b"`
	Kind           string  `json:"kind"`
	SharedMetres   float64 `json:"shared_m"`
	DistanceMetres float64 `json:"diagnostic_separation_m"`
}
type Drift struct {
	BaselineSHA256    string    `json:"baseline_report_sha256"`
	BaselineRelease   string    `json:"baseline_release_id"`
	CodeCountBefore   int       `json:"code_count_before"`
	CodeCountAfter    int       `json:"code_count_after"`
	CodeDeltaFraction float64   `json:"code_delta_fraction"`
	Threshold         float64   `json:"code_delta_review_threshold"`
	Findings          []Finding `json:"findings"`
}
type Report struct {
	SchemaVersion      int                `json:"schema_version"`
	Algorithm          string             `json:"algorithm"`
	Release            string             `json:"candidate_release_id"`
	CreatedAt          string             `json:"created_at_utc"`
	Source             ingestion.Manifest `json:"source"`
	ManifestSHA        string             `json:"manifest_sha256"`
	Engine             string             `json:"engine_version"`
	Features           []Feature          `json:"features"`
	Strata             map[string]int     `json:"strata_counts"`
	MissingStrata      []string           `json:"missing_strata"`
	Pairs              []Pair             `json:"pair_diagnostics"`
	Drift              *Drift             `json:"drift,omitempty"`
	ReviewRequired     bool               `json:"review_required"`
	ProductionAdmitted bool               `json:"production_admitted"`
}

// Inspect reuses W01's acquired-object/coordinate bounds before this function.
// SQL is read-only even if the supplied login has broader capabilities.
func Inspect(ctx context.Context, conn *pgx.Conn, release string, object *ingestion.Object, baseline *Report, baselineSHA string) (*Report, error) {
	if !ingestion.ReleaseID.MatchString(release) {
		return nil, problem(400, "INVALID_RELEASE", "release_id")
	}
	if len(object.Features) > FeatureLimit {
		return nil, problem(422, "TOO_COMPLEX", "quality.features")
	}
	r := &Report{SchemaVersion: 1, Algorithm: Algorithm, Release: release, CreatedAt: time.Now().UTC().Format(time.RFC3339Nano), Source: object.Manifest, ManifestSHA: object.ManifestSHA, Features: []Feature{}, Strata: map[string]int{}, MissingStrata: []string{}, Pairs: []Pair{}, ReviewRequired: true}
	for _, s := range Strata {
		r.Strata[s] = 0
	}
	tx, err := conn.BeginTx(ctx, pgx.TxOptions{AccessMode: pgx.ReadOnly})
	if err != nil {
		return nil, problem(503, "QUALITY_UNAVAILABLE", "database")
	}
	defer func() {
		c, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = tx.Rollback(c)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL statement_timeout='5s'; SET LOCAL lock_timeout='1s'; SET LOCAL idle_in_transaction_session_timeout='15s'; SET LOCAL search_path=pg_catalog; SET LOCAL ROLE maps_ingest`); err != nil {
		return nil, problem(503, "QUALITY_UNAVAILABLE", "database")
	}
	if err = tx.QueryRow(ctx, `SELECT public.PostGIS_Full_Version()`).Scan(&r.Engine); err != nil {
		return nil, problem(503, "QUALITY_UNAVAILABLE", "engine")
	}
	seen := map[string]bool{}
	for i, src := range object.Features {
		var props struct {
			ID      string `json:"source_feature_id"`
			PIN     string `json:"postal_code"`
			State   string `json:"state_id"`
			Stratum string `json:"review_stratum"`
		}
		var geom struct {
			Type string `json:"type"`
		}
		_ = json.Unmarshal(src.Geometry, &geom)
		if json.Unmarshal(src.Properties, &props) != nil || !identifier.MatchString(props.ID) {
			return nil, problem(422, "QUALITY_ID_REQUIRED", fmt.Sprintf("features[%d]", i))
		}
		if seen[props.ID] {
			return nil, problem(409, "DUPLICATE_SOURCE_ID", fmt.Sprintf("features[%d]", i))
		}
		seen[props.ID] = true
		if geom.Type != "Polygon" && geom.Type != "MultiPolygon" {
			return nil, problem(422, "QUALITY_POLYGON_REQUIRED", fmt.Sprintf("features[%d]", i))
		}
		f := Feature{ID: props.ID, PIN: props.PIN, State: props.State, Stratum: props.Stratum, Ordinal: i, OriginalGeometry: string(src.Geometry), Properties: string(src.Properties), SourceGeometrySHA: digest.Hex(src.Geometry), Findings: []string{}}
		if !pin.MatchString(f.PIN) {
			f.Findings = append(f.Findings, "POSTAL_CODE_INVALID")
		}
		if !identifier.MatchString(f.State) {
			f.Findings = append(f.Findings, "STATE_UNKNOWN")
		}
		if _, ok := r.Strata[f.Stratum]; ok {
			r.Strata[f.Stratum]++
		} else {
			f.Findings = append(f.Findings, "STRATUM_UNKNOWN")
		}
		var ewkb string
		if err = tx.QueryRow(ctx, `SELECT encode(public.ST_AsEWKB(public.ST_Transform(public.ST_SetSRID(public.ST_GeomFromGeoJSON($1::text),$2),4326)),'hex')`, string(src.Geometry), object.SRID).Scan(&ewkb); err != nil {
			return nil, problem(422, "INVALID_GEOMETRY", fmt.Sprintf("features[%d]", i))
		}
		f.Canonical, err = snapshot(ctx, tx, ewkb)
		if err != nil {
			return nil, err
		}
		f.Quarantined = !f.Canonical.Polygon()
		if f.Quarantined {
			f.Findings = append(f.Findings, "INVALID_GEOMETRY_QUARANTINED")
			var repaired string
			if err = tx.QueryRow(ctx, `SELECT encode(public.ST_AsEWKB(public.ST_MakeValid(public.ST_GeomFromEWKB(decode($1,'hex')),'method=linework')),'hex')`, ewkb).Scan(&repaired); err != nil {
				return nil, problem(422, "REPAIR_PREVIEW_FAILED", f.ID)
			}
			s, e := snapshot(ctx, tx, repaired)
			if e != nil {
				return nil, e
			}
			f.Repair = &s
			f.RepairReviewable = s.Polygon()
			f.StructureChanged = s.Type != f.Canonical.Type || s.Parts != f.Canonical.Parts || s.Holes != f.Canonical.Holes || s.Vertices != f.Canonical.Vertices
		} else {
			var display string
			if err = tx.QueryRow(ctx, `SELECT encode(public.ST_AsEWKB(public.ST_ReducePrecision(public.ST_SimplifyPreserveTopology(public.ST_GeomFromEWKB(decode($1,'hex')),0.0001),0.0001)),'hex')`, ewkb).Scan(&display); err != nil {
				return nil, problem(422, "DISPLAY_FAILED", f.ID)
			}
			s, e := snapshot(ctx, tx, display)
			if e != nil {
				return nil, e
			}
			f.Display = &Display{Algorithm: "display-only/simplify-preserve-topology+reduce-precision", GridDegrees: 0.0001, InputSHA256: f.Canonical.SHA256, Shape: s}
			if f.Canonical.Area == nil {
				f.Findings = append(f.Findings, "METRIC_EXTENT_REVIEW")
			}
		}
		r.Features = append(r.Features, f)
	}
	for _, s := range Strata {
		if r.Strata[s] == 0 {
			r.MissingStrata = append(r.MissingStrata, s)
		}
	}
	for i, a := range r.Features {
		if a.Quarantined {
			continue
		}
		for _, b := range r.Features[i+1:] {
			if b.Quarantined {
				continue
			}
			p, e := pair(ctx, tx, a, b)
			if e != nil {
				return nil, e
			}
			if p.Kind != "" {
				r.Pairs = append(r.Pairs, p)
			}
		}
	}
	if baseline != nil {
		r.Drift = Compare(baseline, r, baselineSHA)
	}
	if err = tx.Commit(ctx); err != nil {
		return nil, problem(503, "QUALITY_UNAVAILABLE", "database")
	}
	return r, nil
}
func problem(status int, code, field string) error {
	return &ingestion.Issue{Status: status, Code: code, Field: field}
}

func snapshot(ctx context.Context, tx pgx.Tx, ewkb string) (Shape, error) {
	s := Shape{EWKB: ewkb}
	raw, e := hex.DecodeString(ewkb)
	if e != nil {
		return s, problem(422, "INVALID_GEOMETRY", "ewkb")
	}
	s.SHA256 = digest.Hex(raw)
	const query = `WITH g AS (SELECT public.ST_GeomFromEWKB(decode($1,'hex')) g), v AS (SELECT g, public.ST_IsValid(g) valid FROM g)
 SELECT public.GeometryType(g),valid,public.ST_IsEmpty(g),public.ST_IsValidReason(g),public.ST_NumGeometries(g),public.ST_NPoints(g),
 COALESCE((SELECT sum(public.ST_NumInteriorRings(d.geom)) FROM public.ST_Dump(public.ST_CollectionExtract(g,3)) d),0)::int,
 CASE WHEN valid AND NOT public.ST_IsEmpty(g) AND public.GeometryType(g) IN ('POLYGON','MULTIPOLYGON') AND public.ST_XMax(public.Box3D(g))-public.ST_XMin(public.Box3D(g))<180 AND public.ST_YMax(public.Box3D(g))-public.ST_YMin(public.Box3D(g))<90 THEN public.ST_Area(g::public.geography,true) END,
 CASE WHEN valid AND NOT public.ST_IsEmpty(g) AND public.GeometryType(g) IN ('POLYGON','MULTIPOLYGON') AND public.ST_XMax(public.Box3D(g))-public.ST_XMin(public.Box3D(g))<180 AND public.ST_YMax(public.Box3D(g))-public.ST_YMin(public.Box3D(g))<90 THEN public.ST_Perimeter(g::public.geography,true) END FROM v`
	if e = tx.QueryRow(ctx, query, ewkb).Scan(&s.Type, &s.Valid, &s.Empty, &s.Reason, &s.Parts, &s.Vertices, &s.Holes, &s.Area, &s.Perimeter); e != nil {
		return s, problem(422, "QUALITY_GEOMETRY_FAILED", "geometry")
	}
	return s, nil
}
func pair(ctx context.Context, tx pgx.Tx, a, b Feature) (Pair, error) {
	p := Pair{A: a.ID, B: b.ID}
	const q = `WITH g AS (SELECT public.ST_GeomFromEWKB(decode($1,'hex')) a,public.ST_GeomFromEWKB(decode($2,'hex')) b),
 v AS (SELECT *, public.ST_Intersects(a,b) intersects FROM g)
 SELECT CASE WHEN public.ST_Equals(a,b) THEN 'duplicate_area' WHEN public.ST_Relate(a,b,'T********') THEN 'interior_overlap' WHEN intersects THEN 'boundary_contact' WHEN public.ST_DWithin(a::public.geography,b::public.geography,1) THEN 'proximity_only' ELSE '' END,
 CASE WHEN intersects THEN public.ST_Length(public.ST_CollectionExtract(public.ST_Intersection(public.ST_Boundary(a),public.ST_Boundary(b)),2)::public.geography,true) ELSE 0 END,
 CASE WHEN NOT intersects AND public.ST_DWithin(a::public.geography,b::public.geography,1) THEN public.ST_Length(public.ST_ShortestLine(a,b)::public.geography,true) ELSE 0 END FROM v`
	if e := tx.QueryRow(ctx, q, a.Canonical.EWKB, b.Canonical.EWKB).Scan(&p.Kind, &p.SharedMetres, &p.DistanceMetres); e != nil {
		return p, problem(422, "PAIR_DIAGNOSTIC_FAILED", "pairs")
	}
	return p, nil
}

func Compare(before, after *Report, sha string) *Drift {
	d := &Drift{BaselineSHA256: sha, BaselineRelease: before.Release, Threshold: 0.1, Findings: []Finding{}}
	old := map[string]Feature{}
	pinsBefore := map[string]bool{}
	pinsAfter := map[string]bool{}
	for _, f := range before.Features {
		old[f.ID] = f
		if pin.MatchString(f.PIN) {
			pinsBefore[f.PIN] = true
		}
	}
	for _, f := range after.Features {
		if pin.MatchString(f.PIN) {
			pinsAfter[f.PIN] = true
		}
		p, ok := old[f.ID]
		if !ok {
			d.Findings = append(d.Findings, Finding{"FEATURE_ADDED", f.ID, "", f.Stratum})
			continue
		}
		delete(old, f.ID)
		if p.State != f.State {
			d.Findings = append(d.Findings, Finding{"STATE_CHANGED", f.ID, p.State, f.State})
		}
		if p.PIN != f.PIN {
			d.Findings = append(d.Findings, Finding{"POSTAL_CODE_CHANGED", f.ID, p.PIN, f.PIN})
		}
		if p.Stratum != f.Stratum {
			d.Findings = append(d.Findings, Finding{"STRATUM_CHANGED", f.ID, p.Stratum, f.Stratum})
		}
		if p.Canonical.SHA256 != f.Canonical.SHA256 {
			d.Findings = append(d.Findings, Finding{"GEOMETRY_CHANGED", f.ID, p.Canonical.SHA256, f.Canonical.SHA256})
		}
	}
	ids := []string{}
	for id := range old {
		ids = append(ids, id)
	}
	sort.Strings(ids)
	for _, id := range ids {
		d.Findings = append(d.Findings, Finding{"FEATURE_REMOVED", id, old[id].Stratum, ""})
	}
	for _, s := range Strata {
		if before.Strata[s] > 0 && after.Strata[s] == 0 {
			d.Findings = append(d.Findings, Finding{"STRATUM_LOST", s, fmt.Sprint(before.Strata[s]), "0"})
		}
	}
	d.CodeCountBefore = len(pinsBefore)
	d.CodeCountAfter = len(pinsAfter)
	d.CodeDeltaFraction = math.Abs(float64(d.CodeCountAfter-d.CodeCountBefore)) / math.Max(1, float64(d.CodeCountBefore))
	if d.CodeDeltaFraction > d.Threshold {
		d.Findings = append(d.Findings, Finding{"CODE_COUNT_DRIFT", "all", fmt.Sprint(d.CodeCountBefore), fmt.Sprint(d.CodeCountAfter)})
	}
	return d
}

package ingestion

import (
	"bytes"
	"context"
	"encoding/json"
	"os"
	"sort"
	"strconv"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/digest"
)

// Postal is a bounded inactive domain candidate, never a serving release.
type Postal struct {
	Directory            []Office
	DirectoryRaw         []json.RawMessage
	Boundaries, Coverage *Object
	Manifests            map[string]json.RawMessage
	DirectoryManifest    Manifest
}
type Office struct {
	SourceOfficeID string          `json:"source_office_id"`
	PostalCode     string          `json:"postal_code"`
	Name           string          `json:"name"`
	Status         string          `json:"status"`
	Coordinates    json.RawMessage `json:"coordinates"`
}
type postalProperties struct {
	SourceFeatureID string `json:"source_feature_id"`
	Country         string `json:"country_iso"`
	PostalCode      string `json:"postal_code"`
	RegionID        string `json:"region_id"`
	Purpose         string `json:"purpose"`
}

func validPIN(s string) bool {
	if len(s) != 6 {
		return false
	}
	for _, c := range s {
		if c < '0' || c > '9' {
			return false
		}
	}
	return true
}
func validStatus(s string) bool {
	return s == "active" || s == "retired" || s == "special" || s == "unknown"
}

// ValidatePostal reuses W01 hash-before-parser and CRS rules. The directory is
// an explicit adapter format; it does not guess columns in an actual CSV.
func ValidatePostal(ctx context.Context, root *os.Root, manifests map[string]json.RawMessage) (*Postal, error) {
	observed := &Observation{Stages: []string{}}
	m, raw, err := acquired(ctx, root, manifests["directory"], observed)
	if err != nil {
		return nil, err
	}
	if m.CRS != "EPSG:4326" {
		return nil, issue(422, "CRS_UNRESOLVED", "directory.crs_declared")
	}
	if err = strict(raw); err != nil {
		return nil, err
	}
	var directory struct {
		SchemaVersion int      `json:"schema_version"`
		Country       string   `json:"country_iso"`
		Offices       []Office `json:"offices"`
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.DisallowUnknownFields()
	if decoder.Decode(&directory) != nil || directory.SchemaVersion != 1 || directory.Country != "IN" || len(directory.Offices) == 0 {
		return nil, issue(400, "INVALID_DIRECTORY", "directory")
	}
	if len(directory.Offices) > FeatureLimit {
		return nil, issue(422, "TOO_COMPLEX", "offices")
	}
	seen := map[string]bool{}
	for i, o := range directory.Offices {
		field := "offices[" + strconv.Itoa(i) + "]"
		if !sourceID.MatchString(o.SourceOfficeID) || !validPIN(o.PostalCode) || len(o.Name) == 0 || len(o.Name) > 256 || !validStatus(o.Status) {
			return nil, issue(422, "INVALID_OFFICE", field)
		}
		if seen[o.SourceOfficeID] {
			return nil, issue(409, "DUPLICATE_SOURCE_ID", field+".source_office_id")
		}
		seen[o.SourceOfficeID] = true
		if len(o.Coordinates) > 0 && string(o.Coordinates) != "null" {
			g, _ := json.Marshal(map[string]any{"type": "FeatureCollection", "features": []any{map[string]any{"type": "Feature", "geometry": map[string]any{"type": "Point", "coordinates": o.Coordinates}}}})
			if _, err := parseFeatures(ctx, g, 4326); err != nil {
				return nil, issue(422, "INVALID_COORDINATE", field+".coordinates")
			}
		}
	}
	var originals struct {
		Offices []json.RawMessage `json:"offices"`
	}
	_ = json.Unmarshal(raw, &originals)
	p := &Postal{Directory: directory.Offices, DirectoryRaw: originals.Offices, DirectoryManifest: m, Manifests: manifests}
	for _, role := range []string{"boundaries", "coverage"} {
		object, err := Validate(ctx, root, manifests[role], "geojson", "none", &Observation{})
		if err != nil {
			return nil, err
		}
		seen := map[string]bool{}
		for i, f := range object.Features {
			field := role + "[" + strconv.Itoa(i) + "]"
			var props postalProperties
			var geom struct {
				Type string `json:"type"`
			}
			_ = json.Unmarshal(f.Geometry, &geom)
			err = json.Unmarshal(f.Properties, &props)
			if err != nil || props.Country != "IN" || (geom.Type != "Polygon" && geom.Type != "MultiPolygon") {
				return nil, issue(422, "INVALID_POSTAL_FEATURE", field)
			}
			id := props.SourceFeatureID
			if role == "boundaries" {
				if !validPIN(props.PostalCode) {
					return nil, issue(422, "INVALID_POSTAL_CODE", field+".postal_code")
				}
			} else {
				id = props.RegionID
				if props.Purpose != "product_supported" && props.Purpose != "political_display" {
					return nil, issue(422, "INVALID_COVERAGE_PURPOSE", field+".purpose")
				}
			}
			if !sourceID.MatchString(id) {
				return nil, issue(422, "INVALID_SOURCE_ID", field)
			}
			if seen[id] {
				return nil, issue(409, "DUPLICATE_SOURCE_ID", field)
			}
			seen[id] = true
		}
		if role == "boundaries" {
			p.Boundaries = object
		} else {
			p.Coverage = object
		}
	}
	return p, nil
}

type PostalCounts struct {
	Offices          int `json:"offices"`
	Codes            int `json:"postal_codes"`
	BoundaryFeatures int `json:"boundary_features"`
	Parts            int `json:"polygon_parts"`
	CoverageRegions  int `json:"coverage_regions"`
	Findings         int `json:"findings"`
}

func StagePostal(ctx context.Context, conn *pgx.Conn, release string, p *Postal) (PostalCounts, error) {
	counts := PostalCounts{}
	if !ReleaseID.MatchString(release) {
		return counts, issue(400, "INVALID_RELEASE", "release_id")
	}
	tx, err := conn.Begin(ctx)
	if err != nil {
		return counts, issue(503, "STAGING_UNAVAILABLE", "database")
	}
	defer func() {
		c, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		defer cancel()
		_ = tx.Rollback(c)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL statement_timeout='10s'; SET LOCAL lock_timeout='2s'; SET LOCAL idle_in_transaction_session_timeout='15s'; SET LOCAL search_path=pg_catalog; SET LOCAL ROLE maps_ingest`); err != nil {
		return counts, issue(503, "STAGING_UNAVAILABLE", "database")
	}
	if _, err = tx.Exec(ctx, `INSERT INTO ingest.postal_batches(release_id,country_iso,normalization_version) VALUES($1,'IN','postal-v1')`, release); err != nil {
		return counts, issue(409, "STAGING_CONFLICT", "candidate")
	}
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		manifest := p.DirectoryManifest
		if role == "boundaries" {
			manifest = p.Boundaries.Manifest
		}
		if role == "coverage" {
			manifest = p.Coverage.Manifest
		}
		if _, err = tx.Exec(ctx, `INSERT INTO ingest.postal_sources VALUES($1,$2,$3,$4,$5,$6::jsonb)`, release, role, manifest.SourceID, manifest.SHA256, digest.Hex(p.Manifests[role]), string(p.Manifests[role])); err != nil {
			return counts, issue(503, "STAGING_UNAVAILABLE", "provenance")
		}
	}
	type code struct {
		statuses            map[string]bool
		directory, geometry bool
	}
	codes := map[string]*code{}
	get := func(pin string) *code {
		if codes[pin] == nil {
			codes[pin] = &code{statuses: map[string]bool{}}
		}
		return codes[pin]
	}
	for _, o := range p.Directory {
		c := get(o.PostalCode)
		c.directory = true
		c.statuses[o.Status] = true
	}
	for _, f := range p.Boundaries.Features {
		var props postalProperties
		_ = json.Unmarshal(f.Properties, &props)
		get(props.PostalCode).geometry = true
	}
	pins := []string{}
	for pin := range codes {
		pins = append(pins, pin)
	}
	sort.Strings(pins)
	finding := func(code, role string, ordinal int, pin string) error {
		_, err := tx.Exec(ctx, `INSERT INTO ingest.postal_findings VALUES($1,$2,$3,$4,$5)`, release, code, role, ordinal, pin)
		return err
	}
	for _, pin := range pins {
		c := codes[pin]
		status := "unknown"
		if len(c.statuses) == 1 {
			for s := range c.statuses {
				status = s
			}
		}
		if _, err = tx.Exec(ctx, `INSERT INTO ingest.postal_codes VALUES($1,'IN',$2,$3,$4,$5)`, release, pin, status, c.directory, c.geometry); err != nil {
			return counts, issue(503, "STAGING_UNAVAILABLE", "codes")
		}
		findings := []string{}
		if !c.directory {
			findings = append(findings, "DIRECTORY_MISSING")
		}
		if !c.geometry {
			findings = append(findings, "GEOMETRY_UNAVAILABLE")
		}
		if len(c.statuses) > 1 {
			findings = append(findings, "STATUS_CONFLICT")
		}
		for _, f := range findings {
			if err = finding(f, "codes", -1, pin); err != nil {
				return counts, issue(503, "STAGING_UNAVAILABLE", "findings")
			}
		}
	}
	for i, o := range p.Directory {
		raw := p.DirectoryRaw[i]
		var point any
		if len(o.Coordinates) > 0 && string(o.Coordinates) != "null" {
			g, _ := json.Marshal(map[string]any{"type": "Point", "coordinates": o.Coordinates})
			point = string(g)
		}
		if _, err = tx.Exec(ctx, `INSERT INTO ingest.postal_offices VALUES($1,$2,$3,$4,$5,$6::jsonb,CASE WHEN $7::text IS NULL THEN NULL ELSE public.ST_SetSRID(public.ST_GeomFromGeoJSON($7::text),4326) END)`, release, i, o.SourceOfficeID, o.PostalCode, o.Status, string(raw), point); err != nil {
			return counts, issue(422, "INVALID_OFFICE", "offices["+strconv.Itoa(i)+"]")
		}
		if point == nil {
			if err = finding("OFFICE_LOCATION_UNAVAILABLE", "directory", i, o.PostalCode); err != nil {
				return counts, issue(503, "STAGING_UNAVAILABLE", "findings")
			}
		}
	}
	for _, role := range []string{"boundaries", "coverage"} {
		object := p.Boundaries
		if role == "coverage" {
			object = p.Coverage
		}
		for i, f := range object.Features {
			var props postalProperties
			_ = json.Unmarshal(f.Properties, &props)
			sql := `WITH source AS(SELECT public.ST_Multi(public.ST_Transform(public.ST_SetSRID(public.ST_GeomFromGeoJSON($4::text),$7),4326)) AS geom) INSERT INTO ingest.postal_boundaries SELECT $1,$2,$3,$6,$4::jsonb,$5::jsonb,geom FROM source`
			id, value := props.SourceFeatureID, props.PostalCode
			if role == "coverage" {
				id, value = props.RegionID, props.Purpose
				sql = `WITH source AS(SELECT public.ST_Multi(public.ST_Transform(public.ST_SetSRID(public.ST_GeomFromGeoJSON($4::text),$7),4326)) AS geom) INSERT INTO ingest.postal_coverage SELECT $1,$2,$3,$6,$4::jsonb,$5::jsonb,geom FROM source`
			}
			if _, err = tx.Exec(ctx, sql, release, i, id, string(f.Geometry), string(f.Properties), value, object.SRID); err != nil {
				return counts, issue(422, "INVALID_GEOMETRY", role+"["+strconv.Itoa(i)+"]")
			}
			if role == "boundaries" {
				if _, err = tx.Exec(ctx, `INSERT INTO ingest.postal_parts SELECT release_id,ordinal,(part).path[1],(part).geom FROM (SELECT release_id,ordinal,public.ST_Dump(canonical) part FROM ingest.postal_boundaries WHERE release_id=$1 AND ordinal=$2) s`, release, i); err != nil {
					return counts, issue(422, "INVALID_GEOMETRY", "parts")
				}
			}
		}
	}
	if err = tx.QueryRow(ctx, `SELECT (SELECT count(*) FROM ingest.postal_offices WHERE release_id=$1),(SELECT count(*) FROM ingest.postal_codes WHERE release_id=$1),(SELECT count(*) FROM ingest.postal_boundaries WHERE release_id=$1),(SELECT count(*) FROM ingest.postal_parts WHERE release_id=$1),(SELECT count(*) FROM ingest.postal_coverage WHERE release_id=$1),(SELECT count(*) FROM ingest.postal_findings WHERE release_id=$1)`, release).Scan(&counts.Offices, &counts.Codes, &counts.BoundaryFeatures, &counts.Parts, &counts.CoverageRegions, &counts.Findings); err != nil {
		return PostalCounts{}, issue(503, "STAGING_UNAVAILABLE", "counts")
	}
	if err = tx.Commit(ctx); err != nil {
		return PostalCounts{}, issue(503, "STAGING_UNAVAILABLE", "database")
	}
	return counts, nil
}

// CandidateCovers queries the complete canonical geometry against the union of
// product-supported regions only. Boundary points (including hole rings) pass;
// hole interiors fail. Political display and network reachability are separate.
func CandidateCovers(ctx context.Context, conn *pgx.Conn, release string, geometry json.RawMessage) (bool, error) {
	if !ReleaseID.MatchString(release) {
		return false, issue(400, "INVALID_RELEASE", "release_id")
	}
	raw := append([]byte(`{"type":"FeatureCollection","features":[{"type":"Feature","geometry":`), geometry...)
	raw = append(raw, []byte(`}]}`)...)
	if len(raw) > AcquiredLimit {
		return false, issue(413, "PAYLOAD_TOO_LARGE", "geometry")
	}
	if err := strict(raw); err != nil {
		return false, err
	}
	if _, err := parseFeatures(ctx, raw, 4326); err != nil {
		return false, err
	}
	tx, err := conn.Begin(ctx)
	if err != nil {
		return false, issue(503, "COVERAGE_UNAVAILABLE", "database")
	}
	defer func() {
		c, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		_ = tx.Rollback(c)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL statement_timeout='5s'; SET LOCAL search_path=pg_catalog; SET LOCAL ROLE maps_ingest`); err != nil {
		return false, issue(503, "COVERAGE_UNAVAILABLE", "database")
	}
	var available, valid, covered bool
	err = tx.QueryRow(ctx, `WITH g AS(SELECT public.ST_SetSRID(public.ST_GeomFromGeoJSON($2::text),4326) geom), c AS(SELECT public.ST_UnaryUnion(public.ST_Collect(canonical)) geom FROM ingest.postal_coverage WHERE release_id=$1 AND purpose='product_supported') SELECT c.geom IS NOT NULL,public.ST_IsValid(g.geom) AND NOT public.ST_IsEmpty(g.geom),coalesce(public.ST_Covers(c.geom,g.geom),false) FROM g,c`, release, string(geometry)).Scan(&available, &valid, &covered)
	if err != nil {
		return false, issue(422, "INVALID_GEOMETRY", "geometry")
	}
	if !valid {
		return false, issue(422, "INVALID_GEOMETRY", "geometry")
	}
	if !available {
		return false, issue(503, "COVERAGE_UNAVAILABLE", "candidate")
	}
	return covered, nil
}

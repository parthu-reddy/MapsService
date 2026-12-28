//go:build integration

package ingestion

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
)

func TestNativePostalImport(t *testing.T) {
	if os.Getenv("MAPS_INGEST_FIXTURE") != "owned-disposable" {
		t.Fatal("use make postal-import-test")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Second)
	defer cancel()
	raw, _ := os.ReadFile("/secrets/operator_dsn")
	admin, err := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
	if err != nil {
		t.Fatal("database unavailable")
	}
	defer admin.Close(context.Background())
	if err = database.Bootstrap(ctx, admin); err != nil {
		t.Fatal(err)
	}
	if _, err = database.Migrate(ctx, admin); err != nil {
		t.Fatal(err)
	}
	if _, err = database.Fixtures(ctx, admin, true); err != nil {
		t.Fatal(err)
	}
	raw, _ = os.ReadFile("/secrets/ingest_dsn")
	config, err := pgx.ParseConfig(strings.TrimSpace(string(raw)))
	if err != nil {
		t.Fatal("dsn")
	}
	var sql string
	_ = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', $1::text,$2::text)`, config.User, config.Password).Scan(&sql)
	if _, err = admin.Exec(ctx, sql); err != nil {
		t.Fatal("fixture role")
	}
	if _, err = admin.Exec(ctx, `GRANT maps_ingest TO `+pgx.Identifier{config.User}.Sanitize()); err != nil {
		t.Fatal(err)
	}
	conn, err := pgx.ConnectConfig(ctx, config)
	if err != nil {
		t.Fatal("worker connection")
	}
	defer conn.Close(context.Background())
	baselineQuery := `SELECT json_agg(s ORDER BY id)::text FROM(SELECT id,revision,public.ST_AsEWKB(geom) geom FROM spatial.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM routing.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM tiles_public.engineering_fixtures)s`
	var baseline string
	if err = admin.QueryRow(ctx, baselineQuery).Scan(&baseline); err != nil {
		t.Fatal(err)
	}
	bodies := map[string][]byte{}
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		bodies[role], err = os.ReadFile("/fixtures/postal/" + role + ".json")
		if err != nil {
			t.Fatal(err)
		}
	}
	next := 1
	type result struct {
		Status   string       `json:"status"`
		Issue    *Issue       `json:"issue"`
		Counts   PostalCounts `json:"counts"`
		Admitted bool         `json:"production_admitted"`
	}
	invoke := func(t *testing.T, overrides map[string][]byte, crs map[string]string, want string) (string, result) {
		t.Helper()
		dir := t.TempDir()
		root, e := os.OpenRoot(dir)
		if e != nil {
			t.Fatal(e)
		}
		defer root.Close()
		args := []string{"--root", dir, "--dsn-file", "/secrets/ingest_dsn", "--local-insecure"}
		for _, role := range []string{"directory", "boundaries", "coverage"} {
			body := bodies[role]
			if b, ok := overrides[role]; ok {
				body = b
			}
			sha := digest.Hex(body)
			uri := "data/originals/sha256/" + sha[:2] + "/" + sha + "/original"
			_ = os.MkdirAll(filepath.Dir(filepath.Join(dir, uri)), 0700)
			_ = os.WriteFile(filepath.Join(dir, uri), body, 0400)
			sourceCRS := "EPSG:4326"
			if c, ok := crs[role]; ok {
				sourceCRS = c
			}
			m := Manifest{SchemaVersion: 1, SourceID: "synthetic-" + role, RecordKind: "original", SHA256: sha, Bytes: int64(len(body)), OriginalURI: uri, CRS: sourceCRS, Synthetic: true, Acquisition: "acquired", Availability: "passed"}
			manifest, _ := json.Marshal(m)
			_ = os.WriteFile(filepath.Join(dir, role+".json"), manifest, 0400)
			args = append(args, "--"+role+"-manifest", role+".json")
			t.Logf("role=%s source_sha256=%s manifest_sha256=%s", role, sha, digest.Hex(manifest))
		}
		release := fmt.Sprintf("00000000-0000-4000-8000-%012d", next)
		next++
		args = append(args, "--release", release)
		command := exec.CommandContext(ctx, "/maps-postal-import", args...)
		var diagnostic bytes.Buffer
		command.Stderr = &diagnostic
		output, e := command.Output()
		if diagnostic.Len() > 0 {
			t.Logf("command_diagnostics=%s", diagnostic.String())
		}
		var r result
		if json.Unmarshal(output, &r) != nil {
			t.Fatalf("invalid command JSON: %s", output)
		}
		if want == "" {
			if e != nil || r.Status != "staged" || r.Admitted {
				t.Fatalf("unexpected result: %s", output)
			}
		} else if e == nil || r.Issue == nil || r.Issue.Code != want {
			t.Fatalf("want %s observed %s", want, output)
		}
		var count int
		_ = admin.QueryRow(ctx, `SELECT count(*) FROM ingest.postal_batches WHERE release_id=$1`, release).Scan(&count)
		if (count == 1) != (want == "" || want == "STAGING_CONFLICT") {
			t.Fatal("partial candidate")
		}
		var actual string
		if e = admin.QueryRow(ctx, baselineQuery).Scan(&actual); e != nil || actual != baseline {
			t.Fatal("serving rows changed")
		}
		t.Logf("release=%s command_result=%s serving_sha256=%s", release, output, digest.Hex([]byte(actual)))
		return release, r
	}
	var accepted string
	t.Run("P04T008DistinctEntitiesAndProvenance", func(t *testing.T) {
		release, r := invoke(t, nil, nil, "")
		accepted = release
		if r.Counts != (PostalCounts{Offices: 4, Codes: 4, BoundaryFeatures: 2, Parts: 3, CoverageRegions: 2, Findings: 5}) {
			t.Fatalf("literal ledger mismatch: %+v", r.Counts)
		}
		var offices, parts int
		var status string
		if err = admin.QueryRow(ctx, `SELECT (SELECT count(*) FROM ingest.postal_offices WHERE release_id=$1 AND postal_code='123456'),(SELECT count(*) FROM ingest.postal_parts p JOIN ingest.postal_boundaries b ON p.release_id=b.release_id AND p.boundary_ordinal=b.ordinal WHERE p.release_id=$1 AND b.postal_code='123456'),status FROM ingest.postal_codes WHERE release_id=$1 AND postal_code='234567'`, release).Scan(&offices, &parts, &status); err != nil || offices != 2 || parts != 2 || status != "retired" {
			t.Fatal("entity/status conflation")
		}
		var matches int
		_ = admin.QueryRow(ctx, `SELECT count(*) FROM ingest.postal_sources WHERE release_id=$1 AND source_sha256=manifest->>'sha256' AND (manifest->>'synthetic')::boolean AND manifest->>'original_object_uri' LIKE 'data/originals/sha256/%' AND NOT (manifest ? 'source_effective_at')`, release).Scan(&matches)
		if matches != 3 {
			t.Fatal("provenance/unknowns")
		}
		var preserved bool
		_ = admin.QueryRow(ctx, `SELECT original_record=$2::jsonb FROM ingest.postal_offices WHERE release_id=$1 AND ordinal=3`, release, `{"source_office_id":"office-directory-only","postal_code":"345678","name":"Synthetic Special","status":"special"}`).Scan(&preserved)
		if !preserved {
			t.Fatal("raw missing location changed")
		}
		t.Log("offices=4 codes=4 boundary_features=2 polygon_parts=3 coverage_regions=2 findings=5; unknown source dates remain absent")
	})
	t.Run("P04T009DuplicateIDsAndLegitimateSameCode", func(t *testing.T) {
		for _, role := range []string{"directory", "boundaries", "coverage"} {
			var doc map[string]any
			_ = json.Unmarshal(bodies[role], &doc)
			key := "features"
			if role == "directory" {
				key = "offices"
			}
			rows := doc[key].([]any)
			copyRaw, _ := json.Marshal(rows[0])
			var conflict map[string]any
			_ = json.Unmarshal(copyRaw, &conflict)
			if role == "directory" {
				conflict["name"] = "Conflicting second value"
			} else {
				properties := conflict["properties"].(map[string]any)
				if role == "boundaries" {
					properties["postal_code"] = "345678"
				} else {
					properties["purpose"] = "political_display"
				}
			}
			rows = append(rows, conflict)
			doc[key] = rows
			body, _ := json.Marshal(doc)
			_, first := invoke(t, map[string][]byte{role: body}, nil, "DUPLICATE_SOURCE_ID")
			_, second := invoke(t, map[string][]byte{role: body}, nil, "DUPLICATE_SOURCE_ID")
			if *first.Issue != *second.Issue {
				t.Fatal("nondeterministic duplicate diagnostic")
			}
		}
		extra := strings.Replace(string(bodies["boundaries"]), "boundary-directory-missing", "boundary-second-same-pin", 1)
		extra = strings.Replace(extra, "456789", "123456", 1)
		_, r := invoke(t, map[string][]byte{"boundaries": []byte(extra)}, nil, "")
		if r.Counts.Codes != 3 || r.Counts.BoundaryFeatures != 2 || r.Counts.Parts != 3 {
			t.Fatal("same PIN collapsed parts")
		}
	})
	t.Run("P04T012HoleIslandAndSourcePrecision", func(t *testing.T) {
		if accepted == "" {
			t.Fatal("baseline missing")
		}
		var parts, rings int
		var equal bool
		err = admin.QueryRow(ctx, `SELECT public.ST_NumGeometries(canonical),public.ST_NumInteriorRings(public.ST_GeometryN(canonical,1)),public.ST_AsEWKB(canonical)=public.ST_AsEWKB(public.ST_SetSRID(public.ST_GeomFromGeoJSON(source_geometry::text),4326)) FROM ingest.postal_boundaries WHERE release_id=$1 AND ordinal=0`, accepted).Scan(&parts, &rings, &equal)
		if err != nil || parts != 2 || rings != 1 || !equal {
			t.Fatal("source topology changed")
		}
		for _, p := range []struct {
			coords string
			want   bool
		}{{"[1,1]", true}, {"[3,3]", false}, {"[21,1]", true}} {
			var covered bool
			err = admin.QueryRow(ctx, `SELECT public.ST_Covers(canonical,public.ST_GeomFromGeoJSON($2::text)) FROM ingest.postal_boundaries WHERE release_id=$1 AND ordinal=0`, accepted, `{"type":"Point","coordinates":`+p.coords+`}`).Scan(&covered)
			if err != nil || covered != p.want {
				t.Fatal("postal point mismatch")
			}
		}
		t.Log("unaltered EWKB; two components, one hole; mainland/island inside, hole interior outside")
	})
	t.Run("P04T015WholeShapeCoverage", func(t *testing.T) {
		cases := []struct {
			geometry string
			want     bool
		}{
			{`{"type":"Polygon","coordinates":[[[1,1],[11,1],[11,2],[1,2],[1,1]]]}`, false},
			{`{"type":"Polygon","coordinates":[[[2.5,2.5],[3,2.5],[3,3],[2.5,3],[2.5,2.5]]]}`, false},
			{`{"type":"MultiPolygon","coordinates":[[[[1,1],[1.5,1],[1.5,1.5],[1,1.5],[1,1]]],[[[30,0],[31,0],[31,1],[30,1],[30,0]]]]}`, false},
			{`{"type":"MultiPolygon","coordinates":[[[[1,1],[1.5,1],[1.5,1.5],[1,1.5],[1,1]]],[[[20.5,0.5],[21,0.5],[21,1],[20.5,1],[20.5,0.5]]]]}`, true},
		}
		for _, c := range cases {
			got, e := CandidateCovers(ctx, conn, accepted, json.RawMessage(c.geometry))
			if e != nil || got != c.want {
				t.Fatalf("whole coverage got=%v err=%v", got, e)
			}
			t.Logf("geometry_sha256=%s expected=%v actual=%v", digest.Hex([]byte(c.geometry)), c.want, got)
		}
	})
	t.Run("P04T016CoveragePointSemanticsAndPurpose", func(t *testing.T) {
		for _, p := range []struct {
			coords string
			want   bool
		}{{"[0,5]", true}, {"[2,3]", true}, {"[3,3]", false}, {"[21,1]", true}, {"[20,1]", true}, {"[15,1]", false}, {"[105,5]", false}} {
			got, e := CandidateCovers(ctx, conn, accepted, json.RawMessage(`{"type":"Point","coordinates":`+p.coords+`}`))
			if e != nil || got != p.want {
				t.Fatalf("point %s: %v %v", p.coords, got, e)
			}
			t.Logf("point=%s expected=%v actual=%v", p.coords, p.want, got)
		}
		if _, e := CandidateCovers(ctx, conn, "00000000-0000-4000-8000-999999999999", json.RawMessage(`{"type":"Point","coordinates":[1,1]}`)); e == nil {
			t.Fatal("missing coverage treated as outside")
		}
	})
	t.Run("CoverageUnionAcrossSeparateRegions", func(t *testing.T) {
		coverage := `{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"region_id":"left","country_iso":"IN","purpose":"product_supported"},"geometry":{"type":"Polygon","coordinates":[[[0,0],[5,0],[5,10],[0,10],[0,0]]]}},{"type":"Feature","properties":{"region_id":"right","country_iso":"IN","purpose":"product_supported"},"geometry":{"type":"Polygon","coordinates":[[[5,0],[10,0],[10,10],[5,10],[5,0]]]}}]}`
		release, _ := invoke(t, map[string][]byte{"coverage": []byte(coverage)}, nil, "")
		geometry := json.RawMessage(`{"type":"Polygon","coordinates":[[[4,6],[6,6],[6,7],[4,7],[4,6]]]}`)
		got, e := CandidateCovers(ctx, conn, release, geometry)
		if e != nil || !got {
			t.Fatalf("union coverage: %v %v", got, e)
		}
		var individual bool
		_ = admin.QueryRow(ctx, `SELECT bool_or(public.ST_Covers(canonical,public.ST_GeomFromGeoJSON($2::text))) FROM ingest.postal_coverage WHERE release_id=$1`, release, string(geometry)).Scan(&individual)
		if individual {
			t.Fatal("fixture does not require region union")
		}
		t.Log("full shape crosses two supported regions; neither region alone covers; union covers without changing stored coverage")
	})

	t.Run("DomainCRSAndMalformedRecords", func(t *testing.T) {
		invoke(t, nil, map[string]string{"directory": "unknown"}, "CRS_UNRESOLVED")
		invoke(t, nil, map[string]string{"boundaries": ""}, "CRS_UNRESOLVED")
		invoke(t, map[string][]byte{"directory": []byte(strings.Replace(string(bodies["directory"]), "[1,1]", "[null,1]", 1))}, nil, "INVALID_COORDINATE")
		for _, bad := range []string{"12345", "１２３４５６", "12345x"} {
			invoke(t, map[string][]byte{"directory": []byte(strings.Replace(string(bodies["directory"]), "123456", bad, 1))}, nil, "INVALID_OFFICE")
		}
		projected := `{"type":"FeatureCollection","features":[{"type":"Feature","properties":{"country_iso":"IN","source_feature_id":"projected","postal_code":"123456"},"geometry":{"type":"Polygon","coordinates":[[[0,0],[111319.49079327357,0],[111319.49079327357,111325.1428663851],[0,111325.1428663851],[0,0]]]}}]}`
		release, _ := invoke(t, map[string][]byte{"boundaries": []byte(projected)}, map[string]string{"boundaries": "EPSG:3857"}, "")
		var distance float64
		_ = admin.QueryRow(ctx, `SELECT public.ST_HausdorffDistance(canonical,public.ST_GeomFromText('POLYGON((0 0,1 0,1 1,0 1,0 0))',4326)) FROM ingest.postal_boundaries WHERE release_id=$1`, release).Scan(&distance)
		if distance > 1e-9 {
			t.Fatal("projected domain oracle")
		}
	})
	t.Run("InvalidNativeGeometryRollsBackEntireBatch", func(t *testing.T) {
		invalid := strings.Replace(string(bodies["boundaries"]), "[[6,6],[7,6],[7,7],[6,7],[6,6]]]", "[[6,6],[7,7],[7,6],[6,7],[6,6]]]", 1)
		invoke(t, map[string][]byte{"boundaries": []byte(invalid)}, nil, "INVALID_GEOMETRY")
		var doc map[string]any
		_ = json.Unmarshal(bodies["directory"], &doc)
		offices := doc["offices"].([]any)
		offices[1].(map[string]any)["status"] = "retired"
		raw, _ := json.Marshal(doc)
		release, _ := invoke(t, map[string][]byte{"directory": raw}, nil, "")
		var status string
		_ = admin.QueryRow(ctx, `SELECT status FROM ingest.postal_codes WHERE release_id=$1 AND postal_code='123456'`, release).Scan(&status)
		if status != "unknown" {
			t.Fatal("conflicting office status overwritten")
		}
	})
	t.Run("P01PostalManifestCompatibility", func(t *testing.T) {
		release := "00000000-0000-4000-8000-888888888888"
		args := []string{"--root", "/fixtures", "--release", release, "--dsn-file", "/secrets/ingest_dsn", "--local-insecure"}
		for _, role := range []string{"directory", "boundaries", "coverage"} {
			args = append(args, "--"+role+"-manifest", "postal-"+role+"-manifest.json")
		}
		command := exec.CommandContext(ctx, "/maps-postal-import", args...)
		var diagnostic bytes.Buffer
		command.Stderr = &diagnostic
		output, e := command.Output()
		if diagnostic.Len() > 0 {
			t.Logf("command_diagnostics=%s", diagnostic.String())
		}
		var reply result
		_ = json.Unmarshal(output, &reply)
		if e != nil || reply.Status != "staged" || reply.Admitted {
			t.Fatalf("P01 compatibility: %s", output)
		}
		for _, role := range []string{"directory", "boundaries", "coverage"} {
			raw, e := os.ReadFile("/fixtures/postal-" + role + "-manifest.json")
			if e != nil {
				t.Fatal(e)
			}
			var match bool
			err = admin.QueryRow(ctx, `SELECT manifest=$3::jsonb AND manifest_sha256=$4 FROM ingest.postal_sources WHERE release_id=$1 AND role=$2`, release, role, string(raw), digest.Hex(raw)).Scan(&match)
			if err != nil || !match {
				t.Fatal("full P01 provenance lost")
			}
			t.Logf("role=%s actual_P01_manifest_sha256=%s", role, digest.Hex(raw))
		}
	})

	t.Run("CandidatePermissionsAndRepeatPreservation", func(t *testing.T) {
		for _, q := range []string{`SELECT * FROM spatial.engineering_fixtures`, `UPDATE ingest.postal_batches SET production_admitted=true`, `DELETE FROM ingest.postal_parts`, `UPDATE ingest.postal_codes SET status='active'`, `SET ROLE maps_migrator`, `CREATE TABLE ingest.unauthorized(id integer)`} {
			if _, e := conn.Exec(ctx, q); e == nil {
				t.Fatal("capability escaped")
			}
		}
		var count int
		_ = admin.QueryRow(ctx, `SELECT count(*) FROM ingest.postal_batches WHERE production_admitted`).Scan(&count)
		if count != 0 {
			t.Fatal("admission changed")
		}
		// A repeat rejects rather than overwrites; job-level idempotency is W05.
		next = 1
		invoke(t, nil, nil, "STAGING_CONFLICT")
		var final string
		_ = admin.QueryRow(ctx, baselineQuery).Scan(&final)
		if final != baseline {
			t.Fatal("serving sentinel changed")
		}
		t.Logf("six actual permission denials; serving_sha256=%s; zero admitted candidates", digest.Hex([]byte(final)))
	})
	if candidateRaw, readErr := os.ReadFile("/fixtures/source-candidate.json"); readErr == nil {
		t.Run("SelectedActualSourceCandidate", func(t *testing.T) {
			var prepared struct {
				Candidate PostalSource `json:"candidate"`
			}
			if json.Unmarshal(candidateRaw, &prepared) != nil {
				t.Fatal("source candidate invalid")
			}
			p := prepared.Candidate
			args := []string{"--root", "/fixtures", "--release", "00000000-0000-4000-8000-888888888889", "--dsn-file", "/secrets/ingest_dsn", "--local-insecure", "--source-derivatives", "--directory-manifest", "source-directory-manifest.json", "--boundaries-manifest", "source-boundaries-manifest.json", "--coverage-manifest", "postal-coverage-manifest.json"}
			command := exec.CommandContext(ctx, "/maps-postal-import", args...)
			var diagnostic bytes.Buffer
			command.Stderr = &diagnostic
			output, e := command.Output()
			if diagnostic.Len() > 0 {
				t.Logf("command_diagnostics=%s", diagnostic.String())
			}
			var reply result
			if json.Unmarshal(output, &reply) != nil || e != nil || reply.Status != "staged" || reply.Admitted || reply.Counts.Offices != len(p.Rows) || reply.Counts.BoundaryFeatures != len(p.Features) {
				t.Fatalf("actual derivative refused: %s", output)
			}
			var collection struct {
				Features []struct {
					Geometry   json.RawMessage
					Properties json.RawMessage
				}
			}
			if json.Unmarshal(p.Boundaries, &collection) != nil {
				t.Fatal("boundary output invalid")
			}
			for n, f := range collection.Features {
				var exact bool
				if err := admin.QueryRow(ctx, `SELECT source_geometry=$3::jsonb AND properties=$4::jsonb AND public.ST_Equals(canonical,public.ST_Multi(public.ST_SetSRID(public.ST_GeomFromGeoJSON($3),4326))) FROM ingest.postal_boundaries WHERE release_id='00000000-0000-4000-8000-888888888889' AND ordinal=$1 AND source_feature_id=$2`, n, p.Features[n].ID, string(f.Geometry), string(f.Properties)).Scan(&exact); err != nil || !exact {
					t.Fatal("actual geometry/properties changed", err)
				}
			}
			var derivatives int
			if err := admin.QueryRow(ctx, `SELECT count(*) FROM ingest.postal_sources WHERE release_id='00000000-0000-4000-8000-888888888889' AND role IN ('directory','boundaries') AND manifest->>'record_kind'='derived' AND manifest->>'parent_sha256' IS NOT NULL AND manifest->'original_object_uri'='null'::jsonb AND NOT (manifest->>'production_admitted')::boolean`).Scan(&derivatives); err != nil || derivatives != 2 {
				t.Fatal("derived source mislabeled", err)
			}
			var invented int
			if err := admin.QueryRow(ctx, `SELECT count(*) FROM ingest.postal_offices WHERE release_id='00000000-0000-4000-8000-888888888889' AND status<>'unknown'`).Scan(&invented); err != nil || invented != 0 {
				t.Fatal("office status inferred", err)
			}
			var final string
			if err := admin.QueryRow(ctx, baselineQuery).Scan(&final); err != nil || final != baseline {
				t.Fatal("serving changed", err)
			}
			t.Logf("actual source offices=%d boundaries=%d parts=%d; synthetic coverage only; production_admitted=false", reply.Counts.Offices, reply.Counts.BoundaryFeatures, reply.Counts.Parts)
		})
	} else if !os.IsNotExist(readErr) {
		t.Fatal("source fixture unavailable")
	}

	peakRaw, e := os.ReadFile("/sys/fs/cgroup/memory.peak")
	if e != nil {
		t.Fatal(e)
	}
	limitRaw, e := os.ReadFile("/sys/fs/cgroup/memory.max")
	if e != nil {
		t.Fatal(e)
	}
	peak, e := strconv.ParseInt(strings.TrimSpace(string(peakRaw)), 10, 64)
	if e != nil {
		t.Fatal(e)
	}
	limit, e := strconv.ParseInt(strings.TrimSpace(string(limitRaw)), 10, 64)
	if e != nil || peak <= 0 || peak >= limit || limit != 268435456 {
		t.Fatal("worker resource bound")
	}
	t.Logf("worker_cgroup_memory_peak_bytes=%d worker_cgroup_memory_limit_bytes=%d", peak, limit)

}

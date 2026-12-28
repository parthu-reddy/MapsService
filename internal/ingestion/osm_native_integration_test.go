//go:build integration

package ingestion

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
)

func TestNativeOSM(t *testing.T) {
	if os.Getenv("MAPS_INGEST_FIXTURE") != "owned-disposable" {
		t.Fatal("use make osm-input-test")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Second)
	defer cancel()
	raw, _ := os.ReadFile("/secrets/operator_dsn")
	admin, e := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal(e)
	}
	defer admin.Close(context.Background())
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Fixtures(ctx, admin, true); e != nil {
		t.Fatal(e)
	}
	raw, _ = os.ReadFile("/secrets/ingest_dsn")
	config, e := pgx.ParseConfig(strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal(e)
	}
	var create string
	_ = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, config.User, config.Password).Scan(&create)
	if _, e = admin.Exec(ctx, create); e != nil {
		t.Fatal("fixture role")
	}
	if _, e = admin.Exec(ctx, `GRANT maps_ingest TO `+pgx.Identifier{config.User}.Sanitize()); e != nil {
		t.Fatal(e)
	}
	scalar := func(t *testing.T, sql string, args ...any) string {
		t.Helper()
		var s string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&s); e != nil {
			t.Fatal(e)
		}
		return s
	}
	const servingSQL = `SELECT json_agg(s ORDER BY id)::text FROM(SELECT id,revision,public.ST_AsEWKB(geom) geom FROM spatial.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM routing.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM tiles_public.engineering_fixtures)s`
	baseline := scalar(t, servingSQL)
	sequence := 0
	type reply struct {
		Status, Bundle, SourceSHA, PreparedSHA string
		Issue                                  *Issue
	}
	invoke := func(t *testing.T, name, want string) (string, reply) {
		t.Helper()
		sequence++
		release := fmt.Sprintf("00000000-0000-4000-8000-%012d", sequence)
		args := []string{"--root", "/fixtures", "--manifest", "osm-" + name + "-manifest.json", "--config", "osm/config.json", "--release", release, "--dsn-file", "/secrets/ingest_dsn", "--local-insecure", "--output-root", "/fixtures/bundles"}
		if strings.HasPrefix(name, "pbf-") {
			args = append(args, "--format", "osm-pbf")
		}
		command := exec.CommandContext(ctx, "/maps-osm-prepare", args...)
		var diagnostic bytes.Buffer
		command.Stderr = &diagnostic
		output, err := command.Output()
		if diagnostic.Len() > 0 {
			t.Logf("command_diagnostics=%s", diagnostic.String())
		}
		var r reply
		if json.Unmarshal(output, &r) != nil {
			t.Fatalf("unsafe output %s", output)
		}
		if want == "" {
			if err != nil || r.Status != "prepared" {
				t.Fatalf("prepare failed %s", output)
			}
		} else {
			if err == nil || r.Issue == nil || r.Issue.Code != want {
				t.Fatalf("wanted %s got %s", want, output)
			}
			if scalar(t, `SELECT count(*)::text FROM ingest.osm_batches WHERE release_id=$1`, release) != "0" {
				t.Fatal("failed candidate committed")
			}
		}
		if scalar(t, servingSQL) != baseline {
			t.Fatal("active serving fixture changed")
		}
		t.Logf("argv=%q output=%s", args, output)
		return release, r
	}
	var completeRelease string
	t.Run("P04T017CompleteAndNestedReferences", func(t *testing.T) {
		release, r := invoke(t, "complete", "")
		completeRelease = release
		if scalar(t, `SELECT (element_count=13 AND reference_count=15 AND NOT production_admitted)::text FROM ingest.osm_batches WHERE release_id=$1`, release) != "true" {
			t.Fatal("counts or admission")
		}
		source, _ := os.ReadFile("/fixtures/osm/complete.osm")
		exported, _ := os.ReadFile("/fixtures/bundles/" + r.Bundle + "/source.osm")
		var stored []byte
		if e = admin.QueryRow(ctx, `SELECT osm_xml FROM ingest.osm_batches WHERE release_id=$1`, release).Scan(&stored); e != nil {
			t.Fatal(e)
		}
		if string(source) != string(exported) || string(source) != string(stored) {
			t.Fatal("original references/topology changed")
		}
		manifestRaw, _ := os.ReadFile("/fixtures/bundles/" + r.Bundle + "/build-inputs.json")
		var manifest struct {
			ProductionAdmitted bool              `json:"production_admitted"`
			Artifacts          map[string]string `json:"artifacts_sha256"`
			Roles              map[string]string `json:"input_roles"`
		}
		if json.Unmarshal(manifestRaw, &manifest) != nil || manifest.ProductionAdmitted || manifest.Roles["graph"] != "source.osm" || manifest.Roles["basemap"] != "source.osm" || manifest.Roles["search"] != "features.geojson" {
			t.Fatal("bundle roles")
		}
		for path, hash := range manifest.Artifacts {
			raw, err := os.ReadFile("/fixtures/bundles/" + r.Bundle + "/" + path)
			if err != nil || digest.Hex(raw) != hash {
				t.Fatal("bundle hash mismatch")
			}
		}
	})
	t.Run("P04T017MissingWayNodes", func(t *testing.T) { invoke(t, "missing-node", "OSM_MISSING_REFERENCE") })
	t.Run("P04T017MissingRelationMembers", func(t *testing.T) {
		for _, name := range []string{"missing-way", "missing-via", "missing-relation"} {
			invoke(t, name, "OSM_MISSING_REFERENCE")
		}
	})
	t.Run("P04T018PreservedGradeAccessTurnTopology", func(t *testing.T) {
		if completeRelease == "" {
			t.Fatal("complete prerequisite")
		}
		query := `SELECT (a.tags->>'bridge'='yes' AND a.tags->>'layer'='1' AND a.tags->>'oneway'='yes' AND b.tags->>'layer'='0' AND b.tags->>'access'='private' AND NOT public.ST_Intersects(a.canonical,b.canonical) AND public.ST_Distance(a.canonical::public.geography,b.canonical::public.geography)>0 AND public.ST_Distance(a.canonical::public.geography,b.canonical::public.geography)<2)::text FROM ingest.osm_features a JOIN ingest.osm_features b USING(release_id) WHERE a.release_id=$1 AND a.feature_id='osm:way:1' AND b.feature_id='osm:way:2'`
		if scalar(t, query, completeRelease) != "true" {
			t.Fatal("nearby grade-separated geometry joined or evidence lost")
		}
		if scalar(t, `SELECT (tags->>'restriction'='no_right_turn' AND canonical IS NULL AND geometry_status='unsupported_relation')::text FROM ingest.osm_features WHERE release_id=$1 AND feature_id='osm:relation:1'`, completeRelease) != "true" {
			t.Fatal("turn restriction or missing geometry evidence lost")
		}
		t.Log("Distinct source node identities under 2 m remain distinct; no proximity transform or inferred turn edge; access, layer, one-way and restriction evidence unchanged")
	})
	t.Run("P04T019TypeIDsUnknownsAndRevisionIsolation", func(t *testing.T) {
		if scalar(t, `SELECT count(*)::text FROM ingest.osm_features WHERE release_id=$1 AND feature_id IN ('osm:node:1','osm:way:1','osm:relation:1')`, completeRelease) != "3" {
			t.Fatal("type ID collision")
		}
		if scalar(t, `SELECT (name IS NULL AND category IS NULL AND NOT poi)::text FROM ingest.osm_features WHERE release_id=$1 AND feature_id='osm:way:2'`, completeRelease) != "true" {
			t.Fatal("missing fields invented")
		}
		if scalar(t, `SELECT (name IS NULL AND category='shop:books' AND poi)::text FROM ingest.osm_features WHERE release_id=$1 AND feature_id='osm:node:9007199254740993'`, completeRelease) != "true" {
			t.Fatal("large ID or missing name")
		}
		if scalar(t, `SELECT (names->>'name:kn'='ಕಾಫಿ' AND address->>'addr:street'='Fixture Road')::text FROM ingest.osm_features WHERE release_id=$1 AND feature_id='osm:node:1'`, completeRelease) != "true" {
			t.Fatal("names or address lost")
		}
		changed, _ := invoke(t, "changed", "")
		if scalar(t, `SELECT count(*)::text FROM ingest.osm_features a FULL JOIN ingest.osm_features b ON a.feature_id=b.feature_id AND b.release_id=$2 WHERE a.release_id=$1 AND b.feature_id IS NULL`, completeRelease, changed) != "0" {
			t.Fatal("stable IDs changed")
		}
		if scalar(t, `SELECT (a.name='Cafe one' AND b.name='Cafe revised' AND x.source_sha256<>y.source_sha256 AND x.config_sha256=y.config_sha256)::text FROM ingest.osm_features a JOIN ingest.osm_features b USING(feature_id) JOIN ingest.osm_batches x ON x.release_id=a.release_id JOIN ingest.osm_batches y ON y.release_id=b.release_id WHERE a.release_id=$1 AND b.release_id=$2 AND a.feature_id='osm:node:1'`, completeRelease, changed) != "true" {
			t.Fatal("revision/source isolation")
		}
	})
	t.Run("DeterministicInputsAndIndexedSubset", func(t *testing.T) {
		repeat, _ := invoke(t, "complete", "")
		if scalar(t, `SELECT (a.source_sha256=b.source_sha256 AND a.config_sha256=b.config_sha256 AND a.prepared_sha256=b.prepared_sha256)::text FROM ingest.osm_batches a,ingest.osm_batches b WHERE a.release_id=$1 AND b.release_id=$2`, completeRelease, repeat) != "true" {
			t.Fatal("nonreproducible inputs")
		}
		if scalar(t, `SELECT count(*)::text FROM pg_indexes WHERE schemaname='ingest' AND tablename='osm_features' AND indexname IN ('osm_features_geometry','osm_features_category','osm_features_name')`) != "3" {
			t.Fatal("indexes missing")
		}
		if _, e = admin.Exec(ctx, `SET enable_seqscan=off`); e != nil {
			t.Fatal(e)
		}
		for _, sql := range []string{`SELECT feature_id FROM ingest.osm_features WHERE release_id=$1 AND poi AND category='amenity:cafe' ORDER BY feature_id LIMIT 2`, `SELECT feature_id FROM ingest.osm_features WHERE release_id=$1 AND public.ST_Intersects(canonical,public.ST_MakeEnvelope(76.999,11.999,77.00001,12.00001,4326)) LIMIT 2`} {
			var plan string
			rows, err := admin.Query(ctx, "EXPLAIN (FORMAT JSON) "+sql, completeRelease)
			if err != nil {
				t.Fatal(err)
			}
			for rows.Next() {
				if err = rows.Scan(&plan); err != nil {
					t.Fatal(err)
				}
			}
			rows.Close()
			if rows.Err() != nil || !strings.Contains(plan, "Index") {
				t.Fatal("bounded index query unavailable")
			}
			t.Log(plan)
		}
		if _, e = admin.Exec(ctx, `RESET enable_seqscan`); e != nil {
			t.Fatal(e)
		}
		if scalar(t, `SELECT string_agg(feature_id,',' ORDER BY feature_id) FROM ingest.osm_features WHERE release_id=$1 AND poi AND category='amenity:cafe'`, completeRelease) != "osm:node:1" {
			t.Fatal("category query oracle")
		}
	})
	t.Run("RejectedInputsAndAtomicInvalidGeometry", func(t *testing.T) {
		for _, test := range []struct{ name, code string }{{"duplicate", "DUPLICATE_SOURCE_ID"}, {"nan", "INVALID_COORDINATE"}, {"invalid-area", "INVALID_GEOMETRY"}, {"dtd", "OSM_DIRECTIVE_DISABLED"}, {"truncated", "MALFORMED_OSM"}, {"too-many", "TOO_COMPLEX"}, {"bad-hash", "HASH_MISMATCH"}} {
			invoke(t, test.name, test.code)
		}
	})
	t.Run("PBFActualSourceAndAtomicRefusals", func(t *testing.T) {
		synthetic, _ := invoke(t, "pbf-complete", "")
		if scalar(t, `SELECT (a.prepared_sha256=b.prepared_sha256 AND a.element_count=b.element_count AND a.reference_count=b.reference_count)::text FROM ingest.osm_batches a,ingest.osm_batches b WHERE a.release_id=$1 AND b.release_id=$2`, synthetic, completeRelease) != "true" {
			t.Fatal("independent XML/PBF semantic oracle mismatch")
		}
		actual, r := invoke(t, "pbf-actual", "")
		var oracle struct {
			Elements, References int
			WayID                int64 `json:"way_id"`
			Coordinates          [][]float64
			Tags                 map[string]string
		}
		raw, err := os.ReadFile("/fixtures/pbf-oracle.json")
		if err != nil || json.Unmarshal(raw, &oracle) != nil || oracle.WayID != 36851759 || oracle.Elements != 21 || oracle.References != 20 {
			t.Fatal("actual-source oracle unavailable")
		}
		if scalar(t, `SELECT (NOT synthetic AND NOT production_admitted AND element_count=$2 AND reference_count=$3 AND source_manifest->>'authority_gate'='pending' AND source_manifest->>'permission_gate'='pending' AND source_manifest->>'record_kind'='derived' AND source_manifest->>'original_object_uri' IS NULL AND source_manifest->>'parent_sha256'='7a2c45015b547236a8a1ef0ca82e9018e4792cc278b0c12c1b5c3cc424ac94bf')::text FROM ingest.osm_batches WHERE release_id=$1`, actual, oracle.Elements, oracle.References) != "true" {
			t.Fatal("real-source identity or admission changed")
		}
		var geometry struct{ Coordinates [][]float64 }
		var data []byte
		if err := admin.QueryRow(ctx, `SELECT public.ST_AsGeoJSON(canonical)::bytea FROM ingest.osm_features WHERE release_id=$1 AND feature_id='osm:way:36851759'`, actual).Scan(&data); err != nil || json.Unmarshal(data, &geometry) != nil {
			t.Fatal("actual geometry unavailable", err)
		}
		want, _ := json.Marshal(oracle.Coordinates)
		got, _ := json.Marshal(geometry.Coordinates)
		if string(got) != string(want) {
			t.Fatalf("actual coordinate order changed: %s %s", got, want)
		}
		if scalar(t, `SELECT (name='Vittal Mallya Road' AND tags->>'oneway'='yes' AND tags->>'name:kn'=$2)::text FROM ingest.osm_features WHERE release_id=$1 AND feature_id='osm:way:36851759'`, actual, oracle.Tags["name:kn"]) != "true" {
			t.Fatal("actual road tags changed")
		}
		original, _ := os.ReadFile("/fixtures/pbf-actual.osm.pbf")
		exported, _ := os.ReadFile("/fixtures/bundles/" + r.Bundle + "/source.osm.pbf")
		if !bytes.Equal(original, exported) {
			t.Fatal("actual original PBF changed")
		}
		var bundle struct {
			Format     string            `json:"source_format"`
			DecodedSHA string            `json:"decoded_sha256"`
			Artifacts  map[string]string `json:"artifacts_sha256"`
			Roles      map[string]string `json:"input_roles"`
		}
		braw, _ := os.ReadFile("/fixtures/bundles/" + r.Bundle + "/build-inputs.json")
		if json.Unmarshal(braw, &bundle) != nil || bundle.Format != "osm-pbf" || bundle.Roles["graph"] != "source.osm.pbf" || bundle.Roles["basemap"] != "source.osm.pbf" {
			t.Fatal("PBF lineage roles changed")
		}
		decoded, _ := os.ReadFile("/fixtures/bundles/" + r.Bundle + "/source.osm")
		if bundle.Artifacts["source.osm.pbf"] != digest.Hex(original) || bundle.DecodedSHA != digest.Hex(decoded) {
			t.Fatal("original/derivative lineage changed")
		}
		for _, test := range []struct{ name, code string }{{"pbf-missing-node", "OSM_MISSING_REFERENCE"}, {"pbf-corrupt", "MALFORMED_OSM_PBF"}, {"pbf-invalid-area", "INVALID_GEOMETRY"}, {"pbf-bad-hash", "HASH_MISMATCH"}} {
			invoke(t, test.name, test.code)
		}
	})
	t.Run("CandidateRoleAndSourcePreservation", func(t *testing.T) {
		conn, err := pgx.ConnectConfig(ctx, config)
		if err != nil {
			t.Fatal(err)
		}
		defer conn.Close(context.Background())
		for _, sql := range []string{`SET ROLE maps_migrator`, `UPDATE ingest.osm_batches SET production_admitted=true`, `DELETE FROM ingest.osm_features`, `INSERT INTO tiles_public.engineering_fixtures SELECT * FROM tiles_public.engineering_fixtures`, `UPDATE spatial.engineering_fixtures SET revision=9`, `CREATE TABLE ingest.injected(x integer)`} {
			if _, err = conn.Exec(ctx, sql); err == nil {
				t.Fatal("unexpected privilege", sql)
			}
			t.Log("denied: " + sql)
		}
		if scalar(t, servingSQL) != baseline {
			t.Fatal("serving state changed")
		}
		for _, role := range []string{"maps_spatial", "maps_routing", "maps_martin"} {
			if scalar(t, `SELECT has_table_privilege($1,'ingest.osm_features','SELECT')::text`, role) != "false" {
				t.Fatal("serving role can read inactive candidates")
			}
		}
		t.Logf("candidate_persistent_and_index_bytes=%s", scalar(t, `SELECT (pg_total_relation_size('ingest.osm_batches')+pg_total_relation_size('ingest.osm_features'))::text`))

		peak, err := os.ReadFile("/sys/fs/cgroup/memory.peak")
		if err != nil {
			t.Fatal(err)
		}
		max, err := os.ReadFile("/sys/fs/cgroup/memory.max")
		if err != nil {
			t.Fatal(err)
		}
		t.Logf("worker_cgroup_memory_peak=%s worker_cgroup_memory_max=%s", strings.TrimSpace(string(peak)), strings.TrimSpace(string(max)))
	})
}

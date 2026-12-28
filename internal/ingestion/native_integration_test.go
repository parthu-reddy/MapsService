//go:build integration

package ingestion

import (
	"context"
	"encoding/json"
	"errors"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
	"math"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func TestNativeIngestion(t *testing.T) {
	if os.Getenv("MAPS_INGEST_FIXTURE") != "owned-disposable" {
		t.Fatal("use scripts/implementation/probe_ingestion.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Second)
	defer cancel()
	raw, err := os.ReadFile("/secrets/operator_dsn")
	if err != nil {
		t.Fatal("missing DSN")
	}
	admin, err := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
	if err != nil {
		t.Fatal("database unavailable")
	}
	defer admin.Close(context.Background())
	execSQL := func(sql string) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql); err != nil {
			t.Fatal(err)
		}
	}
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
		t.Fatal("invalid DSN")
	}
	var sql string
	if err = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L', $1::text,$2::text)`, config.User, config.Password).Scan(&sql); err != nil {
		t.Fatal("role SQL")
	}
	execSQL(sql)
	execSQL(`GRANT maps_ingest TO ` + pgx.Identifier{config.User}.Sanitize())
	var baseline string
	query := `SELECT json_agg(row ORDER BY id)::text FROM (SELECT id,revision,public.ST_AsEWKB(geom) AS geom FROM spatial.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM routing.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM tiles_public.engineering_fixtures) AS row`
	if err = admin.QueryRow(ctx, query).Scan(&baseline); err != nil {
		t.Fatal(err)
	}
	next := 1
	type result struct {
		Status             string      `json:"status"`
		Issue              *Issue      `json:"issue"`
		ProductionAdmitted bool        `json:"production_admitted"`
		Observation        Observation `json:"observation"`
	}
	invoke := func(t *testing.T, payload []byte, crs, format, compression, want string) string {
		t.Helper()
		root, m := fixture(t, payload, crs)
		var manifest Manifest
		_ = json.Unmarshal(m, &manifest)
		if err := os.WriteFile(filepath.Join(root.Name(), "manifest.json"), m, 0400); err != nil {
			t.Fatal(err)
		}
		release := fmtRelease(next)
		next++
		args := []string{"--root", root.Name(), "--manifest", "manifest.json", "--release", release, "--format", format, "--compression", compression, "--dsn-file", "/secrets/ingest_dsn", "--local-insecure"}
		output, cmdErr := exec.CommandContext(ctx, "/maps-ingest", args...).CombinedOutput()
		var reply result
		if json.Unmarshal(output, &reply) != nil {
			t.Fatal("invalid safe CLI result")
		}
		if strings.Contains(string(output), "private fixture") {
			t.Fatal("payload leaked")
		}
		if want == "" {
			if cmdErr != nil || reply.Status != "staged" || reply.ProductionAdmitted {
				t.Fatalf("stage failed: %s", output)
			}
		} else if cmdErr == nil || reply.Issue == nil || reply.Issue.Code != want {
			t.Fatalf("expected %s, observed %s", want, output)
		}
		var count int
		if err := admin.QueryRow(ctx, `SELECT count(*) FROM ingest.objects WHERE release_id=$1`, release).Scan(&count); err != nil {
			t.Fatal(err)
		}
		if (count == 1) != (want == "") {
			t.Fatal("partial candidate persisted")
		}
		var actual string
		if err := admin.QueryRow(ctx, query).Scan(&actual); err != nil || actual != baseline {
			t.Fatal("serving data changed")
		}
		t.Logf("release=%s format=%s compression=%s source_sha256=%s bytes=%d stages=%v outcome=%s serving_sha256=%s", release, format, compression, manifest.SHA256, len(payload), reply.Observation.Stages, reply.Status, digest.Hex([]byte(actual)))
		return release
	}
	t.Run("P04T001HashBeforeParser", func(t *testing.T) {
		r, m := fixture(t, []byte(point), "EPSG:4326")
		var a Manifest
		_ = json.Unmarshal(m, &a)
		_ = os.Chmod(filepath.Join(r.Name(), a.OriginalURI), 0600)
		_ = os.WriteFile(filepath.Join(r.Name(), a.OriginalURI), []byte("<html>bad</html>"), 0600)
		_ = os.WriteFile(filepath.Join(r.Name(), "manifest.json"), m, 0400)
		out, err := exec.CommandContext(ctx, "/maps-ingest", "--root", r.Name(), "--manifest", "manifest.json", "--release", fmtRelease(90), "--format", "geojson", "--dsn-file", "/secrets/ingest_dsn", "--local-insecure").CombinedOutput()
		var reply result
		_ = json.Unmarshal(out, &reply)
		if err == nil || reply.Issue == nil || reply.Issue.Code != "HASH_MISMATCH" || len(reply.Observation.Stages) != 0 {
			t.Fatal("hash not checked before parser")
		}
		var count int
		_ = admin.QueryRow(ctx, `SELECT count(*) FROM ingest.objects WHERE release_id=$1`, fmtRelease(90)).Scan(&count)
		if count != 0 {
			t.Fatal("hash rejection staged")
		}
		t.Logf("hash rejection stages=%v; zero candidate rows", reply.Observation.Stages)
	})
	t.Run("P04T002MalformedAndAtomicRollback", func(t *testing.T) {
		for _, p := range []string{"<html>source error</html>", point[:len(point)-4]} {
			invoke(t, []byte(p), "EPSG:4326", "geojson", "none", "MALFORMED_JSON")
		}
		// First geometry inserts successfully; second fails in native PostGIS.
		bad := `{"type":"FeatureCollection","features":[{"type":"Feature","properties":{},"geometry":{"type":"Point","coordinates":[1,1]}},{"type":"Feature","properties":{},"geometry":{"type":"Polygon","coordinates":[[[0,0],[1,1],[1,0],[0,1],[0,0]]]}}]}`
		invoke(t, []byte(bad), "EPSG:4326", "geojson", "none", "INVALID_GEOMETRY")
	})
	t.Run("P04T003CompressedAndAcquiredBoundaries", func(t *testing.T) {
		for _, compression := range []string{"none", "gzip"} {
			for _, delta := range []int{-1, 0, 1} {
				limit := AcquiredLimit
				if compression == "gzip" {
					limit = ExpandedLimit
				}
				payload := []byte(point + strings.Repeat(" ", limit+delta-len(point)))
				if compression == "gzip" {
					payload = zipped(t, payload)
				}
				want := ""
				if delta > 0 {
					want = "PAYLOAD_TOO_LARGE"
				}
				invoke(t, payload, "EPSG:4326", "geojson", compression, want)
			}
		}
		for _, delta := range []int{-1, 0, 1} {
			want := ""
			if delta > 0 {
				want = "PAYLOAD_TOO_LARGE"
			}
			invoke(t, sizedGzip(t, AcquiredLimit+delta), "EPSG:4326", "geojson", "gzip", want)
		}
	})
	t.Run("P04T004DisabledArchivesAndNoRemoteFetch", func(t *testing.T) {
		var hits atomic.Int64
		server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { hits.Add(1); w.WriteHeader(200) }))
		defer server.Close()
		outside := filepath.Join(t.TempDir(), "untouched")
		_ = os.WriteFile(outside, []byte("sentinel"), 0600)
		// Actual archive entry names are disabled before any extraction code.
		archive, _ := os.ReadFile("/fixtures/escape.zip")
		invoke(t, archive, "EPSG:4326", "zip", "none", "FORMAT_DISABLED")
		invoke(t, []byte(`{"$ref":"`+server.URL+`/private"}`), "EPSG:4326", "geojson", "none", "EXTERNAL_REFERENCE_DISABLED")
		invoke(t, []byte(strings.Replace(point, "private fixture", server.URL+"/inert-property", 1)), "EPSG:4326", "geojson", "none", "")
		body, _ := os.ReadFile(outside)
		if hits.Load() != 0 || string(body) != "sentinel" {
			t.Fatal("worker escaped")
		}
		t.Log("zero internal HTTP requests; sentinel unchanged; ZIP traversal and absolute entries disabled")
	})
	t.Run("P04T005ExplicitCRSAndIndependentOracle", func(t *testing.T) {
		// Oracle frozen from x=R*longitude_rad, y=R*log(tan(pi/4+latitude_rad/2)), R=6378137.
		for _, p := range []struct{ payload, crs string }{{point, "EPSG:4326"}, {strings.Replace(point, "[1,1]", "[111319.49079327357,111325.1428663851]", 1), "EPSG:3857"}} {
			release := invoke(t, []byte(p.payload), p.crs, "geojson", "none", "")
			var x, y, dx, dy float64
			var srid int
			if err := admin.QueryRow(ctx, `SELECT public.ST_X(canonical),public.ST_Y(canonical),public.ST_SRID(canonical),public.ST_X(display),public.ST_Y(display) FROM ingest.features WHERE release_id=$1`, release).Scan(&x, &y, &srid, &dx, &dy); err != nil {
				t.Fatal(err)
			}
			if srid != 4326 || math.Abs(x-1) > 1e-9 || math.Abs(y-1) > 1e-9 || math.Abs(dx-111319.49079327357) > 1e-6 || math.Abs(dy-111325.1428663851) > 1e-6 {
				t.Fatal("independent point oracle mismatch")
			}
			t.Logf("srid=%d canonical=(%.14f,%.14f) display=(%.10f,%.10f)", srid, x, y, dx, dy)
		}
		// Projected and geographic polygons retain every vertex, closure, area and separate display derivation.
		for _, p := range []struct{ coords, crs string }{{`[[[0,0],[1,0],[1,1],[0,1],[0,0]]]`, "EPSG:4326"}, {`[[[0,0],[111319.49079327357,0],[111319.49079327357,111325.1428663851],[0,111325.1428663851],[0,0]]]`, "EPSG:3857"}} {
			payload := `{"type":"FeatureCollection","features":[{"type":"Feature","properties":{},"geometry":{"type":"Polygon","coordinates":` + p.coords + `}}]}`
			release := invoke(t, []byte(payload), p.crs, "geojson", "none", "")
			var distance float64
			var n int
			if err := admin.QueryRow(ctx, `SELECT public.ST_HausdorffDistance(canonical,public.ST_GeomFromText('POLYGON((0 0,1 0,1 1,0 1,0 0))',4326)),public.ST_NPoints(canonical) FROM ingest.features WHERE release_id=$1`, release).Scan(&distance, &n); err != nil || distance > 1e-9 || n != 5 {
				t.Fatal("independent polygon oracle mismatch")
			}
		}
	})
	t.Run("P04T006UnresolvedAndPerRecordCRS", func(t *testing.T) {
		for _, crs := range []string{"", "mixed", "EPSG:32643"} {
			invoke(t, []byte(point), crs, "geojson", "none", "CRS_UNRESOLVED")
		}
		invoke(t, []byte(strings.Replace(point, `"type":"Feature","properties"`, `"type":"Feature","crs":{"name":"EPSG:3857"},"properties"`, 1)), "EPSG:4326", "geojson", "none", "CRS_UNRESOLVED")
	})
	t.Run("P04T007NonfiniteRangeAndNoSwap", func(t *testing.T) {
		for _, coords := range []string{"[NaN,1]", "[Infinity,1]", "[-Infinity,1]", "[181,1]", "[1,91]", "[1e999,1]", "[13,120]"} {
			want := "INVALID_COORDINATE"
			if strings.Contains(coords, "NaN") || strings.Contains(coords, "Infinity") {
				want = "MALFORMED_JSON"
			}
			invoke(t, []byte(strings.Replace(point, "[1,1]", coords, 1)), "EPSG:4326", "geojson", "none", want)
		}
		invoke(t, []byte(strings.Replace(point, "[1,1]", "[180,90]", 1)), "EPSG:4326", "geojson", "none", "")
	})
	t.Run("StagingRoleCannotServeAdmitOrMutateActive", func(t *testing.T) {
		conn, err := pgx.ConnectConfig(ctx, config)
		if err != nil {
			t.Fatal("staging connection")
		}
		defer conn.Close(context.Background())
		for _, sql := range []string{`SELECT * FROM spatial.engineering_fixtures`, `INSERT INTO tiles_public.engineering_fixtures SELECT * FROM tiles_public.engineering_fixtures`, `UPDATE ingest.objects SET production_admitted=true`, `DELETE FROM ingest.features`, `SET ROLE maps_migrator`, `CREATE TABLE ingest.escape(x int)`} {
			_, err := conn.Exec(ctx, sql)
			var e *pgconn.PgError
			if !errors.As(err, &e) || e.Code != "42501" {
				t.Fatal("expected real capability denial")
			}
		}
		var actual string
		_ = admin.QueryRow(ctx, query).Scan(&actual)
		if actual != baseline {
			t.Fatal("active A changed")
		}
		t.Log("six real role denials; serving A unchanged after every candidate; no admission/activation operation")
	})
	t.Run("P01ManifestCompatibility", func(t *testing.T) {
		output, err := exec.CommandContext(ctx, "/maps-ingest", "--root", "/fixtures", "--manifest", "p01-manifest.json", "--release", fmtRelease(200), "--format", "geojson", "--dsn-file", "/secrets/ingest_dsn", "--local-insecure").CombinedOutput()
		var reply result
		if json.Unmarshal(output, &reply) != nil || err != nil || reply.Status != "staged" {
			t.Fatalf("P01 manifest failed: %s", output)
		}
		var admitted bool
		var count int
		if err = admin.QueryRow(ctx, `SELECT production_admitted,feature_count FROM ingest.objects WHERE source_id='p01-compatible'`).Scan(&admitted, &count); err != nil || admitted || count != 1 {
			t.Fatal("invalid P01 candidate")
		}
	})
	peak, e1 := os.ReadFile("/sys/fs/cgroup/memory.peak")
	cap, e2 := os.ReadFile("/sys/fs/cgroup/memory.max")
	if e1 != nil || e2 != nil {
		t.Fatal("missing actual cgroup memory measurements")
	}
	t.Logf("worker_cgroup_memory_peak_bytes=%s worker_cgroup_memory_limit_bytes=%s", strings.TrimSpace(string(peak)), strings.TrimSpace(string(cap)))
}

func fmtRelease(n int) string {
	const digits = "0123456789abcdef"
	return "00000000-0000-4000-8000-0000000000" + string([]byte{digits[(n/16)%16], digits[n%16]})
}

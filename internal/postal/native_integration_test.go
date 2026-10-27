//go:build integration

package postal

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/server"
)

func TestNativePostalAPI(t *testing.T) {
	if os.Getenv("MAPS_POSTAL_FIXTURE") != "owned-disposable" {
		t.Fatal("use make postal-api-test")
	}
	duration := 100 * time.Second
	if os.Getenv("MAPS_POSTAL_EXPLORER") == "owned-disposable" {
		duration = 20 * time.Minute
	}
	ctx, cancel := context.WithTimeout(context.Background(), duration)
	defer cancel()
	raw, err := os.ReadFile("/secrets/operator_dsn")
	if err != nil {
		t.Fatal("operator file")
	}
	admin, err := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
	if err != nil {
		t.Fatal("operator unavailable")
	}
	defer admin.Close(context.Background())
	must := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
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
	baselineQuery := `SELECT json_agg(s ORDER BY id)::text FROM(SELECT id,revision,public.ST_AsEWKB(geom) geom FROM spatial.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM routing.engineering_fixtures UNION ALL SELECT id,revision,public.ST_AsEWKB(geom) FROM tiles_public.engineering_fixtures)s`
	var baseline string
	if err = admin.QueryRow(ctx, baselineQuery).Scan(&baseline); err != nil {
		t.Fatal(err)
	}
	raw, err = os.ReadFile("/secrets/spatial_dsn")
	if err != nil {
		t.Fatal("reader file")
	}
	cfg, err := pgxpool.ParseConfig(strings.TrimSpace(string(raw)))
	if err != nil {
		t.Fatal("reader config")
	}
	var sql string
	if err = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, cfg.ConnConfig.User, cfg.ConnConfig.Password).Scan(&sql); err != nil {
		t.Fatal(err)
	}
	must(sql)
	must(`GRANT maps_spatial TO ` + pgx.Identifier{cfg.ConnConfig.User}.Sanitize())
	cfg.MaxConns = 2
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		t.Fatal("pool")
	}
	defer pool.Close()
	const release = "00000000-0000-4000-8000-000000000701"
	const missing = "00000000-0000-4000-8000-000000000799"
	// Exercise the actual P04 adapter and staging implementation, then copy only
	// this owned synthetic batch using the operator. No promotion API is added.
	root, err := os.OpenRoot("/fixtures")
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	manifests := map[string]json.RawMessage{}
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		manifests[role], err = os.ReadFile("/fixtures/postal-" + role + "-manifest.json")
		if err != nil {
			t.Fatal(err)
		}
	}
	candidate, err := ingestion.ValidatePostal(ctx, root, manifests)
	if err != nil {
		t.Fatal(err)
	}
	if _, err = ingestion.StagePostal(ctx, admin, release, candidate); err != nil {
		t.Fatal(err)
	}
	must(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, release)
	must(`INSERT INTO spatial.postal_sources SELECT release_id,role,source_id,source_sha256,NULL,NULL FROM ingest.postal_sources WHERE release_id=$1`, release)
	must(`UPDATE spatial.postal_sources SET effective_at='2026-10-01T00:00:00Z',acquired_at='2026-10-02T00:00:00Z' WHERE release_id=$1 AND role='directory'`, release)
	must(`INSERT INTO spatial.postal_codes SELECT release_id,postal_code,status,directory_present,postal_code<>'456789' FROM ingest.postal_codes WHERE release_id=$1`, release)
	must(`INSERT INTO spatial.postal_offices SELECT release_id,postal_code,source_office_id,original_record FROM ingest.postal_offices WHERE release_id=$1`, release)
	must(`INSERT INTO spatial.postal_boundaries SELECT release_id,postal_code,array_agg(source_feature_id ORDER BY source_feature_id),public.ST_Multi(public.ST_CollectionExtract(public.ST_Collect(canonical),3)) FROM ingest.postal_boundaries WHERE release_id=$1 GROUP BY release_id,postal_code`, release)
	must(`INSERT INTO spatial.postal_coverage SELECT release_id,region_id,purpose,canonical FROM ingest.postal_coverage WHERE release_id=$1`, release)
	store, _ := New(pool, release, true)
	if os.Getenv("MAPS_POSTAL_EXPLORER") == "owned-disposable" {
		serveExplorerFixture(t, ctx, admin, store)
		return
	}
	h := Handler(store)
	srv := httptest.NewTLSServer(server.Handler("spatial", h))
	defer srv.Close()
	client := srv.Client()
	observations := []map[string]any{}
	defer func() {
		if e := os.WriteFile("/results/http.json", mustJSON(observations), 0600); e != nil {
			t.Error(e)
		}
	}()
	request := func(t *testing.T, path string, status int, code string) map[string]any {
		t.Helper()
		resp, e := client.Get(srv.URL + path)
		if e != nil {
			t.Fatal(e)
		}
		defer resp.Body.Close()
		var data map[string]any
		if json.NewDecoder(resp.Body).Decode(&data) != nil {
			t.Fatal("invalid JSON")
		}
		observations = append(observations, map[string]any{"path": path, "status": resp.StatusCode, "body": data, "cache_control": resp.Header.Get("Cache-Control"), "etag": resp.Header.Get("ETag"), "content_type": resp.Header.Get("Content-Type"), "request_id": resp.Header.Get("X-Request-ID")})
		if resp.StatusCode != status {
			t.Fatalf("%s status=%d body=%v", path, resp.StatusCode, data)
		}
		if code != "" {
			if data["error"].(map[string]any)["code"] != code {
				t.Fatalf("want %s body=%v", code, data)
			}
		}
		if resp.Header.Get("Cache-Control") != "no-store" {
			t.Fatal("unversioned cache")
		}
		return data
	}
	base := "/api/v1/countries/IN/postal-codes/"
	t.Run("KnownCodeOfficesAndProvenance", func(t *testing.T) {
		data := request(t, base+"123456", 200, "")
		if data["postal_code"] != "123456" || data["status"] != "active" || len(data["offices"].([]any)) != 2 || data["geometry_available"] != true {
			t.Fatal(data)
		}
		r := data["release"].(map[string]any)
		if r["directory_release_id"] != release || r["boundary_release_id"] != release || r["source_kind"] != "synthetic" {
			t.Fatal(r)
		}
		sources := r["sources"].([]any)
		for _, s := range sources {
			v := s.(map[string]any)
			if len(v["sha256"].(string)) != 64 {
				t.Fatal(v)
			}
			if v["role"] == "directory" {
				if v["effective_at"] != "2026-10-01T00:00:00Z" || v["acquired_at"] != "2026-10-02T00:00:00Z" {
					t.Fatal(v)
				}
			} else if v["effective_at"] != nil {
				t.Fatal("unknown date invented")
			}
		}
	})
	t.Run("MalformedVersusUnknownAndDirectoryCompleteness", func(t *testing.T) {
		for _, p := range []string{"12345", "1234567", "12345a", "%20123456", "123456%20", "123%20456"} {
			request(t, base+p, 400, "MALFORMED_REQUEST")
		}
		request(t, base+"999999", 404, "UNKNOWN_POSTAL_CODE")
		must(`UPDATE spatial.postal_releases SET directory_complete=false WHERE id=$1`, release)
		request(t, base+"999999", 409, "INCOMPLETE_DATASET")
		must(`UPDATE spatial.postal_releases SET directory_complete=true WHERE id=$1`, release)
		must(`INSERT INTO spatial.postal_codes VALUES($1,'012345','unknown',true,true)`, release)
		data := request(t, base+"012345", 200, "")
		if data["postal_code"] != "012345" {
			t.Fatal("code normalized")
		}
	})
	t.Run("MissingIncompleteAndCompleteEmptyAreDistinct", func(t *testing.T) {
		data := request(t, base+"345678", 200, "")
		if data["state"] != "GEOMETRY_UNAVAILABLE" || data["status"] != "special" {
			t.Fatal(data)
		}
		request(t, base+"345678/geometry", 404, "GEOMETRY_UNAVAILABLE")
		request(t, base+"345678/neighbors", 409, "GEOMETRY_UNAVAILABLE")
		data = request(t, base+"456789", 200, "")
		if data["state"] != "INCOMPLETE_DATASET" {
			t.Fatal(data)
		}
		request(t, base+"456789/neighbors", 409, "INCOMPLETE_DATASET")
		request(t, base+"123456/neighbors", 503, "ADJACENCY_UNAVAILABLE")
		must(`INSERT INTO spatial.postal_graphs VALUES($1,$1,$1,'manual-read-fixture-v1')`, release)
		must(`INSERT INTO spatial.postal_relationships SELECT $1,'123456','234567','EDGE_NEIGHBOUR',public.ST_Length(public.ST_GeomFromText('LINESTRING(4 0,4 4)',4326)::public.geography)`, release)
		data = request(t, base+"567890/neighbors", 200, "")
		if data["state"] != "COMPLETE_EMPTY" || data["complete"] != true || len(data["neighbors"].([]any)) != 0 {
			t.Fatal(data)
		}
		must(`UPDATE spatial.postal_graphs SET boundary_release_id=$2 WHERE release_id=$1`, release, missing)
		request(t, base+"567890/neighbors", 409, "RELEASE_MISMATCH")
		must(`UPDATE spatial.postal_graphs SET boundary_release_id=$1 WHERE release_id=$1`, release)
	})
	t.Run("CanonicalPartsHolesAndPrecision", func(t *testing.T) {
		data := request(t, base+"123456/geometry", 200, "")
		geom := data["geometry"].(map[string]any)
		coords := geom["coordinates"].([]any)
		if geom["type"] != "MultiPolygon" || len(coords) != 2 || len(coords[0].([]any)) != 2 {
			t.Fatal("parts/holes lost")
		}
		n := coords[0].([]any)[0].([]any)[1].([]any)[0].(float64)
		if n != 4.000000000123456 {
			t.Fatalf("precision changed %.17g", n)
		}
		if data["properties"].(map[string]any)["boundary_release_id"] != release {
			t.Fatal("geometry identity")
		}
	})
	t.Run("PointInteriorSharedEdgeHoleIslandAndCoverage", func(t *testing.T) {
		raw, e := os.ReadFile("/fixtures/oracle.json")
		if e != nil {
			t.Fatal(e)
		}
		var oracle struct {
			Points []struct {
				Lon, Lat float64
				State    string
				Codes    []string
				Boundary bool
			}
		}
		if json.Unmarshal(raw, &oracle) != nil {
			t.Fatal("oracle")
		}
		// Any declared incomplete code prevents even an unrelated no-match from
		// claiming completeness. The full fixture below explicitly clears that flag.
		data := request(t, base+"at-point?lon=11&lat=11", 200, "")
		if data["state"] != "INCOMPLETE_DATASET" {
			t.Fatal("incomplete code hidden by complete release flag")
		}
		must(`UPDATE spatial.postal_codes SET dataset_complete=true WHERE release_id=$1 AND postal_code='456789'`, release)
		for _, p := range oracle.Points {
			if p.State == "INCOMPLETE_DATASET" {
				must(`UPDATE spatial.postal_codes SET dataset_complete=false WHERE release_id=$1 AND postal_code='456789'`, release)
			}
			data := request(t, fmt.Sprintf("%sat-point?lon=%.16g&lat=%.16g", base, p.Lon, p.Lat), 200, "")
			matches := data["matches"].([]any)
			if data["state"] != p.State || len(matches) != len(p.Codes) {
				t.Fatalf("point %+v result %v", p, data)
			}
			for i, m := range matches {
				v := m.(map[string]any)
				if v["postal_code"] != p.Codes[i] || v["country_iso"] != "IN" || v["on_boundary"] != p.Boundary {
					t.Fatal(v)
				}
			}
			if data["ambiguous"] != (len(p.Codes) > 1) {
				t.Fatal(data)
			}
			if p.State == "INCOMPLETE_DATASET" {
				must(`UPDATE spatial.postal_codes SET dataset_complete=true WHERE release_id=$1 AND postal_code='456789'`, release)
			}
		}
		request(t, "/api/v1/postal-codes/at-point?lon=1&lat=1", 200, "")
		must(`UPDATE spatial.postal_releases SET boundary_complete=false WHERE id=$1`, release)
		data = request(t, base+"at-point?lon=11&lat=11", 200, "")
		if data["state"] != "INCOMPLETE_DATASET" {
			t.Fatal("partial became complete empty")
		}
		must(`UPDATE spatial.postal_releases SET boundary_complete=true WHERE id=$1`, release)
		must(`UPDATE spatial.postal_codes SET dataset_complete=false WHERE release_id=$1 AND postal_code='456789'`, release)
	})
	t.Run("ReleaseGatesAndDependenciesFailClosed", func(t *testing.T) {
		request(t, base+"123456?release_id="+missing, 409, "RELEASE_MISMATCH")
		request(t, "/api/v1/countries/US/postal-codes/123456", 404, "UNSUPPORTED_COUNTRY")
		blocked, _ := New(pool, release, false)
		w := httptest.NewRecorder()
		Handler(blocked).ServeHTTP(w, httptest.NewRequest("GET", base+"123456", nil))
		if w.Code != 503 || !strings.Contains(w.Body.String(), "DATA_RELEASE_UNAVAILABLE") {
			t.Fatal(w.Body.String())
		}
		absent, _ := New(pool, missing, true)
		w = httptest.NewRecorder()
		Handler(absent).ServeHTTP(w, httptest.NewRequest("GET", base+"123456", nil))
		if w.Code != 503 {
			t.Fatal(w.Code)
		}
		must(`DELETE FROM spatial.postal_sources WHERE release_id=$1 AND role='coverage'`, release)
		request(t, base+"123456", 503, "DATA_RELEASE_UNAVAILABLE")
		must(`INSERT INTO spatial.postal_sources SELECT release_id,role,source_id,source_sha256,NULL,NULL FROM ingest.postal_sources WHERE release_id=$1 AND role='coverage'`, release)
		// Database access denial is a real dependency fault, not empty data.
		must(`REVOKE SELECT ON spatial.postal_codes FROM maps_spatial`)
		request(t, base+"123456", 503, "POSTAL_UNAVAILABLE")
		must(`GRANT SELECT ON spatial.postal_codes TO maps_spatial`)
		request(t, base+"123456", 200, "")
	})
	t.Run("ReadRoleCannotWritePublishOrReadPrivateSources", func(t *testing.T) {
		conn, e := pool.Acquire(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer conn.Release()
		for _, table := range []string{"postal_releases", "postal_sources", "postal_codes", "postal_offices", "postal_boundaries", "postal_coverage", "postal_graphs", "postal_relationships"} {
			for _, verb := range []string{"INSERT INTO spatial." + table + " DEFAULT VALUES", "UPDATE spatial." + table + " SET release_id=release_id WHERE false", "DELETE FROM spatial." + table + " WHERE false", "TRUNCATE spatial." + table} {
				if table == "postal_releases" {
					verb = strings.ReplaceAll(verb, "release_id=release_id", "id=id")
				}
				_, e = conn.Exec(ctx, verb)
				var pgerr interface{ SQLState() string }
				if !errors.As(e, &pgerr) || pgerr.SQLState() != "42501" {
					t.Fatalf("permission boundary: %s %v", verb, e)
				}
			}
		}
		for _, table := range []string{"ingest.postal_sources", "routing.engineering_fixtures"} {
			if _, e = conn.Exec(ctx, "SELECT * FROM "+table+" LIMIT 1"); e == nil {
				t.Fatal("private source visible")
			}
		}
	})
	t.Run("InclusiveOfficeLimitAndCancellation", func(t *testing.T) {
		for _, count := range []int{127, 128, 129} {
			must(`INSERT INTO spatial.postal_offices SELECT $1,'567890','bounded-'||n,jsonb_build_object('source_office_id','bounded-'||n,'postal_code','567890','name','Synthetic bounded','status','unknown') FROM generate_series(1,$2) n`, release, count)
			status, code := 200, ""
			if count == 129 {
				status, code = 422, "TOO_COMPLEX"
			}
			request(t, base+"567890", status, code)
			must(`DELETE FROM spatial.postal_offices WHERE release_id=$1 AND postal_code='567890'`, release)
		}
		cancelled, stop := context.WithCancel(ctx)
		stop()
		if _, e := store.Lookup(cancelled, "123456"); e == nil {
			t.Fatal("cancelled request succeeded")
		}
		request(t, base+"123456", 200, "")
	})
	t.Run("PinnedReadSnapshotAndCandidatePreservation", func(t *testing.T) {
		_, e := store.read(ctx, func(ctx context.Context, tx pgx.Tx, r Release) (any, error) {
			// Independent connection mutates only the owned fixture to model an operator
			// change while this transaction is open. Repeatable-read must retain A.
			must(`UPDATE spatial.postal_codes SET status='retired' WHERE release_id=$1 AND postal_code='123456'`, release)
			c, e := loadCode(ctx, tx, r, "123456")
			if e != nil || c.Status != "active" {
				t.Fatal("mixed snapshot")
			}
			return c, e
		})
		if e != nil {
			t.Fatal(e)
		}
		must(`UPDATE spatial.postal_codes SET status='active' WHERE release_id=$1 AND postal_code='123456'`, release)
		var actual string
		if e = admin.QueryRow(ctx, baselineQuery).Scan(&actual); e != nil || actual != baseline {
			t.Fatal("existing rows changed")
		}
		var admitted bool
		if e = admin.QueryRow(ctx, `SELECT production_admitted FROM ingest.postal_batches WHERE release_id=$1`, release).Scan(&admitted); e != nil || admitted {
			t.Fatal("candidate promoted")
		}
	})
	if os.Getenv("MAPS_POSTAL_CACHE_FIXTURE") == "owned-disposable" {
		runCacheNative(t, ctx, admin, pool, store)
	}
	if e := os.WriteFile("/results/http.json", mustJSON(observations), 0600); e != nil {
		t.Fatal(e)
	}
	t.Logf("retained_http_observations=%d synthetic_only=true", len(observations))
}
func mustJSON(v any) []byte {
	b, e := json.MarshalIndent(v, "", "  ")
	if e != nil {
		panic(e)
	}
	return append(b, '\n')
}

//go:build integration

package discovery

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"net/http/httptest"
	"net/url"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/searchindex"
)

func TestNativeDiscovery(t *testing.T) {
	if os.Getenv("MAPS_DISCOVERY_FIXTURE") != "owned-disposable" {
		t.Fatal("use python3 scripts/discovery/probe.py")
	}
	budget := 80 * time.Second
	if os.Getenv("MAPS_DISCOVERY_QUALITY") == "owned-disposable" {
		budget = 140 * time.Second
	}
	if os.Getenv("MAPS_SEARCH_BROWSER") == "owned-disposable" {
		budget = 50 * time.Minute
	}
	ctx, cancel := context.WithTimeout(context.Background(), budget)
	defer cancel()
	admin, e := pgx.Connect(ctx, "host=/var/run/postgresql user=nominatim dbname=maps sslmode=disable")
	if e != nil {
		t.Fatal(e)
	}
	defer admin.Close(context.Background())
	must := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	if e = database.Bootstrap(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Migrate(ctx, admin); e != nil {
		t.Fatal(e)
	}
	if _, e = database.Fixtures(ctx, admin, true); e != nil {
		t.Fatal(e)
	}
	must(`GRANT maps_spatial TO "www-data"`)
	root, e := os.OpenRoot("/acquired")
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	index, e := os.OpenRoot("/candidate")
	if e != nil {
		t.Fatal(e)
	}
	defer index.Close()
	m, _ := os.ReadFile("/acquired/source-manifest.json")
	cfg, _ := os.ReadFile("/acquired/osm-config.json")
	input, e := ingestion.ValidateOSM(ctx, root, m, cfg)
	if e != nil {
		t.Fatal(e)
	}
	const release = "00000000-0000-4000-8000-000000001101"
	const second = "00000000-0000-4000-8000-000000001102"
	if e = ingestion.StageOSM(ctx, admin, release, input); e != nil {
		t.Fatal(e)
	}
	// Clearly labelled structural postal read models, separate from P04 source
	// admission. Their fixture bytes/hash are retained by the runner.
	coverage, e := os.ReadFile("/acquired/coverage.json")
	if e != nil {
		t.Fatal(e)
	}
	sourceHash := digest.Hex(coverage)
	must(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, release)
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		must(`INSERT INTO spatial.postal_sources VALUES($1,$2,$3,$4,NULL,NULL)`, release, role, "synthetic-discovery-"+role, sourceHash)
	}
	must(`INSERT INTO spatial.postal_coverage VALUES($1,'fixture','product_supported',public.ST_SetSRID(public.ST_GeomFromGeoJSON($2),4326))`, release, string(coverage))
	must(`INSERT INTO spatial.postal_codes VALUES($1,'012345','active',true,true),($1,'012346','active',true,true)`, release)
	must(`INSERT INTO spatial.postal_boundaries SELECT $1,'012345',ARRAY['fixture'],canonical FROM spatial.postal_coverage WHERE release_id=$1`, release)
	manifest, e := searchindex.Verify(ctx, index)
	if e != nil {
		t.Fatal(e)
	}
	pool, e := pgxpool.New(ctx, "host=/var/run/postgresql user=www-data dbname=maps sslmode=disable pool_max_conns=2")
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	key := bytes.Repeat([]byte{42}, 32)
	store, e := New(pool, release, manifest.Release, key)
	if e != nil {
		t.Fatal(e)
	}
	post, e := postal.New(pool, release, true)
	if e != nil {
		t.Fatal(e)
	}
	t.Run("AcquiredProjectionSnapshotContextNoClobber", func(t *testing.T) {
		if e := BuildCandidate(ctx, admin, release, release, input, index); e != nil {
			t.Fatal(e)
		}
		if e := BuildCandidate(ctx, admin, release, release, input, index); e == nil {
			t.Fatal("clobber accepted")
		}
		copy := *input
		copy.Source.SHA256 = strings.Repeat("a", 64)
		if e := BuildCandidate(ctx, admin, second, release, &copy, index); e == nil {
			t.Fatal("source mismatch accepted")
		}
		if e := BuildCandidate(ctx, admin, second, release, input, index); e != nil {
			t.Fatal(e)
		}
	})
	t.Run("PinnedReadModelRejectsChangedSourceFields", func(t *testing.T) {
		binding, err := store.Binding(ctx)
		if err != nil {
			t.Fatal(err)
		}
		pinned, err := store.WithBinding(binding)
		if err != nil {
			t.Fatal(err)
		}
		if _, err = pinned.Detail(ctx, "osm:node:101"); err != nil {
			t.Fatal("Pinned current model refused", err)
		}
		var original *string
		if err = admin.QueryRow(ctx, `SELECT name FROM spatial.discovery_features WHERE release_id=$1 AND feature_id='osm:node:101'`, release).Scan(&original); err != nil {
			t.Fatal(err)
		}
		must(`UPDATE spatial.discovery_features SET name='Changed synthetic field' WHERE release_id=$1 AND feature_id='osm:node:101'`, release)
		defer must(`UPDATE spatial.discovery_features SET name=$2 WHERE release_id=$1 AND feature_id='osm:node:101'`, release, original)
		_, err = pinned.Detail(ctx, "osm:node:101")
		var issue *Issue
		if !errors.As(err, &issue) || issue.Status != 409 {
			t.Fatal("Changed read model passed its pinned context", err)
		}
	})
	service := Service{Store: store, Postal: post, Native: Native{Root: index, Expected: manifest.Release}}
	var logs bytes.Buffer
	telemetry := httpapi.NewTelemetry("spatial", &logs)
	srv := httptest.NewTLSServer(telemetry.Wrap(Handler(service)))
	defer srv.Close()
	client := srv.Client()
	observations := []map[string]any{}
	request := func(t *testing.T, path string, status int, want string) map[string]any {
		t.Helper()
		res, e := client.Get(srv.URL + path)
		if e != nil {
			t.Fatal(e)
		}
		defer res.Body.Close()
		var body map[string]any
		if e = json.NewDecoder(res.Body).Decode(&body); e != nil {
			t.Fatal(e)
		}
		observations = append(observations, map[string]any{"path": path, "status": res.StatusCode, "body": body, "cache_control": res.Header.Get("Cache-Control")})
		if res.StatusCode != status {
			t.Fatalf("%s want %d got %d %v", path, status, res.StatusCode, body)
		}
		if want != "" && body["error"].(map[string]any)["code"] != want {
			t.Fatal(body)
		}
		if res.Header.Get("Cache-Control") != "private, no-store" {
			t.Fatal(res.Header)
		}
		return body
	}
	defer func() {
		b, _ := json.MarshalIndent(observations, "", "  ")
		if e := os.WriteFile("/results/http.json", b, 0600); e != nil {
			t.Error(e)
		}
		if e := os.WriteFile("/results/telemetry.jsonl", logs.Bytes(), 0600); e != nil {
			t.Error(e)
		}
	}()
	t.Run("ExactDispatchPostalStatesAndOutageIndependence", func(t *testing.T) {
		b := request(t, "/api/v1/search?q=012345", 200, "")
		if b["postal"].(map[string]any)["postal_code"] != "012345" {
			t.Fatal(b)
		}
		b = request(t, "/api/v1/search?q="+url.QueryEscape(" 012345 "), 200, "")
		if b["postal"].(map[string]any)["postal_code"] != "012345" {
			t.Fatal("PIN whitespace or leading zero changed")
		}
		for _, q := range []string{"pin:12345", "pin:12345a", "pin:1234567"} {
			request(t, "/api/v1/search?q="+url.QueryEscape(q), 400, "INVALID_PIN")
		}
		b = request(t, "/api/v1/search?q=012346", 200, "")
		if b["postal"].(map[string]any)["state"] != "GEOMETRY_UNAVAILABLE" {
			t.Fatal(b)
		}
		request(t, "/api/v1/search?q=999999", 404, "UNKNOWN_POSTAL_CODE")
		request(t, "/api/v1/search?q=77.6,12.98", 400, "AMBIGUOUS_COORDINATES")
		request(t, "/api/v1/search?q=lonlat:77.6,12.98", 200, "")
		for _, q := range []string{"latlon:12.98,77.6", " lonlat:+77.6, 12.98 "} {
			request(t, "/api/v1/search?q="+url.QueryEscape(q), 200, "")
		}
		for _, c := range []struct {
			q        string
			lon, lat float64
		}{{"lonlat:-180,-90", -180, -90}, {"lonlat:180,90", 180, 90}} {
			value := request(t, "/api/v1/search?q="+url.QueryEscape(c.q), 200, "")
			location := value["location"].(map[string]any)
			if location["lon"] != c.lon || location["lat"] != c.lat || value["postal"].(map[string]any)["state"] != "OUT_OF_COVERAGE" {
				t.Fatal("coordinate parsing and coverage were conflated")
			}
		}
		request(t, "/api/v1/search?q=lonlat:12.98,177.6", 422, "INVALID_COORDINATES")
		request(t, "/api/v1/search?q=content:private", 503, "PRIVATE_SEARCH_UNAVAILABLE")
		nativeOff := service
		nativeOff.Native = Native{}
		if _, e := nativeOff.Search(ctx, "012345", 10); e != nil {
			t.Fatal(e)
		}
		if _, e := nativeOff.Search(ctx, "lonlat:77.6,12.98", 10); e != nil {
			t.Fatal(e)
		}
		_, e := nativeOff.Search(ctx, "place:Test Cafe", 10)
		code(t, e, "SEARCH_UNAVAILABLE")
	})
	t.Run("NativeForwardReverseAndOwnedFeatureIntersection", func(t *testing.T) {
		b := request(t, "/api/v1/search?q="+url.QueryEscape("address:Meridian Test Library"), 200, "")
		fs := b["features"].([]any)
		if len(fs) != 1 || fs[0].(map[string]any)["id"] != "osm:node:102" {
			t.Fatal(b)
		}
		b = request(t, "/api/v1/reverse?lon=77.61&lat=12.98", 200, "")
		if len(b["features"].([]any)) != 1 {
			t.Fatal(b)
		}
		request(t, "/api/v1/reverse?lon=78&lat=13", 422, "OUT_OF_COVERAGE")
		b = request(t, "/api/v1/search?q="+url.QueryEscape("Outside Test Cafe"), 200, "")
		if len(b["features"].([]any)) != 0 {
			t.Fatal("outside engine result admitted", b)
		}
	})
	t.Run("StableTypedDetailsMissingOptionalFields", func(t *testing.T) {
		for _, id := range []string{"osm:node:101", "osm:way:101", "osm:relation:101"} {
			b := request(t, "/api/v1/features/"+id, 200, "")
			if b["features"].([]any)[0].(map[string]any)["id"] != id {
				t.Fatal(b)
			}
		}
		b := request(t, "/api/v1/features/osm:node:103", 200, "")
		f := b["features"].([]any)[0].(map[string]any)
		if f["name"] != nil || len(f["address"].(map[string]any)) != 0 {
			t.Fatal(b)
		}
		request(t, "/api/v1/features/osm:node:99999", 404, "FEATURE_NOT_FOUND")
		request(t, "/api/v1/features/osm:node:101?properties=private", 400, "MALFORMED_REQUEST")
		request(t, "/api/v1/features/osm:node:101?role=admin", 400, "MALFORMED_REQUEST")
		request(t, "/api/v1/features/osm:node:110", 422, "OUT_OF_COVERAGE")
	})
	base := "/api/v1/pois?category=amenity:cafe&bbox=77.59,12.97,77.62,12.99&limit=1"
	t.Run("BoundedCategoryPaginationCursorReleaseIsolation", func(t *testing.T) {
		path := base
		seen := []string{}
		var token string
		for i := 0; i < 10; i++ {
			b := request(t, path, 200, "")
			if b["release"].(map[string]any)["release_id"] != release {
				t.Fatal("page escaped pinned release")
			}
			if i == 0 {
				// Change the separately owned, unpublished candidate projection
				// between pages. This is not source admission or an active update.
				must(`DELETE FROM spatial.discovery_features WHERE release_id=$1 AND feature_id='osm:node:103'`, second)
				var remaining int
				if e := admin.QueryRow(ctx, `SELECT count(*) FROM spatial.discovery_features WHERE release_id=$1 AND feature_id='osm:node:103'`, second).Scan(&remaining); e != nil || remaining != 0 {
					t.Fatal("candidate fixture did not change")
				}
			}
			for _, f := range b["features"].([]any) {
				seen = append(seen, f.(map[string]any)["id"].(string))
			}
			if b["exhaustive"] != false {
				t.Fatal(b)
			}
			if b["next_cursor"] == nil {
				break
			}
			token = b["next_cursor"].(string)
			path = base + "&cursor=" + url.QueryEscape(token)
		}
		expected := "osm:node:101,osm:node:103,osm:node:104,osm:way:101"
		if os.Getenv("MAPS_DISCOVERY_QUALITY") == "owned-disposable" {
			expected = "osm:node:101,osm:node:103,osm:node:104,osm:node:601,osm:way:101"
		}
		if strings.Join(seen, ",") != expected {
			t.Fatal(seen)
		}
		pagination, _ := json.Marshal(map[string]any{"pinned_release": release, "candidate_release": second, "unpublished_fixture_mutation": map[string]any{"removed_feature": "osm:node:103", "remaining": 0, "source_admitted": false}, "seen": seen, "expected_ordered_ids": expected})
		if e := os.WriteFile("/results/pagination.json", pagination, 0600); e != nil {
			t.Fatal("retain pagination observation")
		}
		request(t, base+"&cursor="+url.QueryEscape(token[:len(token)-4]+"xxxx"), 400, "INVALID_CURSOR")
		q := POIQuery{Category: "amenity:cafe", BBox: &[4]float64{77.59, 12.97, 77.62, 12.99}, Limit: 1, Cursor: token}
		other, _ := New(pool, second, manifest.Release, key)
		_, e := other.POIs(ctx, q)
		code(t, e, "STALE_SEARCH_CONTEXT")
		q.Limit = 2
		_, e = store.POIs(ctx, q)
		code(t, e, "STALE_SEARCH_CONTEXT")
		request(t, "/api/v1/pois?category=all&bbox=77.59,12.97,77.62,12.99", 400, "UNSUPPORTED_CATEGORY")
		request(t, "/api/v1/pois?category=amenity::cafe&bbox=77.59,12.97,77.62,12.99", 400, "UNSUPPORTED_CATEGORY")
		request(t, "/api/v1/pois?category=amenity:cafe&bbox=0,0,1,1", 422, "TOO_COMPLEX")
		request(t, "/api/v1/pois?category=amenity:cafe&lon=77.6&lat=12.98&radius_m=25001", 422, "TOO_COMPLEX")
		request(t, "/api/v1/pois?category=amenity:cafe&lon=77.6&lat=12.98&radius_m=25000&limit=50", 200, "")
		request(t, "/api/v1/pois?category=amenity:cafe&lon=77.6&lat=12.98&radius_m=1000&limit=51", 422, "TOO_COMPLEX")
		request(t, "/api/v1/pois?category=amenity:cafe&bbox=77,12.98,78,12.981", 200, "")
		request(t, "/api/v1/pois?category=amenity:cafe&bbox=77,12.98,78.000001,12.981", 422, "TOO_COMPLEX")
		request(t, "/api/v1/pois?category=amenity:cafe&bbox=77.6,12.5,77.601,13.5", 200, "")
		request(t, "/api/v1/pois?category=amenity:cafe&bbox=77.6,12.5,77.601,13.500001", 422, "TOO_COMPLEX")
		var areas struct {
			Cases []struct {
				BBox   [4]float64 `json:"bbox"`
				Status int        `json:"expected_status"`
			} `json:"cases"`
		}
		raw, e := os.ReadFile("/acquired/bbox-areas.json")
		if e != nil || json.Unmarshal(raw, &areas) != nil || len(areas.Cases) != 3 {
			t.Fatal("independent area oracle missing")
		}
		for _, c := range areas.Cases {
			code := ""
			if c.Status != 200 {
				code = "TOO_COMPLEX"
			}
			request(t, fmt.Sprintf("/api/v1/pois?category=amenity:cafe&bbox=%.17g,%.17g,%.17g,%.17g", c.BBox[0], c.BBox[1], c.BBox[2], c.BBox[3]), c.Status, code)
		}
		if e := os.WriteFile("/results/bbox-areas.json", raw, 0600); e != nil {
			t.Fatal("retain area oracle")
		}
	})
	t.Run("MetricRadiusIndependentGeodesicAndCoverageFiltering", func(t *testing.T) {
		var oracle struct {
			Distance float64 `json:"distance_m"`
		}
		b, e := os.ReadFile("/acquired/distance.json")
		if e != nil || json.Unmarshal(b, &oracle) != nil {
			t.Fatal("oracle missing")
		}
		q := POIQuery{Category: "amenity:cafe", Center: &[2]float64{77.6, 12.98}, Radius: 1000, Limit: 50}
		v, e := store.POIs(ctx, q)
		if e != nil {
			t.Fatal(e)
		}
		page := v.(Page)
		found := false
		for _, f := range page.Features {
			if f.ID == "osm:node:103" {
				found = true
				if f.Distance == nil || *f.Distance < oracle.Distance-0.001 || *f.Distance > oracle.Distance+0.001 {
					t.Fatal(f.Distance, oracle.Distance)
				}
			}
		}
		if !found {
			t.Fatal(page)
		}
		for _, delta := range []float64{-0.01, 0, 0.01} {
			q.Radius = oracle.Distance + delta
			v, e = store.POIs(ctx, q)
			if e != nil {
				t.Fatal(e)
			}
			found = false
			for _, f := range v.(Page).Features {
				if f.ID == "osm:node:103" {
					found = true
				}
			}
			if found != (delta >= 0) {
				t.Fatalf("radius delta=%v found=%v", delta, found)
			}
		}
		b, _ = json.Marshal(map[string]any{"independent_geographiclib_m": oracle.Distance, "observed_features": page.Features, "boundary_allowance_m": 0.001, "tested_radius_delta_m": []float64{-0.01, 0, 0.01}})
		if e := os.WriteFile("/results/radius.json", b, 0600); e != nil {
			t.Fatal(e)
		}
	})
	t.Run("NativeReadonlyCancellationAndRecovery", func(t *testing.T) {
		for _, sql := range []string{`DELETE FROM spatial.discovery_features`, `UPDATE spatial.discovery_releases SET source_id='forged'`, `SELECT * FROM ingest.osm_batches`, `SET ROLE maps_migrator`} {
			if _, e := pool.Exec(ctx, sql); e == nil {
				t.Fatal("reader accepted", sql)
			}
		}
		c, cancel := context.WithCancel(ctx)
		cancel()
		if _, e := store.Detail(c, "osm:node:101"); e == nil {
			t.Fatal("cancelled SQL succeeded")
		}
		if _, e := store.Detail(ctx, "osm:node:101"); e != nil {
			t.Fatal("capacity not recovered", e)
		}
		lock, e := admin.Begin(ctx)
		if e != nil {
			t.Fatal(e)
		}
		if _, e = lock.Exec(ctx, `LOCK spatial.discovery_features IN ACCESS EXCLUSIVE MODE`); e != nil {
			t.Fatal(e)
		}
		c, stop := context.WithTimeout(ctx, 50*time.Millisecond)
		_, e = store.Detail(c, "osm:node:101")
		stop()
		if e == nil {
			t.Fatal("blocked SQL ignored cancellation")
		}
		if e = lock.Rollback(ctx); e != nil {
			t.Fatal(e)
		}
		if _, e = store.Detail(ctx, "osm:node:101"); e != nil {
			t.Fatal("blocked SQL did not release capacity", e)
		}
		var super bool
		if e := pool.QueryRow(ctx, `SELECT rolsuper FROM pg_roles WHERE rolname=current_user`).Scan(&super); e != nil || super {
			t.Fatal("runtime superuser", e)
		}
		wrong, _ := New(pool, release, "sha256:"+strings.Repeat("a", 64), key)
		_, e = wrong.Detail(ctx, "osm:node:101")
		code(t, e, "STALE_SEARCH_CONTEXT")
	})
	t.Run("BoundedMixedLoadAndCancellationDistributions", func(t *testing.T) { nativeMixedLoad(t, ctx, admin, pool, service) })
	t.Run("HTTPSControlsPrivacyAndUnavailableStates", func(t *testing.T) {
		for _, q := range []string{"name' OR 1=1 --", "<script>alert(1)</script>", "%%%"} {
			request(t, "/api/v1/search?q="+url.QueryEscape(q), 200, "")
		}
		request(t, "/api/v1/search?q="+strings.Repeat("a", 129), 422, "TOO_COMPLEX")
		request(t, "/api/v1/search?q="+url.QueryEscape(strings.Repeat("é", 65)), 422, "TOO_COMPLEX")
		request(t, "/api/v1/search?q="+url.QueryEscape("nul\x00query"), 400, "INVALID_QUERY")
		request(t, "/api/v1/search?q="+url.QueryEscape(strings.Repeat("%", 128)), 200, "")
		request(t, "/api/v1/search?q=x&q=y", 400, "MALFORMED_REQUEST")
		request(t, "/api/v1/search?q=x&url=http://evil", 400, "MALFORMED_REQUEST")
		request(t, "/api/v1/search?q="+url.QueryEscape("place:Test Cafe"), 200, "")
		for _, secret := range []string{"Meridian", "77.6", "012345", "script", "OR 1=1"} {
			if strings.Contains(logs.String(), secret) {
				t.Fatal("raw query/location in ordinary logs")
			}
		}
		var count int
		if e := admin.QueryRow(ctx, `SELECT count(*) FROM spatial.discovery_features WHERE release_id=$1`, release).Scan(&count); e != nil || count != len(input.Public) {
			t.Fatal(fmt.Sprint(count), e)
		}
		if errors.Is(ctx.Err(), context.DeadlineExceeded) {
			t.Fatal("test timed out")
		}
	})
	if os.Getenv("MAPS_DISCOVERY_POLICY") == "owned-disposable" {
		testNativePolicy(t, ctx, admin, pool, input, index, service, request)
	}
	if os.Getenv("MAPS_DISCOVERY_QUALITY") == "owned-disposable" {
		testNativeEnglish(t, ctx, input, index, service)
	}
	if os.Getenv("MAPS_SEARCH_BROWSER") == "owned-disposable" && !t.Failed() {
		testNativeSearchBrowser(t, ctx, input, index, service)
	}

}

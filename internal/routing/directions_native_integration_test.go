//go:build integration

package routing

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"io"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/routinggraph"
	"math"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestNativeDirections(t *testing.T) {
	if os.Getenv("MAPS_DIRECTIONS_FIXTURE") != "owned-disposable" {
		t.Skip("owned native fixture only")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 50*time.Minute)
	defer cancel()
	graphRoot, e := os.OpenRoot("/fixtures/g4")
	if e != nil {
		t.Fatal(e)
	}
	defer graphRoot.Close()
	type engineArtifact struct {
		name string
		data []byte
	}
	var captureLock sync.Mutex
	var captured []engineArtifact
	var captureBytes int
	capture := func(name string, data []byte) bool {
		captureLock.Lock()
		defer captureLock.Unlock()
		if captureBytes+len(data) > 64<<20 {
			return false
		}
		captureBytes += len(data)
		captured = append(captured, engineArtifact{name, append([]byte(nil), data...)})
		return true
	}
	defer func() {
		captureLock.Lock()
		defer captureLock.Unlock()
		for _, a := range captured {
			if e := os.WriteFile("/results/engine/"+a.name, a.data, 0600); e != nil {
				t.Error("engine evidence write failed")
			}
		}
	}()
	var sequence atomic.Int32
	var delayNext atomic.Bool
	var stopNext atomic.Bool
	var holding atomic.Bool
	var cancelled atomic.Int32
	var apiCancelled atomic.Int32
	_ = os.MkdirAll("/results/engine", 0700)
	proxy := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		n := sequence.Add(1)
		body, _ := io.ReadAll(r.Body)
		if r.URL.Path == "/route" && bytes.Contains(body, []byte(`"alternates"`)) && delayNext.Swap(false) {
			holding.Store(true)
			defer holding.Store(false)
			select {
			case <-r.Context().Done():
				cancelled.Add(1)
				return
			case <-time.After(30 * time.Second):
			}
		}

		if r.URL.Path == "/route" && bytes.Contains(body, []byte(`"alternates"`)) && stopNext.Swap(false) {
			if err := os.WriteFile("/results/engine-down.request", []byte("owned in-flight route reached native proxy"), 0600); err != nil {
				w.WriteHeader(503)
				return
			}
			deadline := time.Now().Add(10 * time.Second)
			for {
				if _, err := os.Stat("/results/engine-down.done"); err == nil {
					break
				}
				if time.Now().After(deadline) || r.Context().Err() != nil {
					w.WriteHeader(503)
					return
				}
				time.Sleep(10 * time.Millisecond)
			}
		}

		capture(fmt.Sprintf("%04d-%s.request.json", n, r.URL.Path[1:]), body)
		at := time.Now()
		req, _ := http.NewRequestWithContext(r.Context(), r.Method, "http://"+os.Getenv("MAPS_ROUTE_PREFIX")+"-g4:8002"+r.URL.Path, bytes.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		resp, err := http.DefaultClient.Do(req)
		if err != nil {
			capture(fmt.Sprintf("%04d-%s.error.txt", n, r.URL.Path[1:]), []byte(err.Error()))
			w.WriteHeader(503)
			return
		}
		defer resp.Body.Close()
		raw, _ := io.ReadAll(resp.Body)
		if !capture(fmt.Sprintf("%04d-%s.response.json", n, r.URL.Path[1:]), raw) {
			w.WriteHeader(503)
			return
		}
		timing, _ := json.Marshal(map[string]any{"elapsed_ms": float64(time.Since(at)) / float64(time.Millisecond), "status": resp.StatusCode})
		capture(fmt.Sprintf("%04d-%s.timing.json", n, r.URL.Path[1:]), timing)
		w.WriteHeader(resp.StatusCode)
		_, _ = w.Write(raw)
	}))
	defer proxy.Close()
	pool, e := routinggraph.New(ctx, graphRoot, proxy.URL)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	lease, e := pool.Pin("")
	if e != nil {
		t.Fatal(e)
	}
	raw, e := os.ReadFile("/fixtures/corpus.json")
	if e != nil {
		t.Fatal(e)
	}
	gate, observations, e := lease.ValidateProfileCorpus(ctx, raw)
	proof := map[string]any{"passed": e == nil, "observations": observations}
	data, _ := json.MarshalIndent(proof, "", "  ")
	_ = os.WriteFile("/results/legality.json", data, 0600)
	if e != nil {
		t.Fatal(e)
	}
	secret, _ := os.ReadFile("/secrets/operator_dsn")
	admin, e := pgx.Connect(ctx, strings.TrimSpace(string(secret)))
	if e != nil {
		t.Fatal("database connection")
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
	must := func(sql string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql, args...); err != nil {
			t.Fatal(err)
		}
	}
	secret, _ = os.ReadFile("/secrets/spatial_dsn")
	cfg, e := pgxpool.ParseConfig(strings.TrimSpace(string(secret)))
	if e != nil {
		t.Fatal("read config")
	}
	var sql string
	if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, cfg.ConnConfig.User, cfg.ConnConfig.Password).Scan(&sql); e != nil {
		t.Fatal(e)
	}
	must(sql)
	must(`GRANT maps_spatial TO ` + pgx.Identifier{cfg.ConnConfig.User}.Sanitize())
	cfg.MaxConns = 2
	db, e := pgxpool.NewWithConfig(ctx, cfg)
	if e != nil {
		t.Fatal(e)
	}
	defer db.Close()
	root, e := os.OpenRoot("/fixtures/coverage")
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	manifests := map[string]json.RawMessage{}
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		manifests[role], e = root.ReadFile(role + "-manifest.json")
		if e != nil {
			t.Fatal(e)
		}
	}
	candidate, e := ingestion.ValidatePostal(ctx, root, manifests)
	if e != nil {
		t.Fatal(e)
	}
	const release = "00000000-0000-4000-8000-000000000905"
	if _, e = ingestion.StagePostal(ctx, admin, release, candidate); e != nil {
		t.Fatal(e)
	}
	must(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, release)
	must(`INSERT INTO spatial.postal_sources SELECT release_id,role,source_id,source_sha256,NULL,NULL FROM ingest.postal_sources WHERE release_id=$1`, release)
	must(`INSERT INTO spatial.postal_coverage SELECT release_id,region_id,purpose,canonical FROM ingest.postal_coverage WHERE release_id=$1`, release)
	coverage, e := NewCandidateCoverage(ctx, db, release, lease.GraphRelease)
	if e != nil {
		t.Fatal(e)
	}
	saved := newLiveSavedFixture(t, ctx, admin)
	enrichment := newLiveEnrichmentFixture(t, ctx, admin, pool, saved)
	handler := server.HandlerWithTelemetry("routing", DirectionsWithSelection(pool, coverage, gate, saved.publish), nil, httpapi.NewTelemetry("routing", io.Discard))
	rows := []map[string]any{}
	savedHandler := saved.handler()
	observed := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if strings.HasPrefix(r.URL.Path, "/api/v1/inspection/") {
			w.Header().Set("X-Owned-Private-Context", "absent")
			if strings.Contains(r.Header.Get("Cookie"), "maps_directions_private_canary=owned-cookie") {
				w.Header().Set("X-Owned-Private-Context", "present")
			}
			enrichment.handler.ServeHTTP(w, r)
			return
		}
		if strings.HasPrefix(r.URL.Path, "/api/v1/saved-routes") {
			savedHandler.ServeHTTP(w, r)
			return
		}
		if r.URL.Path == "/api/v1/routes/_fixture-status" {
			var corpus struct {
				Cases []routinggraph.ProfileCase `json:"cases"`
			}
			_ = json.Unmarshal(raw, &corpus)
			var dismount []routinggraph.Point
			for _, c := range corpus.Cases {
				if c.ID == "dismount-bicycle" {
					dismount = c.Locations
				}
			}
			httpapi.JSON(w, 200, map[string]any{"holding": holding.Load(), "cancelled": cancelled.Load(), "api_cancelled": apiCancelled.Load(), "dismount": dismount})
			return
		}
		if r.Header.Get("X-Owned-Delay") == "cancel" {
			delayNext.Store(true)
		}
		defer func() {
			if r.Context().Err() != nil {
				apiCancelled.Add(1)
			}
		}()
		handler.ServeHTTP(w, r)
	})
	srv := httptest.NewUnstartedServer(observed)
	listener, e := net.Listen("tcp", "0.0.0.0:8793")
	if e != nil {
		t.Fatal(e)
	}
	srv.Listener.Close()
	srv.Listener = listener
	srv.Start()
	defer srv.Close()
	client := srv.Client()
	// capabilities answers why each mode is unavailable: a validated profile
	// whose graph cannot be checked now is GRAPH_UNAVAILABLE, never
	// PROFILE_NOT_VALIDATED, and the inactive view pins no release.
	capabilities := func(t *testing.T, active bool) {
		t.Helper()
		resp, e := client.Get(srv.URL + "/api/v1/routes/capabilities")
		if e != nil {
			t.Fatal(e)
		}
		defer resp.Body.Close()
		raw, _ := io.ReadAll(resp.Body)
		var view ProfileCandidateCapabilities
		if resp.StatusCode != 200 || json.Unmarshal(raw, &view) != nil || (view.GraphRelease != "") != active {
			t.Fatalf("capabilities %d active=%v: %s", resp.StatusCode, active, raw)
		}
		for _, m := range view.Modes {
			want := "PROFILE_NOT_VALIDATED"
			if gate.Allows(m.Profile) {
				want = "GRAPH_UNAVAILABLE"
				if active {
					want = "SYNTHETIC_CORPUS_ONLY"
				}
			}
			if m.Reason != want || m.Available != (active && gate.Allows(m.Profile)) {
				t.Fatalf("mode %+v want %s active=%v", m, want, active)
			}
		}
	}
	request := func(t *testing.T, points []routinggraph.Point, profile string, status int) DirectionSet {
		t.Helper()
		locations := make([]map[string]float64, len(points))
		for i, p := range points {
			locations[i] = map[string]float64{"lon": p.Lon, "lat": p.Lat}
		}
		q := map[string]any{"locations": locations, "profile": profile, "graph_release": lease.GraphRelease, "coverage_snapshot": coverage.id, "profile_gate": gate.Release()}
		if profile == "truck" {
			q["vehicle"] = routinggraph.Vehicle{Height: 2, Width: 2, Length: 6, Weight: 5000}
		}
		body, _ := json.Marshal(q)
		resp, e := client.Post(srv.URL+"/api/v1/routes/directions", "application/json", bytes.NewReader(body))
		if e != nil {
			t.Fatal(e)
		}
		defer resp.Body.Close()
		raw, _ := io.ReadAll(resp.Body)
		rows = append(rows, map[string]any{"request": q, "status": resp.StatusCode, "body": json.RawMessage(raw)})
		if resp.StatusCode != status {
			t.Fatalf("directions status %d want %d: %s", resp.StatusCode, status, raw)
		}
		var out DirectionSet
		_ = json.Unmarshal(raw, &out)
		return out
	}
	if os.Getenv("MAPS_ROUTE_METADATA_PROFILE") == "owned" {
		t.Run("NativeRepeatedRouteDenseMetadataProfile", func(t *testing.T) {
			enrichment.profileRepeatedRoute(t, ctx, func(points []routinggraph.Point) DirectionSet {
				return request(t, points, "car", 200)
			}, func() int32 { return sequence.Load() }, func() []json.RawMessage {
				captureLock.Lock()
				defer captureLock.Unlock()
				out := []json.RawMessage{}
				for _, artifact := range captured {
					if strings.HasSuffix(artifact.name, ".timing.json") {
						raw, _ := json.Marshal(map[string]any{"artifact": artifact.name, "timing": json.RawMessage(artifact.data)})
						out = append(out, raw)
					}
				}
				return out
			})
		})
		data, _ = json.MarshalIndent(rows, "", "  ")
		if err := os.WriteFile("/results/directions.json", data, 0600); err != nil {
			t.Fatal(err)
		}
		if !t.Failed() {
			_ = os.WriteFile("/results/ready.json", []byte(`{"ready":true}`), 0600)
		}
		return
	}
	// An independent authored turn network has a direct path and a legal detour.
	t.Run("NativeAlternativesAndPathNarratives", func(t *testing.T) {
		out := request(t, []routinggraph.Point{{Lon: 77.602, Lat: 13.11}, {Lon: 77.638, Lat: 13.11}}, "car", 200)
		if len(out.Routes) < 2 {
			t.Fatalf("need two real alternatives: %+v", out)
		}
		if out.Routes[0].ID == out.Routes[1].ID || len(out.Routes[0].EdgeWalks) != 1 || !out.AlternativesSupported {
			t.Fatal("alternative identity")
		}
	})
	t.Run("OrderedRepeatedStopsAndEveryValidatedMode", func(t *testing.T) {
		for _, mode := range []string{"car", "truck", "bicycle", "pedestrian"} {
			out := request(t, []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.596, Lat: 12.97}, {Lon: 77.604, Lat: 12.97}, {Lon: 77.596, Lat: 12.97}, {Lon: 77.608, Lat: 12.97}}, mode, 200)
			if len(out.Routes) != 1 || len(out.Routes[0].Legs) != 4 || out.AlternativesSupported {
				t.Fatal("ordered stops")
			}
		}
	})
	t.Run("DistinctFailuresAndShortRoutes", func(t *testing.T) {
		var corpus struct {
			Cases []routinggraph.ProfileCase `json:"cases"`
		}
		_ = json.Unmarshal(raw, &corpus)
		for _, expectation := range []struct{ id, code string }{{"flyover-no-phantom-turn-car", "NO_ROUTE"}, {"access-private-bicycle", "ROUTE_ACCESS_REJECTED"}} {
			found := false
			for _, c := range corpus.Cases {
				if c.ID == expectation.id {
					found = true
					request(t, c.Locations, c.Profile, 422)
					var envelope httpapi.ErrorEnvelope
					_ = json.Unmarshal(rows[len(rows)-1]["body"].(json.RawMessage), &envelope)
					if envelope.Error.Code != expectation.code {
						t.Fatal(envelope)
					}
				}
			}
			if !found {
				t.Fatal("missing owned failure fixture")
			}
		}

		request(t, []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.608, Lat: 12.97}}, "transit", 422)
		var unavailable httpapi.ErrorEnvelope
		_ = json.Unmarshal(rows[len(rows)-1]["body"].(json.RawMessage), &unavailable)
		if unavailable.Error.Code != "CAPABILITY_UNAVAILABLE" {
			t.Fatal(unavailable)
		}

		shortRows := []map[string]any{}
		// Independent authored straight-road pairs. Error classifications are
		// fixed by the documented contract; NO_ROUTE cannot mask verification.
		for _, fixture := range []struct {
			name   string
			points []routinggraph.Point
			code   string
		}{
			{"identical", []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.592, Lat: 12.97}}, "IDENTICAL_LOCATIONS"},
			{"sub_five_metres_forward", []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.59201, Lat: 12.97}}, "LOCATIONS_TOO_CLOSE"},
			{"sub_five_metres_reverse", []routinggraph.Point{{Lon: 77.59201, Lat: 12.97}, {Lon: 77.592, Lat: 12.97}}, "LOCATIONS_TOO_CLOSE"},
			{"short_reverse_native_verification", []routinggraph.Point{{Lon: 77.5925, Lat: 12.97}, {Lon: 77.592, Lat: 12.97}}, "PATH_VERIFICATION_UNAVAILABLE"},
		} {
			request(t, fixture.points, "car", 422)
			row := rows[len(rows)-1]
			var failure httpapi.ErrorEnvelope
			if json.Unmarshal(row["body"].(json.RawMessage), &failure) != nil || failure.Error.Code != fixture.code {
				t.Fatal("short endpoint classification", fixture.name, failure)
			}
			shortRows = append(shortRows, map[string]any{"case": fixture.name, "expected_code": fixture.code, "observed": row})
		}
		// ~10.85m is below the50m native snap radius but above the documented
		//5m exclusion. The independent bound prevents a long detour success.
		points := []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.5921, Lat: 12.97}}
		minimal := request(t, points, "car", 200)
		for _, route := range minimal.Routes {
			if math.IsNaN(route.Distance) || math.IsInf(route.Distance, 0) || route.Distance < 9 || route.Distance > 13 || math.IsNaN(route.Duration) || math.IsInf(route.Duration, 0) || route.Duration < 0 || route.Duration > 30 || len(route.Legs) != 1 || len(route.EdgeWalks) != 1 {
				t.Fatal("minimal-route metric/path oracle", route)
			}
			for _, point := range route.Legs[0].Geometry {
				if math.Abs(point[1]-12.97) > 0.000002 || point[0] < 77.591998 || point[0] > 77.592102 {
					t.Fatal("short route detoured off authored interval", point)
				}
			}
		}
		if len(minimal.Routes) != 1 {
			t.Fatal("short forward path choices", len(minimal.Routes))
		}
		shortRows = append(shortRows, map[string]any{"case": "sub_snap_radius_minimal_forward", "independent_distance_m_min": 9, "independent_distance_m_max": 13, "observed": rows[len(rows)-1]})
		data, err := json.MarshalIndent(shortRows, "", "  ")
		if err != nil {
			t.Fatal(err)
		}
		if err = os.WriteFile("/results/short-route-results.json", data, 0600); err != nil {
			t.Fatal(err)
		}

		request(t, []routinggraph.Point{{Lon: 0, Lat: 0}, {Lon: 77.592, Lat: 12.97}}, "car", 422)
	})
	t.Run("NativeTimeoutEngineStopAndRecovery", func(t *testing.T) {
		points := []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.608, Lat: 12.97}}
		delayNext.Store(true)
		start := time.Now()
		request(t, points, "car", 503)
		var failure httpapi.ErrorEnvelope
		_ = json.Unmarshal(rows[len(rows)-1]["body"].(json.RawMessage), &failure)
		if failure.Error.Code != "GRAPH_UNAVAILABLE" || time.Since(start) > 7*time.Second {
			t.Fatal("timeout classification/budget", failure, time.Since(start))
		}
		deadline := time.Now().Add(time.Second)
		for holding.Load() && time.Now().Before(deadline) {
			time.Sleep(10 * time.Millisecond)
		}
		if holding.Load() {
			t.Fatal("timed-out native work retained")
		}
		request(t, points, "car", 200)
		stopNext.Store(true)
		request(t, points, "car", 503)
		_ = json.Unmarshal(rows[len(rows)-1]["body"].(json.RawMessage), &failure)
		if failure.Error.Code != "GRAPH_UNAVAILABLE" {
			t.Fatal("stopped engine misclassified", failure)
		}
		capabilities(t, false)
		if err := os.WriteFile("/results/engine-up.request", []byte("restore owned fixture"), 0600); err != nil {
			t.Fatal(err)
		}
		deadline = time.Now().Add(12 * time.Second)
		for {
			if _, err := os.Stat("/results/engine-up.done"); err == nil {
				break
			}
			if time.Now().After(deadline) {
				t.Fatal("native restart deadline")
			}
			time.Sleep(20 * time.Millisecond)
		}
		if _, err := lease.Check(ctx); err != nil {
			t.Fatal("recovered graph readiness", err)
		}
		request(t, points, "car", 200)
		capabilities(t, true)
	})
	t.Run("LiveNativeSelectionSaveHTTPAndNameOnlyEdit", func(t *testing.T) {
		enrichment.verifyAreaIsolation(t, ctx, admin, db, release, func() DirectionSet {
			return request(t, []routinggraph.Point{{Lon: 77.602, Lat: 13.11}, {Lon: 77.638, Lat: 13.11}}, "car", 200)
		})
		set := request(t, []routinggraph.Point{{Lon: 77.602, Lat: 13.11}, {Lon: 77.638, Lat: 13.11}}, "car", 200)
		enrichment.verify(t, ctx, set)
		saved.verify(t, ctx, set)
		partial := request(t, []routinggraph.Point{{Lon: 77.602, Lat: 13.11}, {Lon: 77.608, Lat: 13.11}}, "car", 200)
		changed := request(t, []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.596, Lat: 12.97}, {Lon: 77.604, Lat: 12.97}, {Lon: 77.596, Lat: 12.97}, {Lon: 77.608, Lat: 12.97}}, "bicycle", 200)
		saved.verifyScope(t, ctx, set, partial, changed)
		enrichment.verifyDescriptiveIsolation(t, ctx, func() DirectionSet {
			return request(t, []routinggraph.Point{{Lon: 77.602, Lat: 13.11}, {Lon: 77.638, Lat: 13.11}}, "car", 200)
		})
	})
	data, _ = json.MarshalIndent(rows, "", "  ")
	_ = os.WriteFile("/results/directions.json", data, 0600)
	if t.Failed() {
		return
	}
	_ = os.WriteFile("/results/ready.json", []byte(`{"ready":true}`), 0600)
	for i := 0; i < 29000; i++ {
		if _, err := os.Stat("/results/done"); err == nil {
			saved.capture(t, ctx)
			summary, _ := json.Marshal(map[string]any{"holding": holding.Load(), "cancelled": cancelled.Load(), "api_cancelled": apiCancelled.Load()})
			_ = os.WriteFile("/results/cancellation.json", summary, 0600)
			return
		}
		select {
		case <-ctx.Done():
			t.Fatal("browser fixture timed out")
			return
		case <-time.After(100 * time.Millisecond):
		}
	}
	t.Fatal("browser fixture wait exceeded")
}

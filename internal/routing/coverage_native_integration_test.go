//go:build integration

package routing

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/routinggraph"
)

func TestNativeCoveredRouting(t *testing.T) {
	if os.Getenv("MAPS_COVERAGE_FIXTURE") != "owned-disposable" {
		t.Skip("owned native runner only")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 60*time.Second)
	defer cancel()
	raw, _ := os.ReadFile("/secrets/operator_dsn")
	admin, e := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal("database connect")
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
	raw, _ = os.ReadFile("/secrets/spatial_dsn")
	cfg, e := pgxpool.ParseConfig(strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal("dsn")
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
		t.Fatal("read pool")
	}
	defer db.Close()
	root, e := os.OpenRoot("/fixtures/g3")
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	pool, e := routinggraph.New(ctx, root, "http://"+os.Getenv("MAPS_ROUTE_PREFIX")+"-g3:8002")
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	lease, e := pool.Pin("")
	if e != nil {
		t.Fatal(e)
	}
	points := []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.608, Lat: 12.97}}
	island := []routinggraph.Point{{Lon: 77.592, Lat: 13.07}, {Lon: 77.608, Lat: 13.07}}
	proof := map[string]any{}
	observations := []map[string]any{}
	logs := &routeLog{}
	releases := map[string]string{}
	snapshots := map[string]*Coverage{}
	for i, name := range []string{"broad", "hole", "edge", "snap", "gap", "touching", "water"} {
		release := fmt.Sprintf("00000000-0000-4000-8000-%012d", 9030+i)
		releases[name] = release
		f, e := os.OpenRoot("/fixtures/coverage/" + name)
		if e != nil {
			t.Fatal(e)
		}
		manifests := map[string]json.RawMessage{}
		for _, role := range []string{"directory", "boundaries", "coverage"} {
			manifests[role], e = f.ReadFile(role + "-manifest.json")
			if e != nil {
				t.Fatal(e)
			}
		}
		candidate, e := ingestion.ValidatePostal(ctx, f, manifests)
		f.Close()
		if e != nil {
			t.Fatal(e)
		}
		if _, e = ingestion.StagePostal(ctx, admin, release, candidate); e != nil {
			t.Fatal(e)
		}
		must(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, release)
		must(`INSERT INTO spatial.postal_sources SELECT release_id,role,source_id,source_sha256,NULL,NULL FROM ingest.postal_sources WHERE release_id=$1`, release)
		must(`INSERT INTO spatial.postal_coverage SELECT release_id,region_id,purpose,canonical FROM ingest.postal_coverage WHERE release_id=$1`, release)
		snapshots[name], e = NewCandidateCoverage(ctx, db, release, lease.GraphRelease)
		if e != nil {
			t.Fatal(name, e)
		}
	}
	start := func(c *Coverage) *httptest.Server {
		s := httptest.NewTLSServer(server.HandlerWithTelemetry("routing", CoveredCandidateHandler(pool, c), nil, httpapi.NewTelemetry("routing", logs)))
		t.Cleanup(s.Close)
		return s
	}
	servers := map[string]*httptest.Server{}
	for name, c := range snapshots {
		servers[name] = start(c)
	}
	request := func(name string, pts []routinggraph.Point, extra map[string]any, status int, code string) json.RawMessage {
		t.Helper()
		body := map[string]any{"locations": pts, "profile": "car"}
		for k, v := range extra {
			body[k] = v
		}
		raw, _ := json.Marshal(body)
		s := servers[name]
		req, _ := http.NewRequest("POST", s.URL+"/api/v1/routes/calculate", strings.NewReader(string(raw)))
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("X-Request-ID", "coverage-location-secret")
		resp, e := s.Client().Do(req)
		if e != nil {
			t.Fatal(e)
		}
		b, e := io.ReadAll(resp.Body)
		resp.Body.Close()
		if e != nil || resp.StatusCode != status {
			t.Fatalf("%s status=%d expected=%d body=%s error=%v", name, resp.StatusCode, status, b, e)
		}
		if resp.Header.Get("Cache-Control") != "no-store" {
			t.Fatal("cache policy")
		}
		if code != "" {
			var v httpapi.ErrorEnvelope
			_ = json.Unmarshal(b, &v)
			if v.Error.Code != code || v.Error.RequestID != resp.Header.Get("X-Request-ID") {
				t.Fatal(string(b))
			}
		}
		observations = append(observations, map[string]any{"method": "POST", "path": "/api/v1/routes/calculate", "status": status, "body": json.RawMessage(b), "request_id": resp.Header.Get("X-Request-ID")})
		return b
	}
	calculate := func(name string, pts []routinggraph.Point) CoveredRoute {
		t.Helper()
		b := request(name, pts, nil, 200, "")
		var v CoveredRoute
		if json.Unmarshal(b, &v) != nil || !v.CoverageValidated || v.ProductionAdmitted || v.CoverageSnapshot != snapshots[name].id || v.GraphRelease != lease.GraphRelease || len(v.Snapped) != len(pts)-1 {
			t.Fatal(string(b))
		}
		return v
	}
	t.Run("RealDisconnectedComponentsAndReachablePairs", func(t *testing.T) {
		a := calculate("broad", points)
		b := calculate("broad", island)
		proof["reachable-main"] = a
		proof["reachable-island"] = b
		request("broad", []routinggraph.Point{points[0], island[1]}, nil, 422, "NO_ROUTE")
		request("broad", []routinggraph.Point{island[1], points[0]}, nil, 422, "NO_ROUTE")
	})
	t.Run("InclusiveEdgesHoleRingsAndOutsidePrecision", func(t *testing.T) {
		calculate("edge", points)
		request("edge", []routinggraph.Point{{Lon: 77.592 - 1e-9, Lat: 12.97}, points[1]}, nil, 422, "OUT_OF_COVERAGE")
		calculate("edge", []routinggraph.Point{{Lon: 77.592 + 1e-9, Lat: 12.97}, points[1]})
		// Hole boundary belongs to coverage; its interior does not.
		calculate("hole", []routinggraph.Point{{Lon: 77.594, Lat: 12.97}, points[0]})
		request("hole", []routinggraph.Point{{Lon: 77.595, Lat: 12.97}, points[1]}, nil, 422, "OUT_OF_COVERAGE")
		request("broad", []routinggraph.Point{{Lon: 77.58, Lat: 12.97}, points[1]}, nil, 422, "OUT_OF_COVERAGE")
	})
	t.Run("CoveredRequestsCannotSnapOutside", func(t *testing.T) {
		pts := []routinggraph.Point{{Lon: 77.592, Lat: 12.9702}, {Lon: 77.608, Lat: 12.9702}}
		if e := snapshots["snap"].inputs(ctx, pts); e != nil {
			t.Fatal(e)
		}
		r, e := lease.RouteAuto(ctx, pts)
		if e != nil {
			t.Fatal(e)
		}
		proof["rejected-snap-original-native-route"] = r
		if e = snapshots["snap"].path(ctx, r); e != ErrOutsideCoverage {
			t.Fatal(e)
		}
		request("snap", pts, nil, 422, "OUT_OF_COVERAGE")
	})
	t.Run("WholeSegmentsHolesGapsAndRegionUnion", func(t *testing.T) {
		r, e := lease.RouteAuto(ctx, points)
		if e != nil {
			t.Fatal(e)
		}
		for _, name := range []string{"hole", "gap"} {
			for _, p := range r.Legs[0].Geometry {
				if e = snapshots[name].covers(ctx, "Point", p); e != nil {
					t.Fatal("fixture vertex must be covered", p, e)
				}
			}
			request(name, points, nil, 422, "OUT_OF_COVERAGE")
		}
		calculate("touching", points)
		proof["unclipped-native-route"] = r
		// Polygon service admission governs water spans; no land-only mask or
		// implied ferry option changes it. Native ferry legality remains W04.
		line := [][][2]float64{{{77.6, 12.97}, {77.6, 13.07}}}
		if e = snapshots["broad"].covers(ctx, "MultiLineString", line); e != ErrOutsideCoverage {
			t.Fatal(e)
		}
		if e = snapshots["water"].covers(ctx, "MultiLineString", line); e != nil {
			t.Fatal(e)
		}
		request("water", points, map[string]any{"options": map[string]bool{"use_ferry": false}}, 400, "MALFORMED_REQUEST")
	})
	t.Run("EveryWaypointAndEveryLegAreChecked", func(t *testing.T) {
		v := calculate("broad", []routinggraph.Point{points[0], points[1], points[0]})
		if len(v.Snapped) != 2 {
			t.Fatal("missing per-leg snaps")
		}
		proof["repeated-waypoints"] = v
		// The first leg is fully supported; only a later leg crosses the hole.
		short := routinggraph.Point{Lon: 77.593, Lat: 12.97}
		calculate("hole", []routinggraph.Point{points[0], short})
		request("hole", []routinggraph.Point{points[0], short, points[1]}, nil, 422, "OUT_OF_COVERAGE")
		request("broad", []routinggraph.Point{points[0], {Lon: 77.62, Lat: 12.97}, points[1]}, nil, 422, "OUT_OF_COVERAGE")
	})

	t.Run("PinnedSnapshotSourceAndGraphContext", func(t *testing.T) {
		old := calculate("broad", points)
		request("broad", points, map[string]any{"coverage_snapshot": snapshots["hole"].id}, 409, "RELEASE_MISMATCH")
		request("broad", points, map[string]any{"graph_release": "sha256:" + strings.Repeat("0", 64)}, 409, "RELEASE_MISMATCH")
		// Operator changes only this disposable read model. Existing in-memory
		// union cannot adopt changed bytes or source metadata mid-request.
		must(`UPDATE spatial.postal_coverage SET canonical=public.ST_Translate(canonical,1,0) WHERE release_id=$1`, releases["broad"])
		fresh, e := NewCandidateCoverage(ctx, db, releases["broad"], lease.GraphRelease)
		if e != nil || fresh.id == snapshots["broad"].id {
			t.Fatal("snapshot identity", e)
		}
		if again := calculate("broad", points); old.ID != again.ID {
			t.Fatal("pinned result changed")
		}
		if e = fresh.inputs(ctx, points); e != ErrOutsideCoverage {
			t.Fatal(e)
		}
		must(`DELETE FROM spatial.postal_sources WHERE release_id=$1 AND role='coverage'`, releases["gap"])
		if _, e = NewCandidateCoverage(ctx, db, releases["gap"], lease.GraphRelease); e != ErrCoverageUnavailable {
			t.Fatal(e)
		}
		request("broad", points, map[string]any{"coverage_snapshot": nil}, 400, "MALFORMED_REQUEST")
	})
	t.Run("InclusiveSnapshotRegionAndVertexBudgets", func(t *testing.T) {
		// Structural SQL fixtures isolate one target budget at a time. They do not
		// claim to be new acquired source releases or measured national geometry.
		for _, n := range []int{63, 64, 65, 9999, 10000, 10001} {
			release := fmt.Sprintf("00000000-0000-4000-8000-%012d", 91000+n)
			must(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, release)
			must(`INSERT INTO spatial.postal_sources SELECT $1,role,source_id,source_sha256,NULL,NULL FROM ingest.postal_sources WHERE release_id=$2`, release, releases["broad"])
			if n < 100 {
				must(`INSERT INTO spatial.postal_coverage SELECT $1,'part-'||i,'product_supported',public.ST_Multi(public.ST_MakeEnvelope(77.59,12.969,77.61,12.981,4326)) FROM generate_series(1,$2::int) x(i)`, release, n)
			} else {
				main := n
				if n == 10001 {
					main = n - 5
				}
				must(`WITH p AS (SELECT public.ST_MakeLine(array_agg(public.ST_MakePoint(77.6+0.005*cos(2*pi()*i/($2::int-1)),12.975+0.005*sin(2*pi()*i/($2::int-1))) ORDER BY i)) g FROM generate_series(0,$2::int-2) x(i)) INSERT INTO spatial.postal_coverage SELECT $1,'circle','product_supported',public.ST_Multi(public.ST_SetSRID(public.ST_MakePolygon(public.ST_AddPoint(g,public.ST_StartPoint(g))),4326)) FROM p`, release, main)
				if n == 10001 {
					must(`INSERT INTO spatial.postal_coverage VALUES($1,'extra','product_supported',public.ST_Multi(public.ST_MakeEnvelope(77.59,12.969,77.61,12.981,4326)))`, release)
				}
			}
			c, e := NewCandidateCoverage(ctx, db, release, lease.GraphRelease)
			over := n == 65 || n == 10001
			if over && (e != ErrCoverageUnavailable || c != nil) || !over && (e != nil || c == nil) {
				t.Fatal("snapshot budget", n, e)
			}
		}
	})

	t.Run("ActualDatabaseOutageAndRecovery", func(t *testing.T) {
		control := func(action string) {
			if e := os.WriteFile("/results/"+action+".request", []byte("owned database only"), 0600); e != nil {
				t.Fatal(e)
			}
			limit := time.Now().Add(15 * time.Second)
			for time.Now().Before(limit) {
				if _, e := os.Stat("/results/" + action + ".done"); e == nil {
					return
				}
				time.Sleep(25 * time.Millisecond)
			}
			t.Fatal("dependency control did not complete", action)
		}
		calculate("edge", points)
		control("database-down")
		if _, e := lease.Check(ctx); e != nil {
			t.Fatal("graph must remain healthy", e)
		}
		request("edge", points, nil, 503, "COVERAGE_UNAVAILABLE")
		control("database-up")
		calculate("edge", points)
	})

	t.Run("ReadOnlyMissingCoverageCancellationAndRecovery", func(t *testing.T) {
		if _, e = db.Exec(ctx, `DELETE FROM spatial.postal_coverage WHERE false`); e == nil {
			t.Fatal("read role wrote coverage")
		}
		if _, e = db.Exec(ctx, `SELECT * FROM ingest.postal_sources`); e == nil {
			t.Fatal("read role read ingest")
		}
		if _, e = NewCandidateCoverage(ctx, db, "00000000-0000-4000-8000-999999999999", lease.GraphRelease); e != ErrCoverageUnavailable {
			t.Fatal(e)
		}
		servers["missing"] = start(nil)
		request("missing", points, nil, 503, "COVERAGE_UNAVAILABLE")
		stopped, stop := context.WithCancel(ctx)
		stop()
		if e = snapshots["edge"].inputs(stopped, points); e != ErrCoverageUnavailable {
			t.Fatal(e)
		}
		// Exhaust pool with explicit leases, then cancel a waiting coverage query.
		a, e := db.Acquire(ctx)
		if e != nil {
			t.Fatal(e)
		}
		b, e := db.Acquire(ctx)
		if e != nil {
			a.Release()
			t.Fatal(e)
		}
		limited, stop := context.WithTimeout(ctx, 30*time.Millisecond)
		e = snapshots["edge"].inputs(limited, points)
		stop()
		a.Release()
		b.Release()
		if e != ErrCoverageUnavailable {
			t.Fatal(e)
		}
		calculate("edge", points)
		db.Close()
		request("edge", points, nil, 503, "COVERAGE_UNAVAILABLE")
	})
	if t.Failed() {
		return
	}
	for _, secret := range []string{"77.592", "12.97", "coverage-location-secret"} {
		if strings.Contains(logs.snapshot(), secret) {
			t.Fatal("telemetry leaked coordinate")
		}
	}
	proof["snapshots"] = map[string]string{}
	for name, c := range snapshots {
		proof["snapshots"].(map[string]string)[name] = c.id
	}
	raw, _ = json.MarshalIndent(proof, "", "  ")
	if e = os.WriteFile("/results/native.json", raw, 0600); e != nil {
		t.Fatal(e)
	}
	f, e := os.Create("/results/http.jsonl")
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	for _, o := range observations {
		if e = json.NewEncoder(f).Encode(o); e != nil {
			t.Fatal(e)
		}
	}
}

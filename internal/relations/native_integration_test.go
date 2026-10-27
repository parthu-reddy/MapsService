//go:build integration

package relations

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/postalgraph"
	"mapsservice.local/maps/internal/spatial"
)

type isolatedCache struct {
	values map[string][]byte
	writes int
}

func (c *isolatedCache) Get(_ context.Context, k string) ([]byte, error) { return c.values[k], nil }
func (c *isolatedCache) Set(_ context.Context, k string, v []byte, _ time.Duration) error {
	c.values[k] = bytes.Clone(v)
	c.writes++
	return nil
}

func TestNativeRelations(t *testing.T) {
	if os.Getenv("MAPS_POSTAL_FIXTURE") != "owned-disposable" {
		t.Fatal("use make spatial-relations-test")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 100*time.Second)
	defer cancel()
	raw, e := os.ReadFile("/secrets/operator_dsn")
	if e != nil {
		t.Fatal("private DSN")
	}
	admin, e := pgx.Connect(ctx, strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal("admin connect")
	}
	defer admin.Close(context.Background())
	must := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	scalar := func(sql string, args ...any) string {
		t.Helper()
		var v string
		if e := admin.QueryRow(ctx, sql, args...).Scan(&v); e != nil {
			t.Fatal(e)
		}
		return v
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
	raw, e = os.ReadFile("/secrets/spatial_dsn")
	if e != nil {
		t.Fatal("reader DSN")
	}
	cfg, e := pgx.ParseConfig(strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal("reader config")
	}
	var roleSQL string
	if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, cfg.User, cfg.Password).Scan(&roleSQL); e != nil {
		t.Fatal(e)
	}
	must(roleSQL)
	must(`GRANT maps_spatial TO ` + pgx.Identifier{cfg.User}.Sanitize())
	pc, e := pgxpool.ParseConfig(strings.TrimSpace(string(raw)))
	if e != nil {
		t.Fatal(e)
	}
	pc.MaxConns = 2
	pc.ConnConfig.RuntimeParams["application_name"] = "owned-relations-probe"
	pool, e := pgxpool.NewWithConfig(ctx, pc)
	if e != nil {
		t.Fatal(e)
	}
	defer pool.Close()
	analyzer, e := New(pool, bytes.Repeat([]byte{2}, 32), true)
	if e != nil {
		t.Fatal(e)
	}
	actor := Actor{"approved-fixture-A", true}
	measurements := []any{}
	defer func() {
		v, _ := json.MarshalIndent(measurements, "", "  ")
		if os.WriteFile("/results/relations.json", v, 0600) != nil {
			t.Error("retain results")
		}
	}()
	// Trusted fixed principals exercise the candidate transport only. Product
	// authentication and private adapters remain separate Java integration work.
	var diagnostics bytes.Buffer
	defer func() {
		if err := os.WriteFile("/results/spatial-telemetry.jsonl", diagnostics.Bytes(), 0600); err != nil {
			t.Error("retain safe telemetry")
		}
		if !bytes.Contains(diagnostics.Bytes(), []byte("spatial_relation_analysis")) || bytes.Contains(diagnostics.Bytes(), []byte("77.001")) || bytes.Contains(diagnostics.Bytes(), []byte("SELECT ")) {
			t.Error("missing safe stage or sensitive spatial telemetry")
		}
	}()
	httpRaw := func(parent context.Context, who Actor, raw []byte) (Page, error) {
		h := CandidateHandler(analyzer, func(*http.Request) Actor { return who })
		s := httptest.NewTLSServer(server.HandlerWithTelemetry("spatial", h, nil, httpapi.NewTelemetry("spatial", &diagnostics)))
		defer s.Close()
		req, _ := http.NewRequestWithContext(parent, "POST", s.URL+"/api/v1/spatial/relations", bytes.NewReader(raw))
		req.Header.Set("Content-Type", "application/json")
		response, err := s.Client().Do(req)
		if err != nil {
			if parent.Err() != nil {
				return Page{}, parent.Err()
			}
			return Page{}, err
		}
		defer response.Body.Close()
		body, err := io.ReadAll(response.Body)
		if err != nil {
			return Page{}, err
		}
		if response.Header.Get("Cache-Control") != "no-store" {
			t.Error("analysis cache policy")
		}
		measurements = append(measurements, map[string]any{"http_status": response.StatusCode, "request_sha256": digest(raw), "request_bytes": len(raw), "response": json.RawMessage(body)})
		if response.StatusCode != 200 {
			var failure httpapi.ErrorEnvelope
			if json.Unmarshal(body, &failure) != nil || failure.Error.RequestID == "" {
				t.Error("uncorrelated spatial problem")
			}
			return Page{}, &Issue{response.StatusCode, failure.Error.Code}
		}
		var page Page
		if json.Unmarshal(body, &page) != nil {
			t.Fatal("invalid spatial page")
		}
		return page, nil
	}
	analyzeHTTP := func(parent context.Context, who Actor, q Request) (Page, error) {
		raw, err := json.Marshal(q)
		if err != nil {
			return Page{}, err
		}
		return httpRaw(parent, who, raw)
	}
	fromWKT := func(wkt string) json.RawMessage {
		return json.RawMessage(scalar(`SELECT public.ST_AsGeoJSON(public.ST_GeomFromText($1,4326),17,0)`, wkt))
	}
	var oracle struct {
		Cases []struct {
			ID, A, B, Expected string
			Length             float64 `json:"oracle_shared_border_m"`
			Distance           float64 `json:"oracle_distance_m"`
		} `json:"cases"`
		Tolerance float64 `json:"metric_tolerance_m"`
	}
	raw, e = os.ReadFile("/fixtures/graph.json")
	if e != nil || json.Unmarshal(raw, &oracle) != nil {
		t.Fatal("frozen oracle")
	}
	t.Run("HTTPAdmissionGrammarAndByteLimits", func(t *testing.T) {
		raw, _ := json.Marshal(request())
		for _, n := range []int{ByteLimit - 1, ByteLimit, ByteLimit + 1} {
			body := append(append([]byte{}, raw...), bytes.Repeat([]byte(" "), n-len(raw))...)
			_, err := httpRaw(ctx, actor, body)
			if n <= ByteLimit && err != nil {
				t.Fatal(n, err)
			}
			if n > ByteLimit {
				wantIssue(t, err, 413, "PAYLOAD_TOO_LARGE")
			}
		}
		_, err := httpRaw(ctx, Actor{}, []byte(`{"actor":"admin"}`))
		wantIssue(t, err, 401, "AUTHENTICATION_REQUIRED")
		_, err = httpRaw(ctx, Actor{"unapproved", false}, raw)
		wantIssue(t, err, 403, "FORBIDDEN")
		for _, body := range [][]byte{append(raw, []byte(` {}`)...), []byte(`{"crs":"EPSG:4326","crs":"EPSG:3857"}`)} {
			_, err = httpRaw(ctx, actor, body)
			wantIssue(t, err, 400, "MALFORMED_REQUEST")
		}
		q := request()
		q.CRS = "EPSG:3857"
		_, err = analyzeHTTP(ctx, actor, q)
		wantIssue(t, err, 400, "UNSUPPORTED_CRS")
	})
	t.Run("ExactCorpusBothDirectionsAndIndependentMetrics", func(t *testing.T) {
		for _, c := range oracle.Cases {
			t.Run(c.ID, func(t *testing.T) {
				for direction, pair := range [][2]string{{c.A, c.B}, {c.B, c.A}} {
					q := request()
					q.Target.Geometry = fromWKT(pair[0])
					q.Candidates[0].Geometry = fromWKT(pair[1])
					q.Inline = true
					page, e := analyzeHTTP(ctx, actor, q)
					if c.Expected == "INVALID_GEOMETRY" {
						if c.ID == "wrong_geometry_kind" {
							wantIssue(t, e, 400, "MALFORMED_REQUEST")
						} else {
							wantIssue(t, e, 422, "INVALID_GEOMETRY")
						}
						continue
					}
					if e != nil {
						t.Fatal(e)
					}
					want := c.Expected
					if direction == 1 {
						switch want {
						case "CONTAINS":
							want = "WITHIN"
						case "WITHIN":
							want = "CONTAINS"
						}
					}
					diagnostic := want == "PROXIMITY_DIAGNOSTIC"
					if diagnostic {
						want = "DISJOINT"
					}
					if len(page.Results) != 1 || page.Results[0].Relation != want || page.Results[0].Within3M != diagnostic {
						t.Fatalf("%s got %+v", want, page)
					}
					got := page.Results[0]
					if c.Length > 0 && math.Abs(got.SharedBorderM-c.Length) > oracle.Tolerance {
						t.Fatal("metre oracle", got, c.Length)
					}
					if c.Distance > 0 && (got.DistanceM == nil || math.Abs(*got.DistanceM-c.Distance) > oracle.Tolerance) {
						t.Fatal("distance oracle", got, c.Distance)
					}
					var fc struct {
						Features []struct {
							Geometry json.RawMessage `json:"geometry"`
						} `json:"features"`
					}
					if json.Unmarshal(page.Geometry, &fc) != nil || len(fc.Features) != 1 || !bytes.Equal(fc.Features[0].Geometry, q.Candidates[0].Geometry) {
						t.Fatal("canonical inline geometry mismatch")
					}
					measurements = append(measurements, map[string]any{"fixture": c.ID, "direction": direction, "result": page})
				}
			})
		}
	})
	const release = "00000000-0000-4000-8000-000000000701"
	must(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, release)
	must(`INSERT INTO spatial.postal_sources SELECT $1,role,'self-authored-'||role,repeat('a',64),NULL,NULL FROM unnest(ARRAY['directory','boundaries','coverage']) role`, release)
	for i, wkt := range []string{oracle.Cases[0].A, oracle.Cases[0].B} {
		code := fmt.Sprintf("%06d", i+1)
		must(`INSERT INTO spatial.postal_codes VALUES($1,$2,'active',true,true)`, release, code)
		must(`INSERT INTO spatial.postal_boundaries VALUES($1,$2,ARRAY[$2],public.ST_Multi(public.ST_GeomFromText($3,4326)))`, release, code, wkt)
	}
	must(`INSERT INTO spatial.postal_codes VALUES($1,'000003','active',true,false)`, release)
	graphBefore, e := postalgraph.Build(ctx, admin, release)
	if e != nil {
		t.Fatal(e)
	}
	selection := func() Request {
		q := request()
		q.Candidates = nil
		q.Selection = &Selection{"postal", "IN", release, release, []string{"000002", "000001"}}
		q.Inline = true
		return q
	}
	t.Run("ReleasePinnedFiniteSelectionAndCursorIsolation", func(t *testing.T) {
		q := selection()
		original, _ := json.Marshal(q)
		one, e := analyzeHTTP(ctx, actor, q)
		if e != nil || one.Next == nil || one.Total != 2 || one.Returned != 1 || one.Results[0].ID != "000001" {
			t.Fatal(one, e)
		}
		after, _ := json.Marshal(q)
		if !bytes.Equal(original, after) {
			t.Fatal("caller mutated")
		}
		q.Cursor = *one.Next
		two, e := analyzeHTTP(ctx, actor, q)
		if e != nil || two.Next != nil || two.Results[0].ID != "000002" || two.Context != one.Context {
			t.Fatal(two, e)
		}
		_, e = analyzeHTTP(ctx, Actor{"approved-fixture-B", true}, q)
		wantIssue(t, e, 409, "RELEASE_MISMATCH")
		q.Target.Geometry = fromWKT(oracle.Cases[1].B)
		_, e = analyzeHTTP(ctx, actor, q)
		wantIssue(t, e, 409, "RELEASE_MISMATCH")
		q = selection()
		q.Selection.Codes = nil
		_, e = analyzeHTTP(ctx, actor, q)
		wantIssue(t, e, 422, "TOO_COMPLEX")
		q = selection()
		q.Selection.Codes = []string{"*"}
		_, e = analyzeHTTP(ctx, actor, q)
		wantIssue(t, e, 400, "MALFORMED_REQUEST")
		q = selection()
		q.Selection.Boundary = "00000000-0000-4000-8000-000000000702"
		_, e = analyzeHTTP(ctx, actor, q)
		wantIssue(t, e, 409, "RELEASE_MISMATCH")
		q = selection()
		q.Selection.Codes = []string{"000003"}
		_, e = analyzeHTTP(ctx, actor, q)
		wantIssue(t, e, 404, "GEOMETRY_UNAVAILABLE")
		q = selection()
		q.Cursor = *one.Next
		must(`UPDATE spatial.postal_sources SET source_sha256=repeat('b',64) WHERE release_id=$1 AND role='boundaries'`, release)
		_, e = analyzeHTTP(ctx, actor, q)
		wantIssue(t, e, 409, "RELEASE_MISMATCH")
		must(`UPDATE spatial.postal_sources SET source_sha256=repeat('a',64) WHERE release_id=$1`, release)
		noSynthetic, _ := New(pool, bytes.Repeat([]byte{2}, 32), false)
		_, e = noSynthetic.Analyze(ctx, actor, selection())
		wantIssue(t, e, 503, "DATA_RELEASE_UNAVAILABLE")
		measurements = append(measurements, map[string]any{"finite_page_one": one, "finite_page_two": two})
	})
	t.Run("ActualInclusiveVerticesPartsHolesAndCandidateBounds", func(t *testing.T) {
		for _, total := range []int{VertexLimit - 1, VertexLimit, VertexLimit + 1} {
			n := total - 5
			points := make([][2]float64, n)
			for i := 0; i < n-1; i++ {
				v := float64(i) * 2 * math.Pi / float64(n-1)
				points[i] = [2]float64{78 + .001*math.Cos(v), 13 + .001*math.Sin(v)}
			}
			points[n-1] = points[0]
			geometry, _ := json.Marshal(map[string]any{"type": "Polygon", "coordinates": [][][2]float64{points}})
			q := request()
			q.Candidates[0].Geometry = geometry
			page, e := analyzeHTTP(ctx, actor, q)
			if total <= VertexLimit && e != nil {
				t.Fatal(total, e)
			}
			if total > VertexLimit {
				wantIssue(t, e, 422, "TOO_COMPLEX")
			}
			measurements = append(measurements, map[string]any{"vertices": total, "error": fmt.Sprint(e), "returned": page.Returned})
		}
		for _, n := range []int{PartLimit - 1, PartLimit, PartLimit + 1} {
			polys := [][][][2]float64{}
			for i := 0; i < n; i++ {
				x := 78 + float64(i)*.002
				polys = append(polys, [][][2]float64{{{x, 13}, {x + .001, 13}, {x + .001, 13.001}, {x, 13.001}, {x, 13}}})
			}
			g, _ := json.Marshal(map[string]any{"type": "MultiPolygon", "coordinates": polys})
			q := request()
			q.Candidates[0].Geometry = g
			_, e := analyzeHTTP(ctx, actor, q)
			if n <= PartLimit && e != nil {
				t.Fatal(n, e)
			}
			if n > PartLimit {
				wantIssue(t, e, 422, "TOO_COMPLEX")
			}
		}
		for _, n := range []int{HoleLimit - 1, HoleLimit, HoleLimit + 1} {
			rings := [][][2]float64{{{78, 13}, {79, 13}, {79, 14}, {78, 14}, {78, 13}}}
			for i := 0; i < n; i++ {
				x := 78.01 + float64(i%11)*.08
				y := 13.01 + float64(i/11)*.08
				rings = append(rings, [][2]float64{{x, y}, {x + .01, y}, {x + .01, y + .01}, {x, y + .01}, {x, y}})
			}
			g, _ := json.Marshal(map[string]any{"type": "Polygon", "coordinates": rings})
			q := request()
			q.Candidates[0].Geometry = g
			_, e := analyzeHTTP(ctx, actor, q)
			if n <= HoleLimit && e != nil {
				t.Fatal(n, e)
			}
			if n > HoleLimit {
				wantIssue(t, e, 422, "TOO_COMPLEX")
			}
		}
		for _, n := range []int{CandidateLimit - 1, CandidateLimit, CandidateLimit + 1} {
			q := request()
			q.Candidates = nil
			for i := 0; i < n; i++ {
				q.Candidates = append(q.Candidates, Shape{fmt.Sprintf("candidate%d", i), json.RawMessage(polygon)})
			}
			page, e := analyzeHTTP(ctx, actor, q)
			if n <= CandidateLimit && (e != nil || page.Total != n || page.Returned != 1) {
				t.Fatal(n, e)
			}
			if n > CandidateLimit {
				wantIssue(t, e, 422, "TOO_COMPLEX")
			}
		}
	})
	t.Run("CancellationStopsBlockedSQLAndRecoversCapacity", func(t *testing.T) {
		for _, deadline := range []bool{false, true} {
			lock, e := admin.Begin(ctx)
			if e != nil {
				t.Fatal(e)
			}
			if _, e = lock.Exec(ctx, `LOCK TABLE spatial.postal_releases IN ACCESS EXCLUSIVE MODE`); e != nil {
				t.Fatal(e)
			}
			child, stop := context.WithCancel(ctx)
			if deadline {
				child, stop = context.WithTimeout(ctx, 200*time.Millisecond)
			}
			done := make(chan error, 1)
			go func() { _, e := analyzeHTTP(child, actor, selection()); done <- e }()
			until := time.Now().Add(time.Second)
			observed := false
			for time.Now().Before(until) {
				if scalar(`SELECT count(*)::text FROM pg_stat_activity WHERE application_name='owned-relations-probe' AND wait_event_type='Lock'`) != "0" {
					observed = true
					break
				}
				time.Sleep(5 * time.Millisecond)
			}
			if !observed {
				stop()
				_ = lock.Rollback(ctx)
				t.Fatal("did not observe owned blocked SQL")
			}
			at := time.Now()
			if !deadline {
				stop()
			}
			e = <-done
			stop()
			if !(errors.Is(e, context.Canceled) || errors.Is(e, context.DeadlineExceeded)) {
				t.Fatal(e)
			}
			if time.Since(at) > time.Second {
				t.Fatal("cancellation bound")
			}
			_ = lock.Rollback(ctx)
			until = time.Now().Add(time.Second)
			for scalar(`SELECT count(*)::text FROM pg_stat_activity WHERE application_name='owned-relations-probe' AND state<>'idle'`) != "0" && time.Now().Before(until) {
				time.Sleep(5 * time.Millisecond)
			}
			if scalar(`SELECT count(*)::text FROM pg_stat_activity WHERE application_name='owned-relations-probe' AND state<>'idle'`) != "0" {
				t.Fatal("orphan computation")
			}
			if _, e = analyzeHTTP(ctx, actor, request()); e != nil {
				t.Fatal("capacity not recovered", e)
			}
			measurements = append(measurements, map[string]any{"deadline": deadline, "cancel_to_end_ms": time.Since(at).Milliseconds(), "orphan_queries": 0})
		}
	})
	t.Run("ReadOnlyRoleOfficialCacheAndUnrelatedFixturePreservation", func(t *testing.T) {
		store, _ := postal.New(pool, release, true)
		cache := &isolatedCache{values: map[string][]byte{}}
		store, _ = store.WithCache(cache, bytes.Repeat([]byte{3}, 32))
		before, e := store.NeighborPage(ctx, "000001", postal.PageOptions{Limit: 1})
		if e != nil {
			t.Fatal(e)
		}
		beforeJSON, _ := json.Marshal(before)
		writes := cache.writes
		canonical := scalar(`SELECT json_agg(s)::text FROM (SELECT postal_code,encode(public.ST_AsEWKB(canonical),'hex') geom FROM spatial.postal_boundaries WHERE release_id=$1 ORDER BY postal_code)s`, release)
		baseline := scalar(`SELECT json_agg(s)::text FROM (SELECT id,revision,public.ST_AsEWKB(geom) FROM spatial.engineering_fixtures ORDER BY id)s`)
		q := request()
		q.Candidates[0].ID = "000002"
		if _, e = analyzeHTTP(ctx, actor, q); e != nil {
			t.Fatal(e)
		}
		diagnosticCounts := map[string]int{}
		for _, c := range oracle.Cases {
			if c.Expected != "PROXIMITY_DIAGNOSTIC" && c.Expected != "OVERLAP_DEFECT" {
				continue
			}
			q := request()
			q.Target.Geometry = fromWKT(c.A)
			q.Candidates[0].Geometry = fromWKT(c.B)
			q.Candidates[0].ID = "000002"
			page, err := analyzeHTTP(ctx, actor, q)
			if err != nil {
				t.Fatal(err)
			}
			diagnosticCounts[c.Expected]++
			want := c.Expected
			if want == "PROXIMITY_DIAGNOSTIC" {
				want = "DISJOINT"
			}
			if page.Results[0].Relation != want {
				t.Fatal("diagnostic upgraded canonical relation")
			}
		}
		if diagnosticCounts["PROXIMITY_DIAGNOSTIC"] == 0 || diagnosticCounts["OVERLAP_DEFECT"] == 0 {
			t.Fatal("incomplete diagnostic corpus")
		}
		rebuilt, err := postalgraph.Build(ctx, admin, release)
		if err != nil || rebuilt.ResultSHA256 != graphBefore.ResultSHA256 || rebuilt.CanonicalSHA256 != graphBefore.CanonicalSHA256 {
			t.Fatal("same-input rebuild changed exact graph", err)
		}
		uncached, _ := postal.New(pool, release, true)
		fresh, err := uncached.NeighborPage(ctx, "000001", postal.PageOptions{Limit: 1})
		freshJSON, _ := json.Marshal(fresh)
		if err != nil || !bytes.Equal(beforeJSON, freshJSON) {
			t.Fatal("uncached exact answer changed after diagnostics/rebuild", err)
		}
		after, e := store.NeighborPage(ctx, "000001", postal.PageOptions{Limit: 1})
		afterJSON, _ := json.Marshal(after)
		if e != nil || !bytes.Equal(beforeJSON, afterJSON) || cache.writes != writes {
			t.Fatal("official cache contaminated", e)
		}
		if canonical != scalar(`SELECT json_agg(s)::text FROM (SELECT postal_code,encode(public.ST_AsEWKB(canonical),'hex') geom FROM spatial.postal_boundaries WHERE release_id=$1 ORDER BY postal_code)s`, release) || baseline != scalar(`SELECT json_agg(s)::text FROM (SELECT id,revision,public.ST_AsEWKB(geom) FROM spatial.engineering_fixtures ORDER BY id)s`) {
			t.Fatal("canonical or unrelated fixture mutated")
		}
		conn, e := pool.Acquire(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer conn.Release()
		for _, sql := range []string{`UPDATE spatial.postal_relationships SET shared_border_m=0`, `SELECT * FROM routing.engineering_fixtures`, `SELECT * FROM spatial.postal_graph_builds`, `SET ROLE maps_migrator`, `SELECT spatial.postal_relation_v1(public.ST_MakeEnvelope(77,12,78,13,4326),public.ST_MakeEnvelope(78,12,79,13,4326))`} {
			if _, e = conn.Exec(ctx, sql); e == nil {
				t.Fatal("runtime privilege leak", sql)
			}
		}
		_, e = conn.Exec(ctx, `SELECT spatial.bounded_relation_v1(public.ST_Buffer(public.ST_Point(77,12),1,4000),public.ST_Buffer(public.ST_Point(78,12),1,4000))`)
		if e == nil {
			t.Fatal("SQL wrapper bound bypassed")
		}
		measurements = append(measurements, map[string]any{"official_answer_sha256": digest(beforeJSON), "official_cache_writes_unchanged": true, "canonical_ewkb_preserved": true, "unrelated_fixture_preserved": true})
	})
	t.Run("TrustedActorAdmissionAndHTTPRouteStaysUnmounted", func(t *testing.T) {
		_, e := analyzeHTTP(ctx, Actor{}, request())
		wantIssue(t, e, 401, "AUTHENTICATION_REQUIRED")
		q := request()
		q.Candidates = nil
		q.Selection = &Selection{Source: "areas", Codes: []string{"A-private"}}
		_, e = analyzeHTTP(ctx, Actor{"B", true}, q)
		wantIssue(t, e, 404, "SOURCE_UNAVAILABLE")
		w := httptest.NewRecorder()
		spatial.Handler().ServeHTTP(w, httptest.NewRequest("POST", "/api/v1/spatial/relations", strings.NewReader(`{"actor":"admin"}`)))
		if w.Code != 404 {
			t.Fatal("analysis endpoint exposed", w.Code)
		}
	})
}

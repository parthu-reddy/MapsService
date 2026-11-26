//go:build integration

package routing

import (
	"bufio"
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"google.golang.org/protobuf/proto"
	"io"
	enginepb "mapsservice.local/maps/internal/nativevalhalla/enginepb"
	"math"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/routinganalysis"
	"mapsservice.local/maps/internal/routinggraph"
)

func TestNativeBoundedAnalyses(t *testing.T) {
	if os.Getenv("MAPS_ANALYSIS_FIXTURE") != "owned-disposable" {
		t.Skip("owned fixture only")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 280*time.Second)
	defer cancel()
	root, e := os.OpenRoot("/native-graph")
	if e != nil {
		t.Fatal(e)
	}
	defer root.Close()
	var sequence atomic.Int32
	var nativeMu sync.Mutex
	var nativeOptions []*enginepb.Options
	var slow atomic.Bool
	var slowMatch atomic.Bool
	var nativePathCalls atomic.Int64
	entered := make(chan struct{}, 1)
	if e = os.MkdirAll("/results/engine", 0700); e != nil {
		t.Fatal(e)
	}
	journal, e := os.OpenFile("/results/engine-capture.jsonl", os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	if e != nil {
		t.Fatal(e)
	}
	type capture struct {
		Sequence int32  `json:"sequence"`
		Worker   string `json:"worker"`
		Path     string `json:"path"`
		Media    string `json:"media"`
		Request  []byte `json:"request"`
		Response []byte `json:"response"`
	}
	captures := make(chan capture, 8)
	captureDone := make(chan error, 1)
	go func() {
		buffer := bufio.NewWriterSize(journal, 64<<10)
		encoder := json.NewEncoder(buffer)
		var failure error
		for v := range captures {
			if err := encoder.Encode(v); err != nil {
				failure = err
			}
		}
		if err := buffer.Flush(); err != nil {
			failure = err
		}
		if err := journal.Close(); err != nil {
			failure = err
		}
		captureDone <- failure
	}()
	defer func() {
		close(captures)
		if err := <-captureDone; err != nil {
			t.Error("native capture journal failed")
		}
	}()
	pools := map[string]*routinggraph.Pool{}
	for _, worker := range []string{"g4", "matrix", "isochrones", "match", "optimise"} {
		proxy := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			body, _ := io.ReadAll(io.LimitReader(r.Body, 2<<20))
			if worker == "matrix" && slow.Load() || worker == "match" && slowMatch.Load() {
				select {
				case entered <- struct{}{}:
				default:
				}
				<-r.Context().Done()
				return
			}
			if r.Method == "POST" {
				nativePathCalls.Add(1)
			}
			n := sequence.Add(1)
			if r.Header.Get("Content-Type") == "application/x-protobuf" {
				var api enginepb.Api
				if proto.Unmarshal(body, &api) != nil || api.Options == nil {
					t.Error("invalid controlled native request")
				} else {
					nativeMu.Lock()
					nativeOptions = append(nativeOptions, api.Options)
					nativeMu.Unlock()
				}
			}
			request, _ := http.NewRequestWithContext(r.Context(), r.Method, "http://"+os.Getenv("MAPS_ROUTE_PREFIX")+"-"+worker+":8002"+r.URL.Path, bytes.NewReader(body))
			request.Header.Set("Content-Type", r.Header.Get("Content-Type"))
			response, err := http.DefaultClient.Do(request)
			if err != nil {
				w.WriteHeader(503)
				return
			}
			defer response.Body.Close()
			raw, _ := io.ReadAll(io.LimitReader(response.Body, 2<<20))
			captures <- capture{n, worker, r.URL.Path[1:], r.Header.Get("Content-Type"), body, raw}
			w.WriteHeader(response.StatusCode)
			_, _ = w.Write(raw)
		}))
		defer proxy.Close()
		pools[worker], e = routinggraph.New(ctx, root, proxy.URL)
		if e != nil {
			t.Fatal(e)
		}
		defer pools[worker].Close()
	}
	lease, e := pools["g4"].Pin("")
	if e != nil {
		t.Fatal(e)
	}
	raw, e := os.ReadFile("/fixtures/corpus.json")
	if e != nil {
		t.Fatal(e)
	}
	gate, observed, e := lease.ValidateProfileCorpus(ctx, raw)
	gateProof, _ := json.MarshalIndent(map[string]any{"observations": observed, "passed": e == nil}, "", "  ")
	_ = os.WriteFile("/results/profiles.json", gateProof, 0600)
	if e != nil {
		t.Fatal("profile prerequisite", e)
	}
	secret, _ := os.ReadFile("/secrets/operator_dsn")
	admin, e := pgx.Connect(ctx, strings.TrimSpace(string(secret)))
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
	secret, _ = os.ReadFile("/secrets/spatial_dsn")
	cfg, e := pgxpool.ParseConfig(strings.TrimSpace(string(secret)))
	if e != nil {
		t.Fatal(e)
	}
	var sql string
	if e = admin.QueryRow(ctx, `SELECT format('CREATE ROLE %I LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD %L',$1::text,$2::text)`, cfg.ConnConfig.User, cfg.ConnConfig.Password).Scan(&sql); e != nil {
		t.Fatal(e)
	}
	if _, e = admin.Exec(ctx, sql); e != nil {
		t.Fatal(e)
	}
	if _, e = admin.Exec(ctx, `GRANT maps_spatial TO `+pgx.Identifier{cfg.ConnConfig.User}.Sanitize()); e != nil {
		t.Fatal(e)
	}
	cfg.MaxConns = 2
	db, e := pgxpool.NewWithConfig(ctx, cfg)
	if e != nil {
		t.Fatal(e)
	}
	defer db.Close()
	coverage := analysisNativeCoverage(t, ctx, admin, db, "coverage", "00000000-0000-4000-8000-000000001203", lease.GraphRelease)
	gap := analysisNativeCoverage(t, ctx, admin, db, "coverage-gap", "00000000-0000-4000-8000-000000001204", lease.GraphRelease)
	workers := AnalysisWorkers{pools["g4"], pools["matrix"], pools["isochrones"], pools["match"], pools["optimise"]}
	start := func(c *Coverage, dem *routinganalysis.Grid) *httptest.Server {
		h, err := AnalysisCandidateHandler(workers, c, gate, dem)
		if err != nil {
			t.Fatal(err)
		}
		s := httptest.NewTLSServer(server.HandlerWithTelemetry("routing", h, nil, httpapi.NewTelemetry("routing", io.Discard)))
		t.Cleanup(s.Close)
		return s
	}
	s := start(coverage, nil)
	rows := []map[string]any{}
	observations := []map[string]any{}
	request := func(t *testing.T, s *httptest.Server, path string, body any, status int, code string) json.RawMessage {
		t.Helper()
		raw, _ := json.Marshal(body)
		if text, ok := body.(string); ok {
			raw = []byte(text)
		}
		method := "POST"
		if body == nil {
			method = "GET"
			raw = nil
		}
		req, _ := http.NewRequestWithContext(ctx, method, s.URL+path, bytes.NewReader(raw))
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("X-Request-ID", "owned-analysis-private-canary")
		at := time.Now()
		resp, err := s.Client().Do(req)
		if err != nil {
			t.Fatal(err)
		}
		defer resp.Body.Close()
		data, err := io.ReadAll(io.LimitReader(resp.Body, 3<<20))
		requestJSON := raw
		if len(requestJSON) == 0 {
			requestJSON = []byte("null")
		}
		row := map[string]any{"method": method, "path": path, "request": json.RawMessage(requestJSON), "status": resp.StatusCode, "response": json.RawMessage(data), "duration_ms": float64(time.Since(at).Microseconds()) / 1000}
		if !json.Valid(requestJSON) {
			row["request"] = nil
			row["request_raw_base64"] = base64.StdEncoding.EncodeToString(requestJSON)
			row["request_was_valid_json"] = false
		}
		if !json.Valid(data) {
			row["response"] = nil
			row["response_raw_base64"] = base64.StdEncoding.EncodeToString(data)
			row["response_was_valid_json"] = false
		}
		rows = append(rows, row)
		if err != nil || resp.StatusCode != status {
			t.Fatalf("%s status %d want %d body %s err %v", path, resp.StatusCode, status, data, err)
		}
		if resp.Header.Get("Cache-Control") != "no-store" {
			t.Fatal("cache policy", resp.Header)
		}
		if code != "" {
			var v httpapi.ErrorEnvelope
			_ = json.Unmarshal(data, &v)
			if v.Error.Code != code {
				t.Fatal(v.Error.Code, code)
			}
		}
		return data
	}
	run := func(name string, f func(*testing.T)) {
		passed := t.Run(name, f)
		observations = append(observations, map[string]any{"case": name, "passed": passed})
	}
	control := func(t *testing.T, action string) {
		t.Helper()
		if err := os.WriteFile("/results/"+action+".request", []byte("owned-worker-only"), 0600); err != nil {
			t.Fatal(err)
		}
		end := time.Now().Add(30 * time.Second)
		for time.Now().Before(end) {
			if _, err := os.Stat("/results/" + action + ".done"); err == nil {
				return
			}
			time.Sleep(20 * time.Millisecond)
		}
		t.Fatal("operator control missing", action)
	}
	a := routinggraph.Point{Lon: 77.65, Lat: 12.95}
	b := routinggraph.Point{Lon: 77.655, Lat: 12.95}
	d := routinggraph.Point{Lon: 77.65, Lat: 12.955}
	other := routinggraph.Point{Lon: 77.81, Lat: 12.953}
	matrixBody := func(sources, targets []routinggraph.Point) map[string]any {
		return map[string]any{"profile": "car", "sources": sources, "targets": targets}
	}
	decodeMatrix := func(t *testing.T, raw []byte) analysisMatrix {
		t.Helper()
		var v struct {
			Data analysisMatrix `json:"data"`
		}
		if json.Unmarshal(raw, &v) != nil {
			t.Fatal("matrix decode")
		}
		return v.Data
	}
	run("MatrixOrderedAsymmetricRepeatedDisconnected", func(t *testing.T) {
		v := decodeMatrix(t, request(t, s, "/api/v1/routes/matrix", matrixBody([]routinggraph.Point{a, b, a}, []routinggraph.Point{b, a, other}), 200, ""))
		if len(v.Cells) != 3 || len(v.Cells[0]) != 3 || v.Cells[0][0].Duration == nil || v.Cells[1][1].Duration == nil || *v.Cells[1][1].Duration <= *v.Cells[0][0].Duration || v.Cells[0][2].Duration != nil || v.Cells[0][2].Status != "UNREACHABLE" || v.Cells[2][0].Source != 2 || *v.Cells[1][0].Duration != 0 {
			t.Fatal(v)
		}
		for _, p := range v.Paths {
			if !p.CoverageValidated || p.GraphRelease != lease.GraphRelease || p.Distance <= 0 {
				t.Fatal(p)
			}
		}
		rectangle := decodeMatrix(t, request(t, s, "/api/v1/routes/matrix", matrixBody([]routinggraph.Point{a, b, a}, []routinggraph.Point{b, a, other, b}), 200, ""))
		if len(rectangle.Cells) != 3 {
			t.Fatal("rectangular source count changed")
		}
		for i, row := range rectangle.Cells {
			if len(row) != 4 {
				t.Fatal("rectangular target count changed")
			}
			for j, cell := range row {
				if cell.Source != i || cell.Target != j {
					t.Fatal("matrix indices swapped")
				}
			}
			if row[0].Duration == nil || row[3].Duration == nil || *row[0].Duration != *row[3].Duration || row[2].Duration != nil || row[2].Status != "UNREACHABLE" {
				t.Fatal("rectangular repeat/unreachable state changed")
			}
		}
	})
	run("MatrixTwentyFiveAndStrictLimits", func(t *testing.T) {
		p := make([]routinggraph.Point, 25)
		for i := range p {
			p[i] = a
			if i%2 != 0 {
				p[i] = b
			}
		}
		v := decodeMatrix(t, request(t, s, "/api/v1/routes/matrix", matrixBody(p, p), 200, ""))
		if len(v.Cells) != 25 || len(v.Cells[24]) != 25 {
			t.Fatal("truncation")
		}
		request(t, s, "/api/v1/routes/matrix", matrixBody(nil, p), 400, "MALFORMED_REQUEST")
		request(t, s, "/api/v1/routes/matrix", matrixBody([]routinggraph.Point{}, p), 422, "TOO_COMPLEX")
		request(t, s, "/api/v1/routes/matrix", matrixBody(append(p, a), p), 422, "TOO_COMPLEX")
		request(t, s, "/api/v1/routes/matrix", matrixBody([]routinggraph.Point{a}, []routinggraph.Point{a}), 200, "")
	})
	run("MatrixTwentyFiveDistinctPointsMeasured", func(t *testing.T) {
		p := make([]routinggraph.Point, 25)
		for i := range p {
			p[i] = routinggraph.Point{Lon: 77.6501 + float64(i)*.0002, Lat: 12.95}
		}
		v := decodeMatrix(t, request(t, s, "/api/v1/routes/matrix", matrixBody(p, p), 200, ""))
		if len(v.Cells) != 25 || len(v.Cells[24]) != 25 {
			t.Fatal("matrix truncated")
		}
	})

	run("CoveredEndpointsDoNotCertifyOutsideMatrixPath", func(t *testing.T) {
		g := start(gap, nil)
		v := decodeMatrix(t, request(t, g, "/api/v1/routes/matrix", matrixBody([]routinggraph.Point{a}, []routinggraph.Point{b}), 200, ""))
		if v.Cells[0][0].Duration != nil || v.Cells[0][0].Status != "OUT_OF_COVERAGE_PATH" || len(v.Paths) != 0 {
			t.Fatal(v)
		}
	})
	run("ReleasePinsStrictOptionsAndDefaultProductIsolation", func(t *testing.T) {
		for _, key := range []string{"graph_release", "profile_release", "profile_gate", "coverage_snapshot"} {
			body := matrixBody([]routinggraph.Point{a}, []routinggraph.Point{b})
			body[key] = "sha256:" + strings.Repeat("0", 64)
			request(t, s, "/api/v1/routes/matrix", body, 409, "RELEASE_MISMATCH")
		}
		for _, profile := range []string{"transit", "motorcycle"} {
			body := matrixBody([]routinggraph.Point{a}, []routinggraph.Point{b})
			body["profile"] = profile
			request(t, s, "/api/v1/routes/matrix", body, 422, "CAPABILITY_UNAVAILABLE")
		}
		for _, key := range []string{"traffic", "fleet", "time_windows", "capacity", "date_time"} {
			body := matrixBody([]routinggraph.Point{a}, []routinggraph.Point{b})
			body[key] = true
			request(t, s, "/api/v1/routes/matrix", body, 400, "MALFORMED_REQUEST")
		}
		w := httptest.NewRecorder()
		Handler().ServeHTTP(w, httptest.NewRequest("POST", "/api/v1/routes/matrix", strings.NewReader(`{}`)))
		if w.Code != 404 {
			t.Fatal("product route mounted", w.Code)
		}
	})
	run("IsochronesTimeDistanceOrderingTraversalAndValidGeometry", func(t *testing.T) {
		for _, spec := range []struct {
			metric string
			values []float64
		}{{"time_s", []float64{30, 60}}, {"distance_m", []float64{300, 800}}} {
			raw := request(t, s, "/api/v1/routes/isochrones", map[string]any{"profile": "car", "origin": a, "metric": spec.metric, "cutoffs": spec.values}, 200, "")
			var v struct {
				Proof string `json:"coverage_proof"`
				Data  struct {
					Cutoffs  []float64         `json:"cutoffs"`
					Contours []json.RawMessage `json:"contours"`
					Edges    int               `json:"expanded_edges_checked"`
					Metric   string            `json:"metric"`
				} `json:"data"`
			}
			if json.Unmarshal(raw, &v) != nil || v.Data.Edges < 1 || len(v.Data.Contours) != 2 || v.Data.Cutoffs[0] != spec.values[0] || !strings.Contains(v.Proof, "expanded_edges") {
				t.Fatal(string(raw))
			}
			for i, contour := range v.Data.Contours {
				var feature struct {
					Geometry   json.RawMessage `json:"geometry"`
					Properties struct {
						Contour float64 `json:"contour"`
						Metric  string  `json:"metric"`
					} `json:"properties"`
				}
				if json.Unmarshal(contour, &feature) != nil || v.Data.Metric != spec.metric || v.Data.Cutoffs[i] != spec.values[i] {
					t.Fatal("contour request units/order changed")
				}
				scale, nativeMetric := 60.0, "time"
				if spec.metric == "distance_m" {
					scale = 1000
					nativeMetric = "distance"
				}
				if feature.Properties.Contour != spec.values[i]/scale || feature.Properties.Metric != nativeMetric {
					t.Fatal("native contour units/order changed")
				}
				var valid, originCovered, eastCovered, disconnectedCovered bool
				if e := admin.QueryRow(ctx, `WITH g AS (SELECT public.ST_SetSRID(public.ST_GeomFromGeoJSON($1),4326) geom) SELECT public.ST_IsValid(geom),public.ST_Covers(geom,public.ST_SetSRID(public.ST_MakePoint(77.65,12.95),4326)),public.ST_Covers(geom,public.ST_SetSRID(public.ST_MakePoint(77.655,12.95),4326)),public.ST_Covers(geom,public.ST_SetSRID(public.ST_MakePoint(77.81,12.953),4326)) FROM g`, string(feature.Geometry)).Scan(&valid, &originCovered, &eastCovered, &disconnectedCovered); e != nil {
					t.Fatal("independent contour query failed")
				}
				// Authored A->B is a forward-only ~543 m edge at at most 30 km/h:
				// B is beyond 300 m and 60 s, but inside 800 m. The other node is
				// disconnected. These are interior canaries, not exact boundaries.
				wantEast := spec.metric == "distance_m" && spec.values[i] == 800
				if !valid || !originCovered || eastCovered != wantEast || disconnectedCovered {
					t.Fatal("independent known-node contour oracle", spec.metric, i, valid, originCovered, eastCovered, disconnectedCovered)
				}
			}
		}
	})
	run("IsochroneOutsideTraversalCannotBeClippedIntoSuccess", func(t *testing.T) {
		request(t, start(gap, nil), "/api/v1/routes/isochrones", map[string]any{"profile": "car", "origin": a, "metric": "time_s", "cutoffs": []float64{60}}, 422, "OUT_OF_COVERAGE")
	})
	run("IsochroneInvalidBudgets", func(t *testing.T) {
		for _, values := range [][]float64{{}, {0}, {-1}, {3601}, {60, 30}, {1, 2, 3, 4, 5}} {
			request(t, s, "/api/v1/routes/isochrones", map[string]any{"profile": "car", "origin": a, "metric": "time_s", "cutoffs": values}, 422, "TOO_COMPLEX")
		}
		request(t, s, "/api/v1/routes/isochrones", map[string]any{"profile": "car", "origin": a, "metric": "time_s", "cutoffs": []float64{15, 30, 45, 60}}, 200, "")
		request(t, s, "/api/v1/routes/isochrones", map[string]any{"profile": "transit", "origin": a, "metric": "time_s", "cutoffs": []float64{60}}, 422, "CAPABILITY_UNAVAILABLE")
		request(t, s, "/api/v1/routes/isochrones", map[string]any{"profile": "car", "origin": a, "metric": "distance_m", "cutoffs": []float64{20001}}, 422, "TOO_COMPLEX")
		for _, number := range []string{"NaN", "Infinity"} {
			request(t, s, "/api/v1/routes/isochrones", `{"profile":"car","origin":{"lon":77.65,"lat":12.95},"metric":"time_s","cutoffs":[`+number+`]}`, 400, "MALFORMED_REQUEST")
		}
		request(t, s, "/api/v1/routes/isochrones", `{"profile":"car","origin":{"lon":77.65,"lat":12.95},"metric":"time_s","cutoffs":[1e309]}`, 422, "UNSAFE_NUMBER")
	})
	trace := []routinggraph.TracePoint{{Lon: 77.6501, Lat: 12.95001}, {Lon: 77.6525, Lat: 12.95001}, {Lon: 77.6549, Lat: 12.95001}}
	run("NoisyTraceApproximateVersionedNoDurableBinding", func(t *testing.T) {
		raw := request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": trace}, 200, "")
		var v struct {
			Graph string                  `json:"graph_release"`
			Data  routinggraph.TraceMatch `json:"data"`
		}
		if json.Unmarshal(raw, &v) != nil || len(v.Data.Points) != 3 || v.Data.DurableBinding || v.Data.Quality != "approximate_match_ambiguity_possible" || v.Graph != lease.GraphRelease || len(v.Data.Edges) == 0 || v.Data.Edges[0].Way != "1001" {
			t.Fatal(string(raw))
		}
	})
	run("TraceMinimumMaximumTimestampsAndDiscontinuity", func(t *testing.T) {
		for _, n := range []int{0, 1, 5001} {
			p := make([]routinggraph.TracePoint, n)
			for i := range p {
				p[i] = trace[0]
			}
			request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": p}, 422, "TOO_COMPLEX")
		}
		p := make([]routinggraph.TracePoint, 5000)
		for i := range p {
			seconds := int64(i)
			p[i] = routinggraph.TracePoint{Lon: 77.6501 + float64(i)/4999*.0048, Lat: 12.95001, Time: &seconds}
		}
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": p}, 200, "")
		p = p[:3]
		p[1].Time = p[0].Time
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": p}, 400, "MALFORMED_REQUEST")
		broken := append(append([]routinggraph.TracePoint(nil), trace...), routinggraph.TracePoint{Lon: 77.814, Lat: 12.953})
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": broken}, 422, "TRACE_MATCH_UNCERTAIN")
		// Match has a different worker/gate than matrix: cancel its actual
		// transport independently instead of inferring recovery from matrix.
		slowMatch.Store(true)
		cancelled, cancelMatch := context.WithCancel(ctx)
		defer cancelMatch()
		body, _ := json.Marshal(map[string]any{"profile": "car", "trace": trace})
		req, _ := http.NewRequestWithContext(cancelled, "POST", s.URL+"/api/v1/routes/match", bytes.NewReader(body))
		req.Header.Set("Content-Type", "application/json")
		finished := make(chan bool, 1)
		go func() {
			response, err := s.Client().Do(req)
			success := err == nil && response.StatusCode == 200
			if response != nil {
				response.Body.Close()
			}
			finished <- success
		}()
		select {
		case <-entered:
		case <-time.After(time.Second):
			t.Fatal("match worker barrier missing")
		}
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": trace}, 429, "ANALYSIS_BUSY")
		control(t, "public-match-saturated")
		request(t, s, "/api/v1/routes/matrix", matrixBody([]routinggraph.Point{a}, []routinggraph.Point{b}), 200, "")
		began := time.Now()
		cancelMatch()
		select {
		case success := <-finished:
			if success {
				t.Fatal("cancelled match returned success")
			}
		case <-time.After(time.Second):
			t.Fatal("match abort did not release transport")
		}
		slowMatch.Store(false)
		deadline := time.Now().Add(2 * time.Second)
		for {
			req, _ := http.NewRequest("POST", s.URL+"/api/v1/routes/match", bytes.NewReader(body))
			req.Header.Set("Content-Type", "application/json")
			response, err := s.Client().Do(req)
			if err != nil {
				t.Fatal(err)
			}
			response.Body.Close()
			if response.StatusCode == 200 {
				break
			}
			if response.StatusCode != 429 || time.Now().After(deadline) {
				t.Fatal("match capacity did not recover", response.StatusCode)
			}
			time.Sleep(10 * time.Millisecond)
		}
		t.Logf("trace_cancel_and_capacity_recovery_ms=%d bound_ms=3000", time.Since(began).Milliseconds())
	})
	run("TraceDuplicatesOutliersParallelAndTunnelRemainApproximate", func(t *testing.T) {
		duplicated := []routinggraph.TracePoint{trace[0], trace[1], trace[1], trace[2]}
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": duplicated}, 200, "")
		noisy := append([]routinggraph.TracePoint(nil), trace...)
		noisy[1].Lat += .0001
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": noisy}, 200, "")
		// Paired carriageways have separate one-way geometry; the result stays approximate.
		parallel := []routinggraph.TracePoint{{Lon: 77.6502, Lat: 12.9901}, {Lon: 77.654, Lat: 12.9901}, {Lon: 77.6578, Lat: 12.9901}}
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": parallel}, 200, "")
		tunnel := []routinggraph.TracePoint{{Lon: 77.5901, Lat: 12.97}, {Lon: 77.60, Lat: 12.97}, {Lon: 77.6099, Lat: 12.97}}
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": tunnel}, 422, "TRACE_MATCH_UNCERTAIN")
		tunnel = []routinggraph.TracePoint{{Lon: 77.5901, Lat: 12.97}, {Lon: 77.595, Lat: 12.97}, {Lon: 77.60, Lat: 12.97}, {Lon: 77.605, Lat: 12.97}, {Lon: 77.6099, Lat: 12.97}}
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": tunnel}, 200, "")
		// Independent authored two-level crossing: OSM1013 runs east/west on
		// the flyover;1014 runs north/south without a connecting graph node.
		for _, level := range []struct {
			way   string
			trace []routinggraph.TracePoint
		}{
			{"1013", []routinggraph.TracePoint{{Lon: 77.8102, Lat: 12.953}, {Lon: 77.814, Lat: 12.953}, {Lon: 77.8178, Lat: 12.953}}},
			{"1014", []routinggraph.TracePoint{{Lon: 77.814, Lat: 12.9502}, {Lon: 77.814, Lat: 12.953}, {Lon: 77.814, Lat: 12.9558}}},
		} {
			raw := request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": level.trace}, 200, "")
			var matched struct {
				Data struct {
					Edges []struct {
						Way string `json:"osm_way_id"`
					} `json:"edges"`
				} `json:"data"`
			}
			if json.Unmarshal(raw, &matched) != nil || len(matched.Data.Edges) == 0 {
				t.Fatal("missing crossing match edges")
			}
			for _, edge := range matched.Data.Edges {
				if edge.Way != level.way {
					t.Fatal("match crossed disconnected grade", edge.Way, level.way)
				}
			}
		}
		jump := []routinggraph.TracePoint{{Lon: 77.8102, Lat: 12.953}, {Lon: 77.812, Lat: 12.953}, {Lon: 77.814, Lat: 12.953}, {Lon: 77.814, Lat: 12.9545}, {Lon: 77.814, Lat: 12.9558}}
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": jump}, 422, "TRACE_MATCH_UNCERTAIN")
	})

	run("StopOrderOpenRoundtripRepeatedOccurrencesAndNativeLegs", func(t *testing.T) {
		for _, policy := range []string{"fixed_start_fixed_end", "fixed_start_roundtrip"} {
			raw := request(t, s, "/api/v1/routes/optimise", map[string]any{"profile": "car", "stops": []routinggraph.Point{a, b, a, d}, "endpoint_policy": policy}, 200, "")
			var v struct {
				Data struct {
					Order    []int                `json:"order"`
					Legs     []analysisCell       `json:"legs"`
					Distance float64              `json:"distance_m"`
					Duration float64              `json:"duration_s"`
					Stops    []routinggraph.Point `json:"stops"`
					Policy   string               `json:"endpoint_policy"`
				} `json:"data"`
			}
			if json.Unmarshal(raw, &v) != nil {
				t.Fatal("decode")
			}
			seen := map[int]int{}
			distance, duration := 0.0, 0.0
			for _, i := range v.Data.Order {
				seen[i]++
			}
			for _, l := range v.Data.Legs {
				distance += *l.Distance
				duration += *l.Duration
			}
			want := 1
			if policy == "fixed_start_roundtrip" {
				want = 2
			}
			if seen[0] != want || seen[1] != 1 || seen[2] != 1 || seen[3] != 1 || distance != v.Data.Distance || duration != v.Data.Duration {
				t.Fatal(v)
			}
			end := 3
			if policy == "fixed_start_roundtrip" {
				end = 0
			}
			if v.Data.Policy != policy || v.Data.Order[0] != 0 || v.Data.Order[len(v.Data.Order)-1] != end || len(v.Data.Stops) != 4 {
				t.Fatal("endpoint/stop policy changed")
			}
			for i, point := range []routinggraph.Point{a, b, a, d} {
				if v.Data.Stops[i] != point {
					t.Fatal("stop coordinate changed")
				}
			}
		}
	})
	run("StopOrderTenLimitUnreachableAndUnsupportedFleet", func(t *testing.T) {
		stops := make([]routinggraph.Point, 10)
		for i := range stops {
			stops[i] = a
			if i%2 != 0 {
				stops[i] = b
			}
		}
		body := map[string]any{"profile": "car", "stops": stops, "endpoint_policy": "fixed_start_fixed_end"}
		raw := request(t, s, "/api/v1/routes/optimise", body, 200, "")
		var maximum struct {
			Data struct {
				Order []int                `json:"order"`
				Stops []routinggraph.Point `json:"stops"`
			} `json:"data"`
		}
		if json.Unmarshal(raw, &maximum) != nil || len(maximum.Data.Order) != 10 || len(maximum.Data.Stops) != 10 {
			t.Fatal("maximum stop occurrences lost")
		}
		body["stops"] = append(stops, a)
		request(t, s, "/api/v1/routes/optimise", body, 422, "TOO_COMPLEX")
		body["stops"] = []routinggraph.Point{a, other, b}
		request(t, s, "/api/v1/routes/optimise", body, 422, "NO_COMPLETE_STOP_ORDER")
		body["stops"] = []routinggraph.Point{a, b}
		for _, key := range []string{"fleet", "time_windows", "capacity"} {
			body[key] = true
			request(t, s, "/api/v1/routes/optimise", body, 400, "MALFORMED_REQUEST")
			delete(body, key)
		}
		body["endpoint_policy"] = "unfixed_endpoints"
		request(t, s, "/api/v1/routes/optimise", body, 422, "TOO_COMPLEX")
	})
	run("NativeBridgeFlatRampVoidProfileAndTerrainSemantics", func(t *testing.T) {
		bridgeElevation(t, ctx, root, admin, observed, func(grid *routinganalysis.Grid, body any) json.RawMessage {
			return request(t, start(coverage, grid), "/api/v1/routes/elevation", body, 200, "")
		})
	})
	run("ElevationAbsentDEMSyntheticUnitsVoidsAndStaleRelease", func(t *testing.T) {
		body := map[string]any{"geometry": [][2]float64{{77.65, 12.95}, {77.655, 12.95}}, "spacing_m": 100, "elevation_unit": "m", "interpolation": "none", "graph_release": lease.GraphRelease}
		request(t, s, "/api/v1/routes/elevation", body, 503, "DEM_UNAVAILABLE")
		values := make([]*float64, 12)
		for i := range values {
			x := 100 + float64(i%6)*10
			values[i] = &x
		}
		values[2] = nil
		dem, err := routinganalysis.NewSyntheticGrid(routinganalysis.DEMMetadata{Source: "owned-only-raster", Date: "2026-10-22", Resolution: 10, Datum: "synthetic_known_vertical_reference", Synthetic: true}, 77.65, 12.95, .001, 2, 6, values)
		if err != nil {
			t.Fatal(err)
		}
		ds := start(coverage, dem)
		raw := request(t, ds, "/api/v1/routes/elevation", body, 200, "")
		var v struct {
			Data routinganalysis.ElevationProfile `json:"data"`
		}
		if json.Unmarshal(raw, &v) != nil || v.Data.Ascent != nil || v.Data.Samples[0].Elevation == nil || *v.Data.Samples[0].Elevation != 100 || !v.Data.DEM.Synthetic {
			t.Fatal(string(raw))
		}
		body["elevation_unit"] = "ft"
		feetRaw := request(t, ds, "/api/v1/routes/elevation", body, 200, "")
		var feet struct {
			Data routinganalysis.ElevationProfile `json:"data"`
		}
		if json.Unmarshal(feetRaw, &feet) != nil || feet.Data.Unit != "ft" || feet.Data.DEM.Datum != "synthetic_known_vertical_reference" || feet.Data.DEM.Source != "owned-only-raster" || feet.Data.DEM.Date != "2026-10-22" || feet.Data.DEM.Resolution != 10 || feet.Data.Length != v.Data.Length {
			t.Fatal("unit/datum identity changed")
		}
		for i, sample := range v.Data.Samples {
			other := feet.Data.Samples[i]
			if sample.Elevation == nil {
				if other.Elevation != nil || sample.Status != other.Status {
					t.Fatal("void converted tozero")
				}
			} else if other.Elevation == nil || math.Abs(*other.Elevation-*sample.Elevation/0.3048) > 1e-9 {
				t.Fatal("independentmetrestofeet conversion")
			}
		}
		body["elevation_unit"] = "m"
		body["interpolation"] = "linear"
		request(t, ds, "/api/v1/routes/elevation", body, 422, "TOO_COMPLEX")
		body["interpolation"] = "none"
		body["geometry"] = [][2]float64{{77.6499, 12.95}, {77.655, 12.95}}
		outsideRaw := request(t, ds, "/api/v1/routes/elevation", body, 200, "")
		var outside struct {
			Data routinganalysis.ElevationProfile `json:"data"`
		}
		if json.Unmarshal(outsideRaw, &outside) != nil || outside.Data.Samples[0].Elevation != nil || outside.Data.Samples[0].Status != "outside_dem" || outside.Data.Ascent != nil {
			t.Fatal("outsideDEMinventedheight")
		}
		body["geometry"] = [][2]float64{{77.65, 12.95}, {77.655, 12.95}}
		for _, spacing := range []float64{0, -1, 9.99, 10001} {
			body["spacing_m"] = spacing
			request(t, ds, "/api/v1/routes/elevation", body, 422, "TOO_COMPLEX")
		}
		body["spacing_m"] = 100
		// Each handler captures one immutable grid. The owned dispatcher pins
		// its handler before a controlled activation, just like an in-flight
		// request retaining its release; no actual DEM admission is implied.
		newValues := make([]*float64, len(values))
		for i, value := range values {
			if value != nil {
				x := *value + 100
				newValues[i] = &x
			}
		}
		dem2, err := routinganalysis.NewSyntheticGrid(routinganalysis.DEMMetadata{Source: "owned-only-raster", Date: "2026-10-23", Resolution: 10, Datum: "synthetic_known_vertical_reference", Synthetic: true}, 77.65, 12.95, .001, 2, 6, newValues)
		if err != nil {
			t.Fatal(err)
		}
		one, err := AnalysisCandidateHandler(workers, coverage, gate, dem)
		if err != nil {
			t.Fatal(err)
		}
		two, err := AnalysisCandidateHandler(workers, coverage, gate, dem2)
		if err != nil {
			t.Fatal(err)
		}
		var active atomic.Pointer[http.Handler]
		active.Store(&one)
		paused, release := make(chan struct{}), make(chan struct{})
		var releaseOnce sync.Once
		defer releaseOnce.Do(func() { close(release) })
		switcher := httptest.NewTLSServer(server.Handler("routing", http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			pinned := *active.Load()
			if r.Header.Get("X-Owned-DEM-Pin") == "yes" {
				close(paused)
				select {
				case <-release:
				case <-r.Context().Done():
					return
				}
			}
			pinned.ServeHTTP(w, r)
		})))
		defer switcher.Close()
		held := make(chan []byte, 1)
		go func() {
			raw, _ := json.Marshal(body)
			r, _ := http.NewRequestWithContext(ctx, "POST", switcher.URL+"/api/v1/routes/elevation", bytes.NewReader(raw))
			r.Header.Set("Content-Type", "application/json")
			r.Header.Set("X-Owned-DEM-Pin", "yes")
			response, e := switcher.Client().Do(r)
			if e != nil {
				held <- nil
				return
			}
			defer response.Body.Close()
			raw, _ = io.ReadAll(response.Body)
			if response.StatusCode != 200 {
				raw = nil
			}
			held <- raw
		}()
		select {
		case <-paused:
		case <-ctx.Done():
			t.Fatal("DEMpinbarrier")
		}
		active.Store(&two)
		releaseOnce.Do(func() { close(release) })
		var old struct {
			Data routinganalysis.ElevationProfile `json:"data"`
		}
		if json.Unmarshal(<-held, &old) != nil || old.Data.DEM.Release != dem.Metadata().Release || old.Data.Samples[0].Elevation == nil || *old.Data.Samples[0].Elevation != 100 {
			t.Fatal("inflightDEMpinchanged")
		}
		newRaw := request(t, switcher, "/api/v1/routes/elevation", body, 200, "")
		var current struct {
			Data routinganalysis.ElevationProfile `json:"data"`
		}
		if json.Unmarshal(newRaw, &current) != nil || current.Data.DEM.Release != dem2.Metadata().Release || current.Data.ID == old.Data.ID || *current.Data.Samples[0].Elevation != 200 {
			t.Fatal("newDEMnotused")
		}
		body["dem_release"] = dem.Metadata().Release
		request(t, switcher, "/api/v1/routes/elevation", body, 409, "RELEASE_MISMATCH")
		delete(body, "dem_release")
		// Endpoint-exact short polyline makes the independent reverse sample
		// oracle insensitive to a non-integral spacing remainder.
		body["geometry"] = [][2]float64{{77.65, 12.95}, {77.651, 12.95}}
		body["spacing_m"] = 10000
		forwardRaw := request(t, switcher, "/api/v1/routes/elevation", body, 200, "")
		body["geometry"] = [][2]float64{{77.651, 12.95}, {77.65, 12.95}}
		reverseRaw := request(t, switcher, "/api/v1/routes/elevation", body, 200, "")
		var forward, reverse struct {
			Data routinganalysis.ElevationProfile `json:"data"`
		}
		if json.Unmarshal(forwardRaw, &forward) != nil || json.Unmarshal(reverseRaw, &reverse) != nil || len(forward.Data.Samples) != 2 || len(reverse.Data.Samples) != 2 || forward.Data.ID == reverse.Data.ID || *forward.Data.Ascent != *reverse.Data.Descent || *forward.Data.Descent != *reverse.Data.Ascent {
			t.Fatal("reverseprofileidentity/ascent")
		}
		for i, sample := range forward.Data.Samples {
			other := reverse.Data.Samples[1-i]
			if sample.Position != other.Position || *sample.Elevation != *other.Elevation {
				t.Fatal("reverseposition/value")
			}
		}
		t.Log("ActualsyntheticDEMHTTP metre/feet conversion, datum/void/outside/nointerpolation, in-flight D1 retained across D2activation, staleD1refusal and reversedD2endpoint/ascent identity pass; actualsourceadmission remainsopen")
		body["dem_release"] = "sha256:" + strings.Repeat("0", 64)
		request(t, ds, "/api/v1/routes/elevation", body, 409, "RELEASE_MISMATCH")
	})
	run("SeparateWorkerCapacityCancellationAndRecovery", func(t *testing.T) {
		slow.Store(true)
		cc, stop := context.WithCancel(ctx)
		req, _ := http.NewRequestWithContext(cc, "POST", s.URL+"/api/v1/routes/matrix", strings.NewReader(`{"profile":"car","sources":[{"lon":77.65,"lat":12.95}],"targets":[{"lon":77.655,"lat":12.95}]}`))
		req.Header.Set("Content-Type", "application/json")
		finished := make(chan struct{})
		go func() {
			resp, _ := s.Client().Do(req)
			if resp != nil {
				resp.Body.Close()
			}
			close(finished)
		}()
		select {
		case <-entered:
		case <-time.After(time.Second):
			t.Fatal("no worker barrier")
		}
		request(t, s, "/api/v1/routes/matrix", matrixBody([]routinggraph.Point{a}, []routinggraph.Point{b}), 429, "ANALYSIS_BUSY")
		request(t, s, "/api/v1/routes/optimise", map[string]any{"profile": "car", "stops": []routinggraph.Point{a, b}, "endpoint_policy": "fixed_start_fixed_end"}, 200, "")
		ordinary := httptest.NewTLSServer(server.HandlerWithTelemetry("routing", ProfileCandidateHandler(pools["g4"], coverage, gate), nil, httpapi.NewTelemetry("routing", io.Discard)))
		defer ordinary.Close()
		request(t, ordinary, "/api/v1/routes/calculate", map[string]any{"profile": "car", "locations": []routinggraph.Point{a, b}}, 200, "")
		stop()
		select {
		case <-finished:
		case <-time.After(time.Second):
			t.Fatal("cancel did not return")
		}
		slow.Store(false)
		deadline := time.Now().Add(2 * time.Second)
		for {
			req, _ := http.NewRequest("POST", s.URL+"/api/v1/routes/matrix", strings.NewReader(`{"profile":"car","sources":[{"lon":77.65,"lat":12.95}],"targets":[{"lon":77.655,"lat":12.95}]}`))
			req.Header.Set("Content-Type", "application/json")
			resp, err := s.Client().Do(req)
			if err != nil {
				t.Fatal(err)
			}
			resp.Body.Close()
			if resp.StatusCode == 200 {
				break
			}
			if time.Now().After(deadline) {
				t.Fatal("capacity not recovered")
			}
			time.Sleep(time.Millisecond * 10)
		}
	})

	run("ActualMatchWorkerStopLeavesOrdinaryAndMatrixIndependent", func(t *testing.T) {
		control(t, "match-down")
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": trace}, 503, "ANALYSIS_UNAVAILABLE")
		request(t, s, "/api/v1/routes/matrix", matrixBody([]routinggraph.Point{a}, []routinggraph.Point{b}), 200, "")
		control(t, "match-up")
		request(t, s, "/api/v1/routes/match", map[string]any{"profile": "car", "trace": trace}, 200, "")
	})
	run("NoPeerQuotaBodyBudgetAndConstructorIsolation", func(t *testing.T) {
		// Behind the edge every caller shares one socket peer; per-client and
		// per-actor budgets are the edge's shared admission, not this process's.
		qs := start(coverage, nil)
		for i := 0; i < 61; i++ {
			request(t, qs, "/api/v1/routes/matrix", `{}`, 400, "MALFORMED_REQUEST")
		}
		request(t, qs, "/api/v1/routes/optimise", map[string]any{"profile": "car", "stops": []routinggraph.Point{a, b}, "endpoint_policy": "fixed_start_fixed_end"}, 200, "")
		request(t, s, "/api/v1/routes/matrix", strings.Repeat(" ", 1<<20)+"{}", 413, "PAYLOAD_TOO_LARGE")
		bad := workers
		bad.Matrix = bad.Ordinary
		if _, err := AnalysisCandidateHandler(bad, coverage, gate, nil); err == nil {
			t.Fatal("shared worker accepted")
		}
	})
	run("CapabilitiesStaticOnlyAndMissingDEMHONEST", func(t *testing.T) {
		raw := request(t, s, "/api/v1/routes/analyses/capabilities", nil, 200, "")
		var v map[string]any
		_ = json.Unmarshal(raw, &v)
		if v["live_traffic"] != false || v["transit"] != false || v["production_admitted"] != false || v["features"].(map[string]any)["elevation"].(map[string]any)["available"] != false {
			t.Fatal(string(raw))
		}
	})
	run("TypedPoliciesPrecedePublicDirectionsAndMatrix", func(t *testing.T) {
		nativeControlledServing(t, ctx, admin, db, pools["g4"], lease, gate, coverage, workers, request, func() []*enginepb.Options {
			nativeMu.Lock()
			defer nativeMu.Unlock()
			return append([]*enginepb.Options(nil), nativeOptions...)
		}, nativePathCalls.Load)
	})
	passed := true
	for _, v := range observations {
		if v["passed"] != true {
			passed = false
		}
	}
	proof, _ := json.MarshalIndent(map[string]any{"passed": passed, "observations": observations, "profile_gate": gate.Release(), "corpus_cases": len(observed), "graph_release": lease.GraphRelease}, "", "  ")
	_ = os.WriteFile("/results/analysis.json", proof, 0600)
	var buf bytes.Buffer
	for _, row := range rows {
		data, err := json.Marshal(row)
		if err != nil {
			t.Fatal("HTTP observation serialization failed")
		}
		buf.Write(data)
		buf.WriteByte('\n')
	}
	if err := os.WriteFile("/results/http.jsonl", buf.Bytes(), 0600); err != nil {
		t.Fatal("HTTP observations could not be retained")
	}
}

func analysisNativeCoverage(t *testing.T, ctx context.Context, admin *pgx.Conn, db *pgxpool.Pool, folder, release, graph string) *Coverage {
	t.Helper()
	root, e := os.OpenRoot("/fixtures/" + folder)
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
	if _, e = ingestion.StagePostal(ctx, admin, release, candidate); e != nil {
		t.Fatal(e)
	}
	for _, sql := range []string{`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, `INSERT INTO spatial.postal_sources SELECT release_id,role,source_id,source_sha256,NULL,NULL FROM ingest.postal_sources WHERE release_id=$1`, `INSERT INTO spatial.postal_coverage SELECT release_id,region_id,purpose,canonical FROM ingest.postal_coverage WHERE release_id=$1`} {
		if _, e = admin.Exec(ctx, sql, release); e != nil {
			t.Fatal(e)
		}
	}
	c, e := NewCandidateCoverage(ctx, db, release, graph)
	if e != nil {
		t.Fatal(e)
	}
	return c
}

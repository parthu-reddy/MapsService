//go:build integration

package routing

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"math"
	"net/http"
	"net/http/httptest"
	"os"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/routinggraph"
)

type routeLog struct {
	mu sync.Mutex
	bytes.Buffer
}

func (l *routeLog) Write(p []byte) (int, error) {
	l.mu.Lock()
	defer l.mu.Unlock()
	return l.Buffer.Write(p)
}
func (l *routeLog) snapshot() string { l.mu.Lock(); defer l.mu.Unlock(); return l.Buffer.String() }

func TestNativeCandidateRoutingAPI(t *testing.T) {
	if os.Getenv("MAPS_ROUTE_FIXTURE") != "owned-disposable" {
		t.Skip("owned native candidate fixture only")
	}
	type observation struct {
		Method string          `json:"method"`
		Path   string          `json:"path"`
		Status int             `json:"status"`
		Body   json.RawMessage `json:"body"`
		ID     string          `json:"request_id"`
	}
	proof := map[string]any{}
	rows := []observation{}
	pools := map[string]*routinggraph.Pool{}
	leases := map[string]routinggraph.Lease{}
	logs := &routeLog{}
	for _, name := range []string{"g1", "g2"} {
		root, e := os.OpenRoot("/fixtures/" + name)
		if e != nil {
			t.Fatal(e)
		}
		defer root.Close()
		pool, e := routinggraph.New(context.Background(), root, "http://"+os.Getenv("MAPS_ROUTE_PREFIX")+"-"+name+":8002")
		if e != nil {
			t.Fatal(e)
		}
		defer pool.Close()
		pools[name] = pool
		leases[name], _ = pool.Pin("")
	}
	start := func(h http.Handler) *httptest.Server {
		s := httptest.NewTLSServer(server.HandlerWithTelemetry("routing", h, nil, httpapi.NewTelemetry("routing", logs)))
		t.Cleanup(s.Close)
		return s
	}
	servers := map[string]*httptest.Server{}
	for name, p := range pools {
		servers[name] = start(CandidateHandler(p))
	}
	request := func(s *httptest.Server, method, path, body string, status int, code string) json.RawMessage {
		t.Helper()
		r, _ := http.NewRequest(method, s.URL+path, strings.NewReader(body))
		r.Header.Set("Content-Type", "application/json")
		r.Header.Set("X-Request-ID", "coordinate-token-canary")
		r.Header.Set("X-Forwarded-For", "203.0.113."+strconv.Itoa(len(rows)%200+1))
		resp, e := s.Client().Do(r)
		if e != nil {
			t.Fatal(e)
		}
		raw, e := io.ReadAll(io.LimitReader(resp.Body, 128<<10))
		resp.Body.Close()
		if e != nil || resp.StatusCode != status {
			t.Fatalf("%s %s: %d %s expected %d: %v", method, path, resp.StatusCode, raw, status, e)
		}
		if resp.Header.Get("Cache-Control") != "no-store" || len(resp.Header.Get("X-Request-ID")) != 32 {
			t.Fatal("transport contract")
		}
		if code != "" {
			var v httpapi.ErrorEnvelope
			_ = json.Unmarshal(raw, &v)
			if v.Error.Code != code || v.Error.RequestID != resp.Header.Get("X-Request-ID") {
				t.Fatal(string(raw))
			}
		}
		rows = append(rows, observation{method, strings.Split(path, "?")[0], status, raw, resp.Header.Get("X-Request-ID")})
		return raw
	}
	body := func(points []routinggraph.Point, profile, graph string) string {
		v := map[string]any{"locations": points, "profile": profile}
		if graph != "" {
			v["graph_release"] = graph
		}
		raw, _ := json.Marshal(v)
		return string(raw)
	}
	points := []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.608, Lat: 12.97}}
	base := body(points, "car", "")
	calculate := func(name string, pts []routinggraph.Point) routinggraph.Route {
		raw := request(servers[name], "POST", "/api/v1/routes/calculate", body(pts, "car", leases[name].GraphRelease), 200, "")
		var v routinggraph.Route
		if json.Unmarshal(raw, &v) != nil || v.GraphRelease != leases[name].GraphRelease || v.ProfileRelease != leases[name].ProfileRelease || v.Profile != "car" || v.ETAModel != "static_model" || v.CoverageValidated || v.ProductionAdmitted || len(v.Requested) != len(pts) || len(v.Legs) != len(pts)-1 {
			t.Fatal(string(raw))
		}
		return v
	}
	t.Run("NativeGraphAwareCapabilityDiscovery", func(t *testing.T) {
		for name, s := range servers {
			raw := request(s, "GET", "/api/v1/routes/capabilities", "", 200, "")
			var v CandidateCapabilities
			_ = json.Unmarshal(raw, &v)
			if v.GraphRelease == nil || *v.GraphRelease != leases[name].GraphRelease || v.ProfileRelease == nil || len(v.Options) != 0 || v.ExactEdges || v.Matching || v.LiveTraffic {
				t.Fatal(v)
			}
			for _, m := range v.Modes {
				if m.Available != (m.Profile == "car") {
					t.Fatal(m)
				}
			}
			proof[name+"-capabilities"] = v
		}
	})
	t.Run("ExactNamedCoordinatesPolyline6SIAndStaticETA", func(t *testing.T) {
		var oracle map[string]float64
		raw, e := os.ReadFile("/fixtures/oracle.json")
		if e != nil || json.Unmarshal(raw, &oracle) != nil {
			t.Fatal(e)
		}
		for _, name := range []string{"g1", "g2"} {
			lat := 12.97
			if name == "g2" {
				lat = 13.07
			}
			pts := []routinggraph.Point{{Lon: 77.592, Lat: lat}, {Lon: 77.608, Lat: lat}}
			v := calculate(name, pts)
			if math.Abs(v.Distance-oracle[name]) > 3 || v.Duration <= 0 || math.Abs(v.Legs[0].Geometry[0][0]-77.592) > 0.000002 || math.Abs(v.Legs[0].Geometry[0][1]-lat) > 0.000002 {
				t.Fatal(v, oracle)
			}
			proof[name+"-route"] = v
			reverse := calculate(name, []routinggraph.Point{pts[1], pts[0]})
			if math.Abs(reverse.Distance-oracle[name]) > 3 || reverse.ID == v.ID {
				t.Fatal(reverse)
			}
		}
	})
	t.Run("OrderedRepeatedWaypointsAndInclusiveLocationBounds", func(t *testing.T) {
		for _, n := range []int{2, 4, 15, 16} {
			pts := []routinggraph.Point{}
			for i := range n {
				pts = append(pts, points[i%2])
			}
			v := calculate("g1", pts)
			for i, l := range v.Legs {
				if l.Index != i || math.Abs(l.Geometry[0][0]-pts[i].Lon) > 0.000002 || math.Abs(l.Geometry[len(l.Geometry)-1][0]-pts[i+1].Lon) > 0.000002 {
					t.Fatal("waypoint order", v)
				}
			}
			if math.Abs(v.Distance-float64(n-1)*1735) > 3*float64(n) {
				t.Fatal(v)
			}
			proof["waypoints-"+string(rune('A'+n))] = v
		}
		v := calculate("g1", points)
		again := calculate("g1", points)
		if v.ID != again.ID {
			t.Fatal("same context/path changed identity")
		}
		for _, n := range []int{1, 17} {
			pts := []routinggraph.Point{}
			for i := range n {
				pts = append(pts, points[i%2])
			}
			request(servers["g1"], "POST", "/api/v1/routes/calculate", body(pts, "car", ""), 400, "MALFORMED_REQUEST")
		}
		request(servers["g1"], "POST", "/api/v1/routes/calculate", body([]routinggraph.Point{points[0], points[0]}, "car", ""), 422, "IDENTICAL_LOCATIONS")
		near := []routinggraph.Point{points[0], {Lon: 77.5921, Lat: 12.97}}
		v = calculate("g1", near)
		if v.Distance < 0 || v.Distance > 20 {
			t.Fatal("nearby semantics", v)
		}
	})
	t.Run("UnsupportedModesOptionsAndMalformedBounds", func(t *testing.T) {
		for _, p := range []string{"truck", "bicycle", "pedestrian", "motorcycle", "transit"} {
			request(servers["g1"], "POST", "/api/v1/routes/calculate", body(points, p, ""), 422, "CAPABILITY_UNAVAILABLE")
		}
		for _, field := range []string{`"engine":"http://private.invalid",`, `"costing":"auto",`, `"options":{"height_m":3},`, `"options":{"departure_time":"2026-10-20T12:00:00Z"},`, `"options":{"alternatives":1},`, `"options":{"traffic":true},`, `"options":{"units":"miles"},`, `"options":{"use_highways":1},`, `"options":null,`, `"graph_release":null,`, `"PROFILE":"car",`} {
			request(servers["g1"], "POST", "/api/v1/routes/calculate", "{"+field+base[1:], 400, "MALFORMED_REQUEST")
		}
		for _, change := range [][2]string{{`77.592`, `NaN`}, {`77.592`, `181`}, {`"lat":12.97`, `"lat":91`}, {`"lon":77.592`, `"LON":77.592`}, {`"profile":"car"`, `"profile":"car","profile":"truck"`}} {
			request(servers["g1"], "POST", "/api/v1/routes/calculate", strings.Replace(base, change[0], change[1], 1), 400, "MALFORMED_REQUEST")
		}
		request(servers["g1"], "POST", "/api/v1/routes/calculate", strings.Replace(base, `77.592`, `1e309`, 1), 422, "UNSAFE_NUMBER")
		for _, n := range []int{4095, 4096, 4097} {
			padded := base + strings.Repeat(" ", n-len(base))
			if n <= 4096 {
				request(servers["g1"], "POST", "/api/v1/routes/calculate", padded, 200, "")
			} else {
				request(servers["g1"], "POST", "/api/v1/routes/calculate", padded, 413, "PAYLOAD_TOO_LARGE")
			}
		}
		request(servers["g1"], "GET", "/api/v1/routes/calculate", "", 405, "METHOD_NOT_ALLOWED")
		request(servers["g1"], "GET", "/api/v1/routes/capabilities?engine=private", "", 400, "MALFORMED_REQUEST")
	})
	t.Run("GraphPinningStaleContextAndDefaultProductIsolation", func(t *testing.T) {
		request(servers["g2"], "POST", "/api/v1/routes/calculate", body(points, "car", leases["g1"].GraphRelease), 409, "RELEASE_MISMATCH")
		calculate("g1", points)
		product := start(Handler())
		request(product, "POST", "/api/v1/routes/calculate", base, 503, "GRAPH_UNAVAILABLE")
	})
	t.Run("NetworkQuotaCannotBeBypassedWithForwardedIdentity", func(t *testing.T) {
		policy := httpapi.DefaultControlPolicy("")
		policy.Network = 2
		controls := httpapi.NewControls(policy)
		s := start(controls.Wrap(CandidateHandler(nil)))
		request(s, "GET", "/api/v1/routes/capabilities", "", 200, "")
		request(s, "GET", "/api/v1/routes/capabilities", "", 200, "")
		request(s, "GET", "/api/v1/routes/capabilities", "", 429, "RATE_LIMITED")
	})
	t.Run("NativeProxyCancellationBusyOutageAndRecoveredCapacity", func(t *testing.T) {
		var mode atomic.Int32
		entered := make(chan struct{}, 1)
		cancelled := make(chan struct{}, 1)
		proxy := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			raw, _ := io.ReadAll(r.Body)
			isRoute := r.URL.Path == "/route" && bytes.Contains(raw, []byte(`"type":"break"`))
			if isRoute && mode.Load() == 1 {
				select {
				case entered <- struct{}{}:
				default:
				}
				select {
				case <-r.Context().Done():
					select {
					case cancelled <- struct{}{}:
					default:
					}
				case <-time.After(3 * time.Second):
				}
				return
			}
			if isRoute && mode.Load() == 2 {
				w.WriteHeader(503)
				_, _ = w.Write([]byte(`{"error_code":442,"error":"sensitive-native-canary"}`))
				return
			}
			up, _ := http.NewRequestWithContext(r.Context(), "POST", "http://"+os.Getenv("MAPS_ROUTE_PREFIX")+"-g1:8002"+r.URL.Path, bytes.NewReader(raw))
			up.Header.Set("Content-Type", "application/json")
			resp, e := http.DefaultClient.Do(up)
			if e != nil {
				w.WriteHeader(503)
				return
			}
			defer resp.Body.Close()
			w.WriteHeader(resp.StatusCode)
			_, _ = io.Copy(w, resp.Body)
		}))
		defer proxy.Close()
		root, e := os.OpenRoot("/fixtures/g1")
		if e != nil {
			t.Fatal(e)
		}
		defer root.Close()
		p, e := routinggraph.New(context.Background(), root, proxy.URL)
		if e != nil {
			t.Fatal(e)
		}
		defer p.Close()
		domain := CandidateHandler(p)
		released := make(chan struct{}, 1)
		s := start(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.Header.Get("X-Cancel-Test") == "owned" {
				defer func() { released <- struct{}{} }()
			}
			domain.ServeHTTP(w, r)
		}))
		mode.Store(1)
		ctx, cancel := context.WithCancel(context.Background())
		req, _ := http.NewRequestWithContext(ctx, "POST", s.URL+"/api/v1/routes/calculate", strings.NewReader(base))
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set("X-Cancel-Test", "owned")
		finished := make(chan error, 1)
		go func() {
			resp, e := s.Client().Do(req)
			if resp != nil {
				resp.Body.Close()
			}
			finished <- e
		}()
		select {
		case <-entered:
		case <-time.After(3 * time.Second):
			cancel()
			t.Fatal("route did not enter proxy")
		}
		request(s, "POST", "/api/v1/routes/calculate", base, 429, "ROUTING_BUSY")
		cancel()
		select {
		case <-cancelled:
		case <-time.After(time.Second):
			t.Fatal("cancel not propagated to upstream connection")
		}
		if <-finished == nil {
			t.Fatal("cancelled client succeeded")
		}
		// Explicit barrier confirms the worker has released after cancellation.
		select {
		case <-released:
		case <-time.After(time.Second):
			t.Fatal("handler capacity did not release")
		}
		mode.Store(0)
		request(s, "POST", "/api/v1/routes/calculate", base, 200, "")
		mode.Store(2)
		request(s, "POST", "/api/v1/routes/calculate", base, 503, "GRAPH_UNAVAILABLE")
		mode.Store(0)
		request(s, "POST", "/api/v1/routes/calculate", base, 200, "")
		mode.Store(1)
		started := time.Now()
		request(s, "POST", "/api/v1/routes/calculate", base, 503, "GRAPH_UNAVAILABLE")
		if time.Since(started) > 3*time.Second {
			t.Fatal("engine deadline exceeded")
		}
		mode.Store(0)
		request(s, "POST", "/api/v1/routes/calculate", base, 200, "")
	})
	if t.Failed() {
		return
	}
	for _, secret := range []string{"77.592", "12.97", "coordinate-token-canary", "sensitive-native-canary", "private.invalid"} {
		if strings.Contains(logs.snapshot(), secret) {
			t.Fatal("sensitive telemetry", secret)
		}
	}
	proof["privacy_log_bytes"] = len(logs.snapshot())
	raw, _ := json.MarshalIndent(proof, "", "  ")
	if e := os.WriteFile("/results/native.json", raw, 0600); e != nil {
		t.Fatal(e)
	}
	f, e := os.Create("/results/http.jsonl")
	if e != nil {
		t.Fatal(e)
	}
	for _, row := range rows {
		if e = json.NewEncoder(f).Encode(row); e != nil {
			t.Fatal(e)
		}
	}
	f.Close()
}

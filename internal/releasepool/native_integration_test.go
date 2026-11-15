//go:build integration

package releasepool

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"net/http/httputil"
	"net/url"
	"os"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/routinggraph"
)

// Actual pinned native engines are supervised by the bounded owned runner.
// The registry here is an explicit synthetic authority fixture, not source admission.
func TestNativePoolGraphChains(t *testing.T) {
	if os.Getenv("MAPS_POOL_FIXTURE") != "owned-disposable" {
		t.Skip("owned native fixture required")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 35*time.Second)
	defer cancel()
	m, r, ss := setup(t)
	readMetadata, revokeMetadata := seedCutoverMetadata(t, ctx)
	var pools []*routinggraph.Pool
	var outages []*atomic.Bool
	// Hold a successful native G1 reply at the transport boundary. The
	// application's request and lease must stay live across publication.
	var holdG1 atomic.Bool
	reachedG1, allowG1 := make(chan string, 2), make(chan struct{})
	for i, name := range []string{"g1", "g2"} {
		root, err := os.OpenRoot("/fixtures/" + name)
		if err != nil {
			t.Fatal(err)
		}
		defer root.Close()
		// Reuse each actual engine behind a disposable transport fault boundary.
		// Normal probes/routes still execute Valhalla; only the outage is injected.
		target, err := url.Parse("http://" + os.Getenv("MAPS_GRAPH_PREFIX") + "-" + name + ":8002")
		if err != nil {
			t.Fatal(err)
		}
		outage := &atomic.Bool{}
		outages = append(outages, outage)
		proxy := httputil.NewSingleHostReverseProxy(target)
		proxy.ErrorHandler = func(w http.ResponseWriter, _ *http.Request, _ error) { w.WriteHeader(503) }
		proxy.ModifyResponse = func(response *http.Response) error {
			path := response.Request.URL.Path
			if i == 0 && (path == "/route" || path == "/trace_attributes") && response.StatusCode == 200 && holdG1.Load() {
				reachedG1 <- path
				select {
				case <-allowG1:
				case <-response.Request.Context().Done():
					return response.Request.Context().Err()
				}
			}
			return nil
		}
		transport := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
			if outage.Load() {
				w.WriteHeader(503)
				return
			}
			proxy.ServeHTTP(w, req)
		}))
		defer transport.Close()
		p, err := routinggraph.New(ctx, root, transport.URL)
		if err != nil {
			t.Fatal(err)
		}
		defer p.Close()
		pools = append(pools, p)
		lease, err := p.Pin("")
		if err != nil {
			t.Fatal(err)
		}
		b := adapters(ss[i], nil)
		v := b["graph"]
		v.Probe = func(ctx context.Context) error { _, err := lease.Check(ctx); return err }
		lat := 12.97
		if i == 1 {
			lat = 13.07
		}
		v.Handler = http.HandlerFunc(func(w http.ResponseWriter, req *http.Request) {
			if req.URL.Path == "/match" {
				trace := fmt.Sprintf(`{"shape":[{"lon":77.592,"lat":%f},{"lon":77.6,"lat":%f},{"lon":77.608,"lat":%f}],"costing":"auto","shape_match":"map_snap","filters":{"action":"include","attributes":["edge.way_id","matched.point","matched.type"]}}`, lat, lat, lat)
				match, err := http.NewRequestWithContext(req.Context(), "POST", transport.URL+"/trace_attributes", strings.NewReader(trace))
				if err != nil {
					http.Error(w, "native input unavailable", 503)
					return
				}
				match.Header.Set("Content-Type", "application/json")
				result, err := transport.Client().Do(match)
				if err != nil {
					http.Error(w, "native unavailable", 503)
					return
				}
				defer result.Body.Close()
				raw, err := io.ReadAll(io.LimitReader(result.Body, 65537))
				if err != nil || len(raw) > 65536 {
					http.Error(w, "invalid native reply", 503)
					return
				}
				w.Header().Set("Content-Type", "application/json")
				w.WriteHeader(result.StatusCode)
				_, _ = w.Write(raw)
				return
			}
			route, err := lease.RouteAuto(req.Context(), []routinggraph.Point{{Lon: 77.592, Lat: lat}, {Lon: 77.608, Lat: lat}})
			if err != nil {
				http.Error(w, "native unavailable", 503)
				return
			}
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode(route)
		})
		b["graph"] = v
		// Actual readiness/route probes take their bounded native deadline.
		m.requestLimit = 15 * time.Second
		if i == 1 {
			for _, kind := range []string{"graph", "source"} {
				badRoot, err := os.OpenRoot("/corruption/corrupt-" + kind)
				if err != nil {
					t.Fatal(err)
				}
				defer badRoot.Close()
				badBackends := adapters(ss[i], nil)
				badGraph := v
				badGraph.Probe = func(check context.Context) error {
					badPool, e := routinggraph.New(check, badRoot, transport.URL)
					if e != nil {
						return e
					}
					defer badPool.Close()
					l, e := badPool.Pin("")
					if e != nil {
						return e
					}
					_, e = l.Check(check)
					return e
				}
				badBackends["graph"] = badGraph
				if err := m.Warm(ctx, ss[i].SHA256, badBackends); err == nil {
					t.Fatal("corrupt candidate warmed", kind)
				}
				old, e := m.Acquire(ctx, "")
				if e != nil || old.Snapshot().SHA256 != ss[0].SHA256 {
					t.Fatal("corruption replaced active", kind, e)
				}
				old.Close()
			}
			outage.Store(true)
			if err := m.Warm(ctx, ss[i].SHA256, b); err == nil {
				t.Fatal("bad native readiness canary accepted")
			}
			outage.Store(false)
			t.Log("Ownedactualgraph/sourcebytecorruptionandactual503readinesscanaryrefusedbeforewarm; verifiedG1remainsactive")
		}
		if err = m.Warm(ctx, ss[i].SHA256, b); err != nil {
			t.Fatal(name, err)
		}
	}
	old, err := m.Acquire(ctx, "")
	if err != nil {
		t.Fatal(err)
	}
	defer old.Close()
	readMetadata(old, "viewer", 200)
	released := false
	defer func() {
		if !released {
			close(allowG1)
		}
	}()
	holdG1.Store(true)
	started := time.Now()
	inflight := func(path string) <-chan *httptest.ResponseRecorder {
		result := make(chan *httptest.ResponseRecorder, 1)
		go func() {
			record := httptest.NewRecorder()
			old.Serve(record, httptest.NewRequest("GET", path, nil), "graph")
			result <- record
		}()
		return result
	}
	oldResponse, oldMatch := inflight("/route"), inflight("/match")
	held := map[string]bool{}
	for range 2 {
		select {
		case path := <-reachedG1:
			held[path] = true
		case <-ctx.Done():
			t.Fatal("real G1 route and match did not reach the reply barrier before switch", held)
		}
	}
	if !held["/route"] || !held["/trace_attributes"] {
		t.Fatal("both native operations must reach the reply barrier", held)
	}

	r.publish(ss[1].SHA256)
	green, err := m.Acquire(ctx, "")
	if err != nil {
		t.Fatal(err)
	}
	defer green.Close()
	var g2 routinggraph.Route
	greenProbe := httptest.NewRecorder()
	green.Serve(greenProbe, httptest.NewRequest("GET", "/route", nil), "graph")
	g2Pin, err := pools[1].Pin("")
	if err != nil || greenProbe.Code != 200 || json.Unmarshal(greenProbe.Body.Bytes(), &g2) != nil || g2.GraphRelease != g2Pin.GraphRelease {
		t.Fatal("fresh route failed to bind G2 while G1 response remained held", err)
	}
	assertMatch := func(response *httptest.ResponseRecorder, graph string, lat float64) {
		t.Helper()
		var match struct {
			Edges []struct {
				Way int `json:"way_id"`
			} `json:"edges"`
			Points []struct {
				Lat  float64 `json:"lat"`
				Type string  `json:"type"`
			} `json:"matched_points"`
		}
		if response.Code != 200 || response.Header().Get("X-Maps-Release") != graph ||
			json.Unmarshal(response.Body.Bytes(), &match) != nil || len(match.Edges) == 0 || len(match.Points) != 3 {
			t.Fatal("actual native trace response missing", response.Code, response.Body.String())
		}
		for _, edge := range match.Edges {
			if edge.Way != 101 {
				t.Fatal("trace diverged from independently authored corridor", edge.Way)
			}
		}
		for _, point := range match.Points {
			if point.Type != "matched" || point.Lat < lat-0.0001 || point.Lat > lat+0.0001 {
				t.Fatal("trace point used a different corridor", point)
			}
		}
	}
	greenMatch := httptest.NewRecorder()
	green.Serve(greenMatch, httptest.NewRequest("GET", "/match", nil), "graph")
	assertMatch(greenMatch, ss[1].SHA256, 13.07)
	readMetadata(green, "viewer", 200)
	revokeMetadata()
	readMetadata(old, "viewer", 404)
	readMetadata(green, "viewer", 404)
	readMetadata(green, "owner", 200)
	for _, result := range []<-chan *httptest.ResponseRecorder{oldResponse, oldMatch} {
		select {
		case <-result:
			t.Fatal("G1 returned while its actual native response was held")
		default:
		}
	}
	if err := m.Retire(ctx, ss[0].SHA256); err != ErrBusy {
		t.Fatal("retirement accepted with an active G1 chain", err)
	}
	holdG1.Store(false)
	close(allowG1)
	released = true
	select {
	case response := <-oldResponse:
		var g1 routinggraph.Route
		g1Pin, err := pools[0].Pin("")
		if err != nil || response.Code != 200 || json.Unmarshal(response.Body.Bytes(), &g1) != nil ||
			g1.GraphRelease != g1Pin.GraphRelease || g1.GraphRelease == g2.GraphRelease {
			t.Fatal("in-flight real G1 route did not retain its native graph", err)
		}
	case <-ctx.Done():
		t.Fatal("held G1 chain did not return")
	}
	select {
	case response := <-oldMatch:
		assertMatch(response, ss[0].SHA256, 12.97)
	case <-ctx.Done():
		t.Fatal("held G1 match did not return")
	}
	t.Logf("Actual G1 route and match held across publication; fresh G2 completed; retirement refused while G1 was held. elapsed_ms=%d request_deadline_ms=%d", time.Since(started).Milliseconds(), m.requestLimit.Milliseconds())
	for i, l := range []*Lease{old, green} {
		w := httptest.NewRecorder()
		l.Serve(w, httptest.NewRequest("GET", "/route", nil), "graph")
		var got routinggraph.Route
		if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &got) != nil {
			t.Fatal("native route", w.Code, w.Body.String())
		}
		expected, _ := pools[i].Pin("")
		if got.GraphRelease != expected.GraphRelease || got.ProfileRelease != expected.ProfileRelease || got.Distance < 1700 || got.Distance > 1800 || len(got.Legs) != 1 {
			t.Fatal("mixed/native context", got)
		}
		t.Logf("set=%s graph=%s profile=%s distance_m=%f", ss[i].Manifest.Name, got.GraphRelease, got.ProfileRelease, got.Distance)
	}
	// An old browser URL still uses G1 while new clients use G2.
	h, _ := m.Handler("/")
	w := get(t, h, "/v1/sets/"+ss[0].SHA256+"/graph/route")
	expected, _ := pools[0].Pin("")
	if w.Code != 200 || !strings.Contains(w.Body.String(), expected.GraphRelease) {
		t.Fatal(w.Code, w.Body.String())
	}
	// Fresh contexts reflect current native readiness after Warm. A transport
	// outage on active G2 refuses new contexts without replacing old G1 pins.
	ready := get(t, h, "/v1/context")
	if ready.Code != 200 || !strings.Contains(ready.Body.String(), ss[1].SHA256) {
		t.Fatal("native ready context", ready.Code, ready.Body.String())
	}
	outages[1].Store(true)
	unready := get(t, h, "/v1/context")
	if unready.Code != 503 || unready.Header().Get("Cache-Control") != "no-store" || strings.Contains(unready.Body.String(), ss[1].SHA256) {
		t.Fatal("native outage issued a context", unready.Code, unready.Body.String())
	}
	if old := get(t, h, "/v1/sets/"+ss[0].SHA256+"/graph/route"); old.Code != 200 || !strings.Contains(old.Body.String(), expected.GraphRelease) {
		t.Fatal("active outage replaced or disabled retained G1 pin", old.Code, old.Body.String())
	}
	outages[1].Store(false)
	if recovered := get(t, h, "/v1/context"); recovered.Code != 200 || !strings.Contains(recovered.Body.String(), ss[1].SHA256) {
		t.Fatal("native recovery changed release", recovered.Code, recovered.Body.String())
	}
	outages[1].Store(true)
	rollbackStarted := time.Now()
	r.publish(ss[0].SHA256)
	if current := get(t, h, "/v1/context"); current.Code != 200 || !strings.Contains(current.Body.String(), ss[0].SHA256) {
		t.Fatal("rollback context unavailable", current.Code)
	}
	if route := get(t, h, "/v1/sets/"+ss[0].SHA256+"/graph/route"); route.Code != 200 || !strings.Contains(route.Body.String(), expected.GraphRelease) {
		t.Fatal("rollback native journey unavailable", route.Code)
	}
	for _, service := range []string{"tiles", "search"} {
		if result := get(t, h, "/v1/sets/"+ss[0].SHA256+"/"+service+"/probe"); result.Code != 200 || !strings.Contains(result.Body.String(), ss[0].Manifest.Name) {
			t.Fatal("rollback protocol context mixed", service, result.Code)
		}
	}
	if time.Since(rollbackStarted) > 3*time.Second {
		t.Fatal("rollback local3sbudget exceeded")
	}
	t.Logf("NativeG2canary/outage→verifiedG1rollback elapsed_ms=%d budget_ms=3000; actualgraphroute andsynthetictile/searchprotocolcontextsallG1", time.Since(rollbackStarted).Milliseconds())
	outages[1].Store(false)
	r.publish(ss[1].SHA256)
	old.Close()
	if err := m.Retire(ctx, ss[0].SHA256); err != ErrBusy {
		t.Fatal("retirement must still respect the session window after G1 drains", err)
	}
	now := m.clock()
	m.clock = func() time.Time { return now.Add(m.window + time.Second) }
	if err := m.Retire(ctx, ss[0].SHA256); err != nil {
		t.Fatal("retirement failed after the session window and drain", err)
	}
	if stale := get(t, h, "/v1/sets/"+ss[0].SHA256+"/graph/route"); stale.Code != 409 {
		t.Fatal("retired G1 pin did not request explicit reload", stale.Code)
	}
	t.Logf("Drained G1 retained for session_window_ms=%d, removed after controlled clock advance", m.window.Milliseconds())
}

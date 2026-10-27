//go:build integration

package releasepool

import (
	"context"
	"encoding/json"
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
	ctx, cancel := context.WithTimeout(context.Background(), 30*time.Second)
	defer cancel()
	m, r, ss := setup(t)
	var pools []*routinggraph.Pool
	var outages []*atomic.Bool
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
	r.publish(ss[1].SHA256)
	green, err := m.Acquire(ctx, "")
	if err != nil {
		t.Fatal(err)
	}
	defer green.Close()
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
}

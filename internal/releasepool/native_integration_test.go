//go:build integration

package releasepool

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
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
	for i, name := range []string{"g1", "g2"} {
		root, err := os.OpenRoot("/fixtures/" + name)
		if err != nil {
			t.Fatal(err)
		}
		defer root.Close()
		p, err := routinggraph.New(ctx, root, "http://"+os.Getenv("MAPS_GRAPH_PREFIX")+"-"+name+":8002")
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
}

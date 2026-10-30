//go:build integration

package releasestartup

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/nativelease"
	"mapsservice.local/maps/internal/routinggraph"
)

// Uses the same immutable eight-file G1 and pinned Linux image as the raw
// inherited-reader proof. This adds configured ownership/lifecycle assertions;
// it is not the database/Martin/Nominatim product composition acceptance.
func TestNativeManagedGraphHostLifecycle(t *testing.T) {
	if os.Getenv("MAPS_NATIVE_READER_FIXTURE") != "owned-disposable" {
		t.Skip("owned pinned Valhalla fixture required")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 85*time.Second)
	defer cancel()
	base, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	control := filepath.Join(base, "leases")
	if os.Mkdir(control, 0700) != nil || os.WriteFile(filepath.Join(control, nativelease.MarkerName), []byte(nativelease.Marker), 0600) != nil {
		t.Fatal("owned lease fixture")
	}
	executable, err := exec.LookPath("valhalla_service")
	if err != nil {
		t.Fatal(err)
	}
	executable, err = filepath.EvalSymlinks(executable)
	if err != nil {
		t.Fatal(err)
	}
	raw, err := os.ReadFile(executable)
	if err != nil {
		t.Fatal(err)
	}
	sum := sha256.Sum256(raw)
	root, err := os.OpenRoot("/data")
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	graph, err := routinggraph.Verify(ctx, root)
	if err != nil {
		t.Fatal(err)
	}
	c := configuration()
	c.GraphDirectory = "/data"
	c.GraphEngineURL = "http://127.0.0.1:8002"
	c.ManagedGraph = &ManagedGraphConfig{Version: 1, LeaseDirectory: control, ReleaseSetSHA256: strings.Repeat("a", 64), GraphRelease: graph.Release, Executable: executable, ExecutableSHA256: hex.EncodeToString(sum[:])}
	configRaw, _ := json.Marshal(c)
	c, err = decode(configRaw)
	if err != nil {
		t.Fatal(err)
	}
	before := map[string]string{}
	for name := range graph.Files {
		b, e := os.ReadFile("/data/" + name)
		if e != nil {
			t.Fatal(e)
		}
		s := sha256.Sum256(b)
		before[name] = hex.EncodeToString(s[:])
	}
	b, _ := os.ReadFile("/data/manifest.json")
	manifestSum := sha256.Sum256(b)
	before["manifest.json"] = hex.EncodeToString(manifestSum[:])
	// Every refusal below happens before child creation; never adopt this listener.
	for _, kind := range []string{"set", "graph", "executable", "cancelled"} {
		bad := c
		pin := *c.ManagedGraph
		bad.ManagedGraph = &pin
		bounded := ctx
		switch kind {
		case "set":
			pin.ReleaseSetSHA256 = strings.Repeat("d", 64)
		case "graph":
			pin.GraphRelease = "sha256:" + strings.Repeat("d", 64)
		case "executable":
			pin.ExecutableSHA256 = strings.Repeat("d", 64)
		case "cancelled":
			x, stop := context.WithCancel(ctx)
			stop()
			bounded = x
		}
		if m, e := startManagedGraph(bounded, bad, c.ManagedGraph.ReleaseSetSHA256); e == nil || m != nil {
			t.Fatal("invalid managed pin created child", kind, e)
		}
	}
	listener, err := net.Listen("tcp", "127.0.0.1:8002")
	if err != nil {
		t.Fatal(err)
	}
	if m, e := startManagedGraph(ctx, c, c.ManagedGraph.ReleaseSetSHA256); e == nil || m != nil {
		t.Fatal("external listener adopted", e)
	}
	_ = listener.Close()
	observer, err := nativelease.Open(control)
	if err != nil {
		t.Fatal(err)
	}
	defer observer.Close()
	m, err := startManagedGraph(ctx, c, c.ManagedGraph.ReleaseSetSHA256)
	if err != nil {
		t.Fatal("configured actual start", err)
	}
	// Cleanup never treats a timed out request as successful native reap.
	cleanup := func(m *managedGraph) {
		x, stop := context.WithTimeout(context.Background(), 35*time.Second)
		defer stop()
		if m.stop(x) != nil {
			if e := m.stop(x); e != nil {
				t.Error("owned managed teardown", e)
			}
		}
	}
	defer cleanup(m)
	if m.process.OwnsTCPPort(8002) != nil {
		t.Fatal("reachable engine lacks exact child listener")
	}
	for name := range before {
		if e := observer.Retire(ctx, "/data/"+name, func(context.Context) error { t.Error("live managed child reached action"); return nil }); !errors.Is(e, nativelease.ErrBusy) {
			t.Fatal("complete graph closure not leased", name, e)
		}
	}
	// Independent route from the original source coordinates, not config output.
	pool, err := routinggraph.New(ctx, root, c.GraphEngineURL)
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	lease, err := pool.Pin(graph.Release)
	if err != nil {
		t.Fatal(err)
	}
	route, err := lease.RouteAuto(ctx, []routinggraph.Point{{Lon: 77.592, Lat: 12.97}, {Lon: 77.608, Lat: 12.97}})
	if err != nil || route.Distance < 1700 || route.Distance > 1800 {
		t.Fatal("source route", err, route.Distance)
	}
	closed := 0
	h := &Host{Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(204) }), drain: m.stop, close: func() { closed++ }}
	started := time.Now()
	probeCalled := false
	_, guardedErr := m.guardProbe(func(context.Context) (routinggraph.Proof, error) {
		probeCalled = true
		if e := h.Close(); e != nil {
			return routinggraph.Proof{}, e
		}
		return routinggraph.Proof{Status: "candidate_ready"}, nil
	})(ctx)
	if guardedErr == nil || !probeCalled || closed != 1 {
		t.Fatal("successful native proof escaped child exit during operation")
	}
	probeCalled = false
	if _, e := m.guardProbe(func(context.Context) (routinggraph.Proof, error) {
		probeCalled = true
		return routinggraph.Proof{Status: "candidate_ready"}, nil
	})(ctx); e == nil || probeCalled {
		t.Fatal("dead child adopted a replacement proof")
	}

	normalDrain := time.Since(started)
	select {
	case <-m.process.Done():
	default:
		t.Fatal("host reported drain before reap")
	}
	if m.process.OwnsTCPPort(8002) == nil {
		t.Fatal("reaped child still owns listener")
	}
	// Reconstruct ownership from the same explicit config and immutable graph.
	next, err := startManagedGraph(ctx, c, c.ManagedGraph.ReleaseSetSHA256)
	if err != nil {
		t.Fatal("managed restart", err)
	}
	defer cleanup(next)
	nextClosed := 0
	nextHost := &Host{Handler: h.Handler, drain: next.stop, close: func() { nextClosed++ }}
	expired, stop := context.WithCancel(ctx)
	stop()
	if nextHost.Shutdown(expired) == nil || nextClosed != 0 {
		t.Fatal("cancelled drain claimed success")
	}
	w := httptest.NewRecorder()
	nextHost.ServeHTTP(w, httptest.NewRequest("GET", "http://localhost/healthz", nil))
	if w.Code != 503 {
		t.Fatal("cancelled native shutdown kept serving")
	}
	if nextHost.Close() != nil || nextClosed != 1 {
		t.Fatal("explicit shutdown retry did not confirm reap")
	}
	for name, want := range before {
		b, e := os.ReadFile("/data/" + name)
		s := sha256.Sum256(b)
		if e != nil || hex.EncodeToString(s[:]) != want {
			t.Fatal("managed lifetime changed graph", name, e)
		}
	}
	// Empty callback records the physical fence without deleting any fixture.
	for name := range before {
		if e := observer.Retire(ctx, "/data/"+name, func(context.Context) error { return nil }); e != nil {
			t.Fatal("reaped host retained physical reader", e)
		}
	}
	fmt.Printf("ManagedHostProof files=%d route_metres=%.3f listener_owned=true restart=true cancelled_drain_refused=true reap_retry=true payloads_unchanged=true dead_child_refused=true normal_drain_ms=%d\n", len(before), route.Distance, normalDrain.Milliseconds())
}

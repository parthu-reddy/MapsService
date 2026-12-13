package routinggraph

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

// countryEngine is a fake Valhalla that counts each kind of call. Path traces
// return way traceWays[n] for the n-th trace (the last one repeats); hold, when
// set, blocks directions routes until released.
type countryEngine struct {
	status, canary, routes, traces atomic.Int32
	inFlight, maxInFlight          atomic.Int32
	traceWays                      []int
	hold                           chan struct{}
}

func (f *countryEngine) serve(t *testing.T) *httptest.Server {
	body := strings.ReplaceAll(routeJSON, `"summary":{`, `"summary":{"has_ferry":false,`)
	return httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		raw, _ := io.ReadAll(r.Body)
		switch {
		case r.URL.Path == "/status":
			f.status.Add(1)
			_, _ = w.Write([]byte(`{"version":"` + EngineVersion + `","has_tiles":true}`))
		case r.URL.Path == "/trace_attributes":
			n := int(f.traces.Add(1)) - 1
			way := f.traceWays[min(n, len(f.traceWays)-1)]
			_, _ = fmt.Fprintf(w, "{\"shape\":\"_`svW_{y~rC?_sN?_sN\",\"edges\":[{\"id\":%d,\"way_id\":%d,\"forward\":true,\"begin_shape_index\":0,\"end_shape_index\":2,\"travel_mode\":\"drive\"}]}", 9007199254740000+way, way)
		case r.URL.Path == "/route" && r.Header.Get("Content-Type") == "application/json" && !bytes.Contains(raw, []byte(`"alternates"`)):
			f.canary.Add(1)
			_, _ = w.Write([]byte(body))
		case r.URL.Path == "/route":
			f.routes.Add(1)
			now := f.inFlight.Add(1)
			for {
				old := f.maxInFlight.Load()
				if now <= old || f.maxInFlight.CompareAndSwap(old, now) {
					break
				}
			}
			if f.hold != nil {
				<-f.hold
			}
			f.inFlight.Add(-1)
			_, _ = w.Write([]byte(body))
		default:
			t.Errorf("unexpected engine call %s", r.URL.Path)
			w.WriteHeader(404)
		}
	}))
}

// countryPool opens a real country pool (NewSourceDevelopment) on the fake engine;
// ways 1 and 2 are private in the original source, every other way is open.
func countryPool(t *testing.T, f *countryEngine, verify func(context.Context) error) *RegionalDevelopment {
	t.Helper()
	engine := f.serve(t)
	t.Cleanup(engine.Close)
	root := structural(t)
	if _, e := Seal(context.Background(), root); e != nil {
		t.Fatal(e)
	}
	fixture, e := New(context.Background(), root, engine.URL)
	if e != nil {
		t.Fatal(e)
	}
	defer fixture.Close()
	policy := func(_ context.Context, way, _ string) (string, bool) {
		if way == "1" || way == "2" {
			return "private", true
		}
		return "", true
	}
	r, e := NewSourceDevelopment(context.Background(), engine.URL, fixture.manifest.Release, fixture.profile, policy, verify)
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(r.Close)
	f.status.Store(0)
	f.canary.Store(0)
	return r
}

func TestCountryDirectionsChecksReadinessOncePerRequest(t *testing.T) {
	var verified atomic.Int32
	f := &countryEngine{traceWays: []int{1, 2, 3}}
	r := countryPool(t, f, func(context.Context) error { verified.Add(1); return nil })
	verified.Store(0)
	out, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"})
	if e != nil || len(out) != 1 || out[0].EdgeWalks[0][0].Way != "3" {
		t.Fatal("route avoiding the two private ways not returned", e)
	}
	// One readiness proof (status + canary) for the whole request; three native
	// searches (two denied, one allowed) and one path trace per search.
	if f.status.Load() != 1 || f.canary.Load() != 1 || f.routes.Load() != 3 || f.traces.Load() != 3 {
		t.Fatalf("engine calls status=%d canary=%d routes=%d traces=%d", f.status.Load(), f.canary.Load(), f.routes.Load(), f.traces.Load())
	}
	// Each engine response is still verified against the pinned graph: the
	// readiness proof's verify and status, plus one per route and trace response.
	if verified.Load() < 1+f.routes.Load()+f.traces.Load() {
		t.Fatalf("engine responses not each verified: %d", verified.Load())
	}
}

func TestCountryDirectionsRetryBudgetUnchanged(t *testing.T) {
	f := &countryEngine{traceWays: []int{1, 2, 1, 2}}
	r := countryPool(t, f, func(context.Context) error { return nil })
	if _, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"}); !errors.Is(e, ErrRouteAccess) {
		t.Fatal("repeated denied path not refused", e)
	}
	// Ways 1 and 2 give two distinct edges; the third attempt adds nothing new.
	if f.routes.Load() != 3 || f.status.Load() != 1 {
		t.Fatalf("routes=%d status=%d", f.routes.Load(), f.status.Load())
	}
	// A path with a new denied edge every time stops after four searches.
	f2 := &countryEngine{}
	for i := 10; i < 20; i++ {
		f2.traceWays = append(f2.traceWays, i)
	}
	r2 := countryPool(t, f2, func(context.Context) error { return nil })
	r2.pool.sourcePolicy = func(context.Context, string, string) (string, bool) { return "private", true }
	if _, e := r2.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"}); !errors.Is(e, ErrRouteAccess) || f2.routes.Load() != 4 {
		t.Fatal("retry budget changed", e, f2.routes.Load())
	}
}

func TestCountryPoolRunsTwoEngineOperationsAtOnce(t *testing.T) {
	f := &countryEngine{traceWays: []int{3}, hold: make(chan struct{})}
	var release sync.Once
	t.Cleanup(func() { release.Do(func() { close(f.hold) }) })
	r := countryPool(t, f, func(context.Context) error { return nil })
	if s := r.QueueSnapshot(); s.Capacity != 2 || CountryEngineSlots != 2 {
		t.Fatalf("country pool capacity %+v", s)
	}
	results := make(chan error, 2)
	for i := 0; i < 2; i++ {
		go func() {
			_, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"})
			results <- e
		}()
	}
	waitFor(t, func() bool { return f.inFlight.Load() == 2 })
	release.Do(func() { close(f.hold) })
	for i := 0; i < 2; i++ {
		if e := <-results; e != nil {
			t.Fatal("concurrent request failed", e)
		}
	}
	if s := r.QueueSnapshot(); f.maxInFlight.Load() != 2 || s.InFlight != 0 || s.WaitingOperations != 0 {
		t.Fatalf("max in flight %d, snapshot %+v", f.maxInFlight.Load(), s)
	}
}

// Route and trace operations of a country request wait at most SlotWait for a
// slot (after the request's readiness check has already queued for one).
func TestCountrySlotWaitIsBounded(t *testing.T) {
	p := &Pool{gate: make(chan struct{}, CountryEngineSlots), countryBudget: true}
	p.gate <- struct{}{}
	p.gate <- struct{}{}
	started := time.Now()
	done := make(chan bool)
	go func() { done <- p.acquire(context.Background()) }()
	waitFor(t, func() bool { return p.QueueSnapshot().WaitingOperations == 1 })
	if <-done {
		t.Fatal("slot taken while both were held")
	}
	if waited := time.Since(started); waited < SlotWait || waited > SlotWait+time.Second {
		t.Fatalf("slot wait %v", waited)
	}
	// A slot freed during the wait is taken.
	go func() { done <- p.acquire(context.Background()) }()
	waitFor(t, func() bool { return p.QueueSnapshot().WaitingOperations == 1 })
	p.release()
	if !<-done || p.QueueSnapshot().WaitingOperations != 0 || p.QueueSnapshot().InFlight != 2 {
		t.Fatalf("freed slot not taken: %+v", p.QueueSnapshot())
	}
}

func TestFixturePoolStillRefusesABusySlotAtOnce(t *testing.T) {
	p := &Pool{gate: make(chan struct{}, 1)}
	p.gate <- struct{}{}
	started := time.Now()
	if p.acquire(context.Background()) || time.Since(started) > 50*time.Millisecond {
		t.Fatal("non-country pool waited for a slot")
	}
	p.countryBudget = true
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if p.acquire(ctx) {
		t.Fatal("cancelled wait took a slot")
	}
}

func TestCountryDirectionsLogsAttemptsWithoutLocations(t *testing.T) {
	var buf bytes.Buffer
	previous := slog.Default()
	slog.SetDefault(slog.New(slog.NewJSONHandler(&buf, nil)))
	defer slog.SetDefault(previous)
	f := &countryEngine{traceWays: []int{1, 3}}
	r := countryPool(t, f, func(context.Context) error { return nil })
	buf.Reset()
	if _, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"}); e != nil {
		t.Fatal(e)
	}
	var line map[string]any
	for _, raw := range bytes.Split(bytes.TrimSpace(buf.Bytes()), []byte("\n")) {
		var rec map[string]any
		if json.Unmarshal(raw, &rec) == nil && rec["operation"] == "country_directions" {
			line = rec
		}
		if bytes.Contains(raw, []byte("country_directions")) && (bytes.Contains(raw, []byte("77.59")) || bytes.Contains(raw, []byte("9007199254740001"))) {
			t.Fatal("log carries a location or edge identity")
		}
	}
	if line == nil || line["attempts"] != float64(2) || line["avoided_edges"] != float64(1) || line["error_kind"] != "none" || line["stage"] != "response" {
		t.Fatalf("country_directions log %v", line)
	}
	if d, ok := line["duration_seconds"].(float64); !ok || d < 0 {
		t.Fatalf("duration %v", line["duration_seconds"])
	}
}

func waitFor(t *testing.T, ok func() bool) {
	t.Helper()
	deadline := time.Now().Add(3 * time.Second)
	for !ok() {
		if time.Now().After(deadline) {
			t.Fatal("condition not reached")
		}
		time.Sleep(2 * time.Millisecond)
	}
}

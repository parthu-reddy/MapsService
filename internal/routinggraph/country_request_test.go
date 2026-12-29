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
	hold, holdStatus               chan struct{}
	mu                             sync.Mutex
	routeBodies                    [][]byte
	// protobufFails answers searches with exclusions "no route"; protobufAlternate
	// adds an alternate to them that was not asked for.
	protobufFails, protobufAlternate atomic.Bool
	// offers answers a search that asks for alternates with two of them.
	offers bool
	// refuses answers that many first searches with "no road near a stop"; locates holds the nearest-road answers in turn
	// (the last one repeats; without any, no road is near) and asked what each question was.
	refuses atomic.Int32
	locates []string
	asked   [][]byte
	// answer, when set, answers a search or a path walk itself; status 0 leaves the call to the rest.
	answer func(path string, raw []byte) (status int, body []byte)
}

func (f *countryEngine) serve(t *testing.T) *httptest.Server {
	body := strings.ReplaceAll(routeJSON, `"summary":{`, `"summary":{"has_ferry":false,`)
	return httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		raw, _ := io.ReadAll(r.Body)
		if f.answer != nil && (r.URL.Path == "/trace_attributes" || bytes.Contains(raw, []byte(`"alternates"`))) {
			if status, body := f.answer(r.URL.Path, raw); status != 0 {
				w.WriteHeader(status)
				_, _ = w.Write(body)
				return
			}
		}
		switch {
		case r.URL.Path == "/status":
			f.status.Add(1)
			if f.holdStatus != nil {
				<-f.holdStatus
			}
			_, _ = w.Write([]byte(`{"version":"` + EngineVersion + `","has_tiles":true}`))
		case r.URL.Path == "/trace_attributes":
			n := int(f.traces.Add(1)) - 1
			way := f.traceWays[min(n, len(f.traceWays)-1)]
			_, _ = fmt.Fprintf(w, "{\"shape\":\"_`svW_{y~rC?_sN?_sN\",\"edges\":[{\"id\":%d,\"way_id\":%d,\"forward\":true,\"begin_shape_index\":0,\"end_shape_index\":2,\"travel_mode\":\"drive\"}]}", 9007199254740000+way, way)
		case r.URL.Path == "/route" && r.Header.Get("Content-Type") == "application/json" && !bytes.Contains(raw, []byte(`"alternates"`)):
			f.canary.Add(1)
			_, _ = w.Write([]byte(body))
		case r.URL.Path == "/route":
			f.mu.Lock()
			f.routeBodies = append(f.routeBodies, append([]byte(r.Header.Get("Content-Type")+"\n"), raw...))
			f.mu.Unlock()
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
			if f.refuses.Add(-1) >= 0 {
				w.WriteHeader(400)
				_, _ = w.Write([]byte(`{"error_code":171}`))
				return
			}
			protobuf := r.Header.Get("Content-Type") == "application/x-protobuf"
			switch {
			case protobuf && f.protobufFails.Load():
				w.WriteHeader(400)
				_, _ = w.Write([]byte(`{"error_code":442}`))
			case protobuf && f.protobufAlternate.Load():
				_, _ = w.Write([]byte(strings.Replace(body, `{"trip":`, `{"alternates":[`+body+`],"trip":`, 1)))
			case f.offers && bytes.Contains(raw, []byte(`"alternates":2`)):
				_, _ = w.Write([]byte(strings.Replace(body, `{"trip":`, `{"alternates":[`+body+`,`+body+`],"trip":`, 1)))
			default:
				_, _ = w.Write([]byte(body))
			}
		case r.URL.Path == "/locate":
			f.mu.Lock()
			answer := `[{"edges":[]},{"edges":[]}]`
			if len(f.locates) > 0 {
				answer = f.locates[min(len(f.asked), len(f.locates)-1)]
			}
			f.asked = append(f.asked, raw)
			f.mu.Unlock()
			if answer == "" {
				w.WriteHeader(500)
				return
			}
			_, _ = w.Write([]byte(answer))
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
	// Forget the construction check so each test sees its own requests' checks.
	r.pool.checkedAt = time.Time{}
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
	if line == nil || line["attempts"] != float64(2) || line["avoided_edges"] != float64(1) || line["error_kind"] != "none" || line["stage"] != "response" ||
		line["readiness_reused"] != false || line["avoid_reused"] != false {
		t.Fatalf("country_directions log %v", line)
	}
	if d, ok := line["duration_seconds"].(float64); !ok || d < 0 {
		t.Fatalf("duration %v", line["duration_seconds"])
	}
}

// A country pool answers checks from one proof for CheckReuse after it
// started, shares one check between concurrent callers and never reuses a
// failed check.
func TestCountryReadinessProofIsSharedBriefly(t *testing.T) {
	var verified atomic.Int32
	var failing atomic.Bool
	f := &countryEngine{traceWays: []int{3}}
	r := countryPool(t, f, func(context.Context) error {
		verified.Add(1)
		if failing.Load() {
			return errors.New("artifact changed")
		}
		return nil
	})
	now := time.Unix(1_800_000_000, 0)
	var clock sync.Mutex
	r.pool.now = func() time.Time { clock.Lock(); defer clock.Unlock(); return now }
	advance := func(d time.Duration) { clock.Lock(); now = now.Add(d); clock.Unlock() }
	check := func() (bool, error) { _, reused, e := r.lease.checkShared(context.Background()); return reused, e }

	if reused, e := check(); e != nil || reused || f.status.Load() != 1 || f.canary.Load() != 1 {
		t.Fatal("first check", reused, e, f.status.Load(), f.canary.Load())
	}
	advance(CheckReuse - time.Millisecond)
	if reused, e := check(); e != nil || !reused || f.status.Load() != 1 {
		t.Fatal("proof not reused inside the window", reused, e, f.status.Load())
	}
	advance(time.Millisecond)
	if reused, e := check(); e != nil || reused || f.status.Load() != 2 || f.canary.Load() != 2 {
		t.Fatal("proof reused at the window's end", reused, e, f.status.Load())
	}

	advance(CheckReuse)
	failing.Store(true)
	verified.Store(0)
	for i := 1; i <= 2; i++ {
		if _, e := check(); !errors.Is(e, ErrUnavailable) || verified.Load() != int32(i) {
			t.Fatal("failed check reused or not refused", e, verified.Load())
		}
	}
	failing.Store(false)
	if reused, e := check(); e != nil || reused || f.status.Load() != 3 {
		t.Fatal("recovered check", reused, e, f.status.Load())
	}

	// Five concurrent callers after the window share one engine check.
	// Held engine calls are released even when an assertion fails first.
	hold := func() func() {
		f.holdStatus = make(chan struct{})
		var once sync.Once
		release := func() { once.Do(func() { close(f.holdStatus) }) }
		t.Cleanup(release)
		return release
	}
	advance(CheckReuse)
	release := hold()
	results := make(chan error, 5)
	for i := 0; i < 5; i++ {
		go func() { _, e := check(); results <- e }()
	}
	waitFor(t, func() bool { return f.status.Load() >= 4 })
	time.Sleep(20 * time.Millisecond)
	release()
	for i := 0; i < 5; i++ {
		if e := <-results; e != nil {
			t.Fatal("shared check failed", e)
		}
	}
	if f.status.Load() != 4 || f.canary.Load() != 4 {
		t.Fatalf("concurrent callers ran %d checks", f.status.Load()-3)
	}
	// A caller whose context ends while another caller's check runs is refused.
	advance(CheckReuse)
	release = hold()
	go func() { _, e := check(); results <- e }()
	waitFor(t, func() bool { return f.status.Load() == 5 })
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Millisecond)
	defer cancel()
	if _, _, e := r.lease.checkShared(ctx); !errors.Is(e, ErrUnavailable) {
		t.Fatal("waiter outlived its context", e)
	}
	release()
	if e := <-results; e != nil {
		t.Fatal(e)
	}
}

// A repeated country request sends the exact native search the previous
// request's retries ended with, once, and gets the same route.
func TestRepeatedCountryRouteStartsFromKnownAvoid(t *testing.T) {
	var buf bytes.Buffer
	previous := slog.Default()
	slog.SetDefault(slog.New(slog.NewJSONHandler(&buf, nil)))
	defer slog.SetDefault(previous)
	f := &countryEngine{traceWays: []int{1, 2, 3}}
	r := countryPool(t, f, func(context.Context) error { return nil })
	first, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"})
	if e != nil || f.routes.Load() != 3 {
		t.Fatal("first request", e, f.routes.Load())
	}
	buf.Reset()
	second, e := r.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"})
	if e != nil || f.routes.Load() != 4 || f.traces.Load() != 4 || len(second) != 1 || second[0].ID != first[0].ID || second[0].EdgeWalks[0][0].Way != "3" {
		t.Fatal("repeat did not start from the known avoid state", e, f.routes.Load(), f.traces.Load())
	}
	if !bytes.Equal(f.routeBodies[3], f.routeBodies[2]) || !bytes.HasPrefix(f.routeBodies[3], []byte("application/x-protobuf\n")) {
		t.Fatal("repeat's native search differs from the last retry")
	}
	var line map[string]any
	_ = json.Unmarshal(bytes.TrimSpace(buf.Bytes()), &line)
	if line["attempts"] != float64(1) || line["avoided_edges"] != float64(2) || line["avoid_reused"] != true || line["readiness_reused"] != true {
		t.Fatalf("repeat log %v", line)
	}
	// Other points, profile options or a truck vehicle are separate requests.
	other := []Point{routePoints[0], {Lon: routePoints[1].Lon + .001, Lat: routePoints[1].Lat}}
	if avoidKey("g", routePoints, ProfileOptions{Profile: "car"}, false) == avoidKey("g", other, ProfileOptions{Profile: "car"}, false) ||
		avoidKey("g", routePoints, ProfileOptions{Profile: "car"}, false) == avoidKey("g", routePoints, ProfileOptions{Profile: "car", ExcludeFerries: true}, false) ||
		avoidKey("g", routePoints, ProfileOptions{Profile: "car"}, false) == avoidKey("g", routePoints, ProfileOptions{Profile: "car"}, true) ||
		avoidKey("g", routePoints, ProfileOptions{Profile: "car"}, false) == avoidKey("h", routePoints, ProfileOptions{Profile: "car"}, false) {
		t.Fatal("distinct requests share an avoid key")
	}
	r.Directions(context.Background(), other, ProfileOptions{Profile: "car"})
	if !bytes.HasPrefix(f.routeBodies[4], []byte("application/json\n")) {
		t.Fatal("a different request started with remembered exclusions")
	}
	// A refused request is not remembered.
	f2 := &countryEngine{traceWays: []int{1, 2, 1, 2}}
	r2 := countryPool(t, f2, func(context.Context) error { return nil })
	for i := 0; i < 2; i++ {
		if _, e := r2.Directions(context.Background(), routePoints, ProfileOptions{Profile: "car"}); !errors.Is(e, ErrRouteAccess) {
			t.Fatal(e)
		}
	}
	// The second request starts with no exclusions: its first search is JSON.
	if len(r2.pool.avoidMemo) != 0 || !bytes.HasPrefix(f2.routeBodies[3], []byte("application/json\n")) {
		t.Fatal("refusal remembered", len(r2.pool.avoidMemo), f2.routes.Load())
	}
}

// A remembered start keeps the retries' contract: one route, no alternates, and
// a request that ends in an engine refusal is not remembered.
func TestRememberedAvoidKeepsTheRetryContract(t *testing.T) {
	f := &countryEngine{traceWays: []int{3}}
	r := countryPool(t, f, func(context.Context) error { return nil })
	opt := ProfileOptions{Profile: "car"}
	r.pool.rememberAvoid(avoidKey(r.lease.GraphRelease, routePoints, opt, true), avoidState{edges: []uint64{9007199254740001}, attempts: 1})
	f.protobufAlternate.Store(true)
	// Refused at the response check, before any path is traced.
	if out, e := r.lease.directions(context.Background(), routePoints, opt); !errors.Is(e, ErrResponse) || f.routes.Load() != 1 || f.traces.Load() != 0 {
		t.Fatal("remembered start accepted an alternate the retry never asks for", len(out), e, f.traces.Load())
	}

	f2 := &countryEngine{traceWays: []int{1, 3}}
	r2 := countryPool(t, f2, func(context.Context) error { return nil })
	f2.protobufFails.Store(true)
	if _, e := r2.Directions(context.Background(), routePoints, opt); !errors.Is(e, ErrRouteAccess) || len(r2.pool.avoidMemo) != 0 {
		t.Fatal("refused retry remembered", e, len(r2.pool.avoidMemo))
	}
}

func TestAvoidMemoIsBounded(t *testing.T) {
	p := &Pool{}
	for i := 0; i <= AvoidMemoEntries; i++ {
		p.rememberAvoid(fmt.Sprint(i), avoidState{edges: []uint64{uint64(i + 1)}, attempts: 1})
	}
	if _, ok := p.knownAvoid("0"); ok || len(p.avoidMemo) != AvoidMemoEntries || len(p.avoidOrder) != AvoidMemoEntries {
		t.Fatal("memo not bounded", len(p.avoidMemo))
	}
	s, _ := p.knownAvoid("1")
	s.edges[0] = 99
	if again, _ := p.knownAvoid("1"); again.edges[0] != 2 {
		t.Fatal("caller can change the remembered state")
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

// A second or third route on the country graph is a bonus: one that is private or repeated is left out, and the first
// route is still answered. A first route that needs a retry gets one route, as before.
func TestCountryAlternativesNeverCostTheFirstRoute(t *testing.T) {
	for name, c := range map[string]struct {
		ways, want []int
		searches   int32
	}{
		"three routes":              {[]int{3, 4, 5}, []int{3, 4, 5}, 1},
		"private second route":      {[]int{3, 1, 5}, []int{3, 5}, 1},
		"repeated second route":     {[]int{3, 3, 5}, []int{3, 5}, 1},
		"no usable second or third": {[]int{3, 1, 2}, []int{3}, 1},
		"private first route":       {[]int{1, 4, 5}, []int{4}, 2},
	} {
		t.Run(name, func(t *testing.T) {
			f := &countryEngine{traceWays: c.ways, offers: true}
			r := countryPool(t, f, func(context.Context) error { return nil })
			out, e := r.Alternatives(context.Background(), routePoints, ProfileOptions{Profile: "car"})
			if e != nil || len(out) != len(c.want) || f.routes.Load() != c.searches {
				t.Fatal("routes", e, len(out), f.routes.Load())
			}
			for i, way := range c.want {
				if out[i].EdgeWalks[0][0].Way != fmt.Sprint(way) {
					t.Fatalf("route %d uses way %s, want %d", i, out[i].EdgeWalks[0][0].Way, way)
				}
			}
		})
	}
}

// Directions, a long request and a request with a stop on the way ask the engine for one route.
func TestCountryAlternativesOnlyForTwoNearStops(t *testing.T) {
	f := &countryEngine{traceWays: []int{3}, offers: true}
	r := countryPool(t, f, func(context.Context) error { return nil })
	car := ProfileOptions{Profile: "car"}
	far := Point{Lon: routePoints[0].Lon + .5, Lat: routePoints[0].Lat}
	if out, e := r.Directions(context.Background(), routePoints, car); e != nil || len(out) != 1 {
		t.Fatal("one route", e, len(out))
	}
	// The fake engine answers for routePoints only, so these two fail after the search that is checked here.
	_, _ = r.Alternatives(context.Background(), []Point{routePoints[0], far}, car)
	_, _ = r.Alternatives(context.Background(), []Point{routePoints[0], {Lon: 77.6, Lat: 12.97}, routePoints[1]}, car)
	if len(f.routeBodies) != 3 {
		t.Fatal("searches", len(f.routeBodies))
	}
	for i, body := range f.routeBodies {
		if !bytes.Contains(body, []byte(`"alternates":0`)) {
			t.Fatalf("search %d asked for alternates", i)
		}
	}
}

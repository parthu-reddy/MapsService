package admission

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
	"regexp"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/caddyserver/caddy/v2"
	"github.com/caddyserver/caddy/v2/caddyconfig/caddyfile"
	"github.com/caddyserver/caddy/v2/modules/caddyhttp"
	"go.uber.org/zap"
	"go.uber.org/zap/zaptest/observer"
)

var uuidPattern = regexp.MustCompile(`^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$`)

type clock struct {
	mu sync.Mutex
	t  time.Time
}

func (c *clock) now() time.Time      { c.mu.Lock(); defer c.mu.Unlock(); return c.t }
func (c *clock) add(d time.Duration) { c.mu.Lock(); c.t = c.t.Add(d); c.mu.Unlock() }

func newAdmission(t *testing.T, class string, active, queued int, wait time.Duration, now func() time.Time) (*Admission, *observer.ObservedLogs) {
	t.Helper()
	core, logs := observer.New(zap.WarnLevel)
	a := &Admission{Class: class, Active: active, Queued: queued, Wait: caddy.Duration(wait), Code: "PROXY_TILE_BUSY", now: now}
	if err := a.Validate(); err != nil {
		t.Fatal(err)
	}
	a.gate, a.logger = newGate(active, queued, wait, now), zap.New(core)
	return a, logs
}

// blocker is a downstream that holds every request until released.
type blocker struct {
	release chan struct{}
	served  atomic.Int64
}

func newBlocker() *blocker { return &blocker{release: make(chan struct{})} }

func (b *blocker) ServeHTTP(w http.ResponseWriter, r *http.Request) error {
	select {
	case <-b.release:
	case <-time.After(10 * time.Second):
		return errors.New("blocker never released")
	}
	b.served.Add(1)
	w.WriteHeader(http.StatusNoContent)
	return nil
}

type result struct {
	rec     *httptest.ResponseRecorder
	err     error
	elapsed time.Duration
}

func serve(a *Admission, next caddyhttp.Handler, ctx context.Context) <-chan result {
	out := make(chan result, 1)
	go func() {
		r := httptest.NewRequest(http.MethodGet, "/public/"+strings.Repeat("a", 64)+"/tiles/1/2/3.mvt", nil).WithContext(ctx)
		r.Header.Set("X-Request-ID", "11111111-2222-4333-8444-555555555555")
		rec := httptest.NewRecorder()
		start := time.Now()
		err := a.ServeHTTP(rec, r, next)
		out <- result{rec, err, time.Since(start)}
	}()
	return out
}

// pendingIs waits, bounded, until the class holds n requests (active plus queued).
func pendingIs(t *testing.T, a *Admission, n int) {
	t.Helper()
	deadline := time.Now().Add(5 * time.Second)
	for len(a.gate.pending) != n {
		if time.Now().After(deadline) {
			t.Fatalf("pending %d, want %d", len(a.gate.pending), n)
		}
		time.Sleep(time.Millisecond)
	}
}

// releaseOne lets one held request finish, bounded: a request that never reached the downstream fails the test.
func releaseOne(t *testing.T, b *blocker) {
	t.Helper()
	select {
	case b.release <- struct{}{}:
	case <-time.After(3 * time.Second):
		t.Fatal("no request was waiting in the downstream")
	}
}

func receive(t *testing.T, c <-chan result) result {
	t.Helper()
	select {
	case r := <-c:
		return r
	case <-time.After(5 * time.Second):
		t.Fatal("request never finished")
		return result{}
	}
}

func checkRefusal(t *testing.T, r result, code string) {
	t.Helper()
	if r.err != nil {
		t.Fatalf("refusal returned error %v", r.err)
	}
	if r.rec.Code != http.StatusServiceUnavailable {
		t.Fatalf("status %d, want 503", r.rec.Code)
	}
	h := r.rec.Header()
	if h.Get("Retry-After") != RetryAfter || h.Get("Cache-Control") != "no-store" || h.Get("Content-Type") != "application/json" {
		t.Fatalf("refusal headers %v", h)
	}
	var body envelope
	if err := json.Unmarshal(r.rec.Body.Bytes(), &body); err != nil {
		t.Fatalf("refusal body %q: %v", r.rec.Body.String(), err)
	}
	if body.Error.Code != code || body.Error.Message == "" {
		t.Fatalf("refusal envelope %+v", body)
	}
	if !uuidPattern.MatchString(body.Error.RequestID) || body.Error.RequestID == "11111111-2222-4333-8444-555555555555" {
		t.Fatalf("request id %q must be the proxy's own UUID, never the client's", body.Error.RequestID)
	}
}

func TestBeyondTheQueueIsRefusedAtOnceAndByName(t *testing.T) {
	a, _ := newAdmission(t, "tiles", 2, 2, 300*time.Millisecond, time.Now)
	b := newBlocker()
	var held []<-chan result
	for i := 0; i < 4; i++ {
		held = append(held, serve(a, b, context.Background()))
	}
	pendingIs(t, a, 4)
	r := receive(t, serve(a, b, context.Background()))
	checkRefusal(t, r, "PROXY_TILE_BUSY")
	if r.elapsed > 50*time.Millisecond {
		t.Fatalf("a full class refused after %s, want at once", r.elapsed)
	}
	close(b.release)
	for _, h := range held {
		if got := receive(t, h); got.rec.Code != http.StatusNoContent {
			t.Fatalf("an admitted request got %d", got.rec.Code)
		}
	}
	pendingIs(t, a, 0)
}

func TestAQueuedRequestIsAdmittedWhenASlotFrees(t *testing.T) {
	a, _ := newAdmission(t, "tiles", 1, 1, time.Second, time.Now)
	b := newBlocker()
	first := serve(a, b, context.Background())
	pendingIs(t, a, 1)
	queued := serve(a, b, context.Background())
	pendingIs(t, a, 2)
	releaseOne(t, b)
	if got := receive(t, first); got.rec.Code != http.StatusNoContent {
		t.Fatalf("first got %d", got.rec.Code)
	}
	releaseOne(t, b)
	if got := receive(t, queued); got.rec.Code != http.StatusNoContent {
		t.Fatalf("the queued request got %d, want admitted", got.rec.Code)
	}
	if b.served.Load() != 2 {
		t.Fatalf("served %d", b.served.Load())
	}
}

func TestAQueuedRequestIsRefusedAfterItsWait(t *testing.T) {
	wait := 150 * time.Millisecond
	a, _ := newAdmission(t, "tiles", 1, 1, wait, time.Now)
	b := newBlocker()
	defer close(b.release)
	serve(a, b, context.Background())
	pendingIs(t, a, 1)
	r := receive(t, serve(a, b, context.Background()))
	checkRefusal(t, r, "PROXY_TILE_BUSY")
	if r.elapsed < wait || r.elapsed > wait+250*time.Millisecond {
		t.Fatalf("queued refusal after %s, want about %s", r.elapsed, wait)
	}
	if a.gate.queueDeadline.Load() != 1 || a.gate.queueFull.Load() != 0 {
		t.Fatalf("causes full=%d deadline=%d", a.gate.queueFull.Load(), a.gate.queueDeadline.Load())
	}
}

func TestAClientThatLeavesIsNotARefusal(t *testing.T) {
	a, _ := newAdmission(t, "tiles", 1, 1, time.Second, time.Now)
	b := newBlocker()
	defer close(b.release)
	serve(a, b, context.Background())
	pendingIs(t, a, 1)
	ctx, cancel := context.WithCancel(context.Background())
	queued := serve(a, b, ctx)
	pendingIs(t, a, 2)
	cancel()
	r := receive(t, queued)
	if r.err != nil || r.rec.Body.Len() != 0 || r.rec.Header().Get("Retry-After") != "" {
		t.Fatalf("a client that left was answered: %d %q %v", r.rec.Code, r.rec.Body.String(), r.err)
	}
	if a.gate.queueFull.Load()+a.gate.queueDeadline.Load() != 0 {
		t.Fatal("a client that left was counted as refused")
	}
	pendingIs(t, a, 1)
}

func TestSlotsReturnAfterTheAnswerEvenOnError(t *testing.T) {
	a, _ := newAdmission(t, "tiles", 1, 0, 10*time.Millisecond, time.Now)
	failing := caddyhttp.HandlerFunc(func(w http.ResponseWriter, r *http.Request) error {
		if len(a.gate.active) != 1 {
			t.Errorf("the slot was released before the answer was written")
		}
		_, _ = w.Write([]byte("partial"))
		return errors.New("upstream reset")
	})
	for i := 0; i < 3; i++ {
		r := receive(t, serve(a, failing, context.Background()))
		if r.err == nil || r.rec.Code == http.StatusServiceUnavailable {
			t.Fatalf("round %d: err %v status %d, want the downstream error and no refusal", i, r.err, r.rec.Code)
		}
	}
	pendingIs(t, a, 0)
}

func TestClassesAreIndependent(t *testing.T) {
	tiles, _ := newAdmission(t, "tiles", 1, 0, 10*time.Millisecond, time.Now)
	api, _ := newAdmission(t, "api", 1, 0, 10*time.Millisecond, time.Now)
	api.Code = "PROXY_API_BUSY"
	b := newBlocker()
	defer close(b.release)
	serve(tiles, b, context.Background())
	pendingIs(t, tiles, 1)
	checkRefusal(t, receive(t, serve(tiles, b, context.Background())), "PROXY_TILE_BUSY")
	ok := caddyhttp.HandlerFunc(func(w http.ResponseWriter, r *http.Request) error { w.WriteHeader(http.StatusOK); return nil })
	if r := receive(t, serve(api, ok, context.Background())); r.rec.Code != http.StatusOK {
		t.Fatalf("a full tiles class refused an api request: %d", r.rec.Code)
	}
	b2 := newBlocker()
	defer close(b2.release)
	serve(api, b2, context.Background())
	pendingIs(t, api, 1)
	checkRefusal(t, receive(t, serve(api, b2, context.Background())), "PROXY_API_BUSY")
}

func TestOneSummaryPerWindowWithRefusals(t *testing.T) {
	c := &clock{t: time.Unix(1_800_000_000, 0)}
	a, logs := newAdmission(t, "tiles", 1, 0, 10*time.Millisecond, c.now)
	ok := caddyhttp.HandlerFunc(func(w http.ResponseWriter, r *http.Request) error { return nil })
	b := newBlocker()
	defer close(b.release)
	serve(a, b, context.Background())
	pendingIs(t, a, 1)
	for i := 0; i < 3; i++ {
		receive(t, serve(a, ok, context.Background()))
	}
	if logs.Len() != 0 {
		t.Fatalf("a summary before the window closed: %d", logs.Len())
	}
	c.add(shedLogInterval)
	receive(t, serve(a, ok, context.Background()))
	if logs.Len() != 1 {
		t.Fatalf("summaries %d, want one for the window", logs.Len())
	}
	e := logs.All()[0]
	f := e.ContextMap()
	if e.Message != "proxy load shed" || f["operation"] != "proxy_admission" || f["class"] != "tiles" ||
		f["refused_queue_full"] != int64(3) || f["refused_queue_deadline"] != int64(0) || f["active_limit"] != int64(1) ||
		f["window_ms"] != int64(10_000) || !uuidPattern.MatchString(f["first_refused_request_id"].(string)) {
		t.Fatalf("summary %q %v", e.Message, f)
	}
	for k, v := range f {
		if s, isString := v.(string); isString && (strings.Contains(s, "/public/") || strings.Contains(s, "11111111-")) {
			t.Fatalf("summary field %s carries request data %q", k, s)
		}
	}
	// The next window has one refusal (the request that closes the window above was refused too); a quiet one has none.
	c.add(shedLogInterval)
	receive(t, serve(a, ok, context.Background()))
	if logs.Len() != 2 {
		t.Fatalf("summaries %d, want two", logs.Len())
	}
	releaseOne(t, b)
	pendingIs(t, a, 0)
	c.add(shedLogInterval)
	receive(t, serve(a, ok, context.Background()))
	c.add(shedLogInterval)
	receive(t, serve(a, ok, context.Background()))
	if logs.Len() != 3 {
		t.Fatalf("summaries %d after a quiet window, want three", logs.Len())
	}
}

func TestCaddyfile(t *testing.T) {
	parse := func(text string) (*Admission, error) {
		a := new(Admission)
		if err := a.UnmarshalCaddyfile(caddyfile.NewTestDispenser(text)); err != nil {
			return nil, err
		}
		return a, a.Validate()
	}
	a, err := parse("maps_admission tiles {\n active 96\n queued 96\n wait 100ms\n code PROXY_TILE_BUSY\n}")
	if err != nil || a.Class != "tiles" || a.Active != 96 || a.Queued != 96 || time.Duration(a.Wait) != 100*time.Millisecond || a.Code != "PROXY_TILE_BUSY" {
		t.Fatalf("valid block: %+v %v", a, err)
	}
	for name, text := range map[string]string{
		"no class":       "maps_admission {\n active 1\n queued 0\n wait 100ms\n code X_BUSY\n}",
		"extra argument": "maps_admission tiles extra {\n active 1\n queued 0\n wait 100ms\n code X_BUSY\n}",
		"zero active":    "maps_admission tiles {\n active 0\n queued 0\n wait 100ms\n code X_BUSY\n}",
		"negative queue": "maps_admission tiles {\n active 1\n queued -1\n wait 100ms\n code X_BUSY\n}",
		"short wait":     "maps_admission tiles {\n active 1\n queued 0\n wait 5ms\n code X_BUSY\n}",
		"long wait":      "maps_admission tiles {\n active 1\n queued 0\n wait 2s\n code X_BUSY\n}",
		"lower code":     "maps_admission tiles {\n active 1\n queued 0\n wait 100ms\n code busy\n}",
		"missing code":   "maps_admission tiles {\n active 1\n queued 0\n wait 100ms\n}",
		"unknown key":    "maps_admission tiles {\n active 1\n queued 0\n wait 100ms\n code X_BUSY\n limit 3\n}",
		"twice":          "maps_admission tiles {\n active 1\n active 2\n queued 0\n wait 100ms\n code X_BUSY\n}",
		"not a number":   "maps_admission tiles {\n active many\n queued 0\n wait 100ms\n code X_BUSY\n}",
		"upper class":    "maps_admission Tiles {\n active 1\n queued 0\n wait 100ms\n code X_BUSY\n}",
	} {
		if _, err := parse(text); err == nil {
			t.Errorf("%s: accepted", name)
		}
	}
}

func TestProvisionMakesTheConfiguredSlots(t *testing.T) {
	ctx, cancel := caddy.NewContext(caddy.Context{Context: context.Background()})
	defer cancel()
	a := &Admission{Class: "api", Active: 3, Queued: 4, Wait: caddy.Duration(100 * time.Millisecond), Code: "PROXY_API_BUSY"}
	if err := a.Provision(ctx); err != nil {
		t.Fatal(err)
	}
	if cap(a.gate.active) != 3 || cap(a.gate.pending) != 7 || a.gate.wait != 100*time.Millisecond || a.logger == nil {
		t.Fatalf("provisioned gate active=%d pending=%d wait=%s", cap(a.gate.active), cap(a.gate.pending), a.gate.wait)
	}
}

// timedAdmission is a provisioned class on a test clock whose Info records, the tile time records among them, are kept.
func timedAdmission(t *testing.T, class string, c *clock) (*Admission, *observer.ObservedLogs) {
	t.Helper()
	ctx, cancel := caddy.NewContext(caddy.Context{Context: context.Background()})
	t.Cleanup(cancel)
	a := &Admission{Class: class, Active: 1, Queued: 1, Wait: caddy.Duration(time.Second), Code: "PROXY_TILE_BUSY", now: c.now}
	if err := a.Provision(ctx); err != nil {
		t.Fatal(err)
	}
	core, logs := observer.New(zap.InfoLevel)
	a.logger = zap.New(core)
	return a, logs
}

// taking is a downstream that answers after d on the test clock.
func taking(c *clock, d time.Duration) caddyhttp.Handler {
	return caddyhttp.HandlerFunc(func(w http.ResponseWriter, r *http.Request) error { c.add(d); return nil })
}

// tileTime checks a tile time record: exactly these fields and values, so none can carry a path or an address.
func tileTime(t *testing.T, e observer.LoggedEntry, count, p50, p95, maximum int64) {
	t.Helper()
	f := e.ContextMap()
	want := map[string]any{"operation": "proxy_tile_time", "stage": "admission", "count": count, "p50_ms": p50, "p95_ms": p95, "max_ms": maximum}
	for k, v := range want {
		if f[k] != v {
			t.Errorf("%s = %v, want %v", k, f[k], v)
		}
	}
	for k := range f {
		if _, known := want[k]; !known && k != "window_ms" {
			t.Errorf("unexpected field %s", k)
		}
	}
	if e.Message != "proxy tile time" {
		t.Errorf("message %q", e.Message)
	}
}

func TestATileTimeRecordPerWindowWithTraffic(t *testing.T) {
	c := &clock{t: time.Unix(1_800_000_000, 0)}
	a, logs := timedAdmission(t, "tiles", c)
	for i := 20; i > 0; i-- {
		receive(t, serve(a, taking(c, time.Duration(i)*time.Millisecond), context.Background()))
	}
	if logs.Len() != 0 {
		t.Fatalf("a record before the window closed: %d", logs.Len())
	}
	c.add(timingInterval)
	receive(t, serve(a, taking(c, 7*time.Millisecond), context.Background()))
	if logs.Len() != 1 {
		t.Fatalf("records %d, want one for the window", logs.Len())
	}
	tileTime(t, logs.All()[0], 20, 10, 19, 20)
	c.add(timingInterval)
	a.times.flush(c.now(), a.logger)
	if logs.Len() != 2 {
		t.Fatalf("records %d, want two", logs.Len())
	}
	tileTime(t, logs.All()[1], 1, 7, 7, 7) // the window before was emptied
	c.add(timingInterval)
	a.times.flush(c.now(), a.logger)
	if logs.Len() != 2 {
		t.Fatalf("a window without traffic wrote a record: %v", logs.All()[2].ContextMap())
	}

	api, apiLogs := timedAdmission(t, "api", c)
	receive(t, serve(api, taking(c, time.Millisecond), context.Background()))
	c.add(timingInterval)
	receive(t, serve(api, taking(c, time.Millisecond), context.Background()))
	if apiLogs.Len() != 0 {
		t.Fatalf("only the tiles class is timed: %v", apiLogs.All()[0].ContextMap())
	}
}

func TestATileTimeCountsTheQueueWaitAndNoRefusal(t *testing.T) {
	c := &clock{t: time.Unix(1_800_000_000, 0)}
	a, logs := timedAdmission(t, "tiles", c)
	b := newBlocker()
	first := serve(a, b, context.Background())
	pendingIs(t, a, 1)
	c.add(30 * time.Millisecond)
	queued := serve(a, b, context.Background())
	pendingIs(t, a, 2)
	checkRefusal(t, receive(t, serve(a, b, context.Background())), "PROXY_TILE_BUSY")
	c.add(10 * time.Millisecond)
	releaseOne(t, b)
	receive(t, first)
	c.add(5 * time.Millisecond)
	releaseOne(t, b)
	receive(t, queued)
	c.add(timingInterval)
	a.times.flush(c.now(), a.logger)
	if logs.Len() != 1 {
		t.Fatalf("records %d", logs.Len())
	}
	// 40 ms for the first and 15 for the queued one, 10 of them queued; the refused request is in neither.
	tileTime(t, logs.All()[0], 2, 15, 40, 40)
}

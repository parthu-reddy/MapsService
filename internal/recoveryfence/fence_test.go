package recoveryfence

import (
	"bytes"
	"context"
	"errors"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"
)

func newFence(t *testing.T, max int, slots int) *Fence {
	t.Helper()
	f, err := New([]Scope{Areas, Roads, Controls, Jobs}, max, slots, nil)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { f.Close() })
	return f
}
func accepted(context.Context) error { return nil }
func openFence(t *testing.T, f *Fence, scope Scope) {
	t.Helper()
	if err := f.Reconcile(context.Background(), f.Ticket(), scope, Review{accepted, accepted, accepted}); err != nil {
		t.Fatal(err)
	}
}
func TestStartsClosedScopeSpecificReviewAndRestart(t *testing.T) {
	for _, tc := range []struct{ bytes, slots int }{{0, 1}, {10000513, 1}, {1, 0}, {1, 17}, {10000512, 3}} {
		if _, err := New([]Scope{Areas}, tc.bytes, tc.slots, nil); !errors.Is(err, ErrConfiguration) {
			t.Fatal("unbounded configuration accepted")
		}
	}
	for _, scopes := range [][]Scope{nil, {Areas, Areas}, {Scope(99)}} {
		if _, err := New(scopes, 1024, 1, nil); !errors.Is(err, ErrConfiguration) {
			t.Fatal("invalid scope configuration accepted")
		}
	}
	f := newFence(t, 1024, 2)
	first := f.Ticket()
	for _, scope := range []Scope{Areas, Roads, Controls, Jobs, Scope(99)} {
		if f.Ready(scope) {
			t.Fatal("scope starts open")
		}
	}
	openFence(t, f, Areas)
	if !f.Ready(Areas) || f.Ready(Roads) {
		t.Fatal("scope release crossed its boundary")
	}
	if err := f.Reconcile(context.Background(), first, Scope(99), Review{accepted, accepted, accepted}); !errors.Is(err, ErrFenced) {
		t.Fatal("unknown scope released")
	}
	second := f.Close()
	if first == second || f.Ready(Areas) {
		t.Fatal("close retained a ready scope/ticket")
	}
	if err := f.Reconcile(context.Background(), first, Areas, Review{accepted, accepted, accepted}); !errors.Is(err, ErrFenced) {
		t.Fatal("old generation re-opened")
	}
	restarted := newFence(t, 1024, 1)
	if err := restarted.Reconcile(context.Background(), second, Areas, Review{accepted, accepted, accepted}); !errors.Is(err, ErrFenced) || restarted.Ready(Areas) {
		t.Fatal("restart accepted an earlier process ticket")
	}
}

func TestUnknownHistoryRequiresExplicitReapprovalAndCompleteChecks(t *testing.T) {
	for stage := 0; stage < 3; stage++ {
		t.Run([]string{"history", "invalidate", "verify"}[stage], func(t *testing.T) {
			f := newFence(t, 1024, 1)
			calls := []int{}
			checks := []func(context.Context) error{}
			for n := 0; n < 3; n++ {
				i := n
				checks = append(checks, func(context.Context) error {
					calls = append(calls, i)
					if i == stage {
						return errors.New("PRIVATE_CAUSE_CANARY")
					}
					return nil
				})
			}
			if err := f.Reconcile(context.Background(), f.Ticket(), Areas, Review{checks[0], checks[1], checks[2]}); !errors.Is(err, ErrFenced) || f.Ready(Areas) || len(calls) != stage+1 {
				t.Fatal("failed review opened scope or continued effects")
			}
			var approved, invalidated, verified int
			if err := f.Reapprove(context.Background(), f.Ticket(), Areas, func(context.Context) error { approved++; return nil }, func(context.Context) error { invalidated++; return nil }, func(context.Context) error { verified++; return nil }); err != nil || !f.Ready(Areas) || approved != 1 || invalidated != 1 || verified != 1 {
				t.Fatal("explicit complete reapproval failed")
			}
			if err := f.Reapprove(context.Background(), f.Ticket(), Areas, func(context.Context) error { approved++; return nil }, accepted, accepted); err != nil || approved != 1 {
				t.Fatal("repeat release duplicated effects")
			}
		})
	}
	f := newFence(t, 1024, 1)
	if err := f.Reconcile(context.Background(), f.Ticket(), Areas, Review{accepted, nil, accepted}); !errors.Is(err, ErrFenced) || f.Ready(Areas) {
		t.Fatal("missing invalidation released scope")
	}
}

func TestCloseCancelsReviewAndConcurrentReviewNeverDuplicatesEffects(t *testing.T) {
	f := newFence(t, 1024, 1)
	entered, released, done := make(chan struct{}), make(chan struct{}), make(chan error, 1)
	ticket := f.Ticket()
	var calls atomic.Int64
	review := Review{func(ctx context.Context) error { calls.Add(1); close(entered); <-ctx.Done(); <-released; return nil }, accepted, accepted}
	go func() { done <- f.Reconcile(context.Background(), ticket, Areas, review) }()
	<-entered
	if err := f.Reconcile(context.Background(), ticket, Areas, review); !errors.Is(err, ErrFenced) || calls.Load() != 1 {
		t.Fatal("concurrent reconciliation duplicated effects")
	}
	f.Close()
	// A canceled callback can still be unwinding a domain transaction. A fresh
	// review must wait for it to finish, so older effects cannot land after a
	// newer scope has been verified and reopened.
	busy := f.Reconcile(context.Background(), f.Ticket(), Areas, Review{accepted, accepted, accepted})
	close(released)
	old := <-done
	if !errors.Is(busy, ErrFenced) || !errors.Is(old, ErrFenced) || f.Ready(Areas) {
		t.Fatal("new-generation review overlapped a canceled callback")
	}
	openFence(t, f, Areas)
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	f.Close()
	if err := f.Reconcile(ctx, f.Ticket(), Areas, Review{accepted, accepted, accepted}); !errors.Is(err, ErrFenced) || f.Ready(Areas) {
		t.Fatal("canceled reconciliation released scope")
	}
	// Cancel immediately after the admission check observes a live context.
	// The next review must be able to acquire the scope's review slot.
	parent, cancelParent := context.WithCancel(context.Background())
	admission := &cancelAfterFirstCheck{Context: parent, cancel: cancelParent}
	if err := f.Reconcile(admission, f.Ticket(), Areas, Review{accepted, accepted, accepted}); !errors.Is(err, ErrFenced) || f.Ready(Areas) {
		t.Fatal("canceled review opened the scope")
	}
	openFence(t, f, Areas)

}

type cancelAfterFirstCheck struct {
	context.Context
	cancel context.CancelFunc
}

func (c *cancelAfterFirstCheck) Err() error {
	err := c.Context.Err()
	c.cancel()
	return err
}

func TestClosedProtectedAndIndependentImmutablePublicHTTP(t *testing.T) {
	f := newFence(t, 1024, 1)
	var calls int
	protected := f.Handler(Areas, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		calls++
		w.Header().Set("ETag", "PRIVATE_CANARY")
		_, _ = w.Write([]byte("PRIVATE_CANARY"))
	}))
	mux := http.NewServeMux()
	mux.Handle("/protected/", protected)
	mux.HandleFunc("/immutable/map", func(w http.ResponseWriter, r *http.Request) { _, _ = w.Write([]byte("immutable-map-bytes")) })
	for _, path := range []string{"/protected/document", "/protected/export", "/protected/history", "/protected/tile", "/protected/search", "/protected/job?scope=public&recovery=open"} {
		out := httptest.NewRecorder()
		out.Header().Set("ETag", "PRIVATE_OUTER_CANARY")
		out.Header().Set("Content-Disposition", "PRIVATE_ATTACHMENT_CANARY")
		req := httptest.NewRequest("GET", path, nil)
		req.Header.Set("X-Recovery-Ready", "true")
		mux.ServeHTTP(out, req)
		if out.Code != 503 || strings.Contains(out.Body.String(), "PRIVATE_CANARY") || out.Header().Get("ETag") != "" || out.Header().Get("Cache-Control") != "private, no-store" || !strings.Contains(out.Body.String(), "RECOVERY_SECURITY_FENCED") {
			t.Fatal("closed fence leaked", path)
		}
	}
	if calls != 0 {
		t.Fatal("closed fence invoked protected authority")
	}
	public := httptest.NewRecorder()
	mux.ServeHTTP(public, httptest.NewRequest("GET", "/immutable/map", nil))
	if public.Code != 200 || public.Body.String() != "immutable-map-bytes" {
		t.Fatal("public immutable path affected")
	}
	openFence(t, f, Areas)
	out := httptest.NewRecorder()
	mux.ServeHTTP(out, httptest.NewRequest("GET", "/protected/document", nil))
	if out.Code != 200 || out.Body.String() != "PRIVATE_CANARY" || calls != 1 {
		t.Fatal("checked scope failed")
	}
	other := httptest.NewRecorder()
	f.Handler(Roads, protected).ServeHTTP(other, httptest.NewRequest("GET", "/protected/document", nil))
	if other.Code != 503 || calls != 1 {
		t.Fatal("reapproval opened another scope")
	}
}

func TestOldGenerationResponseAndHeadersNeverEscape(t *testing.T) {
	f := newFence(t, 1024, 1)
	openFence(t, f, Areas)
	entered, release, done := make(chan struct{}), make(chan struct{}), make(chan struct{})
	type requestKey struct{}
	deadline := time.Now().Add(time.Minute)
	parent, cancel := context.WithDeadline(context.WithValue(t.Context(), requestKey{}, "owned-canary"), deadline)
	defer cancel()
	var canceled, inherited atomic.Bool
	h := f.Handler(Areas, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		actualDeadline, ok := r.Context().Deadline()
		inherited.Store(ok && actualDeadline.Equal(deadline) && r.Context().Value(requestKey{}) == "owned-canary")
		w.Header().Set("ETag", "PRIVATE_HEADER_CANARY")
		w.Header().Set("Set-Cookie", "PRIVATE_COOKIE_CANARY")
		w.WriteHeader(201)
		_, _ = w.Write([]byte("PRIVATE_PAYLOAD_CANARY"))
		close(entered)
		<-release
		canceled.Store(r.Context().Err() != nil)
	}))
	out := httptest.NewRecorder()
	go func() { h.ServeHTTP(out, httptest.NewRequestWithContext(parent, "GET", "/private", nil)); close(done) }()
	<-entered
	f.Close()
	openFence(t, f, Areas)
	close(release)
	<-done
	if out.Code != 503 || strings.Contains(out.Body.String(), "CANARY") || out.Header().Get("ETag") != "" || out.Header().Get("Set-Cookie") != "" || !canceled.Load() || !inherited.Load() {
		t.Fatal("old-generation response escaped or work not canceled")
	}
}

func TestBufferedResponseLimitsCapacityHEADAndSafeDiagnostics(t *testing.T) {
	// Repeated small writes must not let the runtime grow a retained buffer
	// beyond its configured payload capacity, even at a non-allocation-size limit.
	bounded := &response{header: make(http.Header), max: 65}
	for i := 0; i < 65; i++ {
		if _, err := bounded.Write([]byte("x")); err != nil || cap(bounded.body) > 65 {
			t.Fatal("retained response capacity exceeded its bound")
		}
	}
	var logs bytes.Buffer
	f, err := New([]Scope{Areas}, 4, 1, slog.New(slog.NewJSONHandler(&logs, nil)))
	if err != nil {
		t.Fatal(err)
	}
	defer f.Close()
	openFence(t, f, Areas)
	for _, size := range []int{3, 4, 5} {
		out := httptest.NewRecorder()
		f.Handler(Areas, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("ETag", "PRIVATE_HEADER_CANARY")
			_, _ = w.Write(bytes.Repeat([]byte("x"), size))
		})).ServeHTTP(out, httptest.NewRequest("GET", "/private?secret=CANARY", nil))
		if size <= 4 && (out.Code != 200 || out.Body.Len() != size) || size > 4 && (out.Code != 503 || out.Header().Get("ETag") != "") {
			t.Fatal("payload buffer boundary changed", size)
		}
	}
	for _, value := range []string{strings.Repeat("x", 16385), "unsafe\r\nPRIVATE_CANARY"} {
		out := httptest.NewRecorder()
		f.Handler(Areas, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.Header().Set("ETag", value) })).ServeHTTP(out, httptest.NewRequest("GET", "/private", nil))
		if out.Code != 503 || out.Header().Get("ETag") != "" {
			t.Fatal("header boundary changed")
		}
	}
	head := httptest.NewRecorder()
	f.Handler(Areas, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = w.Write([]byte("1234")) })).ServeHTTP(head, httptest.NewRequest("HEAD", "/private", nil))
	if head.Code != 200 || head.Body.Len() != 0 {
		t.Fatal("HEAD body escaped")
	}
	entered, release, done := make(chan struct{}), make(chan struct{}), make(chan struct{})
	h := f.Handler(Areas, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { close(entered); <-release }))
	go func() { h.ServeHTTP(httptest.NewRecorder(), httptest.NewRequest("GET", "/held", nil)); close(done) }()
	<-entered
	capacity := httptest.NewRecorder()
	h.ServeHTTP(capacity, httptest.NewRequest("GET", "/private", nil))
	if capacity.Code != 503 {
		t.Fatal("response capacity exceeded")
	}
	close(release)
	<-done
	f.Close()
	_ = f.Reconcile(context.Background(), f.Ticket(), Areas, Review{func(context.Context) error { return errors.New("PRIVATE_ERROR_CANARY") }, accepted, accepted})
	if strings.Contains(logs.String(), "CANARY") || strings.Contains(logs.String(), "/private") || !strings.Contains(logs.String(), `"operation":"recovery_fence"`) || !strings.Contains(logs.String(), `"elapsed_ms":`) || !strings.Contains(logs.String(), `"run_id":`) {
		t.Fatal("unsafe or incomplete diagnostics")
	}
}

// Verify Close serializes with the final network write, without timer guesses.
type blockingWriter struct {
	http.ResponseWriter
	entered, release chan struct{}
}

func (w blockingWriter) Write(raw []byte) (int, error) {
	close(w.entered)
	<-w.release
	return w.ResponseWriter.Write(raw)
}
func TestCloseWaitsForPreviouslyAdmittedFinalWrite(t *testing.T) {
	f := newFence(t, 1024, 1)
	openFence(t, f, Areas)
	entered, release, finished, closed := make(chan struct{}), make(chan struct{}), make(chan struct{}), make(chan struct{})
	w := blockingWriter{httptest.NewRecorder(), entered, release}
	go func() {
		f.Handler(Areas, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = w.Write([]byte("before-close")) })).ServeHTTP(w, httptest.NewRequest("GET", "/private", nil))
		close(finished)
	}()
	<-entered
	go func() { f.Close(); close(closed) }()
	select {
	case <-closed:
		t.Fatal("Close returned before active final write")
	default:
	}
	close(release)
	select {
	case <-finished:
	case <-time.After(time.Second):
		t.Fatal("final write stalled")
	}
	select {
	case <-closed:
	case <-time.After(time.Second):
		t.Fatal("Close stalled")
	}
	if f.Ready(Areas) {
		t.Fatal("scope reopened after close")
	}
}

func TestCoveringReleasesOnlyWhenEveryScopeIsOpen(t *testing.T) {
	f := newFence(t, 64, 2)
	calls := 0
	h := f.Covering([]Scope{Areas, Roads}, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { calls++; w.Write([]byte("protected")) }))
	status := func() int {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/x", nil))
		return w.Code
	}
	if status() != 503 || calls != 0 {
		t.Fatal("closed scopes released a response")
	}
	openFence(t, f, Areas)
	if status() != 503 || calls != 0 {
		t.Fatal("one open scope of two released a response")
	}
	openFence(t, f, Roads)
	if status() != 200 || calls != 1 {
		t.Fatal("both scopes open but the response was withheld")
	}
	f.Close()
	if status() != 503 || calls != 1 {
		t.Fatal("Close did not refence the covering handler")
	}
	if code := func() int {
		w := httptest.NewRecorder()
		f.Covering(nil, http.NotFoundHandler()).ServeHTTP(w, httptest.NewRequest(http.MethodGet, "/x", nil))
		return w.Code
	}(); code != 503 {
		t.Fatal("an empty scope list released a response")
	}
}

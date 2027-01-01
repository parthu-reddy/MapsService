package server

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"syscall"
	"testing"
	"time"

	"mapsservice.local/maps/internal/platform/httpapi"
)

// Behind the gateway every request has one peer address, so budgets must separate
// the populations the gateway keeps apart.
func TestEdgeBudgetsKeepPublicAndResourceFloodsFromSessionWork(t *testing.T) {
	ok := http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusOK) })
	h := handler("edge", ok, nil, httpapi.NewTelemetry("edge", io.Discard), 10)
	do := func(path string) int {
		r := httptest.NewRequest("GET", path, nil)
		r.RemoteAddr = "10.0.0.9:443"
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		return w.Code
	}
	const session = "/api/v1/maps-session/session"
	for _, flood := range []string{"/api/v1/capabilities", "/api/v1/resources"} {
		for i := 0; i < 10; i++ {
			if code := do(flood); code != http.StatusOK {
				t.Fatalf("%s request %d: %d", flood, i, code)
			}
		}
		if code := do(flood); code != http.StatusTooManyRequests {
			t.Fatalf("%s budget never applied: %d", flood, code)
		}
		if code := do(session); code != http.StatusOK {
			t.Fatalf("%s flood refused session work: %d", flood, code)
		}
	}

	// Whoever moves the map a lot stops neither a booking, a chat nor signing in.
	const chats = "/api/v1/chat/inbox"
	const pins = "/api/v1/marketplace/map-places"
	for range 10 {
		if code := do(pins); code != http.StatusOK {
			t.Fatal("pins", code)
		}
	}
	if code := do(pins); code != http.StatusTooManyRequests {
		t.Fatal("pins have no budget", code)
	}
	for i := range 10 {
		if code := do([]string{"/api/v1/marketplace/categories", "/api/v1/marketplace/providers/search", "/api/v1/marketplace/providers/x"}[i%3]); code != http.StatusOK {
			t.Fatal("browsing", i, code)
		}
	}
	if code := do("/api/v1/marketplace/categories"); code != http.StatusTooManyRequests {
		t.Fatal("browsing has no budget", code)
	}
	for i := range 10 {
		if code := do([]string{chats, "/api/v1/marketplace/bookings", "/api/v1/marketplace/providers/x/slots"}[i%3]); code != http.StatusOK {
			t.Fatal("browsing refused a signed-in person", i, code)
		}
	}
	if code := do(chats); code != http.StatusTooManyRequests {
		t.Fatal("chats have no budget", code)
	}
	if code := do(session); code != http.StatusOK {
		t.Fatal("services refused session work", code)
	}
	if code := do("/terrain/capabilities.json"); code != http.StatusTooManyRequests {
		t.Fatal("Terrain did not share bounded public admission", code)
	}
	if code := do(session); code != http.StatusOK {
		t.Fatal("Terrain flood refused session work", code)
	}
	for _, kind := range []string{"edge", "spatial", "routing"} {
		fresh := handler(kind, ok, nil, httpapi.NewTelemetry(kind, io.Discard), 10)
		w := httptest.NewRecorder()
		fresh.ServeHTTP(w, httptest.NewRequest("GET", "/terrain/capabilities.json", nil))
		want := 404
		if kind == "edge" {
			want = 200
		}
		if w.Code != want {
			t.Fatal("Terrain outer listener composition", kind, w.Code, want)
		}
	}
}

type staticReady bool

func (r staticReady) Ready() bool { return bool(r) }

func TestEdgeEndpointBucketIsolationAndDrainReadiness(t *testing.T) {
	ok := http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) { w.WriteHeader(http.StatusOK) })
	var draining atomic.Bool
	telemetry := httpapi.NewTelemetry("edge", io.Discard)
	h := handlerWithDrain("edge", ok, staticReady(true), telemetry, 5, &draining)

	do := func(method, path string, headers map[string]string) *httptest.ResponseRecorder {
		r := httptest.NewRequest(method, path, nil)
		r.RemoteAddr = "10.0.0.12:443"
		for k, v := range headers {
			r.Header.Set(k, v)
		}
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		return w
	}

	// Exhaust routing bucket (limit 5)
	for i := 0; i < 5; i++ {
		if w := do("POST", "/api/v1/routes/calculate", nil); w.Code != http.StatusOK {
			t.Fatalf("route %d failed: %d", i, w.Code)
		}
	}
	w429 := do("POST", "/api/v1/routes/%63alculate?b=2&a=1", map[string]string{
		"X-Forwarded-For": "192.168.1.99",
		"X-User-Id":       "spoofed-actor",
	})
	if w429.Code != http.StatusTooManyRequests || w429.Header().Get("Retry-After") == "" || !strings.Contains(w429.Body.String(), `"code":"RATE_LIMITED"`) {
		t.Fatalf("expected 429 with Retry-After despite spoofed headers, got %d", w429.Code)
	}

	if !strings.Contains(telemetry.MetricsText(), `code="RATE_LIMITED"`) {
		t.Fatal("quota rejection lost its bounded telemetry code")
	}

	// Tiles, search, capabilities and session admission survive a routing flood.
	for _, endpoint := range []string{
		"/api/v1/areas/overlay/14/11832/7474",
		"/api/v1/resources/00000000-0000-4000-8000-000000000701/tiles/14/11832/7474.mvt",
		"/api/v1/search/resources",
		"/api/v1/search",
		"/api/v1/reverse",
		"/api/v1/capabilities",
		"/api/v1/maps-session/session",
	} {
		if w := do("GET", endpoint, nil); w.Code != http.StatusOK {
			t.Fatalf("routing flood starved %s: %d", endpoint, w.Code)
		}
	}

	// The two discovery routes and resource search share one network budget.
	// Consuming its remaining slots cannot consume the tile or CRUD budget.
	for range 2 {
		if w := do("GET", "/api/v1/search?q=map", nil); w.Code != http.StatusOK {
			t.Fatalf("unexpected discovery rejection: %d", w.Code)
		}
	}
	if w := do("GET", "/api/v1/reverse?lon=77.62&lat=12.975", nil); w.Code != http.StatusTooManyRequests {
		t.Fatalf("discovery budget did not apply to reverse lookup: %d", w.Code)
	}
	for _, endpoint := range []string{"/api/v1/areas/overlay/14/11832/7474", "/api/v1/resources"} {
		if w := do("GET", endpoint, nil); w.Code != http.StatusOK {
			t.Fatalf("discovery flood starved %s: %d", endpoint, w.Code)
		}
	}

	// Verify /readyz flips immediately from 200 to 503 when draining starts
	if w := do("GET", "/readyz", nil); w.Code != http.StatusOK {
		t.Fatalf("expected /readyz 200 before drain, got %d", w.Code)
	}
	draining.Store(true)
	if w := do("GET", "/readyz", nil); w.Code != http.StatusServiceUnavailable {
		t.Fatalf("expected /readyz 503 during drain, got %d", w.Code)
	}
}

func TestServerWaitsForActiveRequestDuringDrain(t *testing.T) {
	ctx, cancel := context.WithTimeout(t.Context(), 5*time.Second)
	defer cancel()
	drain, startDrain := context.WithCancel(ctx)
	defer startDrain()

	listener, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer listener.Close()
	entered, release := make(chan struct{}), make(chan struct{})
	srv := &http.Server{Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		close(entered)
		select {
		case <-release:
			w.WriteHeader(http.StatusNoContent)
		case <-r.Context().Done():
		}
	})}
	defer srv.Close()
	shutdownStarted := make(chan struct{})
	srv.RegisterOnShutdown(func() { close(shutdownStarted) })
	var draining atomic.Bool
	served := make(chan error, 1)
	go func() {
		served <- serveWithDrain(drain, "edge", srv, &draining, 0, func() error {
			return srv.Serve(listener)
		})
	}()
	request, err := http.NewRequestWithContext(ctx, http.MethodGet, "http://"+listener.Addr().String(), nil)
	if err != nil {
		t.Fatal(err)
	}
	type reply struct {
		status int
		err    error
	}
	completed := make(chan reply, 1)
	go func() {
		resp, err := http.DefaultClient.Do(request)
		if err != nil {
			completed <- reply{err: err}
			return
		}
		resp.Body.Close()
		completed <- reply{status: resp.StatusCode}
	}()
	select {
	case <-entered:
	case <-ctx.Done():
		t.Fatal("request never entered the handler")
	}
	startDrain()
	select {
	case <-shutdownStarted:
	case <-ctx.Done():
		t.Fatal("HTTP shutdown did not start")
	}
	if !draining.Load() {
		t.Error("readiness still allowed traffic after listener closure")
	}
	select {
	case err := <-served:
		t.Fatalf("server returned before the active request could finish: %v", err)
	case <-time.After(50 * time.Millisecond):
	}
	close(release)
	select {
	case result := <-completed:
		if result.err != nil || result.status != http.StatusNoContent {
			t.Fatalf("active request did not complete: %+v", result)
		}
	case <-ctx.Done():
		t.Fatal("active request did not return")
	}
	select {
	case err := <-served:
		if !errors.Is(err, http.ErrServerClosed) {
			t.Fatalf("unexpected server result: %v", err)
		}
	case <-ctx.Done():
		t.Fatal("server did not exit after the active request completed")
	}
}

type flagReady struct{ ready atomic.Bool }

func (f *flagReady) Ready() bool { return f.ready.Load() }

// P15-T015: a replica DNS already lists must refuse connections until its first passing
// readiness check, and a signal before then must never open the listener.
func TestMutualTLSListenerOpensOnlyAfterReadiness(t *testing.T) {
	ready := &flagReady{}
	listened := make(chan struct{})
	result := make(chan error, 1)
	go func() {
		result <- listenWhenReady(t.Context(), "edge", ready, 5*time.Millisecond, func() error { close(listened); return nil })
	}()
	select {
	case <-listened:
		t.Fatal("listener opened before readiness")
	case <-time.After(100 * time.Millisecond):
	}
	ready.ready.Store(true)
	select {
	case <-listened:
	case <-time.After(2 * time.Second):
		t.Fatal("listener never opened after readiness")
	}
	if err := <-result; err != nil {
		t.Fatalf("listen result not returned: %v", err)
	}

	stopped, cancel := context.WithCancel(t.Context())
	never := &flagReady{}
	done := make(chan error, 1)
	go func() {
		done <- listenWhenReady(stopped, "edge", never, 5*time.Millisecond, func() error { t.Error("listener opened after a signal before readiness"); return nil })
	}()
	time.Sleep(20 * time.Millisecond)
	cancel()
	select {
	case err := <-done:
		if !errors.Is(err, http.ErrServerClosed) {
			t.Fatalf("signal before readiness returned %v", err)
		}
	case <-time.After(2 * time.Second):
		t.Fatal("signal before readiness did not stop the wait")
	}
}

// A service that cannot open its listener says why, without the address the error holds.
func TestAnUnexpectedStopNamesItsCause(t *testing.T) {
	taken, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer taken.Close()
	occupied := (&http.Server{Addr: taken.Addr().String()}).ListenAndServe()
	previous := slog.Default()
	defer slog.SetDefault(previous)
	for _, c := range []struct {
		err   error
		cause string
	}{
		{occupied, "address_in_use"},
		{&net.OpError{Op: "listen", Err: syscall.EADDRNOTAVAIL}, "address_unavailable"},
		{&net.OpError{Op: "listen", Err: syscall.EACCES}, "permission_denied"},
		{fmt.Errorf("accept on %s", taken.Addr()), "serve_error"},
	} {
		var out bytes.Buffer
		slog.SetDefault(slog.New(slog.NewJSONHandler(&out, nil)))
		logStopped("spatial", time.Now().Add(-2*time.Second), c.err)
		var row struct {
			Service, Operation, Stage string
			RunID                     string  `json:"run_id"`
			Duration                  float64 `json:"duration_seconds"`
			Cause                     string  `json:"error_kind"`
		}
		if err := json.Unmarshal(out.Bytes(), &row); err != nil {
			t.Fatal(err)
		}
		if row.Service != "spatial" || row.Operation != "service_run" || row.Stage != "serve" || row.RunID == "" || row.Duration < 2 || row.Cause != c.cause {
			t.Errorf("%v logged as %+v, want %s", c.err, row, c.cause)
		}
		if strings.Contains(out.String(), "127.0.0.1") {
			t.Errorf("the address is in the log: %s", out.String())
		}
	}
}

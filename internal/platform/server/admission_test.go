package server

import (
	"io"
	"net/http"
	"net/http/httptest"
	"sync/atomic"
	"testing"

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
	h := handlerWithDrain("edge", ok, staticReady(true), httpapi.NewTelemetry("edge", io.Discard), 5, &draining)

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
	w429 := do("POST", "/api/v1/routes/calculate", map[string]string{
		"X-Forwarded-For": "192.168.1.99",
		"X-User-Id":       "spoofed-actor",
	})
	if w429.Code != http.StatusTooManyRequests || w429.Header().Get("Retry-After") == "" {
		t.Fatalf("expected 429 with Retry-After despite spoofed headers, got %d", w429.Code)
	}

	// Tiles, search, capabilities, and session buckets stay completely unaffected
	for _, endpoint := range []string{
		"/api/v1/areas/overlay/14/11832/7474",
		"/api/v1/resources/00000000-0000-4000-8000-000000000701/tiles/14/11832/7474.mvt",
		"/api/v1/search/resources",
		"/api/v1/capabilities",
		"/api/v1/maps-session/session",
	} {
		if w := do("GET", endpoint, nil); w.Code != http.StatusOK {
			t.Fatalf("routing flood starved %s: %d", endpoint, w.Code)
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

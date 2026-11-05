package server

import (
	"io"
	"net/http"
	"net/http/httptest"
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
}

package areas

import (
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/server"
)

type repairPrincipal struct{}

func (repairPrincipal) Authority() (string, string, bool, time.Time) {
	return "urn:repair-test", "A", true, time.Now().Add(time.Hour)
}

func TestRepairTransportConsentAndBodyBoundaries(t *testing.T) {
	const id = "12345678-1234-4123-8123-123456789abc"
	tag := `"area-repair:` + strings.Repeat("a", 64) + `"`
	for _, tc := range []struct {
		name, method, path, tag, etag, body string
		status                              int
		anonymous, duplicate, chunked       bool
	}{
		{"method", "GET", "/api/v1/areas/repair", tag, "", "{}", 405, false, false, false},
		{"path", "POST", "/api/v1/areas/not-an-id/repair", tag, "", "{}", 404, false, false, false},
		{"query", "POST", "/api/v1/areas/repair?role=admin", tag, "", "{}", 400, false, false, false},
		{"anonymous", "POST", "/api/v1/areas/repair", tag, "", "{}", 401, true, false, false},
		{"missing-consent", "POST", "/api/v1/areas/repair", "", "", "{}", 428, false, false, false},
		{"weak-consent", "POST", "/api/v1/areas/repair", "W/" + tag, "", "{}", 400, false, false, false},
		{"wildcard-consent", "POST", "/api/v1/areas/repair", "*", "", "{}", 400, false, false, false},
		{"list-consent", "POST", "/api/v1/areas/repair", tag + "," + tag, "", "{}", 400, false, false, false},
		{"duplicate-consent", "POST", "/api/v1/areas/repair", tag, "", "{}", 400, false, true, false},
		{"missing-area-revision", "POST", "/api/v1/areas/" + id + "/repair", tag, "", "{}", 428, false, false, false},
		{"new-with-revision", "POST", "/api/v1/areas/repair", tag, `"area:` + id + `:1"`, "{}", 400, false, false, false},
		{"malformed-body", "POST", "/api/v1/areas/repair", tag, "", "{", 400, false, false, false},
		{"oversize-chunked", "POST", "/api/v1/areas/repair", tag, "", strings.Repeat(" ", RequestBytes+1), 413, false, false, true},
	} {
		t.Run(tc.name, func(t *testing.T) {
			r := httptest.NewRequest(tc.method, tc.path, strings.NewReader(tc.body))
			r.Header.Set("Content-Type", "application/json")
			r.Header.Set("Idempotency-Key", "repair-transport-key-0001")
			if tc.tag != "" {
				r.Header.Set("If-Repair-Match", tc.tag)
			}
			if tc.duplicate {
				r.Header.Add("If-Repair-Match", tc.tag)
			}
			if tc.etag != "" {
				r.Header.Set("If-Match", tc.etag)
			}
			if tc.chunked {
				r.Body = io.NopCloser(strings.NewReader(tc.body))
				r.ContentLength = -1
			}
			w := httptest.NewRecorder()
			handler := RepairHandler(Repository{}, func(*http.Request) access.Identity {
				if tc.anonymous {
					return nil
				}
				return repairPrincipal{}
			})
			server.HandlerWithTelemetry("spatial", handler, nil, httpapi.NewTelemetry("spatial", io.Discard)).ServeHTTP(w, r)
			observed, _ := json.Marshal(map[string]any{"path": r.URL.Path, "method": r.Method, "status": w.Code, "body": json.RawMessage(w.Body.Bytes()), "request_id": w.Header().Get("X-Request-ID")})
			t.Logf("repair_http_observation=%s", observed)
			if w.Code != tc.status || w.Header().Get("Cache-Control") != "private, no-store" || strings.Contains(w.Body.String(), "panic") {
				t.Fatalf("status %d want %d: %s", w.Code, tc.status, w.Body.String())
			}
		})
	}
}

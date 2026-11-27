package routing

import (
	"encoding/json"
	"mapsservice.local/maps/internal/platform/httpapi"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestDirectionsCandidateUnavailableAndStrictAdmission(t *testing.T) {
	h := DirectionsCandidateHandler(nil, nil, nil)
	hash := "sha256:" + strings.Repeat("a", 64)
	base := `{"locations":[{"lon":77,"lat":12},{"lon":77.1,"lat":12}],"profile":"car","graph_release":"` + hash + `","coverage_snapshot":"` + hash + `","profile_gate":"` + hash + `"}`
	for _, c := range []struct {
		method, path, body string
		status             int
		code               string
	}{
		{"GET", "/api/v1/routes/capabilities", "", 200, ""},
		{"POST", "/api/v1/routes/directions", base, 503, "PROFILE_UNAVAILABLE"},
		{"POST", "/api/v1/routes/directions", `{"locations":[{"lon":77,"lat":12},{"lon":77.1,"lat":12}],"profile":"car"}`, 400, "MALFORMED_REQUEST"},
		{"POST", "/api/v1/routes/directions", strings.Replace(base, `"car"`, `"motorcycle"`, 1), 422, "CAPABILITY_UNAVAILABLE"},
		{"POST", "/api/v1/routes/directions", strings.Replace(base, `"car"`, `"truck"`, 1), 400, "MALFORMED_REQUEST"},
		{"POST", "/api/v1/routes/directions", strings.Replace(base, `"lon":77.1`, `"lon":77`, 1), 422, "IDENTICAL_LOCATIONS"},
		{"POST", "/api/v1/routes/directions", strings.Replace(base, `"profile":"car"`, `"profile":"car","alternates":1000`, 1), 400, "MALFORMED_REQUEST"},
		{"POST", "/api/v1/routes/directions?token=x", base, 400, "MALFORMED_REQUEST"},
		{"GET", "/api/v1/routes/directions", "", 405, "METHOD_NOT_ALLOWED"},
	} {
		req := httptest.NewRequest(c.method, c.path, strings.NewReader(c.body))
		req.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, req)
		if w.Code != c.status {
			t.Fatalf("%s %s status %d want %d %s", c.method, c.path, w.Code, c.status, w.Body.String())
		}
		if c.code != "" {
			var e httpapi.ErrorEnvelope
			_ = json.Unmarshal(w.Body.Bytes(), &e)
			if e.Error.Code != c.code {
				t.Fatal(e)
			}
		} else {
			var caps ProfileCandidateCapabilities
			_ = json.Unmarshal(w.Body.Bytes(), &caps)
			for _, m := range caps.Modes {
				if m.Available {
					t.Fatal("nil engine advertised")
				}
			}
		}
	}
}

package routing

import (
	"bytes"
	"encoding/json"
	"net/http/httptest"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/platform/httpapi"
)

func TestCandidateStrictInputAndUnavailableDiscovery(t *testing.T) {
	h := httpapi.NewTelemetry("routing", &bytes.Buffer{}).Wrap(CandidateHandler(nil))
	base := `{"profile":"car","locations":[{"lon":77.592,"lat":12.97},{"lon":77.608,"lat":12.97}]}`
	for _, c := range []struct {
		body   string
		status int
		code   string
	}{
		{base, 503, "GRAPH_UNAVAILABLE"},
		{strings.Replace(base, `"profile":`, `"graph_release":"","profile":`, 1), 400, "MALFORMED_REQUEST"},
		{strings.Replace(base, `"car"`, `"truck"`, 1), 422, "CAPABILITY_UNAVAILABLE"},
		{strings.Replace(base, `"car"`, `"transit"`, 1), 422, "CAPABILITY_UNAVAILABLE"},
		{strings.Replace(base, `"car"`, `"auto"`, 1), 400, "MALFORMED_REQUEST"},
		{strings.Replace(base, `"car"`, `null`, 1), 400, "MALFORMED_REQUEST"},
		{strings.Replace(base, `77.592`, `1e309`, 1), 422, "UNSAFE_NUMBER"},
		{strings.Replace(base, `77.592`, `NaN`, 1), 400, "MALFORMED_REQUEST"},
		{strings.Replace(base, `77.592`, `181`, 1), 400, "MALFORMED_REQUEST"},
		{strings.Replace(base, `"lat":12.97`, `"lat":null`, 1), 400, "MALFORMED_REQUEST"},
		{strings.Replace(base, `77.608`, `77.592`, 1), 422, "IDENTICAL_LOCATIONS"},
		{strings.Replace(base, `"profile":`, `"profile":"car","profile":`, 1), 400, "MALFORMED_REQUEST"},
		{strings.Replace(base, `"profile":`, `"engine":"private.invalid","profile":`, 1), 400, "MALFORMED_REQUEST"},
		{strings.Replace(base, `"profile":`, `"options":{"height_m":3},"profile":`, 1), 400, "MALFORMED_REQUEST"},
		{strings.Replace(base, `"profile":`, `"options":{"departure_time":"2026-10-20T12:00:00Z"},"profile":`, 1), 400, "MALFORMED_REQUEST"},
		{base + ` {}`, 400, "MALFORMED_REQUEST"},
		{strings.Repeat(" ", 4097) + base, 413, "PAYLOAD_TOO_LARGE"},
	} {
		r := httptest.NewRequest("POST", "/api/v1/routes/calculate", strings.NewReader(c.body))
		r.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		var v httpapi.ErrorEnvelope
		_ = json.Unmarshal(w.Body.Bytes(), &v)
		if w.Code != c.status || v.Error.Code != c.code || len(v.Error.RequestID) != 32 {
			t.Fatal(c, w.Code, w.Body.String())
		}
	}
	for _, n := range []int{1, 2, 15, 16, 17} {
		points := []map[string]float64{}
		for i := range n {
			points = append(points, map[string]float64{"lon": 77.592 + float64(i)*0.0001, "lat": 12.97})
		}
		raw, _ := json.Marshal(map[string]any{"locations": points, "profile": "car"})
		r := httptest.NewRequest("POST", "/api/v1/routes/calculate", bytes.NewReader(raw))
		r.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		want := 503
		if n < 2 || n > 16 {
			want = 400
		}
		if w.Code != want {
			t.Fatal(n, w.Code, w.Body.String())
		}
	}
	r := httptest.NewRequest("GET", "/api/v1/routes/capabilities", nil)
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	var v CandidateCapabilities
	_ = json.Unmarshal(w.Body.Bytes(), &v)
	if w.Code != 200 || v.GraphRelease != nil || len(v.Modes) != 6 || v.ETAModel != "static_model" || v.ExactEdges || v.Matching || v.LiveTraffic || v.CoverageValidated || v.ProductionAdmitted {
		t.Fatal(w.Body.String())
	}
	for _, m := range v.Modes {
		if m.Available {
			t.Fatal(m)
		}
	}
}

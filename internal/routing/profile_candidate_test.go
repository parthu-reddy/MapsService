package routing

import (
	"bytes"
	"encoding/json"
	"net/http/httptest"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/platform/httpapi"
)

func TestProfileRequestStrictTypedControls(t *testing.T) {
	base := `{"locations":[{"lon":77.592,"lat":12.97},{"lon":77.608,"lat":12.97}],"profile":"car"}`
	for _, field := range []string{`"vehicle":null,`, `"vehicle":{"height_m":2},`, `"vehicle":{"height_m":2,"width_m":2,"length_m":6,"weight_kg":null},`, `"vehicle":{"height_m":2,"width_m":2,"length_m":6,"weight_kg":1000,"hazmat":true},`, `"exclude_ferries":null,`, `"exclude_ferries":0,`, `"EXCLUDE_FERRIES":true,`, `"profile_gate":"",`, `"profile_release":null,`, `"options":{"departure_time":"2026-10-20T15:00:00Z"},`, `"options":{"height_m":3},`} {
		var q ProfileCandidateRequest
		if json.Unmarshal([]byte("{"+field+base[1:]), &q) == nil {
			t.Fatal("accepted", field)
		}
	}
	var q ProfileCandidateRequest
	raw := `{"exclude_ferries":true,"vehicle":{"height_m":3,"width_m":2,"length_m":8,"weight_kg":10000},"profile_gate":"sha256:` + strings.Repeat("a", 64) + `",` + strings.Replace(base[1:], `"car"`, `"truck"`, 1)
	if json.Unmarshal([]byte(raw), &q) != nil || q.Vehicle == nil || q.Vehicle.Weight != 10000 || !q.ExcludeFerries || q.Profile != "truck" {
		t.Fatal(q)
	}
}
func TestTheHeadingIsTakenFromTheFirstStopOnly(t *testing.T) {
	stops := `{"locations":[{"lon":77.592,"lat":12.97A},{"lon":77.608,"lat":12.97B}],"profile":"car"}`
	for _, c := range []struct {
		first, second string
		heading       int
		ok            bool
	}{{"", "", -1, true}, {`,"heading":0`, "", 0, true}, {`,"heading":359`, "", 359, true}, {`,"heading":360`, "", 0, false}, {`,"heading":12.5`, "", 0, false}, {`,"heading":null`, "", 0, false}, {"", `,"heading":90`, 0, false}, {`,"speed":3`, "", 0, false}} {
		var q ProfileCandidateRequest
		e := json.Unmarshal([]byte(strings.Replace(strings.Replace(stops, "A", c.first, 1), "B", c.second, 1)), &q)
		if (e == nil) != c.ok || c.ok && (len(q.Locations) != 2 || (q.Heading == nil) != (c.heading < 0) || q.Heading != nil && *q.Heading != c.heading) {
			t.Fatal(c, e, q.Heading)
		}
	}
}
func TestProfileCapabilitiesFailClosedWithoutCertificate(t *testing.T) {
	var logs bytes.Buffer
	h := httpapi.NewTelemetry("routing", &logs).Wrap(ProfileCandidateHandler(nil, nil, nil))
	w := httptest.NewRecorder()
	r := httptest.NewRequest("GET", "/api/v1/routes/capabilities", nil)
	h.ServeHTTP(w, r)
	var v ProfileCandidateCapabilities
	if json.Unmarshal(w.Body.Bytes(), &v) != nil || w.Code != 200 || v.FerryExclusion || v.GraphRelease != "" {
		t.Fatal(w.Body.String())
	}
	for _, m := range v.Modes {
		if m.Available {
			t.Fatal("unvalidated mode", m)
		}
	}
	var diagnostic map[string]any
	if json.Unmarshal([]byte(strings.Split(logs.String(), "\n")[0]), &diagnostic) != nil || diagnostic["operation"] != "routing_profile" || diagnostic["stage"] != "native_readiness" || diagnostic["error_kind"] != "dependency_error" || diagnostic["request_id"] != w.Header().Get("X-Request-ID") {
		t.Fatal("missing correlated readiness cause", logs.String())
	}
}

func TestOriginalJSONVehiclePrecisionSurvivesFloatParsing(t *testing.T) {
	for _, number := range []string{"3.0000000000000001", "2.9999999999999999", "3.001", "0e999999999", "1e999999999"} {
		raw := `{"profile":"truck","locations":[{"lon":77.592,"lat":12.97},{"lon":77.608,"lat":12.97}],"vehicle":{"height_m":` + number + `,"width_m":2,"length_m":6,"weight_kg":1000}}`
		var q ProfileCandidateRequest
		if json.Unmarshal([]byte(raw), &q) == nil {
			t.Fatal("original precision lost", number)
		}
	}
}

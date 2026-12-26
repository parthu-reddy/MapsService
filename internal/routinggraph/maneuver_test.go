package routinggraph

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"log/slog"
	"os"
	"reflect"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/nativevalhalla/enginepb"
)

// engineWords is written by hand from the engine's enum, so a wrong generator
// cannot agree with itself.
var engineWords = []string{
	"none", "start", "start_right", "start_left", "destination", "destination_right", "destination_left", "becomes",
	"continue", "slight_right", "right", "sharp_right", "u_turn_right", "u_turn_left", "sharp_left", "left", "slight_left",
	"ramp_straight", "ramp_right", "ramp_left", "exit_right", "exit_left", "stay_straight", "stay_right", "stay_left",
	"merge", "roundabout_enter", "roundabout_exit", "ferry_enter", "ferry_exit", "transit", "transit_transfer",
	"transit_remain_on", "transit_connection_start", "transit_connection_transfer", "transit_connection_destination",
	"post_transit_connection_destination", "merge_right", "merge_left", "elevator_enter", "steps_enter",
	"escalator_enter", "building_enter", "building_exit", "level_change", "park_vehicle",
}

const typeAndNames = `"type":1,"street_names":["Owned Road"]`

func engineAnswer(t *testing.T, details string) []byte {
	t.Helper()
	if strings.Count(routeJSON, typeAndNames) != 1 {
		t.Fatal("routeJSON no longer carries one maneuver with ", typeAndNames)
	}
	raw := strings.Replace(routeJSON, typeAndNames, details, 1)
	return []byte(raw)
}

func captureLog(t *testing.T) *bytes.Buffer {
	t.Helper()
	var buf bytes.Buffer
	previous := slog.Default()
	slog.SetDefault(slog.New(slog.NewJSONHandler(&buf, nil)))
	t.Cleanup(func() { slog.SetDefault(previous) })
	return &buf
}

func TestManeuverTypeTableCoversTheEngineEnum(t *testing.T) {
	enum := enginepb.DirectionsLeg_Maneuver_Type_name
	if len(enum) != len(engineWords) || len(maneuverTypes) != len(enum) {
		t.Fatalf("engine enum has %d values, table %d, expected words %d", len(enum), len(maneuverTypes), len(engineWords))
	}
	for value, name := range enum {
		if got := maneuverTypes[int64(value)]; got != engineWords[value] {
			t.Errorf("%s (%d) is %q, want %q", name, value, got, engineWords[value])
		}
	}
}

func TestEveryEngineManeuverTypeBecomesItsWord(t *testing.T) {
	logged := captureLog(t)
	for value, word := range engineWords {
		v, e := parseRoute(context.Background(), engineAnswer(t, fmt.Sprintf(`"type":%d`, value)), routePoints)
		if e != nil || v.Legs[0].Maneuvers[0].Type != word {
			t.Fatalf("type %d: %v %+v", value, e, v.Legs)
		}
	}
	if logged.Len() != 0 {
		t.Fatal("known types were logged: ", logged.String())
	}
}

func TestUnknownManeuverTypeContinuesAndIsLoggedOnce(t *testing.T) {
	for _, value := range []string{"46", "999", "-1"} {
		logged := captureLog(t)
		v, e := parseRoute(context.Background(), engineAnswer(t, `"type":`+value+`,"street_names":["Canary Street"]`), routePoints)
		if e != nil || v.Legs[0].Maneuvers[0].Type != "continue" {
			t.Fatalf("type %s: %v %+v", value, e, v.Legs)
		}
		if raw, _ := json.Marshal(v); !strings.Contains(string(raw), `"type":"continue"`) {
			t.Fatal("raw engine value passed through")
		}
		lines := bytes.Split(bytes.TrimSpace(logged.Bytes()), []byte("\n"))
		var line map[string]any
		if len(lines) != 1 || json.Unmarshal(lines[0], &line) != nil {
			t.Fatalf("want one log line, got %s", logged)
		}
		if id, _ := line["request_id"].(string); line["error_kind"] != "unknown_maneuver_type" || line["operation"] != "route_answer" ||
			line["stage"] != "maneuver_type" || line["maneuvers"] != float64(1) || id == "" {
			t.Fatalf("log line %v", line)
		}
		if d, ok := line["duration_seconds"].(float64); !ok || d < 0 {
			t.Fatalf("duration %v", line["duration_seconds"])
		}
		// The time and duration may hold any digits by chance.
		delete(line, "time")
		delete(line, "duration_seconds")
		rest, _ := json.Marshal(line)
		for _, private := range []string{"Canary", "Drive east", "77.59", "12.97"} {
			if bytes.Contains(rest, []byte(private)) {
				t.Fatal("log carries route content: ", private)
			}
		}
	}
}

func TestMalformedManeuverDetailsAreRefused(t *testing.T) {
	for _, details := range []string{
		`"street_names":["Owned Road"]`, `"type":null`, `"type":"10"`, `"type":10.5`,
		`"type":1,"street_names":"Owned Road"`, `"type":1,"street_names":[7]`,
		`"type":26,"roundabout_exit_count":"3"`, `"type":26,"roundabout_exit_count":2.5`,
	} {
		if _, e := parseRoute(context.Background(), engineAnswer(t, details), routePoints); e != ErrResponse {
			t.Errorf("%s: %v", details, e)
		}
	}
}

func TestStreetNamesAreBoundedNeverCut(t *testing.T) {
	kannada := strings.Repeat("ರ", 85) // three bytes each: 255
	for _, tc := range []struct {
		name string
		in   any
		want []string
	}{
		{"absent", nil, []string{}},
		{"empty list", []string{}, []string{}},
		{"order kept", []string{"NH 44", "Hosur Road"}, []string{"NH 44", "Hosur Road"}},
		{"first four", []string{"a", "b", "c", "d", "e"}, []string{"a", "b", "c", "d"}},
		{"256 bytes kept, 257 dropped", []string{strings.Repeat("y", 257), strings.Repeat("x", 256)}, []string{strings.Repeat("x", 256)}},
		{"bytes, not characters", []string{kannada + "ab", kannada + "a"}, []string{kannada + "a"}},
		{"blank and repeated dropped", []string{"", " ", "a", "a", "b"}, []string{"a", "b"}},
		{"dropped names free their place", []string{"", "a", "b", "c", "d"}, []string{"a", "b", "c", "d"}},
	} {
		details := `"type":8`
		if tc.in != nil {
			raw, _ := json.Marshal(tc.in)
			details += `,"street_names":` + string(raw)
		}
		v, e := parseRoute(context.Background(), engineAnswer(t, details), routePoints)
		if e != nil || !reflect.DeepEqual(v.Legs[0].Maneuvers[0].StreetNames, tc.want) {
			t.Errorf("%s: %v %+v", tc.name, e, v.Legs)
		}
	}
}

func TestRoundaboutExitCountOnlyWhenTheEngineGivesOne(t *testing.T) {
	for in, want := range map[string]int{"": 0, "0": 0, "-1": 0, "1": 1, "3": 3, "99": 99, "100": 0} {
		details := `"type":26`
		if in != "" {
			details += `,"roundabout_exit_count":` + in
		}
		v, e := parseRoute(context.Background(), engineAnswer(t, details), routePoints)
		if e != nil || v.Legs[0].Maneuvers[0].RoundaboutExitCount != want {
			t.Fatalf("%q: %v %+v", in, e, v.Legs)
		}
		raw, _ := json.Marshal(v.Legs[0].Maneuvers[0])
		if strings.Contains(string(raw), "roundabout_exit_count") != (want != 0) {
			t.Fatalf("%q encoded as %s", in, raw)
		}
	}
}

func TestRouteViaNamesTheLongestStreets(t *testing.T) {
	step := func(metres float64, names ...string) Maneuver { return Maneuver{Distance: metres, StreetNames: names} }
	for _, tc := range []struct {
		name string
		legs []Leg
		want []string
	}{
		{"no names", []Leg{{Maneuvers: []Maneuver{step(900), step(0)}}}, []string{}},
		{"one name", []Leg{{Maneuvers: []Maneuver{step(900), step(5, "A")}}}, []string{"A"}},
		{"longest first, at most two", []Leg{{Maneuvers: []Maneuver{step(10, "A"), step(30, "B"), step(20, "C")}}}, []string{"B", "C"}},
		{"stretches and legs add up", []Leg{{Maneuvers: []Maneuver{step(20, "A"), step(30, "B"), step(25, "C")}}, {Maneuvers: []Maneuver{step(15, "A")}}}, []string{"A", "B"}},
		{"a tie keeps travel order", []Leg{{Maneuvers: []Maneuver{step(10, "C"), step(10, "A"), step(10, "B")}}}, []string{"C", "A"}},
		{"other names of one road are not a second road", []Leg{{Maneuvers: []Maneuver{step(50, "NH 44", "Hosur Road"), step(10, "B")}}}, []string{"NH 44", "B"}},
		{"arrival covers no distance", []Leg{{Maneuvers: []Maneuver{step(50, "A"), step(0, "B")}}}, []string{"A"}},
	} {
		if got := routeVia(tc.legs); !reflect.DeepEqual(got, tc.want) {
			t.Errorf("%s: %q, want %q", tc.name, got, tc.want)
		}
	}
	v, e := parseRoute(context.Background(), []byte(routeJSON), routePoints)
	if raw, _ := json.Marshal(v); e != nil || !strings.Contains(string(raw), `"summary":{"via":["Owned Road"]}`) {
		t.Fatalf("%v %s", e, raw)
	}
	v, e = parseRoute(context.Background(), engineAnswer(t, `"type":8`), routePoints)
	if raw, _ := json.Marshal(v); e != nil || !strings.Contains(string(raw), `"summary":{"via":[]}`) || !strings.Contains(string(raw), `"street_names":[]`) {
		t.Fatalf("%v %s", e, raw)
	}
}

func TestEveryProfileKeepsManeuverDetails(t *testing.T) {
	raw := strings.ReplaceAll(string(engineAnswer(t, `"type":26,"street_names":["Ring"],"roundabout_exit_count":2`)), `"summary":{`, `"summary":{"has_ferry":false,`)
	raw = strings.NewReplacer(`"drive"`, `"bicycle"`, `"car"`, `"hybrid"`).Replace(raw)
	v, _, _, e := parseProfileCandidate(context.Background(), []byte(raw), routePoints, "bicycle", "hybrid")
	if e != nil {
		t.Fatal(e)
	}
	m := v.Legs[0].Maneuvers[0]
	if m.Type != "roundabout_enter" || m.RoundaboutExitCount != 2 || !reflect.DeepEqual(m.StreetNames, []string{"Ring"}) || !reflect.DeepEqual(v.Summary.Via, []string{"Ring"}) {
		t.Fatalf("%+v", v)
	}
}

func TestDetailsValidRefusesWhatTheParserCannotProduce(t *testing.T) {
	fresh := func() Route {
		v, e := parseRoute(context.Background(), []byte(routeJSON), routePoints)
		if e != nil {
			t.Fatal(e)
		}
		return v
	}
	if !fresh().DetailsValid() {
		t.Fatal("parsed route refused")
	}
	for name, change := range map[string]func(*Route){
		"no type":             func(r *Route) { r.Legs[0].Maneuvers[0].Type = "" },
		"unknown type":        func(r *Route) { r.Legs[0].Maneuvers[0].Type = "hover" },
		"names missing":       func(r *Route) { r.Legs[0].Maneuvers[0].StreetNames, r.Summary.Via = nil, []string{} },
		"five names":          func(r *Route) { r.Legs[0].Maneuvers[0].StreetNames = []string{"Owned Road", "b", "c", "d", "e"} },
		"long name":           func(r *Route) { r.Legs[0].Maneuvers[0].StreetNames = []string{"Owned Road", strings.Repeat("x", 257)} },
		"blank name":          func(r *Route) { r.Legs[0].Maneuvers[0].StreetNames = []string{"Owned Road", ""} },
		"repeated name":       func(r *Route) { r.Legs[0].Maneuvers[0].StreetNames = []string{"Owned Road", "Owned Road"} },
		"negative exit":       func(r *Route) { r.Legs[0].Maneuvers[0].RoundaboutExitCount = -1 },
		"exit past the limit": func(r *Route) { r.Legs[0].Maneuvers[0].RoundaboutExitCount = 100 },
		"via missing":         func(r *Route) { r.Summary.Via = nil },
		"via from elsewhere":  func(r *Route) { r.Summary.Via = []string{"Other Road"} },
	} {
		r := fresh()
		change(&r)
		if r.DetailsValid() {
			t.Error("accepted: ", name)
		}
	}
}

// Every contract that carries a maneuver lists exactly the words the table can produce.
func TestRoutingContractsDeclareManeuverDetails(t *testing.T) {
	type schema struct {
		Type       any               `json:"type"`
		Enum       []string          `json:"enum"`
		Properties map[string]schema `json:"properties"`
		Required   []string          `json:"required"`
		Items      json.RawMessage   `json:"items"` // a coordinate pair has "items": false
		MinLength  int               `json:"minLength"`
		MaxLength  int               `json:"maxLength"`
		MaxItems   int               `json:"maxItems"`
		Minimum    float64           `json:"minimum"`
		Maximum    float64           `json:"maximum"`
		Extra      *bool             `json:"additionalProperties"`
	}
	nameItems := func(list schema) bool {
		var item schema
		return json.Unmarshal(list.Items, &item) == nil && item.Type == "string" && item.MinLength == 1 && item.MaxLength == 256
	}
	has := func(list []string, want string) bool {
		for _, v := range list {
			if v == want {
				return true
			}
		}
		return false
	}
	for file, route := range map[string]string{
		"routing-candidate-v1.json": "CandidateRoute", "routing-covered-candidate-v1.json": "CandidateRoute",
		"routing-profile-candidate-v1.json": "CandidateRoute", "routing-directions-candidate-v1.json": "Direction",
	} {
		raw, e := os.ReadFile("../../contracts/openapi/" + file)
		var doc struct {
			Components struct {
				Schemas map[string]schema `json:"schemas"`
			} `json:"components"`
		}
		if e != nil || json.Unmarshal(raw, &doc) != nil {
			t.Fatal(file, e)
		}
		m := doc.Components.Schemas["RouteManeuver"]
		if !reflect.DeepEqual(m.Properties["type"].Enum, engineWords) {
			t.Errorf("%s: type enum %q", file, m.Properties["type"].Enum)
		}
		names := m.Properties["street_names"]
		if names.MaxItems != 4 || !nameItems(names) {
			t.Errorf("%s: street_names %+v", file, names)
		}
		if exit := m.Properties["roundabout_exit_count"]; exit.Type != "integer" || exit.Minimum != 1 || exit.Maximum != 99 {
			t.Errorf("%s: roundabout_exit_count %+v", file, exit)
		}
		if !has(m.Required, "type") || !has(m.Required, "street_names") || has(m.Required, "roundabout_exit_count") {
			t.Errorf("%s: required %q", file, m.Required)
		}
		r := doc.Components.Schemas[route]
		summary := r.Properties["summary"]
		via := summary.Properties["via"]
		if !has(r.Required, "summary") || !has(summary.Required, "via") || summary.Extra == nil || *summary.Extra ||
			via.MaxItems != 2 || !nameItems(via) {
			t.Errorf("%s: %s.summary %+v", file, route, summary)
		}
	}
}

const spokenTexts = `"type":10,"verbal_transition_alert_instruction":"Turn right onto Owned Road.","verbal_pre_transition_instruction":"Turn right onto Owned Road. Then turn left.","verbal_post_transition_instruction":"Continue for 2 kilometers."`

func TestTheTextsForSpeechArriveUnchanged(t *testing.T) {
	v, e := parseRoute(context.Background(), engineAnswer(t, spokenTexts), routePoints)
	if e != nil {
		t.Fatal(e)
	}
	m := v.Legs[0].Maneuvers[0]
	if m.SayAhead != "Turn right onto Owned Road." || m.SayNow != "Turn right onto Owned Road. Then turn left." || m.SayAfter != "Continue for 2 kilometers." || !v.DetailsValid() {
		t.Fatalf("%+v", m)
	}
	raw, _ := json.Marshal(m)
	for _, field := range []string{`"say_ahead":"Turn right onto Owned Road."`, `"say_now":"Turn right onto Owned Road. Then turn left."`, `"say_after":"Continue for 2 kilometers."`} {
		if !bytes.Contains(raw, []byte(field)) {
			t.Errorf("%s is not in %s", field, raw)
		}
	}
}

func TestAMissingOrEmptyTextForSpeechIsLeftOut(t *testing.T) {
	for _, details := range []string{typeAndNames, typeAndNames + `,"verbal_transition_alert_instruction":"","verbal_pre_transition_instruction":"","verbal_post_transition_instruction":""`} {
		v, e := parseRoute(context.Background(), engineAnswer(t, details), routePoints)
		if e != nil {
			t.Fatal(e)
		}
		if raw, _ := json.Marshal(v); bytes.Contains(raw, []byte(`"say_`)) {
			t.Fatalf("an empty text is in %s", raw)
		}
	}
}

func TestATextForSpeechIsBoundedNeverCut(t *testing.T) {
	for _, name := range []string{"verbal_transition_alert_instruction", "verbal_pre_transition_instruction", "verbal_post_transition_instruction"} {
		for size, want := range map[int]error{512: nil, 513: ErrResponse} {
			if _, e := parseRoute(context.Background(), engineAnswer(t, typeAndNames+`,"`+name+`":"`+strings.Repeat("a", size)+`"`), routePoints); e != want {
				t.Errorf("%s of %d bytes: %v", name, size, e)
			}
		}
		if _, e := parseRoute(context.Background(), engineAnswer(t, typeAndNames+`,"`+name+`":7`), routePoints); e != ErrResponse {
			t.Errorf("%s as a number: %v", name, e)
		}
	}
	v, _ := parseRoute(context.Background(), engineAnswer(t, spokenTexts), routePoints)
	for _, field := range []*string{&v.Legs[0].Maneuvers[0].SayAhead, &v.Legs[0].Maneuvers[0].SayNow, &v.Legs[0].Maneuvers[0].SayAfter} {
		kept := *field
		*field = strings.Repeat("a", 513)
		if v.DetailsValid() {
			t.Error("a text of 513 bytes is valid")
		}
		*field = kept
	}
}

// Real answers of the pinned engine on the India graph, recorded on 26 December 2026.
func TestRecordedEngineAnswersKeepTheirTextsForSpeech(t *testing.T) {
	for profile, native := range map[string][2]string{"car": {"drive", "car"}, "bicycle": {"bicycle", "hybrid"}, "pedestrian": {"pedestrian", "foot"}} {
		raw, e := os.ReadFile("testdata/engine-answer-" + profile + ".json")
		if e != nil {
			t.Fatal(e)
		}
		var answer struct {
			Trip struct {
				Locations []Point `json:"locations"`
				Legs      []struct {
					Maneuvers []struct {
						Ahead string `json:"verbal_transition_alert_instruction"`
						Now   string `json:"verbal_pre_transition_instruction"`
						After string `json:"verbal_post_transition_instruction"`
					} `json:"maneuvers"`
				} `json:"legs"`
			} `json:"trip"`
		}
		if e := json.Unmarshal(raw, &answer); e != nil {
			t.Fatal(e)
		}
		route, _, _, e := parseProfileCandidate(context.Background(), raw, answer.Trip.Locations, native[0], native[1])
		if e != nil {
			t.Fatalf("%s: %v", profile, e)
		}
		if !route.DetailsValid() {
			t.Errorf("%s: details are not valid", profile)
		}
		for i, want := range answer.Trip.Legs[0].Maneuvers {
			got := route.Legs[0].Maneuvers[i]
			if got.SayAhead != want.Ahead || got.SayNow != want.Now || got.SayAfter != want.After || got.SayNow == "" {
				t.Errorf("%s, turn %d: %+v", profile, i, got)
			}
		}
	}
}

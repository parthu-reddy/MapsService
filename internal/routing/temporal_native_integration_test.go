//go:build integration

package routing

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"
)

// Extend the actual profile fixture. Native clock semantics and current public
// unsupported-time behavior are distinct observations, never a time capability.
func temporalBoundary(t *testing.T, ctx context.Context, s *httptest.Server, base string, nativeCalls func() int32, request func(*httptest.Server, string, string, string, int, string) json.RawMessage) {
	t.Helper()
	cases := []struct {
		label, explicit, native string
		bypass                  bool
	}{
		{"before_start", "2026-11-02T07:59:00+05:30", "2026-11-02T07:59", false},
		{"at_start", "2026-11-02T08:00:00+05:30", "2026-11-02T08:00", true},
		{"after_start", "2026-11-02T08:01:00+05:30", "2026-11-02T08:01", true},
		{"before_end", "2026-11-02T08:59:00+05:30", "2026-11-02T08:59", true},
		// Pinned3.9.1 is_conditional_active compares local hours+minutes
		// inclusively, so 09:00 is restricted and 09:01 is outside.
		{"at_end", "2026-11-02T09:00:00+05:30", "2026-11-02T09:00", true},
		{"after_end", "2026-11-02T09:01:00+05:30", "2026-11-02T09:01", false},
	}
	if e := os.MkdirAll("/results/temporal", 0700); e != nil {
		t.Fatal(e)
	}
	rows := []map[string]any{}
	client := &http.Client{Timeout: 4 * time.Second}
	for _, engine := range []struct{ suffix, zone string }{{"g4", "UTC"}, {"time", "Pacific/Honolulu"}} {
		for _, c := range cases {
			body, _ := json.Marshal(map[string]any{"locations": []map[string]any{{"lon": 77.8200, "lat": 13.1100, "radius": 25, "search_cutoff": 25, "minimum_reachability": 0}, {"lon": 77.8230, "lat": 13.1100, "radius": 25, "search_cutoff": 25, "minimum_reachability": 0}}, "costing": "auto", "date_time": map[string]any{"type": 1, "value": c.native}, "units": "kilometers", "shape_format": "polyline6", "costing_options": map[string]any{"auto": map[string]any{"speed_types": []string{}, "ignore_restrictions": false, "ignore_access": false}}})
			req, e := http.NewRequestWithContext(ctx, "POST", "http://"+os.Getenv("MAPS_ROUTE_PREFIX")+"-"+engine.suffix+":8002/route", bytes.NewReader(body))
			if e != nil {
				t.Fatal(e)
			}
			req.Header.Set("Content-Type", "application/json")
			response, e := client.Do(req)
			if e != nil {
				t.Fatal("temporal native request", e)
			}
			raw, e := io.ReadAll(io.LimitReader(response.Body, 65537))
			response.Body.Close()
			name := engine.suffix + "-" + c.label
			if err := os.WriteFile("/results/temporal/"+name+".request.json", body, 0600); err != nil {
				t.Fatal(err)
			}
			if err := os.WriteFile("/results/temporal/"+name+".response.json", raw, 0600); err != nil {
				t.Fatal(err)
			}
			if e != nil || len(raw) > 65536 || response.StatusCode != 200 {
				t.Fatalf("native temporal %s: status=%d", name, response.StatusCode)
			}
			var result struct {
				Trip struct {
					Locations []struct {
						DateTime string `json:"date_time"`
						Zone     string `json:"time_zone_name"`
						Offset   string `json:"time_zone_offset"`
					} `json:"locations"`
					Legs []struct {
						Shape     string `json:"shape"`
						Maneuvers []struct {
							Names []string `json:"street_names"`
						} `json:"maneuvers"`
					} `json:"legs"`
				} `json:"trip"`
			}
			if json.Unmarshal(raw, &result) != nil || len(result.Trip.Legs) != 1 || len(result.Trip.Locations) != 2 {
				t.Fatal("temporal response shape", name)
			}
			origin := result.Trip.Locations[0]
			if origin.Zone != "Asia/Kolkata" || origin.Offset != "+05:30" || !strings.HasPrefix(origin.DateTime, c.native) {
				t.Fatalf("native timezone not bound: %s %+v", name, origin)
			}
			// Independent polyline6 goldens encode the literal authored source
			// vertices A/B/C/D or A/B/E/F/C/D; no observed response derives them.
			expectedShape := "_nd_X_ewlsC?g^?_|B?g^"
			if c.bypass {
				expectedShape = "_nd_X_ewlsC?g^owH??_|BnwH??g^"
			}
			if result.Trip.Legs[0].Shape != expectedShape {
				t.Fatal("temporal source geometry oracle", name)
			}
			bypass := c.bypass
			names := ""
			for _, m := range result.Trip.Legs[0].Maneuvers {
				names += strings.Join(m.Names, " ") + " "
			}
			want := "Temporal Approach"
			if c.bypass {
				want = "Temporal Bypass"
			}
			if bypass != c.bypass || !strings.Contains(names, want) {
				t.Fatalf("conditional oracle %s: bypass=%t want=%t streets=%s", name, bypass, c.bypass, names)
			}
			rows = append(rows, map[string]any{"case": c.label, "engine_host_timezone": engine.zone, "explicit_offset_input": c.explicit, "native_local_clock": c.native, "native_origin_zone": origin.Zone, "native_origin_offset": origin.Offset, "bypass": bypass, "source_geometry_exact": true, "passed": true})
		}
	}
	unsupported := []string{}
	for _, c := range cases {
		unsupported = append(unsupported, c.explicit)
	}
	// Equivalent offset forms, omitted/ambiguous timezone, DST ambiguity, invalid
	// offsets and native controls all remain unavailable under the frozen API.
	unsupported = append(unsupported, "2026-11-02T02:30:00Z", "2026-11-02T02:30:00+00:00", "2026-11-02T08:00:00", "2026-11-01T01:30:00", "2026-11-02T08:00:00IST", "2026-11-02T08:00:00+25:00", "")
	previous := time.Local
	defer func() { time.Local = previous }()
	routeID := ""
	apiRows := []map[string]any{}
	for _, zone := range []string{"UTC", "Asia/Kolkata", "Pacific/Honolulu"} {
		local, e := time.LoadLocation(zone)
		if e != nil {
			t.Fatal(e)
		}
		time.Local = local
		before := nativeCalls()
		for _, v := range unsupported {
			field, _ := json.Marshal(v)
			request(s, "POST", "/api/v1/routes/calculate", `{"departure_time":`+string(field)+`,`+base[1:], 400, "MALFORMED_REQUEST")
		}
		for _, field := range []string{`"departure_time":null,`, `"date_time":{"type":0},`, `"options":{"departure_time":"2026-11-02T08:00:00+05:30"},`} {
			request(s, "POST", "/api/v1/routes/calculate", "{"+field+base[1:], 400, "MALFORMED_REQUEST")
		}
		if nativeCalls() != before {
			t.Fatal("unsupported departure input reached native engine", zone)
		}
		raw := request(s, "POST", "/api/v1/routes/calculate", base, 200, "")
		var result struct {
			ID       string `json:"id"`
			Graph    string `json:"graph_release"`
			Profile  string `json:"profile_release"`
			Model    string `json:"eta_model"`
			Computed string `json:"computed_at_utc"`
		}
		if json.Unmarshal(raw, &result) != nil || result.Graph == "" || result.Profile == "" || result.ID == "" || result.Model != "static_model" {
			t.Fatalf("missing static computation context %s", raw)
		}
		timestamp, e := time.Parse(time.RFC3339Nano, result.Computed)
		if e != nil {
			t.Fatal(e)
		}
		_, offset := timestamp.Zone()
		if offset != 0 {
			t.Fatal("computation clock not UTC")
		}
		if routeID != "" && routeID != result.ID {
			t.Fatal("host timezone changed static route identity")
		}
		routeID = result.ID
		caps := request(s, "GET", "/api/v1/routes/capabilities", "", 200, "")
		var capability ProfileCandidateCapabilities
		if json.Unmarshal(caps, &capability) != nil || capability.DepartureTime || capability.ETAModel != "static_model" {
			t.Fatal("unsupported time advertised")
		}
		apiRows = append(apiRows, map[string]any{"host_timezone": zone, "unsupported_fields_rejected_before_native": len(unsupported) + 3, "omitted_departure": "static_model", "route_id": result.ID, "graph_release": result.Graph, "profile_release": result.Profile, "computed_at": result.Computed, "passed": true})
	}
	proof := map[string]any{"status": "passed", "contract": "routing-profile-candidate-v1-static-time-unavailable", "native_restriction": "authored access:conditional=no @ (Mo 08:00-09:00); pinned3.9.1 inclusive end instant", "native_observations": rows, "public_observations": apiRows, "public_departure_time_available": false, "scope": "Actual selected native temporal prerequisite and complete current unsupported public time boundary. No time-dependent public routing, source/India/production admission."}
	raw, _ := json.MarshalIndent(proof, "", "  ")
	if e := os.WriteFile("/results/temporal.json", raw, 0600); e != nil {
		t.Fatal(e)
	}
	t.Log(fmt.Sprintf("temporal %d native boundaries, %d host-clock public contexts", len(rows), len(apiRows)))
}

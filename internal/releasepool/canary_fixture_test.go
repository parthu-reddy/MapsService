//go:build integration

package releasepool_test

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"mapsservice.local/maps/internal/canary"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
)

// Fault proxy modifies only the bounded probe response, never product state.
// The unchanged actual upstream body/release are frozen before these faults.
func compositionCanary(t *testing.T, client *http.Client, endpoint, release string) map[string]any {
	t.Helper()

	response, e := client.Get(endpoint)
	if e != nil {
		t.Fatal(e)
	}
	var capabilities struct {
		Graph    string `json:"graph_release"`
		Coverage string `json:"coverage_snapshot"`
		Gate     string `json:"profile_gate"`
	}
	if response.StatusCode != 200 || json.NewDecoder(response.Body).Decode(&capabilities) != nil {
		response.Body.Close()
		t.Fatal("native capabilities")
	}
	response.Body.Close()
	routeEndpoint := strings.TrimSuffix(endpoint, "capabilities") + "directions"
	requestBody, _ := json.Marshal(map[string]any{"profile": "car", "locations": []map[string]float64{{"lon": 77.592, "lat": 12.97}, {"lon": 77.608, "lat": 12.97}}, "graph_release": capabilities.Graph, "coverage_snapshot": capabilities.Coverage, "profile_gate": capabilities.Gate, "exclude_ferries": false})
	fetch := func(c context.Context) (*http.Response, error) {
		request, _ := http.NewRequestWithContext(c, "POST", routeEndpoint, bytes.NewReader(requestBody))
		request.Header.Set("Content-Type", "application/json")
		return client.Do(request)
	}
	normalize := func(raw []byte) (map[string]any, []byte) {
		var payload map[string]any
		if json.Unmarshal(raw, &payload) != nil {
			return nil, nil
		}
		routes, ok := payload["routes"].([]any)
		if !ok {
			return nil, nil
		}
		for _, r := range routes {
			route := r.(map[string]any)
			delete(route, "computed_at_utc")
		}
		delete(payload, "save_selection")
		data, _ := json.Marshal(payload)
		return payload, data
	}
	response, e = fetch(context.Background())
	if e != nil {
		t.Fatal(e)
	}
	baseline, e := io.ReadAll(io.LimitReader(response.Body, 2<<20))
	response.Body.Close()
	if e != nil || response.StatusCode != 200 {
		t.Fatal("native route canary prerequisite", response.StatusCode, e)
	}
	expected, raw := normalize(baseline)
	if expected == nil {
		t.Fatal("native route JSON")
	}
	routes := expected["routes"].([]any)
	if len(routes) == 0 {
		t.Fatal("native path absent")
	}
	actual, e := fetch(context.Background())
	if e != nil {
		t.Fatal(e)
	}
	healthyBytes, _ := io.ReadAll(io.LimitReader(actual.Body, 2<<20))
	actual.Body.Close()
	_, healthy := normalize(healthyBytes)
	positive := canary.ExactJSON(&http.Response{StatusCode: actual.StatusCode, Header: actual.Header, Body: io.NopCloser(bytes.NewReader(healthy))}, canary.Expectation{Release: release, CanonicalJSON: raw})
	if !positive.Eligible {
		t.Fatal("healthy current canary refused", positive)
	}
	observations := []map[string]any{}
	for _, fault := range []string{"wrong_path", "private_field", "stale_release"} {
		proxy := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {

			upstream, e := fetch(r.Context())
			if e != nil {
				w.WriteHeader(503)
				return
			}
			defer upstream.Body.Close()
			data, _ := io.ReadAll(io.LimitReader(upstream.Body, 2<<20))
			payload, _ := normalize(data)
			if payload == nil {
				w.WriteHeader(503)
				return
			}
			header := upstream.Header.Get("X-Maps-Release")
			if fault == "wrong_path" {
				route := payload["routes"].([]any)[0].(map[string]any)
				leg := route["legs"].([]any)[0].(map[string]any)
				coordinates := leg["coordinates"].([]any)
				coordinates[0] = []float64{78, 14}
			}
			if fault == "private_field" {
				payload["private_field"] = "OWNED_PRIVATE_CANARY"
			}
			if fault == "stale_release" {
				header = "sha256:stale"
			}
			w.Header().Set("X-Maps-Release", header)
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(200)
			_ = json.NewEncoder(w).Encode(payload)
		}))
		start := time.Now()
		ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
		request, _ := http.NewRequestWithContext(ctx, "GET", proxy.URL, nil)
		observed, e := http.DefaultClient.Do(request)
		if e != nil {
			cancel()
			proxy.Close()
			t.Fatal(e)
		}
		decision := canary.ExactJSON(observed, canary.Expectation{Release: release, CanonicalJSON: raw})
		cancel()
		proxy.Close()
		if decision.Eligible || decision.Status != 200 {
			t.Fatal("healthy incorrect candidate promoted", fault, decision)
		}
		observations = append(observations, map[string]any{"fault": fault, "decision": decision, "elapsed_ms": float64(time.Since(start)) / float64(time.Millisecond), "promotion_vetoed": true})
	}
	return map[string]any{"status": "passed", "errors": []string{}, "baseline": json.RawMessage(raw), "release": release, "observations": observations, "fault_boundary": "actual native directions POST through owned HTTP200 fault proxy; native first path coordinate/private field/release are separate mutations; only computed_at_utc and save_selection normalized"}
}

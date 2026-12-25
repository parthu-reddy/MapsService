package edge

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

// Routing, search and postal follow the national release service's per-service
// readiness; map stays as the release administration answered it, and an
// unreachable or malformed status never claims a feature.
func TestNationalCapabilitiesFollowReleaseStatus(t *testing.T) {
	body := `{"release":"` + strings.Repeat("a", 64) + `","services":{"graph":true,"search":true,"postal":false}}`
	status := 200
	release := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/status" {
			t.Errorf("status path %q", r.URL.Path)
		}
		w.WriteHeader(status)
		_, _ = w.Write([]byte(body))
	}))
	defer release.Close()
	h, err := WithNationalCapabilities(Handler(), release.URL+"/status")
	if err != nil {
		t.Fatal(err)
	}
	features := func() (map[string]Feature, string) {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/capabilities", nil))
		var out Capabilities
		if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &out) != nil {
			t.Fatal("capabilities", w.Code, w.Body.String())
		}
		return out.Features, w.Header().Get("Cache-Control")
	}
	got, cache := features()
	want := map[string]Feature{"routing": {true, ReasonActive}, "search": {true, ReasonActive}, "postal": {false, ReasonUnavailable},
		"map": {false, ReasonUnavailable}, "editing": {false, ReasonUnavailable}, "terrain": {false, ReasonUnavailable}}
	if cache != "no-store" || len(got) != len(want) {
		t.Fatal("shape", got, cache)
	}
	for k, v := range want {
		if got[k] != v {
			t.Fatalf("%s: %+v, want %+v", k, got[k], v)
		}
	}
	for name, fault := range map[string]func(){
		"unavailable": func() { status = 503 },
		"malformed":   func() { status, body = 200, `{"release":"x","services":{"graph":true}}` },
		"oversized":   func() { body = `{"release":"` + strings.Repeat("a", 64) + `","services":{"graph":true},"x":"` + strings.Repeat("y", 5000) + `"}` },
	} {
		fault()
		got, _ = features()
		for _, k := range []string{"routing", "search", "postal"} {
			if got[k] != (Feature{false, ReasonUnavailable}) {
				t.Fatal(name, k, got[k])
			}
		}
	}
	// Nothing of a failure is kept: the next request asks again.
	status, body = 200, `{"release":"`+strings.Repeat("a", 64)+`","services":{"graph":true,"search":true,"postal":true}}`
	got, _ = features()
	for _, k := range []string{"routing", "search", "postal"} {
		if got[k] != (Feature{true, ReasonActive}) {
			t.Fatal("not recovered", k, got[k])
		}
	}
	release.Close()
	got, _ = features()
	if got["routing"].Available {
		t.Fatal("unreachable release service claimed routing")
	}
	// Query refusal and other paths pass through untouched.
	w := httptest.NewRecorder()
	h.ServeHTTP(w, httptest.NewRequest("GET", "/api/v1/capabilities?x=1", nil))
	if w.Code != 400 {
		t.Fatal("query accepted", w.Code)
	}
	for _, bad := range []string{"https://release:8794/status", "release:8794", "http://user@release/status", "http://release/status?x=1"} {
		if _, err := WithNationalCapabilities(Handler(), bad); err == nil {
			t.Fatal("accepted status URL", bad)
		}
	}
}

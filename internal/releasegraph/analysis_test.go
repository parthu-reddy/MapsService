package releasegraph

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

// The ordinary adapter inventories already own descriptors, caps, cancellation,
// validation ordering, buffering and privacy. These are the added analysis pins
// and explicit-operation boundary, using the same fixture and backend.
func TestAnalysisProjectionPinsAllowlistAndOwningErrors(t *testing.T) {
	c, _ := fixture(t)
	drift := ""
	c.Analysis = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/routes/analyses/capabilities" {
			graph := c.Context.GraphRelease
			if drift == "graph" {
				graph = release("other")
			}
			available := drift != "unavailable"
			_ = json.NewEncoder(w).Encode(map[string]any{"scope": "inactive_owned_synthetic_analyses", "graph_release": graph, "profile_gate": c.Context.ProfileGate, "coverage_snapshot": c.Context.CoverageSnapshot, "features": map[string]any{"matrix": map[string]bool{"available": available}, "isochrones": map[string]bool{"available": true}, "match": map[string]bool{"available": true}, "optimise": map[string]bool{"available": true}}})
			return
		}
		if r.Method != "POST" {
			w.WriteHeader(405)
			return
		}
		if r.Header.Get("Content-Type") != "application/json" {
			w.WriteHeader(415)
			_, _ = w.Write([]byte(`{"code":"UNSUPPORTED_MEDIA_TYPE"}`))
			return
		}
		_, _ = w.Write([]byte(`{"fixture_analysis":true}`))
	})
	a, err := New(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	for _, path := range []string{"/matrix", "/isochrones", "/match", "/optimise", "/elevation"} {
		req := httptest.NewRequest("POST", path, strings.NewReader(`{}`))
		req.Header.Set("Content-Type", "application/json")
		w := httptest.NewRecorder()
		a.Backend().Handler.ServeHTTP(w, req)
		if w.Code != 200 || w.Body.String() != `{"fixture_analysis":true}` {
			t.Fatal(path, w.Code, w.Body.String())
		}
	}
	for _, state := range []string{"graph", "unavailable"} {
		drift = state
		w := httptest.NewRecorder()
		req := httptest.NewRequest("POST", "/matrix", strings.NewReader(`{}`))
		req.Header.Set("Content-Type", "application/json")
		a.Backend().Handler.ServeHTTP(w, req)
		if w.Code != 503 || w.Body.Len() != 0 {
			t.Fatal("drift escaped", state, w.Code, w.Body.String())
		}
		w = httptest.NewRecorder()
		a.Backend().Handler.ServeHTTP(w, httptest.NewRequest("POST", "/matrix", nil))
		if w.Code != 415 || !strings.Contains(w.Body.String(), "UNSUPPORTED_MEDIA_TYPE") {
			t.Fatal("owner error masked", w.Code)
		}
		if other, err := New(context.Background(), c); err == nil || other != nil {
			t.Fatal("invalid analysis context admitted")
		}
	}
	for _, path := range []string{"/private", "/api/v1/routes/matrix", "/matrix?worker=private"} {
		w := httptest.NewRecorder()
		a.Backend().Handler.ServeHTTP(w, httptest.NewRequest("POST", path, nil))
		if w.Code != 404 {
			t.Fatal(path, w.Code)
		}
	}
	c.Analysis = nil
	b, err := New(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	w := httptest.NewRecorder()
	b.Backend().Handler.ServeHTTP(w, httptest.NewRequest("POST", "/matrix", nil))
	if w.Code != 404 {
		t.Fatal("unconfigured analysis exposed")
	}
}

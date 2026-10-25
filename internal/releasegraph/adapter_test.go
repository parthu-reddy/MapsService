package releasegraph

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"

	"mapsservice.local/maps/internal/releases"
)

func hash(value string) string {
	sum := sha256.Sum256([]byte(value))
	return hex.EncodeToString(sum[:])
}

func release(value string) string { return "sha256:" + hash(value) }

func fixture(t *testing.T) (Config, *atomic.Int32) {
	t.Helper()
	c := Context{GraphRelease: release("graph"), ProfileRelease: release("profile"), CoverageSnapshot: release("coverage"), ProfileGate: release("gate")}
	payloads, err := DescriptorPayloads(c)
	if err != nil {
		t.Fatal(err)
	}
	m := releases.Manifest{Version: 1, Name: "graph_fixture", Components: map[string]releases.Ref{}, SkewEvidenceSHA256: hash("skew")}
	for _, kind := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style", "profiles", "graph", "templates", "metadata", "bindings", "controls", "search", "poi"} {
		m.Components[kind] = releases.Ref{Release: "fixture_" + kind, SHA256: hash(kind)}
	}
	requires := map[string][]string{"profiles": {}, "graph": {"map_source", "profiles", "coverage"}, "bindings": {"graph", "profiles", "metadata"}, "controls": {"graph", "profiles", "bindings"}}
	descriptors := map[string][]byte{}
	for _, kind := range []string{"profiles", "graph", "bindings", "controls"} {
		a := releases.Artifact{Version: 1, Kind: kind, Release: m.Components[kind].Release, PayloadSHA256: digest(payloads[kind]), Requires: map[string]releases.Ref{}}
		for _, dependency := range requires[kind] {
			a.Requires[dependency] = m.Components[dependency]
		}
		raw, err := json.Marshal(a)
		if err != nil {
			t.Fatal(err)
		}
		descriptors[kind] = raw
		ref := m.Components[kind]
		ref.SHA256 = digest(raw)
		m.Components[kind] = ref
	}
	var probes atomic.Int32
	handler := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/api/v1/routes/capabilities" {
			_ = json.NewEncoder(w).Encode(map[string]any{"scope": "inactive_synthetic_validated_profiles", "graph_release": c.GraphRelease, "coverage_snapshot": c.CoverageSnapshot, "profile_gate": c.ProfileGate, "production_admitted": false, "access_policy": "source_guarded_private_denial_destination_endpoints_only", "eta_model": "static_model", "live_traffic": false, "departure_time": false, "ferry_exclusion": true, "truck_dimensions": []string{"height_m", "width_m", "length_m", "weight_kg"}, "modes": []map[string]any{{"profile": "car", "available": true}, {"profile": "truck", "available": true}, {"profile": "bicycle", "available": true}, {"profile": "pedestrian", "available": true}, {"profile": "motorcycle", "available": false}, {"profile": "transit", "available": false}}})
			return
		}
		if r.URL.Path == "/api/v1/routes/directions" && r.Method == http.MethodPost {
			_, _ = w.Write([]byte(`{"route":"fixture"}`))
			return
		}
		http.NotFound(w, r)
	})
	return Config{Manifest: m, Descriptors: descriptors, Context: c, Handler: handler, Probe: func(context.Context) error { probes.Add(1); return nil }}, &probes
}

func TestDescriptorPayloadsRejectsUnpinnedContextAndReturnsCopies(t *testing.T) {
	if payloads, err := DescriptorPayloads(Context{}); err == nil || payloads != nil {
		t.Fatal("unbound context produced artifact payloads")
	}
	c, _ := fixture(t)
	first, err := DescriptorPayloads(c.Context)
	if err != nil {
		t.Fatal(err)
	}
	second, err := DescriptorPayloads(c.Context)
	if err != nil || len(first) != len(kinds) || len(second) != len(kinds) {
		t.Fatal(err)
	}
	first["graph"][0] ^= 1
	if string(first["graph"]) == string(second["graph"]) {
		t.Fatal("caller mutation changed a later artifact payload")
	}
}

func TestAdapterBindsCurrentGraphCapabilitiesAndExactDescriptors(t *testing.T) {
	c, probes := fixture(t)
	a, err := New(context.Background(), c)
	if err != nil || probes.Load() != 1 || a.Release() == "" {
		t.Fatal(err, probes.Load())
	}
	b := a.Backend()
	if err := b.Probe(context.Background()); err != nil || probes.Load() != 2 {
		t.Fatal(err, probes.Load())
	}
	w := httptest.NewRecorder()
	directions := httptest.NewRequest(http.MethodPost, "/directions", strings.NewReader(`{}`))
	directions.Header.Set("Content-Type", "application/json")
	b.Handler.ServeHTTP(w, directions)
	if w.Code != http.StatusOK || w.Body.String() != `{"route":"fixture"}` || probes.Load() != 3 {
		t.Fatal(w.Code, w.Body.String())
	}
	for _, path := range []string{"/api/v1/routes/directions", "/directions?private=1", "/unknown"} {
		w = httptest.NewRecorder()
		b.Handler.ServeHTTP(w, httptest.NewRequest(http.MethodGet, path, nil))
		if w.Code != http.StatusNotFound {
			t.Fatal(path, w.Code)
		}
	}
	b.Close()
	if err := b.Probe(context.Background()); err == nil {
		t.Fatal("closed adapter remained ready")
	}
}

func TestAdapterRejectsDescriptorAndLiveCapabilityMismatches(t *testing.T) {
	for _, mutate := range []func(*Config){
		func(c *Config) { c.Descriptors["graph"] = append(c.Descriptors["graph"], ' ') },
		func(c *Config) { c.Context.ProfileGate = release("other-gate") },
		func(c *Config) { c.Probe = func(context.Context) error { return context.DeadlineExceeded } },
		func(c *Config) { c.Handler = http.NotFoundHandler() },
	} {
		c, _ := fixture(t)
		mutate(&c)
		if a, err := New(context.Background(), c); a != nil || err == nil {
			t.Fatal("invalid graph adapter admitted", err)
		}
	}
}

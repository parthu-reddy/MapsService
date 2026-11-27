package identity_test

import (
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/catalogue"
	"mapsservice.local/maps/internal/edge"
	"mapsservice.local/maps/internal/identity"
	"mapsservice.local/maps/internal/releaseadmin"
	"mapsservice.local/maps/internal/releases"
)

// releaseKinds is authored independently of internal/releases' dependency table.
var releaseKinds = []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency",
	"tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style", "profiles", "graph", "templates", "metadata",
	"bindings", "controls", "search", "poi"}

func validManifest(t *testing.T) map[string]any {
	t.Helper()
	components := map[string]any{}
	for _, kind := range releaseKinds {
		components[kind] = map[string]any{"release": "release-a", "sha256": strings.Repeat("b", 64)}
	}
	m := map[string]any{"version": 1, "name": "release-a", "components": components, "max_source_skew_seconds": 86400, "skew_evidence_sha256": strings.Repeat("c", 64)}
	raw, _ := json.Marshal(m)
	if _, err := releases.Decode(raw); err != nil {
		t.Fatalf("positive control manifest refused: %v", err)
	}
	return m
}

// A signed-in caller's malformed administration command is refused by the edge
// before any store transaction: the zero pools here would panic if reached.
// Manifests cannot name a file or URL, and the worker-only job steps are closed.
func TestEdgeReleaseAdminRefusesUntrustedInputBeforeTheStores(t *testing.T) {
	fx := identity.NewEdgeFixture(t)
	h := edge.HandlerWithReleaseAdmin(fx.Adapter, &releaseadmin.Runtime{Releases: releases.Store{DB: &pgxpool.Pool{}}, Catalogue: catalogue.Store{DB: &pgxpool.Pool{}}}, http.NotFoundHandler())
	withPath := validManifest(t)
	withPath["path"] = "/etc/passwd"
	withURL := validManifest(t)
	withURL["components"].(map[string]any)["tiles"].(map[string]any)["url"] = "https://attacker.test/tiles.pmtiles"
	withSource := validManifest(t)
	withSource["source"] = "file:///var/lib/maps"
	encode := func(v any) string { raw, _ := json.Marshal(v); return string(raw) }
	job := "/api/v1/catalogue/candidates/" + anID + "/jobs/" + anID + "/steps"
	for _, tc := range []struct {
		name, path, body, contentType, code string
		status                              int
	}{
		{"manifest-path-field", "/api/v1/releases/candidates", encode(withPath), "application/json", "INVALID_REQUEST", 400},
		{"manifest-component-url", "/api/v1/releases/candidates", encode(withURL), "application/json", "INVALID_REQUEST", 400},
		{"manifest-source-field", "/api/v1/releases/candidates", encode(withSource), "application/json", "INVALID_REQUEST", 400},
		{"manifest-not-json-media", "/api/v1/releases/candidates", encode(validManifest(t)), "text/plain", "UNSUPPORTED_MEDIA_TYPE", 415},
		{"review-unknown-decision", "/api/v1/releases/candidates/" + strings.Repeat("a", 64) + "/review", `{"expected_revision":1,"decision":"approve","evidence_sha256":"` + strings.Repeat("d", 64) + `"}`, "application/json", "INVALID_REQUEST", 400},
		{"review-actor-field", "/api/v1/releases/candidates/" + strings.Repeat("a", 64) + "/review", `{"expected_revision":1,"decision":"admit","evidence_sha256":"` + strings.Repeat("d", 64) + `","actor":"publisher"}`, "application/json", "MALFORMED_REQUEST", 400},
		{"switch-unknown-operation", "/api/v1/releases/active", `{"sha256":"` + strings.Repeat("a", 64) + `","expected_active_revision":1,"operation":"activate"}`, "application/json", "INVALID_REQUEST", 400},
		{"catalogue-switch-unknown-operation", "/api/v1/catalogue/active", `{"candidate_id":"` + anID + `","expected_active_revision":1,"operation":"force"}`, "application/json", "INVALID_REQUEST", 400},
		{"worker-start", job, `{"action":"start","generation":1}`, "application/json", "INVALID_REQUEST", 400},
		{"worker-checkpoint", job, `{"action":"checkpoint","generation":1}`, "application/json", "INVALID_REQUEST", 400},
		{"worker-complete", job, `{"action":"complete","generation":1}`, "application/json", "INVALID_REQUEST", 400},
		{"worker-complete-with-result", job, `{"action":"complete","generation":1,"progress":100,"result_sha256":"` + strings.Repeat("e", 64) + `"}`, "application/json", "MALFORMED_REQUEST", 400},
		{"bundle-unknown-field", "/api/v1/catalogue/candidates", `{"version":1,"sources":[],"layers":[],"style":{},"path":"/srv"}`, "application/json", "INVALID_REQUEST", 400},
		{"query-names-actor", "/api/v1/releases/active?actor=publisher", `{}`, "application/json", "MALFORMED_REQUEST", 400},
	} {
		t.Run(tc.name, func(t *testing.T) {
			r := fx.Request(http.MethodPost, tc.path, fx.Cookie)
			r.Body = http.NoBody
			if tc.body != "" {
				r = fx.Request(http.MethodPost, tc.path, fx.Cookie)
				r.Body = nopBody(tc.body)
				r.ContentLength = int64(len(tc.body))
			}
			r.Header.Set("Content-Type", tc.contentType)
			r.Header.Set("Origin", "https://maps.test")
			r.Header.Set("X-CSRF-Token", fx.CSRF)
			r.Header.Set("Idempotency-Key", strings.Repeat("k", 24))
			w := recorder()
			h.ServeHTTP(w, r)
			if w.Code != tc.status || !strings.Contains(w.Body.String(), `"code":"`+tc.code+`"`) {
				t.Fatalf("%s: status %d body %s; want %d %s", tc.name, w.Code, w.Body.String(), tc.status, tc.code)
			}
			if w.Header().Get("Cache-Control") != "private, no-store" {
				t.Fatalf("refusal is cacheable: %q", w.Header().Get("Cache-Control"))
			}
		})
	}
}

func nopBody(s string) io.ReadCloser       { return io.NopCloser(strings.NewReader(s)) }
func recorder() *httptest.ResponseRecorder { return httptest.NewRecorder() }

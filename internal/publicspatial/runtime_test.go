package publicspatial

import (
	"mapsservice.local/maps/internal/discovery"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func fixtureConfig() Config {
	id := "00000000-0000-4000-8000-000000000001"
	index := "sha256:" + strings.Repeat("a", 64)
	return Config{Version: 1, Mode: "synthetic", DatabaseFile: "/run/maps/reader", IndexRoot: "/candidate", Index: index, Release: id, Postal: id, Binding: discovery.Binding{Version: 1, Rows: 1, SHA256: strings.Repeat("b", 64), Release: discovery.Release{ID: id, Index: index, Coverage: id}}}
}
func TestPublicSpatialRequiresTheExactSyntheticBoundModel(t *testing.T) {
	c := fixtureConfig()
	if !valid(c) {
		t.Fatal("Valid synthetic fixture refused")
	}
	for _, change := range []func(*Config){func(c *Config) { c.Mode = "production" }, func(c *Config) { c.Binding.Release.Coverage = "00000000-0000-4000-8000-000000000002" }, func(c *Config) { c.Binding.Release.ProductionAdmitted = true }, func(c *Config) { c.Binding.SHA256 = "invalid" }, func(c *Config) { c.Binding.Rows = 1001 }} {
		c := fixtureConfig()
		change(&c)
		if valid(c) {
			t.Fatal("Unsafe/unbound synthetic configuration accepted")
		}
	}
}
func TestPublicSpatialMountsOnlyItsExistingDiscoveryOperations(t *testing.T) {
	search := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(202) })
	post := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(404) })
	for _, path := range []string{"/api/v1/search?q=fixture", "/api/v1/reverse?lon=77&lat=13", "/api/v1/pois?category=amenity:cafe", "/api/v1/features/osm:node:101"} {
		w := httptest.NewRecorder()
		Handler(search, post).ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		if w.Code != 202 {
			t.Fatal("Public discovery handler was not mounted", path, w.Code)
		}
	}
	for _, path := range []string{"/api/v1/search-extra", "/api/v1/features/osm:node:101/more", "/api/v1/private-search", "/api/v1/resources"} {
		w := httptest.NewRecorder()
		Handler(search, post).ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		if w.Code != 404 {
			t.Fatal("Public discovery path widened", path, w.Code)
		}
	}
}

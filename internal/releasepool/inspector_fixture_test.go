//go:build integration

package releasepool

import (
	"context"
	"encoding/json"
	"net"
	"net/http"
	"net/url"
	"os"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/mapassets"
	"mapsservice.local/maps/internal/publicmaps"
	"mapsservice.local/maps/internal/releasebootstrap"
)

// This owned fixture composes the real public map decoders and release manager
// with an immutable, source-backed detail fixture. It does not mount a product
// discovery store or authenticate a user. Those contracts keep their own tests.
func TestFeatureInspectorBrowserFixture(t *testing.T) {
	if os.Getenv("MAPS_INSPECTOR_FIXTURE") != "owned-disposable" {
		t.Skip("owned inspector fixture required")
	}
	var c struct{ Snapshot, Assets, Martin, Origin, Base, Source, Release, Listen, Ready string }
	raw, e := os.ReadFile(os.Getenv("MAPS_INSPECTOR_CONFIG"))
	if e != nil || json.Unmarshal(raw, &c) != nil {
		t.Fatal("fixture configuration")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 40*time.Second)
	defer cancel()
	source, e := os.OpenRoot(c.Source)
	if e != nil {
		t.Fatal(e)
	}
	defer source.Close()
	manifest, e := source.ReadFile("source-manifest.json")
	if e != nil {
		t.Fatal(e)
	}
	config, e := source.ReadFile("config.json")
	if e != nil {
		t.Fatal(e)
	}
	input, e := ingestion.ValidateOSM(ctx, source, manifest, config)
	if e != nil {
		t.Fatal(e)
	}
	priorManifest, e := source.ReadFile("prior-manifest.json")
	if e != nil {
		t.Fatal(e)
	}
	prior, e := ingestion.ValidateOSM(ctx, source, priorManifest, config)
	if e != nil {
		t.Fatal(e)
	}
	deleted := false
	for _, f := range prior.Public {
		if f.ID == "osm:node:6" {
			deleted = true
		}
	}
	if !deleted || prior.Source.SHA256 == input.Source.SHA256 {
		t.Fatal("previous source deletion oracle")
	}
	features := map[string]any{}
	for _, f := range input.Public {
		label := "Unnamed source feature"
		if f.Name != nil && *f.Name != "" {
			label = *f.Name
		}
		features[f.ID] = map[string]any{"id": f.ID, "osm_type": f.Type, "osm_id": f.OSMID, "name": f.Name, "label": map[string]any{"text": label, "language": nil, "basis": "fixture_source"}, "category": f.Category, "address": f.Address, "geometry": json.RawMessage(f.Geometry), "geometry_status": f.GeometryStatus, "supported_coverage": string(f.Geometry) != "null"}
	}
	if features["osm:node:1"] == nil || features["osm:way:1"] == nil || features["osm:node:4"] == nil || features["osm:node:6"] != nil {
		t.Fatal("independent inspector identities")
	}
	m, _, sets := setup(t)
	m.requestLimit = 10 * time.Second
	s := sets[0]
	backends := adapters(s, nil)
	prefix := c.Base + "v1/sets/" + s.SHA256 + "/tiles/"
	base := c.Origin + prefix
	public, e := publicmaps.New(ctx, publicmaps.Config{Directory: c.Snapshot, PublicURL: base, MartinURL: c.Martin})
	if e != nil {
		t.Fatal(e)
	}
	tileJSON := base + "public/" + public.Revision() + "/basemap.json"
	assets, e := mapassets.New(mapassets.Config{Directory: c.Assets, PublicURL: base, TileJSON: tileJSON})
	if e != nil {
		t.Fatal(e)
	}
	tiles := backends["tiles"]
	tiles.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/map.json" {
			w.Header().Set("Content-Type", "application/json")
			_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "assets": base + "assets/" + assets.Revision() + "/release.json", "tilejson": tileJSON})
			return
		}
		req := r.Clone(r.Context())
		u := *r.URL
		u.Path = strings.TrimSuffix(prefix, "/") + r.URL.Path
		req.URL = &u
		if strings.HasPrefix(r.URL.Path, "/assets/") {
			assets.ServeHTTP(w, req)
		} else {
			public.ServeHTTP(w, req)
		}
	})
	backends["tiles"] = tiles
	release := map[string]any{"release_id": c.Release, "index_release": "sha256:" + input.PreparedSHA, "source_id": input.Source.SourceID, "source_sha256": input.Source.SHA256, "prepared_sha256": input.PreparedSHA, "coverage_release_id": c.Release, "source_effective_at": nil, "production_admitted": false}
	search := backends["search"]
	search.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		w.Header().Set("Cache-Control", "no-store")
		if r.Method != "GET" {
			w.WriteHeader(405)
			return
		}
		if !strings.HasPrefix(r.URL.Path, "/features/") {
			w.WriteHeader(404)
			_ = json.NewEncoder(w).Encode(map[string]any{"error": map[string]string{"code": "FEATURE_NOT_FOUND"}})
			return
		}
		id := strings.TrimPrefix(r.URL.Path, "/features/")
		f, ok := features[id]
		if !ok {
			w.WriteHeader(404)
			_ = json.NewEncoder(w).Encode(map[string]any{"error": map[string]string{"code": "FEATURE_NOT_FOUND"}})
			return
		}
		_ = json.NewEncoder(w).Encode(map[string]any{"release": release, "features": []any{f}, "next_cursor": nil, "exhaustive": false, "interpretation": map[string]any{"confidence": "unassessed", "address_verified": false, "ambiguity": "not_resolved", "coverage_rule": "full_canonical_geometry"}})
	})
	backends["search"] = search
	// The startup document carries the graph capabilities; this fixture offers no travel mode.
	graph := backends["graph"]
	graph.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		_ = json.NewEncoder(w).Encode(map[string]any{"graph_release": "", "coverage_snapshot": "", "profile_gate": "", "production_admitted": false, "eta_model": "static_model", "live_traffic": false, "departure_time": false, "ferry_exclusion": false, "modes": []any{}})
	})
	backends["graph"] = graph
	if e = m.Warm(ctx, s.SHA256, backends); e != nil {
		t.Fatal(e)
	}
	h, e := m.Handler(c.Base)
	if e != nil {
		t.Fatal(e)
	}
	origin, e := url.Parse(c.Origin)
	if e != nil || origin.Host == "" {
		t.Fatal("fixture origin")
	}
	bootstrap, e := releasebootstrap.New(releasebootstrap.Config{Base: c.Base, Public: h})
	if e != nil {
		t.Fatal(e)
	}
	mux := http.NewServeMux()
	mux.Handle(c.Base+"bootstrap", bootstrap)
	mux.Handle("/", h)
	listener, e := net.Listen("tcp", c.Listen)
	if e != nil {
		t.Fatal(e)
	}
	server := &http.Server{Handler: mux, ReadHeaderTimeout: 3 * time.Second, ReadTimeout: 10 * time.Second, WriteTimeout: 15 * time.Second, IdleTimeout: 15 * time.Second}
	defer server.Close()
	ready, _ := json.Marshal(map[string]any{"release": s.SHA256, "tile_revision": public.Revision(), "source": release, "deleted_id": "osm:node:6", "features": features})
	if e = os.WriteFile(c.Ready, ready, 0600); e != nil {
		t.Fatal(e)
	}
	time.AfterFunc(10*time.Minute, func() { _ = server.Close() })
	if e = server.Serve(listener); e != nil && e != http.ErrServerClosed {
		t.Fatal(e)
	}
}

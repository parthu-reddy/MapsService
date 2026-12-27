package nationalrelease

import (
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"log/slog"
	"net/http"
	"os"
	"strings"
	"time"

	"mapsservice.local/maps/internal/countryrouting"
	"mapsservice.local/maps/internal/releasebootstrap"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/suggest"
)

// Base is the public path of the release API behind the gateway.
const Base = "/api/v1/release/"

var log = slog.New(slog.NewJSONHandler(os.Stderr, nil))

func sum(raw []byte) string { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }

func reply(w http.ResponseWriter, v any) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(v)
}
func issue(w http.ResponseWriter, status int, code string) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(map[string]any{"error": map[string]string{"code": code, "message": "The request could not be completed."}})
}

// registry is the one immutable set this process serves. Its readiness check is
// the same one-file identity check every backend probe runs.
type registry struct {
	snapshot releases.Snapshot
	check    func(context.Context) error
}

func (r registry) Current(ctx context.Context) (releases.Snapshot, error) {
	if e := r.check(ctx); e != nil {
		return releases.Snapshot{}, e
	}
	return r.snapshot, nil
}
func (r registry) Lookup(ctx context.Context, h string) (releases.Snapshot, error) {
	if h != r.snapshot.SHA256 {
		return releases.Snapshot{}, releasepool.ErrUnavailable
	}
	return r.Current(ctx)
}

type Host struct {
	http.Handler
	Release string
	close   func()
}

func (h *Host) Close() { h.close() }

type server struct {
	graph  *graphService
	postal *postalService
	search *searchService
	index  *suggest.Index
	hash   string
	config Config
}

func (s *server) close() {
	if s.graph != nil && s.graph.graph != nil {
		s.graph.graph.Close()
	}
	if s.postal != nil {
		s.postal.Close()
	}
	s.index.Close()
}

// status reports each service's own readiness for the edge's capabilities.
func (s *server) status(ctx context.Context) map[string]bool {
	ctx, cancel := context.WithTimeout(ctx, 3*time.Second)
	defer cancel()
	return map[string]bool{"graph": s.graph.graph.Check(ctx) == nil, "search": s.search.geocoder.Check(ctx) == nil && s.postal.Check(ctx) == nil, "postal": s.postal.Check(ctx) == nil}
}

func failureKind(e error) string {
	switch {
	case errors.Is(e, countryrouting.ErrInvalid):
		return "routing_files_invalid"
	case errors.Is(e, errEngine):
		return "search_engine_unavailable"
	case errors.Is(e, ErrInvalid):
		return "configuration_invalid"
	case errors.Is(e, context.DeadlineExceeded):
		return "startup_deadline"
	}
	return "dependency_unavailable"
}

// Start verifies every pinned file, waits for the routing engine's smoke route,
// and warms the whole set before it returns a handler. Failure closes everything.
func Start(parent context.Context, c Config) (host *Host, err error) {
	at, stage := time.Now(), "configuration"
	var entropy [8]byte
	_, _ = rand.Read(entropy[:])
	run := hex.EncodeToString(entropy[:])
	s := &server{config: c}
	defer func() {
		if err != nil {
			log.Error("national_startup_failed", "operation", "national_startup", "stage", stage, "run_id", run, "duration_seconds", time.Since(at).Seconds(), "error_kind", failureKind(err))
			s.close()
		}
	}()
	if !Valid(c) {
		return nil, ErrInvalid
	}
	ctx, cancel := context.WithTimeout(parent, 10*time.Minute)
	defer cancel()
	stage = "postal"
	if s.postal, err = openPostal(ctx, c.Postal); err != nil {
		return nil, err
	}
	stage = "routing"
	graph, err := countryrouting.Open(ctx, c.Routing)
	if err != nil {
		return nil, err
	}
	s.graph = &graphService{graph: graph}
	s.graph.coverage = uuidOf(graph.SourceSHA)
	// Routing and search are both derived from the one admitted OSM extract: the search manifest must name the graph's source.
	stage = "search"
	g, err := openGeocoder(ctx, c.Search, graph.SourceSHA)
	if err != nil {
		return nil, err
	}
	stage = "suggest"
	if s.index, err = openSuggest(ctx, c.Suggest, graph.SourceSHA); err != nil {
		return nil, err
	}
	s.search = &searchService{geocoder: g, postal: s.postal, gate: make(chan struct{}, 8), suggest: s.index, suggestGate: make(chan struct{}, suggestSlots), placesGate: make(chan struct{}, placesSlots)}
	ref := func(name, hash string) releases.Ref { return releases.Ref{Release: name, SHA256: hash} }
	components := map[string]releases.Ref{
		"coverage_source": ref("national-osm-source", graph.SourceSHA), "map_source": ref("national-osm-source", graph.SourceSHA),
		"search_source": ref("national-osm-source", graph.SourceSHA), "postal_source": ref("national-postal-source", s.postal.geometry.Manifest.SourceSHA),
		"coverage": ref("national-postal-boundaries", c.Postal.Geometry.IndexSHA), "postal": ref("national-postal-boundaries", c.Postal.Geometry.IndexSHA),
		"adjacency": ref("national-postal-adjacency", c.Postal.AdjacencySHA),
		"graph":     ref("national-graph", graph.GraphSHA), "profiles": ref("national-profiles", graph.ProfileSHA), "bindings": ref("national-graph", graph.GraphSHA),
		"controls": ref("national-access", graph.AccessSHA), "templates": ref("national-graph", graph.GraphSHA), "metadata": ref("national-graph", graph.GraphSHA),
		"search": ref("national-search", c.Search.ManifestSHA), "poi": ref("national-search", c.Search.ManifestSHA),
	}
	for _, k := range []string{"tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style"} {
		components[k] = ref("national-basemap", c.BasemapRelease)
	}
	manifest := releases.Manifest{Version: 1, Name: "india-national", Components: components, SkewEvidenceSHA256: skewEvidence(c)}
	canonical, _ := json.Marshal(manifest)
	s.hash = sum(canonical)
	check := s.postal.Check
	manager, err := releasepool.New(registry{releases.Snapshot{Manifest: &manifest, SHA256: s.hash, Revision: 1, Synthetic: false}, check}, 24*time.Hour, 20*time.Second)
	if err != nil {
		return nil, err
	}
	backends := map[string]releasepool.Backend{}
	for service, kinds := range map[string][]string{"graph": {"graph", "profiles", "bindings", "controls"}, "tiles": {"tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"}, "search": {"search", "poi"}, "postal": {"coverage", "postal", "adjacency"}} {
		refs := map[string]releases.Ref{}
		for _, k := range kinds {
			refs[k] = components[k]
		}
		b := releasepool.Backend{Components: refs, Probe: check}
		switch service {
		case "graph":
			b.Probe, b.Handler = graph.Check, s.graph
		case "search":
			b.Probe = func(ctx context.Context) error {
				if e := g.Check(ctx); e != nil {
					return e
				}
				return check(ctx)
			}
			b.Handler = s.search
		case "postal":
			b.Handler = s.postal
		case "tiles":
			// The browser renders the basemap from the public map services (maps-public, maps-assets) by the asset
			// release this set names; the set carries that identity but serves no tile itself.
			b.Probe = func(ctx context.Context) error { return ctx.Err() }
			b.Handler = http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { issue(w, 404, "FEATURE_UNAVAILABLE") })
		}
		backends[service] = b
	}
	stage = "warm"
	if err = manager.Warm(ctx, s.hash, backends); err != nil {
		return nil, err
	}
	public, err := manager.Handler(Base)
	if err != nil {
		return nil, err
	}
	mux := http.NewServeMux()
	mux.Handle(Base+"v1/", public)
	startup, err := bootstrapConfig(c, public, graph.SourceSHA, s.postal.geometry.Manifest.SourceSHA, s.index)
	if err != nil {
		return nil, err
	}
	bootstrap, err := releasebootstrap.New(startup)
	if err != nil {
		return nil, err
	}
	mux.Handle(Base+"bootstrap", bootstrap)
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		w.WriteHeader(204)
	})
	// Internal only (the gateway admits nothing outside /api/v1/release/): per-service readiness for the edge.
	mux.HandleFunc("/status", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" {
			issue(w, 405, "METHOD_NOT_ALLOWED")
			return
		}
		reply(w, map[string]any{"release": s.hash, "services": s.status(r.Context())})
	})
	mux.HandleFunc("/readyz", func(w http.ResponseWriter, r *http.Request) {
		for _, ok := range s.status(r.Context()) {
			if !ok {
				issue(w, 503, "RELEASE_UNAVAILABLE")
				return
			}
		}
		w.Header().Set("Cache-Control", "no-store")
		w.WriteHeader(204)
	})
	handler := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		started := time.Now()
		var id [16]byte
		_, _ = rand.Read(id[:])
		request := hex.EncodeToString(id[:])
		w.Header().Set("X-Request-ID", request)
		w.Header().Set("X-Content-Type-Options", "nosniff")
		rw := &observed{ResponseWriter: w, status: 200}
		mux.ServeHTTP(rw, r)
		if rw.status >= 400 {
			log.Warn("national_request_failed", "operation", "national_release", "stage", operation(r.URL.Path), "request_id", request,
				"duration_seconds", time.Since(started).Seconds(), "error_kind", rw.cause(), "status", rw.status)
		}
	})
	log.Info("national_startup_ready", "operation", "national_startup", "stage", "ready", "run_id", run, "release", s.hash, "duration_seconds", time.Since(at).Seconds())
	return &Host{Handler: handler, Release: s.hash, close: s.close}, nil
}

// skewEvidence covers what the components do not name: the notices and, when configured, the type-ahead index.
func skewEvidence(c Config) string {
	text := c.OSMNotice + "\n" + c.PostalNotice
	if c.Suggest != nil {
		text += "\n" + c.Suggest.ManifestSHA + "\n" + c.OvertureNotice
	}
	return sum([]byte(text))
}

// bootstrapConfig is what this set's startup document says beyond the context.
func bootstrapConfig(c Config, public http.Handler, osmSHA, postalSHA string, index *suggest.Index) (releasebootstrap.Config, error) {
	assets, err := releasebootstrap.HTTPAssets(c.AssetsURL, c.BasemapRelease)
	if err != nil {
		return releasebootstrap.Config{}, err
	}
	notices := []releasebootstrap.Notice{
		{Services: []string{"graph", "search"}, Text: c.OSMNotice, SourceSHA256: osmSHA},
		{Services: []string{"postal"}, Text: c.PostalNotice, SourceSHA256: postalSHA}}
	if index != nil {
		notices = append(notices, releasebootstrap.Notice{Services: []string{"search"}, Text: c.OvertureNotice, SourceSHA256: index.Manifest().Overture})
	}
	return releasebootstrap.Config{Base: Base, Public: public, Assets: assets, Suggest: index != nil,
		SearchOptions: &releasebootstrap.SearchOptions{Version: 1, Scope: "country_development", SearchKind: "osm_addresses_places_and_pois", PostalDirectory: "unavailable",
			PostalBoundaries: "selected_original_source_development", PostalPointLookup: "country", PostalNeighbors: AdjacencyAlgorithm},
		Notices: notices}, nil
}

type observed struct {
	http.ResponseWriter
	status int
	code   string
}

func (w *observed) WriteHeader(code int) { w.status = code; w.ResponseWriter.WriteHeader(code) }
func (w *observed) Write(p []byte) (int, error) {
	if w.status >= 400 && w.code == "" && len(p) <= 4096 {
		var v struct {
			Code  string `json:"code"`
			Error struct {
				Code string `json:"code"`
			} `json:"error"`
		}
		if json.Unmarshal(p, &v) == nil {
			w.code = v.Error.Code
			if w.code == "" {
				w.code = v.Code
			}
			// Only fixed upper-case codes are logged, never request text.
			if strings.Trim(w.code, "ABCDEFGHIJKLMNOPQRSTUVWXYZ_") != "" || len(w.code) > 64 {
				w.code = ""
			}
		}
	}
	return w.ResponseWriter.Write(p)
}
func (w *observed) cause() string {
	if w.code != "" {
		return w.code
	}
	if w.status == 429 {
		return "capacity_busy"
	}
	if w.status >= 500 {
		return "dependency_unavailable"
	}
	return "request_rejected"
}
func operation(p string) string {
	for _, k := range []string{"graph", "search", "postal", "tiles"} {
		if strings.Contains(p, "/"+k+"/") {
			return k
		}
	}
	return "context_or_document"
}

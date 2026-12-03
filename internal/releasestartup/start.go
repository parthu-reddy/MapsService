package releasestartup

import (
	"context"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"sort"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/countrymap"
	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/nationalrelease"
	"mapsservice.local/maps/internal/regionalmap"
	"mapsservice.local/maps/internal/releasegraph"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releasepostal"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/releasesearch"
	"mapsservice.local/maps/internal/releasetiles"
	"mapsservice.local/maps/internal/routing"
	"mapsservice.local/maps/internal/routinggraph"
	"mapsservice.local/maps/internal/searchindex"
)

var log = slog.New(slog.NewJSONHandler(os.Stderr, nil))

// Host owns all serving resources. Close is idempotent; callers first drain HTTP.
type Host struct {
	http.Handler
	close    func()
	drain    func(context.Context) error
	mu       sync.Mutex
	stopping atomic.Bool
	closed   sync.Once
}

func (h *Host) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	if h.stopping.Load() {
		started := time.Now()
		var entropy [16]byte
		_, _ = rand.Read(entropy[:])
		id := hex.EncodeToString(entropy[:])
		w.Header().Set("X-Request-ID", id)
		log.Warn("public_request_refused", "operation", "public_shutdown", "stage", "request_fenced", "request_id", id, "duration_seconds", time.Since(started).Seconds(), "error_kind", "host_stopping")
		w.Header().Set("Cache-Control", "no-store")
		http.Error(w, "Public release unavailable", http.StatusServiceUnavailable)
		return
	}
	h.Handler.ServeHTTP(w, r)
}

// Shutdown requires the caller to drain HTTP first. A failed child stop keeps
// the host fenced and retains cleanup handles for an explicit retry.
func (h *Host) Shutdown(ctx context.Context) error {
	started := time.Now()
	h.stopping.Store(true)
	h.mu.Lock()
	defer h.mu.Unlock()
	if h.drain != nil {
		if err := h.drain(ctx); err != nil {
			var entropy [16]byte
			_, _ = rand.Read(entropy[:])
			log.Error("public_shutdown_failed", "operation", "public_shutdown", "stage", "native_drain", "run_id", hex.EncodeToString(entropy[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", "native_drain_unavailable")
			return err
		}
	}
	h.closed.Do(h.close)
	return nil
}

func (h *Host) Close() error {
	ctx, cancel := context.WithTimeout(context.Background(), 40*time.Second)
	defer cancel()
	return h.Shutdown(ctx)
}

// Start verifies the durable active set and warms every actual backend before
// returning a handler. Failure closes all resources and never changes publication.
func Start(parent context.Context, c Config) (host *Host, err error) {
	if c.Mode == "production" {
		if c.validate() != nil {
			return nil, ErrConfiguration
		}
		h, e := nationalrelease.Start(parent, *c.National)
		if e != nil {
			return nil, e
		}
		return &Host{Handler: h, close: h.Close}, nil
	}
	if c.Mode == "regional_development" {
		if c.validate() != nil {
			return nil, ErrConfiguration
		}
		h, e := regionalmap.Start(parent, *c.Regional, c.WebDirectory, c.PublicURL)
		if e != nil {
			return nil, e
		}
		if c.Country == nil {
			return &Host{Handler: h, close: h.Close}, nil
		}
		started := time.Now()
		ctx, cancel := context.WithTimeout(parent, 90*time.Second)
		p, e := countrymap.Open(ctx, *c.Country, log)
		cancel()
		if e != nil {
			h.Close()
			log.Error("country_workspace_startup_failed", "operation", "country_workspace_startup", "stage", "country_archive_and_index", "run_id", c.Country.QASHA256, "elapsed_seconds", time.Since(started).Seconds(), "error_kind", "COUNTRY_MAP_UNAVAILABLE")
			return nil, e
		}
		u, _ := url.Parse(c.PublicURL)
		options := u.Path + "api/v1/release/map-options.json"
		handler := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.URL.Path == options {
				at := time.Now()
				var entropy [16]byte
				_, _ = rand.Read(entropy[:])
				requestID := hex.EncodeToString(entropy[:])
				w.Header().Set("X-Request-ID", requestID)
				w.Header().Set("Cache-Control", "no-store")
				w.Header().Set("X-Content-Type-Options", "nosniff")
				if r.Host != u.Host || r.Method != "GET" || r.URL.RawQuery != "" || r.URL.ForceQuery || r.URL.RawPath != "" {
					log.Warn("country_workspace_request_failed", "operation", "country_map_options", "stage", "validation", "request_id", requestID, "elapsed_seconds", time.Since(at).Seconds(), "error_kind", "MALFORMED_REQUEST")
					http.Error(w, "Invalid public map request", 400)
					return
				}
				w.Header().Set("Content-Type", "application/json")
				_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "country_url": c.Country.PublicURL + "preview.json"})
				return
			}
			if p.Handles(r.URL.Path) {
				p.ServeHTTP(w, r)
				return
			}
			h.ServeHTTP(w, r)
		})
		var once sync.Once
		return &Host{Handler: handler, close: func() { once.Do(func() { p.Close(); h.Close() }) }}, nil
	}
	started := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	run := hex.EncodeToString(entropy[:])
	stage := "configuration"
	ctx, cancel := context.WithTimeout(parent, 90*time.Second)
	defer cancel()
	cleanups := []func(){}
	managed := []*managedGraph{}
	drainAll := func(ctx context.Context) error {
		stops := make([]func(context.Context) error, 0, len(managed))
		for _, child := range managed {
			stops = append(stops, child.stop)
		}
		return drainManaged(ctx, stops)
	}
	var once sync.Once
	closeAll := func() {
		once.Do(func() {
			for i := len(cleanups) - 1; i >= 0; i-- {
				cleanups[i]()
			}
		})
	}
	defer func() {
		if err != nil {
			cleanup, done := context.WithTimeout(context.Background(), 40*time.Second)
			if e := drainAll(cleanup); e != nil {
				err = errors.Join(err, e)
				// Preserve the initial refusal; Stop has killed only its child.
				// Confirm reap before releasing the remaining resources.
				if e = drainAll(cleanup); e == nil {
					closeAll()
				}
			} else {
				closeAll()
			}
			done()
			cause := "dependency_unavailable"
			if stage == "configuration" || errors.Is(err, ErrConfiguration) {
				cause = "configuration_invalid"
			}
			if errors.Is(err, database.ErrSchemaCompatibility) {
				cause = "schema_unsupported"
			}
			if ctx.Err() != nil {
				cause = "context_unavailable"
			}
			log.Error("public_startup_failed", "operation", "public_startup", "stage", stage, "run_id", run, "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
			err = releasepool.ErrUnavailable
		}
	}()
	if c.validate() != nil {
		return nil, ErrConfiguration
	}
	stage = "database_configuration"
	dsn, err := ReadFile(c.DatabaseFile, 16<<10)
	if err != nil {
		return nil, err
	}
	pc, err := pgxpool.ParseConfig(strings.TrimSpace(string(dsn)))
	if err != nil {
		return nil, ErrConfiguration
	}
	pc.MaxConns = c.databaseConnections()
	pc.MinConns = pc.MaxConns
	pc.ConnConfig.ConnectTimeout = 3 * time.Second
	database.ProtectPool(pc)
	db, err := pgxpool.NewWithConfig(ctx, pc)
	if err != nil {
		return nil, err
	}
	cleanups = append(cleanups, db.Close)
	stage = "database_pool"
	// Readiness includes the entire existing connection budget. Acquire all at
	// once so every connection completes its own schema fence; release before
	// any subsequent database call to preserve single-pool composition.
	if err = func() error {
		held := make([]*pgxpool.Conn, 0, pc.MaxConns)
		defer func() {
			for _, connection := range held {
				connection.Release()
			}
		}()
		for i := int32(0); i < pc.MaxConns; i++ {
			connection, e := db.Acquire(ctx)
			if e != nil {
				if errors.Is(e, database.ErrSchemaCompatibility) {
					stage = "schema_compatibility"
					return e
				}
				return releasepool.ErrUnavailable
			}
			held = append(held, connection)
			if connection.Ping(ctx) != nil {
				return releasepool.ErrUnavailable
			}
		}
		return nil
	}(); err != nil {
		return nil, err
	}
	stage = "schema_compatibility"
	if _, err = database.CheckSchema(ctx, db); err != nil {
		return nil, err
	}
	stage = "publication"
	registry := releases.Store{DB: db, Engineering: true}
	snapshot, err := registry.Current(ctx)
	if err != nil || snapshot.Manifest == nil || !snapshot.Synthetic {
		return nil, releasepool.ErrUnavailable
	}
	open := func(path string) (*os.Root, error) {
		r, e := os.OpenRoot(path)
		if e == nil {
			cleanups = append(cleanups, func() { _ = r.Close() })
		}
		return r, e
	}
	buildBackends := func(c Config, snapshot releases.Snapshot) (map[string]releasepool.Backend, error) {
		var managedBackend *managedGraph
		manifest := *snapshot.Manifest
		stage = "descriptors"
		descriptors := map[string][]byte{}
		decoded := map[string]releases.Artifact{}
		for kind, ref := range manifest.Components {
			raw, e := ReadFile(c.DescriptorsDirectory+"/"+kind+".json", releases.MaxManifestBytes)
			if e != nil {
				return nil, e
			}
			sum := sha256.Sum256(raw)
			if hex.EncodeToString(sum[:]) != ref.SHA256 {
				return nil, ErrConfiguration
			}
			artifact, e := releases.DecodeArtifact(raw)
			if e != nil {
				return nil, e
			}
			descriptors[kind] = raw
			decoded[kind] = artifact
		}
		if releases.Compatible(manifest, decoded) != nil {
			return nil, ErrConfiguration
		}
		if c.ManagedGraph != nil {
			stage = "managed_graph"
			m, e := startManagedGraph(ctx, c, snapshot.SHA256)
			if m != nil {
				managed = append(managed, m)
				managedBackend = m
			}
			if e != nil {
				return nil, e
			}
		}
		selectDescriptors := func(kinds ...string) map[string][]byte {
			out := map[string][]byte{}
			for _, kind := range kinds {
				out[kind] = descriptors[kind]
			}
			return out
		}
		stage = "graph"
		graphRoot, err := open(c.GraphDirectory)
		if err != nil {
			return nil, err
		}
		pool, err := routinggraph.New(ctx, graphRoot, c.GraphEngineURL)
		if err != nil {
			return nil, err
		}
		cleanups = append(cleanups, pool.Close)
		lease, err := pool.Pin("")
		if err != nil {
			return nil, err
		}
		if _, err = lease.Check(ctx); err != nil {
			return nil, err
		}
		corpus, err := ReadFile(c.ProfileCorpusFile, 1<<20)
		if err != nil {
			return nil, err
		}
		gate, _, err := lease.ValidateProfileCorpus(ctx, corpus)
		if err != nil {
			return nil, err
		}
		coverage, err := routing.NewCandidateCoverage(ctx, db, c.CoverageRelease, lease.GraphRelease)
		if err != nil {
			return nil, err
		}
		candidate := routing.DirectionsCandidateHandler(pool, coverage, gate)
		var controlCompiler *routing.ControlCompiler
		graphContext := releasegraph.Context{GraphRelease: lease.GraphRelease, ProfileRelease: lease.ProfileRelease, ProfileGate: gate.Release()}
		if c.Controls != nil {
			stage = "routing_controls"
			configured, e := openControls(ctx, *c.Controls, graphRoot, lease.GraphRelease)
			if e != nil {
				return nil, e
			}
			cleanups = append(cleanups, configured.close)
			candidate = routing.DirectionsWithControls(pool, coverage, gate, configured.compiler)
			controlCompiler = &configured.compiler
			graphContext.ControlCatalogue = configured.compiler.Binding.CatalogSHA256
			graphContext.ControlCompiler = configured.compiler.Binding.CompilerSHA256
		}
		var analyses http.Handler
		if c.Analysis != nil {
			stage = "analysis_workers"
			workers := routing.AnalysisWorkers{Ordinary: pool}
			for _, worker := range []struct {
				url  string
				pool **routinggraph.Pool
			}{{c.Analysis.MatrixURL, &workers.Matrix}, {c.Analysis.IsochroneURL, &workers.Isochrone}, {c.Analysis.MatchURL, &workers.Match}, {c.Analysis.OptimiseURL, &workers.Optimise}} {
				p, e := routinggraph.New(ctx, graphRoot, worker.url)
				if e != nil {
					return nil, e
				}
				cleanups = append(cleanups, p.Close)
				*worker.pool = p
			}
			// DEM admission is a separate source gate. An absent DEM remains explicit.
			analyses, err = routing.AnalysisCandidateHandler(workers, coverage, gate, nil)
			if controlCompiler != nil {
				analyses, err = routing.AnalysisWithControls(workers, coverage, gate, nil, *controlCompiler)
			}
			if err != nil {
				return nil, err
			}
		}
		// The owning handler derives the exact coverage snapshot; this is an internal
		// constructor probe, never a caller-supplied route or alternate implementation.
		reply := httptest.NewRecorder()
		candidate.ServeHTTP(reply, httptest.NewRequest(http.MethodGet, "/api/v1/routes/capabilities", nil).WithContext(ctx))
		var capabilities struct {
			CoverageSnapshot string `json:"coverage_snapshot"`
		}
		if reply.Code != http.StatusOK || json.Unmarshal(reply.Body.Bytes(), &capabilities) != nil {
			return nil, releasepool.ErrUnavailable
		}
		graphContext.CoverageSnapshot = capabilities.CoverageSnapshot
		probe := lease.Check
		if managedBackend != nil {
			probe = managedBackend.guardProbe(probe)
		}
		graph, err := releasegraph.New(ctx, releasegraph.Config{Manifest: manifest, Descriptors: selectDescriptors("graph", "profiles", "bindings", "controls"), Context: graphContext, Handler: candidate, Analysis: analyses, Probe: probe})
		if err != nil {
			return nil, err
		}
		cleanups = append(cleanups, graph.Backend().Close)
		stage = "tiles"
		tiles, err := releasetiles.New(ctx, releasetiles.Config{Manifest: manifest, Descriptors: selectDescriptors("tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"), MapDirectory: c.MapDirectory, AssetsDirectory: c.AssetsDirectory, MartinURL: c.MartinURL, PublicURL: c.PublicURL + "api/v1/release/"})
		if err != nil {
			return nil, err
		}
		cleanups = append(cleanups, tiles.Backend().Close)
		stage = "postal"
		postalStore, err := postal.New(db, c.PostalRelease, true)
		if err != nil {
			return nil, err
		}
		// Reuse the configured private root key across restarts, with a distinct
		// postal purpose so discovery cursors cannot cross protocol boundaries.
		postalKey, err := ReadFile(c.CursorKeyFile, 32)
		if err != nil || len(postalKey) != 32 {
			clear(postalKey)
			return nil, ErrConfiguration
		}
		derive := hmac.New(sha256.New, postalKey)
		_, _ = derive.Write([]byte("maps-public-postal-cursor-v1"))
		clear(postalKey)
		signingKey := derive.Sum(nil)
		postalStore, err = postalStore.WithCache(nil, signingKey)
		clear(signingKey)
		if err != nil {
			return nil, err
		}
		postalAdapter, err := releasepostal.New(ctx, releasepostal.Config{Manifest: manifest, Descriptors: selectDescriptors("coverage", "postal", "adjacency"), Store: postalStore})
		if err != nil {
			return nil, err
		}
		cleanups = append(cleanups, postalAdapter.Backend().Close)
		stage = "search"
		searchRoot, err := open(c.SearchDirectory)
		if err != nil {
			return nil, err
		}
		index, err := searchindex.Verify(ctx, searchRoot)
		if err != nil {
			return nil, err
		}
		key, err := ReadFile(c.CursorKeyFile, 32)
		if err != nil || len(key) != 32 {
			return nil, ErrConfiguration
		}
		store, err := discovery.New(db, c.DiscoveryRelease, index.Release, key)
		clear(key)
		if err != nil {
			return nil, err
		}
		search, err := releasesearch.New(ctx, releasesearch.Config{Manifest: manifest, Descriptors: selectDescriptors("search", "poi"), Store: store, Native: discovery.Native{Root: searchRoot, Expected: index.Release}, Postal: postalStore, PostalDescriptors: selectDescriptors("coverage", "postal", "adjacency")})
		if err != nil {
			return nil, err
		}
		cleanups = append(cleanups, search.Backend().Close)
		graphBackend := graph.Backend()
		if managedBackend != nil {
			graphBackend.Drain = managedBackend.stop
		}
		tileBackend, searchBackend := tiles.Backend(), search.Backend()
		tileBackend.SourceTime = decoded["map_source"].SourceTime
		searchBackend.SourceTime = decoded["search_source"].SourceTime
		return map[string]releasepool.Backend{"graph": graphBackend, "tiles": tileBackend, "search": searchBackend, "postal": postalAdapter.Backend()}, nil
	}
	activeConfig := c
	if configured, ok := c.Retained[snapshot.SHA256]; ok {
		activeConfig = configured
	}
	backends, err := buildBackends(activeConfig, snapshot)
	if err != nil {
		return nil, err
	}
	u, _ := url.Parse(c.PublicURL)
	base := u.Path + "api/v1/release/"
	stage = "warm"
	manager, err := releasepool.New(registry, 10*time.Minute, 20*time.Second)
	if err != nil {
		return nil, err
	}
	if err = manager.Warm(ctx, snapshot.SHA256, backends); err != nil {
		return nil, err
	}
	// Every retained bundle is trusted configuration, independently reconstructed
	// and checked against its own durable manifest. Prepared candidates can warm
	// before an explicit switch, but only the durable journal permits serving.
	// Missing/outage bytes never fall back to the current bundle; listing a
	// bundle cannot revive an expired or superseded publication generation.
	stage = "retention"
	bundles := make(map[string]Config, len(c.Retained)+1)
	for hash, previous := range c.Retained {
		bundles[hash] = previous
	}
	// A v2 primary has an explicit durable identity. Retain it after a switch,
	// even when it is no longer the active bundle chosen from Retained.
	if c.ManagedGraph != nil && c.ManagedGraph.Version == 2 {
		primary := c
		primary.Retained = nil
		bundles[c.ManagedGraph.ReleaseSetSHA256] = primary
	}
	hashes := make([]string, 0, len(bundles))
	for hash := range bundles {
		hashes = append(hashes, hash)
	}
	sort.Strings(hashes)
	for _, hash := range hashes {
		if hash == snapshot.SHA256 {
			continue
		}
		retained, e := registry.Lookup(ctx, hash)
		if errors.Is(e, releases.ErrNativeRetired) {
			continue
		}
		if e != nil {
			return nil, e
		}
		previous, e := buildBackends(bundles[hash], retained)
		if e != nil {
			return nil, e
		}
		stage = "retention"
		if e = manager.Warm(ctx, hash, previous); e != nil {
			return nil, e
		}
	}
	public, err := manager.Handler(base)
	if err != nil {
		return nil, err
	}
	// Final live readiness/admission/publication fence. A switch during startup
	// cannot silently select another release or expose a partly warmed set.
	stage = "activation"
	current, err := registry.Current(ctx)
	if err != nil || current.SHA256 != snapshot.SHA256 || current.Revision != snapshot.Revision {
		return nil, releasepool.ErrUnavailable
	}
	ready := func(ctx context.Context) *httptest.ResponseRecorder {
		w := httptest.NewRecorder()
		request, _ := http.NewRequestWithContext(ctx, http.MethodGet, "http://localhost"+base+"v1/context", nil)
		public.ServeHTTP(w, request)
		return w
	}
	if ready(ctx).Code != http.StatusOK {
		return nil, releasepool.ErrUnavailable
	}
	stage = "web"
	web, err := open(c.WebDirectory)
	if err != nil {
		return nil, err
	}
	if index, e := web.Stat("index.html"); e != nil || !index.Mode().IsRegular() {
		return nil, ErrConfiguration
	}
	mux := http.NewServeMux()
	mux.Handle(base+"v1/", public)
	mux.HandleFunc(base+"bootstrap", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("Content-Type", "application/json")
		if r.Method != "GET" || r.URL.RawQuery != "" {
			w.WriteHeader(400)
			return
		}
		_ = json.NewEncoder(w).Encode(map[string]any{"version": 1, "base": base})
	})
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		if r.Method != "GET" || r.URL.RawQuery != "" {
			w.WriteHeader(400)
			return
		}
		w.WriteHeader(204)
	})
	mux.HandleFunc("/readyz", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		if r.Method != "GET" || r.URL.RawQuery != "" {
			w.WriteHeader(400)
			return
		}
		check := ready(r.Context())
		w.Header().Set("X-Request-ID", check.Header().Get("X-Request-ID"))
		if check.Code != http.StatusOK {
			w.WriteHeader(503)
			return
		}
		w.WriteHeader(204)
	})
	files := http.FileServer(http.FS(web.FS()))
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("Cache-Control", "no-store")
		if r.Method != "GET" && r.Method != "HEAD" {
			w.WriteHeader(405)
			return
		}
		if r.URL.RawPath != "" || !strings.HasPrefix(r.URL.Path, u.Path) {
			http.NotFound(w, r)
			return
		}
		name := strings.TrimPrefix(r.URL.Path, u.Path)
		if name != "" && (!strings.HasPrefix(name, "assets/") || strings.Contains(name, "..") || strings.HasSuffix(name, "/")) {
			http.NotFound(w, r)
			return
		}
		cloned := r.Clone(r.Context())
		v := *r.URL
		v.Path = "/" + name
		cloned.URL = &v
		files.ServeHTTP(w, cloned)
	})
	if ctx.Err() != nil {
		return nil, releasepool.ErrUnavailable
	}
	log.Info("public_startup_ready", "operation", "public_startup", "stage", "ready", "run_id", run, "duration_seconds", time.Since(started).Seconds(), "mode", "engineering", "database_pool_connections", db.Stat().TotalConns(), "database_pool_minimum", pc.MinConns, "database_pool_maximum", pc.MaxConns)
	return &Host{Handler: mux, close: closeAll, drain: drainAll}, nil
}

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
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/postal"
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
	close func()
}

func (h *Host) Close() { h.close() }

// Start verifies the durable active set and warms every actual backend before
// returning a handler. Failure closes all resources and never changes publication.
func Start(parent context.Context, c Config) (host *Host, err error) {
	if c.Mode == "regional_development" {
		if c.validate() != nil {
			return nil, ErrConfiguration
		}
		h, e := regionalmap.Start(parent, *c.Regional, c.WebDirectory, c.PublicURL)
		if e != nil {
			return nil, e
		}
		return &Host{Handler: h, close: h.Close}, nil
	}
	started := time.Now()
	var entropy [16]byte
	_, _ = rand.Read(entropy[:])
	run := hex.EncodeToString(entropy[:])
	stage := "configuration"
	ctx, cancel := context.WithTimeout(parent, 90*time.Second)
	defer cancel()
	cleanups := []func(){}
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
			closeAll()
			cause := "dependency_unavailable"
			if stage == "configuration" || errors.Is(err, ErrConfiguration) {
				cause = "configuration_invalid"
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
	pc.MaxConns = 4
	pc.MinConns = 0
	pc.ConnConfig.ConnectTimeout = 3 * time.Second
	db, err := pgxpool.NewWithConfig(ctx, pc)
	if err != nil {
		return nil, err
	}
	cleanups = append(cleanups, db.Close)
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
		graph, err := releasegraph.New(ctx, releasegraph.Config{Manifest: manifest, Descriptors: selectDescriptors("graph", "profiles", "bindings", "controls"), Context: graphContext, Handler: candidate, Analysis: analyses, Probe: lease.Check})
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
		return map[string]releasepool.Backend{"graph": graph.Backend(), "tiles": tiles.Backend(), "search": search.Backend(), "postal": postalAdapter.Backend()}, nil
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
	hashes := make([]string, 0, len(c.Retained))
	for hash := range c.Retained {
		hashes = append(hashes, hash)
	}
	sort.Strings(hashes)
	for _, hash := range hashes {
		if hash == snapshot.SHA256 {
			continue
		}
		retained, e := registry.Lookup(ctx, hash)
		if e != nil {
			return nil, e
		}
		previous, e := buildBackends(c.Retained[hash], retained)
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
	log.Info("public_startup_ready", "operation", "public_startup", "stage", "ready", "run_id", run, "duration_seconds", time.Since(started).Seconds(), "mode", "engineering")
	return &Host{Handler: mux, close: closeAll}, nil
}

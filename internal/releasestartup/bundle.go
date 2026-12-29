package releasestartup

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"

	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/postal"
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

// bundle is one release under construction: its configuration, its manifest and the descriptors that match it.
type bundle struct {
	*startup
	config      Config
	manifest    releases.Manifest
	descriptors map[string][]byte
	artifacts   map[string]releases.Artifact
	managed     *managedGraph
}

// backends builds the four serving parts of one release. Each stays open until the host closes.
func (s *startup) backends(c Config, snapshot releases.Snapshot) (map[string]releasepool.Backend, error) {
	b := &bundle{startup: s, config: c, manifest: *snapshot.Manifest, descriptors: map[string][]byte{}, artifacts: map[string]releases.Artifact{}}
	if err := b.describe(); err != nil {
		return nil, err
	}
	if c.ManagedGraph != nil {
		s.stage = "managed_graph"
		m, err := startManagedGraph(s.ctx, c, snapshot.SHA256)
		if m != nil {
			s.managed = append(s.managed, m)
			b.managed = m
		}
		if err != nil {
			return nil, err
		}
	}
	graph, err := b.graph()
	if err != nil {
		return nil, err
	}
	tiles, err := b.tiles()
	if err != nil {
		return nil, err
	}
	places, postalBackend, err := b.postal()
	if err != nil {
		return nil, err
	}
	search, err := b.search(places)
	if err != nil {
		return nil, err
	}
	return map[string]releasepool.Backend{"graph": graph, "tiles": tiles, "search": search, "postal": postalBackend}, nil
}

// describe reads the descriptor of every component and refuses one that the manifest does not name.
func (b *bundle) describe() error {
	b.stage = "descriptors"
	for kind, ref := range b.manifest.Components {
		raw, err := ReadFile(b.config.DescriptorsDirectory+"/"+kind+".json", releases.MaxManifestBytes)
		if err != nil {
			return err
		}
		sum := sha256.Sum256(raw)
		if hex.EncodeToString(sum[:]) != ref.SHA256 {
			return ErrConfiguration
		}
		artifact, err := releases.DecodeArtifact(raw)
		if err != nil {
			return err
		}
		b.descriptors[kind] = raw
		b.artifacts[kind] = artifact
	}
	if releases.Compatible(b.manifest, b.artifacts) != nil {
		return ErrConfiguration
	}
	return nil
}

func (b *bundle) only(kinds ...string) map[string][]byte {
	out := map[string][]byte{}
	for _, kind := range kinds {
		out[kind] = b.descriptors[kind]
	}
	return out
}

// routes are the parts that every routing handler of a release shares.
type routes struct {
	root     *os.Root
	pool     *routinggraph.Pool
	lease    routinggraph.Lease
	gate     *routinggraph.ProfileGate
	coverage *routing.Coverage
	compiler *routing.ControlCompiler
}

func (b *bundle) graph() (releasepool.Backend, error) {
	var none releasepool.Backend
	b.stage = "graph"
	r, err := b.openRoutes()
	if err != nil {
		return none, err
	}
	directions := routing.DirectionsCandidateHandler(r.pool, r.coverage, r.gate)
	identity := releasegraph.Context{GraphRelease: r.lease.GraphRelease, ProfileRelease: r.lease.ProfileRelease, ProfileGate: r.gate.Release()}
	if b.config.Controls != nil {
		b.stage = "routing_controls"
		configured, err := openControls(b.ctx, *b.config.Controls, r.root, r.lease.GraphRelease)
		if err != nil {
			return none, err
		}
		b.onClose(configured.close)
		r.compiler = &configured.compiler
		directions = routing.DirectionsWithControls(r.pool, r.coverage, r.gate, configured.compiler)
		identity.ControlCatalogue = configured.compiler.Binding.CatalogSHA256
		identity.ControlCompiler = configured.compiler.Binding.CompilerSHA256
	}
	analyses, err := b.analyses(r)
	if err != nil {
		return none, err
	}
	if identity.CoverageSnapshot, err = b.coverageSnapshot(directions); err != nil {
		return none, err
	}
	probe := r.lease.Check
	if b.managed != nil {
		probe = b.managed.guardProbe(probe)
	}
	graph, err := releasegraph.New(b.ctx, releasegraph.Config{Manifest: b.manifest, Descriptors: b.only("graph", "profiles", "bindings", "controls"), Context: identity, Handler: directions, Analysis: analyses, Probe: probe})
	if err != nil {
		return none, err
	}
	b.onClose(graph.Backend().Close)
	backend := graph.Backend()
	if b.managed != nil {
		backend.Drain = b.managed.stop
	}
	return backend, nil
}

func (b *bundle) openRoutes() (r routes, err error) {
	if r.root, err = b.openRoot(b.config.GraphDirectory); err != nil {
		return r, err
	}
	if r.pool, err = routinggraph.New(b.ctx, r.root, b.config.GraphEngineURL); err != nil {
		return r, err
	}
	b.onClose(r.pool.Close)
	if r.lease, err = r.pool.Pin(""); err != nil {
		return r, err
	}
	if _, err = r.lease.Check(b.ctx); err != nil {
		return r, err
	}
	corpus, err := ReadFile(b.config.ProfileCorpusFile, 1<<20)
	if err != nil {
		return r, err
	}
	if r.gate, _, err = r.lease.ValidateProfileCorpus(b.ctx, corpus); err != nil {
		return r, err
	}
	r.coverage, err = routing.NewCandidateCoverage(b.ctx, b.db, b.config.CoverageRelease, r.lease.GraphRelease)
	return r, err
}

// analyses opens one engine pool for each analysis; nil when none are configured.
func (b *bundle) analyses(r routes) (http.Handler, error) {
	c := b.config.Analysis
	if c == nil {
		return nil, nil
	}
	b.stage = "analysis_workers"
	workers := routing.AnalysisWorkers{Ordinary: r.pool}
	for _, worker := range []struct {
		url  string
		pool **routinggraph.Pool
	}{{c.MatrixURL, &workers.Matrix}, {c.IsochroneURL, &workers.Isochrone}, {c.MatchURL, &workers.Match}, {c.OptimiseURL, &workers.Optimise}} {
		p, err := routinggraph.New(b.ctx, r.root, worker.url)
		if err != nil {
			return nil, err
		}
		b.onClose(p.Close)
		*worker.pool = p
	}
	// DEM admission is a separate source gate. An absent DEM remains explicit.
	if r.compiler != nil {
		return routing.AnalysisWithControls(workers, r.coverage, r.gate, nil, *r.compiler)
	}
	return routing.AnalysisCandidateHandler(workers, r.coverage, r.gate, nil)
}

// The owning handler derives the exact coverage snapshot; this is an internal
// constructor probe, never a caller-supplied route or alternate implementation.
func (b *bundle) coverageSnapshot(directions http.Handler) (string, error) {
	reply := httptest.NewRecorder()
	directions.ServeHTTP(reply, httptest.NewRequest(http.MethodGet, "/api/v1/routes/capabilities", nil).WithContext(b.ctx))
	var capabilities struct {
		CoverageSnapshot string `json:"coverage_snapshot"`
	}
	if reply.Code != http.StatusOK || json.Unmarshal(reply.Body.Bytes(), &capabilities) != nil {
		return "", releasepool.ErrUnavailable
	}
	return capabilities.CoverageSnapshot, nil
}

func (b *bundle) tiles() (releasepool.Backend, error) {
	b.stage = "tiles"
	tiles, err := releasetiles.New(b.ctx, releasetiles.Config{Manifest: b.manifest, Descriptors: b.only("tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"), MapDirectory: b.config.MapDirectory, AssetsDirectory: b.config.AssetsDirectory, MartinURL: b.config.MartinURL, PublicURL: b.config.PublicURL + "api/v1/release/"})
	if err != nil {
		return releasepool.Backend{}, err
	}
	b.onClose(tiles.Backend().Close)
	backend := tiles.Backend()
	backend.SourceTime = b.artifacts["map_source"].SourceTime
	return backend, nil
}

// cursorKey reads the private root key that page cursors are signed with.
func (b *bundle) cursorKey() ([]byte, error) {
	key, err := ReadFile(b.config.CursorKeyFile, 32)
	if err != nil || len(key) != 32 {
		clear(key)
		return nil, ErrConfiguration
	}
	return key, nil
}

func (b *bundle) postal() (*postal.Store, releasepool.Backend, error) {
	var none releasepool.Backend
	b.stage = "postal"
	store, err := postal.New(b.db, b.config.PostalRelease, true)
	if err != nil {
		return nil, none, err
	}
	// Reuse the configured private root key across restarts, with a distinct
	// postal purpose so discovery cursors cannot cross protocol boundaries.
	key, err := b.cursorKey()
	if err != nil {
		return nil, none, err
	}
	derive := hmac.New(sha256.New, key)
	_, _ = derive.Write([]byte("maps-public-postal-cursor-v1"))
	clear(key)
	signingKey := derive.Sum(nil)
	store, err = store.WithCache(nil, signingKey)
	clear(signingKey)
	if err != nil {
		return nil, none, err
	}
	adapter, err := releasepostal.New(b.ctx, releasepostal.Config{Manifest: b.manifest, Descriptors: b.only("coverage", "postal", "adjacency"), Store: store})
	if err != nil {
		return nil, none, err
	}
	b.onClose(adapter.Backend().Close)
	return store, adapter.Backend(), nil
}

func (b *bundle) search(places *postal.Store) (releasepool.Backend, error) {
	var none releasepool.Backend
	b.stage = "search"
	root, err := b.openRoot(b.config.SearchDirectory)
	if err != nil {
		return none, err
	}
	index, err := searchindex.Verify(b.ctx, root)
	if err != nil {
		return none, err
	}
	key, err := b.cursorKey()
	if err != nil {
		return none, err
	}
	store, err := discovery.New(b.db, b.config.DiscoveryRelease, index.Release, key)
	clear(key)
	if err != nil {
		return none, err
	}
	search, err := releasesearch.New(b.ctx, releasesearch.Config{Manifest: b.manifest, Descriptors: b.only("search", "poi"), Store: store, Native: discovery.Native{Root: root, Expected: index.Release}, Postal: places, PostalDescriptors: b.only("coverage", "postal", "adjacency")})
	if err != nil {
		return none, err
	}
	b.onClose(search.Backend().Close)
	backend := search.Backend()
	backend.SourceTime = b.artifacts["search_source"].SourceTime
	return backend, nil
}

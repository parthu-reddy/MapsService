// Package regionalmap composes immutable real-source local development maps.
// It has no production admission, identity, publication or resource-write API.
package regionalmap

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"io/fs"
	"log/slog"
	"math"
	"net"
	"net/http"
	"net/url"
	"os"
	"path"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"time"

	"mapsservice.local/maps/internal/countryrouting"
	"mapsservice.local/maps/internal/countrysearch"
	"mapsservice.local/maps/internal/placeindex"
	"mapsservice.local/maps/internal/postaldirectory"
	"mapsservice.local/maps/internal/postalgeometry"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/routinggraph"
)

var ErrInvalid = errors.New("REGIONAL_CONFIGURATION_INVALID")
var digest = regexp.MustCompile(`^[a-f0-9]{64}$`)

const CoverageID = "301c12cf-d54b-4865-94d1-e2a1f6052070"
const SearchID = "301c12cf-d54b-4865-a4d1-e2a1f6052071"
const PostalID = "301c12cf-d54b-4865-b4d1-e2a1f6052072"

type Config struct {
	CountryRouting  *countryrouting.Config  `json:"country_routing,omitempty"`
	CountrySearch   *countrysearch.Config   `json:"country_search,omitempty"`
	Places          *placeindex.Config      `json:"places,omitempty"`
	Directory       string                  `json:"directory"`
	PostalDirectory *postaldirectory.Config `json:"postal_directory,omitempty"`
	PostalGeometry  *postalgeometry.Config  `json:"postal_geometry,omitempty"`
	ManifestSHA256  string                  `json:"manifest_sha256"`
	GraphURL        string                  `json:"graph_url"`
	SearchURL       string                  `json:"search_url"`
}
type Manifest struct {
	Version           int                    `json:"version"`
	Mode              string                 `json:"mode"`
	SourceSHA         string                 `json:"source_sha256"`
	SourceEffectiveAt *time.Time             `json:"source_effective_at,omitempty"`
	Bounds            []float64              `json:"bounds"`
	Files             map[string]string      `json:"files_sha256"`
	Smoke             routinggraph.Profile   `json:"smoke"`
	Canaries          []routinggraph.Profile `json:"route_canaries"`
	POIs              []string               `json:"poi_canaries"`
	PostalParents     map[string]string      `json:"postal_parents_sha256"`
}
type Host struct {
	http.Handler
	close func()
}

func validSourceDate(value *time.Time) bool {
	if value == nil {
		return true
	}
	_, offset := value.Zone()
	return !value.IsZero() && offset == 0
}

func (h *Host) Close() { h.close() }

type localRegistry struct {
	snapshot releases.Snapshot
	check    func(context.Context) error
}

func (r localRegistry) Current(ctx context.Context) (releases.Snapshot, error) {
	if e := r.check(ctx); e != nil {
		return releases.Snapshot{}, e
	}
	return r.snapshot, nil
}
func (r localRegistry) Lookup(ctx context.Context, h string) (releases.Snapshot, error) {
	if h != r.snapshot.SHA256 {
		return releases.Snapshot{}, releasepool.ErrUnavailable
	}
	return r.Current(ctx)
}

type server struct {
	root               *os.Root
	m                  Manifest
	raw                []byte
	hash, base, origin string
	client             *http.Client
	graph              interface {
		Check(context.Context) error
		Directions(context.Context, []routinggraph.Point, routinggraph.ProfileOptions) ([]routinggraph.Direction, error)
		Close()
	}
	countryGraph  *countryrouting.Graph
	countrySearch *countrysearch.Adapter
	places        *placeindex.Index
	directory     *postaldirectory.Directory
	geometry      *postalgeometry.Source
	index         map[string][]json.RawMessage
	features      *os.File
	tiles         map[string][]byte
	assets        map[string][]byte
	assetFiles    map[string]any
	postal        map[string]postalEntry
	config        Config
	gate          chan struct{}
	closed        bool
}

func hash(raw []byte) string { h := sha256.Sum256(raw); return hex.EncodeToString(h[:]) }
func read(root *os.Root, name string, limit int64) ([]byte, error) {
	return routinggraph.Read(root, name, limit)
}
func strict(raw []byte, out any) error {
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if d.Decode(out) != nil || d.Decode(new(any)) != io.EOF {
		return ErrInvalid
	}
	return nil
}
func Valid(c Config) bool {
	if c.Places != nil && (!placeindex.Valid(*c.Places) || c.CountrySearch != nil) || c.PostalDirectory != nil && !postaldirectory.Valid(*c.PostalDirectory) {
		return false
	}
	if c.PostalGeometry != nil && (!postalgeometry.Valid(*c.PostalGeometry) || c.PostalDirectory == nil) {
		return false
	}
	return path.IsAbs(c.Directory) && path.Clean(c.Directory) == c.Directory && digest.MatchString(c.ManifestSHA256) && localEndpoint(c.GraphURL) && localEndpoint(c.SearchURL) && c.GraphURL != c.SearchURL && (c.CountryRouting == nil || countryrouting.Valid(*c.CountryRouting) && c.CountryRouting.EngineURL != c.SearchURL && c.CountryRouting.EngineURL != c.GraphURL) && (c.CountrySearch == nil || countrysearch.Valid(*c.CountrySearch) && c.CountrySearch.EngineURL != c.SearchURL && c.CountrySearch.EngineURL != c.GraphURL && (c.CountryRouting == nil || c.CountrySearch.EngineURL != c.CountryRouting.EngineURL))
}
func localEndpoint(raw string) bool {
	u, e := url.Parse(raw)
	return e == nil && u.Scheme == "http" && u.Hostname() == "127.0.0.1" && u.Port() != "" && u.Path == "" && u.User == nil && u.RawQuery == "" && u.Fragment == ""
}

// ValidPublicURL accepts a configured HTTPS preview origin while keeping every
// native dependency and listener on loopback. Request headers never select it.
func ValidPublicURL(raw string) bool {
	u, err := url.Parse(raw)
	if err != nil || u.User != nil || u.RawQuery != "" || u.ForceQuery || u.Fragment != "" || u.RawPath != "" || !strings.HasSuffix(u.Path, "/") {
		return false
	}
	if _, err := (&releasepool.Manager{}).Handler(u.Path); err != nil {
		return false
	}
	if u.Scheme == "http" {
		return u.Hostname() == "127.0.0.1" && localEndpoint(strings.TrimSuffix(raw, u.Path))
	}
	if u.Scheme != "https" || u.Host == "" || net.ParseIP(u.Hostname()) != nil || u.Port() != "" && u.Port() != "443" {
		return false
	}
	host := u.Hostname()
	if len(host) > 253 || host != strings.ToLower(host) || !strings.Contains(host, ".") {
		return false
	}
	label := regexp.MustCompile(`^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$`)
	for _, part := range strings.Split(host, ".") {
		if len(part) > 63 || !label.MatchString(part) {
			return false
		}
	}
	return true
}
func Start(ctx context.Context, c Config, webDir, publicURL string) (host *Host, err error) {
	at := time.Now()
	stage := "configuration"
	log := slog.New(slog.NewJSONHandler(os.Stderr, nil))
	defer func() {
		if err != nil {
			log.Error("regional_startup_failed", "operation", "regional_startup", "stage", stage, "duration_seconds", time.Since(at).Seconds(), "run_id", c.ManifestSHA256, "error_kind", failureKind(err))
		}
	}()
	u, e := url.Parse(publicURL)
	if !Valid(c) || e != nil || !ValidPublicURL(publicURL) {
		return nil, ErrInvalid
	}
	resolved, e := filepath.EvalSymlinks(c.Directory)
	if e != nil || resolved != c.Directory {
		return nil, ErrInvalid
	}
	root, e := os.OpenRoot(c.Directory)
	if e != nil {
		return nil, ErrInvalid
	}
	s := &server{root: root, config: c, base: u.Path + "api/v1/release/", origin: u.Scheme + "://" + u.Host, client: &http.Client{Timeout: 4 * time.Second, Transport: &http.Transport{Proxy: nil, MaxConnsPerHost: 2, MaxResponseHeaderBytes: 8192, ResponseHeaderTimeout: 3 * time.Second}, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}, gate: make(chan struct{}, 4)}
	defer func() {
		if err != nil {
			s.close()
		}
	}()
	stage = "manifest"
	s.raw, e = read(root, "manifest.json", 1<<20)
	if e != nil || hash(s.raw) != c.ManifestSHA256 || strict(s.raw, &s.m) != nil || !validSourceDate(s.m.SourceEffectiveAt) || s.m.Version != 1 || s.m.Mode != "regional_development" || !digest.MatchString(s.m.SourceSHA) || len(s.m.Bounds) != 4 || len(s.m.Files) < 30 || len(s.m.Files) > 4096 || len(s.m.Canaries) != 3 || len(s.m.POIs) != 3 {
		return nil, ErrInvalid
	}
	b := s.m.Bounds
	for _, v := range b {
		if math.IsNaN(v) || math.IsInf(v, 0) {
			return nil, ErrInvalid
		}
	}
	if b[0] >= b[2] || b[1] >= b[3] || b[2]-b[0] > 1 || b[3]-b[1] > 1 || b[0] < -180 || b[2] > 180 || b[1] < -85 || b[3] > 85 {
		return nil, ErrInvalid
	}
	stage = "artifact_hashes"
	for _, name := range []string{"source/source-access.json", "source/features.ndjson", "source/feature-index.json", "source/poi-index.json", "graph/valhalla.json", "search/index.dump", "search/source.osm.pbf", "postal/adapter.json", "postal/sample.geojson"} {
		if !digest.MatchString(s.m.Files[name]) {
			return nil, ErrInvalid
		}
	}
	if s.m.Files["search/source.osm.pbf"] != s.m.SourceSHA {
		return nil, ErrInvalid
	}
	if e = s.verifyFiles(ctx, ""); e != nil {
		return nil, e
	}
	var access map[string]map[string]string
	raw, e := read(root, "source/source-access.json", 64<<20)
	if e != nil || json.Unmarshal(raw, &access) != nil {
		return nil, ErrInvalid
	}
	stage = "native_graph"
	graphHash := s.componentHash("graph/")
	if c.CountryRouting != nil {
		stage = "country_native_graph"
		s.countryGraph, e = countryrouting.Open(ctx, *c.CountryRouting)
		if e == nil {
			s.graph = s.countryGraph
		}
	} else {
		var graph *routinggraph.RegionalDevelopment
		graph, e = routinggraph.NewRegionalDevelopment(ctx, c.GraphURL, "sha256:"+graphHash, s.m.Smoke, access, func(ctx context.Context) error { return s.verifyFiles(ctx, "graph/") })
		if e == nil {
			s.graph = graph
		}
	}
	if e != nil {
		return nil, e
	}
	// Actual source canaries validate modes in this local composition. This is not
	// the synthetic profile legality certificate or reviewed India route corpus.
	for _, profile := range []string{"car", "truck", "bicycle", "pedestrian"} {
		if s.countryGraph != nil {
			break
		} // Country startup uses its separately pinned original-source QA corpus.
		for i, canary := range s.m.Canaries {
			stage = "native_mode_canary_" + profile + "_" + strconv.Itoa(i)
			opt := routinggraph.ProfileOptions{Profile: profile}
			if profile == "truck" {
				opt.Vehicle = &routinggraph.Vehicle{Height: 2, Width: 2, Length: 5, Weight: 2000}
			}
			rs, e := s.graph.Directions(ctx, canary.Locations[:], opt)
			if e != nil || len(rs) == 0 || rs[0].Distance < canary.MinMetres || rs[0].Distance > canary.MaxMetres {
				if e != nil {
					return nil, e
				}
				return nil, errors.New("REGIONAL_MODE_CANARY_FAILED")
			}
		}
	}
	stage = "source_features"
	raw, e = read(root, "source/feature-index.json", 64<<20)
	if e != nil || json.Unmarshal(raw, &s.index) != nil || len(s.index) > 500000 {
		return nil, ErrInvalid
	}
	s.features, e = root.Open("source/features.ndjson")
	if e != nil {
		return nil, e
	}
	stage = "postal"
	if e = s.loadPostal(); e != nil {
		return nil, e
	}
	if c.CountrySearch != nil {
		stage = "country_search_source"
		s.countrySearch, e = countrysearch.Open(ctx, *c.CountrySearch)
		if e != nil {
			return nil, e
		}
	}
	if c.Places != nil {
		stage = "named_settlement_points"
		s.places, e = placeindex.Open(ctx, *c.Places)
		if e != nil {
			return nil, e
		}
	}
	if c.PostalDirectory != nil {
		stage = "selected_postal_directory"
		s.directory, e = postaldirectory.Open(ctx, *c.PostalDirectory)
		if e != nil {
			return nil, e
		}
	}
	if c.PostalGeometry != nil {
		stage = "selected_original_postal_geometry"
		s.geometry, e = postalgeometry.Open(ctx, *c.PostalGeometry)
		if e != nil {
			return nil, e
		}
	}
	// Exact payload roots identify a compatible local set. This registry is memory
	// only, read-only and deliberately disjoint from production admission tables.
	components := map[string]releases.Ref{}
	for _, k := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style", "profiles", "graph", "templates", "metadata", "bindings", "controls", "search", "poi"} {
		components[k] = releases.Ref{Release: "regional-" + k, SHA256: c.ManifestSHA256}
	}
	if s.countryGraph != nil {
		for _, k := range []string{"graph", "profiles", "bindings", "controls"} {
			components[k] = releases.Ref{Release: "country-development-" + k, SHA256: s.countryGraph.GraphSHA}
		}
		components["profiles"] = releases.Ref{Release: "country-development-profiles", SHA256: s.countryGraph.ProfileSHA}
	}
	if s.countrySearch != nil {
		for _, kind := range []string{"search_source", "search", "poi"} {
			components[kind] = releases.Ref{Release: "country-development-" + kind, SHA256: s.countrySearch.Hash}
		}
	}
	if s.places != nil {
		for _, kind := range []string{"search_source", "search"} {
			components[kind] = releases.Ref{Release: "country-named-settlement-points-" + kind, SHA256: hash([]byte(c.ManifestSHA256 + ":" + s.places.Hash))}
		}
	}
	if s.directory != nil {
		components["postal_source"] = releases.Ref{Release: "selected-directory-and-regional-boundaries", SHA256: hash([]byte(c.ManifestSHA256 + ":" + s.directory.Config.SHA))}
		components["postal"] = components["postal_source"]
	}
	if s.geometry != nil {
		components["postal_source"] = releases.Ref{Release: "selected-original-postal-geometry-and-directory", SHA256: hash([]byte(c.ManifestSHA256 + ":" + s.directory.Config.SHA + ":" + s.geometry.Config.IndexSHA))}
		components["postal"] = components["postal_source"]
	}
	name := "bengaluru-local-development"
	if s.countryGraph != nil {
		name = "india-routing-bengaluru-data-development"
	}
	if s.countrySearch != nil {
		name = "india-search-regional-postal-development"
		if s.countryGraph != nil {
			name = "india-routing-search-regional-postal-development"
		}
	}
	manifest := releases.Manifest{Version: 1, Name: name, Components: components, SkewEvidenceSHA256: c.ManifestSHA256}
	canonical, _ := json.Marshal(manifest)
	s.hash = hash(canonical)
	stage = "map_assets"
	if e = s.loadTiles(); e != nil {
		return nil, e
	}
	stage = "native_search"
	if e = s.searchReady(ctx); e != nil {
		return nil, e
	}
	registry := localRegistry{releases.Snapshot{Manifest: &manifest, SHA256: s.hash, Revision: 1, Synthetic: false}, s.checkManifest}
	manager, e := releasepool.New(registry, 24*time.Hour, 20*time.Second)
	if e != nil {
		return nil, e
	}
	backends := map[string]releasepool.Backend{}
	for service, kinds := range map[string][]string{"graph": {"graph", "profiles", "bindings", "controls"}, "tiles": {"tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"}, "search": {"search", "poi"}, "postal": {"coverage", "postal", "adjacency"}} {
		refs := map[string]releases.Ref{}
		for _, k := range kinds {
			refs[k] = components[k]
		}
		probe := s.checkManifest
		var handler http.Handler
		switch service {
		case "graph":
			probe = s.graph.Check
			handler = http.HandlerFunc(s.route)
		case "search":
			probe = s.searchReady
			handler = http.HandlerFunc(s.search)
		case "tiles":
			handler = http.HandlerFunc(s.tile)
		case "postal":
			handler = http.HandlerFunc(s.postalHandler)
		}
		backends[service] = releasepool.Backend{Components: refs, Probe: probe, Handler: handler}
	}
	stage = "warm"
	if e = manager.Warm(ctx, s.hash, backends); e != nil {
		return nil, e
	}
	public, e := manager.Handler(s.base)
	if e != nil {
		return nil, e
	}
	web, e := os.OpenRoot(webDir)
	if e != nil {
		return nil, e
	}
	if f, e := web.Stat("index.html"); e != nil || !f.Mode().IsRegular() {
		web.Close()
		return nil, ErrInvalid
	}
	mux := http.NewServeMux()
	mux.Handle(s.base+"v1/", public)
	mux.HandleFunc(s.base+"search-options.json", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" || r.URL.RawQuery != "" || r.URL.ForceQuery {
			issue(w, 400, "MALFORMED_REQUEST")
			return
		}
		scope := "regional_development"
		if s.countrySearch != nil || s.places != nil {
			if s.countrySearch != nil && s.countrySearch.Check(r.Context()) != nil || s.places != nil && s.places.Check(r.Context()) != nil {
				issue(w, 503, "SEARCH_UNAVAILABLE")
				return
			}
			scope = "country_development"
		}
		kind, directory := "regional_geocoder", "regional_development"
		if s.countrySearch != nil {
			kind = "country_geocoder"
		}
		if s.places != nil {
			kind = "named_settlement_points"
		}
		if s.directory != nil {
			directory = "selected_country_directory_development"
		}
		boundaries := "regional_development"
		if s.geometry != nil {
			boundaries = "selected_original_source_development"
		}
		options := map[string]any{"version": 1, "scope": scope, "search_kind": kind, "postal_directory": directory, "production_admitted": false, "postal_boundaries": boundaries, "postal_point_lookup": "regional_development", "postal_neighbors": "unavailable"}
		if s.countrySearch == nil && s.places == nil {
			options["search_source"] = map[string]any{"source_sha256": s.m.SourceSHA, "index_release": "sha256:" + s.componentHash("search/"), "source_effective_at": s.m.SourceEffectiveAt, "bounds": s.m.Bounds, "production_admitted": false}
		}
		reply(w, options)
	})
	mux.HandleFunc(s.base+"map-options.json", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" || r.URL.RawQuery != "" || r.URL.ForceQuery {
			issue(w, 400, "MALFORMED_REQUEST")
			return
		}
		reply(w, map[string]any{"version": 1, "country_url": nil})
	})
	mux.HandleFunc(s.base+"bootstrap", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" || r.URL.RawQuery != "" {
			issue(w, 400, "MALFORMED_REQUEST")
			return
		}
		reply(w, map[string]any{"version": 1, "base": s.base})
	})
	mux.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		if r.Method != "GET" {
			w.WriteHeader(405)
			return
		}
		w.WriteHeader(204)
	})
	mux.HandleFunc("/readyz", func(w http.ResponseWriter, r *http.Request) {
		if r.Method != "GET" || s.graph.Check(r.Context()) != nil || s.searchReady(r.Context()) != nil || s.checkManifest(r.Context()) != nil {
			issue(w, 503, "REGIONAL_UNAVAILABLE")
			return
		}
		w.Header().Set("Cache-Control", "no-store")
		w.WriteHeader(204)
	})
	files := http.FileServer(http.FS(web.FS()))
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Cache-Control", "no-store")
		w.Header().Set("X-Content-Type-Options", "nosniff")
		if (r.Method != "GET" && r.Method != "HEAD") || r.URL.RawPath != "" || !strings.HasPrefix(r.URL.Path, u.Path) {
			http.NotFound(w, r)
			return
		}
		n := strings.TrimPrefix(r.URL.Path, u.Path)
		if n != "" && (!strings.HasPrefix(n, "assets/") || strings.Contains(n, "..")) {
			http.NotFound(w, r)
			return
		}
		clone := r.Clone(r.Context())
		v := *r.URL
		v.Path = "/" + n
		clone.URL = &v
		files.ServeHTTP(w, clone)
	})
	wrapped := http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		at := time.Now()
		var id [16]byte
		sum := sha256.Sum256([]byte(time.Now().String()))
		copy(id[:], sum[:16])
		correlation := hex.EncodeToString(id[:])
		w.Header().Set("X-Request-ID", correlation)
		rw := &observed{ResponseWriter: w, status: 200}
		mux.ServeHTTP(rw, r)
		if rw.status >= 400 {
			log.Error("regional_request_failed", "operation", "regional_map", "stage", operation(r.URL.Path), "request_id", w.Header().Get("X-Request-ID"), "duration_seconds", time.Since(at).Seconds(), "error_kind", rw.cause(), "status", rw.status)
		}
	})
	log.Info("regional_startup_ready", "operation", "regional_startup", "stage", "ready", "run_id", c.ManifestSHA256, "duration_seconds", time.Since(at).Seconds(), "production_admitted", false)
	return &Host{Handler: wrapped, close: func() { web.Close(); s.close() }}, nil
}

type observed struct {
	http.ResponseWriter
	status int
	code   string
}

func (w *observed) Write(p []byte) (int, error) {
	if w.status >= 400 && len(p) <= 4096 {
		var v struct {
			Code  string `json:"code"`
			Error struct {
				Code string `json:"code"`
			} `json:"error"`
		}
		if json.Unmarshal(p, &v) == nil {
			code := v.Code
			if code == "" {
				code = v.Error.Code
			}
			for _, allowed := range []string{"MALFORMED_REQUEST", "OUT_OF_COVERAGE", "RELEASE_MISMATCH", "NO_ROUTE", "ROUTE_ACCESS_REJECTED", "LOCATIONS_TOO_CLOSE", "PATH_VERIFICATION_UNAVAILABLE", "ROUTING_BUSY", "GRAPH_UNAVAILABLE", "PROFILE_UNAVAILABLE", "SEARCH_BUSY", "SEARCH_UNAVAILABLE", "INVALID_QUERY", "INVALID_LIMIT", "INVALID_POI_QUERY", "UNKNOWN_POSTAL_CODE", "POSTAL_UNAVAILABLE", "GEOMETRY_UNAVAILABLE", "TOO_COMPLEX", "FEATURE_UNAVAILABLE", "PRIVATE_SEARCH_UNAVAILABLE", "INCOMPLETE_DATASET", "REGIONAL_UNAVAILABLE", "RELEASE_UNAVAILABLE", "RELEASE_BUSY", "RELEASE_RELOAD_REQUIRED", "UNSUPPORTED_MEDIA_TYPE", "PAYLOAD_TOO_LARGE"} {
				if code == allowed {
					w.code = code
					break
				}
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
func (w *observed) WriteHeader(code int) { w.status = code; w.ResponseWriter.WriteHeader(code) }
func operation(p string) string {
	for _, k := range []string{"graph", "search", "postal", "tiles"} {
		if strings.Contains(p, "/"+k+"/") {
			return k
		}
	}
	return "startup_or_static"
}
func (s *server) close() {
	if s.geometry != nil {
		s.geometry.Close()
	}
	if s.countrySearch != nil {
		s.countrySearch.Close()
	}
	if s.graph != nil {
		s.graph.Close()
	}
	if s.features != nil {
		s.features.Close()
	}
	if s.client != nil {
		s.client.CloseIdleConnections()
	}
	if s.root != nil {
		s.root.Close()
	}
}
func (s *server) checkManifest(ctx context.Context) error {
	if ctx.Err() != nil {
		return ctx.Err()
	}
	if s.places != nil {
		if e := s.places.Check(ctx); e != nil {
			return e
		}
	}
	if s.directory != nil {
		if e := s.directory.Check(ctx); e != nil {
			return e
		}
	}
	if s.geometry != nil {
		if e := s.geometry.Check(ctx); e != nil {
			return e
		}
	}
	raw, e := read(s.root, "manifest.json", 1<<20)
	if e != nil || hash(raw) != hash(s.raw) {
		return releasepool.ErrUnavailable
	}
	return nil
}
func (s *server) verifyFiles(ctx context.Context, prefix string) error {
	var total int64
	for n, want := range s.m.Files {
		if !fs.ValidPath(n) || !digest.MatchString(want) {
			return ErrInvalid
		}
		if prefix != "" && !strings.HasPrefix(n, prefix) && n != "source/source-access.json" {
			continue
		}
		if ctx.Err() != nil {
			return ctx.Err()
		}
		for i := range strings.Split(n, "/") {
			part := strings.Join(strings.Split(n, "/")[:i+1], "/")
			info, e := s.root.Lstat(part)
			if e != nil || info.Mode()&os.ModeSymlink != 0 {
				return ErrInvalid
			}
		}
		f, e := s.root.Open(n)
		if e != nil {
			return ErrInvalid
		}
		info, e := f.Stat()
		if e != nil || !info.Mode().IsRegular() || info.Size() > 256<<20 {
			f.Close()
			return ErrInvalid
		}
		total += info.Size()
		if total > 512<<20 {
			f.Close()
			return ErrInvalid
		}
		h := sha256.New()
		_, e = io.Copy(h, io.LimitReader(f, 256<<20+1))
		f.Close()
		if e != nil || hex.EncodeToString(h.Sum(nil)) != want {
			return ErrInvalid
		}
	}
	return s.checkManifest(ctx)
}
func (s *server) componentHash(prefix string) string {
	selected := map[string]string{}
	for n, h := range s.m.Files {
		if strings.HasPrefix(n, prefix) {
			selected[n] = h
		}
	}
	raw, _ := json.Marshal(selected)
	return hash(raw)
}
func (s *server) inside(p routinggraph.Point) bool {
	b := s.m.Bounds
	return !math.IsNaN(p.Lon) && !math.IsNaN(p.Lat) && !math.IsInf(p.Lon, 0) && !math.IsInf(p.Lat, 0) && p.Lon >= b[0] && p.Lon <= b[2] && p.Lat >= b[1] && p.Lat <= b[3]
}
func reply(w http.ResponseWriter, v any) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(v)
}
func issue(w http.ResponseWriter, status int, code string) {
	w.Header().Set("Cache-Control", "no-store")
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	_ = json.NewEncoder(w).Encode(map[string]any{"error": map[string]string{"code": code, "message": "The regional request could not be completed."}})
}

func failureKind(e error) string {
	switch {
	case errors.Is(e, routinggraph.ErrResponse):
		return "native_response_invalid"
	case errors.Is(e, routinggraph.ErrDirectionPath):
		return "native_path_unverified"
	case errors.Is(e, routinggraph.ErrRouteAccess):
		return "source_access_rejected"
	case errors.Is(e, routinggraph.ErrUnavailable):
		return "native_dependency_unavailable"
	case errors.Is(e, routinggraph.ErrInvalid):
		return "graph_configuration_invalid"
	case errors.Is(e, ErrInvalid):
		return "regional_configuration_invalid"
	}
	return "regional_canary_or_dependency_failed"
}

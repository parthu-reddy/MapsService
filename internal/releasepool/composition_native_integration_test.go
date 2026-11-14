//go:build integration

package releasepool_test

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/postalgraph"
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

const compositionReleaseID = "00000000-0000-4000-8000-000000001401"

type compositionRegistry struct {
	mu      sync.Mutex
	current releases.Snapshot
	all     map[string]releases.Snapshot
	denied  map[string]bool
}

func (r *compositionRegistry) Current(ctx context.Context) (releases.Snapshot, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	return r.current, ctx.Err()
}

func (r *compositionRegistry) Lookup(ctx context.Context, hash string) (releases.Snapshot, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	snapshot, ok := r.all[hash]
	if !ok || r.denied[hash] {
		return releases.Snapshot{}, releases.ErrGate
	}
	return snapshot, ctx.Err()
}

func (r *compositionRegistry) publish(hash string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.current = r.all[hash]
	r.current.Revision++
}

func compositionDigest(raw []byte) string {
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func compositionPath(t *testing.T, raw string) string {
	t.Helper()
	u, err := url.Parse(raw)
	if err != nil || u.Host == "" || u.RawQuery != "" || u.Fragment != "" {
		t.Fatalf("untrusted fixture URL %q: %v", raw, err)
	}
	return u.RequestURI()
}

func compositionManifest(t *testing.T, graph releasegraph.Context, index searchindex.Manifest, binding discovery.Binding, postalBinding postal.Binding) (releases.Manifest, map[string][]byte, map[string][]byte) {
	t.Helper()
	components := map[string]releases.Ref{}
	for _, kind := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style", "profiles", "graph", "templates", "metadata", "bindings", "controls", "search", "poi"} {
		components[kind] = releases.Ref{Release: "stack_" + kind, SHA256: compositionDigest([]byte("initial:" + kind))}
	}
	m := releases.Manifest{Version: 1, Name: "native_stack", Components: components, SkewEvidenceSHA256: compositionDigest([]byte("self-authored fixture skew review"))}
	descriptors := map[string][]byte{}
	payloads := map[string][]byte{}
	dependencies := map[string][]string{
		"coverage_source": {}, "postal_source": {}, "map_source": {}, "search_source": {},
		"coverage": {"coverage_source"}, "postal": {"postal_source", "coverage"},
		"adjacency": {"postal", "coverage"}, "tile_schema": {},
		"tiles": {"map_source", "tile_schema", "coverage"}, "glyphs": {},
		"sprite_json": {"sprite_png"}, "sprite_png": {},
		"style":    {"tiles", "tile_schema", "glyphs", "sprite_json", "sprite_png"},
		"profiles": {}, "graph": {"map_source", "profiles", "coverage"},
		"templates": {}, "metadata": {"templates"},
		"bindings": {"graph", "profiles", "metadata"},
		"controls": {"graph", "profiles", "bindings"},
		"search":   {"search_source", "coverage"}, "poi": {"search_source", "coverage"},
	}
	set := func(kind string, payload []byte, source bool) {
		t.Helper()
		a := releases.Artifact{Version: 1, Kind: kind, Release: m.Components[kind].Release, PayloadSHA256: compositionDigest(payload), Requires: map[string]releases.Ref{}}
		if source {
			a.SourceTime = "2026-10-25T00:00:00Z"
		}
		for _, dependency := range dependencies[kind] {
			a.Requires[dependency] = m.Components[dependency]
		}
		raw, err := json.Marshal(a)
		if err != nil {
			t.Fatal(err)
		}
		descriptors[kind] = raw
		payloads[kind] = payload
		ref := m.Components[kind]
		ref.SHA256 = compositionDigest(raw)
		m.Components[kind] = ref
	}

	// These are intentionally inert fixture descriptors. The real source,
	// admission and national compatibility work is outside this native serving
	// composition; the three adapter roots below remain independently real.
	for _, kind := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "templates", "metadata"} {
		payload := []byte("synthetic fixture descriptor:" + kind)
		if kind == "coverage" || kind == "postal" || kind == "adjacency" {
			payload, _ = json.Marshal(postalBinding)
		}
		set(kind, payload, strings.HasSuffix(kind, "_source"))
	}

	mapManifest, err := os.ReadFile("/tiles/snapshot/manifest.json")
	if err != nil {
		t.Fatal(err)
	}
	schema, err := os.ReadFile("/tiles/snapshot/schema.json")
	if err != nil {
		t.Fatal(err)
	}
	assetManifest, err := os.ReadFile("/tiles/assets/manifest.json")
	if err != nil {
		t.Fatal(err)
	}
	for _, kind := range []string{"tile_schema", "tiles", "glyphs", "sprite_png", "sprite_json", "style"} {
		payload := assetManifest
		if kind == "tile_schema" {
			payload = schema
		}
		if kind == "tiles" {
			payload = mapManifest
		}
		set(kind, payload, false)
	}

	graphPayloads, err := releasegraph.DescriptorPayloads(graph)
	if err != nil {
		t.Fatal(err)
	}
	for _, kind := range []string{"profiles", "graph", "bindings", "controls"} {
		set(kind, graphPayloads[kind], false)
	}
	indexRaw, err := json.Marshal(index)
	if err != nil {
		t.Fatal(err)
	}
	bindingRaw, err := json.Marshal(binding)
	if err != nil {
		t.Fatal(err)
	}
	set("search", indexRaw, false)
	set("poi", bindingRaw, false)
	if err := releases.Compatible(m, decodeCompositionDescriptors(t, descriptors)); err != nil {
		t.Fatalf("complete fixture manifest is incompatible: %v", err)
	}
	return m, descriptors, payloads
}

func decodeCompositionDescriptors(t *testing.T, raw map[string][]byte) map[string]releases.Artifact {
	t.Helper()
	out := make(map[string]releases.Artifact, len(raw))
	for kind, descriptor := range raw {
		a, err := releases.DecodeArtifact(descriptor)
		if err != nil {
			t.Fatalf("decode descriptor %s: %v", kind, err)
		}
		out[kind] = a
	}
	return out
}

// TestNativeReleaseComposition owns the otherwise-missing three-adapter seam.
// It uses self-authored fixture sources only; it is not source admission,
// browser rendering, default product mounting or production acceptance.
func TestNativeReleaseComposition(t *testing.T) {
	if os.Getenv("MAPS_RELEASE_COMPOSITION_FIXTURE") != "owned-disposable" {
		t.Skip("use python3 scripts/releasecomposition/probe.py")
	}
	fixtureLifetime := 90 * time.Second
	// The explicit public-load acceptance is a distinct bounded30minute case.
	// Ordinary fixture and all product operation deadlines remain unchanged.
	if os.Getenv("MAPS_BUILD_ISOLATION_RATED") == "owned-disposable" {
		fixtureLifetime = 40 * time.Minute
	}
	ctx, cancel := context.WithTimeout(context.Background(), fixtureLifetime)
	defer cancel()
	admin, err := pgx.Connect(ctx, "host=/var/run/postgresql user=nominatim dbname=maps sslmode=disable")
	if err != nil {
		t.Fatal(err)
	}
	defer admin.Close(context.Background())
	must := func(sql string, args ...any) {
		t.Helper()
		if _, err := admin.Exec(ctx, sql, args...); err != nil {
			t.Fatal(err)
		}
	}
	if err := database.Bootstrap(ctx, admin); err != nil {
		t.Fatal(err)
	}
	if _, err := database.Migrate(ctx, admin); err != nil {
		t.Fatal(err)
	}
	if _, err := database.Fixtures(ctx, admin, true); err != nil {
		t.Fatal(err)
	}
	must(`GRANT maps_spatial TO "www-data"`)

	searchRoot, err := os.OpenRoot("/candidate")
	if err != nil {
		t.Fatal(err)
	}
	defer searchRoot.Close()
	index, err := searchindex.Verify(ctx, searchRoot)
	if err != nil {
		t.Fatal(err)
	}
	acquired, err := os.OpenRoot("/acquired")
	if err != nil {
		t.Fatal(err)
	}
	defer acquired.Close()
	sourceManifest, err := acquired.ReadFile("source-manifest.json")
	if err != nil {
		t.Fatal(err)
	}
	osmConfig, err := acquired.ReadFile("osm-config.json")
	if err != nil {
		t.Fatal(err)
	}
	input, err := ingestion.ValidateOSM(ctx, acquired, sourceManifest, osmConfig)
	if err != nil {
		t.Fatal(err)
	}

	coverageRoot, err := os.OpenRoot("/coverage")
	if err != nil {
		t.Fatal(err)
	}
	defer coverageRoot.Close()
	coverageManifests := map[string]json.RawMessage{}
	for _, role := range []string{"directory", "boundaries", "coverage"} {
		raw, err := coverageRoot.ReadFile(role + "-manifest.json")
		if err != nil {
			t.Fatal(err)
		}
		coverageManifests[role] = raw
	}
	postalInput, err := ingestion.ValidatePostal(ctx, coverageRoot, coverageManifests)
	if err != nil {
		t.Fatal(err)
	}
	if _, err := ingestion.StagePostal(ctx, admin, compositionReleaseID, postalInput); err != nil {
		t.Fatal(err)
	}
	must(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, compositionReleaseID)
	must(`INSERT INTO spatial.postal_sources SELECT release_id,role,source_id,source_sha256,NULL,NULL FROM ingest.postal_sources WHERE release_id=$1`, compositionReleaseID)
	must(`INSERT INTO spatial.postal_coverage SELECT release_id,region_id,purpose,canonical FROM ingest.postal_coverage WHERE release_id=$1`, compositionReleaseID)
	// Separately authored postal read-model fixture near the native map. The
	// original ingest sources remain untouched; metadata identifies this recipe.
	recipe := []byte(`{"main":[77.59,12.965,77.61,12.985],"edge":[77.61,12.965,77.63,12.985],"corner":[77.61,12.985,77.63,13.005]}`)
	must(`UPDATE spatial.postal_sources SET source_id='owned-composition-postal-'||role,source_sha256=$2 WHERE release_id=$1 AND role!='coverage'`, compositionReleaseID, compositionDigest(recipe))
	for _, box := range []struct {
		code       string
		w, s, e, n float64
	}{{"123456", 77.59, 12.965, 77.61, 12.985}, {"234567", 77.61, 12.965, 77.63, 12.985}, {"456789", 77.61, 12.985, 77.63, 13.005}} {
		must(`INSERT INTO spatial.postal_codes VALUES($1,$2,'active',true,true)`, compositionReleaseID, box.code)
		must(`INSERT INTO spatial.postal_boundaries VALUES($1,$2,ARRAY['owned-composition-'||$2],public.ST_Multi(public.ST_MakeEnvelope($3,$4,$5,$6,4326)))`, compositionReleaseID, box.code, box.w, box.s, box.e, box.n)
	}
	must(`INSERT INTO spatial.postal_codes VALUES($1,'345678','special',true,false)`, compositionReleaseID)
	graphReport, err := postalgraph.Build(ctx, admin, compositionReleaseID)
	if err != nil || graphReport.Status != "built" || len(graphReport.Relationships) != 3 {
		t.Fatal("owned postal graph", err, graphReport.Status)
	}
	for _, pair := range graphReport.Relationships {
		if pair.Low == "123456" && pair.High == "234567" && (pair.Relation != "EDGE_NEIGHBOUR" || pair.SharedBorderM < 2200 || pair.SharedBorderM > 2250) {
			t.Fatal("independent 0.02 degree meridian oracle")
		}
	}
	if err := discovery.BuildCandidate(ctx, admin, compositionReleaseID, compositionReleaseID, input, searchRoot); err != nil {
		t.Fatal(err)
	}

	db, err := pgxpool.New(ctx, "host=/var/run/postgresql user=www-data dbname=maps sslmode=disable pool_max_conns=2")
	if err != nil {
		t.Fatal(err)
	}
	defer db.Close()
	store, err := discovery.New(db, compositionReleaseID, index.Release, bytes.Repeat([]byte{47}, 32))
	if err != nil {
		t.Fatal(err)
	}
	binding, err := store.Binding(ctx)
	if err != nil {
		t.Fatal(err)
	}

	graphRoot, err := os.OpenRoot("/graphs/g4")
	if err != nil {
		t.Fatal(err)
	}
	defer graphRoot.Close()
	pool, err := routinggraph.New(ctx, graphRoot, os.Getenv("MAPS_RELEASE_COMPOSITION_GRAPH"))
	if err != nil {
		t.Fatal(err)
	}
	defer pool.Close()
	lease, err := pool.Pin("")
	if err != nil {
		t.Fatal(err)
	}
	// The retained graph root is not enough: establish the same pinned native
	// readiness contract that every profile-corpus path will require. Keeping
	// this separate makes a supervisor/engine topology regression diagnosable
	// without turning the corpus certificate into a wall of equivalent errors.
	if _, err := lease.Check(ctx); err != nil {
		t.Fatalf("pinned graph readiness: %v", err)
	}
	corpus, err := os.ReadFile("/graphs/corpus.json")
	if err != nil {
		t.Fatal(err)
	}
	gate, observations, err := lease.ValidateProfileCorpus(ctx, corpus)
	if err != nil || len(observations) != 90 {
		failed := make([]string, 0)
		for _, observation := range observations {
			if !observation.Passed {
				failed = append(failed, observation.Case+":"+observation.Reason)
			}
		}
		t.Fatalf("profile certificate err=%v observations=%d failed=%s", err, len(observations), strings.Join(failed, ","))
	}
	coverage, err := routing.NewCandidateCoverage(ctx, db, compositionReleaseID, lease.GraphRelease)
	if err != nil {
		t.Fatal(err)
	}
	// The graph adapter's two public operations are capabilities and directions.
	// Reuse the owning directions candidate handler rather than the adjacent
	// calculate-only profile handler, which intentionally has no /directions
	// route.
	candidateHandler := routing.DirectionsCandidateHandler(pool, coverage, gate)
	capabilityReply := httptest.NewRecorder()
	candidateHandler.ServeHTTP(capabilityReply, httptest.NewRequest(http.MethodGet, "/api/v1/routes/capabilities", nil))
	var candidateCapabilities struct {
		CoverageSnapshot string `json:"coverage_snapshot"`
	}
	if capabilityReply.Code != http.StatusOK || json.Unmarshal(capabilityReply.Body.Bytes(), &candidateCapabilities) != nil || !strings.HasPrefix(candidateCapabilities.CoverageSnapshot, "sha256:") {
		t.Fatalf("candidate capabilities=%d %s", capabilityReply.Code, capabilityReply.Body.String())
	}
	graphContext := releasegraph.Context{GraphRelease: lease.GraphRelease, ProfileRelease: lease.ProfileRelease, CoverageSnapshot: candidateCapabilities.CoverageSnapshot, ProfileGate: gate.Release()}
	postalStore, err := postal.New(db, compositionReleaseID, true)
	if err != nil {
		t.Fatal(err)
	}
	postalBinding, err := postalStore.Binding(ctx)
	if err != nil {
		t.Fatal(err)
	}
	if os.Getenv("MAPS_SEARCH_SKEW") == "owned-disposable" {
		serveSearchSkew(t, ctx, admin, db, graphContext, pool, candidateHandler, store, binding, postalStore, postalBinding, index, searchRoot)
		return
	}
	manifest, descriptors, payloads := compositionManifest(t, graphContext, index, binding, postalBinding)

	graph, err := releasegraph.New(ctx, releasegraph.Config{
		Manifest:    manifest,
		Descriptors: map[string][]byte{"graph": descriptors["graph"], "profiles": descriptors["profiles"], "bindings": descriptors["bindings"], "controls": descriptors["controls"]},
		Context:     graphContext,
		Handler:     candidateHandler,
		Probe: func(probe context.Context) (routinggraph.Proof, error) {
			pinned, err := pool.Pin(lease.GraphRelease)
			if err != nil {
				return routinggraph.Proof{}, err
			}
			return pinned.Check(probe)
		},
	})
	if err != nil {
		t.Fatal(err)
	}
	publicURL := "https://maps.example/"
	base := "/"
	if os.Getenv("MAPS_RELEASE_WORKSPACE") == "owned-disposable" {
		publicURL = os.Getenv("MAPS_RELEASE_WORKSPACE_ORIGIN") + os.Getenv("MAPS_POOL_BASE")
		base = os.Getenv("MAPS_POOL_BASE")
	}
	tiles, err := releasetiles.New(ctx, releasetiles.Config{
		Manifest:     manifest,
		Descriptors:  map[string][]byte{"tiles": descriptors["tiles"], "tile_schema": descriptors["tile_schema"], "style": descriptors["style"], "glyphs": descriptors["glyphs"], "sprite_json": descriptors["sprite_json"], "sprite_png": descriptors["sprite_png"]},
		MapDirectory: "/tiles/snapshot", AssetsDirectory: "/tiles/assets", MartinURL: os.Getenv("MAPS_RELEASE_COMPOSITION_MARTIN"), PublicURL: publicURL,
	})
	if err != nil {
		t.Fatal(err)
	}
	search, err := releasesearch.New(ctx, releasesearch.Config{
		Manifest: manifest, Descriptors: map[string][]byte{"search": descriptors["search"], "poi": descriptors["poi"]}, Store: store, Native: discovery.Native{Root: searchRoot, Expected: index.Release}, Postal: postalStore, PostalDescriptors: map[string][]byte{"coverage": descriptors["coverage"], "postal": descriptors["postal"], "adjacency": descriptors["adjacency"]},
	})
	if err != nil {
		t.Fatal(err)
	}
	postalAdapter, err := releasepostal.New(ctx, releasepostal.Config{Manifest: manifest, Descriptors: map[string][]byte{"coverage": descriptors["coverage"], "postal": descriptors["postal"], "adjacency": descriptors["adjacency"]}, Store: postalStore})
	if err != nil {
		t.Fatal(err)
	}
	// Retained three-service configurations keep PIN dispatch explicitly
	// unavailable; a typed nil pointer must not become a nonnil Postal interface.
	withoutPostal, err := releasesearch.New(ctx, releasesearch.Config{Manifest: manifest, Descriptors: map[string][]byte{"search": descriptors["search"], "poi": descriptors["poi"]}, Store: store, Native: discovery.Native{Root: searchRoot, Expected: index.Release}})
	if err != nil {
		t.Fatal(err)
	}
	absent := httptest.NewRecorder()
	withoutPostal.Backend().Handler.ServeHTTP(absent, httptest.NewRequest("GET", "/search?q=pin:123456", nil))
	if absent.Code != 503 {
		t.Fatal("unconfigured postal dispatch", absent.Code)
	}
	withoutPostal.Backend().Close()
	// The postal constructor rejects descriptors which cannot prove this exact
	// model; no arbitrary callback can declare an unrelated model ready.
	badPostal := map[string][]byte{"coverage": descriptors["coverage"], "postal": []byte(`{}`), "adjacency": descriptors["adjacency"]}
	if _, err := releasepostal.New(ctx, releasepostal.Config{Manifest: manifest, Descriptors: badPostal, Store: postalStore}); err == nil {
		t.Fatal("unbound postal descriptor accepted")
	}
	rawManifest, err := json.Marshal(manifest)
	if err != nil {
		t.Fatal(err)
	}
	release := compositionDigest(rawManifest)
	if graph.Release() != release || tiles.Release() != release || search.Release() != release {
		t.Fatalf("adapter release mismatch graph=%s tiles=%s search=%s want=%s", graph.Release(), tiles.Release(), search.Release(), release)
	}

	r := &compositionRegistry{all: map[string]releases.Snapshot{}, denied: map[string]bool{}}
	r.all[release] = releases.Snapshot{Revision: 1, SHA256: release, Manifest: &manifest, Synthetic: true}
	// Live renderer checks can outlast the old standalone one-minute fixture.
	// The product retention policy is unchanged; this listener has its own cap.
	window := time.Minute
	if os.Getenv("MAPS_RELEASE_WORKSPACE") == "owned-disposable" {
		window = 10 * time.Minute
	}
	manager, err := releasepool.New(r, window, 20*time.Second)
	if err != nil {
		t.Fatal(err)
	}
	if err := manager.Warm(ctx, release, map[string]releasepool.Backend{"graph": graph.Backend(), "tiles": tiles.Backend(), "search": search.Backend(), "postal": postalAdapter.Backend()}); err != nil {
		t.Fatal(err)
	}
	r.publish(release)
	handler, err := manager.Handler(base)
	if err != nil {
		t.Fatal(err)
	}
	request := func(method, target, body string, status int) *httptest.ResponseRecorder {
		t.Helper()
		req := httptest.NewRequest(method, target, strings.NewReader(body))
		req.Host = "hostile.invalid"
		req.Header.Set("Cookie", "composition-private-cookie")
		req.Header.Set("Authorization", "Bearer composition-private-token")
		if body != "" {
			req.Header.Set("Content-Type", "application/json")
		}
		w := httptest.NewRecorder()
		handler.ServeHTTP(w, req)
		if w.Code != status || bytes.Contains(w.Body.Bytes(), []byte("composition-private")) || bytes.Contains(w.Body.Bytes(), []byte("hostile.invalid")) || w.Header().Get("Set-Cookie") != "" {
			t.Fatalf("%s %s: got=%d want=%d body=%s", method, target, w.Code, status, w.Body.String())
		}
		return w
	}
	contextReply := request(http.MethodGet, base+"v1/context", "", http.StatusOK)
	var contextDocument struct {
		Release  string            `json:"release"`
		Services map[string]string `json:"services"`
	}
	if err := json.Unmarshal(contextReply.Body.Bytes(), &contextDocument); err != nil || contextDocument.Release != release || len(contextDocument.Services) != 4 {
		t.Fatalf("context=%s err=%v", contextReply.Body.String(), err)
	}
	for _, service := range []string{"graph", "tiles", "search", "postal"} {
		if contextDocument.Services[service] != base+"v1/sets/"+release+"/"+service+"/" {
			t.Fatalf("context service %s=%q", service, contextDocument.Services[service])
		}
	}

	postalReply := request(http.MethodGet, contextDocument.Services["postal"]+"123456", "", 200)
	if !bytes.Contains(postalReply.Body.Bytes(), []byte(compositionReleaseID)) {
		t.Fatal("postal pin missing")
	}
	request(http.MethodGet, contextDocument.Services["postal"]+"123456/geometry", "", 200)
	request(http.MethodGet, contextDocument.Services["search"]+"search?q=pin:123456", "", 200)
	request(http.MethodGet, contextDocument.Services["search"]+"search?q=lonlat:77.6,12.97", "", 200)
	request(http.MethodGet, contextDocument.Services["postal"]+"123456/neighbors?include_geometry=true&format=geojson&limit=16", "", 200)
	request(http.MethodGet, contextDocument.Services["postal"]+"123456?release_id=00000000-0000-4000-8000-000000000001", "", 409)
	request(http.MethodPost, contextDocument.Services["postal"]+"123456", "", 405)
	must(`UPDATE spatial.postal_codes SET status='unknown' WHERE release_id=$1 AND postal_code='123456'`, compositionReleaseID)
	request(http.MethodGet, contextDocument.Services["postal"]+"123456", "", 503)
	request(http.MethodGet, base+"v1/context", "", 503)
	must(`UPDATE spatial.postal_codes SET status='active' WHERE release_id=$1 AND postal_code='123456'`, compositionReleaseID)
	request(http.MethodGet, contextDocument.Services["postal"]+"123456", "", 200)
	var originalGeometry string
	if err := admin.QueryRow(ctx, `SELECT encode(public.ST_AsEWKB(canonical),'hex') FROM spatial.postal_boundaries WHERE release_id=$1 AND postal_code='123456'`, compositionReleaseID).Scan(&originalGeometry); err != nil {
		t.Fatal(err)
	}
	must(`UPDATE spatial.postal_boundaries SET canonical=public.ST_Translate(canonical,1e-12,0) WHERE release_id=$1 AND postal_code='123456'`, compositionReleaseID)
	request(http.MethodGet, contextDocument.Services["postal"]+"123456/geometry", "", 503)
	must(`UPDATE spatial.postal_boundaries SET canonical=public.ST_GeomFromEWKB(decode($2,'hex')) WHERE release_id=$1 AND postal_code='123456'`, compositionReleaseID, originalGeometry)
	must(`INSERT INTO spatial.postal_codes SELECT $1,(800000+g)::text,'active',false,false FROM generate_series(1,1000) g`, compositionReleaseID)
	if _, err := postalStore.Binding(ctx); err == nil {
		t.Fatal("oversized readiness model accepted")
	}
	must(`DELETE FROM spatial.postal_codes WHERE release_id=$1 AND postal_code>='800001'`, compositionReleaseID)
	request(http.MethodGet, contextDocument.Services["postal"]+"123456/geometry", "", 200)
	request(http.MethodGet, contextDocument.Services["postal"]+"resources", "", 404)
	tileReply := request(http.MethodGet, compositionPath(t, tiles.TileJSONURL()), "", http.StatusOK)
	if tileReply.Header().Get("X-Maps-Release") != release || !bytes.Contains(tileReply.Body.Bytes(), []byte("tiles")) {
		t.Fatalf("tile release/body mismatch headers=%v body=%s", tileReply.Header(), tileReply.Body.String())
	}
	searchReply := request(http.MethodGet, contextDocument.Services["search"]+"search?q=place:Meridian+Test+Cafe", "", http.StatusOK)
	var page discovery.Page
	if err := json.Unmarshal(searchReply.Body.Bytes(), &page); err != nil || page.Release.ID != compositionReleaseID || len(page.Features) == 0 || searchReply.Header().Get("X-Maps-Release") != release {
		t.Fatalf("search=%s err=%v", searchReply.Body.String(), err)
	}
	capabilities := request(http.MethodGet, contextDocument.Services["graph"]+"capabilities", "", http.StatusOK)
	if capabilities.Header().Get("X-Maps-Release") != release || !bytes.Contains(capabilities.Body.Bytes(), []byte(graphContext.ProfileGate)) {
		t.Fatalf("capabilities=%s", capabilities.Body.String())
	}
	var corpusDocument struct {
		Cases []routinggraph.ProfileCase `json:"cases"`
	}
	if err := json.Unmarshal(corpus, &corpusDocument); err != nil || len(corpusDocument.Cases) == 0 {
		t.Fatalf("corpus=%v cases=%d", err, len(corpusDocument.Cases))
	}
	directionsRequest := map[string]any{"locations": corpusDocument.Cases[0].Locations, "profile": corpusDocument.Cases[0].Profile, "exclude_ferries": corpusDocument.Cases[0].ExcludeFerries, "graph_release": graphContext.GraphRelease, "coverage_snapshot": graphContext.CoverageSnapshot, "profile_gate": graphContext.ProfileGate}
	directionsBody, err := json.Marshal(directionsRequest)
	if err != nil {
		t.Fatal(err)
	}
	directions := request(http.MethodPost, contextDocument.Services["graph"]+"directions", string(directionsBody), http.StatusOK)
	var result routing.DirectionSet
	if err := json.Unmarshal(directions.Body.Bytes(), &result); err != nil || len(result.Routes) == 0 || result.CoverageSnapshot != graphContext.CoverageSnapshot || result.ProfileGate != graphContext.ProfileGate || directions.Header().Get("X-Maps-Release") != release {
		t.Fatalf("directions=%s err=%v", directions.Body.String(), err)
	}

	// Revocation is a pool admission boundary, not a per-service fallback.
	r.mu.Lock()
	r.denied[release] = true
	r.mu.Unlock()
	for service, path := range map[string]string{"graph": contextDocument.Services["graph"] + "capabilities", "tiles": compositionPath(t, tiles.TileJSONURL()), "search": contextDocument.Services["search"] + "search?q=place:Meridian+Test+Cafe"} {
		if got := request(http.MethodGet, path, "", http.StatusServiceUnavailable); got.Header().Get("Cache-Control") != "no-store" {
			t.Fatalf("%s revocation cache contract lost", service)
		}
	}
	if os.Getenv("MAPS_RELEASE_MANAGED_STARTUP") == "owned-disposable" {
		compositionManagedProduct(t, admin, db, manifest, descriptors, payloads)
	}
	if os.Getenv("MAPS_RELEASE_WORKSPACE") == "owned-disposable" {
		if os.Getenv("MAPS_RELEASE_STARTUP") == "owned-disposable" {
			handler, setAdmission := compositionProduct(t, admin, db, manifest, descriptors, payloads)
			serveCompositionWorkspace(t, handler, r, release, base, setAdmission)
		} else {
			serveCompositionWorkspace(t, handler, r, release, base, nil)
		}
	}
}

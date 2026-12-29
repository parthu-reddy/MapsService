package releasebootstrap

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"go/ast"
	"go/parser"
	"go/token"
	"net/http"
	"net/http/httptest"
	"os"
	"slices"
	"strconv"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
)

const base = "/maps/api/v1/release/"

func sum(s string) string { h := sha256.Sum256([]byte(s)); return hex.EncodeToString(h[:]) }

// registry is a controllable publication over the real release pool.
type registry struct {
	mu      sync.Mutex
	current releases.Snapshot
	all     map[string]releases.Snapshot
}

func (r *registry) Current(ctx context.Context) (releases.Snapshot, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	return r.current, ctx.Err()
}
func (r *registry) Lookup(ctx context.Context, h string) (releases.Snapshot, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	s, ok := r.all[h]
	if !ok {
		return releases.Snapshot{}, releases.ErrGate
	}
	return s, ctx.Err()
}
func (r *registry) publish(s releases.Snapshot) {
	r.mu.Lock()
	defer r.mu.Unlock()
	// A set keeps the revision it was recorded with; only the publication's own revision moves.
	if _, ok := r.all[s.SHA256]; !ok {
		r.all[s.SHA256] = s
	}
	s.Revision = r.current.Revision + 1
	r.current = s
}

type fixture struct {
	registry *registry
	sets     []releases.Snapshot
	public   http.Handler
	down     atomic.Bool // the search backend stops answering its probe
	noRoutes atomic.Bool // the graph backend refuses its capabilities
}

func open(t *testing.T) *fixture {
	t.Helper()
	f := &fixture{registry: &registry{all: map[string]releases.Snapshot{}}}
	for _, name := range []string{"blue", "green"} {
		m := releases.Manifest{Version: 1, Name: name, Components: map[string]releases.Ref{}, SkewEvidenceSHA256: sum("review")}
		for _, k := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style", "profiles", "graph", "templates", "metadata", "bindings", "controls", "search", "poi"} {
			m.Components[k] = releases.Ref{Release: name + "_" + k, SHA256: sum(name + k)}
		}
		raw, _ := json.Marshal(m)
		f.sets = append(f.sets, releases.Snapshot{Revision: 1, SHA256: sum(string(raw)), Manifest: &m, Synthetic: true})
	}
	f.registry.publish(f.sets[0])
	manager, err := releasepool.New(f.registry, 24*time.Hour, 5*time.Second)
	if err != nil {
		t.Fatal(err)
	}
	for i, s := range f.sets {
		if i > 0 {
			f.registry.publish(s)
		}
		if err := manager.Warm(context.Background(), s.SHA256, f.backends(s)); err != nil {
			t.Fatal(err)
		}
	}
	f.registry.publish(f.sets[0])
	if f.public, err = manager.Handler(base); err != nil {
		t.Fatal(err)
	}
	return f
}

func (f *fixture) backends(s releases.Snapshot) map[string]releasepool.Backend {
	out := map[string]releasepool.Backend{}
	for service, kinds := range map[string][]string{"graph": {"graph", "profiles", "bindings", "controls"}, "tiles": {"tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"}, "search": {"search", "poi"}, "postal": {"coverage", "postal", "adjacency"}} {
		refs := map[string]releases.Ref{}
		for _, k := range kinds {
			refs[k] = s.Manifest.Components[k]
		}
		out[service] = releasepool.Backend{Components: refs, Probe: func(ctx context.Context) error {
			if service == "search" && f.down.Load() {
				return errors.New("private engine address")
			}
			return ctx.Err()
		}, Handler: http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.Header().Set("Content-Type", "application/json")
			if service != "graph" || r.URL.Path != "/capabilities" || f.noRoutes.Load() {
				w.WriteHeader(503)
				_, _ = w.Write([]byte(`{"error":{"code":"GRAPH_UNAVAILABLE","message":"private detail"}}`))
				return
			}
			_, _ = w.Write([]byte(routes(s.Manifest.Name)))
		})}
	}
	return out
}

func routes(set string) string {
	return `{"scope":"country_development","graph_release":"sha256:` + sum(set) + `","coverage_snapshot":"c","profile_gate":"p","production_admitted":false,"eta_model":"static_model","live_traffic":false,"departure_time":false,"ferry_exclusion":true,"modes":[{"profile":"car","available":true,"reason":"R"}]}`
}

// assets is a release.json of the real size: 42 files, as internal/mapassets writes it.
func assets(revision string) json.RawMessage {
	files := map[string]any{}
	for i := range 42 {
		files[fmt.Sprintf("glyphs/%d-%d.pbf", i*256, i*256+255)] = map[string]string{"sha256": sum(strconv.Itoa(i)), "content_type": "application/x-protobuf"}
	}
	raw, _ := json.Marshal(map[string]any{"version": 1, "revision": revision, "asset_url": "https://maps.example/assets/" + revision, "tilejson": "https://maps.example/public/" + sum("tiles") + "/basemap.json", "files": files, "synthetic": false, "production_admitted": true})
	return raw
}

// full is a server that has every section, as the national one does.
func (f *fixture) full() Config {
	return Config{Base: base, Public: f.public,
		SearchOptions: &SearchOptions{Version: 1, Scope: "country_development", SearchKind: "osm_addresses_places_and_pois", PostalDirectory: "unavailable", PostalBoundaries: "selected_original_source_development", PostalPointLookup: "country", PostalNeighbors: "exact"},
		Notices:       []Notice{{[]string{"graph", "search"}, "© OpenStreetMap contributors, ODbL 1.0", sum("osm")}, {[]string{"postal"}, "India PIN code boundaries, CC0 1.0", sum("pin")}},
		Assets:        func(context.Context) (json.RawMessage, error) { return assets(sum("assets")), nil }}
}

func mount(t *testing.T, c Config) http.Handler {
	t.Helper()
	h, err := New(c)
	if err != nil {
		t.Fatal(err)
	}
	return h
}

func ask(h http.Handler, method, target, etag string) *httptest.ResponseRecorder {
	w, r := httptest.NewRecorder(), httptest.NewRequest(method, target, nil)
	if etag != "" {
		r.Header.Set("If-None-Match", etag)
	}
	h.ServeHTTP(w, r)
	return w
}

func document(t *testing.T, w *httptest.ResponseRecorder) map[string]json.RawMessage {
	t.Helper()
	var v map[string]json.RawMessage
	if w.Code != 200 || json.Unmarshal(w.Body.Bytes(), &v) != nil {
		t.Fatalf("status %d: %s", w.Code, w.Body)
	}
	return v
}

func same(t *testing.T, name string, got, want []byte) {
	t.Helper()
	var a, b any
	if json.Unmarshal(got, &a) != nil || json.Unmarshal(want, &b) != nil {
		t.Fatalf("%s is not JSON: %s", name, got)
	}
	x, _ := json.Marshal(a)
	y, _ := json.Marshal(b)
	if string(x) != string(y) {
		t.Fatalf("%s\n got %s\nwant %s", name, x, y)
	}
}

func TestDocumentCarriesEverySection(t *testing.T) {
	f := open(t)
	c := f.full()
	w := ask(mount(t, c), "GET", base+"bootstrap", "")
	v := document(t, w)
	if string(v["version"]) != "1" || string(v["base"]) != strconv.Quote(base) {
		t.Fatal("identity", string(v["version"]), string(v["base"]))
	}
	same(t, "context", v["context"], ask(f.public, "GET", base+"v1/context", "").Body.Bytes())
	same(t, "route_capabilities", v["route_capabilities"], []byte(routes("blue")))
	options, _ := json.Marshal(c.SearchOptions)
	same(t, "search_options", v["search_options"], options)
	notices, _ := json.Marshal(map[string]any{"version": 1, "notices": c.Notices})
	same(t, "attribution", v["attribution"], notices)
	same(t, "assets", v["assets"], assets(sum("assets")))
	same(t, "features", v["features"], []byte(`{"map":{"available":true,"reason":"RELEASE_ACTIVE"},"routing":{"available":true,"reason":"RELEASE_ACTIVE"},"search":{"available":true,"reason":"RELEASE_ACTIVE"},"postal":{"available":true,"reason":"RELEASE_ACTIVE"},"editing":{"available":false,"reason":"DATA_RELEASE_UNAVAILABLE"},"terrain":{"available":false,"reason":"DATA_RELEASE_UNAVAILABLE"}}`))
	same(t, "suggest", v["suggest"], []byte(`{"available":false,"reason":"DATA_RELEASE_UNAVAILABLE"}`))
	c.Suggest = true
	indexed := document(t, ask(mount(t, c), "GET", base+"bootstrap", ""))
	same(t, "suggest", indexed["suggest"], []byte(`{"available":true,"reason":"RELEASE_ACTIVE"}`))
	contract(t, indexed)
	if n := w.Body.Len(); n > MaxBytes {
		t.Fatal("document exceeds the browser's bound", n)
	}
	if w.Header().Get("Content-Type") != "application/json" || w.Header().Get("X-Content-Type-Options") != "nosniff" || w.Header().Get("X-Request-ID") == "" {
		t.Fatal("headers", w.Header())
	}
}

// A server without a section says null; the key never disappears, so the browser reads one shape everywhere.
func TestAbsentSectionsAreNull(t *testing.T) {
	f := open(t)
	v := document(t, ask(mount(t, Config{Base: base, Public: f.public}), "GET", base+"bootstrap", ""))
	for _, k := range []string{"search_options", "attribution", "assets"} {
		if string(v[k]) != "null" {
			t.Fatal(k, string(v[k]))
		}
	}
	if !strings.Contains(string(v["features"]), `"map":{"available":true`) {
		t.Fatal("a set that serves its own tiles has a map", string(v["features"]))
	}
	contract(t, v)
}

func TestUnreadableAssetsNeverRefuseTheDocument(t *testing.T) {
	f := open(t)
	for name, read := range map[string]func(context.Context) (json.RawMessage, error){
		"failed":    func(context.Context) (json.RawMessage, error) { return nil, errors.New("private address") },
		"malformed": func(context.Context) (json.RawMessage, error) { return json.RawMessage(`{"version":`), nil },
	} {
		c := f.full()
		c.Assets = read
		v := document(t, ask(mount(t, c), "GET", base+"bootstrap", ""))
		if string(v["assets"]) != "null" || !strings.Contains(string(v["features"]), `"map":{"available":false,"reason":"DATA_RELEASE_UNAVAILABLE"}`) {
			t.Fatal(name, string(v["assets"]), string(v["features"]))
		}
		contract(t, v)
	}
}

func TestStrongETagAndNotModified(t *testing.T) {
	f := open(t)
	h := mount(t, f.full())
	first := ask(h, "GET", base+"bootstrap", "")
	etag := first.Header().Get("ETag")
	if first.Code != 200 || etag != `"`+sum(first.Body.String())+`"` || first.Header().Get("Cache-Control") != "no-cache" {
		t.Fatal("validator", first.Code, etag, first.Header())
	}
	for _, sent := range []string{etag, "W/" + etag, `"other", ` + etag, "*"} {
		w := ask(h, "GET", base+"bootstrap", sent)
		if w.Code != 304 || w.Body.Len() != 0 || w.Header().Get("ETag") != etag || w.Header().Get("Cache-Control") != "no-cache" {
			t.Fatal(sent, w.Code, w.Body, w.Header())
		}
	}
	if w := ask(h, "GET", base+"bootstrap", `"`+sum("other")+`"`); w.Code != 200 {
		t.Fatal("stale validator", w.Code)
	}
}

func TestFollowsAReleaseSwitch(t *testing.T) {
	f := open(t)
	h := mount(t, f.full())
	before := ask(h, "GET", base+"bootstrap", "")
	etag := before.Header().Get("ETag")
	f.registry.publish(f.sets[1])
	after := ask(h, "GET", base+"bootstrap", etag)
	v := document(t, after)
	if after.Header().Get("ETag") == etag || !strings.Contains(string(v["context"]), f.sets[1].SHA256) || strings.Contains(after.Body.String(), f.sets[0].SHA256) {
		t.Fatal("still the old release", string(v["context"]))
	}
	// The capabilities are the same set's, never the other's.
	same(t, "route_capabilities", v["route_capabilities"], []byte(routes("green")))
	f.registry.publish(f.sets[0])
	if w := ask(h, "GET", base+"bootstrap", ""); !strings.Contains(w.Body.String(), f.sets[0].SHA256) {
		t.Fatal("rollback not followed", w.Body)
	}
}

func TestRefusals(t *testing.T) {
	f := open(t)
	h := mount(t, f.full())
	for _, r := range [][2]string{{"POST", ""}, {"HEAD", ""}, {"GET", "?release=x"}, {"GET", "?"}} {
		w := ask(h, r[0], base+"bootstrap"+r[1], "")
		if w.Code != 400 || !strings.Contains(w.Body.String(), "MALFORMED_REQUEST") || w.Header().Get("Cache-Control") != "no-store" || w.Header().Get("ETag") != "" {
			t.Fatal(r, w.Code, w.Body, w.Header())
		}
	}
	refused := func(name string) {
		t.Helper()
		w := ask(h, "GET", base+"bootstrap", "*")
		var v struct{ Code, Remedy string }
		if w.Code != 503 || json.Unmarshal(w.Body.Bytes(), &v) != nil || v.Code != "RELEASE_UNAVAILABLE" || v.Remedy == "" || w.Header().Get("Cache-Control") != "no-store" || w.Header().Get("ETag") != "" || strings.Contains(w.Body.String(), "private") {
			t.Fatal(name, w.Code, w.Body, w.Header())
		}
	}
	f.down.Store(true)
	refused("backend down")
	if want := ask(f.public, "GET", base+"v1/context", ""); want.Code != 503 {
		t.Fatal("the context endpoint must refuse too", want.Code)
	}
	f.down.Store(false)
	f.noRoutes.Store(true)
	refused("no route capabilities")
	f.noRoutes.Store(false)
	document(t, ask(h, "GET", base+"bootstrap", ""))
	big := f.full()
	big.Notices[0].Text = strings.Repeat("x", MaxBytes)
	h = mount(t, big)
	refused("over the bound")
	// Every refusal the context endpoint gives passes through unchanged.
	for status, code := range map[int]string{409: "RELEASE_RELOAD_REQUIRED", 429: "RELEASE_BUSY", 503: "RELEASE_UNAVAILABLE"} {
		c := f.full()
		c.Public = http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(status)
			_, _ = w.Write([]byte(`{"code":"` + code + `","remedy":"Reload."}`))
		})
		if w := ask(mount(t, c), "GET", base+"bootstrap", ""); w.Code != status || !strings.Contains(w.Body.String(), code) || w.Header().Get("Cache-Control") != "no-store" {
			t.Fatal(status, w.Code, w.Body)
		}
	}
}

func TestInvalidConfigurationIsRefused(t *testing.T) {
	f := open(t)
	for name, mutate := range map[string]func(*Config){
		"base":   func(c *Config) { c.Base = "relative" },
		"public": func(c *Config) { c.Public = nil },
	} {
		c := f.full()
		mutate(&c)
		if _, err := New(c); err == nil {
			t.Fatal(name, "accepted")
		}
	}
}

func TestHTTPAssetsReadsOnceAndRejectsAnotherRelease(t *testing.T) {
	revision := sum("assets")
	var calls atomic.Int32
	var mode atomic.Value
	mode.Store("down")
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		calls.Add(1)
		if r.URL.Path != "/assets/"+revision+"/release.json" {
			t.Error("path", r.URL.Path)
		}
		w.Header().Set("Content-Type", "application/json")
		switch mode.Load() {
		case "down":
			w.WriteHeader(503)
		case "redirect":
			http.Redirect(w, r, "https://other.example/", 302)
		case "other":
			_, _ = w.Write(assets(sum("other")))
		case "large":
			_, _ = w.Write([]byte(strings.Repeat(" ", MaxBytes+1)))
		default:
			_, _ = w.Write(assets(revision))
		}
	}))
	defer server.Close()
	read, err := HTTPAssets(server.URL, revision)
	if err != nil {
		t.Fatal(err)
	}
	for _, m := range []string{"down", "redirect", "other", "large"} {
		mode.Store(m)
		if raw, err := read(context.Background()); err == nil {
			t.Fatal(m, "accepted", len(raw))
		}
	}
	// A failure is not kept: the next read succeeds, and that answer is then kept.
	mode.Store("good")
	before := calls.Load()
	for range 3 {
		raw, err := read(context.Background())
		if err != nil {
			t.Fatal(err)
		}
		same(t, "assets", raw, assets(revision))
	}
	if calls.Load() != before+1 {
		t.Fatal("an immutable document was read again", calls.Load()-before)
	}
	for _, bad := range [][2]string{{"ftp://assets:8793", revision}, {"http://u:p@assets", revision}, {"http://assets/x", revision}, {"http://assets", "x"}} {
		if _, err := HTTPAssets(bad[0], bad[1]); err == nil {
			t.Fatal(bad, "accepted")
		}
	}
}

// contract holds a served document to the published schema's keys, section by section.
func contract(t *testing.T, v map[string]json.RawMessage) {
	t.Helper()
	raw, err := os.ReadFile("../../contracts/openapi/maps-v1.json")
	if err != nil {
		t.Fatal(err)
	}
	type schema struct {
		Ref        string            `json:"$ref"`
		Extra      any               `json:"additionalProperties"`
		Required   []string          `json:"required"`
		Properties map[string]schema `json:"properties"`
		OneOf      []schema          `json:"oneOf"`
	}
	var spec struct {
		Components struct{ Schemas map[string]schema }
	}
	if err := json.Unmarshal(raw, &spec); err != nil {
		t.Fatal(err)
	}
	var check func(string, schema, json.RawMessage)
	check = func(path string, s schema, raw json.RawMessage) {
		if len(s.OneOf) == 2 && s.OneOf[0].Ref == "" && s.OneOf[1].Ref != "" { // null or one object
			if string(raw) == "null" {
				return
			}
			s = s.OneOf[1]
		}
		if s.Ref != "" {
			s = spec.Components.Schemas[strings.TrimPrefix(s.Ref, "#/components/schemas/")]
		}
		if s.Properties == nil {
			return
		}
		var got map[string]json.RawMessage
		if json.Unmarshal(raw, &got) != nil || got == nil {
			t.Fatalf("%s is not an object: %s", path, raw)
		}
		for _, k := range s.Required {
			if _, ok := got[k]; !ok {
				t.Fatal("missing", path+"."+k)
			}
		}
		for k, value := range got {
			p, known := s.Properties[k]
			if !known && s.Extra == false {
				t.Fatal("undeclared", path+"."+k)
			}
			check(path+"."+k, p, value)
		}
	}
	document, _ := json.Marshal(v)
	if _, ok := spec.Components.Schemas["ReleaseBootstrap"]; !ok {
		t.Fatal("ReleaseBootstrap is not in the contract")
	}
	check("bootstrap", spec.Components.Schemas["ReleaseBootstrap"], document)
}

func TestDocumentMatchesTheContract(t *testing.T) {
	f := open(t)
	contract(t, document(t, ask(mount(t, f.full()), "GET", base+"bootstrap", "")))
}

// Each release server mounts this package's handler at "bootstrap" and writes no such document of its own.
func TestEveryReleaseServerMountsThisHandler(t *testing.T) {
	for _, path := range []string{"../nationalrelease/server.go", "../regionalmap/regional.go", "../releasestartup/engineering.go"} {
		file, err := parser.ParseFile(token.NewFileSet(), path, nil, 0)
		if err != nil {
			t.Fatal(err)
		}
		built, mounts := 0, []string{}
		ast.Inspect(file, func(n ast.Node) bool {
			call, ok := n.(*ast.CallExpr)
			if !ok {
				return true
			}
			selector, ok := call.Fun.(*ast.SelectorExpr)
			if !ok {
				if len(call.Args) > 0 && names(call.Args[0], "bootstrap") {
					mounts = append(mounts, "local helper")
				}
				return true
			}
			if x, ok := selector.X.(*ast.Ident); ok && x.Name == "releasebootstrap" && selector.Sel.Name == "New" {
				built++
			}
			if len(call.Args) > 0 && names(call.Args[0], "bootstrap") {
				mounts = append(mounts, selector.Sel.Name)
			}
			return true
		})
		if built != 1 || !slices.Equal(mounts, []string{"Handle"}) {
			t.Error(path, "builds", built, "mounts", mounts)
		}
	}
}

func names(e ast.Expr, name string) bool {
	found := false
	ast.Inspect(e, func(n ast.Node) bool {
		if l, ok := n.(*ast.BasicLit); ok && l.Value == strconv.Quote(name) {
			found = true
		}
		return true
	})
	return found
}

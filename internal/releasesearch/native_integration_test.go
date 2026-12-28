//go:build integration

package releasesearch

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httptest"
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
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/searchindex"
)

const blueID = "00000000-0000-4000-8000-000000001301"
const greenID = "00000000-0000-4000-8000-000000001302"

type registry struct {
	mu      sync.Mutex
	current releases.Snapshot
	sets    map[string]releases.Snapshot
	denied  map[string]bool
}

func (r *registry) Current(ctx context.Context) (releases.Snapshot, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	return r.current, ctx.Err()
}
func (r *registry) Lookup(ctx context.Context, h string) (releases.Snapshot, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	s, ok := r.sets[h]
	if !ok || r.denied[h] {
		return s, releases.ErrGate
	}
	return s, ctx.Err()
}
func (r *registry) publish(h string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	rev := r.current.Revision + 1
	r.current = r.sets[h]
	r.current.Revision = rev
}

type spec struct {
	Manifest    releases.Manifest
	Descriptors map[string][]byte
	ReadRelease string
}
type recovery struct {
	Specs    []spec
	Bodies   map[string]string
	Bindings map[string]discovery.Binding
}

func writeJSON(t *testing.T, name string, v any) {
	t.Helper()
	raw, e := json.MarshalIndent(v, "", "  ")
	if e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile("/results/"+name, append(raw, '\n'), 0600); e != nil {
		t.Fatal(e)
	}
}
func read(t *testing.T, p string) []byte {
	t.Helper()
	v, e := os.ReadFile(p)
	if e != nil {
		t.Fatal(e)
	}
	return v
}
func fixture(t *testing.T, seed bool) (context.Context, *pgx.Conn, *pgxpool.Pool, *os.Root, searchindex.Manifest) {
	t.Helper()
	if os.Getenv("MAPS_RELEASE_SEARCH_FIXTURE") != "owned-disposable" {
		t.Fatal("use python3 scripts/releasesearch/probe.py")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 150*time.Second)
	t.Cleanup(cancel)
	admin, e := pgx.Connect(ctx, "host=/var/run/postgresql user=nominatim dbname=maps sslmode=disable")
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() { admin.Close(context.Background()) })
	must := func(sql string, args ...any) {
		t.Helper()
		if _, e := admin.Exec(ctx, sql, args...); e != nil {
			t.Fatal(e)
		}
	}
	root, e := os.OpenRoot("/candidate")
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() { root.Close() })
	m, e := searchindex.Verify(ctx, root)
	if e != nil {
		t.Fatal(e)
	}
	if seed {
		if e = database.Bootstrap(ctx, admin); e != nil {
			t.Fatal(e)
		}
		if _, e = database.Migrate(ctx, admin); e != nil {
			t.Fatal(e)
		}
		if _, e = database.Fixtures(ctx, admin, true); e != nil {
			t.Fatal(e)
		}
		must(`GRANT maps_spatial TO "www-data"`)
		acquired, e := os.OpenRoot("/acquired")
		if e != nil {
			t.Fatal(e)
		}
		defer acquired.Close()
		input, e := ingestion.ValidateOSM(ctx, acquired, read(t, "/acquired/source-manifest.json"), read(t, "/acquired/osm-config.json"))
		if e != nil {
			t.Fatal(e)
		}
		for _, id := range []string{blueID, greenID} {
			must(`INSERT INTO spatial.postal_releases VALUES($1,'IN','synthetic',$1,$1,$1,true,true)`, id)
			coverage := `{"type":"MultiPolygon","coordinates":[[[[77.59,12.97],[77.62,12.97],[77.62,12.99],[77.59,12.99],[77.59,12.97]]]]}`
			if id == greenID {
				coverage = `{"type":"MultiPolygon","coordinates":[[[[77.605,12.97],[77.62,12.97],[77.62,12.99],[77.605,12.99],[77.605,12.97]]]]}`
			}
			must(`INSERT INTO spatial.postal_coverage VALUES($1,'fixture','product_supported',public.ST_SetSRID(public.ST_GeomFromGeoJSON($2),4326))`, id, coverage)
			if e := discovery.BuildCandidate(ctx, admin, id, id, input, root); e != nil {
				t.Fatal(e)
			}
		}
	}
	pool, e := pgxpool.New(ctx, "host=/var/run/postgresql user=www-data dbname=maps sslmode=disable pool_max_conns=2")
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(pool.Close)
	return ctx, admin, pool, root, m
}
func store(t *testing.T, pool *pgxpool.Pool, id, index string) *discovery.Store {
	t.Helper()
	s, e := discovery.New(pool, id, index, bytes.Repeat([]byte{47}, 32))
	if e != nil {
		t.Fatal(e)
	}
	return s
}
func config(t *testing.T, ctx context.Context, pool *pgxpool.Pool, root *os.Root, index searchindex.Manifest, id, name string) Config {
	t.Helper()
	s := store(t, pool, id, index.Release)
	binding, e := s.Binding(ctx)
	if e != nil {
		t.Fatal(e)
	}
	c := Config{Store: s, Native: discovery.Native{Root: root, Expected: index.Release}, Descriptors: map[string][]byte{}, Manifest: releases.Manifest{Version: 1, Name: name, Components: map[string]releases.Ref{}, SkewEvidenceSHA256: digest.Hex([]byte("explicit synthetic coverage skew review"))}}
	for _, k := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style", "profiles", "graph", "templates", "metadata", "bindings", "controls", "search", "poi"} {
		c.Manifest.Components[k] = releases.Ref{Release: name + "_" + k, SHA256: digest.Hex([]byte(name + "_" + k))}
	}
	for k, payload := range map[string]any{"search": index, "poi": binding} {
		raw, _ := json.Marshal(payload)
		a := releases.Artifact{Version: 1, Kind: k, Release: name + "_" + k, PayloadSHA256: digest.Hex(raw), Requires: map[string]releases.Ref{"search_source": c.Manifest.Components["search_source"], "coverage": c.Manifest.Components["coverage"]}}
		setDescriptor(&c, k, a)
	}
	return c
}
func setDescriptor(c *Config, k string, a releases.Artifact) {
	raw, _ := json.Marshal(a)
	c.Descriptors[k] = raw
	c.Manifest.Components[k] = releases.Ref{Release: a.Release, SHA256: digest.Hex(raw)}
}
func copyConfig(c Config) Config {
	raw, _ := json.Marshal(spec{c.Manifest, c.Descriptors, ""})
	var s spec
	_ = json.Unmarshal(raw, &s)
	c.Manifest = s.Manifest
	c.Descriptors = s.Descriptors
	return c
}
func warm(t *testing.T, ctx context.Context, m *releasepool.Manager, r *registry, c Config) *Adapter {
	t.Helper()
	a, e := New(ctx, c)
	if e != nil {
		t.Fatal(e)
	}
	r.sets[a.Release()] = releases.Snapshot{Revision: 1, SHA256: a.Release(), Manifest: &c.Manifest, Synthetic: true}
	backends := map[string]releasepool.Backend{"search": a.Backend()}
	for service, kinds := range map[string][]string{"graph": {"graph", "profiles", "bindings", "controls"}, "tiles": {"tiles", "tile_schema", "style", "glyphs", "sprite_json", "sprite_png"}} {
		refs := map[string]releases.Ref{}
		for _, k := range kinds {
			refs[k] = c.Manifest.Components[k]
		}
		backends[service] = releasepool.Backend{Components: refs, Probe: func(ctx context.Context) error { return ctx.Err() }, Handler: http.NotFoundHandler()}
	}
	if e = m.Warm(ctx, a.Release(), backends); e != nil {
		t.Fatal(e)
	}
	return a
}
func request(t *testing.T, h http.Handler, method, path string, status int) *httptest.ResponseRecorder {
	t.Helper()
	req := httptest.NewRequest(method, path, nil)
	req.Host = "hostile.invalid"
	req.Header.Set("Cookie", "fixture-secret=private")
	req.Header.Set("Authorization", "Bearer private-canary")
	w := httptest.NewRecorder()
	h.ServeHTTP(w, req)
	if w.Code != status || w.Header().Get("Cache-Control") != "no-store" || w.Header().Get("Set-Cookie") != "" || bytes.Contains(w.Body.Bytes(), []byte("private-canary")) || bytes.Contains(w.Body.Bytes(), []byte("hostile.invalid")) {
		t.Fatalf("%s %s: got %d want %d: %s", method, path, w.Code, status, w.Body.String())
	}
	return w
}
func page(t *testing.T, w *httptest.ResponseRecorder) discovery.Page {
	t.Helper()
	var p discovery.Page
	if e := json.Unmarshal(w.Body.Bytes(), &p); e != nil {
		t.Fatal(e)
	}
	return p
}

func TestNativeReleaseSearch(t *testing.T) {
	ctx, admin, pool, root, index := fixture(t, true)
	blue := config(t, ctx, pool, root, index, blueID, "blue")
	green := config(t, ctx, pool, root, index, greenID, "green")
	rec := recovery{Specs: []spec{{blue.Manifest, blue.Descriptors, blueID}, {green.Manifest, green.Descriptors, greenID}}, Bodies: map[string]string{}, Bindings: map[string]discovery.Binding{}}
	for _, id := range []string{blueID, greenID} {
		b, e := store(t, pool, id, index.Release).Binding(ctx)
		if e != nil {
			t.Fatal(e)
		}
		rec.Bindings[id] = b
	}
	t.Run("DescriptorPayloadDependenciesAndSnapshotIdentity", func(t *testing.T) {
		for _, fault := range []string{"search_payload", "poi_payload", "dependency", "descriptor_hash", "unknown_field", "wrong_read_model", "wrong_native_index", "missing"} {
			t.Run(fault, func(t *testing.T) {
				c := copyConfig(blue)
				var a releases.Artifact
				_ = json.Unmarshal(c.Descriptors["search"], &a)
				switch fault {
				case "search_payload":
					a.PayloadSHA256 = strings.Repeat("0", 64)
					setDescriptor(&c, "search", a)
				case "poi_payload":
					_ = json.Unmarshal(c.Descriptors["poi"], &a)
					a.PayloadSHA256 = strings.Repeat("0", 64)
					setDescriptor(&c, "poi", a)
				case "dependency":
					a.Requires["coverage"] = green.Manifest.Components["coverage"]
					setDescriptor(&c, "search", a)
				case "descriptor_hash":
					c.Descriptors["search"] = append(c.Descriptors["search"], ' ')
				case "unknown_field":
					c.Descriptors["search"] = bytes.Replace(c.Descriptors["search"], []byte(`"version":1`), []byte(`"version":1,"private":true`), 1)
					ref := c.Manifest.Components["search"]
					ref.SHA256 = digest.Hex(c.Descriptors["search"])
					c.Manifest.Components["search"] = ref
				case "wrong_read_model":
					c.Store = green.Store
				case "wrong_native_index":
					c.Native.Expected = "sha256:" + strings.Repeat("0", 64)
				case "missing":
					delete(c.Descriptors, "poi")
				}
				if _, e := New(ctx, c); e == nil {
					t.Fatal("bad binding accepted")
				}
			})
		}
	})
	t.Run("NativeSearchReverseDetailsPOIsRetainSetAcrossSwitch", func(t *testing.T) {
		for _, base := range []string{"/", "/maps-service/"} {
			t.Run(strings.Trim(base, "/"), func(t *testing.T) {
				r := &registry{sets: map[string]releases.Snapshot{}, denied: map[string]bool{}}
				m, e := releasepool.New(r, time.Hour, 30*time.Second)
				if e != nil {
					t.Fatal(e)
				}
				a := warm(t, ctx, m, r, blue)
				b := warm(t, ctx, m, r, green)
				r.publish(a.Release())
				lease, e := m.Acquire(ctx, "")
				if e != nil {
					t.Fatal(e)
				}
				defer lease.Close()
				h, e := m.Handler(base)
				if e != nil {
					t.Fatal(e)
				}
				prefix := func(a *Adapter) string { return base + "v1/sets/" + a.Release() + "/search" }
				query := "/search?q=place:Meridian+Test+Cafe"
				old := request(t, h, "GET", prefix(a)+query, 200)
				p := page(t, old)
				if p.Release.ID != blueID || len(p.Features) == 0 || p.Features[0].Name == nil || *p.Features[0].Name != "Meridian Test Cafe" {
					t.Fatal(old.Body.String())
				}
				r.publish(b.Release())
				active := request(t, h, "GET", base+"v1/context", 200)
				if !bytes.Contains(active.Body.Bytes(), []byte(b.Release())) {
					t.Fatal(active.Body.String())
				}
				new := request(t, h, "GET", prefix(b)+query, 200)
				np := page(t, new)
				if np.Release.ID != greenID || len(np.Features) != 0 {
					t.Fatal(new.Body.String())
				}
				again := request(t, h, "GET", prefix(a)+query, 200)
				if !bytes.Equal(again.Body.Bytes(), old.Body.Bytes()) || again.Header().Get("X-Maps-Release") != a.Release() {
					t.Fatal("old search bytes changed")
				}
				w := httptest.NewRecorder()
				lease.Serve(w, httptest.NewRequest("GET", query, nil), "search")
				if w.Code != 200 || !bytes.Equal(w.Body.Bytes(), old.Body.Bytes()) {
					t.Fatal("inflight search changed", w.Code)
				}
				for _, suffix := range []string{"/reverse?lon=77.6&lat=12.98", "/features/osm:node:101", "/pois?category=amenity:cafe&bbox=77.59,12.97,77.62,12.99&limit=50"} {
					out := request(t, h, "GET", prefix(a)+suffix, 200)
					if page(t, out).Release.ID != blueID {
						t.Fatal(out.Body.String())
					}
					rec.Bodies[blueID+"|"+suffix] = digest.Hex(out.Body.Bytes())
				}
				request(t, h, "GET", prefix(b)+"/reverse?lon=77.6&lat=12.98", 422)
				request(t, h, "GET", prefix(b)+"/features/osm:node:101", 422)
				for _, a := range []*Adapter{a, b} {
					out := request(t, h, "GET", prefix(a)+"/features/osm:node:102", 200)
					id := page(t, out).Release.ID
					rec.Bodies[id+"|/features/osm:node:102"] = digest.Hex(out.Body.Bytes())
				}
				pois := "/pois?category=amenity:cafe&bbox=77.59,12.97,77.62,12.99&limit=1"
				cursor := page(t, request(t, h, "GET", prefix(a)+pois, 200)).Next
				if cursor == nil {
					t.Fatal("no cursor")
				}
				request(t, h, "GET", prefix(b)+pois+"&cursor="+*cursor, 409)
				for suffix, status := range map[string]int{"/api/v1/search?q=x": 404, "/private": 404, "/search?q=content:private": 503, "/search?q=x&q=y": 400, "/search?q=x&native_url=http://evil": 400, "/search?q=" + strings.Repeat("x", 129): 422} {
					request(t, h, "GET", prefix(a)+suffix, status)
				}
				if out := request(t, h, "GET", prefix(a)+"/suggest?q=caf", 503); !bytes.Contains(out.Body.Bytes(), []byte("SUGGEST_UNAVAILABLE")) {
					t.Fatal("this backend holds no type-ahead index", out.Body.String())
				}
				request(t, h, "POST", prefix(a)+query, 405)
				head := request(t, h, "HEAD", prefix(a)+query, 200)
				if head.Body.Len() != 0 {
					t.Fatal("HEAD body")
				}
				rec.Bodies[blueID+"|"+query] = digest.Hex(old.Body.Bytes())
				rec.Bodies[greenID+"|"+query] = digest.Hex(new.Body.Bytes())
				c := copyConfig(blue)
				frozen, e := New(ctx, c)
				if e != nil {
					t.Fatal(e)
				}
				delete(c.Manifest.Components, "search")
				c.Descriptors["poi"][0] = '!'
				backend := frozen.Backend()
				delete(backend.Components, "search")
				if len(frozen.Backend().Components) != 2 || frozen.Backend().Probe(ctx) != nil {
					t.Fatal("mutable caller references")
				}
				frozen.Backend().Close()
				frozen.Backend().Close()
				if frozen.Backend().Probe(ctx) == nil {
					t.Fatal("closed probe")
				}
				request(t, frozen.Backend().Handler, "GET", "/search?q=x", 503)
				r.denied[a.Release()] = true
				request(t, h, "GET", prefix(a)+query, 503)
				delete(r.denied, a.Release())
				cancelled, cancel := context.WithCancel(ctx)
				cancel()
				if _, e := m.Acquire(cancelled, a.Release()); e == nil {
					t.Fatal("cancelled acquire")
				}
				if a.Backend().Probe(cancelled) == nil {
					t.Fatal("cancelled probe")
				}
				request(t, h, "GET", prefix(b)+query, 200)
			})
		}
	})
	t.Run("ReadModelInclusiveRowByteBudgetsAndCoverageIdentity", func(t *testing.T) {
		must := func(sql string, args ...any) {
			t.Helper()
			if _, e := admin.Exec(ctx, sql, args...); e != nil {
				t.Fatal(e)
			}
		}
		original := rec.Bindings[blueID]
		for _, n := range []int{999, 1000, 1001} {
			must(`INSERT INTO spatial.discovery_features SELECT release_id,'osm:node:'||(50000+g),'node',(50000+g)::text,name,category,names,address,poi,geometry_status,canonical FROM spatial.discovery_features CROSS JOIN generate_series(1,$2::int) g WHERE release_id=$1 AND feature_id='osm:node:101'`, blueID, n-original.Rows)
			b, e := blue.Store.Binding(ctx)
			if n <= 1000 && (e != nil || b.Rows != n) {
				t.Fatal("inclusive row budget", n, b.Rows, e)
			}
			if n > 1000 && e == nil {
				t.Fatal("row overflow accepted")
			}
			must(`DELETE FROM spatial.discovery_features WHERE release_id=$1 AND osm_id::numeric>50000`, blueID)
		}
		must(`UPDATE spatial.discovery_features SET name='' WHERE release_id=$1 AND feature_id='osm:node:101'`, blueID)
		var baseBytes int
		// Independent array encoding includes two brackets and two delimiter
		// bytes per gap; subtract those rather than repeating the binding SUM.
		if e := admin.QueryRow(ctx, `SELECT octet_length(jsonb_agg((to_jsonb(f)-'canonical') || jsonb_build_object('canonical_ewkb',encode(public.ST_AsEWKB(f.canonical),'hex')) ORDER BY feature_id)::text)-2-2*(count(*)-1) FROM spatial.discovery_features f WHERE release_id=$1`, blueID).Scan(&baseBytes); e != nil {
			t.Fatal(e)
		}
		for _, n := range []int{(1 << 20) - 1, 1 << 20, (1 << 20) + 1} {
			must(`UPDATE spatial.discovery_features SET name=repeat('x',$2) WHERE release_id=$1 AND feature_id='osm:node:101'`, blueID, n-baseBytes)
			_, e := blue.Store.Binding(ctx)
			if n <= 1<<20 && e != nil {
				t.Fatal("inclusive byte budget", n, e)
			}
			if n > 1<<20 && e == nil {
				t.Fatal("byte overflow accepted")
			}
		}
		must(`UPDATE spatial.discovery_features SET name='Meridian Test Cafe' WHERE release_id=$1 AND feature_id='osm:node:101'`, blueID)
		var coverage string
		if e := admin.QueryRow(ctx, `SELECT encode(public.ST_AsEWKB(coverage),'hex') FROM spatial.discovery_releases WHERE id=$1`, blueID).Scan(&coverage); e != nil {
			t.Fatal(e)
		}
		must(`UPDATE spatial.discovery_releases SET coverage=public.ST_Translate(coverage,0.0001,0) WHERE id=$1`, blueID)
		changed, e := blue.Store.Binding(ctx)
		if e != nil || changed.SHA256 == original.SHA256 {
			t.Fatal("coverage omitted from fingerprint")
		}
		must(`UPDATE spatial.discovery_releases SET coverage=public.ST_GeomFromEWKB(decode($2,'hex')) WHERE id=$1`, blueID, coverage)
		restored, e := blue.Store.Binding(ctx)
		if e != nil || restored.SHA256 != original.SHA256 {
			t.Fatal("exact model restoration", e)
		}
		var featureEWKB string
		if e := admin.QueryRow(ctx, `SELECT encode(public.ST_AsEWKB(canonical),'hex') FROM spatial.discovery_features WHERE release_id=$1 AND feature_id='osm:node:101'`, blueID).Scan(&featureEWKB); e != nil {
			t.Fatal(e)
		}
		must(`UPDATE spatial.discovery_features SET canonical=public.ST_SetSRID(public.ST_MakePoint(0.0000000000000001,0.0000000000000001),4326) WHERE release_id=$1 AND feature_id='osm:node:101'`, blueID)
		fineA, e := blue.Store.Binding(ctx)
		if e != nil {
			t.Fatal(e)
		}
		must(`UPDATE spatial.discovery_features SET canonical=public.ST_SetSRID(public.ST_MakePoint(0.0000000000000002,0.0000000000000001),4326) WHERE release_id=$1 AND feature_id='osm:node:101'`, blueID)
		fineB, e := blue.Store.Binding(ctx)
		must(`UPDATE spatial.discovery_features SET canonical=public.ST_GeomFromEWKB(decode($2,'hex')) WHERE release_id=$1 AND feature_id='osm:node:101'`, blueID, featureEWKB)
		if e != nil || fineA.SHA256 == fineB.SHA256 {
			t.Fatal("fine feature geometry disappeared from read-model identity", e)
		}
		wrong := store(t, pool, blueID, "sha256:"+strings.Repeat("0", 64))
		if _, e = wrong.Binding(ctx); e == nil {
			t.Fatal("wrong index read model accepted")
		}
	})
	t.Run("ReadModelAndNativeMarkerDriftFailClosedRecoverIndependently", func(t *testing.T) {
		a, e := New(ctx, blue)
		if e != nil {
			t.Fatal(e)
		}
		b, e := New(ctx, green)
		if e != nil {
			t.Fatal(e)
		}
		must := func(sql string, args ...any) {
			t.Helper()
			if _, e := admin.Exec(ctx, sql, args...); e != nil {
				t.Fatal(e)
			}
		}
		must(`UPDATE spatial.discovery_features SET name='tampered' WHERE release_id=$1 AND feature_id='osm:node:101'`, blueID)
		if a.Backend().Probe(ctx) == nil || b.Backend().Probe(ctx) != nil {
			t.Fatal("read-model drift isolation")
		}
		request(t, a.Backend().Handler, "GET", "/features/osm:node:101", 503)
		must(`UPDATE spatial.discovery_features SET name='Meridian Test Cafe' WHERE release_id=$1 AND feature_id='osm:node:101'`, blueID)
		if a.Backend().Probe(ctx) != nil {
			t.Fatal("restored model unavailable")
		}
		native, e := pgx.Connect(ctx, "host=/var/run/postgresql user=nominatim dbname=nominatim sslmode=disable")
		if e != nil {
			t.Fatal(e)
		}
		defer native.Close(context.Background())
		if _, e = native.Exec(ctx, `UPDATE maps_search_release SET index_release=$1 WHERE singleton`, "sha256:"+strings.Repeat("0", 64)); e != nil {
			t.Fatal(e)
		}
		if a.Backend().Probe(ctx) == nil {
			t.Fatal("wrong native marker accepted")
		}
		request(t, a.Backend().Handler, "GET", "/search?q=place:Meridian+Test+Cafe", 503)
		request(t, a.Backend().Handler, "GET", "/features/osm:node:101", 503)
		request(t, a.Backend().Handler, "GET", "/search?q=x&q=y", 400)
		request(t, a.Backend().Handler, "GET", "/search?q="+strings.Repeat("x", 129), 422)
		if _, e = native.Exec(ctx, `UPDATE maps_search_release SET index_release=$1 WHERE singleton`, index.Release); e != nil {
			t.Fatal(e)
		}
		if a.Backend().Probe(ctx) != nil {
			t.Fatal("native recovery failed")
		}
		conn, e := pool.Acquire(ctx)
		if e != nil {
			t.Fatal(e)
		}
		defer conn.Release()
		if _, e = conn.Exec(ctx, `UPDATE spatial.discovery_features SET name='illegal' WHERE release_id=$1`, blueID); e == nil {
			t.Fatal("runtime write accepted")
		}
	})
	writeJSON(t, "recovery.json", rec)
}

func TestNativeReleaseSearchRecovery(t *testing.T) {
	ctx, _, pool, root, index := fixture(t, false)
	var rec recovery
	if e := json.Unmarshal(read(t, "/results/recovery.json"), &rec); e != nil {
		t.Fatal(e)
	}
	for _, s := range rec.Specs {
		c := Config{Manifest: s.Manifest, Descriptors: s.Descriptors, Store: store(t, pool, s.ReadRelease, index.Release), Native: discovery.Native{Root: root, Expected: index.Release}}
		a, e := New(ctx, c)
		if e != nil {
			t.Fatal(e)
		}
		binding, e := c.Store.Binding(ctx)
		want, _ := json.Marshal(rec.Bindings[s.ReadRelease])
		got, _ := json.Marshal(binding)
		if e != nil || !bytes.Equal(got, want) {
			t.Fatal("binding changed after actual restart")
		}
		for key, hash := range rec.Bodies {
			parts := strings.SplitN(key, "|", 2)
			if parts[0] != s.ReadRelease {
				continue
			}
			out := request(t, a.Backend().Handler, "GET", parts[1], 200)
			if digest.Hex(out.Body.Bytes()) != hash {
				t.Fatal("bytes changed after restart", key)
			}
		}
		cancelled, cancel := context.WithCancel(ctx)
		cancel()
		if !errors.Is(a.Backend().Probe(cancelled), releasepool.ErrUnavailable) {
			t.Fatal("cancelled recovery probe")
		}
	}
	writeJSON(t, "recovery-passed.json", map[string]any{"bodies": len(rec.Bodies), "bindings": len(rec.Bindings), "scope": "actual database and process restart, same retained sealed native index"})
}

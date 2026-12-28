//go:build integration

package releasetiles

import (
	"bytes"
	"compress/gzip"
	"context"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"

	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/publicmaps"
	"mapsservice.local/maps/internal/releasepool"
	"mapsservice.local/maps/internal/releases"
)

// Native fixtures are prepared once by the existing pack/build helpers. Only
// fault tests copy mutable inputs. This registry is deliberately synthetic;
// registry SQL/admission/restart remain owned by the existing registry suite.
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
func (r *registry) Lookup(ctx context.Context, hash string) (releases.Snapshot, error) {
	r.mu.Lock()
	defer r.mu.Unlock()
	s, ok := r.sets[hash]
	if !ok || r.denied[hash] {
		return releases.Snapshot{}, releases.ErrGate
	}
	return s, ctx.Err()
}
func (r *registry) publish(hash string) {
	r.mu.Lock()
	defer r.mu.Unlock()
	revision := r.current.Revision + 1
	r.current = r.sets[hash]
	r.current.Revision = revision
}

func mustRead(t *testing.T, p string) []byte {
	t.Helper()
	b, err := os.ReadFile(p)
	if err != nil {
		t.Fatal(err)
	}
	return b
}
func mustWrite(t *testing.T, p string, b []byte) {
	t.Helper()
	if err := os.MkdirAll(filepath.Dir(p), 0700); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(p, b, 0600); err != nil {
		t.Fatal(err)
	}
}
func copied(t *testing.T, src string) string {
	t.Helper()
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	err = filepath.WalkDir(src, func(p string, d os.DirEntry, e error) error {
		if e != nil {
			return e
		}
		if !d.IsDir() {
			n, _ := filepath.Rel(src, p)
			mustWrite(t, filepath.Join(dir, n), mustRead(t, p))
		}
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	return dir
}

func fixture(t *testing.T, base, name string) Config {
	t.Helper()
	if os.Getenv("MAPS_RELEASE_TILES_FIXTURE") != "owned-disposable" {
		t.Fatal("use python3 scripts/releasetiles/probe.py")
	}
	c := Config{PublicURL: "https://maps.example" + base, MapDirectory: os.Getenv("MAPS_RELEASE_TILES_MAP"), AssetsDirectory: os.Getenv("MAPS_RELEASE_TILES_ASSETS"), MartinURL: os.Getenv("MAPS_RELEASE_TILES_MARTIN")}
	if name == "green" {
		c.AssetsDirectory = os.Getenv("MAPS_RELEASE_TILES_GREEN_ASSETS")
	}
	c.Manifest = releases.Manifest{Version: 1, Name: name, Components: map[string]releases.Ref{}, SkewEvidenceSHA256: digest.Hex([]byte("explicit tiny fixture review"))}
	for _, kind := range []string{"coverage_source", "postal_source", "map_source", "search_source", "coverage", "postal", "adjacency", "tile_schema", "tiles", "glyphs", "sprite_json", "sprite_png", "style", "profiles", "graph", "templates", "metadata", "bindings", "controls", "search", "poi"} {
		c.Manifest.Components[kind] = releases.Ref{Release: name + "_" + kind, SHA256: digest.Hex([]byte(name + "_" + kind))}
	}
	rebind(t, &c)
	return c
}

func rebind(t *testing.T, c *Config) {
	t.Helper()
	payloads := map[string][]byte{"tiles": mustRead(t, filepath.Join(c.MapDirectory, "manifest.json")), "tile_schema": mustRead(t, filepath.Join(c.MapDirectory, "schema.json"))}
	assets := mustRead(t, filepath.Join(c.AssetsDirectory, "manifest.json"))
	c.Descriptors = map[string][]byte{}
	deps := map[string][]string{"tiles": {"map_source", "tile_schema", "coverage"}, "tile_schema": {}, "style": {"tiles", "tile_schema", "glyphs", "sprite_json", "sprite_png"}, "glyphs": {}, "sprite_png": {}, "sprite_json": {"sprite_png"}}
	for _, kind := range []string{"tile_schema", "tiles", "glyphs", "sprite_png", "sprite_json", "style"} {
		payload, ok := payloads[kind]
		if !ok {
			payload = assets
		}
		a := releases.Artifact{Version: 1, Kind: kind, Release: c.Manifest.Components[kind].Release, PayloadSHA256: digest.Hex(payload), Requires: map[string]releases.Ref{}}
		for _, dep := range deps[kind] {
			a.Requires[dep] = c.Manifest.Components[dep]
		}
		raw, _ := json.Marshal(a)
		c.Descriptors[kind] = raw
		ref := c.Manifest.Components[kind]
		ref.SHA256 = digest.Hex(raw)
		c.Manifest.Components[kind] = ref
	}
}

func warm(t *testing.T, m *releasepool.Manager, r *registry, c Config) *Adapter {
	t.Helper()
	a, err := New(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	r.sets[a.Release()] = releases.Snapshot{Revision: 1, SHA256: a.Release(), Manifest: &c.Manifest, Synthetic: true}
	backends := map[string]releasepool.Backend{"tiles": a.Backend()}
	for service, kinds := range map[string][]string{"graph": {"graph", "profiles", "bindings", "controls"}, "search": {"search", "poi"}} {
		refs := map[string]releases.Ref{}
		for _, k := range kinds {
			refs[k] = c.Manifest.Components[k]
		}
		backends[service] = releasepool.Backend{Components: refs, Probe: func(ctx context.Context) error { return ctx.Err() }, Handler: http.NotFoundHandler()}
	}
	if err := m.Warm(context.Background(), a.Release(), backends); err != nil {
		t.Fatal(err)
	}
	return a
}
func get(t *testing.T, h http.Handler, target string, headers map[string]string, expected int) *httptest.ResponseRecorder {
	t.Helper()
	return request(t, h, "GET", target, headers, expected)
}

func request(t *testing.T, h http.Handler, method, target string, headers map[string]string, expected int) *httptest.ResponseRecorder {
	t.Helper()
	u, err := url.Parse(target)
	if err != nil {
		t.Fatal(err)
	}
	req := httptest.NewRequest(method, u.RequestURI(), nil)
	req.Host = "hostile.invalid"
	req.Header.Set("Cookie", "fixture-canary=private")
	req.Header.Set("Authorization", "Bearer private-canary")
	req.Header.Set("Forwarded", "host=hostile.invalid")
	for k, v := range headers {
		req.Header.Set(k, v)
	}
	w := httptest.NewRecorder()
	h.ServeHTTP(w, req)
	if w.Code != expected || w.Header().Get("Set-Cookie") != "" || w.Header().Get("Access-Control-Allow-Credentials") != "" || bytes.Contains(w.Body.Bytes(), []byte("hostile.invalid")) || bytes.Contains(w.Body.Bytes(), []byte("private-canary")) {
		t.Fatalf("%s: HTTP %d, expected %d: %s", target, w.Code, expected, w.Body.String())
	}
	return w
}

func TestNativeReleaseTileChainSwitchAndIsolation(t *testing.T) {
	for _, base := range []string{"/", "/maps-service/"} {
		t.Run(base, func(t *testing.T) {
			r := &registry{sets: map[string]releases.Snapshot{}, denied: map[string]bool{}}
			m, err := releasepool.New(r, time.Minute, 10*time.Second)
			if err != nil {
				t.Fatal(err)
			}
			blue := warm(t, m, r, fixture(t, base, "blue"))
			green := warm(t, m, r, fixture(t, base, "green"))
			r.publish(blue.Release())
			h, _ := m.Handler(base)
			get(t, h, base+"v1/context", nil, 200)
			var tj struct {
				Tiles []string `json:"tiles"`
			}
			if err := json.Unmarshal(get(t, h, blue.TileJSONURL(), nil, 200).Body.Bytes(), &tj); err != nil || len(tj.Tiles) != 1 || !strings.HasPrefix(tj.Tiles[0], blue.base) {
				t.Fatal("TileJSON escaped release", err, tj.Tiles)
			}
			var bootstrap struct {
				Version  int
				Assets   string
				TileJSON string
			}
			entryURL := blue.base + "map.json"
			entry := get(t, h, entryURL, nil, 200)
			if json.Unmarshal(entry.Body.Bytes(), &bootstrap) != nil || bootstrap.Version != 1 || bootstrap.Assets != blue.AssetsURL()+"release.json" || bootstrap.TileJSON != blue.TileJSONURL() {
				t.Fatal("bootstrap escaped exact native set")
			}
			request(t, h, "HEAD", entryURL, nil, 200)
			styleURL := blue.AssetsURL() + "styles/streets.json"
			style := get(t, h, styleURL, nil, 200)
			var s struct {
				Name   string `json:"name"`
				Glyphs string `json:"glyphs"`
				Sprite string `json:"sprite"`
				Fonts  map[string][]struct {
					URL string `json:"url"`
				} `json:"font-faces"`
				Sources map[string]struct {
					URL string `json:"url"`
				} `json:"sources"`
			}
			if json.Unmarshal(style.Body.Bytes(), &s) != nil || s.Name != "MapsService streets" || s.Sources["basemap"].URL != blue.TileJSONURL() || !strings.HasPrefix(s.Glyphs, blue.AssetsURL()) || !strings.HasPrefix(s.Sprite, blue.AssetsURL()) {
				t.Fatal("style escaped release")
			}
			for _, faces := range s.Fonts {
				for _, face := range faces {
					if !strings.HasPrefix(face.URL, blue.AssetsURL()) {
						t.Fatal("font escaped release")
					}
					get(t, h, face.URL, nil, 200)
				}
			}
			glyph := strings.ReplaceAll(s.Glyphs, "{fontstack}", "Noto Sans Regular,Noto Sans Devanagari Regular,Noto Sans Kannada Regular,Noto Sans Tamil Regular,Noto Sans Telugu Regular,Noto Sans Malayalam Regular,Noto Sans Bengali Regular,Noto Sans Gujarati Regular,Noto Sans Gurmukhi Regular,Noto Sans Oriya Regular")
			for _, group := range []string{"0-255", "2304-2559", "3072-3327"} {
				body := get(t, h, strings.ReplaceAll(glyph, "{range}", group), nil, 200)
				if !bytes.Equal(body.Body.Bytes(), mustRead(t, filepath.Join(os.Getenv("MAPS_RELEASE_TILES_ASSETS"), "glyphs", group+".pbf"))) {
					t.Fatal("glyph bytes changed")
				}
			}
			for _, suffix := range []string{".json", ".png", "@2x.json", "@2x.png"} {
				get(t, h, s.Sprite+suffix, nil, 200)
			}
			r.publish(green.Release())
			context := get(t, h, base+"v1/context", nil, 200)
			if !strings.Contains(context.Body.String(), green.Release()) {
				t.Fatal("new client did not select green")
			}
			get(t, h, styleURL, map[string]string{"If-None-Match": style.Header().Get("ETag")}, 304)
			if !bytes.Equal(get(t, h, styleURL, nil, 200).Body.Bytes(), style.Body.Bytes()) {
				t.Fatal("old style adopted green")
			}
			greenStyle := get(t, h, green.AssetsURL()+"styles/streets.json", nil, 200)
			var greenName struct {
				Name string `json:"name"`
			}
			if json.Unmarshal(greenStyle.Body.Bytes(), &greenName) != nil || greenName.Name != "MapsService green streets" || bytes.Equal(style.Body.Bytes(), greenStyle.Body.Bytes()) || greenStyle.Header().Get("ETag") == style.Header().Get("ETag") {
				t.Fatal("cross-release response/cache collision")
			}
			// Reuse the same native archive/asset chain for public transport.
			// Range conditions use the pool's full-representation validator.
			archiveURL := strings.TrimSuffix(blue.TileJSONURL(), "basemap.json") + "basemap.pmtiles"
			archive := get(t, h, archiveURL, nil, 200)
			rangeBody := get(t, h, archiveURL, map[string]string{"Range": "bytes=0-126", "If-Range": archive.Header().Get("ETag")}, 206)
			if rangeBody.Header().Get("Content-Range") != fmt.Sprintf("bytes 0-126/%d", archive.Body.Len()) || !bytes.Equal(rangeBody.Body.Bytes(), archive.Body.Bytes()[:127]) || rangeBody.Header().Get("ETag") != archive.Header().Get("ETag") {
				t.Fatal("native archive range changed")
			}
			get(t, h, archiveURL, map[string]string{"Range": "bytes=0-126", "If-Range": greenStyle.Header().Get("ETag")}, 200)
			get(t, h, archiveURL, map[string]string{"Range": "bytes=0-1,3-4"}, 416)
			request(t, h, "OPTIONS", archiveURL, map[string]string{"Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "Range, If-None-Match, If-Range"}, 204)
			request(t, h, "OPTIONS", archiveURL, map[string]string{"Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "Authorization"}, 403)
			request(t, h, "OPTIONS", styleURL, map[string]string{"Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "If-None-Match"}, 204)
			var tiles []struct{ Path, Base64 string }
			if err := json.Unmarshal(mustRead(t, os.Getenv("MAPS_RELEASE_TILES_EXPECTED")), &tiles); err != nil || len(tiles) != 29 {
				t.Fatal("independent expected native inventory", err, len(tiles))
			}
			transportChecked := false
			for _, tile := range tiles {
				expected, err := base64.StdEncoding.DecodeString(tile.Base64)
				if err != nil {
					t.Fatal(err)
				}
				for _, adapter := range []*Adapter{blue, green} {
					target := strings.TrimSuffix(adapter.TileJSONURL(), "basemap.json") + "tiles/" + tile.Path + ".mvt"
					w := get(t, h, target, nil, 200)
					if !transportChecked && len(expected) > 0 {
						encoded := get(t, h, target, map[string]string{"Accept-Encoding": "gzip"}, 200)
						if encoded.Header().Get("Content-Encoding") != "gzip" || encoded.Header().Get("Vary") != "Accept-Encoding" || encoded.Header().Get("Access-Control-Allow-Origin") != "*" || encoded.Header().Get("ETag") == w.Header().Get("ETag") {
							t.Fatal("native encoded transport lost")
						}
						z, err := gzip.NewReader(bytes.NewReader(encoded.Body.Bytes()))
						if err != nil {
							t.Fatal(err)
						}
						decoded, err := io.ReadAll(z)
						_ = z.Close()
						if err != nil || !bytes.Equal(decoded, expected) {
							t.Fatal("native gzip changed tile", err)
						}
						conditional := get(t, h, target, map[string]string{"Accept-Encoding": "gzip", "If-None-Match": encoded.Header().Get("ETag")}, 304)
						if conditional.Header().Get("Content-Encoding") != "gzip" || conditional.Header().Get("Vary") != "Accept-Encoding" {
							t.Fatal("native encoded conditional lost")
						}
						head := request(t, h, "HEAD", target, map[string]string{"Accept-Encoding": "gzip"}, 200)
						if head.Body.Len() != 0 || head.Header().Get("Content-Length") != fmt.Sprint(encoded.Body.Len()) || head.Header().Get("ETag") != encoded.Header().Get("ETag") {
							t.Fatal("native encoded HEAD changed")
						}
						request(t, h, "OPTIONS", target, map[string]string{"Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "If-None-Match"}, 204)
						refused := get(t, h, target, map[string]string{"Accept-Encoding": "identity;q=0,gzip;q=0"}, 406)
						if refused.Header().Get("Content-Encoding") != "" || refused.Header().Get("Cache-Control") != "no-store" {
							t.Fatal("native encoding refusal changed")
						}
					}
					if !bytes.Equal(w.Body.Bytes(), expected) || w.Header().Get("Content-Type") != "application/vnd.mapbox-vector-tile" || w.Header().Get("X-Maps-Release") != adapter.Release() {
						t.Fatal("native tile equality/release", tile.Path)
					}
				}
				if len(expected) > 0 {
					transportChecked = true
				}
			}
			if !transportChecked {
				t.Fatal("native encoding fixture missing")
			}
			archive = get(t, h, strings.TrimSuffix(blue.TileJSONURL(), "basemap.json")+"basemap.pmtiles", nil, 200)
			if !bytes.Equal(archive.Body.Bytes(), mustRead(t, filepath.Join(os.Getenv("MAPS_RELEASE_TILES_MAP"), "basemap.pmtiles"))) {
				t.Fatal("archive identity")
			}
			for _, denied := range []string{blue.base + "catalog", blue.base + "public/live/fixtures/1/0/0/0.mvt", blue.AssetsURL() + "manifest.json", blue.TileJSONURL() + "?source=private", strings.Replace(blue.AssetsURL(), blue.Release(), green.Release(), 1) + "styles/streets.json", blue.AssetsURL() + "%73chema.json"} {
				get(t, h, denied, nil, 404)
			}
			r.mu.Lock()
			r.denied[blue.Release()] = true
			r.mu.Unlock()
			get(t, h, entryURL, nil, 503)
			get(t, h, styleURL, map[string]string{"If-None-Match": style.Header().Get("ETag")}, 503)
			request(t, h, "OPTIONS", archiveURL, map[string]string{"Access-Control-Request-Method": "GET"}, 503)
			get(t, h, archiveURL, map[string]string{"Range": "bytes=0-126", "If-Range": archive.Header().Get("ETag")}, 503)
			get(t, h, green.AssetsURL()+"styles/streets.json", nil, 200)
		})
	}
}

func TestNativeReleaseTileBindingFaults(t *testing.T) {
	for _, fault := range []string{"descriptor_hash", "payload", "dependency", "missing", "extra", "schema", "asset", "archive", "public_url", "cancelled", "upstream"} {
		t.Run(fault, func(t *testing.T) {
			c := fixture(t, "/", "fault")
			ctx := context.Background()
			switch fault {
			case "descriptor_hash":
				c.Descriptors["glyphs"] = append(c.Descriptors["glyphs"], '\n')
			case "payload", "dependency":
				var a releases.Artifact
				_ = json.Unmarshal(c.Descriptors["style"], &a)
				if fault == "payload" {
					a.PayloadSHA256 = strings.Repeat("0", 64)
				} else {
					dep := a.Requires["tiles"]
					dep.SHA256 = strings.Repeat("0", 64)
					a.Requires["tiles"] = dep
				}
				c.Descriptors["style"], _ = json.Marshal(a)
				ref := c.Manifest.Components["style"]
				ref.SHA256 = digest.Hex(c.Descriptors["style"])
				c.Manifest.Components["style"] = ref
			case "missing":
				delete(c.Descriptors, "tiles")
			case "extra":
				c.Descriptors["unrelated"] = []byte("{}")
			case "schema":
				c.AssetsDirectory = copied(t, c.AssetsDirectory)
				schema := []byte(`{"other":true}`)
				mustWrite(t, filepath.Join(c.AssetsDirectory, "schema.json"), schema)
				var manifest map[string]any
				_ = json.Unmarshal(mustRead(t, filepath.Join(c.AssetsDirectory, "manifest.json")), &manifest)
				manifest["schema_sha256"] = digest.Hex(schema)
				manifest["files"].(map[string]any)["schema.json"].(map[string]any)["sha256"] = digest.Hex(schema)
				raw, _ := json.Marshal(manifest)
				mustWrite(t, filepath.Join(c.AssetsDirectory, "manifest.json"), raw)
				rebind(t, &c) // all descriptor payloads stay valid; schema agreement is the target
			case "asset":
				c.AssetsDirectory = copied(t, c.AssetsDirectory)
				mustWrite(t, filepath.Join(c.AssetsDirectory, "sprites/poi.png"), []byte("corrupt"))
			case "archive":
				c.MapDirectory = copied(t, c.MapDirectory)
				mustWrite(t, filepath.Join(c.MapDirectory, "basemap.pmtiles"), []byte("corrupt"))
			case "public_url":
				c.PublicURL = "https://u:secret@maps.example/"
			case "cancelled":
				var cancel context.CancelFunc
				ctx, cancel = context.WithCancel(ctx)
				cancel()
			case "upstream":
				server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { w.WriteHeader(503) }))
				defer server.Close()
				c.MartinURL = server.URL
			}
			if _, err := New(ctx, c); err == nil {
				t.Fatal("invalid composition accepted")
			}
		})
	}
}

func TestNativeReleaseTileImmutabilityCloseAndArchiveBudget(t *testing.T) {
	c := fixture(t, "/", "frozen")
	c.MapDirectory, c.AssetsDirectory = copied(t, c.MapDirectory), copied(t, c.AssetsDirectory)
	a, err := New(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	b := a.Backend()
	b.Components["tiles"] = releases.Ref{}
	if a.Backend().Components["tiles"] != c.Manifest.Components["tiles"] {
		t.Fatal("caller mutated backend refs")
	}
	path := "/assets/" + strings.Split(a.AssetsURL(), "/assets/")[1] + "styles/streets.json"
	before := get(t, a.Backend().Handler, path, nil, 200).Body.Bytes()
	mustWrite(t, filepath.Join(c.AssetsDirectory, "styles/streets.json"), []byte("mutated source"))
	mustWrite(t, filepath.Join(c.MapDirectory, "basemap.pmtiles"), []byte("mutated source"))
	if !bytes.Equal(before, get(t, a.Backend().Handler, path, nil, 200).Body.Bytes()) {
		t.Fatal("mutable source reached warmed backend")
	}
	a.Backend().Close()
	a.Backend().Close()
	if a.Backend().Probe(context.Background()) == nil {
		t.Fatal("closed backend probes ready")
	}
	get(t, a.Backend().Handler, path, nil, 503)
	for _, size := range []int{releasepool.MaxResponseBytes - 1, releasepool.MaxResponseBytes, releasepool.MaxResponseBytes + 1} {
		t.Run(fmt.Sprint(size), func(t *testing.T) {
			c := fixture(t, "/", "budget")
			c.MapDirectory = copied(t, c.MapDirectory)
			archive := mustRead(t, filepath.Join(c.MapDirectory, "basemap.pmtiles"))
			archive = append(archive, make([]byte, size-len(archive))...)
			mustWrite(t, filepath.Join(c.MapDirectory, "basemap.pmtiles"), archive)
			var m publicmaps.Manifest
			_ = json.Unmarshal(mustRead(t, filepath.Join(c.MapDirectory, "manifest.json")), &m)
			m.ArchiveSHA256 = digest.Hex(archive)
			raw, _ := json.Marshal(m)
			mustWrite(t, filepath.Join(c.MapDirectory, "manifest.json"), raw)
			rebind(t, &c)
			a, err := New(context.Background(), c)
			if size > releasepool.MaxResponseBytes {
				if !errors.Is(err, releasepool.ErrContext) {
					t.Fatal("missing adapter budget refusal", err)
				}
			} else if err != nil || a == nil {
				t.Fatal("inclusive adapter budget", err)
			}
		})
	}
}

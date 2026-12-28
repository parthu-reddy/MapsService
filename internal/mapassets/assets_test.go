package mapassets

import (
	"bytes"
	"encoding/json"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/mapsource"
	"mapsservice.local/maps/internal/platform/digest"
)

func fixture(t *testing.T) (Config, *Server) {
	t.Helper()
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	files := map[string]File{}
	for _, n := range RequiredAssets() {
		b := []byte(`{"asset":"{{ASSETS}}","tiles":"{{TILEJSON}}"}`)
		if strings.HasPrefix(n, "styles/") {
			faces := map[string]any{}
			for script, block := range scriptBlocks {
				faces["Noto Sans "+script+" Regular"] = []any{map[string]any{"url": "{{ASSETS}}/fonts/NotoSans" + script + "-Regular.ttf", "unicode-range": []string{block}}}
			}
			style := map[string]any{"version": 8, "glyphs": "{{ASSETS}}/glyphs/{fontstack}/{range}.pbf", "sprite": "{{ASSETS}}/sprites/poi", "font-faces": faces,
				"sources": map[string]any{"basemap": map[string]any{"type": "vector", "url": "{{TILEJSON}}", "promoteId": "feature_ref"}}}
			layers := []map[string]string{{"id": "background", "type": "background"}}
			for _, layer := range []string{"land", "water", "buildings", "boundaries", "roads", "labels", "pois", "roads"} {
				layers = append(layers, map[string]string{"id": layer + string(rune('a'+len(layers))), "type": "symbol", "source": "basemap", "source-layer": layer})
			}
			style["layers"] = layers
			b, _ = json.Marshal(style)
		}
		mime := "application/json"
		if strings.HasSuffix(n, ".ttf") {
			mime = "font/ttf"
		}
		if strings.HasSuffix(n, ".pbf") {
			mime = "application/x-protobuf"
		}
		if strings.HasSuffix(n, ".png") {
			mime = "image/png"
		}
		if strings.HasSuffix(n, ".txt") {
			mime = "text/plain; charset=utf-8"
		}
		p := filepath.Join(dir, n)
		if e := os.MkdirAll(filepath.Dir(p), 0700); e != nil {
			t.Fatal(e)
		}
		if e := os.WriteFile(p, b, 0600); e != nil {
			t.Fatal(e)
		}
		files[n] = File{digest.Hex(b), mime}
	}
	m := Manifest{Version: 1, Synthetic: true, SchemaSHA256: files["schema.json"].SHA256, Files: files}
	b, _ := json.Marshal(m)
	if e := os.WriteFile(filepath.Join(dir, "manifest.json"), b, 0600); e != nil {
		t.Fatal(e)
	}
	c := Config{Directory: dir, PublicURL: "https://assets.example/maps/", TileJSON: "https://tiles.example/maps/public/" + strings.Repeat("a", 64) + "/basemap.json"}
	h, e := New(c)
	if e != nil {
		t.Fatal(e)
	}
	return c, h
}
func TestAssetSnapshotBindingsAndCorruption(t *testing.T) {
	c, h := fixture(t)
	prefix := "/maps/assets/" + h.Revision() + "/"
	w := httptest.NewRecorder()
	r := httptest.NewRequest("GET", prefix+"styles/streets.json", nil)
	r.Host = "hostile.example"
	r.Header.Set("Forwarded", "host=hostile.example")
	h.ServeHTTP(w, r)
	if w.Code != 200 || !bytes.Contains(w.Body.Bytes(), []byte(c.PublicURL)) || bytes.Contains(w.Body.Bytes(), []byte("hostile")) {
		t.Fatal("operator binding")
	}
	c2 := c
	c2.TileJSON = strings.Replace(c.TileJSON, strings.Repeat("a", 64), strings.Repeat("b", 64), 1)
	next, e := New(c2)
	if e != nil || next.Revision() == h.Revision() {
		t.Fatal("tile revision not in identity")
	}
	// A style holds at most 32 layers; the national display uses them all.
	bound, _ := os.ReadFile(filepath.Join(c.Directory, "styles/streets.json"))
	assetURL := strings.TrimSuffix(c.PublicURL, "/") + "/assets/" + h.Revision()
	bound = bytes.ReplaceAll(bytes.ReplaceAll(bound, []byte("{{ASSETS}}"), []byte(assetURL)), []byte("{{TILEJSON}}"), []byte(c.TileJSON))
	for count, accepted := range map[int]bool{32: true, 33: false} {
		var style map[string]any
		_ = json.Unmarshal(bound, &style)
		layers := style["layers"].([]any)
		for len(layers) < count {
			layers = append(layers, map[string]any{"id": "more" + strconv.Itoa(len(layers)), "type": "line", "source": "basemap", "source-layer": "roads"})
		}
		style["layers"] = layers
		raw, _ := json.Marshal(style)
		if err := validateStyle(raw, assetURL, c.TileJSON); (err == nil) != accepted {
			t.Fatal("style layer limit", count, err)
		}
	}
	// A candidate with valid file checksums still cannot refer to an old
	// complete bundle's glyph/sprite URLs. This is a semantic binding gate.
	for _, field := range []string{"glyphs", "sprite"} {
		candidate, _ := fixture(t)
		stylePath := filepath.Join(candidate.Directory, "styles/streets.json")
		raw, _ := os.ReadFile(stylePath)
		var style map[string]any
		_ = json.Unmarshal(raw, &style)
		oldBase := strings.TrimSuffix(c.PublicURL, "/") + "/assets/" + h.Revision()
		if field == "glyphs" {
			style[field] = oldBase + "/glyphs/{fontstack}/{range}.pbf"
		} else {
			style[field] = oldBase + "/sprites/poi"
		}
		changed, _ := json.Marshal(style)
		if err := os.WriteFile(stylePath, changed, 0600); err != nil {
			t.Fatal(err)
		}
		manifestPath := filepath.Join(candidate.Directory, "manifest.json")
		raw, _ = os.ReadFile(manifestPath)
		var manifest Manifest
		_ = json.Unmarshal(raw, &manifest)
		entry := manifest.Files["styles/streets.json"]
		entry.SHA256 = digest.Hex(changed)
		manifest.Files["styles/streets.json"] = entry
		raw, _ = json.Marshal(manifest)
		if err := os.WriteFile(manifestPath, raw, 0600); err != nil {
			t.Fatal(err)
		}
		candidate.TileJSON = c2.TileJSON
		if _, err := New(candidate); err == nil || !strings.Contains(err.Error(), "style contract") {
			t.Fatal("old bundle reference not rejected by semantic gate", field, err)
		}
	}
	prior := w.Body.String()
	if e = os.WriteFile(filepath.Join(c.Directory, "styles/streets.json"), []byte("corrupt"), 0600); e != nil {
		t.Fatal(e)
	}
	if _, e = New(c); e == nil {
		t.Fatal("corrupt file accepted")
	}
	w = httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Body.String() != prior {
		t.Fatal("snapshot mutated")
	}
}
func TestAssetHTTPConditionalCORSAndDeniedPaths(t *testing.T) {
	_, h := fixture(t)
	prefix := "/maps/assets/" + h.Revision() + "/"
	r := httptest.NewRequest("GET", prefix+"fonts/NotoSansKannada-Regular.ttf", nil)
	w := httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 200 || w.Header().Get("Content-Type") != "font/ttf" || w.Header().Get("Access-Control-Allow-Origin") != "*" || w.Header().Get("Access-Control-Allow-Credentials") != "" {
		t.Fatal("public font response")
	}
	r.Header.Set("If-None-Match", `W/`+w.Header().Get("ETag"))
	w = httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 304 || w.Body.Len() != 0 {
		t.Fatal("conditional")
	}
	for _, p := range []string{"/catalog", prefix + "../manifest.json", prefix + "schema.json?token=private", prefix + "%73chema.json", prefix + "fonts/unknown.ttf", prefix + "glyphs/4096-4351.pbf"} {
		w = httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", p, nil))
		if w.Code != 404 {
			t.Fatalf("accepted %s", p)
		}
	}
	r = httptest.NewRequest("OPTIONS", prefix+"release.json", nil)
	r.Header.Set("Access-Control-Request-Method", "GET")
	r.Header.Set("Access-Control-Request-Headers", "authorization")
	w = httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 403 {
		t.Fatal("credential preflight")
	}
	r = httptest.NewRequest("POST", prefix+"release.json", nil)
	w = httptest.NewRecorder()
	h.ServeHTTP(w, r)
	if w.Code != 405 {
		t.Fatal("write accepted")
	}
}
func TestAssetManifestAndURLGuards(t *testing.T) {
	c, _ := fixture(t)
	for _, bad := range []Config{{c.Directory, "https://u:secret@example/maps/", c.TileJSON, nil}, {c.Directory, "https://example/maps/?query=1", c.TileJSON, nil}, {c.Directory, c.PublicURL, "https://example/latest/basemap.json", nil}, {c.Directory, c.PublicURL, c.TileJSON + "?token=secret", nil}} {
		if _, e := New(bad); e == nil {
			t.Fatal("invalid URL accepted")
		}
	}
	p := filepath.Join(c.Directory, "fonts/NotoSansKannada-Regular.ttf")
	if e := os.Remove(p); e != nil {
		t.Fatal(e)
	}
	if e := os.Symlink(filepath.Join(c.Directory, "fonts/NotoSans-Regular.ttf"), p); e != nil {
		t.Fatal(e)
	}
	if _, e := New(c); e == nil {
		t.Fatal("symlink accepted")
	}
}

func TestAssetDeclaredVendorSourceRejected(t *testing.T) {
	c, _ := fixture(t)
	p := filepath.Join(c.Directory, "styles/streets.json")
	b, e := os.ReadFile(p)
	if e != nil {
		t.Fatal(e)
	}
	b = bytes.ReplaceAll(b, []byte("{{TILEJSON}}"), []byte("https://vendor.invalid/style"))
	if e = os.WriteFile(p, b, 0600); e != nil {
		t.Fatal(e)
	}
	manifestPath := filepath.Join(c.Directory, "manifest.json")
	raw, _ := os.ReadFile(manifestPath)
	var m Manifest
	if e = json.Unmarshal(raw, &m); e != nil {
		t.Fatal(e)
	}
	f := m.Files["styles/streets.json"]
	f.SHA256 = digest.Hex(b)
	m.Files["styles/streets.json"] = f
	raw, _ = json.Marshal(m)
	if e = os.WriteFile(manifestPath, raw, 0600); e != nil {
		t.Fatal(e)
	}
	if _, e = New(c); e == nil {
		t.Fatal("hash-valid vendor source accepted")
	}
}

func TestAdmittedBundleIsServedAndFlaggedAsReal(t *testing.T) {
	_, h := fixture(t)
	w := httptest.NewRecorder()
	h.ServeHTTP(w, httptest.NewRequest("GET", "/maps/assets/"+h.Revision()+"/release.json", nil))
	if !strings.Contains(w.Body.String(), `"synthetic":true`) || !strings.Contains(w.Body.String(), `"production_admitted":false`) {
		t.Fatalf("fixture release flags: %s", w.Body.String())
	}
	rewrite := func(t *testing.T, mutate func(*Manifest)) Config {
		c, _ := fixture(t)
		var m Manifest
		raw, _ := os.ReadFile(filepath.Join(c.Directory, "manifest.json"))
		_ = json.Unmarshal(raw, &m)
		mutate(&m)
		raw, _ = json.Marshal(m)
		_ = os.WriteFile(filepath.Join(c.Directory, "manifest.json"), raw, 0600)
		return c
	}
	admitted := rewrite(t, func(m *Manifest) {
		m.Synthetic, m.ProductionAdmitted, m.SourceSHA256 = false, true, mapsource.OSMIndiaSHA256
	})
	g, err := New(admitted)
	if err != nil {
		t.Fatal(err)
	}
	w = httptest.NewRecorder()
	g.ServeHTTP(w, httptest.NewRequest("GET", "/maps/assets/"+g.Revision()+"/release.json", nil))
	if !strings.Contains(w.Body.String(), `"synthetic":false`) || !strings.Contains(w.Body.String(), `"production_admitted":true`) {
		t.Fatalf("admitted release flags: %s", w.Body.String())
	}
	for name, mutate := range map[string]func(*Manifest){
		"other source": func(m *Manifest) {
			m.Synthetic, m.ProductionAdmitted, m.SourceSHA256 = false, true, strings.Repeat("0", 64)
		},
		"no source":           func(m *Manifest) { m.Synthetic, m.ProductionAdmitted = false, true },
		"synthetic admitted":  func(m *Manifest) { m.ProductionAdmitted = true },
		"fixture with source": func(m *Manifest) { m.SourceSHA256 = mapsource.OSMIndiaSHA256 },
	} {
		if _, err := New(rewrite(t, mutate)); err == nil {
			t.Errorf("%s: accepted", name)
		}
	}
}

// The ranges the server requires are exactly the ones scripts/mapassets/glyphs.py generated and locked from the pinned
// fonts, and every range the browser can ask for in the 256-511 (accented Latin) and 8192-8447 (punctuation) gaps that
// staging answered 404 on 6 December 2026 is among them.
func TestGlyphRangesMatchTheLock(t *testing.T) {
	raw, err := os.ReadFile("../../scripts/mapassets/glyph-lock.json")
	if err != nil {
		t.Fatal(err)
	}
	var lock struct {
		Ranges map[string]json.RawMessage `json:"ranges"`
		Stack  []string                   `json:"stack"`
		Fonts  []struct {
			File string `json:"file"`
		} `json:"fonts"`
	}
	if err := json.Unmarshal(raw, &lock); err != nil {
		t.Fatal(err)
	}
	if strings.Join(lock.Stack, ",") != fontStack || len(lock.Fonts) != len(lock.Stack) || len(scriptBlocks) != len(lock.Stack)-1 {
		t.Fatalf("font stack %q, %d fonts and %d scripts, lock %v", fontStack, len(lock.Fonts), len(scriptBlocks), lock.Stack)
	}
	required := strings.Join(RequiredAssets(), "\n")
	for i, font := range lock.Fonts {
		file := strings.ReplaceAll(strings.TrimSuffix(lock.Stack[i], " Regular"), " ", "") + "-Regular.ttf"
		if font.File != file || !strings.Contains(required, "fonts/"+file) || !name.MatchString("fonts/"+file) {
			t.Fatalf("pinned font %s is not served as %s", font.File, file)
		}
	}
	want := map[string]bool{}
	for r := range lock.Ranges {
		want[r] = true
	}
	got := map[string]bool{}
	for _, r := range GlyphRanges {
		got[r] = true
	}
	if len(got) != len(GlyphRanges) || len(got) != len(want) {
		t.Fatalf("GlyphRanges %d (unique %d), lock %d", len(GlyphRanges), len(got), len(want))
	}
	for r := range want {
		if !got[r] {
			t.Fatalf("locked range %s missing from GlyphRanges", r)
		}
	}
	for _, r := range []string{"0-255", "256-511", "2304-2559", "2560-2815", "2816-3071", "3072-3327", "3328-3583", "8192-8447"} {
		if !got[r] {
			t.Fatalf("range %s missing", r)
		}
	}
}

// MapLibre asks for a range under the whole stack the style names; any other stack is unknown. A style that lacks one
// script's font face, or gives it another script's file, is refused: its labels would be drawn with a system font.
func TestEveryScriptHasItsFontFaceAndTheStackItsAddress(t *testing.T) {
	c, h := fixture(t)
	for stack, want := range map[string]int{fontStack: 200, "Noto Sans Regular": 404, fontStack + ",Other Font": 404} {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "/maps/assets/"+h.Revision()+"/glyphs/"+url.PathEscape(stack)+"/2816-3071.pbf", nil))
		if w.Code != want {
			t.Fatalf("stack %q answered %d", stack, w.Code)
		}
	}
	assetURL := strings.TrimSuffix(c.PublicURL, "/") + "/assets/" + h.Revision()
	raw, _ := os.ReadFile(filepath.Join(c.Directory, "styles/streets.json"))
	raw = bytes.ReplaceAll(bytes.ReplaceAll(raw, []byte("{{ASSETS}}"), []byte(assetURL)), []byte("{{TILEJSON}}"), []byte(c.TileJSON))
	if err := validateStyle(raw, assetURL, c.TileJSON); err != nil {
		t.Fatal(err)
	}
	for script := range scriptBlocks {
		if validateStyle(bytes.Replace(raw, []byte("Noto Sans "+script+" Regular"), []byte("Noto Sans Other Regular"), 1), assetURL, c.TileJSON) == nil {
			t.Fatalf("a style without %s was accepted", script)
		}
		if validateStyle(bytes.Replace(raw, []byte("NotoSans"+script+"-Regular.ttf"), []byte("NotoSans-Regular.ttf"), 1), assetURL, c.TileJSON) == nil {
			t.Fatalf("%s drawn with another font was accepted", script)
		}
	}
}

// A bundle without one locked range is refused, not served with a hole the browser would 404 on.
func TestBundleMissingAGlyphRangeIsRefused(t *testing.T) {
	c, _ := fixture(t)
	raw, err := os.ReadFile(filepath.Join(c.Directory, "manifest.json"))
	if err != nil {
		t.Fatal(err)
	}
	var m Manifest
	if err := json.Unmarshal(raw, &m); err != nil {
		t.Fatal(err)
	}
	delete(m.Files, "glyphs/256-511.pbf")
	b, _ := json.Marshal(m)
	if err := os.WriteFile(filepath.Join(c.Directory, "manifest.json"), b, 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := New(c); err == nil {
		t.Fatal("a bundle missing glyphs/256-511.pbf was accepted")
	}
}

// The browser refuses a release whose index differs from its REQUIRED_ASSETS (apps/web/src/map-assets/load.ts); a count
// it hard-coded went stale when the glyph ranges grew, and staging showed "Invalid map asset release." (7 Dec 2026).
func TestBrowserRequiredAssetsMatch(t *testing.T) {
	raw, err := os.ReadFile("../../apps/web/src/map-assets/load.ts")
	if err != nil {
		t.Fatal(err)
	}
	block := regexp.MustCompile(`(?s)export const REQUIRED_ASSETS: readonly string\[\] = \[(.*?)\];`).FindSubmatch(raw)
	if block == nil {
		t.Fatal("REQUIRED_ASSETS not found in load.ts")
	}
	var got []string
	for _, m := range regexp.MustCompile(`"([^"]+)"`).FindAllSubmatch(block[1], -1) {
		got = append(got, string(m[1]))
	}
	want := RequiredAssets()
	if strings.Join(got, "\n") != strings.Join(want, "\n") {
		t.Fatalf("browser REQUIRED_ASSETS %d %v, server RequiredAssets %d %v", len(got), got, len(want), want)
	}
}

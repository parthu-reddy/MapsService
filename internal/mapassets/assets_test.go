package mapassets

import (
	"bytes"
	"encoding/json"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func fixture(t *testing.T) (Config, *Server) {
	t.Helper()
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	files := map[string]File{}
	for _, n := range []string{"styles/streets.json", "styles/dark.json", "fonts/NotoSans-Regular.ttf", "fonts/NotoSansDevanagari-Regular.ttf", "fonts/NotoSansKannada-Regular.ttf", "fonts/OFL.txt", "fonts/font-lock.json", "glyphs/0-255.pbf", "glyphs/2304-2559.pbf", "glyphs/3072-3327.pbf", "sprites/poi.png", "sprites/poi.json", "sprites/poi@2x.png", "sprites/poi@2x.json", "schema.json", "capabilities.json", "ATTRIBUTION.txt"} {
		b := []byte(`{"asset":"{{ASSETS}}","tiles":"{{TILEJSON}}"}`)
		if strings.HasPrefix(n, "styles/") {
			style := map[string]any{"version": 8, "glyphs": "{{ASSETS}}/glyphs/{fontstack}/{range}.pbf", "sprite": "{{ASSETS}}/sprites/poi", "font-faces": map[string]any{
				"Noto Sans Devanagari Regular": []any{map[string]any{"url": "{{ASSETS}}/fonts/NotoSansDevanagari-Regular.ttf", "unicode-range": []string{"U+0900-097F"}}},
				"Noto Sans Kannada Regular":    []any{map[string]any{"url": "{{ASSETS}}/fonts/NotoSansKannada-Regular.ttf", "unicode-range": []string{"U+0C80-0CFF"}}}},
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
		files[n] = File{hash(b), mime}
	}
	m := Manifest{Version: 1, Synthetic: true, SchemaSHA256: files["schema.json"].SHA256, Files: files}
	b, _ := json.Marshal(m)
	if e := os.WriteFile(filepath.Join(dir, "manifest.json"), b, 0600); e != nil {
		t.Fatal(e)
	}
	c := Config{dir, "https://assets.example/maps/", "https://tiles.example/maps/public/" + strings.Repeat("a", 64) + "/basemap.json"}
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
	for _, p := range []string{"/catalog", prefix + "../manifest.json", prefix + "schema.json?token=private", prefix + "%73chema.json", prefix + "fonts/unknown.ttf", prefix + "glyphs/768-1023.pbf"} {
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
	for _, bad := range []Config{{c.Directory, "https://u:secret@example/maps/", c.TileJSON}, {c.Directory, "https://example/maps/?query=1", c.TileJSON}, {c.Directory, c.PublicURL, "https://example/latest/basemap.json"}, {c.Directory, c.PublicURL, c.TileJSON + "?token=secret"}} {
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
	f.SHA256 = hash(b)
	m.Files["styles/streets.json"] = f
	raw, _ = json.Marshal(m)
	if e = os.WriteFile(manifestPath, raw, 0600); e != nil {
		t.Fatal(e)
	}
	if _, e = New(c); e == nil {
		t.Fatal("hash-valid vendor source accepted")
	}
}

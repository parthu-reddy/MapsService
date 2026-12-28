package mapassets

import (
	"bytes"
	"compress/gzip"
	"encoding/json"
	"io"
	"mapsservice.local/maps/internal/platform/digest"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
)

// compressible rewrites the fixture's text, font, glyph and sprite files to over 1024 bytes and loads the bundle again.
// NotoSans-Regular.ttf stays small. Its own file because the shared fixture's files are all below the threshold.
func compressible(t *testing.T) (*Server, []byte) {
	t.Helper()
	c, _ := fixture(t)
	long := bytes.Repeat([]byte("asset bytes "), 200)
	var m Manifest
	raw, err := os.ReadFile(filepath.Join(c.Directory, "manifest.json"))
	if err != nil {
		t.Fatal(err)
	}
	if err := decode(raw, &m); err != nil {
		t.Fatal(err)
	}
	for _, n := range []string{"fonts/NotoSansKannada-Regular.ttf", "sprites/poi.png"} {
		if err := os.WriteFile(filepath.Join(c.Directory, n), long, 0600); err != nil {
			t.Fatal(err)
		}
		f := m.Files[n]
		f.SHA256 = digest.Hex(long)
		m.Files[n] = f
	}
	raw, _ = json.Marshal(m)
	if err := os.WriteFile(filepath.Join(c.Directory, "manifest.json"), raw, 0600); err != nil {
		t.Fatal(err)
	}
	h, err := New(c)
	if err != nil {
		t.Fatal(err)
	}
	return h, long
}

func TestAssetGzipRepresentation(t *testing.T) {
	h, long := compressible(t)
	prefix := "/maps/assets/" + h.Revision() + "/"
	get := func(method, name string, headers map[string]string) *httptest.ResponseRecorder {
		r := httptest.NewRequest(method, prefix+name, nil)
		for k, v := range headers {
			r.Header.Set(k, v)
		}
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		return w
	}
	const font = "fonts/NotoSansKannada-Regular.ttf"
	plain := get("GET", font, nil)
	zipped := get("GET", font, map[string]string{"Accept-Encoding": "br, gzip"})
	if plain.Code != 200 || plain.Header().Get("Content-Encoding") != "" || !bytes.Equal(plain.Body.Bytes(), long) || plain.Header().Get("Vary") != "Accept-Encoding" {
		t.Fatal("identity representation", plain.Code, plain.Header())
	}
	if zipped.Code != 200 || zipped.Header().Get("Content-Encoding") != "gzip" || zipped.Header().Get("Vary") != "Accept-Encoding" ||
		zipped.Header().Get("Content-Type") != "font/ttf" || zipped.Body.Len() >= len(long) || zipped.Header().Get("Content-Length") != strconv.Itoa(zipped.Body.Len()) ||
		zipped.Header().Get("Cache-Control") != plain.Header().Get("Cache-Control") {
		t.Fatal("gzip representation", zipped.Code, zipped.Header())
	}
	zr, err := gzip.NewReader(bytes.NewReader(zipped.Body.Bytes()))
	if err != nil {
		t.Fatal(err)
	}
	if decoded, err := io.ReadAll(zr); err != nil || !bytes.Equal(decoded, long) {
		t.Fatal("gzip does not decode to the file", err)
	}
	identityTag, gzipTag := plain.Header().Get("ETag"), zipped.Header().Get("ETag")
	if identityTag == gzipTag || strings.HasPrefix(gzipTag, "W/") || gzipTag == "" {
		t.Fatal("representation ETags", identityTag, gzipTag)
	}
	for _, row := range []struct {
		encoding, match string
		status          int
	}{{"gzip", gzipTag, 304}, {"gzip", identityTag, 200}, {"", identityTag, 304}, {"", gzipTag, 200}} {
		w := get("GET", font, map[string]string{"Accept-Encoding": row.encoding, "If-None-Match": row.match})
		if w.Code != row.status || w.Header().Get("Vary") != "Accept-Encoding" || w.Code == 304 && w.Body.Len() != 0 {
			t.Error("conditional", row, w.Code, w.Header())
		}
	}
	for _, encoding := range []string{"gzip;q=0", "identity"} {
		w := get("GET", font, map[string]string{"Accept-Encoding": encoding})
		if w.Code != 200 || w.Header().Get("Content-Encoding") != "" || !bytes.Equal(w.Body.Bytes(), long) || w.Header().Get("ETag") != identityTag {
			t.Error("refused gzip", encoding, w.Code, w.Header())
		}
	}
	if w := get("GET", font, map[string]string{"Accept-Encoding": "gzip;q=0, identity;q=0"}); w.Code != http.StatusNotAcceptable || w.Header().Get("Content-Encoding") != "" {
		t.Error("nothing acceptable", w.Code, w.Header())
	}
	head := get("HEAD", font, map[string]string{"Accept-Encoding": "gzip"})
	if head.Code != 200 || head.Body.Len() != 0 || head.Header().Get("Content-Length") != strconv.Itoa(zipped.Body.Len()) {
		t.Error("HEAD", head.Code, head.Header())
	}
	// A png and a file of at most 1024 bytes have one representation.
	for _, name := range []string{"sprites/poi.png", "fonts/NotoSans-Regular.ttf"} {
		w := get("GET", name, map[string]string{"Accept-Encoding": "gzip"})
		if w.Code != 200 || w.Header().Get("Content-Encoding") != "" || w.Header().Get("Vary") != "" {
			t.Error("must not be compressed", name, w.Header())
		}
	}
	// The release index lists the decoded bytes' hash, whatever representation it or its files travel in.
	release := get("GET", "release.json", nil).Body.String()
	if !strings.Contains(release, digest.Hex(long)) {
		t.Error("release.json must hash decoded bytes")
	}
}

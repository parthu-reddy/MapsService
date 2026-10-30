package countrymap

import (
	"bytes"
	"compress/gzip"
	"crypto/sha256"
	"encoding/binary"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"

	"mapsservice.local/maps/internal/mapassets"
)

func fixture(t *testing.T, native http.HandlerFunc) (*Preview, *bytes.Buffer) {
	t.Helper()
	server := httptest.NewServer(native)
	t.Cleanup(server.Close)
	dir, e := filepath.EvalSymlinks(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	data := []byte("independent exact decoded native tile")
	h := sha256.Sum256(data)
	index := make([]byte, 44*3)
	for i, y := range []uint32{1, 2, 3} {
		binary.BigEndian.PutUint32(index[i*44:], 2)
		binary.BigEndian.PutUint32(index[i*44+4:], 1)
		binary.BigEndian.PutUint32(index[i*44+8:], y)
		copy(index[i*44+12:], h[:])
	}
	os.WriteFile(filepath.Join(dir, "basemap.mbtiles"), data, 0600)
	os.WriteFile(filepath.Join(dir, "qa.json.tile-index.bin"), index, 0600)
	a, ai, e := openRegular(filepath.Join(dir, "basemap.mbtiles"), 1024)
	if e != nil {
		t.Fatal(e)
	}
	i, ii, e := openRegular(filepath.Join(dir, "qa.json.tile-index.bin"), 1024)
	if e != nil {
		t.Fatal(e)
	}
	logs := new(bytes.Buffer)
	public, _ := url.Parse("http://127.0.0.1:8900/")
	p := &Preview{c: Config{Directory: dir, QAFile: filepath.Join(dir, "qa.json"), PublicURL: public.String(), MartinURL: server.URL}, qa: qa{Tiles: 3, ArchiveSHA: strings.Repeat("a", 64)}, archive: a, archiveAt: ai, index: i, idxAt: ii, assets: &mapassets.Server{}, public: public, client: server.Client(), gate: make(chan struct{}, 4), pending: make(chan struct{}, 16), log: slog.New(slog.NewJSONHandler(logs, nil))}
	t.Cleanup(p.Close)
	return p, logs
}

func request(p *Preview, method, path string) *httptest.ResponseRecorder {
	r := httptest.NewRequest(method, "http://127.0.0.1:8900"+path, nil)
	r.Header.Set("Cookie", "PRIVATE-cookie")
	r.Header.Set("Authorization", "PRIVATE-token")
	w := httptest.NewRecorder()
	p.ServeHTTP(w, r)
	return w
}

func TestPreviewDiskIndexExactXYZAndCredentialFreeNativeIdentity(t *testing.T) {
	var calls atomic.Int32
	p, _ := fixture(t, func(w http.ResponseWriter, r *http.Request) {
		calls.Add(1)
		if r.URL.Path != "/basemap/2/1/2" || r.Header.Get("Cookie") != "" || r.Header.Get("Authorization") != "" || r.Header.Get("Accept-Encoding") != "identity" {
			t.Error("wrong native address or credentials forwarded")
		}
		w.Header().Set("Content-Encoding", "gzip")
		g := gzip.NewWriter(w)
		g.Write([]byte("independent exact decoded native tile"))
		g.Close()
	})
	for _, y := range []uint32{1, 2, 3} {
		h, exists, e := p.lookup(2, 1, y)
		want := sha256.Sum256([]byte("independent exact decoded native tile"))
		if e != nil || !exists || !bytes.Equal(h, want[:]) {
			t.Fatal("exact disk index lookup", y, e)
		}
	}
	path := "/public/" + p.qa.ArchiveSHA + "/2/1/2.pbf"
	w := request(p, "GET", path)
	if w.Code != 200 || w.Body.String() != "independent exact decoded native tile" || w.Header().Get("Content-Encoding") != "" || !strings.Contains(w.Header().Get("Cache-Control"), "immutable") {
		t.Fatal("decoded exact identity", w.Code)
	}
	r := httptest.NewRequest("GET", "http://127.0.0.1:8900"+path, nil)
	r.Header.Set("If-None-Match", w.Header().Get("ETag"))
	conditional := httptest.NewRecorder()
	p.ServeHTTP(conditional, r)
	if conditional.Code != 304 || conditional.Body.Len() != 0 {
		t.Fatal("conditional identity")
	}
	if w = request(p, "HEAD", path); w.Code != 200 || w.Body.Len() != 0 || w.Header().Get("Content-Length") != "37" {
		t.Fatal("HEAD identity", w.Code, w.Header())
	}
	if w = request(p, "GET", "/public/"+p.qa.ArchiveSHA+"/2/1/0.pbf"); w.Code != 204 || calls.Load() != 3 {
		t.Fatal("known empty tile queried native or was corrupted")
	}
}

func TestPreviewNativeFailuresNeverReturnPartialTileOrRawCause(t *testing.T) {
	for _, variant := range []string{"wrong_hash", "bad_gzip", "unknown_encoding", "redirect", "busy"} {
		t.Run(variant, func(t *testing.T) {
			p, logs := fixture(t, func(w http.ResponseWriter, r *http.Request) {
				switch variant {
				case "bad_gzip":
					w.Header().Set("Content-Encoding", "gzip")
				case "unknown_encoding":
					w.Header().Set("Content-Encoding", "secret-private")
				case "redirect":
					w.Header().Set("Location", "http://127.0.0.1:1/private")
					w.WriteHeader(302)
				}
				w.Write([]byte("PRIVATE-geometry-or-error"))
			})
			p.client.CheckRedirect = func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }
			if variant == "busy" {
				for range 4 {
					p.gate <- struct{}{}
				}
			}
			w := request(p, "GET", "/public/"+p.qa.ArchiveSHA+"/2/1/2.pbf")
			if w.Code != 503 || strings.Contains(w.Body.String()+logs.String(), "PRIVATE") || strings.Contains(logs.String(), "secret-private") || !strings.Contains(logs.String(), "request_id") || !strings.Contains(logs.String(), "elapsed_seconds") {
				t.Fatal("unsafe fault", w.Code, w.Body.String(), logs.String())
			}
		})
	}
}

func TestPreviewRefusesMalformedAddressesAndReplacedSource(t *testing.T) {
	p, _ := fixture(t, func(http.ResponseWriter, *http.Request) { t.Error("invalid request reached native") })
	base := "/public/" + p.qa.ArchiveSHA + "/"
	for _, suffix := range []string{"02/1/2.pbf", "2/4/1.pbf", "15/1/1.pbf", "2/1/-1.pbf", "2/1/2.pbf?token=PRIVATE"} {
		if w := request(p, "GET", base+suffix); w.Code != 400 {
			t.Fatal("invalid address", suffix, w.Code)
		}
	}
	for _, path := range []string{"/catalog", "/basemap/2/1/2", "/geometry-rejections.ndjson", "/config.json"} {
		if w := request(p, "GET", path); w.Code != 404 {
			t.Fatal("private transport exposed", path)
		}
	}
	if w := request(p, "POST", base+"2/1/2.pbf"); w.Code != 400 {
		t.Fatal("write accepted")
	}
	os.Rename(filepath.Join(p.c.Directory, "basemap.mbtiles"), filepath.Join(p.c.Directory, "old"))
	os.WriteFile(filepath.Join(p.c.Directory, "basemap.mbtiles"), []byte("replacement"), 0600)
	if w := request(p, "GET", base+"2/1/2.pbf"); w.Code != 503 {
		t.Fatal("replacement still ready")
	}
}

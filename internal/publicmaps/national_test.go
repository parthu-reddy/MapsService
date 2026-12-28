package publicmaps

import (
	"bytes"
	"compress/gzip"
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/mapsource"
	"mapsservice.local/maps/internal/platform/digest"
)

// nationalDir writes the manifest an admitted national snapshot has: no PMTiles file, the MBTiles hash as the archive
// hash, a sampled tile list, and the admitted source hash.
func nationalDir(t *testing.T, mutate func(*Manifest), samples ...Tile) string {
	t.Helper()
	dir, _ := filepath.EvalSymlinks(t.TempDir())
	layers := map[string]any{}
	vector := []map[string]any{}
	for _, name := range []string{"land", "water", "roads", "buildings", "boundaries", "labels", "pois"} {
		layers[name] = map[string]any{}
		vector = append(vector, map[string]any{"id": name, "fields": map[string]string{"feature_ref": "String"}, "minzoom": 0, "maxzoom": 14})
	}
	schema, _ := json.Marshal(map[string]any{"common_required": map[string]string{"feature_ref": "string"}, "layers": layers})
	tj, _ := json.Marshal(map[string]any{"minzoom": 0, "maxzoom": 14, "bounds": []float64{67, 5, 99, 38}, "vector_layers": vector})
	m := Manifest{Version: 1, ProductionAdmitted: true, SourceSHA256: mapsource.OSMIndiaSHA256, ArchiveSHA256: digest.Hex([]byte("mbtiles")), MBTilesSHA256: digest.Hex([]byte("mbtiles")), SchemaSHA256: digest.Hex(schema), TileJSON: tj, Tiles: samples}
	if mutate != nil {
		mutate(&m)
	}
	raw, _ := json.Marshal(m)
	for n, b := range map[string][]byte{"schema.json": schema, "manifest.json": raw} {
		if err := os.WriteFile(filepath.Join(dir, n), b, 0600); err != nil {
			t.Fatal(err)
		}
	}
	return dir
}

// stored compresses a tile the way the national MBTiles holds it. BestCompression differs from any level this
// package would choose, so a response equal to these bytes was passed through, not re-encoded.
func stored(t *testing.T, tile []byte) []byte {
	t.Helper()
	var b bytes.Buffer
	z, _ := gzip.NewWriterLevel(&b, gzip.BestCompression)
	_, _ = z.Write(tile)
	_ = z.Close()
	return b.Bytes()
}

// martinServes answers like Martin for a gzip-stored source: the stored bytes for "gzip", the decoded tile otherwise.
func martinServes(w http.ResponseWriter, r *http.Request, tile, zipped []byte) {
	if r.Header.Get("Accept-Encoding") == "gzip" {
		w.Header().Set("Content-Encoding", "gzip")
		_, _ = w.Write(zipped)
		return
	}
	_, _ = w.Write(tile)
}

func TestNationalSnapshotAdmissionAndLazyTiles(t *testing.T) {
	sampled := bytes.Join([][]byte{roadLayer, poiLayer}, nil)
	other := bytes.Join([][]byte{waterLayer, roadLayer}, nil)
	sampledGzip, otherGzip := stored(t, sampled), stored(t, other)
	var requests, encodings []string
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		requests = append(requests, r.URL.Path)
		encodings = append(encodings, r.Header.Get("Accept-Encoding"))
		switch r.URL.Path {
		case "/basemap/0/0/0":
			martinServes(w, r, sampled, sampledGzip)
		case "/basemap/5/22/14":
			martinServes(w, r, other, otherGzip)
		case "/basemap/5/22/15":
			_, _ = w.Write(other) // a 200 that ignores the gzip asked for
		case "/basemap/5/22/16":
			w.Header().Set("Content-Encoding", "gzip")
			_, _ = w.Write(other) // labelled gzip, but not gzip
		default:
			w.WriteHeader(204)
		}
	}))
	defer up.Close()
	sample := Tile{0, 0, 0, digest.Hex(sampled)}
	c := func(dir string) Config {
		return Config{Directory: dir, PublicURL: "https://maps.example/", MartinURL: up.URL}
	}
	t.Run("RefusedUnlessTheAdmittedSourceIsNamed", func(t *testing.T) {
		for name, mutate := range map[string]func(*Manifest){
			"other source":        func(m *Manifest) { m.SourceSHA256 = digest.Hex([]byte("other")) },
			"no source":           func(m *Manifest) { m.SourceSHA256 = "" },
			"not admitted":        func(m *Manifest) { m.ProductionAdmitted = false },
			"synthetic admitted":  func(m *Manifest) { m.Synthetic = true },
			"too many samples":    func(m *Manifest) { m.Tiles = make([]Tile, maxNationalSamples+1) },
			"sample hash differs": func(m *Manifest) { m.Tiles = []Tile{{0, 0, 0, digest.Hex([]byte("x"))}} },
		} {
			if _, err := New(context.Background(), c(nationalDir(t, mutate, sample))); err == nil {
				t.Errorf("%s: accepted", name)
			}
		}
	})
	h, err := New(context.Background(), c(nationalDir(t, nil, sample)))
	if err != nil {
		t.Fatal(err)
	}
	url := "/public/" + h.Revision() + "/"
	t.Run("TileJSONCarriesOSMAttributionNotTheFixtureNotice", func(t *testing.T) {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", url+"basemap.json", nil))
		var tj map[string]any
		if err := json.Unmarshal(w.Body.Bytes(), &tj); err != nil || w.Code != 200 {
			t.Fatal(w.Code, err)
		}
		if tj["attribution"] != mapsource.Attribution || strings.Contains(w.Body.String(), "synthetic") || !strings.Contains(w.Body.String(), "OpenStreetMap") {
			t.Fatalf("attribution: %v", tj["attribution"])
		}
	})
	t.Run("NoArchiveToRangeServe", func(t *testing.T) {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", url+"basemap.pmtiles", nil))
		if w.Code != 404 {
			t.Fatal(w.Code)
		}
	})
	t.Run("UnsampledTilesAreReadFromMartinPerRequest", func(t *testing.T) {
		requests = nil
		for i := 0; i < 2; i++ {
			w := httptest.NewRecorder()
			h.ServeHTTP(w, httptest.NewRequest("GET", url+"tiles/5/22/14.mvt", nil))
			if w.Code != 200 || !bytes.Equal(w.Body.Bytes(), other) || w.Header().Get("ETag") != `"`+digest.Hex(other)+`"` || !strings.Contains(w.Header().Get("Cache-Control"), "immutable") {
				t.Fatalf("lazy tile: %d %v", w.Code, w.Header())
			}
		}
		if len(requests) != 2 {
			t.Fatalf("expected one Martin read per request: %v", requests)
		}
	})
	t.Run("StoredGzipIsPassedThroughUnchanged", func(t *testing.T) {
		requests, encodings = nil, nil
		r := httptest.NewRequest("GET", url+"tiles/5/22/14.mvt", nil)
		r.Header.Set("Accept-Encoding", "br, gzip")
		w := httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 200 || !bytes.Equal(w.Body.Bytes(), otherGzip) || w.Header().Get("Content-Encoding") != "gzip" ||
			w.Header().Get("ETag") != `"`+digest.Hex(otherGzip)+`"` || w.Header().Get("Content-Length") != strconv.Itoa(len(otherGzip)) ||
			w.Header().Get("Vary") != "Accept-Encoding" {
			t.Fatalf("gzip tile: %d %v", w.Code, w.Header())
		}
		if len(encodings) != 1 || encodings[0] != "gzip" {
			t.Fatalf("Martin was not asked for the stored gzip: %v", encodings)
		}
		r.Header.Set("If-None-Match", w.Header().Get("ETag"))
		w = httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 304 {
			t.Fatalf("revalidation: %d", w.Code)
		}
	})
	t.Run("DecodedOnlyForAClientThatRefusesGzipOrAFilter", func(t *testing.T) {
		for _, enc := range []string{"", "identity", "gzip;q=0"} {
			r := httptest.NewRequest("GET", url+"tiles/5/22/14.mvt", nil)
			r.Header.Set("Accept-Encoding", enc)
			w := httptest.NewRecorder()
			h.ServeHTTP(w, r)
			if w.Code != 200 || !bytes.Equal(w.Body.Bytes(), other) || w.Header().Get("Content-Encoding") != "" || w.Header().Get("ETag") != `"`+digest.Hex(other)+`"` {
				t.Fatalf("%q: %d %v", enc, w.Code, w.Header())
			}
		}
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", url+"filtered/5/22/14.mvt?layers=water", nil))
		if w.Code != 200 || !bytes.Equal(w.Body.Bytes(), waterLayer) {
			t.Fatalf("filtered: %d %q", w.Code, w.Body.Bytes())
		}
	})
	t.Run("AnyOtherEncodingFromMartinIs503", func(t *testing.T) {
		for _, path := range []string{"tiles/5/22/15.mvt", "tiles/5/22/16.mvt"} {
			for _, enc := range []string{"gzip", ""} {
				r := httptest.NewRequest("GET", url+path, nil)
				r.Header.Set("Accept-Encoding", enc)
				w := httptest.NewRecorder()
				h.ServeHTTP(w, r)
				if w.Code != 503 {
					t.Errorf("%s %q: %d", path, enc, w.Code)
				}
			}
		}
	})
	t.Run("MissingTileIs204AndOptionsNeverReadsMartin", func(t *testing.T) {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", url+"tiles/6/1/1.mvt", nil))
		if w.Code != 204 || w.Body.Len() != 0 || w.Header().Get("Access-Control-Allow-Origin") != "*" {
			t.Fatalf("empty tile: %d %v", w.Code, w.Header())
		}
		requests = nil
		r := httptest.NewRequest("OPTIONS", url+"tiles/5/22/14.mvt", nil)
		r.Header.Set("Access-Control-Request-Method", "GET")
		w = httptest.NewRecorder()
		h.ServeHTTP(w, r)
		if w.Code != 204 || len(requests) != 0 {
			t.Fatalf("preflight read Martin: %d %v", w.Code, requests)
		}
	})
	t.Run("MartinFailureIs503AndAddressesStayStrict", func(t *testing.T) {
		down := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			if r.URL.Path == "/basemap/0/0/0" {
				martinServes(w, r, sampled, sampledGzip)
				return
			}
			w.WriteHeader(500)
		}))
		defer down.Close()
		g, err := New(context.Background(), Config{Directory: nationalDir(t, nil, sample), PublicURL: "https://maps.example/", MartinURL: down.URL})
		if err != nil {
			t.Fatal(err)
		}
		w := httptest.NewRecorder()
		g.ServeHTTP(w, httptest.NewRequest("GET", "/public/"+g.Revision()+"/tiles/5/22/14.mvt", nil))
		if w.Code != 503 {
			t.Fatal(w.Code)
		}
		for _, path := range []string{"tiles/15/0/0.mvt", "tiles/5/99/0.mvt", "tiles/5/01/0.mvt"} {
			w = httptest.NewRecorder()
			g.ServeHTTP(w, httptest.NewRequest("GET", "/public/"+g.Revision()+"/"+path, nil))
			if w.Code != 404 {
				t.Errorf("%s: %d", path, w.Code)
			}
		}
	})
}

func TestSyntheticFixtureMustNameNoSource(t *testing.T) {
	tile := bytes.Join([][]byte{roadLayer, poiLayer}, nil)
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = w.Write(tile) }))
	defer up.Close()
	dir := snapshotDir(t, tile, 1)
	var m Manifest
	raw, _ := os.ReadFile(filepath.Join(dir, "manifest.json"))
	_ = json.Unmarshal(raw, &m)
	m.SourceSHA256 = mapsource.OSMIndiaSHA256
	raw, _ = json.Marshal(m)
	_ = os.WriteFile(filepath.Join(dir, "manifest.json"), raw, 0600)
	if _, err := New(context.Background(), Config{Directory: dir, PublicURL: "https://maps.example/", MartinURL: up.URL}); err == nil {
		t.Fatal("a synthetic fixture naming the real source was accepted")
	}
}

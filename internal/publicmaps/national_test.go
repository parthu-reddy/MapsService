package publicmaps

import (
	"bytes"
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/mapsource"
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
	m := Manifest{Version: 1, ProductionAdmitted: true, SourceSHA256: mapsource.OSMIndiaSHA256, ArchiveSHA256: hash([]byte("mbtiles")), MBTilesSHA256: hash([]byte("mbtiles")), SchemaSHA256: hash(schema), TileJSON: tj, Tiles: samples}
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

func TestNationalSnapshotAdmissionAndLazyTiles(t *testing.T) {
	sampled := bytes.Join([][]byte{roadLayer, poiLayer}, nil)
	other := bytes.Join([][]byte{waterLayer}, nil)
	var requests []string
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		requests = append(requests, r.URL.Path)
		switch r.URL.Path {
		case "/basemap/0/0/0":
			_, _ = w.Write(sampled)
		case "/basemap/5/22/14":
			_, _ = w.Write(other)
		default:
			w.WriteHeader(204)
		}
	}))
	defer up.Close()
	sample := Tile{0, 0, 0, hash(sampled)}
	c := func(dir string) Config {
		return Config{Directory: dir, PublicURL: "https://maps.example/", MartinURL: up.URL}
	}
	t.Run("RefusedUnlessTheAdmittedSourceIsNamed", func(t *testing.T) {
		for name, mutate := range map[string]func(*Manifest){
			"other source":        func(m *Manifest) { m.SourceSHA256 = hash([]byte("other")) },
			"no source":           func(m *Manifest) { m.SourceSHA256 = "" },
			"not admitted":        func(m *Manifest) { m.ProductionAdmitted = false },
			"synthetic admitted":  func(m *Manifest) { m.Synthetic = true },
			"too many samples":    func(m *Manifest) { m.Tiles = make([]Tile, maxNationalSamples+1) },
			"sample hash differs": func(m *Manifest) { m.Tiles = []Tile{{0, 0, 0, hash([]byte("x"))}} },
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
			if w.Code != 200 || !bytes.Equal(w.Body.Bytes(), other) || w.Header().Get("ETag") != `"`+hash(other)+`"` || !strings.Contains(w.Header().Get("Cache-Control"), "immutable") {
				t.Fatalf("lazy tile: %d %v", w.Code, w.Header())
			}
		}
		if len(requests) != 2 {
			t.Fatalf("expected one Martin read per request: %v", requests)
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
				_, _ = w.Write(sampled)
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

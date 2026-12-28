package publicmaps

import (
	"bytes"
	"context"
	"encoding/json"
	"mapsservice.local/maps/internal/platform/digest"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// snapshotDir writes one bounded synthetic snapshot whose bounds make its
// manifest, and so its revision, distinct.
func snapshotDir(t *testing.T, tile []byte, east float64) string {
	t.Helper()
	dir, _ := filepath.EvalSymlinks(t.TempDir())
	archive := append([]byte("PMTiles\x03"), make([]byte, 119)...)
	layers := map[string]any{}
	vector := []map[string]any{}
	for _, name := range []string{"land", "water", "roads", "buildings", "boundaries", "labels", "pois"} {
		layers[name] = map[string]any{}
		vector = append(vector, map[string]any{"id": name, "fields": map[string]string{"feature_ref": "String"}, "minzoom": 0, "maxzoom": 14})
	}
	schema, _ := json.Marshal(map[string]any{"common_required": map[string]string{"feature_ref": "string"}, "layers": layers})
	tj, _ := json.Marshal(map[string]any{"minzoom": 0, "maxzoom": 14, "bounds": []float64{0, 0, east, 1}, "vector_layers": vector})
	m, _ := json.Marshal(Manifest{Version: 1, Synthetic: true, ArchiveSHA256: digest.Hex(archive), MBTilesSHA256: digest.Hex(""), SchemaSHA256: digest.Hex(schema), TileJSON: tj, Tiles: []Tile{{0, 0, 0, digest.Hex(tile)}}})
	for n, b := range map[string][]byte{"basemap.pmtiles": archive, "schema.json": schema, "manifest.json": m} {
		if err := os.WriteFile(filepath.Join(dir, n), b, 0600); err != nil {
			t.Fatal(err)
		}
	}
	return dir
}

// P13-T025: every retained release snapshot is verified at startup and served
// under its own immutable revision, so a rollback's URLs still answer while the
// edge advertises which one is active.
func TestRetainedReleaseSnapshotsServeTheirOwnImmutableURLs(t *testing.T) {
	tile := bytes.Join([][]byte{roadLayer, poiLayer}, nil)
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = w.Write(tile) }))
	defer up.Close()
	s1, s2 := snapshotDir(t, tile, 1), snapshotDir(t, tile, 2)
	c := Config{Directory: s1, RetainedDirectories: []string{s2}, PublicURL: "https://maps.example/maps/", MartinURL: up.URL}
	h, err := New(context.Background(), c)
	if err != nil {
		t.Fatal(err)
	}
	revisions := h.Revisions()
	if len(revisions) != 2 || revisions[0] == revisions[1] || (h.Revision() != revisions[0] && h.Revision() != revisions[1]) {
		t.Fatalf("retained-revisions: %v %s", revisions, h.Revision())
	}
	for _, revision := range revisions {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "/maps/public/"+revision+"/basemap.json", nil))
		var tj struct {
			Tiles []string `json:"tiles"`
		}
		_ = json.Unmarshal(w.Body.Bytes(), &tj)
		if w.Code != 200 || len(tj.Tiles) != 1 || tj.Tiles[0] != "https://maps.example/maps/public/"+revision+"/tiles/{z}/{x}/{y}.mvt" || w.Header().Get("Cache-Control") != "public, max-age=31536000, immutable, no-transform" {
			t.Errorf("retained-tilejson-own-revision %s: %d %s", revision, w.Code, w.Body.String())
		}
		w = httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", "/maps/public/"+revision+"/tiles/0/0/0.mvt", nil))
		if w.Code != 200 || !bytes.Equal(w.Body.Bytes(), tile) {
			t.Errorf("retained-tile %s: %d", revision, w.Code)
		}
	}
	for _, path := range []string{"/maps/public/" + strings.Repeat("f", 64) + "/basemap.json", "/maps/public/" + revisions[0], "/maps/public//basemap.json", "/maps/public/" + revisions[0][:63] + "/basemap.json"} {
		w := httptest.NewRecorder()
		h.ServeHTTP(w, httptest.NewRequest("GET", path, nil))
		if w.Code != 404 {
			t.Errorf("retained-unknown-revision %s: %d", path, w.Code)
		}
	}
	for name, bad := range map[string]Config{
		"retained-duplicate-refused": {Directory: s1, RetainedDirectories: []string{s1}, PublicURL: c.PublicURL, MartinURL: up.URL},
		"retained-bound-refused":     {Directory: s1, RetainedDirectories: []string{s2, snapshotDir(t, tile, 3), snapshotDir(t, tile, 4), snapshotDir(t, tile, 5)}, PublicURL: c.PublicURL, MartinURL: up.URL},
		"retained-relative-refused":  {Directory: s1, RetainedDirectories: []string{"snapshot"}, PublicURL: c.PublicURL, MartinURL: up.URL},
	} {
		if _, err := New(context.Background(), bad); err == nil {
			t.Errorf("%s: started", name)
		}
	}
	if err := os.WriteFile(filepath.Join(s2, "basemap.pmtiles"), []byte("corrupt"), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := New(context.Background(), c); err == nil {
		t.Error("retained-corrupt-refused: a corrupt retained snapshot started")
	}
}

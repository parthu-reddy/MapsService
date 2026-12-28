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

	"mapsservice.local/maps/internal/platform/digest"
)

// A snapshot with one fault is refused for that fault, each check on its own: hashes are made right again where another
// check is the one under test.
func TestDamagedSnapshotIsRefusedByName(t *testing.T) {
	tile := bytes.Join([][]byte{roadLayer, poiLayer}, nil)
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = w.Write(tile) }))
	defer up.Close()
	type files struct{ manifest, schema, tilejson, archive string }
	swap := func(field *string, old, now string) {
		if !strings.Contains(*field, old) {
			t.Fatalf("%s is not in the snapshot", old)
		}
		*field = strings.Replace(*field, old, now, 1)
	}
	for name, row := range map[string]struct {
		damage func(*files)
		want   string
	}{
		"nothing":      {func(*files) {}, ""},
		"version":      {func(f *files) { swap(&f.manifest, `"version":1`, `"version":2`) }, "invalid bounded manifest"},
		"not admitted": {func(f *files) { swap(&f.manifest, `"synthetic":true`, `"synthetic":false`) }, "manifest not admitted"},
		"archive hash": {func(f *files) { f.archive = f.archive[:126] + "x" }, "archive integrity failed"},
		"schema hash":  {func(f *files) { f.schema += " " }, "schema integrity failed"},
		"zoom": {func(f *files) {
			swap(&f.tilejson, `"maxzoom":14,"minzoom":0,"vector`, `"maxzoom":15,"minzoom":0,"vector`)
		}, "invalid TileJSON"},
		"lowest zoom": {func(f *files) {
			swap(&f.tilejson, `"maxzoom":14,"minzoom":0,"vector`, `"maxzoom":14,"minzoom":1,"vector`)
		}, "invalid TileJSON"},
		"schema too large":   {func(f *files) { f.schema += strings.Repeat(" ", 64<<10) }, "schema integrity failed"},
		"manifest too large": {func(f *files) { f.manifest += strings.Repeat(" ", 256<<10) }, "snapshot file unavailable"},
		"layer missing": {func(f *files) {
			swap(&f.tilejson, `{"fields":{"feature_ref":"String"},"id":"land","maxzoom":14,"minzoom":0},`, ``)
		}, "schema/metadata agreement failed"},
		"layer twice": {func(f *files) { swap(&f.tilejson, `"id":"land"`, `"id":"water"`) }, "invalid source layer"},
		"unknown property": {func(f *files) {
			swap(&f.tilejson, `"feature_ref":"String"`, `"feature_ref":"String","private":"String"`)
		}, "unknown public property"},
		"property kind":      {func(f *files) { swap(&f.tilejson, `"feature_ref":"String"`, `"feature_ref":"Number"`) }, "unknown public property"},
		"identity missing":   {func(f *files) { swap(&f.tilejson, `"feature_ref":"String"`, ``) }, "missing public identity"},
		"latitude too large": {func(f *files) { swap(&f.tilejson, `[0,0,1,1]`, `[0,0,1,91]`) }, "invalid bounds"},
		"longitude to 180":   {func(f *files) { swap(&f.tilejson, `[0,0,1,1]`, `[0,0,180,1]`) }, ""},
		"bounds order":       {func(f *files) { swap(&f.tilejson, `[0,0,1,1]`, `[1,0,1,1]`) }, "invalid bounds order"},
		"tile address":       {func(f *files) { swap(&f.manifest, `"x":0`, `"x":1`) }, "invalid tile address/hash"},
		"tile hash":          {func(f *files) { swap(&f.manifest, digest.Hex(tile), digest.Hex("other")) }, "Martin tile integrity failed"},
		"tile twice": {func(f *files) {
			at := strings.Index(f.manifest, `"tiles":[`) + len(`"tiles":[`)
			f.manifest = f.manifest[:at] + f.manifest[at:len(f.manifest)-2] + "," + f.manifest[at:]
		}, "duplicate tile"},
	} {
		t.Run(name, func(t *testing.T) {
			dir := snapshotDir(t, tile, 1)
			read := func(name string) string {
				raw, err := os.ReadFile(filepath.Join(dir, name))
				if err != nil {
					t.Fatal(err)
				}
				return string(raw)
			}
			var m Manifest
			f := files{read("manifest.json"), read("schema.json"), "", read("basemap.pmtiles")}
			if err := json.Unmarshal([]byte(f.manifest), &m); err != nil {
				t.Fatal(err)
			}
			f.tilejson = string(m.TileJSON)
			row.damage(&f)
			f.manifest = strings.Replace(f.manifest, string(m.TileJSON), f.tilejson, 1)
			for name, text := range map[string]string{"manifest.json": f.manifest, "schema.json": f.schema, "basemap.pmtiles": f.archive} {
				if err := os.WriteFile(filepath.Join(dir, name), []byte(text), 0600); err != nil {
					t.Fatal(err)
				}
			}
			got := ""
			if _, err := New(context.Background(), Config{Directory: dir, PublicURL: "https://maps.example/", MartinURL: up.URL}); err != nil {
				got = err.Error()
			}
			if got != row.want {
				t.Fatalf("%q, not %q", got, row.want)
			}
		})
	}
	// A national sample is checked and let go: only its address stays.
	h, err := New(context.Background(), Config{Directory: nationalDir(t, nil, Tile{0, 0, 0, digest.Hex(tile)}), PublicURL: "https://maps.example/", MartinURL: up.URL})
	if err != nil {
		t.Fatal(err)
	}
	if held := h.snapshots[h.Revision()].tiles["0/0/0"]; held.identity.data != nil {
		t.Fatal("a national sample is held in memory")
	}
}

func TestSnapshotDirectoryAndBudget(t *testing.T) {
	big := make([]byte, maxTile)
	up := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { _, _ = w.Write(big) }))
	defer up.Close()
	load := func(dir string) string {
		if _, err := New(context.Background(), Config{Directory: dir, PublicURL: "https://maps.example/", MartinURL: up.URL}); err != nil {
			return err.Error()
		}
		return ""
	}
	dir := snapshotDir(t, big, 1)
	link := filepath.Join(filepath.Dir(dir), "link")
	if err := os.Symlink(dir, link); err != nil {
		t.Fatal(err)
	}
	for path, want := range map[string]string{dir: "", link: "invalid snapshot directory", dir + "/none": "invalid snapshot directory", filepath.Dir(dir): "snapshot file unavailable"} {
		if got := load(path); got != want {
			t.Errorf("%s: %q, not %q", path, got, want)
		}
	}
	// 32 of the largest tiles fill the budget, one more does not fit.
	for count, want := range map[int]string{maxSnapshot / maxTile: "", maxSnapshot/maxTile + 1: "snapshot budget exceeded"} {
		raw, err := os.ReadFile(filepath.Join(dir, "manifest.json"))
		if err != nil {
			t.Fatal(err)
		}
		var m Manifest
		if err := json.Unmarshal(raw, &m); err != nil {
			t.Fatal(err)
		}
		m.Tiles = nil
		for x := range count {
			m.Tiles = append(m.Tiles, Tile{6, x, 0, digest.Hex(big)})
		}
		raw, _ = json.Marshal(m)
		if err := os.WriteFile(filepath.Join(dir, "manifest.json"), raw, 0600); err != nil {
			t.Fatal(err)
		}
		if got := load(dir); got != want {
			t.Errorf("%d tiles: %q, not %q", count, got, want)
		}
	}
}

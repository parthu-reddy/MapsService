package routinggraph

import (
	"context"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

func fixture(t *testing.T) (*os.Root, *os.Root, []byte, []byte, []byte) {
	t.Helper()
	a := t.TempDir()
	source := []byte(`<osm version="0.6"><node id="1" lat="12.97" lon="77.59"/><node id="2" lat="12.97" lon="77.61"/><way id="1"><nd ref="1"/><nd ref="2"/><tag k="highway" v="residential"/></way></osm>`)
	hash := digest.Hex(source)
	uri := "data/originals/sha256/" + hash[:2] + "/" + hash + "/original"
	if e := os.MkdirAll(filepath.Join(a, filepath.Dir(uri)), 0700); e != nil {
		t.Fatal(e)
	}
	if e := os.WriteFile(filepath.Join(a, uri), source, 0400); e != nil {
		t.Fatal(e)
	}
	m, _ := json.Marshal(ingestion.Manifest{SchemaVersion: 1, SourceID: "synthetic-routing", RecordKind: "original", SHA256: hash, Bytes: int64(len(source)), OriginalURI: uri, CRS: "EPSG:4326", Synthetic: true, Acquisition: "acquired", Availability: "passed"})
	c := []byte(`{"version":"osm-preserve-v1","category_keys":["amenity"],"area_keys":["building"]}`)
	p := []byte(`{"version":"auto-smoke-v1","locations":[{"lon":77.592,"lat":12.97},{"lon":77.608,"lat":12.97}],"use_highways":0.5,"min_metres":1700,"max_metres":1800}`)
	ar, e := os.OpenRoot(a)
	if e != nil {
		t.Fatal(e)
	}
	br, e := os.OpenRoot(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() { ar.Close(); br.Close() })
	return ar, br, m, c, p
}
func structural(t *testing.T) *os.Root {
	t.Helper()
	a, b, m, c, p := fixture(t)
	if e := Prepare(context.Background(), a, m, c, p, b); e != nil {
		t.Fatal(e)
	}
	files := map[string][]byte{"valhalla.json": []byte(`{"service_limits":{"status":{"allow_verbose":true}},"mjolnir":{"tile_dir":"/data/tiles","tile_extract":"","traffic_extract":"","concurrency":1,"id_table_size":1000}}`), "network.osm.pbf": []byte("UNIT STRUCTURE ONLY"), "tiles/2/000/592/870.gph": []byte("UNIT STRUCTURE ONLY")}
	for n, v := range files {
		if e := b.MkdirAll(filepath.Dir(n), 0700); e != nil {
			t.Fatal(e)
		}
		if e := b.WriteFile(n, v, 0600); e != nil {
			t.Fatal(e)
		}
	}
	return b
}
func TestPreparePreservesAndRejectsAcquiredInputs(t *testing.T) {
	a, b, m, c, p := fixture(t)
	ctx := context.Background()
	if e := Prepare(ctx, a, m, c, p, b); e != nil {
		t.Fatal(e)
	}
	if e := Prepare(ctx, a, m, c, p, b); e == nil {
		t.Fatal("clobber")
	}
	var source ingestion.Manifest
	_ = json.Unmarshal(m, &source)
	original, _ := a.ReadFile(source.OriginalURI)
	retained, _ := b.ReadFile("source.osm")
	if string(original) != string(retained) {
		t.Fatal("changed source")
	}
	for _, bad := range []string{strings.Replace(string(m), source.SHA256, strings.Repeat("0", 64), 1), `{}`, string(m) + `{}`} {
		_, out, _, _, _ := fixture(t)
		if Prepare(ctx, a, []byte(bad), c, p, out) == nil {
			t.Fatal("bad manifest accepted")
		}
	}
	for _, bad := range []string{strings.Replace(string(p), "0.5", "1.01", 1), strings.Replace(string(p), "1700", "0", 1), strings.Replace(string(p), `"lat":12.97`, `"lat":91`, 1), strings.Replace(string(p), `"version":`, `"version":"auto-smoke-v1","version":`, 1)} {
		_, out, _, _, _ := fixture(t)
		if Prepare(ctx, a, m, c, []byte(bad), out) == nil {
			t.Fatal("bad profile accepted")
		}
	}
	cancel, stop := context.WithCancel(ctx)
	stop()
	_, out, _, _, _ := fixture(t)
	if Prepare(cancel, a, m, c, p, out) == nil {
		t.Fatal("cancelled prepare")
	}
}
func TestSealIdentityCorruptionAndNoClobber(t *testing.T) {
	ctx := context.Background()
	b := structural(t)
	m, e := Seal(ctx, b)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = Verify(ctx, b); e != nil {
		t.Fatal(e)
	}
	if _, e = Seal(ctx, b); e == nil {
		t.Fatal("seal overwrote")
	}
	if m.SourceSHA != m.Files["source.osm"] || m.ProductionAdmitted {
		t.Fatal(m)
	}
	for _, name := range []string{"source.osm", "network.osm.pbf", "valhalla.json", "profile.json", "tiles/2/000/592/870.gph"} {
		t.Run(name, func(t *testing.T) {
			b := structural(t)
			if _, e := Seal(ctx, b); e != nil {
				t.Fatal(e)
			}
			if e := b.Chmod(name, 0600); e != nil {
				t.Fatal(e)
			}
			if e := b.WriteFile(name, []byte("corruption"), 0600); e != nil {
				t.Fatal(e)
			}
			if _, e := Verify(ctx, b); e == nil {
				t.Fatal("corruption accepted")
			}
		})
	}
	other := structural(t)
	raw, _ := other.ReadFile("profile.json")
	raw = []byte(strings.Replace(string(raw), "0.5", "0.6", 1))
	if e := other.Chmod("profile.json", 0600); e != nil {
		t.Fatal(e)
	}
	if e := other.WriteFile("profile.json", raw, 0600); e != nil {
		t.Fatal(e)
	}
	m2, e := Seal(ctx, other)
	if e != nil || m.Release == m2.Release {
		t.Fatal("profile release not distinct", e)
	}
}
func TestBundleInclusiveFileAndByteBounds(t *testing.T) {
	ctx := context.Background()
	for _, count := range []int{FileLimit - 1, FileLimit, FileLimit + 1} {
		b := structural(t)
		for i := 1; i < count-6; i++ {
			n := fmt.Sprintf("tiles/2/000/593/%03d.gph", i)
			_ = b.MkdirAll(filepath.Dir(n), 0700)
			_ = b.WriteFile(n, []byte("x"), 0600)
		}
		_, _, e := inventory(ctx, b)
		if (e == nil) != (count <= FileLimit) {
			t.Fatalf("file count %d: %v", count, e)
		}
	}
	for _, total := range []int64{ByteLimit - 1, ByteLimit, ByteLimit + 1} {
		b := structural(t)
		_, size, e := inventory(ctx, b)
		if e != nil {
			t.Fatal(e)
		}
		old, _ := b.ReadFile("tiles/2/000/592/870.gph")
		size -= int64(len(old))
		_ = b.WriteFile("tiles/2/000/592/870.gph", make([]byte, total-size), 0600)
		_, actual, e := inventory(ctx, b)
		if (e == nil) != (total <= ByteLimit) {
			t.Fatalf("bytes %d actual %d: %v", total, actual, e)
		}
	}
	for _, kind := range []string{"missing", "extra", "symlink", "empty"} {
		b := structural(t)
		switch kind {
		case "missing":
			_ = b.Remove("tiles/2/000/592/870.gph")
		case "extra":
			_ = b.WriteFile("surprise", []byte("x"), 0600)
		case "symlink":
			_ = b.Symlink("source.osm", "alias")
		case "empty":
			_ = b.WriteFile("tiles/2/000/592/870.gph", nil, 0600)
		}
		if _, e := Seal(ctx, b); e == nil {
			t.Fatal("accepted", kind)
		}
	}
}

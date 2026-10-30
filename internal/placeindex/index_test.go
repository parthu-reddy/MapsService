package placeindex

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func fixture(t *testing.T) Config {
	t.Helper()
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	rows := []Entry{{ID: "9007199254740993", Name: "Authored City", Place: "city", Lon: 77.5, Lat: 12.9, Aliases: []string{"Original Alternate"}, Address: map[string]string{}}, {ID: "2", Name: "Authored City", Place: "village", Lon: 78, Lat: 13, Aliases: []string{}, Address: map[string]string{"addr:state": "State"}}}
	raw := []byte{}
	for _, r := range rows {
		b, _ := json.Marshal(r)
		raw = append(raw, append(b, '\n')...)
	}
	h := sha256.Sum256(raw)
	os.WriteFile(filepath.Join(dir, "places.ndjson"), raw, 0600)
	m, _ := json.Marshal(map[string]any{"version": 1, "scope": "local_named_settlement_points_only", "source_sha256": strings.Repeat("a", 64), "places_sha256": hex.EncodeToString(h[:]), "review_sha256": strings.Repeat("b", 64), "records": 2, "bytes": len(raw), "production_admitted": false})
	os.WriteFile(filepath.Join(dir, "manifest.json"), m, 0600)
	h = sha256.Sum256(m)
	return Config{dir, hex.EncodeToString(h[:])}
}
func TestOriginalPointIdentityAmbiguityExactAliasesAndNoInventedAddress(t *testing.T) {
	c := fixture(t)
	ctx := context.Background()
	i, e := Open(ctx, c)
	if e != nil {
		t.Fatal(e)
	}
	p, e := i.Query(ctx, "Authored City", 10)
	if e != nil || len(p.Features) != 2 || p.Features[0].ID != "osm:node:9007199254740993" || p.Interpretation.AddressVerified || p.Exhaustive {
		t.Fatal(p, e)
	}
	if string(p.Features[0].Geometry) != `{"coordinates":[77.5,12.9],"type":"Point"}` {
		t.Fatal("point changed")
	}
	for _, q := range []string{"ORIGINAL alternate", "Original"} {
		p, e = i.Query(ctx, q, 10)
		if e != nil || len(p.Features) != 1 {
			t.Fatal(q, p, e)
		}
	}
	p, e = i.Query(ctx, "Auth", 10)
	if e != nil || len(p.Features) != 0 {
		t.Fatal("invented prefix match")
	}
	p, e = i.Lookup(ctx, "osm:node:9007199254740993")
	if e != nil || len(p.Features) != 1 {
		t.Fatal(p, e)
	}
	p, e = i.Lookup(ctx, "osm:way:9007199254740993")
	if e != nil || len(p.Features) != 0 {
		t.Fatal("wrong entity type")
	}
	cancelled, cancel := context.WithCancel(ctx)
	cancel()
	if _, e = i.Query(cancelled, "Authored", 10); e == nil {
		t.Fatal("cancel ignored")
	}
	os.WriteFile(filepath.Join(c.Directory, "places.ndjson"), []byte("changed"), 0600)
	if _, e = i.Lookup(ctx, "osm:node:2"); e == nil {
		t.Fatal("changed index served")
	}
}
func TestSealedFilesAndSourceMetadataRefuseDrift(t *testing.T) {
	ctx := context.Background()
	for _, mutate := range []func(Config){func(c Config) { os.WriteFile(filepath.Join(c.Directory, "manifest.json"), []byte("{}"), 0600) }, func(c Config) {
		os.Rename(filepath.Join(c.Directory, "places.ndjson"), filepath.Join(c.Directory, "original"))
		os.Symlink(filepath.Join(c.Directory, "original"), filepath.Join(c.Directory, "places.ndjson"))
	}, func(c Config) {
		os.WriteFile(filepath.Join(c.Directory, "places.ndjson"), []byte("wrong sealed bytes"), 0600)
	}} {
		c := fixture(t)
		mutate(c)
		if _, e := Open(ctx, c); e == nil {
			t.Fatal("unsealed index admitted")
		}
	}
}

func TestLiteralSourcePunctuationStaysQueryableOnlyByIdentity(t *testing.T) {
	c := fixture(t)
	raw, _ := os.ReadFile(filepath.Join(c.Directory, "places.ndjson"))
	raw = []byte(strings.ReplaceAll(string(raw), "Authored City", "---"))
	os.WriteFile(filepath.Join(c.Directory, "places.ndjson"), raw, 0600)
	manifest, _ := os.ReadFile(filepath.Join(c.Directory, "manifest.json"))
	var m map[string]any
	json.Unmarshal(manifest, &m)
	h := sha256.Sum256(raw)
	m["places_sha256"] = hex.EncodeToString(h[:])
	m["bytes"] = len(raw)
	manifest, _ = json.Marshal(m)
	os.WriteFile(filepath.Join(c.Directory, "manifest.json"), manifest, 0600)
	h = sha256.Sum256(manifest)
	c.ManifestSHA = hex.EncodeToString(h[:])
	i, e := Open(context.Background(), c)
	if e != nil {
		t.Fatal(e)
	}
	p, e := i.Lookup(context.Background(), "osm:node:2")
	if e != nil || len(p.Features) != 1 || p.Features[0].Name == nil || *p.Features[0].Name != "---" {
		t.Fatal("literal source label replaced", p, e)
	}
}

package searchindex

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"testing"

	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/digest"
)

func fixture(t *testing.T) (*os.Root, []byte, []byte, []byte) {
	t.Helper()
	dir := t.TempDir()
	raw, e := os.ReadFile("../../tests/fixtures/searchindex/owned.osm")
	if e != nil {
		t.Fatal(e)
	}
	sha := digest.Hex(raw)
	name := "data/originals/sha256/" + sha[:2] + "/" + sha + "/original"
	if e = os.MkdirAll(filepath.Join(dir, filepath.Dir(name)), 0700); e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile(filepath.Join(dir, name), raw, 0400); e != nil {
		t.Fatal(e)
	}
	m, _ := json.Marshal(ingestion.Manifest{SchemaVersion: 1, SourceID: "synthetic-search", RecordKind: "original", SHA256: sha, Bytes: int64(len(raw)), OriginalURI: name, CRS: "EPSG:4326", Synthetic: true, Acquisition: "acquired", Availability: "passed"})
	cfg, e := os.ReadFile("../../config/searchindex/candidate-v1.json")
	if e != nil {
		t.Fatal(e)
	}
	osm, e := os.ReadFile("../../tests/fixtures/osm/config.json")
	if e != nil {
		t.Fatal(e)
	}
	r, e := os.OpenRoot(dir)
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() { r.Close() })
	return r, m, osm, cfg
}
func output(t *testing.T) *os.Root {
	t.Helper()
	r, e := os.OpenRoot(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() { r.Close() })
	return r
}
func TestFrozenInputsAndCanarySourceIdentity(t *testing.T) {
	a, m, o, c := fixture(t)
	r1, r2 := output(t), output(t)
	p1, e := Prepare(context.Background(), a, m, o, c, r1)
	if e != nil {
		t.Fatal(e)
	}
	p2, e := Prepare(context.Background(), a, m, o, c, r2)
	if e != nil || p1.Release != p2.Release {
		t.Fatal(p1, p2, e)
	}
	for _, n := range []string{"source.osm", "source-manifest.json", "osm-config.json", "config.json", "plan.json"} {
		b1, _ := read(r1, n, 1<<20)
		b2, _ := read(r2, n, 1<<20)
		if !bytes.Equal(b1, b2) {
			t.Fatal("non-reproducible", n)
		}
	}
	var cfg Config
	json.Unmarshal(c, &cfg)
	cfg.Canaries[0].Query = "invented label"
	bad, _ := json.Marshal(cfg)
	if _, e = Prepare(context.Background(), a, m, o, bad, output(t)); e == nil {
		t.Fatal("canary unrelated to source accepted")
	}
	cfg.Canaries[0].Query = "Meridian Test Cafe"
	cfg.Canaries[0].Lon += .001
	bad, _ = json.Marshal(cfg)
	if _, e = Prepare(context.Background(), a, m, o, bad, output(t)); e == nil {
		t.Fatal("wrong coordinate accepted")
	}
	cfg.Canaries[0].Lon -= .001
	cfg.Canaries = cfg.Canaries[:1]
	changed, _ := json.Marshal(cfg)
	p3, e := Prepare(context.Background(), a, m, o, changed, output(t))
	if e != nil || p3.Release == p1.Release {
		t.Fatal("config did not change identity", e)
	}
}
func TestCandidateConfigAndStrictBoundaries(t *testing.T) {
	_, _, _, raw := fixture(t)
	for _, mutate := range []func(*Config){func(c *Config) { c.Engine = "https://nominatim.openstreetmap.org" }, func(c *Config) { c.Replication = true }, func(c *Config) { c.ProductionAdmitted = true }, func(c *Config) { c.CoverageValidated = true }, func(c *Config) { c.AdvancedPrefix = true }, func(c *Config) { c.Bounds[2] = 180 }, func(c *Config) { c.Canaries = nil }, func(c *Config) { c.Canaries[0].ID = 0 }} {
		var c Config
		json.Unmarshal(raw, &c)
		mutate(&c)
		b, _ := json.Marshal(c)
		if _, e := config(b); e == nil {
			t.Fatal("invalid config accepted", string(b))
		}
	}
	for _, b := range [][]byte{append([]byte(`{"version":"wrong",`), raw[1:]...), append(raw, []byte(` {}`)...), []byte(`{"version":"search-index-v1","unknown":1}`), bytes.Repeat([]byte(" "), MetadataLimit+1)} {
		if _, e := config(b); e == nil {
			t.Fatal("malformed metadata accepted")
		}
	}
}
func TestOccupiedCancelledAndSourceHashFailuresPreserveOutput(t *testing.T) {
	a, m, o, c := fixture(t)
	r := output(t)
	p, e := Prepare(context.Background(), a, m, o, c, r)
	if e != nil {
		t.Fatal(e)
	}
	if _, e = Prepare(context.Background(), a, m, o, c, r); e == nil {
		t.Fatal("clobbered candidate")
	}
	after, _, e := ReadPlan(context.Background(), r)
	if e != nil || after.Release != p.Release {
		t.Fatal("changed occupied candidate")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e = Prepare(ctx, a, m, o, c, output(t)); e == nil {
		t.Fatal("cancelled build succeeded")
	}
	var source ingestion.Manifest
	json.Unmarshal(m, &source)
	source.SHA256 = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
	bad, _ := json.Marshal(source)
	if _, e = Prepare(context.Background(), a, bad, o, c, output(t)); e == nil {
		t.Fatal("wrong source hash accepted")
	}
	source.Synthetic = false
	bad, _ = json.Marshal(source)
	if _, e = Prepare(context.Background(), a, bad, o, c, output(t)); e == nil {
		t.Fatal("actual source admitted through synthetic adapter")
	}
}
func TestTamperSymlinkAndSnapshotGuards(t *testing.T) {
	a, m, o, c := fixture(t)
	r := output(t)
	p, e := Prepare(context.Background(), a, m, o, c, r)
	if e != nil {
		t.Fatal(e)
	}
	// This only exercises the file verifier. Native tests separately create real
	// pg_dump snapshots and prove import/query/recovery against Nominatim.
	dump := []byte("file-verifier-fixture-not-native-proof")
	if e = write(r, "index.dump", dump); e != nil {
		t.Fatal(e)
	}
	manifest := Manifest{Plan: p, SnapshotSHA: digest.Hex(dump), SnapshotBytes: int64(len(dump)), SystemID: "123", EngineVersion: "5.3.2"}
	raw, _ := json.Marshal(manifest)
	if e = write(r, "manifest.json", raw); e != nil {
		t.Fatal(e)
	}
	if _, e = Verify(context.Background(), r); e != nil {
		t.Fatal(e)
	}
	if e = r.Remove("index.dump"); e != nil {
		t.Fatal(e)
	}
	if e = write(r, "index.dump", []byte("corrupt")); e != nil {
		t.Fatal(e)
	}
	if _, e = Verify(context.Background(), r); e == nil {
		t.Fatal("changed dump accepted")
	}
	if e = r.Remove("config.json"); e != nil {
		t.Fatal(e)
	}
	if e = r.Symlink("source-manifest.json", "config.json"); e != nil {
		t.Fatal(e)
	}
	if _, _, e = ReadPlan(context.Background(), r); e == nil {
		t.Fatal("symlink accepted")
	}
	if _, e = read(r, "../escape", 10); !errors.Is(e, ErrInvalid) {
		t.Fatal("traversal accepted")
	}
}
func TestSnapshotWriterBudget(t *testing.T) {
	w := &limitedWriter{w: ioDiscard{}, n: SnapshotLimit - 1}
	if _, e := w.Write([]byte{1}); e != nil {
		t.Fatal(e)
	}
	if _, e := w.Write([]byte{2}); !errors.Is(e, ErrInvalid) {
		t.Fatal("snapshot overflow accepted")
	}
}

type ioDiscard struct{}

func (ioDiscard) Write(b []byte) (int, error) { return len(b), nil }

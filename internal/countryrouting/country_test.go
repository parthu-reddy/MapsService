package countryrouting

import (
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestOriginalWayPolicyLookupModesMissingAndStableIdentity(t *testing.T) {
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	p := filepath.Join(root, "index.bin")
	raw := append([]byte("MAPSA001"), []byte(strings.Repeat("a", 64))...)
	for _, row := range []struct {
		id    uint64
		flags uint32
	}{{41, 1 | 1<<2 | 1<<4}, {50, 2 | 2<<2 | 2<<4 | 2<<6}, {9007199254740993, 255}} {
		var v [12]byte
		binary.BigEndian.PutUint64(v[:8], row.id)
		binary.BigEndian.PutUint32(v[8:], row.flags)
		raw = append(raw, v[:]...)
	}
	if e := os.WriteFile(p, raw, 0600); e != nil {
		t.Fatal(e)
	}
	sum := sha256.Sum256(raw)
	f, at, e := readPin(context.Background(), p, hex.EncodeToString(sum[:]), 4096)
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	g := &Graph{access: f, rows: 3, pins: []filePin{{p, at}}}
	for _, c := range []struct {
		way, mode, want string
		exists          bool
	}{{"41", "car", "private", true}, {"41", "pedestrian", "", true}, {"50", "bicycle", "destination", true}, {"9007199254740993", "truck", "unsupported_conditional", true}, {"42", "car", "", false}, {"bad", "car", "", false}, {"41", "motorcycle", "", false}} {
		v, ok := g.lookup(context.Background(), c.way, c.mode)
		if v != c.want || ok != c.exists {
			t.Fatalf("%+v got %q %v", c, v, ok)
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, ok := g.lookup(ctx, "41", "car"); ok {
		t.Fatal("cancelled lookup passed")
	}
	if g.stable(context.Background()) != nil {
		t.Fatal("unchanged input refused")
	}
	other := p + ".next"
	_ = os.WriteFile(other, raw, 0600)
	_ = os.Rename(other, p)
	if g.stable(context.Background()) == nil {
		t.Fatal("replaced original accepted")
	}
}
func TestPinnedCountryFileHashRoleAndCanonicalPaths(t *testing.T) {
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	p := filepath.Join(root, "x")
	_ = os.WriteFile(p, []byte("sealed input"), 0600)
	sum := sha256.Sum256([]byte("sealed input"))
	h := hex.EncodeToString(sum[:])
	f, _, e := readPin(context.Background(), p, h, 20)
	if e != nil {
		t.Fatal(e)
	}
	f.Close()
	for _, c := range []struct {
		name, hash string
		limit      int64
	}{{p, strings.Repeat("0", 64), 20}, {p, h, 5}, {root, h, 20}} {
		if f, _, e = readPin(context.Background(), c.name, c.hash, c.limit); e == nil {
			f.Close()
			t.Fatal("unsafe pin passed")
		}
	}
	link := filepath.Join(root, "link")
	_ = os.Symlink(p, link)
	if _, _, e = readPin(context.Background(), link, h, 20); e == nil {
		t.Fatal("symlink passed")
	}
}

// The engine may sit beside the release service on a compose network, never at an
// arbitrary host; the QA proof binds inputs by hash, wherever they are served from.
func TestEngineHostAndRelocatedQAInputs(t *testing.T) {
	h := strings.Repeat("a", 64)
	c := Config{ServingFile: "/data/serving.json", ServingSHA: h, Directory: "/data/graph", BuildSHA: h, AccessFile: "/data/index.bin", AccessSHA: h,
		CorpusFile: "/data/corpus.json", CorpusSHA: h, QAFile: "/data/qa.json", QASHA: h}
	for raw, want := range map[string]bool{"http://127.0.0.1:8002": true, "http://valhalla:8002": true, "http://valhalla": false,
		"http://maps.example.com:8002": false, "https://valhalla:8002": false, "http://Valhalla:8002": false, "http://valhalla:8002/x": false, "http://10.0.0.2:8002": false} {
		c.EngineURL = raw
		if Valid(c) != want {
			t.Fatalf("%s: valid=%v", raw, !want)
		}
	}
	inputs := map[string]string{"/Users/someone/graph/build.json": h, "/Users/someone/corpus.json": strings.Repeat("b", 64)}
	if !pinned(inputs, "build.json", h) || pinned(inputs, "build.json", strings.Repeat("b", 64)) || pinned(inputs, "corpus.json", h) || !pinned(inputs, "corpus.json", strings.Repeat("b", 64)) {
		t.Fatal("QA inputs must match by base name and hash")
	}
}

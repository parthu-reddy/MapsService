package countryrouting

import (
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"time"

	"mapsservice.local/maps/internal/routinggraph"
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
	clock := time.Unix(1_800_000_000, 0)
	g := &Graph{access: f, rows: 3, pins: []filePin{{p, at}}, now: func() time.Time { return clock }}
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
	// A passed sweep is reused for under one second, never longer.
	clock = clock.Add(time.Second - time.Nanosecond)
	if g.stable(context.Background()) != nil {
		t.Fatal("passed sweep not reused within the bound")
	}
	clock = clock.Add(time.Nanosecond)
	if g.stable(context.Background()) == nil {
		t.Fatal("replaced original accepted after the reuse bound")
	}
	// A failure is never reused: every later call sweeps and fails again.
	if g.stable(context.Background()) == nil {
		t.Fatal("failed sweep reused as a pass")
	}
	// A clock that steps backwards cannot extend a pass.
	current, _ := os.Lstat(p)
	g2 := &Graph{pins: []filePin{{p, current}}, now: func() time.Time { return clock }}
	if g2.stable(context.Background()) != nil {
		t.Fatal("current file refused")
	}
	_ = os.WriteFile(other, raw, 0600)
	_ = os.Rename(other, p)
	clock = clock.Add(-time.Millisecond)
	if g2.stable(context.Background()) == nil {
		t.Fatal("pass extended by a clock that stepped backwards")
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

// testdata/valhalla-native.json is the pinned national graph's build recipe; the
// expected serving document is shared with scripts/national/valhalla_serving.py.
func TestServingDerivationMatchesSharedFixtureAndRefusesOtherDocuments(t *testing.T) {
	native, err := os.ReadFile("testdata/valhalla-native.json")
	if err != nil {
		t.Fatal(err)
	}
	expectedRaw, err := os.ReadFile("testdata/valhalla-serving.json")
	if err != nil {
		t.Fatal(err)
	}
	var expected map[string]any
	if json.Unmarshal(expectedRaw, &expected) != nil {
		t.Fatal("fixture")
	}
	got, err := DeriveServing(native)
	if err != nil || !reflect.DeepEqual(got, expected) {
		t.Fatalf("derived serving differs from the shared fixture: %v", err)
	}
	m := got["mjolnir"].(map[string]any)
	if m["max_cache_size"] != float64(1<<28) || m["global_synchronized_cache"] != false {
		t.Fatalf("serving cache %v %v", m["max_cache_size"], m["global_synchronized_cache"])
	}
	if s := got["httpd"].(map[string]any)["service"].(map[string]any); s["timeout_seconds"] != float64(ServingTimeoutSeconds) {
		t.Fatalf("serving timeout %v: without one the engine keeps every request it ever answered", s["timeout_seconds"])
	}
	// The build recipe keeps its own 64 MiB cap; only serving changes.
	var original map[string]any
	_ = json.Unmarshal(native, &original)
	if original["mjolnir"].(map[string]any)["max_cache_size"] != float64(64<<20) {
		t.Fatal("fixture is not the pinned build recipe")
	}
	for name, mutate := range map[string]func(map[string]any){
		"already synchronized": func(d map[string]any) { d["mjolnir"].(map[string]any)["global_synchronized_cache"] = true },
		"no cache limit":       func(d map[string]any) { delete(d["mjolnir"].(map[string]any), "max_cache_size") },
		"no httpd":             func(d map[string]any) { delete(d, "httpd") },
		"timeout already set": func(d map[string]any) {
			d["httpd"].(map[string]any)["service"].(map[string]any)["timeout_seconds"] = float64(5)
		},
		"no mjolnir": func(d map[string]any) { delete(d, "mjolnir") },
		"verbose already on": func(d map[string]any) {
			d["service_limits"].(map[string]any)["status"].(map[string]any)["allow_verbose"] = true
		},
	} {
		var doc map[string]any
		_ = json.Unmarshal(native, &doc)
		mutate(doc)
		raw, _ := json.Marshal(doc)
		if _, err := DeriveServing(raw); err != ErrInvalid {
			t.Fatalf("%s: accepted", name)
		}
	}
}

// The engine's timeout counts from the arrival of the request, so it must leave a whole country route, the longest
// request there is, and the client's own deadline far behind.
func TestTheEngineTimeoutCannotCutOffTheLongestRoute(t *testing.T) {
	if timeout := ServingTimeoutSeconds * time.Second; timeout < 3*routinggraph.CountryBudget {
		t.Fatalf("engine timeout %s against a country budget of %s", timeout, routinggraph.CountryBudget)
	}
}

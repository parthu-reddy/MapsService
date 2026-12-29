package enginejobs

import (
	"context"
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/searchindex"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"
)

func policy() Policy {
	return Policy{Version: Version, Image: "owned/valhalla@sha256:" + strings.Repeat("a", 64), Binaries: map[string]string{"valhalla_build_tiles": strings.Repeat("b", 64), "valhalla_build_config": strings.Repeat("c", 64)}, DiskBytes: 8 << 20, MaxFiles: 64, Attempts: 4, TimeoutSeconds: 10, IDTableSize: 1000}
}
func tilePolicy() Policy {
	p := policy()
	p.Version, p.IDTableSize = TileVersion, 0
	p.Binaries = map[string]string{"java": strings.Repeat("a", 64)}
	p.Tile = &TilePolicy{Resources: map[string]string{"MapsProfile.java": strings.Repeat("b", 64), "schema.v1.json": strings.Repeat("c", 64), "jib-classpath-file": strings.Repeat("d", 64)}, Bounds: []float64{77.58, 12.96, 77.62, 13}}
	return p
}
func searchPolicy() Policy {
	p := policy()
	p.Version = SearchVersion
	p.IDTableSize = 0
	p.Image = searchindex.EngineImage
	p.Binaries = map[string]string{"bash": strings.Repeat("a", 64), "nominatim": strings.Repeat("b", 64), "pg_dump": strings.Repeat("c", 64)}
	p.Search = &SearchPolicy{RuntimeFiles: 16384, Resources: map[string]string{"job-native.sh": strings.Repeat("a", 64), "job-check.py": strings.Repeat("b", 64)}, Canaries: []searchindex.Canary{{Query: "Owned Cafe", Type: "node", ID: 101, Lon: 77.6, Lat: 12.98}}}
	return p
}
func root(t *testing.T) *os.Root {
	t.Helper()
	r, e := os.OpenRoot(t.TempDir())
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() { r.Close() })
	return r
}
func requireCode(t *testing.T, e error, want string) {
	t.Helper()
	_, code := SafeCause(e)
	if e == nil || code != want {
		t.Fatalf("want %s, got %v (%s)", want, e, code)
	}
}

func TestPolicyIdentityAndBoundaries(t *testing.T) {
	p := policy()
	raw, _ := json.Marshal(p)
	if _, e := LoadPolicy(raw); e != nil {
		t.Fatal(e)
	}
	for _, mutate := range []func(*Policy){func(p *Policy) { p.Attempts = 5 }, func(p *Policy) { p.DiskBytes = 1<<30 + 1 }, func(p *Policy) { p.TimeoutSeconds = 301 }, func(p *Policy) { p.MaxFiles = 4097 }, func(p *Policy) { p.Binaries["extra"] = strings.Repeat("d", 64) }, func(p *Policy) { p.Image = "unversioned:latest" }, func(p *Policy) { p.IDTableSize = 999 }} {
		p = policy()
		mutate(&p)
		b, _ := json.Marshal(p)
		_, e := LoadPolicy(b)
		requireCode(t, e, "INVALID_ENGINE_POLICY")
	}
	for _, b := range [][]byte{append(raw, []byte(` {}`)...), []byte(`{"version":"a","version":"b"}`), []byte(`{"unknown":true}`)} {
		_, e := LoadPolicy(b)
		requireCode(t, e, "INVALID_ENGINE_POLICY")
	}
	p = tilePolicy()
	raw, _ = json.Marshal(p)
	if _, e := LoadPolicy(raw); e != nil {
		t.Fatal(e)
	}
	for _, mutate := range []func(*Policy){
		func(p *Policy) { p.Tile.Bounds = p.Tile.Bounds[:3] },
		func(p *Policy) { p.Tile.Bounds = append(p.Tile.Bounds, 1) },
		func(p *Policy) { p.Tile.Bounds[2] = 180 },
		func(p *Policy) { p.Tile.Bounds[3] = p.Tile.Bounds[1] },
		func(p *Policy) { p.Tile.Resources["unknown"] = strings.Repeat("e", 64) },
		func(p *Policy) { delete(p.Tile.Resources, "schema.v1.json") },
		func(p *Policy) { p.Binaries = policy().Binaries },
		func(p *Policy) { p.IDTableSize = 1000 },
		func(p *Policy) { p.Version = Version },
	} {
		p = tilePolicy()
		mutate(&p)
		raw, _ := json.Marshal(p)
		_, e := LoadPolicy(raw)
		requireCode(t, e, "INVALID_ENGINE_POLICY")
	}
	p = searchPolicy()
	raw, _ = json.Marshal(p)
	if _, e := LoadPolicy(raw); e != nil {
		t.Fatal(e)
	}
	for _, mutate := range []func(*Policy){
		func(p *Policy) { p.Search.Canaries = nil }, func(p *Policy) { p.Search.RuntimeFiles = 32769 }, func(p *Policy) { p.Search.RuntimeFiles = 0 }, func(p *Policy) { p.Search.Canaries[0].Type = "way" }, func(p *Policy) { p.Search.Canaries[0].Lat = 91 }, func(p *Policy) { p.Search.Canaries = append(p.Search.Canaries, p.Search.Canaries[0]) }, func(p *Policy) { p.IDTableSize = 1000 }, func(p *Policy) { p.Image = policy().Image }, func(p *Policy) { p.Search.Resources["unreviewed"] = strings.Repeat("d", 64) }, func(p *Policy) { p.Tile = tilePolicy().Tile },
	} {
		p = searchPolicy()
		mutate(&p)
		raw, _ = json.Marshal(p)
		_, e := LoadPolicy(raw)
		requireCode(t, e, "INVALID_ENGINE_POLICY")
	}
}

func TestDurableEventsAndNoClobber(t *testing.T) {
	for _, version := range []string{Version, TileVersion, SearchVersion} {
		t.Run(version, func(t *testing.T) {
			r := root(t)
			s := State{Version: version, Attempt: 1, Key: "fixture"}
			if e := checkpoint(r, &s, "running", "native_build", ""); e != nil {
				t.Fatal(e)
			}
			first, _ := r.ReadFile("event-001.json")
			if e := checkpoint(r, &s, "interrupted", "native_build", "PREVIOUS_WORKER_EXITED"); e != nil {
				t.Fatal(e)
			}
			got, e := load(r)
			if e != nil || got.Event != 2 || got.Status != "interrupted" {
				t.Fatalf("%+v %v", got, e)
			}
			if e := publish(r, "event-001.json", []byte("replace")); e == nil {
				t.Fatal("clobbered immutable event")
			}
			after, _ := r.ReadFile("event-001.json")
			if string(first) != string(after) {
				t.Fatal("history changed")
			}
			_ = r.WriteFile("event-002.json", []byte(`{"state":{}}`), 0600)
			_, e = load(r)
			requireCode(t, e, "JOB_CHECKPOINT_CORRUPT")
		})
	}
}

func TestSearchSeparateDatabaseBudgetResourcesAndOutput(t *testing.T) {
	r, db, resources := root(t), root(t), root(t)
	p := searchPolicy()
	p.runtime = db
	for n := range p.Search.Resources {
		raw := []byte("pinned " + n)
		_ = resources.WriteFile(n, raw, 0600)
		p.Search.Resources[n] = digest.Hex(raw)
	}
	if e := searchResources(context.Background(), resources.Name(), p); e != nil {
		t.Fatal(e)
	}
	_ = resources.WriteFile("job-native.sh", []byte("changed"), 0600)
	requireCode(t, searchResources(context.Background(), resources.Name(), p), "ENGINE_IDENTITY_MISMATCH")
	_ = r.WriteFile("dump", make([]byte, 17), 0600)
	_ = db.WriteFile("database", make([]byte, 19), 0600)
	p.DiskBytes = controlReserve + 36
	if e := withinBudget(context.Background(), r, p); e != nil {
		t.Fatal(e)
	}
	p.DiskBytes--
	requireCode(t, withinBudget(context.Background(), r, p), "JOB_DISK_QUOTA")
	p.DiskBytes++
	p.MaxFiles = 1
	_ = r.WriteFile("extra", []byte{}, 0600)
	requireCode(t, withinBudget(context.Background(), r, p), "JOB_FILE_QUOTA")
	requireCode(t, verifyOutput(p, map[string]File{"tiles/a.gph": {Bytes: 100}}), "ENGINE_OUTPUT_EMPTY")
	if e := verifyOutput(p, map[string]File{"index.dump": {Bytes: 17}, "native-proof.json": {Bytes: 100}}); e != nil {
		t.Fatal(e)
	}
}

func TestTileRecipeResourcesSourceAndOutput(t *testing.T) {
	r := root(t)
	p := tilePolicy()
	for n := range p.Tile.Resources {
		raw := []byte("independent resource " + n)
		if e := r.WriteFile(n, raw, 0600); e != nil {
			t.Fatal(e)
		}
		p.Tile.Resources[n] = digest.Hex(raw)
	}
	if e := tileResources(context.Background(), r.Name(), p); e != nil {
		t.Fatal(e)
	}
	if e := r.WriteFile("schema.v1.json", []byte("changed"), 0600); e != nil {
		t.Fatal(e)
	}
	requireCode(t, tileResources(context.Background(), r.Name(), p), "ENGINE_IDENTITY_MISMATCH")
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if !errors.Is(tileResources(ctx, r.Name(), p), context.Canceled) {
		t.Fatal("resource verification ignored cancellation")
	}
	for _, raw := range []string{`{"synthetic":false}`, `{}`, `invalid`} {
		_ = r.WriteFile("source-manifest.json", []byte(raw), 0600)
		requireCode(t, syntheticTileSource(r), "SOURCE_NOT_ADMITTED")
	}
	_ = r.WriteFile("source-manifest.json", []byte(`{"synthetic":true}`), 0600)
	if e := syntheticTileSource(r); e != nil {
		t.Fatal(e)
	}
	want := []string{"-Xmx768m", "-Duser.timezone=UTC", "-cp", "@/engine/jib-classpath-file", "/engine/MapsProfile.java", "--osm-path=/prepared/source.osm.pbf", "--output=/attempt/basemap.mbtiles", "--tmpdir=/attempt/scratch", "--bounds=77.58,12.96,77.62,13", "--minzoom=0", "--maxzoom=14", "--threads=1", "--mmap-temp=false", "--download=false", "--fetch-wikidata=false"}
	args, _ := json.Marshal(tileArgs(p, "/attempt", "/prepared", "/engine"))
	expected, _ := json.Marshal(want)
	if string(args) != string(expected) {
		t.Fatalf("recipe changed: %s", args)
	}
	requireCode(t, verifyOutput(p, map[string]File{"tiles/a.gph": {Bytes: 100}}), "ENGINE_OUTPUT_EMPTY")
	if e := verifyOutput(p, map[string]File{"basemap.mbtiles": {Bytes: 8 << 20}}); e != nil {
		t.Fatal(e)
	}
	requireCode(t, verifyOutput(p, map[string]File{"basemap.mbtiles": {Bytes: 8<<20 + 1}}), "JOB_DISK_QUOTA")
}

func TestWorkspaceLockTreeIntegrityAndQuotas(t *testing.T) {
	r := root(t)
	a, e := lock(r, "worker")
	if e != nil {
		t.Fatal(e)
	}
	_, e = lock(r, "worker")
	requireCode(t, e, "ENGINE_WORKER_BUSY")
	a.Close()
	a, e = lock(r, "worker")
	if e != nil {
		t.Fatal("lock did not release", e)
	}
	a.Close()
	_ = r.Remove("worker")
	_ = r.Mkdir("tiles", 0700)
	_ = r.WriteFile("tiles/0.gph", []byte("independent-graph"), 0600)
	before, e := inventory(context.Background(), r, policy(), true)
	if e != nil || before["tiles/0.gph"].Bytes != 17 {
		t.Fatalf("%+v %v", before, e)
	}
	_ = r.WriteFile("tiles/0.gph", []byte("different-graph"), 0600)
	after, e := inventory(context.Background(), r, policy(), true)
	if e != nil || sameTree(before, after) {
		t.Fatal("corruption missed", e)
	}
	p := policy()
	p.DiskBytes = controlReserve + 15
	_, e = inventory(context.Background(), r, p, false)
	if e != nil {
		t.Fatal("exact quota refused", e)
	}
	p.DiskBytes--
	_, e = inventory(context.Background(), r, p, false)
	requireCode(t, e, "JOB_DISK_QUOTA")
	_ = r.Symlink("/private/foreign", "tiles/link")
	_, e = inventory(context.Background(), r, policy(), false)
	requireCode(t, e, "UNSAFE_JOB_WORKSPACE")
	foreign := t.TempDir()
	if e := r.Symlink(filepath.Join(foreign, "keep"), "control.tmp"); e != nil {
		t.Fatal(e)
	}
	requireCode(t, publish(r, "new", []byte("x")), "UNSAFE_JOB_WORKSPACE")
}

// Children that hold no pipe of the engine, still being started when it is cancelled, must not outlive the job.
func TestACancelledEngineLeavesNoQuietChild(t *testing.T) {
	for _, full := range []bool{false, true} {
		for range 12 {
			r := root(t)
			ctx, cancel := context.WithCancel(context.Background())
			wrote := make(chan struct{})
			go func() {
				defer close(wrote)
				for limit := time.Now().Add(5 * time.Second); time.Now().Before(limit); time.Sleep(time.Millisecond) {
					if raw, e := r.ReadFile("group"); e == nil && len(raw) > 0 {
						break
					}
				}
				time.Sleep(40 * time.Millisecond) // now it is starting its children
				if full {
					_ = r.Mkdir("many", 0700)
					for i := range policy().MaxFiles * 9 {
						_ = r.WriteFile("many/"+strconv.Itoa(i), nil, 0600)
					}
				} else {
					cancel()
				}
			}()
			e := native(ctx, r, policy(), r.Name(), "/bin/sh", []string{"-c", `printf $$ > group; i=0; while [ $i -lt 400 ]; do sleep 5 >/dev/null 2>&1 & i=$((i+1)); done; wait`}, nil, nil, nil)
			cancel()
			<-wrote // or its last files arrive while the folder is removed
			if e == nil || full == errors.Is(e, context.Canceled) {
				t.Fatal(full, e)
			}
			raw, _ := r.ReadFile("group")
			group, _ := strconv.Atoi(string(raw))
			if group < 2 {
				t.Fatal("the engine did not start")
			}
			if e = syscall.Kill(-group, 0); !errors.Is(e, syscall.ESRCH) {
				_ = syscall.Kill(-group, syscall.SIGKILL)
				t.Fatal("a child outlived its engine", full, e)
			}
		}
	}
}

// An engine that ends by itself, well or badly, leaves nobody who could still write in the job's folder.
func TestAnEndedEngineLeavesNoChild(t *testing.T) {
	for status, want := range map[string]string{"0": "", "3": "ENGINE_BUILD_FAILED"} {
		r := root(t)
		e := native(context.Background(), r, policy(), r.Name(), "/bin/sh", []string{"-c", `printf $$ > group; sleep 5 >/dev/null 2>&1 & exit ` + status}, nil, nil, nil)
		if (want == "") != (e == nil) || e != nil && !strings.HasPrefix(e.Error(), want+":") {
			t.Fatal(status, e)
		}
		raw, _ := r.ReadFile("group")
		group, _ := strconv.Atoi(string(raw))
		if group < 2 {
			t.Fatal("the engine did not start")
		}
		if e = syscall.Kill(-group, 0); !errors.Is(e, syscall.ESRCH) {
			_ = syscall.Kill(-group, syscall.SIGKILL)
			t.Fatal("a child outlived its engine", status, e)
		}
	}
}

func TestNativeCancellationKillsDescendantsAndReleasesResources(t *testing.T) {
	r := root(t)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	ready := filepath.Join(r.Name(), "ready")
	leak := filepath.Join(r.Name(), "leak")
	guard, e := lock(r, "guard")
	if e != nil {
		t.Fatal(e)
	}
	started := make(chan struct{})
	done := make(chan error, 1)
	// Only the process fixture uses a shell. The product only launches the two
	// fixed, hash-pinned Valhalla tools and never accepts shell text.
	go func() {
		done <- native(ctx, r, policy(), r.Name(), "/bin/sh", []string{"-c", `(sleep 1; printf leaked > "$2") & printf ready > "$1"; wait`, "fixture", ready, leak}, nil, guard, func() { close(started) })
	}()
	deadline := time.After(2 * time.Second)
	for {
		if _, e := os.Stat(ready); e == nil {
			break
		}
		select {
		case <-deadline:
			t.Fatal("fixture never started")
		case <-time.After(5 * time.Millisecond):
		}
	}
	<-started
	guard.Close()
	_, e = lock(r, "guard")
	requireCode(t, e, "ENGINE_WORKER_BUSY")
	cancel()
	select {
	case e := <-done:
		if !errors.Is(e, context.Canceled) {
			t.Fatal(e)
		}
	case <-time.After(time.Second):
		t.Fatal("native process leaked")
	}
	recovered, e := lock(r, "guard")
	if e != nil {
		t.Fatal("inherited lock did not release", e)
	}
	recovered.Close()
	time.Sleep(1100 * time.Millisecond)
	if _, e := os.Stat(leak); !errors.Is(e, os.ErrNotExist) {
		t.Fatal("descendant survived cancellation")
	}
	if e := native(context.Background(), r, policy(), r.Name(), "/bin/sh", []string{"-c", "exit 0"}, nil, nil, nil); e != nil {
		t.Fatal("process slot did not recover", e)
	}
}

func TestNativeDiskMonitorAndSafeErrors(t *testing.T) {
	r := root(t)
	p := policy()
	p.DiskBytes = controlReserve + 32
	e := native(context.Background(), r, p, r.Name(), "/bin/sh", []string{"-c", "printf 123456789012345678901234567890123 > payload; sleep 10"}, nil, nil, nil)
	requireCode(t, e, "JOB_DISK_QUOTA")
	for _, err := range []error{errors.New("private-dsn-geometry-canary"), os.ErrPermission} {
		cause, code := SafeCause(err)
		if cause != "dependency" || code != "ENGINE_UNAVAILABLE" {
			t.Fatal("unsafe cause", cause, code)
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Millisecond)
	defer cancel()
	_ = r.Remove("payload")
	e = native(ctx, r, policy(), r.Name(), "/bin/sh", []string{"-c", "sleep 10"}, nil, nil, nil)
	if !errors.Is(e, context.DeadlineExceeded) {
		t.Fatal(e)
	}
}

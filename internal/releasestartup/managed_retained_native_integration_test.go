//go:build integration

package releasestartup

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	"mapsservice.local/maps/internal/nativelease"
	"mapsservice.local/maps/internal/routinggraph"
)

// Distinct from single-child ownership and external-engine release-pool proof:
// two sealed graphs, independently relocated runtimes, one physical lock domain.
func TestNativeManagedRetainedGraphIsolation(t *testing.T) {
	if os.Getenv("MAPS_NATIVE_READER_FIXTURE") != "owned-disposable" {
		t.Skip("owned pinned native fixture required")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 115*time.Second)
	defer cancel()
	base, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	control := filepath.Join(base, "leases")
	if os.Mkdir(control, 0700) != nil || os.WriteFile(filepath.Join(control, nativelease.MarkerName), []byte(nativelease.Marker), 0600) != nil {
		t.Fatal("owned control")
	}
	executable, err := exec.LookPath("valhalla_service")
	if err != nil {
		t.Fatal(err)
	}
	executable, err = filepath.EvalSymlinks(executable)
	if err != nil {
		t.Fatal(err)
	}
	raw, err := os.ReadFile(executable)
	if err != nil {
		t.Fatal(err)
	}
	exeSum := sha256.Sum256(raw)
	configs := []Config{}
	roots := []*os.Root{}
	pins := map[string]string{}
	for i, directory := range []string{"/data", "/fixtures/g2"} {
		root, err := os.OpenRoot(directory)
		if err != nil {
			t.Fatal(err)
		}
		defer root.Close()
		roots = append(roots, root)
		manifest, err := routinggraph.Verify(ctx, root)
		if err != nil {
			t.Fatal(err)
		}
		names := []string{"manifest.json"}
		for name := range manifest.Files {
			names = append(names, name)
		}
		for _, name := range names {
			raw, err := os.ReadFile(directory + "/" + name)
			if err != nil {
				t.Fatal(err)
			}
			s := sha256.Sum256(raw)
			pins[directory+"/"+name] = hex.EncodeToString(s[:])
		}
		sealed, err := os.ReadFile(directory + "/valhalla.json")
		if err != nil {
			t.Fatal(err)
		}
		// Independent test fixture transforms explicit fields, then the production
		// validator compares the complete document against its own allowed changes.
		var document map[string]any
		decoder := json.NewDecoder(bytes.NewReader(sealed))
		decoder.UseNumber()
		if decoder.Decode(&document) != nil {
			t.Fatal("fixture recipe")
		}
		for _, pair := range [][2]string{{"additional_data", "elevation"}, {"mjolnir", "tile_dir"}, {"mjolnir", "admin"}, {"mjolnir", "landmarks"}, {"mjolnir", "timezone"}, {"mjolnir", "transit_dir"}, {"mjolnir", "transit_feeds_dir"}} {
			object := document[pair[0]].(map[string]any)
			value := object[pair[1]].(string)
			object[pair[1]] = strings.Replace(value, "/data/", directory+"/", 1)
		}
		port := strconv.Itoa(18002 + i)
		service := document["httpd"].(map[string]any)["service"].(map[string]any)
		service["listen"] = "tcp://127.0.0.1:" + port
		service["interrupt"] = "ipc:///tmp/maps-managed-" + port + "-interrupt"
		service["loopback"] = "ipc:///tmp/maps-managed-" + port + "-loopback"
		for _, name := range []string{"loki", "thor", "odin", "meili"} {
			document[name].(map[string]any)["service"].(map[string]any)["proxy"] = "ipc:///tmp/maps-managed-" + port + "-" + name
		}
		runtime, err := json.Marshal(document)
		if err != nil {
			t.Fatal(err)
		}
		runtimeFile := filepath.Join(base, "runtime-"+port+".json")
		if os.WriteFile(runtimeFile, runtime, 0400) != nil {
			t.Fatal("runtime file")
		}
		runtimeSum := sha256.Sum256(runtime)
		pins[runtimeFile] = hex.EncodeToString(runtimeSum[:])
		c := configuration()
		c.GraphDirectory = directory
		c.GraphEngineURL = "http://127.0.0.1:" + port
		c.ManagedGraph = &ManagedGraphConfig{Version: 2, LeaseDirectory: control, ReleaseSetSHA256: strings.Repeat(strconv.Itoa(i+1), 64), GraphRelease: manifest.Release, Executable: executable, ExecutableSHA256: hex.EncodeToString(exeSum[:]), RuntimeFile: runtimeFile, RuntimeSHA256: hex.EncodeToString(runtimeSum[:])}
		configs = append(configs, c)
	}
	pins[executable] = hex.EncodeToString(exeSum[:])
	configs[0].Retained = map[string]Config{configs[1].ManagedGraph.ReleaseSetSHA256: configs[1]}
	if configs[0].validate() != nil {
		t.Fatal("retained topology")
	}
	for _, kind := range []string{"hash", "limits", "private"} {
		bad := configs[0]
		m := *bad.ManagedGraph
		bad.ManagedGraph = &m
		switch kind {
		case "hash":
			m.RuntimeSHA256 = strings.Repeat("a", 64)
		case "limits":
			raw, _ := os.ReadFile(m.RuntimeFile)
			raw = bytes.Replace(raw, []byte(`"drain_seconds":28`), []byte(`"drain_seconds":0`), 1)
			m.RuntimeFile = filepath.Join(base, "invalid-limits.json")
			if os.WriteFile(m.RuntimeFile, raw, 0400) != nil {
				t.Fatal("bad runtime")
			}
			s := sha256.Sum256(raw)
			m.RuntimeSHA256 = hex.EncodeToString(s[:])
		case "private":
			bad.DatabaseFile = m.RuntimeFile
		}
		if child, err := startManagedGraph(ctx, bad, m.ReleaseSetSHA256); err == nil || child != nil {
			t.Fatal("unsafe runtime spawned child", kind, err)
		}
	}
	children := []*managedGraph{}
	cleanup := func() {
		bounded, stop := context.WithTimeout(context.Background(), 35*time.Second)
		defer stop()
		stops := []func(context.Context) error{}
		for _, child := range children {
			stops = append(stops, child.stop)
		}
		if drainManaged(bounded, stops) != nil {
			if drainManaged(bounded, stops) != nil {
				t.Error("native cleanup")
			}
		}
	}
	defer cleanup()
	for _, c := range configs {
		m, err := startManagedGraph(ctx, c, c.ManagedGraph.ReleaseSetSHA256)
		if m != nil {
			children = append(children, m)
		}
		if err != nil {
			t.Fatal("concurrent configured start", err)
		}
	}
	observer, err := nativelease.Open(control)
	if err != nil {
		t.Fatal(err)
	}
	defer observer.Close()
	for name := range pins {
		if err := observer.Retire(ctx, name, func(context.Context) error { t.Error("live physical reader reached action"); return nil }); !errors.Is(err, nativelease.ErrBusy) {
			t.Fatal("missing reader fence", name, err)
		}
	}
	route := func(i int) {
		t.Helper()
		pool, err := routinggraph.New(ctx, roots[i], configs[i].GraphEngineURL)
		if err != nil {
			t.Fatal(err)
		}
		defer pool.Close()
		lease, err := pool.Pin(configs[i].ManagedGraph.GraphRelease)
		if err != nil {
			t.Fatal(err)
		}
		lat := 12.97
		if i == 1 {
			lat = 13.07
		}
		result, err := lease.RouteAuto(ctx, []routinggraph.Point{{Lon: 77.592, Lat: lat}, {Lon: 77.608, Lat: lat}})
		if err != nil || result.Distance < 1700 || result.Distance > 1800 {
			t.Fatal("independent graph route", i, err, result.Distance)
		}
		wrong := 12.97
		if i == 0 {
			wrong = 13.07
		}
		if _, err := lease.RouteAuto(ctx, []routinggraph.Point{{Lon: 77.592, Lat: wrong}, {Lon: 77.608, Lat: wrong}}); err == nil {
			t.Fatal("other graph coordinates silently routed", i)
		}
	}
	route(0)
	route(1)
	if children[0].process.OwnsTCPPort(18002) != nil || children[1].process.OwnsTCPPort(18003) != nil {
		t.Fatal("independent child sockets")
	}
	began := time.Now()
	if children[0].stop(ctx) != nil {
		t.Fatal("isolated old drain")
	}
	isolated := time.Since(began)
	if children[1].process.OwnsTCPPort(18003) != nil {
		t.Fatal("old drain stopped current engine")
	}
	route(1)
	// Independently probe physical lock inodes without changing persistent state,
	// so a same-path restart remains possible. Shared executable must stay busy.
	for _, name := range []string{configs[0].ManagedGraph.RuntimeFile, "/data/manifest.json", executable} {
		key := sha256.Sum256([]byte(name))
		file, err := os.OpenFile(filepath.Join(control, hex.EncodeToString(key[:])+".lock"), os.O_RDWR, 0)
		if err != nil {
			t.Fatal(err)
		}
		err = syscall.Flock(int(file.Fd()), syscall.LOCK_EX|syscall.LOCK_NB)
		if name == executable {
			if err != syscall.EWOULDBLOCK && err != syscall.EAGAIN {
				t.Fatal("shared executable unlocked early", err)
			}
		} else if err != nil {
			t.Fatal("old reader retained after reap", err)
		}
		if err == nil {
			_ = syscall.Flock(int(file.Fd()), syscall.LOCK_UN)
		}
		file.Close()
	}
	next, err := startManagedGraph(ctx, configs[0], configs[0].ManagedGraph.ReleaseSetSHA256)
	if next != nil {
		children = append(children, next)
	}
	if err != nil {
		t.Fatal("same runtime restart", err)
	}
	route(0)
	route(1)
	began = time.Now()
	stops := []func(context.Context) error{next.stop, children[1].stop}
	bounded, stop := context.WithTimeout(ctx, 40*time.Second)
	err = drainManaged(bounded, stops)
	stop()
	parallel := time.Since(began)
	if err != nil || parallel > 35*time.Second {
		t.Fatal("concurrent bounded native drain", err, parallel)
	}
	for _, child := range children {
		select {
		case <-child.process.Done():
		default:
			t.Fatal("drain before exact reap")
		}
		if child.process.OwnsTCPPort(uint16(child.port)) == nil {
			t.Fatal("reaped listener")
		}
	}
	for name, want := range pins {
		raw, err := os.ReadFile(name)
		s := sha256.Sum256(raw)
		if err != nil || hex.EncodeToString(s[:]) != want {
			t.Fatal("immutable input changed", name, err)
		}
		if err := observer.Retire(ctx, name, func(context.Context) error { return nil }); err != nil {
			t.Fatal("reader survived complete reap", name, err)
		}
	}
	fmt.Printf("ManagedRetainedProof graphs=2 independent_routes=true runtime_mutation_refused=true old_drain_isolated=true shared_executable_protected=true restart=true all_reaped=true payloads_unchanged=true isolated_ms=%d parallel_ms=%d files=%d\n", isolated.Milliseconds(), parallel.Milliseconds(), len(pins))
}

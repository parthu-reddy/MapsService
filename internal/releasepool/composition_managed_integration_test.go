//go:build integration

package releasepool_test

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"testing"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/nativelease"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/releasestartup"
	"mapsservice.local/maps/internal/routinggraph"
)

// This separate selection reuses the three-adapter setup. Each actual native
// drain takes 28 seconds; repeating the unrelated browser/retention journeys
// would not exercise another managed lifetime contract.
func compositionManagedProduct(t *testing.T, admin *pgx.Conn, db *pgxpool.Pool, manifest releases.Manifest, descriptors, payloads map[string][]byte) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Minute)
	defer cancel()
	dir := t.TempDir()
	write := func(name string, raw []byte) {
		t.Helper()
		if err := os.WriteFile(name, raw, 0600); err != nil {
			t.Fatal("owned configuration write", err)
		}
	}
	for _, name := range []string{"descriptors", "leases", "web", "empty-web"} {
		if err := os.Mkdir(filepath.Join(dir, name), 0700); err != nil {
			t.Fatal(err)
		}
	}
	write(filepath.Join(dir, "leases", nativelease.MarkerName), []byte(nativelease.Marker))
	write(filepath.Join(dir, "web", "index.html"), []byte("<!doctype html><title>Owned native host fixture</title>"))
	write(filepath.Join(dir, "dsn"), []byte("host=/var/run/postgresql user=www-data dbname=maps sslmode=disable"))
	write(filepath.Join(dir, "cursor-key"), bytes.Repeat([]byte{47}, 32))
	for kind, raw := range descriptors {
		write(filepath.Join(dir, "descriptors", kind+".json"), raw)
	}
	published, _ := prepareCompositionPublication(t, ctx, admin, db, manifest, descriptors, payloads)
	root, err := os.OpenRoot("/data")
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	graph, err := routinggraph.Verify(ctx, root)
	if err != nil {
		t.Fatal(err)
	}
	executable, err := exec.LookPath("valhalla_service")
	if err != nil {
		t.Fatal(err)
	}
	executable, err = filepath.EvalSymlinks(executable)
	if err != nil {
		t.Fatal(err)
	}
	rawExecutable, err := os.ReadFile(executable)
	if err != nil {
		t.Fatal(err)
	}
	c := releasestartup.Config{Version: 1, Mode: "engineering", Listen: "127.0.0.1:8780", PublicURL: "http://127.0.0.1:8780/", WebDirectory: filepath.Join(dir, "web"), DatabaseFile: filepath.Join(dir, "dsn"), CursorKeyFile: filepath.Join(dir, "cursor-key"), DescriptorsDirectory: filepath.Join(dir, "descriptors"), GraphDirectory: "/data", GraphEngineURL: "http://127.0.0.1:8002", ProfileCorpusFile: "/graphs/corpus.json", CoverageRelease: compositionReleaseID, PostalRelease: compositionReleaseID, MapDirectory: "/tiles/snapshot", AssetsDirectory: "/tiles/assets", MartinURL: os.Getenv("MAPS_RELEASE_COMPOSITION_MARTIN"), SearchDirectory: "/candidate", DiscoveryRelease: compositionReleaseID,
		ManagedGraph: &releasestartup.ManagedGraphConfig{Version: 1, LeaseDirectory: filepath.Join(dir, "leases"), ReleaseSetSHA256: published.SHA256, GraphRelease: graph.Release, Executable: executable, ExecutableSHA256: compositionDigest(rawExecutable)}}

	// Same sealed native component bytes deliberately back two distinct durable
	// sets here; different G1/G2 geography is checked by the native managed test.
	registry := releases.Store{DB: db, Engineering: true}
	nextManifest := manifest
	nextManifest.Name += "_managed_retained"
	prepared, err := registry.Prepare(ctx, startupPrincipal("author"), "managed-prepare-0002", nextManifest)
	if err != nil {
		t.Fatal("managed candidate prepare", err)
	}
	reviewed, err := registry.Review(ctx, startupPrincipal("publisher"), "managed-review-0002", prepared.SHA256, prepared.CandidateRevision, true, compositionDigest([]byte("managed retained review")))
	if err != nil {
		t.Fatal("managed candidate review", err)
	}
	originalSHA := published.SHA256
	makeRuntime := func(port int) *releasestartup.ManagedGraphConfig {
		raw, err := os.ReadFile("/data/valhalla.json")
		if err != nil {
			t.Fatal(err)
		}
		var document map[string]any
		decoder := json.NewDecoder(bytes.NewReader(raw))
		decoder.UseNumber()
		if decoder.Decode(&document) != nil {
			t.Fatal("runtime fixture")
		}
		service := document["httpd"].(map[string]any)["service"].(map[string]any)
		service["listen"] = fmt.Sprintf("tcp://127.0.0.1:%d", port)
		service["interrupt"] = fmt.Sprintf("ipc:///tmp/maps-managed-%d-interrupt", port)
		service["loopback"] = fmt.Sprintf("ipc:///tmp/maps-managed-%d-loopback", port)
		for _, name := range []string{"loki", "thor", "odin", "meili"} {
			document[name].(map[string]any)["service"].(map[string]any)["proxy"] = fmt.Sprintf("ipc:///tmp/maps-managed-%d-%s", port, name)
		}
		raw, err = json.Marshal(document)
		if err != nil {
			t.Fatal(err)
		}
		file := filepath.Join(dir, fmt.Sprintf("runtime-%d.json", port))
		write(file, raw)
		pin := *c.ManagedGraph
		pin.Version = 2
		pin.RuntimeFile = file
		pin.RuntimeSHA256 = compositionDigest(raw)
		return &pin
	}
	c.ManagedGraph = makeRuntime(18002)
	c.GraphEngineURL = "http://127.0.0.1:18002"
	next := c
	next.ManagedGraph = makeRuntime(18003)
	next.ManagedGraph.ReleaseSetSHA256 = reviewed.SHA256
	next.GraphEngineURL = "http://127.0.0.1:18003"
	c.Retained = map[string]releasestartup.Config{reviewed.SHA256: next}
	observer, err := nativelease.Open(c.ManagedGraph.LeaseDirectory)
	if err != nil {
		t.Fatal(err)
	}
	defer observer.Close()
	before := map[string]string{}
	for name := range graph.Files {
		raw, err := os.ReadFile("/data/" + name)
		if err != nil {
			t.Fatal(err)
		}
		before["/data/"+name] = compositionDigest(raw)
	}
	raw, _ := os.ReadFile("/data/manifest.json")
	before["/data/manifest.json"] = compositionDigest(raw)
	for _, name := range []string{executable, c.ManagedGraph.RuntimeFile, next.ManagedGraph.RuntimeFile} {
		raw, err := os.ReadFile(name)
		if err != nil {
			t.Fatal(err)
		}
		before[name] = compositionDigest(raw)
	}
	assertReaders := func(busy bool) {
		t.Helper()
		for name, digest := range before {
			lease, err := observer.Acquire(ctx, name)
			// Shared readers can coexist; an exclusive retirement attempt must
			// remain blocked while the actual product child owns these files.
			if err != nil {
				t.Fatal("observer acquire", err)
			}
			lease.Close()
			if !busy {
				// Independently take the existing physical lock inode without
				// writing a retirement tombstone into this reusable fixture.
				lock, e := os.OpenFile(filepath.Join(c.ManagedGraph.LeaseDirectory, compositionDigest([]byte(name))+".lock"), os.O_RDWR, 0)
				if e != nil {
					t.Fatal("physical lock absent", e)
				}
				e = syscall.Flock(int(lock.Fd()), syscall.LOCK_EX|syscall.LOCK_NB)
				lock.Close()
				if e != nil {
					t.Fatal("stopped product retained physical reader", name, e)
				}
			}
			if busy {
				if err := observer.Retire(ctx, name, func(context.Context) error { t.Error("live product reached physical action"); return nil }); !errors.Is(err, nativelease.ErrBusy) {
					t.Fatal("managed physical closure not busy", name, err)
				}
			}
			raw, e := os.ReadFile(name)
			if e != nil || compositionDigest(raw) != digest {
				t.Fatal("native input changed", name)
			}
		}
		if !busy {
			for _, port := range []string{"18002", "18003"} {
				conn, err := net.DialTimeout("tcp", "127.0.0.1:"+port, 200*time.Millisecond)
				if err == nil {
					conn.Close()
					t.Fatal("stopped product left native listener")
				}
			}
		}
		current, err := (releases.Store{DB: db, Engineering: true}).Current(ctx)
		if err != nil || current.SHA256 != published.SHA256 || current.Revision != published.ActiveRevision {
			t.Fatal("startup or shutdown changed durable publication", err)
		}
	}
	client := &http.Client{Timeout: 20 * time.Second}
	defer client.CloseIdleConnections()
	var process *exec.Cmd
	var output bytes.Buffer
	var exited chan error
	var childPIDs []int
	expectedChildren := 2
	start := func(config releasestartup.Config) {
		t.Helper()
		output.Reset()
		raw, _ := json.Marshal(config)
		configFile := filepath.Join(dir, "config.json")
		write(configFile, raw)
		process = exec.Command("/maps-release")
		process.Env = append(os.Environ(), "MAPS_RELEASE_CONFIG="+configFile)
		process.Stdout, process.Stderr = &output, &output
		if err := process.Start(); err != nil {
			t.Fatal(err)
		}
		exited = make(chan error, 1)
		go func(cmd *exec.Cmd) { exited <- cmd.Wait() }(process)
	}
	wait := func(success bool, stage string) {
		t.Helper()
		select {
		case err := <-exited:
			process = nil
			if (err == nil) != success {
				t.Fatalf("product exit success=%v err=%v logs=%s", success, err, output.String())
			}
		case <-time.After(40 * time.Second):
			t.Fatal("actual product exceeded independent native drain bound")
		}
		for _, pid := range childPIDs {
			if _, err := os.Stat("/proc/" + strconv.Itoa(pid)); !os.IsNotExist(err) {
				t.Fatal("exact managed child not reaped")
			}
		}
		childPIDs = nil
		if !success {
			found := false
			for _, line := range strings.Split(output.String(), "\n") {
				var row map[string]any
				if json.Unmarshal([]byte(line), &row) == nil && row["operation"] == "public_startup" && row["stage"] == stage {
					id, idOK := row["run_id"].(string)
					elapsed, elapsedOK := row["duration_seconds"].(float64)
					cause, causeOK := row["error_kind"].(string)
					found = idOK && len(id) == 32 && elapsedOK && elapsed >= 0 && causeOK && (cause == "configuration_invalid" || cause == "context_unavailable")
				}
			}
			if !found || bytes.Contains(output.Bytes(), []byte(dir)) || bytes.Contains(output.Bytes(), []byte("www-data")) {
				t.Fatalf("safe correlated abort diagnosis missing for %s: %s", stage, output.String())
			}
		}
		_, _ = os.Stdout.Write(output.Bytes())
		assertReaders(false)
	}
	t.Cleanup(func() {
		if process != nil {
			_ = process.Process.Signal(syscall.SIGTERM)
			select {
			case <-exited:
			case <-time.After(40 * time.Second):
				_ = process.Process.Kill()
				<-exited
			}
		}
	})
	ownedChildren := func() []int {
		t.Helper()
		// Linux assigns children to the specific calling OS thread. Go may
		// start the native child from any of its runtime threads.
		deadline := time.Now().Add(15 * time.Second)
		for time.Now().Before(deadline) {
			threads, err := filepath.Glob("/proc/" + strconv.Itoa(process.Process.Pid) + "/task/*/children")
			if err != nil {
				t.Fatal(err)
			}
			ids := map[string]bool{}
			for _, thread := range threads {
				raw, err := os.ReadFile(thread)
				if os.IsNotExist(err) {
					continue
				}
				if err != nil {
					t.Fatal("thread child inventory", err)
				}
				for _, id := range strings.Fields(string(raw)) {
					ids[id] = true
				}
			}
			if len(ids) > expectedChildren {
				t.Fatal("managed host owns unexpected children")
			}
			children := []int{}
			for id := range ids {
				cmdline, err := os.ReadFile("/proc/" + id + "/cmdline")
				if err != nil || !bytes.HasPrefix(cmdline, append([]byte(executable), 0)) {
					t.Fatal("child is not the pinned foreground engine")
				}
				pid, err := strconv.Atoi(id)
				if err != nil || pid <= 1 {
					t.Fatal("invalid child identity")
				}
				children = append(children, pid)
			}
			if len(children) == expectedChildren {
				return children
			}
			time.Sleep(25 * time.Millisecond)
		}
		t.Fatal("managed native child creation deadline")
		return nil
	}
	ready := func() {
		t.Helper()
		deadline := time.Now().Add(35 * time.Second)
		for time.Now().Before(deadline) {
			response, err := client.Get("http://127.0.0.1:8780/readyz")
			if err == nil {
				response.Body.Close()
				if response.StatusCode == 204 {
					childPIDs = ownedChildren()
					return
				}
			}
			time.Sleep(100 * time.Millisecond)
		}
		t.Fatal("managed composed product readiness deadline")
	}
	// A late web failure occurs after every real backend is warmed. The fixed
	// 28s native drain must finish before the failed process exits.
	bad := c
	bad.WebDirectory = filepath.Join(dir, "empty-web")
	bad.Retained = map[string]releasestartup.Config{}
	for hash, previous := range c.Retained {
		previous.WebDirectory = bad.WebDirectory
		bad.Retained[hash] = previous
	}
	start(bad)
	childPIDs = ownedChildren()
	wait(false, "web")
	t.Log("managed composition late web abort reaped native child")
	// Cancel only once the actual graph has passed its corpus and startup has
	// reached the map backend. An explicit barrier replaces timing guesses.
	entered := make(chan struct{}, 1)
	blocked := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		select {
		case entered <- struct{}{}:
		default:
		}
		<-r.Context().Done()
	}))
	bad = c
	bad.MartinURL = blocked.URL
	defer blocked.Close()
	start(bad)
	select {
	case <-entered:
	case <-time.After(35 * time.Second):
		t.Fatal("startup never reached native tile barrier")
	}
	expectedChildren = 1
	childPIDs = ownedChildren()
	// At the tile barrier only the first engine is launched; retained runtime
	// acquisition must not be assumed until the second bundle has warmed.

	_ = process.Process.Signal(syscall.SIGTERM)
	wait(false, "tiles")
	blocked.Close()
	t.Log("managed composition cancellation after native readiness reaped child")
	expectedChildren = 2
	for attempt := 0; attempt < 2; attempt++ {
		start(c)
		ready()
		assertReaders(true)
		base := "http://127.0.0.1:8780/api/v1/release/v1/"
		for _, path := range []string{"context", "sets/" + published.SHA256 + "/graph/capabilities", "sets/" + published.SHA256 + "/search/search?q=place:Meridian+Test+Cafe", "sets/" + published.SHA256 + "/postal/123456/geometry"} {
			response, err := client.Get(base + path)
			if err != nil {
				t.Fatal("managed composed service", err)
			}
			data, readErr := io.ReadAll(io.LimitReader(response.Body, 2<<20))
			response.Body.Close()
			if response.StatusCode != 200 || readErr != nil || !bytes.Contains(data, []byte(published.SHA256)) && path == "context" {
				t.Fatalf("managed composed service %s status=%d", path, response.StatusCode)
			}
		}
		if attempt == 0 {
			response, err := client.Get(base + "sets/" + reviewed.SHA256 + "/graph/capabilities")
			if err != nil {
				t.Fatal(err)
			}
			response.Body.Close()
			if response.StatusCode != 409 {
				t.Fatal("unpublished candidate served", response.StatusCode)
			}
			published, err = registry.Switch(ctx, startupPrincipal("publisher"), "managed-switch-0002", reviewed.SHA256, published.ActiveRevision, false)
			if err != nil {
				t.Fatal("managed switch", err)
			}
		}
		for _, hash := range []string{originalSHA, reviewed.SHA256} {
			response, err := client.Get(base + "sets/" + hash + "/graph/capabilities")
			if err != nil {
				t.Fatal(err)
			}
			response.Body.Close()
			if response.StatusCode != 200 || response.Header.Get("X-Maps-Release") != hash {
				t.Fatal("retained native set lost after switch/restart", hash, response.StatusCode)
			}
		}
		began := time.Now()
		_ = process.Process.Signal(syscall.SIGTERM)
		wait(true, "")
		t.Logf("managed retained composed startup/restart=%d engines=2 switch_and_old_pin=true exact native drain seconds=%.3f files=%d", attempt, time.Since(began).Seconds(), len(before))
	}
}

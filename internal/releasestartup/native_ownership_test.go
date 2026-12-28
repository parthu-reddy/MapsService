package releasestartup

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/nativelease"
	"mapsservice.local/maps/internal/platform/digest"
	"mapsservice.local/maps/internal/releases"
	"mapsservice.local/maps/internal/routinggraph"
)

// This fixture tests metadata/path construction only. Its graph tile is a tiny
// placeholder; the independent native collector procedure uses actual pinned
// Valhalla-built G1/G1p/G2/G4 graphs and is the engine/collection proof.
func ownershipConfigFixture(t *testing.T) (Config, string) {
	t.Helper()
	base, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	cache := filepath.Join(base, "generated")
	graph := filepath.Join(cache, "g1")
	external := filepath.Join(base, "static")
	private := filepath.Join(base, "private")
	for _, dir := range []string{cache, graph, external, private, filepath.Join(private, "leases"), filepath.Join(private, "bin"), filepath.Join(graph, "tiles/0/000")} {
		if os.MkdirAll(dir, 0700) != nil {
			t.Fatal("fixture directory")
		}
	}
	put := func(name string, raw []byte) {
		t.Helper()
		if os.WriteFile(name, raw, 0600) != nil {
			t.Fatal("fixture bytes")
		}
	}
	put(filepath.Join(cache, releases.NativeCacheMarkerName), []byte(releases.NativeCacheMarker))
	put(filepath.Join(private, "leases", nativelease.MarkerName), []byte(nativelease.Marker))
	put(filepath.Join(external, "public.txt"), []byte("owned public fixture"))
	put(filepath.Join(private, "dsn"), []byte("not read"))
	put(filepath.Join(private, "key"), []byte("not read"))
	executable := filepath.Join(private, "bin/valhalla_service")
	put(executable, []byte("metadata placeholder only"))
	source := []byte("owned source metadata placeholder")
	sourceManifest, _ := json.Marshal(map[string]any{"sha256": digest.Hex(source), "bytes": len(source)})
	sealed := []byte(`{"service_limits":{"status":{"allow_verbose":true}},"mjolnir":{"tile_dir":"/data/tiles","tile_extract":"","traffic_extract":"","concurrency":1,"id_table_size":1000},"httpd":{"service":{"listen":"tcp://*:8002","interrupt":"ipc:///tmp/interrupt","loopback":"ipc:///tmp/loopback","drain_seconds":28}},"loki":{"service":{"proxy":"ipc:///tmp/loki"}},"thor":{"service":{"proxy":"ipc:///tmp/thor"}},"odin":{"service":{"proxy":"ipc:///tmp/odin"}},"meili":{"service":{"proxy":"ipc:///tmp/meili"}}}`)
	for name, raw := range map[string][]byte{"source.osm": source, "source-manifest.json": sourceManifest, "osm-config.json": []byte(`{}`), "profile.json": []byte(`{"version":"auto-smoke-v1","locations":[{"lon":1,"lat":1},{"lon":1.001,"lat":1}],"use_highways":0.5,"min_metres":100,"max_metres":200}`), "valhalla.json": sealed, "network.osm.pbf": []byte("metadata fixture"), "tiles/0/000/001.gph": []byte("metadata graph placeholder")} {
		put(filepath.Join(graph, name), raw)
	}
	root, err := os.OpenRoot(graph)
	if err != nil {
		t.Fatal(err)
	}
	manifest, err := routinggraph.Seal(context.Background(), root)
	root.Close()
	if err != nil {
		t.Fatal("seal metadata fixture", err)
	}
	c := configuration()
	c.WebDirectory, c.DescriptorsDirectory, c.MapDirectory, c.AssetsDirectory, c.SearchDirectory = external, external, external, external, external
	c.ProfileCorpusFile = filepath.Join(external, "public.txt")
	c.DatabaseFile, c.CursorKeyFile = filepath.Join(private, "dsn"), filepath.Join(private, "key")
	c.GraphDirectory, c.GraphEngineURL = graph, "http://127.0.0.1:18002"
	runtime := strings.NewReplacer("/data/tiles", graph+"/tiles", "tcp://*:8002", "tcp://127.0.0.1:18002", "ipc:///tmp/", "ipc:///tmp/maps-managed-18002-").Replace(string(sealed))
	runtimeFile := filepath.Join(cache, "runtime-a.json")
	put(runtimeFile, []byte(runtime))
	c.ManagedGraph = &ManagedGraphConfig{Version: 2, LeaseDirectory: filepath.Join(private, "leases"), ReleaseSetSHA256: strings.Repeat("a", 64), GraphRelease: manifest.Release, Executable: executable, ExecutableSHA256: digest.Hex([]byte("metadata placeholder only")), RuntimeFile: runtimeFile, RuntimeSHA256: digest.Hex([]byte(runtime))}
	return c, cache
}

func TestConfiguredOwnershipBindsSharedGraphRuntimeAndPrivateLeaseNamespace(t *testing.T) {
	c, cache := ownershipConfigFixture(t)
	previous := c
	pin := *c.ManagedGraph
	previous.ManagedGraph = &pin
	pin.ReleaseSetSHA256 = strings.Repeat("b", 64)
	previous.GraphEngineURL = "http://127.0.0.1:18003"
	pin.RuntimeFile = filepath.Join(cache, "runtime-b.json")
	raw, err := os.ReadFile(c.ManagedGraph.RuntimeFile)
	if err != nil {
		t.Fatal(err)
	}
	raw = []byte(strings.ReplaceAll(string(raw), "18002", "18003"))
	pin.RuntimeSHA256 = digest.Hex(raw)
	if os.WriteFile(pin.RuntimeFile, raw, 0600) != nil {
		t.Fatal("retained runtime")
	}
	c.Retained = map[string]Config{pin.ReleaseSetSHA256: previous}
	raw, hash, err := BuildNativeOwnership(context.Background(), c, cache)
	if err != nil {
		t.Fatal("configured metadata inventory", err)
	}
	var catalog releases.NativeOwnership
	if json.Unmarshal(raw, &catalog) != nil {
		t.Fatal("catalog decode")
	}
	if digest.Hex(raw) != hash || catalog.LeaseDirectory != c.ManagedGraph.LeaseDirectory || len(catalog.Bindings) != 2 || len(catalog.GraphDirectories) != 2 || len(catalog.RuntimeFiles) != 2 || len(catalog.Files) != 10 {
		t.Fatal("incomplete source/runtime/lease binding", len(catalog.Files))
	}
	for _, file := range catalog.Files {
		if strings.HasPrefix(file.Name, "g1/") {
			if len(file.Sets) != 2 {
				t.Fatal("shared graph owner lost")
			}
		} else if len(file.Sets) != 1 {
			t.Fatal("runtime owner changed")
		}
	}
}

func TestConfiguredOwnershipRejectsUnboundRuntimeOrOtherRolesInCache(t *testing.T) {
	c, cache := ownershipConfigFixture(t)
	changed := c
	pin := *c.ManagedGraph
	changed.ManagedGraph = &pin
	pin.RuntimeSHA256 = strings.Repeat("0", 64)
	if _, _, err := BuildNativeOwnership(context.Background(), changed, cache); err == nil {
		t.Fatal("runtime hash was not bound")
	}
	changed = c
	changed.WebDirectory = c.GraphDirectory
	if _, _, err := BuildNativeOwnership(context.Background(), changed, cache); err == nil {
		t.Fatal("public/user role overlap accepted for native collection")
	}
}

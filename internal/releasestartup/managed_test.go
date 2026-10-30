package releasestartup

import (
	"context"
	"encoding/json"
	"errors"
	"strings"
	"testing"
	"time"
)

func relocatedConfiguration() Config {
	c := configuration()
	c.GraphDirectory, c.GraphEngineURL = "/graphs/g1", "http://127.0.0.1:18002"
	c.ManagedGraph = &ManagedGraphConfig{Version: 2, LeaseDirectory: "/leases", ReleaseSetSHA256: strings.Repeat("a", 64), GraphRelease: "sha256:" + strings.Repeat("b", 64), Executable: "/usr/local/bin/valhalla_service", ExecutableSHA256: strings.Repeat("c", 64), RuntimeFile: "/runtime/g1.json", RuntimeSHA256: strings.Repeat("d", 64)}
	return c
}

func TestManagedRetainedTopologySharesPhysicalFencesAndIsolatesSockets(t *testing.T) {
	c := relocatedConfiguration()
	previous := relocatedConfiguration()
	pin := *previous.ManagedGraph
	previous.ManagedGraph = &pin
	previous.GraphDirectory, previous.GraphEngineURL = "/graphs/g2", "http://127.0.0.1:18003"
	pin.ReleaseSetSHA256, pin.RuntimeFile = strings.Repeat("e", 64), "/runtime/g2.json"
	c.Retained = map[string]Config{pin.ReleaseSetSHA256: previous}
	raw, _ := json.Marshal(c)
	if _, err := decode(raw); err != nil {
		t.Fatal("independently bound retained topology refused", err)
	}
	for _, mutate := range []func(*Config, *Config){
		func(c, p *Config) { p.GraphEngineURL = c.GraphEngineURL },
		func(c, p *Config) { p.ManagedGraph.LeaseDirectory = "/other-leases" },
		func(c, p *Config) { p.ManagedGraph.RuntimeFile = c.ManagedGraph.RuntimeFile },
		func(c, p *Config) { p.ManagedGraph.ReleaseSetSHA256 = strings.Repeat("f", 64) },
		func(c, p *Config) { p.ManagedGraph.Version = 1 },
		func(c, p *Config) { c.ManagedGraph.LeaseDirectory = "/graphs/g2" },
		func(c, p *Config) { c.ManagedGraph.RuntimeFile = "/graphs/g1/config.json" },
		func(c, p *Config) { c.ManagedGraph.RuntimeSHA256 = "" },
		func(c, p *Config) { c.GraphEngineURL = "http://localhost:18002" },
		func(c, p *Config) { c.GraphEngineURL = "http://127.0.0.1:18006" },
		func(c, p *Config) { c.Analysis = &AnalysisConfig{} },
		func(c, p *Config) { p.ManagedGraph = nil; p.GraphEngineURL = c.GraphEngineURL },
	} {
		var v Config
		if json.Unmarshal(raw, &v) != nil {
			t.Fatal("fixture decode")
		}
		p := v.Retained[pin.ReleaseSetSHA256]
		mutate(&v, &p)
		v.Retained[pin.ReleaseSetSHA256] = p
		if v.validate() == nil {
			t.Fatal("unsafe managed topology accepted")
		}
	}
}

func TestManagedRuntimeAllowsOnlyDeclaredRelocation(t *testing.T) {
	c := relocatedConfiguration()
	sealed := []byte(`{"mjolnir":{"tile_dir":"/data/tiles","concurrency":1},"httpd":{"service":{"listen":"tcp://*:8002","interrupt":"ipc:///tmp/interrupt","loopback":"ipc:///tmp/loopback","drain_seconds":28}},"loki":{"service":{"proxy":"ipc:///tmp/loki"}},"thor":{"service":{"proxy":"ipc:///tmp/thor"}},"odin":{"service":{"proxy":"ipc:///tmp/odin"}},"meili":{"service":{"proxy":"ipc:///tmp/meili"}},"service_limits":{"auto":{"max_locations":20}}}`)
	runtime := []byte(`{"mjolnir":{"tile_dir":"/graphs/g1/tiles","concurrency":1},"httpd":{"service":{"listen":"tcp://127.0.0.1:18002","interrupt":"ipc:///tmp/maps-managed-18002-interrupt","loopback":"ipc:///tmp/maps-managed-18002-loopback","drain_seconds":28}},"loki":{"service":{"proxy":"ipc:///tmp/maps-managed-18002-loki"}},"thor":{"service":{"proxy":"ipc:///tmp/maps-managed-18002-thor"}},"odin":{"service":{"proxy":"ipc:///tmp/maps-managed-18002-odin"}},"meili":{"service":{"proxy":"ipc:///tmp/maps-managed-18002-meili"}},"service_limits":{"auto":{"max_locations":20}}}`)
	if managedRuntime(c, sealed, runtime) != nil {
		t.Fatal("exact relocation refused")
	}
	for _, pair := range [][2]string{{"/graphs/g1/tiles", "/graphs/g2/tiles"}, {"127.0.0.1:18002", "*:18002"}, {"maps-managed-18002-loki", "loki"}, {`"drain_seconds":28`, `"drain_seconds":0`}, {`"max_locations":20`, `"max_locations":200`}, {`"concurrency":1`, `"concurrency":2`}, {`"tile_dir":`, `"tile_dir":"/graphs/g1/tiles","tile_dir":`}} {
		bad := []byte(strings.Replace(string(runtime), pair[0], pair[1], 1))
		if managedRuntime(c, sealed, bad) == nil {
			t.Fatal("runtime contract mutation accepted", pair)
		}
	}
	if managedRuntime(c, sealed, append(runtime, []byte(` {}`)...)) == nil {
		t.Fatal("trailing document accepted")
	}
}

func TestManagedDrainStartsEveryChildBeforeWaitingAndRetainsErrors(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	started := make(chan int, 3)
	release := make(chan struct{})
	refused := errors.New("refused")
	stops := []func(context.Context) error{}
	for i := 0; i < 3; i++ {
		stops = append(stops, func(ctx context.Context) error {
			started <- i
			select {
			case <-release:
			case <-ctx.Done():
				return ctx.Err()
			}
			if i == 1 {
				return refused
			}
			return nil
		})
	}
	result := make(chan error, 1)
	go func() { result <- drainManaged(ctx, stops) }()
	for i := 0; i < 3; i++ {
		select {
		case <-started:
		case <-ctx.Done():
			t.Fatal("serial drain skipped another child")
		}
	}
	close(release)
	if !errors.Is(<-result, refused) {
		t.Fatal("one child's refusal lost")
	}
}

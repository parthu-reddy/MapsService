package nationaltiles

import (
	"os"
	"path/filepath"
	"testing"
)

func TestNativeMemoryTrustsTheKernelLimit(t *testing.T) {
	const limit = 4 << 30
	events := func(kills string) string {
		return "low 0\nhigh 0\nmax 812345\noom 0\noom_kill " + kills + "\noom_group_kill 0\n"
	}
	for name, c := range map[string]struct{ peak, events, code string }{
		"under the limit":                       {"1073741824\n", events("0"), ""},
		"one page over, as measured on staging": {"4294971392\n", events("0"), ""},
		"at the overshoot":                      {"4311744512\n", events("0"), ""},
		"past the overshoot":                    {"4311744513\n", events("0"), "MEMORY_MEASUREMENT_INVALID"},
		"an OOM kill under the limit":           {"4294967296\n", events("1"), "ENGINE_MEMORY_LIMIT"},
		"no OOM count":                          {"1073741824\n", "low 0\n", "MEMORY_MEASUREMENT_INVALID"},
		"events missing":                        {"1073741824\n", "", "MEMORY_MEASUREMENT_INVALID"},
		"peak missing":                          {"", events("0"), "MEMORY_MEASUREMENT_INVALID"},
		"peak not a number":                     {"max\n", events("0"), "MEMORY_MEASUREMENT_INVALID"},
		"peak zero":                             {"0\n", events("0"), "MEMORY_MEASUREMENT_INVALID"},
	} {
		t.Run(name, func(t *testing.T) {
			dir := t.TempDir()
			for file, text := range map[string]string{"memory-peak.txt": c.peak, "memory-events.txt": c.events} {
				if text != "" {
					if err := os.WriteFile(filepath.Join(dir, file), []byte(text), 0600); err != nil {
						t.Fatal(err)
					}
				}
			}
			root, err := os.OpenRoot(dir)
			if err != nil {
				t.Fatal(err)
			}
			defer root.Close()
			peak, err := nativeMemory(root, limit)
			if c.code == "" {
				if err != nil || peak < 1 {
					t.Fatalf("refused: %v", err)
				}
				return
			}
			if err == nil || err.Error() != c.code {
				t.Fatalf("got %v, want %s", err, c.code)
			}
		})
	}
}

func TestOutOfMemoryIsAKernelKillOrTheBasemapJVMsExit(t *testing.T) {
	for _, c := range []struct {
		version string
		exit    int
		killed  bool
		want    bool
	}{{Version, 3, false, true}, {Version, 137, true, true}, {Version, 1, false, false}, {Version, 4, false, false}, {RoutingVersion, 3, false, false}, {RoutingVersion, 137, true, true}} {
		if got := outOfMemory(Policy{Version: c.version}, c.exit, c.killed); got != c.want {
			t.Fatalf("%+v: got %v", c, got)
		}
	}
}

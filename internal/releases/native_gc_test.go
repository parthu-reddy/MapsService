package releases

import (
	"encoding/json"
	"errors"
	"mapsservice.local/maps/internal/platform/digest"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestNativeOwnershipRequiresExactCompleteUnambiguousCatalog(t *testing.T) {
	binding := NativeBinding{strings.Repeat("a", 64), "sha256:" + strings.Repeat("b", 64), "sha256:" + strings.Repeat("c", 64)}
	c := NativeOwnership{Version: 1, Directory: "/owned/generated-native", LeaseDirectory: "/owned/leases", GraphDirectories: map[string]string{binding.SetSHA256: "g1"}, Bindings: []NativeBinding{binding}, Files: []NativeOwnedFile{{Name: "g1/tiles/0/000/001.gph", SHA256: strings.Repeat("d", 64), Bytes: 7, Sets: []string{binding.SetSHA256}}}}
	raw, _ := json.Marshal(c)
	if _, err := validateNativeOwnership(raw, digest.Hex(raw)); err != nil {
		t.Fatal("valid explicit catalog", err)
	}
	for _, mutate := range []func(*NativeOwnership){func(c *NativeOwnership) { c.Directory = "/" }, func(c *NativeOwnership) { c.Files[0].Name = "../upload" }, func(c *NativeOwnership) { c.Files[0].Sets = []string{strings.Repeat("e", 64)} }, func(c *NativeOwnership) { c.Files = append(c.Files, c.Files[0]) }, func(c *NativeOwnership) { c.Files[0].Bytes = 0 }} {
		var bad NativeOwnership
		json.Unmarshal(raw, &bad)
		mutate(&bad)
		b, _ := json.Marshal(bad)
		if _, err := validateNativeOwnership(b, digest.Hex(b)); err == nil {
			t.Fatal("unsafe catalog accepted")
		}
	}
	duplicate := append([]byte(`{"version":2,`), raw[1:]...)
	if _, err := validateNativeOwnership(duplicate, digest.Hex(duplicate)); err == nil {
		t.Fatal("ambiguous catalog admitted")
	}
	if _, err := validateNativeOwnership(raw, strings.Repeat("0", 64)); err == nil {
		t.Fatal("unpinned ownership accepted")
	}
}

func TestEffectiveNativeReserveUsesHostContainerAndActualFilesystem(t *testing.T) {
	dir, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	root, err := os.OpenRoot(dir)
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()
	now := time.Date(2026, 10, 30, 0, 0, 0, 0, time.UTC)
	for _, test := range []struct {
		host, container, want uint64
		refused               bool
	}{{1 << 20, 2 << 20, 1 << 20, false}, {2 << 20, 1 << 20, 1 << 20, false}, {(1 << 20) - 1, 1 << 40, (1 << 20) - 1, true}, {1 << 40, (1 << 20) - 1, (1 << 20) - 1, true}, {0, 1 << 40, 0, true}} {
		capacity := NativeCapacity{MeasuredAt: now, HostAvailableBytes: test.host, ContainerAvailableBytes: test.container, ReserveBytes: 1 << 20}
		got, e := nativeAvailable(root, capacity, now)
		if got != test.want || test.refused != errors.Is(e, ErrNativeCapacity) {
			t.Fatal("effective minimum/reserve", got, e, test)
		}
	}
	for _, at := range []time.Time{time.Time{}, now.Add(time.Nanosecond), now.Add(-5*time.Minute - time.Nanosecond), now.In(time.FixedZone("non-UTC", 3600))} {
		if _, err := nativeAvailable(root, NativeCapacity{MeasuredAt: at, HostAvailableBytes: 1 << 30, ContainerAvailableBytes: 1 << 30, ReserveBytes: 1 << 20}, now); !errors.Is(err, ErrInput) {
			t.Fatal("unavailable/stale/future clock accepted", err)
		}
	}
}

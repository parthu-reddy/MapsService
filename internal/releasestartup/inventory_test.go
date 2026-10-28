package releasestartup

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"log/slog"
	"os"
	"path/filepath"
	"reflect"
	"sort"
	"strings"
	"testing"
)

func inventoryFixture(t *testing.T) (Config, string, InventoryLimits) {
	t.Helper()
	base, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	native := filepath.Join(base, "native")
	if err := os.Mkdir(native, 0700); err != nil {
		t.Fatal(err)
	}
	for name, raw := range map[string]string{"graph.gph": "native graph", "map.mbtiles": "archive bytes", "style.json": "style bytes", "search.dump": "search bytes", "corpus.json": "corpus bytes", "duplicate.gph": "native graph"} {
		if err := os.WriteFile(filepath.Join(native, name), []byte(raw), 0600); err != nil {
			t.Fatal(err)
		}
	}
	c := configuration()
	c.WebDirectory, c.DescriptorsDirectory, c.GraphDirectory = native, native, native
	c.MapDirectory, c.AssetsDirectory, c.SearchDirectory = native, native, native
	c.ProfileCorpusFile = filepath.Join(native, "corpus.json")
	c.DatabaseFile, c.CursorKeyFile = filepath.Join(base, "DO-NOT-READ-DSN"), filepath.Join(base, "DO-NOT-READ-KEY")
	for _, secret := range []string{c.DatabaseFile, c.CursorKeyFile} {
		if err := os.WriteFile(secret, []byte("private-CANARY-not-in-inventory"), 0000); err != nil {
			t.Fatal(err)
		}
	}
	previous := c
	c.Retained = map[string]Config{strings.Repeat("a", 64): previous}
	return c, native, InventoryLimits{MaxFiles: 6, MaxBytes: 1024, ReserveBytes: 1 << 20}
}

func TestNativeInventorySharedPathsContentAndCapacity(t *testing.T) {
	c, native, limits := inventoryFixture(t)
	out, err := InspectNativeFiles(context.Background(), c, limits)
	if err != nil {
		t.Fatal(err)
	}
	// Physical paths count once even across all six roles and two bundles.
	// Equal bytes at two different paths still consume two file entries.
	if len(out.Files) != 6 || out.Bytes != 72 || out.DeletionAuthorized || len(out.UnverifiedReferences) != 6 || len(out.Storage) != 1 || !out.Storage[0].ReserveSatisfied || out.Storage[0].RequiredReserveBytes != 1<<20 || out.Storage[0].MeasurementScope != "filesystem_report_not_host_or_quota_admission" {
		t.Fatal("wrong physical inventory", out)
	}
	for _, file := range out.Files {
		roles := []string{"assets", "descriptors", "graph", "map", "search", "web"}
		if filepath.Base(file.Path) == "corpus.json" {
			roles = append(roles, "profile_corpus")
		}
		sort.Strings(roles)
		expected := []FileReference{}
		for _, bundle := range []string{strings.Repeat("a", 64), "primary_configuration"} {
			for _, role := range roles {
				expected = append(expected, FileReference{bundle, role})
			}
		}
		if !reflect.DeepEqual(file.References, expected) {
			t.Fatal("shared role/reference lost", file)
		}
		if file.Path == filepath.Join(native, "graph.gph") || file.Path == filepath.Join(native, "duplicate.gph") {
			sum := sha256.Sum256([]byte("native graph"))
			if file.SHA256 != hex.EncodeToString(sum[:]) || file.Bytes != 12 {
				t.Fatal("independent file hash", file)
			}
		}
	}
	second, err := InspectNativeFiles(context.Background(), c, limits)
	if err != nil || !reflect.DeepEqual(out.Files, second.Files) {
		t.Fatal("unstable shared path inventory", err)
	}
	// Equal inclusive limits pass; either strict overrun must fail closed.
	limits.MaxBytes = 72
	if _, err := InspectNativeFiles(context.Background(), c, limits); err != nil {
		t.Fatal("exact byte cap", err)
	}
	limits.MaxBytes = 71
	if _, err := InspectNativeFiles(context.Background(), c, limits); !errors.Is(err, ErrInventoryCapacity) {
		t.Fatal("byte cap", err)
	}
	limits.MaxBytes = 1024
	limits.MaxFiles = 5
	if _, err := InspectNativeFiles(context.Background(), c, limits); !errors.Is(err, ErrInventoryCapacity) {
		t.Fatal("file cap", err)
	}
	limits.MaxFiles = 6
	limits.ReserveBytes = MaxNativeReserveBytes
	low, err := InspectNativeFiles(context.Background(), c, limits)
	if !errors.Is(err, ErrInventoryCapacity) || len(low.Storage) != 1 || low.Storage[0].ReserveSatisfied {
		t.Fatal("explicit measured reserve gate", low, err)
	}
}

func TestNativeInventoryUnsafeInputsAndSafeDiagnostics(t *testing.T) {
	c, native, limits := inventoryFixture(t)
	var sink bytes.Buffer
	previous := log
	log = slog.New(slog.NewJSONHandler(&sink, nil))
	defer func() { log = previous }()
	refuse := func(name string, c Config, ctx context.Context) {
		t.Helper()
		if _, err := InspectNativeFiles(ctx, c, limits); err == nil {
			t.Fatal("unsafe inventory accepted", name)
		}
	}
	link := filepath.Join(native, "link")
	if err := os.Symlink(c.DatabaseFile, link); err != nil {
		t.Fatal(err)
	}
	refuse("symlink to private file", c, context.Background())
	os.Remove(link)
	if err := os.Link(filepath.Join(native, "graph.gph"), link); err != nil {
		t.Fatal(err)
	}
	refuse("hardlink", c, context.Background())
	os.Remove(link)
	if err := os.Symlink(native, link); err != nil {
		t.Fatal(err)
	}
	refuse("directory symlink", c, context.Background())
	os.Remove(link)
	bad := c
	bad.Retained = nil
	bad.DatabaseFile = filepath.Join(native, "DO-NOT-READ-DSN")
	refuse("private file overlap", bad, context.Background())
	bad = c
	bad.Retained = nil
	bad.ProfileCorpusFile = c.DatabaseFile
	refuse("private single-file overlap", bad, context.Background())
	bad.ProfileCorpusFile = filepath.Dir(c.DatabaseFile)
	refuse("file role replaced by directory containing secrets", bad, context.Background())
	bad = c
	bad.Retained = nil
	bad.GraphDirectory = filepath.Join(native, "missing")
	refuse("missing native tree", bad, context.Background())
	bad.GraphDirectory = string(os.PathSeparator)
	refuse("whole filesystem root", bad, context.Background())
	bad = c
	bad.Mode = "production"
	refuse("production", bad, context.Background())
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	refuse("canceled", c, ctx)
	for _, line := range strings.Split(strings.TrimSpace(sink.String()), "\n") {
		var event map[string]any
		if json.Unmarshal([]byte(line), &event) != nil || event["operation"] != "release_native_inventory" || event["stage"] == nil || event["duration_seconds"] == nil || event["error_kind"] == nil || len(event["run_id"].(string)) != 32 {
			t.Fatal("missing actionable diagnostic", line)
		}
		if strings.Contains(line, native) || strings.Contains(line, "CANARY") || strings.Contains(line, "DSN") {
			t.Fatal("private path/content logged", line)
		}
	}
	if raw, err := os.ReadFile(filepath.Join(native, "graph.gph")); err != nil || string(raw) != "native graph" {
		t.Fatal("inspection changed input", err)
	}
}

func TestNativeInventoryPinnedConfigurationAndBoundedDirectories(t *testing.T) {
	c, native, limits := inventoryFixture(t)
	raw, _ := json.Marshal(c)
	sum := sha256.Sum256(raw)
	path := filepath.Join(filepath.Dir(native), "config.json")
	if err := os.WriteFile(path, raw, 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := LoadPinned(path, hex.EncodeToString(sum[:])); err != nil {
		t.Fatal(err)
	}
	if _, err := LoadPinned(path, strings.Repeat("0", 64)); err == nil {
		t.Fatal("changed config accepted")
	}
	link := filepath.Join(filepath.Dir(native), "config-link")
	if err := os.Symlink(path, link); err != nil {
		t.Fatal(err)
	}
	if _, err := LoadPinned(link, hex.EncodeToString(sum[:])); err == nil {
		t.Fatal("linked config accepted")
	}
	// Directory allocation is bounded before visiting children, including empty
	// subdirectories that cannot be hidden by a small regular-file count.
	for i := 0; i < 100; i++ {
		if err := os.Mkdir(filepath.Join(native, strings.Repeat("d", i+1)), 0700); err != nil {
			t.Fatal(err)
		}
	}
	limits.MaxFiles = 1
	if _, err := InspectNativeFiles(context.Background(), c, limits); !errors.Is(err, ErrInventoryCapacity) {
		t.Fatal("directory entry cap", err)
	}
}

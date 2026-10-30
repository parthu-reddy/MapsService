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

	"mapsservice.local/maps/internal/countrymap"
	"mapsservice.local/maps/internal/countryrouting"
	"mapsservice.local/maps/internal/countrysearch"
	"mapsservice.local/maps/internal/placeindex"
	"mapsservice.local/maps/internal/postaldirectory"
	"mapsservice.local/maps/internal/postalgeometry"
	"mapsservice.local/maps/internal/regionalmap"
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
	// The operator file can differ from the serving DSN and must be protected
	// before even a content hash is computed.
	limits.PrivateFiles = []string{filepath.Join(native, "graph.gph")}
	refuse("actual operator private file", bad, context.Background())
	alias := filepath.Join(filepath.Dir(native), "operator-alias")
	if err := os.Symlink(filepath.Join(native, "graph.gph"), alias); err != nil {
		t.Fatal(err)
	}
	limits.PrivateFiles = []string{alias}
	refuse("operator alias resolves into public tree", bad, context.Background())
	limits.PrivateFiles = nil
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

// A distinct configuration contract reuses the engineering byte fixtures and
// walker assertions, while checking every new regional/country role explicitly.
func TestNativeInventoryRegionalComponentRoles(t *testing.T) {
	_, native, limits := inventoryFixture(t)
	h := strings.Repeat("a", 64)
	uploads := filepath.Join(filepath.Dir(native), "uploads")
	if err := os.Mkdir(uploads, 0700); err != nil {
		t.Fatal(err)
	}
	for _, name := range []string{"directory.csv", "boundary.geojson", "index.json"} {
		if err := os.WriteFile(filepath.Join(uploads, name), []byte(name), 0600); err != nil {
			t.Fatal(err)
		}
	}
	private := filepath.Join(uploads, "PRIVATE-OPERATOR-DSN")
	if err := os.WriteFile(private, []byte("DO-NOT-HASH-PRIVATE-SIBLING"), 0000); err != nil {
		t.Fatal(err)
	}
	publicFile := filepath.Join(native, "corpus.json")
	c := Config{Version: 1, Mode: "regional_development", Listen: "127.0.0.1:8810", PublicURL: "http://127.0.0.1:8810/", WebDirectory: native,
		Regional: &regionalmap.Config{Directory: native, ManifestSHA256: h, GraphURL: "http://127.0.0.1:8001", SearchURL: "http://127.0.0.1:8002",
			Places: &placeindex.Config{Directory: native, ManifestSHA: h}, PostalDirectory: &postaldirectory.Config{Path: filepath.Join(uploads, "directory.csv"), SHA: h},
			PostalGeometry: &postalgeometry.Config{Source: filepath.Join(uploads, "boundary.geojson"), Index: filepath.Join(uploads, "index.json"), IndexSHA: h},
			CountryRouting: &countryrouting.Config{Directory: native, BuildSHA: h, ServingFile: publicFile, ServingSHA: h, AccessFile: publicFile, AccessSHA: h, CorpusFile: publicFile, CorpusSHA: h, QAFile: publicFile, QASHA: h, EngineURL: "http://127.0.0.1:8003"}},
		Country: &countrymap.Config{Directory: native, AssetsDirectory: native, QAFile: publicFile, QASHA256: h, MartinURL: "http://127.0.0.1:8004", PublicURL: "http://127.0.0.1:8810/"}}
	limits.MaxFiles, limits.PrivateFiles = 9, []string{private}
	out, err := InspectNativeFiles(context.Background(), c, limits)
	if err != nil || len(out.Files) != 9 || out.DeletionAuthorized || len(out.UnverifiedReferences) != 6 {
		t.Fatal("regional role inventory", out, err)
	}
	roles := map[string]bool{}
	for _, f := range out.Files {
		if f.Path == private {
			t.Fatal("private sibling enumerated")
		}
		for _, r := range f.References {
			roles[r.Role] = true
		}
	}
	expected := []string{"web", "regional_bundle", "places", "postal_directory", "postal_geometry_source", "postal_geometry_index", "country_graph", "country_graph_serving", "country_graph_access", "country_graph_corpus", "country_graph_qa", "country_map", "country_assets", "country_map_qa"}
	if len(roles) != len(expected) {
		t.Fatal("unexpected roles", roles)
	}
	for _, role := range expected {
		if !roles[role] {
			t.Fatal("configured role lost", role)
		}
	}
	// The separately supported native search configuration cannot coexist with
	// compact places, and has its own public snapshot/QA references.
	c.Regional.Places = nil
	c.Regional.CountrySearch = &countrysearch.Config{Directory: native, BuildSHA: h, QAFile: publicFile, QASHA: h, EngineURL: "http://127.0.0.1:8005", ProofURL: "http://127.0.0.1:8006"}
	search, err := InspectNativeFiles(context.Background(), c, limits)
	if err != nil {
		t.Fatal("native country search roles", err)
	}
	searchRefs, searchQARefs := 0, 0
	for _, f := range search.Files {
		for _, r := range f.References {
			if r.Role == "country_search" {
				searchRefs++
			}
			if r.Role == "country_search_qa" {
				searchQARefs++
			}
		}
	}
	if searchRefs != 6 || searchQARefs != 1 {
		t.Fatal("native search references omitted", searchRefs, searchQARefs)
	}
	c.Regional.PostalGeometry.Source = uploads
	if _, err := InspectNativeFiles(context.Background(), c, limits); err == nil {
		t.Fatal("single original source became a private sibling directory")
	}
	c.Regional.PostalGeometry.Source = filepath.Join(uploads, "boundary.geojson")
	limits.PrivateFiles = []string{publicFile}
	refused, err := InspectNativeFiles(context.Background(), c, limits)
	if err == nil || refused.Bytes != 0 || len(refused.Files) != 0 {
		t.Fatal("operator overlap did not refuse before hashing", refused, err)
	}
	limits.PrivateFiles = []string{private}
	limits.MaxFiles = 8
	if _, err := InspectNativeFiles(context.Background(), c, limits); !errors.Is(err, ErrInventoryCapacity) {
		t.Fatal("regional cap weakened", err)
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

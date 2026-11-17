package privaterouting

import (
	"context"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestPrivateRoutingConfigurationRequiresExplicitSyntheticPins(t *testing.T) {
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(root, "routing.json")
	raw := `{"version":1,"mode":"synthetic","database_file":"` + filepath.Join(root, "dsn") + `"}`
	write := func(s string) {
		t.Helper()
		if os.WriteFile(path, []byte(s), 0600) != nil {
			t.Fatal("fixture")
		}
	}
	write(raw)
	if _, err = Load(path); err != nil {
		t.Fatal("valid saved route configuration refused")
	}
	catalog := `,"catalog":{"graph_release":"graph-1","profile_release":"profile-1","catalog_sha256":"` + strings.Repeat("a", 64) + `","source_manifest_file":"` + filepath.Join(root, "source.json") + `"}`
	pinned := strings.TrimSuffix(raw, "}") + catalog + "}"
	write(pinned)
	if _, err = Load(path); err != nil {
		t.Fatal("valid catalogue pin refused")
	}
	for _, bad := range []string{
		strings.Replace(raw, `"synthetic"`, `"production"`, 1),
		strings.TrimSuffix(raw, "}") + `,"reviewed_road_publication":true}`,
		strings.Replace(raw, `"version":1`, `"version":1,"version":1`, 1),
		strings.Replace(raw, `"synthetic"`, `"synthetic","recovery_complete":true`, 1),
		strings.Replace(raw, `"database_file":"`, `"database_file":"relative/`, 1),
		strings.Replace(pinned, strings.Repeat("a", 64), "invalid", 1),
		strings.Replace(pinned, `"graph-1"`, `"../graph"`, 1),
		strings.Replace(pinned, `"source_manifest_file":"`, `"source_manifest_file":"relative/`, 1),
		raw + `{}`, strings.Repeat(" ", 4097),
	} {
		write(bad)
		if _, err = Load(path); err == nil {
			t.Fatal("invalid or ambiguous configuration accepted")
		}
	}
	write(raw)
	alias := filepath.Join(root, "alias")
	if os.Symlink(path, alias) != nil {
		t.Fatal("alias fixture")
	}
	if _, err = Load(alias); err == nil {
		t.Fatal("symlink accepted")
	}
	runtime, close, err := Configured(context.Background(), "")
	close()
	if err != nil || runtime != nil {
		t.Fatal("unconfigured domain opened")
	}
	runtime, close, err = Configured(context.Background(), "/missing-private-routing-config")
	close()
	if err == nil || runtime != nil {
		t.Fatal("configured failure silently fell back")
	}
}

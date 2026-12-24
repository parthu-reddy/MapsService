package privateareas

import (
	"context"
	"crypto/tls"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"mapsservice.local/maps/internal/platform/database"
)

func privateConfigFixture(t *testing.T) (string, string) {
	t.Helper()
	root, err := filepath.EvalSymlinks(t.TempDir())
	if err != nil {
		t.Fatal(err)
	}
	file := filepath.Join(root, "areas.json")
	raw := `{"version":1,"mode":"synthetic","database_file":"` + filepath.Join(root, "dsn") + `","coverage_release":"91000000-0000-4000-8000-000000000001"}`
	if err = os.WriteFile(file, []byte(raw), 0600); err != nil {
		t.Fatal(err)
	}
	return file, raw
}
func TestPrivateAreaConfigurationIsStrictAndExplicit(t *testing.T) {
	path, raw := privateConfigFixture(t)
	c, err := Load(path)
	if err != nil || c.Version != 1 || c.Mode != "synthetic" || c.RecordPublication {
		t.Fatal("valid explicit synthetic configuration refused, or it opens publishing by itself")
	}
	if err = os.WriteFile(path, []byte(strings.Replace(raw, `"version":1`, `"version":1,"record_publication":true`, 1)), 0600); err != nil {
		t.Fatal(err)
	}
	if c, err = Load(path); err != nil || !c.RecordPublication {
		t.Fatal("explicit publishing setting ignored")
	}
	// The mode names the coverage release's source kind; both kinds load and
	// the validator compares it with the release (TestCoverageKindMustMatchConfig).
	if err = os.WriteFile(path, []byte(strings.Replace(raw, `"synthetic"`, `"admitted"`, 1)), 0600); err != nil {
		t.Fatal(err)
	}
	if c, err = Load(path); err != nil || c.Mode != "admitted" {
		t.Fatal("explicit admitted configuration refused")
	}
	for _, bad := range []string{
		strings.Replace(raw, `"version":1`, `"version":1,"version":1`, 1),
		strings.Replace(raw, `"synthetic"`, `"production"`, 1),
		strings.Replace(raw, `"synthetic"`, `"Admitted"`, 1),
		strings.Replace(raw, `"synthetic"`, `""`, 1),
		strings.Replace(raw, `"synthetic"`, `"synthetic","recovery_complete":true`, 1),
		strings.Replace(raw, `91000000-0000-4000-8000-000000000001`, `invalid`, 1),
		strings.Replace(raw, `"database_file":"`, `"database_file":"relative/`, 1),
		raw + `{}`, strings.Repeat(" ", 4097),
	} {
		if err = os.WriteFile(path, []byte(bad), 0600); err != nil {
			t.Fatal(err)
		}
		if _, err = Load(path); err == nil {
			t.Fatal("invalid/ambiguous configuration accepted")
		}
	}
	if err = os.WriteFile(path, []byte(raw), 0600); err != nil {
		t.Fatal(err)
	}
	alias := filepath.Join(filepath.Dir(path), "alias.json")
	if err = os.Symlink(path, alias); err != nil {
		t.Fatal(err)
	}
	if _, err = Load(alias); err == nil {
		t.Fatal("configuration symlink accepted")
	}
}
func TestPrivateAreaDatabaseTransportIsVerifiedAndBounded(t *testing.T) {
	cfg, err := database.SpatialPoolConfig([]byte("postgres://runtime:fixture-only@database/maps?sslmode=verify-full"))
	if err != nil || cfg.MaxConns != 2 || cfg.MinConns != 0 || cfg.ConnConfig.TLSConfig == nil || cfg.ConnConfig.TLSConfig.InsecureSkipVerify || cfg.ConnConfig.TLSConfig.MinVersion < tls.VersionTLS12 || cfg.ConnConfig.RuntimeParams["role"] != "maps_spatial" {
		t.Fatal("verified bounded spatial database configuration refused")
	}
	for _, bad := range []string{"postgres://runtime:fixture-only@database/maps?sslmode=disable", "postgres://runtime:fixture-only@database/maps?sslmode=require", "postgres://runtime:fixture-only@database/maps?sslmode=prefer", "host=database dbname=maps", "postgres://runtime:fixture-only@database/"} {
		if _, err = database.SpatialPoolConfig([]byte(bad)); err == nil {
			t.Fatal("unverified or ambiguous database configuration accepted")
		}
	}
}

func TestPrivateAreasAreClosedUnlessConfigurationIsExplicitAndValid(t *testing.T) {
	repo, close, err := Configured(context.Background(), "")
	close()
	if err != nil || repo != nil {
		t.Fatal("absent private configuration must leave feature closed")
	}
	repo, close, err = Configured(context.Background(), "/missing-private-area-config")
	close()
	if err == nil || repo != nil {
		t.Fatal("invalid configured feature silently fell back")
	}
}

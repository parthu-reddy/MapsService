package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestPrivateDSNAdmission(t *testing.T) {
	path := filepath.Join(t.TempDir(), "dsn")
	// Empty targets must never fall back to ambient PGHOST/PGDATABASE values.
	t.Setenv("PGHOST", "ambient.invalid")
	t.Setenv("PGDATABASE", "unintended")
	for _, dsn := range []string{"", "\n", "user=operator", "postgres://operator@/maps", "postgres://operator@database/", "http://operator@database/maps", strings.Repeat("x", 8193)} {
		if err := os.WriteFile(path, []byte(dsn), 0600); err != nil {
			t.Fatal(err)
		}
		if _, err := readConfig(path, true); err == nil {
			t.Fatal("implicit or malformed target admitted")
		}
	}
	for _, mode := range []string{"disable", "prefer", "require"} {
		if err := os.WriteFile(path, []byte("postgres://operator:synthetic@database:5432/maps?sslmode="+mode), 0600); err != nil {
			t.Fatal(err)
		}
		if _, err := readConfig(path, false); err == nil {
			t.Fatal("unverified TLS mode admitted")
		}
	}
	if err := os.WriteFile(path, []byte("postgres://operator:synthetic@database:5432/maps?sslmode=verify-full\n"), 0600); err != nil {
		t.Fatal(err)
	}
	config, err := readConfig(path, false)
	if err != nil || config.Host != "database" || config.Database != "maps" {
		t.Fatal("explicit verified target rejected")
	}
	if err := os.WriteFile(path, []byte("postgres://operator:synthetic@database:5432/maps?sslmode=disable"), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err = readConfig(path, true); err != nil {
		t.Fatal("explicit isolated local mode rejected")
	}
}

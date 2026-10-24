package main

import (
	"bytes"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestConfigAndSafeFailure(t *testing.T) {
	p := filepath.Join(t.TempDir(), "dsn")
	if os.WriteFile(p, []byte("postgres://operator:never-print-fixture@localhost/maps?sslmode=disable\n"), 0600) != nil {
		t.Fatal("write")
	}
	if _, err := readConfig(p, false); err == nil {
		t.Fatal("unverified TLS accepted")
	}
	if _, err := readConfig(p, true); err != nil {
		t.Fatal(err)
	}
	_ = os.Chmod(p, 0644)
	if _, err := readConfig(p, true); err == nil {
		t.Fatal("public DSN accepted")
	}
	for _, args := range [][]string{nil, {"--release", "invalid"}, {"--dsn-file", p, "--release", "invalid"}, {"--unknown"}} {
		var out bytes.Buffer
		if run(args, &out) != 1 || !strings.Contains(out.String(), "INVALID_ARGUMENT") || strings.Contains(out.String(), "never-print-fixture") {
			t.Fatal(out.String())
		}
	}
}

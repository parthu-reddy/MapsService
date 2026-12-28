package database

import (
	"crypto/tls"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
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
		if _, err := ToolConfig(path, "maps-db", true); err == nil {
			t.Fatal("implicit or malformed target admitted")
		}
	}
	for _, mode := range []string{"disable", "prefer", "require"} {
		if err := os.WriteFile(path, []byte("postgres://operator:synthetic@database:5432/maps?sslmode="+mode), 0600); err != nil {
			t.Fatal(err)
		}
		if _, err := ToolConfig(path, "maps-db", false); err == nil {
			t.Fatal("unverified TLS mode admitted")
		}
	}
	if err := os.WriteFile(path, []byte("postgres://operator:synthetic@database:5432/maps?sslmode=verify-full\n"), 0600); err != nil {
		t.Fatal(err)
	}
	config, err := ToolConfig(path, "maps-db", false)
	if err != nil || config.Host != "database" || config.Database != "maps" || config.RuntimeParams["application_name"] != "maps-db" {
		t.Fatal("explicit verified target rejected")
	}
	if err := os.WriteFile(path, []byte("postgres://operator:synthetic@database:5432/maps?sslmode=disable"), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err = ToolConfig(path, "maps-db", true); err != nil {
		t.Fatal("explicit isolated local mode rejected")
	}
}

func TestVerifiedTLSLooksAtEveryAddress(t *testing.T) {
	good := func() *tls.Config { return &tls.Config{ServerName: "database"} }
	for name, c := range map[string]struct {
		first, second *tls.Config
		want          bool
	}{
		"both verified":         {good(), good(), true},
		"first in the clear":    {nil, good(), false},
		"first unchecked":       {&tls.Config{ServerName: "database", InsecureSkipVerify: true}, good(), false},
		"first without a name":  {&tls.Config{}, good(), false},
		"second in the clear":   {good(), nil, false},
		"second unchecked":      {good(), &tls.Config{ServerName: "database", InsecureSkipVerify: true}, false},
		"second without a name": {good(), &tls.Config{}, false},
	} {
		config := &pgx.ConnConfig{Config: pgconn.Config{TLSConfig: c.first, Fallbacks: []*pgconn.FallbackConfig{{TLSConfig: c.second}}}}
		if VerifiedTLS(config) != c.want {
			t.Error(name)
		}
	}
}

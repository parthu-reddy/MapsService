package main

import (
	"net/url"
	"os"
	"path/filepath"
	"sort"

	"github.com/jackc/pgx/v5"
	"mapsservice.local/maps/internal/releases"
)

// The operator and serving DSNs deliberately have different privileges and may
// be stored separately. Protect the actual command inputs as well as configured
// serving secrets. These names never enter the inventory or its diagnostics.
func retentionPrivateFiles(dsnFile string, config *pgx.ConnConfig) ([]string, error) {
	if config == nil || dsnFile == "" {
		return nil, releases.ErrInput
	}
	u, err := url.Parse(config.ConnString())
	if err != nil || u.Scheme != "postgres" && u.Scheme != "postgresql" {
		return nil, releases.ErrInput
	}
	// A service file can supply further private paths that are absent from the
	// original URL. Native inspection requires explicitly declared settings.
	if u.Query().Has("service") || os.Getenv("PGSERVICE") != "" {
		return nil, releases.ErrInput
	}
	names := []string{dsnFile}
	for _, key := range []string{"sslkey", "sslcert", "sslrootcert", "sslcrl", "passfile", "servicefile"} {
		names = append(names, u.Query()[key]...)
	}
	for _, key := range []string{"PGSSLKEY", "PGSSLCERT", "PGSSLROOTCERT", "PGSSLCRL", "PGPASSFILE", "PGSERVICEFILE"} {
		names = append(names, os.Getenv(key))
	}
	if home, err := os.UserHomeDir(); err == nil {
		for _, name := range []string{".pgpass", ".pg_service.conf", ".postgresql/postgresql.key", ".postgresql/postgresql.crt", ".postgresql/root.crt", ".postgresql/root.crl"} {
			path := filepath.Join(home, name)
			// Pinned pgx only selects existing home-derived TLS defaults;
			// inaccessible/missing defaults are not private inputs it loaded.
			if _, err := os.Lstat(path); err == nil {
				names = append(names, path)
			}
		}
	}
	unique := map[string]bool{}
	for _, name := range names {
		if name == "" {
			continue
		}
		absolute, err := filepath.Abs(name)
		if err != nil {
			return nil, releases.ErrInput
		}
		unique[absolute] = true
	}
	if len(unique) > 32 {
		return nil, releases.ErrInput
	}
	files := make([]string, 0, len(unique))
	for name := range unique {
		files = append(files, name)
	}
	sort.Strings(files)
	return files, nil
}

package postal

import (
	"context"
	"crypto/tls"
	"crypto/x509"
	"errors"
	"os"
	"strings"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
)

// Configured reads an operator-provisioned read-only login from a private file.
// A missing configuration leaves the domain honestly unavailable. It never
// activates a dataset. Synthetic access is for an explicitly labelled preview.
func Configured() (*Store, func(), error) {
	file, release := os.Getenv("MAPS_POSTAL_DSN_FILE"), os.Getenv("MAPS_POSTAL_RELEASE_ID")
	noop := func() {}
	if file == "" && release == "" {
		return nil, noop, nil
	}
	fail := func() (*Store, func(), error) { return nil, noop, errors.New("invalid postal configuration") }
	if file == "" || !releasePattern.MatchString(release) {
		return fail()
	}
	info, err := os.Lstat(file)
	if err != nil || !info.Mode().IsRegular() || info.Mode().Perm()&0077 != 0 || info.Size() > 4096 {
		return fail()
	}
	raw, err := os.ReadFile(file)
	if err != nil {
		return fail()
	}
	cfg, err := pgxpool.ParseConfig(strings.TrimSpace(string(raw)))
	if err != nil {
		return fail()
	}
	if cfg.ConnConfig.TLSConfig == nil || cfg.ConnConfig.TLSConfig.InsecureSkipVerify || len(cfg.ConnConfig.Fallbacks) > 0 {
		return fail()
	}
	if cfg.ConnConfig.TLSConfig.MinVersion < tls.VersionTLS12 {
		cfg.ConnConfig.TLSConfig.MinVersion = tls.VersionTLS12
	}
	cfg.MaxConns = 4
	cfg.MinConns = 0
	cfg.ConnConfig.ConnectTimeout = time.Second
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		return fail()
	}
	store, err := New(pool, release, os.Getenv("MAPS_POSTAL_ENGINEERING") == "owned-local")
	if err != nil {
		pool.Close()
		return fail()
	}
	// Cache is optional; configured connections require a verified private TLS
	// endpoint and key. Runtime failure is handled as a database cache miss.
	if address := os.Getenv("MAPS_POSTAL_CACHE_ADDRESS"); address != "" {
		secret := func(name string) ([]byte, error) {
			p := os.Getenv(name)
			i, e := os.Lstat(p)
			if e != nil || !i.Mode().IsRegular() || i.Mode().Perm()&0077 != 0 || i.Size() > 4096 {
				return nil, errors.New("private file required")
			}
			return os.ReadFile(p)
		}
		password, e := secret("MAPS_POSTAL_CACHE_PASSWORD_FILE")
		key, e2 := secret("MAPS_POSTAL_SIGNING_KEY_FILE")
		ca, e3 := os.ReadFile(os.Getenv("MAPS_POSTAL_CACHE_CA_FILE"))
		roots := x509.NewCertPool()
		if e != nil || e2 != nil || e3 != nil || !roots.AppendCertsFromPEM(ca) || len(key) != 32 {
			pool.Close()
			return fail()
		}
		cache, e := NewRedisCache(address, os.Getenv("MAPS_POSTAL_CACHE_USER"), strings.TrimSpace(string(password)), &tls.Config{RootCAs: roots, ServerName: os.Getenv("MAPS_POSTAL_CACHE_SERVER_NAME"), MinVersion: tls.VersionTLS12}, false)
		if e != nil {
			pool.Close()
			return fail()
		}
		store, err = store.WithCache(cache, key)
		if err != nil {
			pool.Close()
			return fail()
		}
	}
	return store, pool.Close, nil
}

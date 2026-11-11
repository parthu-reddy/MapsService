// Package publicspatial explicitly composes the existing public spatial domains.
// The native index remains in its own loopback/Unix-socket namespace.
package publicspatial

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"log/slog"
	"net/http"
	"os"
	"path/filepath"
	"regexp"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/runtimefile"
	"mapsservice.local/maps/internal/postal"
	"mapsservice.local/maps/internal/searchindex"
)

var ErrUnavailable = errors.New("PUBLIC_SPATIAL_UNAVAILABLE")
var uuid = regexp.MustCompile(`^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$`)
var hash = regexp.MustCompile(`^sha256:[a-f0-9]{64}$`)

type Config struct {
	Version      int               `json:"version"`
	Mode         string            `json:"mode"`
	DatabaseFile string            `json:"database_file"`
	IndexRoot    string            `json:"index_root"`
	Index        string            `json:"index_release"`
	Release      string            `json:"discovery_release"`
	Postal       string            `json:"postal_release"`
	Binding      discovery.Binding `json:"binding"`
}

func valid(c Config) bool {
	abs := func(s string) bool { return filepath.IsAbs(s) && filepath.Clean(s) == s }
	return c.Version == 1 && c.Mode == "synthetic" && abs(c.DatabaseFile) && abs(c.IndexRoot) &&
		uuid.MatchString(c.Release) && uuid.MatchString(c.Postal) && hash.MatchString(c.Index) &&
		c.Binding.Version == 1 && c.Binding.Release.ID == c.Release && c.Binding.Release.Index == c.Index &&
		c.Binding.Release.Coverage == c.Postal && !c.Binding.Release.ProductionAdmitted &&
		c.Binding.Rows > 0 && c.Binding.Rows <= 1000 && regexp.MustCompile(`^[a-f0-9]{64}$`).MatchString(c.Binding.SHA256)
}

func Load(path string) (Config, error) {
	var c Config
	raw, err := runtimefile.Read(path, 65536, false)
	if err != nil || httpapi.StrictObject(raw, &c) != nil || !valid(c) {
		return Config{}, ErrUnavailable
	}
	return c, nil
}

// Open never stages, migrates, activates, imports or refreshes a source.
func Open(parent context.Context, c Config) (http.Handler, func(), error) {
	started := time.Now()
	stage := "configuration"
	var id [16]byte
	_, _ = rand.Read(id[:])
	close := func() {}
	fail := func() (http.Handler, func(), error) {
		close()
		slog.Error("public_spatial_startup_refused", "operation", "public_spatial_startup", "stage", stage,
			"run_id", hex.EncodeToString(id[:]), "elapsed_ms", time.Since(started).Milliseconds(), "cause", "dependency_unavailable")
		return nil, func() {}, ErrUnavailable
	}
	if !valid(c) {
		return fail()
	}
	ctx, cancel := context.WithTimeout(parent, 15*time.Second)
	defer cancel()
	stage = "index"
	root, err := os.OpenRoot(c.IndexRoot)
	if err != nil {
		return fail()
	}
	close = func() { _ = root.Close() }
	index, err := searchindex.Verify(ctx, root)
	if err != nil || index.Release != c.Index {
		return fail()
	}
	stage = "database"
	raw, err := runtimefile.Read(c.DatabaseFile, 8192, true)
	if err != nil {
		return fail()
	}
	config, err := database.SpatialPoolConfig(raw)
	clear(raw)
	if err != nil {
		return fail()
	}
	pool, err := pgxpool.NewWithConfig(ctx, config)
	if err != nil {
		return fail()
	}
	close = func() { pool.Close(); _ = root.Close() }
	if _, err = database.CheckSchema(ctx, pool); err != nil {
		return fail()
	}
	var key [32]byte
	if _, err = rand.Read(key[:]); err != nil {
		return fail()
	}
	store, err := discovery.New(pool, c.Release, c.Index, key[:])
	clear(key[:])
	if err != nil {
		return fail()
	}
	stage = "read_model"
	store, err = store.WithBinding(c.Binding)
	if err != nil {
		return fail()
	}
	if _, err = store.Binding(ctx); err != nil {
		return fail()
	}
	post, err := postal.New(pool, c.Postal, true)
	if err != nil {
		return fail()
	}
	stage = "native"
	native := discovery.Native{Root: root, Expected: c.Index}
	if _, err = searchindex.Probe(ctx, root, c.Index); err != nil {
		return fail()
	}
	return Handler(discovery.Handler(discovery.Service{Store: store, Postal: post, Native: native}), postal.Handler(post)), close, nil
}

// Handler admits only the already implemented discovery operations. Postal
// routes retain their existing handler and exact release/coverage semantics.
func Handler(search, post http.Handler) http.Handler {
	if post == nil {
		post = http.HandlerFunc(httpapi.NotFound)
	}
	mux := http.NewServeMux()
	if search != nil {
		for _, p := range []string{"/api/v1/search", "/api/v1/reverse", "/api/v1/pois", "/api/v1/features/{id}"} {
			mux.Handle(p, search)
		}
	}
	mux.Handle("/", post)
	return mux
}

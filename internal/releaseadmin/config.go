// Package releaseadmin opens the explicitly configured release-set and layer
// catalogue stores for the edge. It never registers artifacts, provisions
// actors, admits sources or activates a release by itself.
package releaseadmin

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"log/slog"
	"path/filepath"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/catalogue"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/runtimefile"
	"mapsservice.local/maps/internal/releases"
)

var ErrUnavailable = errors.New("RELEASE_ADMIN_UNAVAILABLE")

// Config names the artifact mode explicitly. SyntheticArtifacts is required:
// true admits only operator-registered synthetic artifacts (engineering), false
// only non-synthetic ones. Neither value is inferred from the database.
type Config struct {
	Version            int    `json:"version"`
	DatabaseFile       string `json:"database_file"`
	SyntheticArtifacts *bool  `json:"synthetic_artifacts"`
}

// Runtime is the trusted composition the edge mounts.
type Runtime struct {
	Releases  releases.Store
	Catalogue catalogue.Store
}

func valid(c Config) bool {
	return c.Version == 1 && filepath.IsAbs(c.DatabaseFile) && filepath.Clean(c.DatabaseFile) == c.DatabaseFile && c.SyntheticArtifacts != nil
}

func Load(path string) (Config, error) {
	var c Config
	raw, err := runtimefile.Read(path, 4096, false)
	if err != nil || httpapi.StrictObject(raw, &c) != nil || !valid(c) {
		return Config{}, ErrUnavailable
	}
	return c, nil
}

func refuse(stage string, started time.Time, cause string) {
	var id [16]byte
	_, _ = rand.Read(id[:])
	slog.Error("release_admin_startup_refused", "operation", "release_admin_startup", "stage", stage, "run_id", hex.EncodeToString(id[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
}

// Open uses the scoped maps_spatial login, which holds the release and catalogue
// grants of migrations 0022/0023 and nothing that could register an artifact.
func Open(parent context.Context, c Config) (*Runtime, func(), error) {
	started := time.Now()
	if !valid(c) {
		refuse("configuration", started, "configuration_invalid")
		return nil, func() {}, ErrUnavailable
	}
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	raw, err := runtimefile.Read(c.DatabaseFile, 8192, true)
	if err != nil {
		refuse("database_configuration", started, "configuration_invalid")
		return nil, func() {}, ErrUnavailable
	}
	cfg, err := database.SpatialPoolConfig(raw)
	clear(raw)
	if err != nil {
		refuse("database_configuration", started, "configuration_invalid")
		return nil, func() {}, ErrUnavailable
	}
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		refuse("database_schema", started, "dependency_unavailable")
		return nil, func() {}, ErrUnavailable
	}
	if _, err = database.CheckSchema(ctx, pool); err != nil {
		pool.Close()
		cause := "dependency_unavailable"
		if ctx.Err() != nil {
			cause = "context_unavailable"
		}
		refuse("database_schema", started, cause)
		return nil, func() {}, ErrUnavailable
	}
	// VerifyRebinding stays nil: no road-review verifier is composed here, so a
	// rebinding review resolution fails closed with the catalogue admission gate.
	return &Runtime{Releases: releases.Store{DB: pool, Engineering: *c.SyntheticArtifacts}, Catalogue: catalogue.Store{DB: pool}}, pool.Close, nil
}

// Configured leaves release administration unmounted without operator configuration.
func Configured(ctx context.Context, path string) (*Runtime, func(), error) {
	if path == "" {
		return nil, func() {}, nil
	}
	c, err := Load(path)
	if err != nil {
		refuse("configuration", time.Now(), "configuration_invalid")
		return nil, func() {}, ErrUnavailable
	}
	return Open(ctx, c)
}

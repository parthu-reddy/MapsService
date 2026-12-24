// Package privateareas opens explicitly configured area dependencies over one
// postal coverage release whose source kind the configuration names.
// It never creates a user, grant, dataset, schema or publication.
package privateareas

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"github.com/jackc/pgx/v5/pgxpool"
	"log/slog"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/areas"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/runtimefile"
	"path/filepath"
	"regexp"
	"time"
)

var ErrUnavailable = errors.New("PRIVATE_AREAS_UNAVAILABLE")

type Config struct {
	Version         int    `json:"version"`
	Mode            string `json:"mode"`
	DatabaseFile    string `json:"database_file"`
	CoverageRelease string `json:"coverage_release"`
	// Publishing notes to everybody waits for the parts of the adopted policy that are not built
	// (docs/development/PUBLICATION-MODERATION-POLICY-DRAFT.md). Only local test stacks set this.
	RecordPublication bool `json:"record_publication,omitempty"`
}

var uuid = regexp.MustCompile(`^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$`)

func valid(c Config) bool {
	return c.Version == 1 && areas.CoverageKinds[c.Mode] && filepath.IsAbs(c.DatabaseFile) && filepath.Clean(c.DatabaseFile) == c.DatabaseFile && uuid.MatchString(c.CoverageRelease)
}
func Load(path string) (Config, error) {
	var c Config
	raw, err := runtimefile.Read(path, 4096, false)
	if err != nil || httpapi.StrictObject(raw, &c) != nil || !valid(c) {
		return Config{}, ErrUnavailable
	}
	return c, nil
}
func Open(parent context.Context, c Config) (repo *areas.Repository, close func(), err error) {
	started := time.Now()
	stage := "configuration"
	var id [16]byte
	if _, err = rand.Read(id[:]); err != nil {
		return nil, func() {}, ErrUnavailable
	}
	close = func() {}
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	defer func() {
		if err != nil {
			close()
			cause := "dependency_unavailable"
			if stage == "configuration" || stage == "database_configuration" {
				cause = "configuration_invalid"
			}
			if ctx.Err() != nil {
				cause = "context_unavailable"
			}
			slog.Error("private_area_startup_refused", "operation", "private_area_startup", "stage", stage, "run_id", hex.EncodeToString(id[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", cause)
			repo = nil
			err = ErrUnavailable
		}
	}()
	if !valid(c) {
		return nil, close, ErrUnavailable
	}
	stage = "database_configuration"
	raw, err := runtimefile.Read(c.DatabaseFile, 8192, true)
	if err != nil {
		return nil, close, err
	}
	cfg, err := database.SpatialPoolConfig(raw)
	for i := range raw {
		raw[i] = 0
	}
	if err != nil {
		return nil, close, err
	}
	stage = "database_schema"
	pool, err := pgxpool.NewWithConfig(ctx, cfg)
	if err != nil {
		return nil, close, err
	}
	close = pool.Close
	if _, err = database.CheckSchema(ctx, pool); err != nil {
		return nil, close, err
	}
	stage = "coverage"
	// A save holds its authority transaction while the validator checks the
	// canonical geometry. Keep validation usable even when both saves hold a slot.
	geometryPool, err := pgxpool.NewWithConfig(ctx, cfg.Copy())
	if err != nil {
		return nil, close, err
	}
	close = func() { geometryPool.Close(); pool.Close() }
	validator, err := areas.NewCandidateValidator(ctx, geometryPool, c.CoverageRelease, c.Mode)
	if err != nil {
		return nil, close, err
	}
	return &areas.Repository{Authority: access.Store{DB: pool}, Validator: validator, RecordPublication: c.RecordPublication}, close, nil
}

// Configured leaves the feature closed when no operator configuration is supplied.
func Configured(ctx context.Context, path string) (*areas.Repository, func(), error) {
	if path == "" {
		return nil, func() {}, nil
	}
	started := time.Now()
	c, err := Load(path)
	if err != nil {
		var id [16]byte
		_, _ = rand.Read(id[:])
		slog.Error("private_area_startup_refused", "operation", "private_area_startup", "stage", "configuration", "run_id", hex.EncodeToString(id[:]), "duration_seconds", time.Since(started).Seconds(), "error_kind", "configuration_invalid")
		return nil, func() {}, ErrUnavailable
	}
	return Open(ctx, c)
}

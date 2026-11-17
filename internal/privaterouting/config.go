// Package privaterouting composes explicitly configured synthetic routing data.
// It never creates users, grants, schemas, catalogues or release admissions.
package privaterouting

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"errors"
	"log/slog"
	"path/filepath"
	"regexp"
	"time"

	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/access"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/database"
	"mapsservice.local/maps/internal/platform/httpapi"
	"mapsservice.local/maps/internal/platform/runtimefile"
	"mapsservice.local/maps/internal/roads"
	"mapsservice.local/maps/internal/savedroutes"
)

var ErrUnavailable = errors.New("PRIVATE_ROUTING_UNAVAILABLE")
var identifier = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}$`)
var hash = regexp.MustCompile(`^[0-9a-f]{64}$`)

type CatalogPin struct {
	Graph              string `json:"graph_release"`
	Profile            string `json:"profile_release"`
	SHA256             string `json:"catalog_sha256"`
	SourceManifestFile string `json:"source_manifest_file"`
}
type Config struct {
	Version                 int         `json:"version"`
	Mode                    string      `json:"mode"`
	DatabaseFile            string      `json:"database_file"`
	Catalog                 *CatalogPin `json:"catalog,omitempty"`
	ReviewedRoadPublication bool        `json:"reviewed_road_publication,omitempty"`
}
type Runtime struct {
	Authority               access.Store
	Saved                   savedroutes.Store
	Selections              *savedroutes.Selections
	Roads                   *roads.Store
	RoadInspection          *roads.Store
	ReviewedRoadPublication bool
}

func absolute(p string) bool { return filepath.IsAbs(p) && filepath.Clean(p) == p }
func valid(c Config) bool {
	return c.Version == 1 && c.Mode == "synthetic" && absolute(c.DatabaseFile) && (!c.ReviewedRoadPublication || c.Catalog != nil) && (c.Catalog == nil || identifier.MatchString(c.Catalog.Graph) && identifier.MatchString(c.Catalog.Profile) && hash.MatchString(c.Catalog.SHA256) && absolute(c.Catalog.SourceManifestFile))
}
func Load(path string) (Config, error) {
	var c Config
	raw, err := runtimefile.Read(path, 4096, false)
	if err != nil || httpapi.StrictObject(raw, &c) != nil || !valid(c) {
		return Config{}, ErrUnavailable
	}
	return c, nil
}
func Open(parent context.Context, c Config) (runtime *Runtime, close func(), err error) {
	close = func() {}
	started := time.Now()
	stage := "configuration"
	var id [16]byte
	_, _ = rand.Read(id[:])
	ctx, cancel := context.WithTimeout(parent, 5*time.Second)
	defer cancel()
	defer func() {
		if err != nil {
			close()
			runtime = nil
			err = ErrUnavailable
			slog.Error("private_routing_startup_refused", "operation", "private_routing_startup", "stage", stage, "run_id", hex.EncodeToString(id[:]), "elapsed_ms", time.Since(started).Milliseconds(), "cause", "dependency_unavailable")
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
	cfg, err := database.RoutingPoolConfig(raw)
	clear(raw)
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
	runtime = &Runtime{Authority: access.NewRouting(pool), Saved: savedroutes.NewStore(pool), Selections: savedroutes.NewSharedSelections(pool), ReviewedRoadPublication: c.ReviewedRoadPublication}
	if c.Catalog != nil {
		stage = "synthetic_source"
		sourceRaw, e := runtimefile.Read(c.Catalog.SourceManifestFile, 1048576, false)
		if e != nil {
			return nil, close, e
		}
		var source ingestion.Manifest
		if httpapi.StrictObject(sourceRaw, &source) != nil || !source.Synthetic || !hash.MatchString(source.SHA256) {
			return nil, close, ErrUnavailable
		}
		stage = "registered_catalog"
		var document []byte
		var stored string
		if err = pool.QueryRow(ctx, `SELECT canonical_document,catalog_sha256 FROM routing.road_graph_catalogs WHERE graph_release=$1 AND profile_release=$2`, c.Catalog.Graph, c.Catalog.Profile).Scan(&document, &stored); err != nil {
			return nil, close, err
		}
		var d roads.CatalogDocument
		if len(document) > 1048576 || httpapi.StrictObject(document, &d) != nil || d.Graph != c.Catalog.Graph || d.Profile != c.Catalog.Profile || d.SourceSHA256 != source.SHA256 {
			return nil, close, ErrUnavailable
		}
		catalogue, e := roads.NewCatalog(d)
		if e != nil || catalogue.Hash() != stored || stored != c.Catalog.SHA256 {
			return nil, close, ErrUnavailable
		}
		// The operator registers the actual roadnative.Import output. Startup cannot
		// admit a catalogue, and every road operation rechecks this immutable pin.
		store := roads.NewStore(pool, catalogue)
		runtime.Roads = &store

		// Saved path inspection holds the first pool's current path lock
		// while querying road metadata. Reserve independent projection slots.
		stage = "inspection_database"
		projectionPool, e := pgxpool.NewWithConfig(ctx, cfg.Copy())
		if e != nil {
			return nil, close, e
		}
		close = func() { projectionPool.Close(); pool.Close() }
		if _, e = database.CheckSchema(ctx, projectionPool); e != nil {
			return nil, close, e
		}
		projectionStore := roads.NewStore(projectionPool, catalogue)
		runtime.RoadInspection = &projectionStore
	}
	return runtime, close, nil
}
func Configured(ctx context.Context, path string) (*Runtime, func(), error) {
	if path == "" {
		return nil, func() {}, nil
	}
	c, err := Load(path)
	if err != nil {
		var id [16]byte
		_, _ = rand.Read(id[:])
		slog.Error("private_routing_startup_refused", "operation", "private_routing_startup", "stage", "configuration", "run_id", hex.EncodeToString(id[:]), "elapsed_ms", 0, "cause", "configuration_invalid")
		return nil, func() {}, ErrUnavailable
	}
	return Open(ctx, c)
}

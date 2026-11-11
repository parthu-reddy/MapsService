package main

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"os"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/discovery"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/platform/server"
	"mapsservice.local/maps/internal/publicspatial"
	"mapsservice.local/maps/internal/searchindex"
)

func main() {
	if len(os.Args) > 1 && os.Args[1] == "seed-local" {
		os.Exit(seed(os.Args[2:]))
	}
	if len(os.Args) != 2 {
		os.Exit(1)
	}
	started := time.Now()
	var id [16]byte
	_, _ = rand.Read(id[:])
	c, err := publicspatial.Load(os.Args[1])
	if err != nil {
		slog.Error("public_spatial_startup_refused", "operation", "public_spatial_startup", "stage", "configuration", "run_id", hex.EncodeToString(id[:]), "elapsed_ms", time.Since(started).Milliseconds(), "cause", "configuration_invalid")
		os.Exit(1)
	}
	h, close, err := publicspatial.Open(context.Background(), c)
	if err != nil {
		os.Exit(1)
	}
	defer close()
	server.Run("spatial", h, "127.0.0.1:8781")
}

// seed is an explicit local operator tool, never an HTTP or startup action.
// It reaches only the owned database container's Unix socket. No password,
// caller-selectable database URL, publication or real source is accepted.
func seed(args []string) (code int) {
	started := time.Now()
	stage := "arguments"
	var id [16]byte
	_, _ = rand.Read(id[:])
	code = 1
	defer func() {
		if code != 0 {
			slog.Error("local_discovery_seed_refused", "operation", "local_discovery_seed", "stage", stage, "run_id", hex.EncodeToString(id[:]), "elapsed_ms", time.Since(started).Milliseconds(), "cause", "fixture_unavailable")
		}
	}()
	if os.Getenv("MAPS_LOCAL_DISCOVERY") != "owned-local" || len(args) != 4 || !ingestion.ReleaseID.MatchString(args[2]) || !ingestion.ReleaseID.MatchString(args[3]) {
		return
	}
	ctx, cancel := context.WithTimeout(context.Background(), 25*time.Second)
	defer cancel()
	stage = "source"
	root, err := os.OpenRoot(args[0])
	if err != nil {
		return
	}
	defer root.Close()
	get := func(name string) ([]byte, error) {
		f, e := root.Open(name)
		if e != nil {
			return nil, e
		}
		defer f.Close()
		return io.ReadAll(io.LimitReader(f, ingestion.ManifestLimit+1))
	}
	m, err := get("source-manifest.json")
	if err != nil {
		return
	}
	c, err := get("osm-config.json")
	if err != nil {
		return
	}
	input, err := ingestion.ValidateOSM(ctx, root, m, c)
	if err != nil || !input.Source.Synthetic {
		return
	}
	index, err := os.OpenRoot(args[1])
	if err != nil {
		return
	}
	defer index.Close()
	manifest, err := searchindex.Verify(ctx, index)
	if err != nil {
		return
	}
	stage = "database"
	conn, err := pgx.Connect(ctx, "host=/var/run/postgresql dbname=maps user=maps_bootstrap sslmode=disable")
	if err != nil {
		return
	}
	defer conn.Close(context.Background())
	var kind string
	if conn.QueryRow(ctx, `SELECT source_kind FROM spatial.postal_releases WHERE id=$1`, args[3]).Scan(&kind) != nil || kind != "synthetic" {
		return
	}
	var source, prepared, coverage string
	err = conn.QueryRow(ctx, `SELECT source_sha256,prepared_sha256,coverage_release_id::text FROM spatial.discovery_releases WHERE id=$1`, args[2]).Scan(&source, &prepared, &coverage)
	if errors.Is(err, pgx.ErrNoRows) {
		stage = "stage_source"
		var existing string
		e := conn.QueryRow(ctx, `SELECT source_sha256 FROM ingest.osm_batches WHERE release_id=$1`, args[2]).Scan(&existing)
		if errors.Is(e, pgx.ErrNoRows) {
			if ingestion.StageOSM(ctx, conn, args[2], input) != nil {
				return
			}
		} else if e != nil || existing != input.Source.SHA256 {
			return
		}
		stage = "read_model"
		if discovery.BuildCandidate(ctx, conn, args[2], args[3], input, index) != nil {
			return
		}
	} else if err != nil || source != input.Source.SHA256 || prepared != input.PreparedSHA || coverage != args[3] {
		return
	}
	stage = "verify_projection"
	var count int
	if conn.QueryRow(ctx, `SELECT count(*) FROM spatial.discovery_features WHERE release_id=$1`, args[2]).Scan(&count) != nil || count != len(input.Public) {
		return
	}
	for _, f := range input.Public {
		names, _ := json.Marshal(f.Names)
		address, _ := json.Marshal(f.Address)
		var matches bool
		err = conn.QueryRow(ctx, `SELECT osm_type=$3 AND osm_id=$4 AND name IS NOT DISTINCT FROM $5::text AND category IS NOT DISTINCT FROM $6::text AND names=$7::jsonb AND address=$8::jsonb AND poi=$9 AND geometry_status=$10 AND public.ST_AsEWKB(canonical) IS NOT DISTINCT FROM public.ST_AsEWKB(CASE WHEN $11::text='null' THEN NULL ELSE public.ST_SetSRID(public.ST_GeomFromGeoJSON($11::text),4326) END) FROM spatial.discovery_features WHERE release_id=$1 AND feature_id=$2`, args[2], f.ID, f.Type, f.OSMID, f.Name, f.Category, string(names), string(address), f.POI, f.GeometryStatus, string(f.Geometry)).Scan(&matches)
		if err != nil || !matches {
			return
		}
	}
	// The explicit operator tool reports a complete bounded binding. The
	// application later checks that binding in its restricted read transaction.
	pool, err := pgxpool.New(ctx, "host=/var/run/postgresql dbname=maps user=maps_bootstrap sslmode=disable pool_max_conns=1")
	if err != nil {
		return
	}
	defer pool.Close()
	var key [32]byte
	_, _ = rand.Read(key[:])
	store, err := discovery.New(pool, args[2], manifest.Release, key[:])
	clear(key[:])
	if err != nil {
		return
	}
	binding, err := store.Binding(ctx)
	if err != nil {
		return
	}
	if json.NewEncoder(os.Stdout).Encode(binding) != nil {
		return
	}
	return 0
}

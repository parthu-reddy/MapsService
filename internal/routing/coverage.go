package routing

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
	"mapsservice.local/maps/internal/ingestion"
	"mapsservice.local/maps/internal/routinggraph"
)

var ErrCoverageUnavailable = errors.New("COVERAGE_UNAVAILABLE")
var ErrOutsideCoverage = errors.New("OUT_OF_COVERAGE")

// Coverage is an immutable, graph-bound snapshot of candidate product coverage.
// The spatial read role supplies a synthetic read model; this never admits data
// or reads a mutable active pointer. Political-display geometry is excluded.
type Coverage struct {
	db                 *pgxpool.Pool
	ewkb               []byte
	release, graph, id string
}

func coverageTx(ctx context.Context, db *pgxpool.Pool) (pgx.Tx, error) {
	if db == nil {
		return nil, ErrCoverageUnavailable
	}
	tx, err := db.BeginTx(ctx, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly})
	if err != nil {
		return nil, ErrCoverageUnavailable
	}
	if _, err = tx.Exec(ctx, `SET LOCAL ROLE maps_spatial; SET LOCAL search_path=pg_catalog; SET LOCAL statement_timeout='750ms'; SET LOCAL lock_timeout='250ms'`); err != nil {
		rollbackCoverage(tx)
		return nil, ErrCoverageUnavailable
	}
	return tx, nil
}
func rollbackCoverage(tx pgx.Tx) {
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	_ = tx.Rollback(ctx)
}

func NewCandidateCoverage(parent context.Context, db *pgxpool.Pool, release, graph string) (*Coverage, error) {
	if !ingestion.ReleaseID.MatchString(release) || !releasePattern.MatchString(graph) {
		return nil, ErrCoverageUnavailable
	}
	ctx, cancel := context.WithTimeout(parent, time.Second)
	defer cancel()
	tx, err := coverageTx(ctx, db)
	if err != nil {
		return nil, err
	}
	defer rollbackCoverage(tx)
	var kind, coverageRelease, sourceID, sourceSHA string
	err = tx.QueryRow(ctx, `SELECT r.source_kind,r.coverage_release_id::text,s.source_id,s.source_sha256 FROM spatial.postal_releases r JOIN spatial.postal_sources s ON s.release_id=r.id AND s.role='coverage' WHERE r.id=$1`, release).Scan(&kind, &coverageRelease, &sourceID, &sourceSHA)
	if err != nil || kind != "synthetic" || sourceID == "" || !releasePattern.MatchString("sha256:"+sourceSHA) {
		return nil, ErrCoverageUnavailable
	}
	var raw []byte
	var valid bool
	var regions, vertices int
	err = tx.QueryRow(ctx, `SELECT count(*),coalesce(sum(public.ST_NPoints(canonical)),0) FROM spatial.postal_coverage WHERE release_id=$1 AND purpose='product_supported'`, release).Scan(&regions, &vertices)
	if err != nil || regions < 1 || regions > 64 || vertices > 10000 {
		return nil, ErrCoverageUnavailable
	}
	err = tx.QueryRow(ctx, `WITH c AS (SELECT public.ST_UnaryUnion(public.ST_Collect(canonical ORDER BY region_id)) g FROM spatial.postal_coverage WHERE release_id=$1 AND purpose='product_supported') SELECT coalesce(public.ST_IsValid(g) AND NOT public.ST_IsEmpty(g),false),public.ST_AsEWKB(g) FROM c`, release).Scan(&valid, &raw)
	if err != nil || !valid || len(raw) == 0 || len(raw) > 1<<20 {
		return nil, ErrCoverageUnavailable
	}
	// Include exact union bytes, source identity, policy and graph context. No
	// tolerance, snapping, simplification or processing buffer expands coverage.
	identity, _ := json.Marshal([]any{"route-coverage-v1", release, coverageRelease, sourceID, sourceSHA, graph, "covers-polyline6-no-buffer-water-explicit-polygon", raw})
	sum := sha256.Sum256(identity)
	return &Coverage{db: db, ewkb: append([]byte(nil), raw...), release: coverageRelease, graph: graph, id: "sha256:" + hex.EncodeToString(sum[:])}, nil
}

func (c *Coverage) covers(ctx context.Context, kind string, coordinates any) error {
	if c == nil {
		return ErrCoverageUnavailable
	}
	raw, err := json.Marshal(struct {
		Type        string `json:"type"`
		Coordinates any    `json:"coordinates"`
	}{kind, coordinates})
	if err != nil || len(raw) > 128<<10 {
		return ErrCoverageUnavailable
	}
	return c.coversJSON(ctx, raw)
}

func (c *Coverage) coversJSON(ctx context.Context, raw []byte) error {
	if c == nil || len(raw) == 0 || len(raw) > 128<<10 {
		return ErrCoverageUnavailable
	}
	tx, err := coverageTx(ctx, c.db)
	if err != nil {
		return err
	}
	defer rollbackCoverage(tx)
	var covered bool
	err = tx.QueryRow(ctx, `SELECT public.ST_Covers(public.ST_GeomFromEWKB($1),public.ST_SetSRID(public.ST_GeomFromGeoJSON($2::text),4326))`, c.ewkb, string(raw)).Scan(&covered)
	if err != nil || ctx.Err() != nil {
		return ErrCoverageUnavailable
	}
	if !covered {
		return ErrOutsideCoverage
	}
	return nil
}

func (c *Coverage) inputs(ctx context.Context, points []routinggraph.Point) error {
	coordinates := make([][2]float64, len(points))
	for i, p := range points {
		coordinates[i] = [2]float64{p.Lon, p.Lat}
	}
	return c.covers(ctx, "MultiPoint", coordinates)
}

// Check every leg endpoint (both sides of an intermediate stop) and every
// segment of the original polyline6, including gaps between covered vertices.
func (c *Coverage) path(ctx context.Context, route routinggraph.Route) error {
	if c == nil || route.GraphRelease != c.graph {
		return ErrCoverageUnavailable
	}
	snaps := make([][2]float64, 0, 2*len(route.Legs))
	lines := make([][][2]float64, 0, len(route.Legs))
	for _, leg := range route.Legs {
		if len(leg.Geometry) < 2 {
			return ErrCoverageUnavailable
		}
		snaps = append(snaps, leg.Geometry[0], leg.Geometry[len(leg.Geometry)-1])
		lines = append(lines, leg.Geometry)
	}
	if len(lines) == 0 {
		return ErrCoverageUnavailable
	}
	// One predicate/transaction retains both exact endpoint and entire-segment
	// assertions. It avoids two database round trips for every matrix path.
	raw, err := json.Marshal(map[string]any{"type": "GeometryCollection", "geometries": []any{
		map[string]any{"type": "MultiPoint", "coordinates": snaps},
		map[string]any{"type": "MultiLineString", "coordinates": lines},
	}})
	if err != nil {
		return ErrCoverageUnavailable
	}
	return c.coversJSON(ctx, raw)
}

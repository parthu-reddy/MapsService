package ingestion

import (
	"context"
	"github.com/jackc/pgx/v5"
	"time"
)

// Stage commits one bounded object atomically to a candidate namespace. The
// role has no serving-table write privileges, activation or admission operation.
func Stage(ctx context.Context, conn *pgx.Conn, release string, object *Object) error {
	if !ReleaseID.MatchString(release) {
		return issue(400, "INVALID_RELEASE", "release_id")
	}
	tx, err := conn.Begin(ctx)
	if err != nil {
		return issue(503, "STAGING_UNAVAILABLE", "database")
	}
	defer func() {
		cleanup, cancel := context.WithTimeout(context.Background(), 2*time.Second)
		defer cancel()
		_ = tx.Rollback(cleanup)
	}()
	if _, err = tx.Exec(ctx, `SET LOCAL statement_timeout='10s'; SET LOCAL lock_timeout='2s'; SET LOCAL idle_in_transaction_session_timeout='15s'; SET LOCAL search_path=pg_catalog; SET LOCAL ROLE maps_ingest`); err != nil {
		return issue(503, "STAGING_UNAVAILABLE", "database")
	}
	m := object.Manifest
	_, err = tx.Exec(ctx, `INSERT INTO ingest.objects(release_id,source_id,source_sha256,manifest_sha256,original_uri,source_srid,synthetic,feature_count) VALUES($1,$2,$3,$4,$5,$6,$7,$8)`, release, m.SourceID, m.SHA256, object.ManifestSHA, m.OriginalURI, object.SRID, m.Synthetic, len(object.Features))
	if err != nil {
		return issue(409, "STAGING_CONFLICT", "candidate")
	}
	for i, f := range object.Features {
		// Explicit source SRID replaces ST_GeomFromGeoJSON's default. Canonical
		// full precision geometry and source bytes remain separate from display.
		_, err = tx.Exec(ctx, `WITH source AS (SELECT public.ST_SetSRID(public.ST_GeomFromGeoJSON($4::text),$6) AS geom),
 canonical AS (SELECT public.ST_Transform(geom,4326) AS geom FROM source)
 INSERT INTO ingest.features(release_id,source_id,ordinal,source_geometry,properties,canonical,display)
 SELECT $1,$2,$3,$4::jsonb,$5::jsonb,geom,
 CASE WHEN public.ST_YMin(public.Box3D(geom)) >= -85.0511287798066 AND public.ST_YMax(public.Box3D(geom)) <= 85.0511287798066 THEN public.ST_Transform(geom,3857) ELSE NULL END FROM canonical`, release, m.SourceID, i, string(f.Geometry), string(f.Properties), object.SRID)
		if err != nil {
			return issue(422, "INVALID_GEOMETRY", "features")
		}
	}
	if err = tx.Commit(ctx); err != nil {
		return issue(503, "STAGING_UNAVAILABLE", "database")
	}
	return nil
}

-- Separate regional engineering candidates. Existing small OSM limits remain.
CREATE TABLE ingest.osm_regional_jobs (
 release_id uuid PRIMARY KEY,
 identity_sha256 text NOT NULL CHECK(identity_sha256 ~ '^[0-9a-f]{64}$'),
 projection_manifest jsonb NOT NULL,
 expected_features bigint NOT NULL CHECK(expected_features BETWEEN 0 AND 2000000),
 input_bytes bigint NOT NULL CHECK(input_bytes BETWEEN 0 AND 536870912),
 max_storage_bytes bigint NOT NULL CHECK(max_storage_bytes BETWEEN 1 AND 2147483648),
 committed_features bigint NOT NULL DEFAULT 0,
 committed_offset bigint NOT NULL DEFAULT 0,
 prefix_sha256 text NOT NULL CHECK(prefix_sha256 ~ '^[0-9a-f]{64}$'),
 accounted_bytes bigint NOT NULL DEFAULT 0,
 complete boolean NOT NULL DEFAULT false,
 production_admitted boolean NOT NULL DEFAULT false CHECK(NOT production_admitted),
 CHECK(committed_features BETWEEN 0 AND expected_features),
 CHECK(committed_offset BETWEEN 0 AND input_bytes),
 CHECK(accounted_bytes BETWEEN 0 AND max_storage_bytes),
 CHECK(NOT complete OR (committed_features=expected_features AND committed_offset=input_bytes))
);
CREATE TABLE ingest.osm_regional_features (
 release_id uuid NOT NULL REFERENCES ingest.osm_regional_jobs,
 ordinal bigint NOT NULL CHECK(ordinal BETWEEN 1 AND 2000000),
 feature_id text NOT NULL,
 raw_line text NOT NULL CHECK(octet_length(raw_line) BETWEEN 2 AND 2097152),
 payload jsonb NOT NULL,
 canonical public.geometry(Geometry,4326),
 PRIMARY KEY(release_id,ordinal),
 UNIQUE(release_id,feature_id),
 CHECK(raw_line::jsonb=payload),
 CHECK(feature_id=payload->>'id'),
 CHECK(feature_id='osm:'||(payload->>'osm_type')||':'||(payload->>'osm_id')),
 CHECK(payload->>'osm_type' IN ('node','way','relation')),
 CHECK(payload->>'osm_id' ~ '^[1-9][0-9]{0,18}$'),
 CHECK((canonical IS NULL AND payload->>'geometry_status'='unsupported_relation' AND payload->>'osm_type'='relation') OR
       (canonical IS NOT NULL AND payload->>'geometry_status'='available' AND NOT public.ST_IsEmpty(canonical) AND public.ST_IsValid(canonical)
        AND public.ST_SRID(canonical)=4326 AND public.ST_NDims(canonical)=2
        AND public.ST_XMin(public.Box3D(canonical)) >= -180 AND public.ST_XMax(public.Box3D(canonical)) <= 180
        AND public.ST_YMin(public.Box3D(canonical)) >= -90 AND public.ST_YMax(public.Box3D(canonical)) <= 90))
);
CREATE INDEX osm_regional_geometry ON ingest.osm_regional_features USING gist(canonical);
CREATE INDEX osm_regional_category ON ingest.osm_regional_features(release_id,(payload->>'category'),feature_id) WHERE (payload->>'poi')::boolean;
CREATE INDEX osm_regional_name ON ingest.osm_regional_features(release_id,lower(payload->>'name'));
-- Consumers of completed technical candidates cannot see a partially staged job.
CREATE VIEW ingest.osm_regional_completed AS
 SELECT f.* FROM ingest.osm_regional_features f JOIN ingest.osm_regional_jobs j USING(release_id) WHERE j.complete;
GRANT SELECT,INSERT ON ingest.osm_regional_jobs,ingest.osm_regional_features TO maps_ingest;
GRANT UPDATE(committed_features,committed_offset,prefix_sha256,accounted_bytes,complete) ON ingest.osm_regional_jobs TO maps_ingest;
GRANT SELECT ON ingest.osm_regional_completed TO maps_ingest;

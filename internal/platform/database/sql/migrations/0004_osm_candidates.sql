-- Owned inactive inputs. No current serving pointer or publication privilege.
CREATE TABLE ingest.osm_batches (
 release_id uuid PRIMARY KEY,
 source_id text NOT NULL,
 source_sha256 text NOT NULL CHECK(source_sha256 ~ '^[0-9a-f]{64}$'),
 manifest_sha256 text NOT NULL CHECK(manifest_sha256 ~ '^[0-9a-f]{64}$'),
 config_sha256 text NOT NULL CHECK(config_sha256 ~ '^[0-9a-f]{64}$'),
 prepared_sha256 text NOT NULL CHECK(prepared_sha256 ~ '^[0-9a-f]{64}$'),
 synthetic boolean NOT NULL,
 source_manifest jsonb NOT NULL,
 config jsonb NOT NULL,
 osm_xml bytea NOT NULL,
 element_count integer NOT NULL CHECK(element_count BETWEEN 1 AND 1000),
 reference_count integer NOT NULL CHECK(reference_count BETWEEN 0 AND 10000),
 production_admitted boolean NOT NULL DEFAULT false CHECK(NOT production_admitted)
);
CREATE TABLE ingest.osm_features (
 release_id uuid NOT NULL REFERENCES ingest.osm_batches,
 feature_id text NOT NULL,
 osm_type text NOT NULL CHECK(osm_type IN ('node','way','relation')),
 osm_id text NOT NULL CHECK(osm_id ~ '^[1-9][0-9]*$'),
 name text,
 category text,
 names jsonb NOT NULL,
 address jsonb NOT NULL,
 tags jsonb NOT NULL,
 poi boolean NOT NULL,
 geometry_status text NOT NULL CHECK(geometry_status IN ('available','unsupported_relation')),
 canonical public.geometry(Geometry,4326),
 PRIMARY KEY(release_id,feature_id),
 CHECK(feature_id='osm:'||osm_type||':'||osm_id),
 CHECK((canonical IS NULL AND geometry_status='unsupported_relation') OR
       (canonical IS NOT NULL AND geometry_status='available' AND NOT public.ST_IsEmpty(canonical) AND public.ST_IsValid(canonical)))
);
CREATE INDEX osm_features_geometry ON ingest.osm_features USING gist(canonical);
CREATE INDEX osm_features_category ON ingest.osm_features(release_id,category,feature_id) WHERE poi;
CREATE INDEX osm_features_name ON ingest.osm_features(release_id,lower(name));
GRANT SELECT,INSERT ON ingest.osm_batches,ingest.osm_features TO maps_ingest;

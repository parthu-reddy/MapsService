-- Independent inactive public discovery snapshots. No activation pointer,
-- implicit grant on ingest data, private resource projection or runtime writes.
CREATE TABLE spatial.discovery_releases (
 id uuid PRIMARY KEY,
 index_release text NOT NULL CHECK(index_release ~ '^sha256:[0-9a-f]{64}$'),
 source_id text NOT NULL,
 source_sha256 text NOT NULL CHECK(source_sha256 ~ '^[0-9a-f]{64}$'),
 prepared_sha256 text NOT NULL CHECK(prepared_sha256 ~ '^[0-9a-f]{64}$'),
 coverage_release_id uuid NOT NULL REFERENCES spatial.postal_releases,
 source_effective_at timestamptz,
 production_admitted boolean NOT NULL DEFAULT false CHECK(NOT production_admitted),
 coverage public.geometry(MultiPolygon,4326) NOT NULL
 CHECK(public.ST_IsValid(coverage) AND NOT public.ST_IsEmpty(coverage) AND public.ST_NPoints(coverage)<=10000)
);
CREATE TABLE spatial.discovery_features (
 release_id uuid NOT NULL REFERENCES spatial.discovery_releases,
 feature_id text COLLATE "C" NOT NULL,
 osm_type text NOT NULL CHECK(osm_type IN ('node','way','relation')),
 osm_id text NOT NULL CHECK(osm_id ~ '^[1-9][0-9]{0,18}$'),
 name text,
 category text,
 names jsonb NOT NULL CHECK(jsonb_typeof(names)='object'),
 address jsonb NOT NULL CHECK(jsonb_typeof(address)='object'),
 poi boolean NOT NULL,
 geometry_status text NOT NULL CHECK(geometry_status IN ('available','unsupported_relation')),
 canonical public.geometry(Geometry,4326),
 PRIMARY KEY(release_id,feature_id),
 CHECK(feature_id='osm:'||osm_type||':'||osm_id),
 CHECK((canonical IS NULL AND geometry_status='unsupported_relation') OR
  (canonical IS NOT NULL AND geometry_status='available' AND NOT public.ST_IsEmpty(canonical) AND public.ST_IsValid(canonical)))
);
CREATE INDEX discovery_category ON spatial.discovery_features(release_id,category,feature_id) WHERE poi;
CREATE INDEX discovery_geometry ON spatial.discovery_features USING gist(canonical);
CREATE INDEX discovery_geography ON spatial.discovery_features USING gist((canonical::public.geography));
GRANT SELECT ON spatial.discovery_releases,spatial.discovery_features TO maps_spatial;

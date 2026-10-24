-- Inactive domain candidates. Every source and row stays pinned to a batch.
CREATE TABLE ingest.postal_batches (
 release_id uuid PRIMARY KEY,
 country_iso text NOT NULL CHECK(country_iso='IN'),
 normalization_version text NOT NULL CHECK(normalization_version='postal-v1'),
 production_admitted boolean NOT NULL DEFAULT false CHECK(NOT production_admitted)
);
CREATE TABLE ingest.postal_sources (
 release_id uuid NOT NULL REFERENCES ingest.postal_batches,
 role text NOT NULL CHECK(role IN ('directory','boundaries','coverage')),
 source_id text NOT NULL,
 source_sha256 text NOT NULL CHECK(source_sha256 ~ '^[0-9a-f]{64}$'),
 manifest_sha256 text NOT NULL CHECK(manifest_sha256 ~ '^[0-9a-f]{64}$'),
 manifest jsonb NOT NULL,
 PRIMARY KEY(release_id,role)
);
CREATE TABLE ingest.postal_codes (
 release_id uuid NOT NULL REFERENCES ingest.postal_batches,
 country_iso text NOT NULL CHECK(country_iso='IN'),
 postal_code text NOT NULL CHECK(postal_code ~ '^[0-9]{6}$'),
 status text NOT NULL CHECK(status IN ('active','retired','special','unknown')),
 directory_present boolean NOT NULL,
 geometry_available boolean NOT NULL,
 PRIMARY KEY(release_id,postal_code)
);
CREATE TABLE ingest.postal_offices (
 release_id uuid NOT NULL,
 ordinal integer NOT NULL,
 source_office_id text NOT NULL,
 postal_code text NOT NULL,
 status text NOT NULL,
 original_record jsonb NOT NULL,
 canonical public.geometry(Point,4326),
 PRIMARY KEY(release_id,ordinal),
 UNIQUE(release_id,source_office_id),
 FOREIGN KEY(release_id,postal_code) REFERENCES ingest.postal_codes
);
CREATE TABLE ingest.postal_boundaries (
 release_id uuid NOT NULL,
 ordinal integer NOT NULL,
 source_feature_id text NOT NULL,
 postal_code text NOT NULL,
 source_geometry jsonb NOT NULL,
 properties jsonb NOT NULL,
 canonical public.geometry(MultiPolygon,4326) NOT NULL CHECK(NOT public.ST_IsEmpty(canonical) AND public.ST_IsValid(canonical)),
 PRIMARY KEY(release_id,ordinal),
 UNIQUE(release_id,source_feature_id),
 FOREIGN KEY(release_id,postal_code) REFERENCES ingest.postal_codes
);
CREATE TABLE ingest.postal_parts (
 release_id uuid NOT NULL,
 boundary_ordinal integer NOT NULL,
 part_index integer NOT NULL CHECK(part_index>0),
 canonical public.geometry(Polygon,4326) NOT NULL,
 PRIMARY KEY(release_id,boundary_ordinal,part_index),
 FOREIGN KEY(release_id,boundary_ordinal) REFERENCES ingest.postal_boundaries
);
CREATE TABLE ingest.postal_coverage (
 release_id uuid NOT NULL REFERENCES ingest.postal_batches,
 ordinal integer NOT NULL,
 region_id text NOT NULL,
 purpose text NOT NULL CHECK(purpose IN ('product_supported','political_display')),
 source_geometry jsonb NOT NULL,
 properties jsonb NOT NULL,
 canonical public.geometry(MultiPolygon,4326) NOT NULL CHECK(NOT public.ST_IsEmpty(canonical) AND public.ST_IsValid(canonical)),
 PRIMARY KEY(release_id,ordinal),
 UNIQUE(release_id,region_id)
);
CREATE TABLE ingest.postal_findings (
 release_id uuid NOT NULL REFERENCES ingest.postal_batches,
 code text NOT NULL,
 role text NOT NULL,
 ordinal integer NOT NULL,
 postal_code text NOT NULL,
 PRIMARY KEY(release_id,code,role,ordinal,postal_code)
);
CREATE INDEX ON ingest.postal_parts USING gist(canonical);
CREATE INDEX ON ingest.postal_coverage USING gist(canonical);
GRANT SELECT, INSERT ON ingest.postal_batches, ingest.postal_sources,
 ingest.postal_codes, ingest.postal_offices, ingest.postal_boundaries,
 ingest.postal_parts, ingest.postal_coverage, ingest.postal_findings TO maps_ingest;

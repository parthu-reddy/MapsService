-- Postal read models. Only the operator/release owner can populate these;
-- runtime spatial, ingestion, tile and routing roles cannot publish or mutate.
-- No active pointer or promotion from inactive ingest candidates is created.
CREATE TABLE spatial.postal_releases (
 id uuid PRIMARY KEY,
 country_iso text NOT NULL CHECK(country_iso='IN'),
 source_kind text NOT NULL CHECK(source_kind IN ('synthetic','admitted')),
 directory_release_id uuid NOT NULL,
 boundary_release_id uuid NOT NULL,
 coverage_release_id uuid NOT NULL,
 directory_complete boolean NOT NULL,
 boundary_complete boolean NOT NULL
);
CREATE TABLE spatial.postal_sources (
 release_id uuid NOT NULL REFERENCES spatial.postal_releases,
 role text NOT NULL CHECK(role IN ('directory','boundaries','coverage')),
 source_id text NOT NULL,
 source_sha256 text NOT NULL CHECK(source_sha256 ~ '^[0-9a-f]{64}$'),
 effective_at timestamptz,
 acquired_at timestamptz,
 PRIMARY KEY(release_id,role)
);
CREATE TABLE spatial.postal_codes (
 release_id uuid NOT NULL REFERENCES spatial.postal_releases,
 postal_code text NOT NULL CHECK(postal_code ~ '^[0-9]{6}$'),
 status text NOT NULL CHECK(status IN ('active','retired','special','unknown')),
 directory_present boolean NOT NULL,
 dataset_complete boolean NOT NULL,
 PRIMARY KEY(release_id,postal_code)
);
CREATE TABLE spatial.postal_offices (
 release_id uuid NOT NULL,
 postal_code text NOT NULL,
 source_office_id text NOT NULL,
 original_record jsonb NOT NULL CHECK(
  jsonb_typeof(original_record)='object' AND octet_length(original_record::text)<=65536 AND
  original_record-ARRAY['source_office_id','postal_code','name','status','coordinates']='{}'::jsonb AND
  original_record->>'source_office_id'=source_office_id AND original_record->>'postal_code'=postal_code AND
  original_record ?& ARRAY['source_office_id','postal_code','name','status']),
 PRIMARY KEY(release_id,source_office_id),
 FOREIGN KEY(release_id,postal_code) REFERENCES spatial.postal_codes
);
CREATE TABLE spatial.postal_boundaries (
 release_id uuid NOT NULL,
 postal_code text NOT NULL,
 source_feature_ids text[] NOT NULL CHECK(cardinality(source_feature_ids)>0),
 canonical public.geometry(MultiPolygon,4326) NOT NULL
   CHECK(public.ST_IsValid(canonical) AND NOT public.ST_IsEmpty(canonical) AND public.ST_NPoints(canonical)<=10000),
 PRIMARY KEY(release_id,postal_code),
 FOREIGN KEY(release_id,postal_code) REFERENCES spatial.postal_codes
);
CREATE INDEX ON spatial.postal_boundaries USING gist(canonical);
CREATE TABLE spatial.postal_coverage (
 release_id uuid NOT NULL REFERENCES spatial.postal_releases,
 region_id text NOT NULL,
 purpose text NOT NULL CHECK(purpose IN ('product_supported','political_display')),
 canonical public.geometry(MultiPolygon,4326) NOT NULL
   CHECK(public.ST_IsValid(canonical) AND NOT public.ST_IsEmpty(canonical) AND public.ST_NPoints(canonical)<=10000),
 PRIMARY KEY(release_id,region_id)
);
-- W02 owns graph generation/admission. A read can claim a complete empty set
-- only against an explicit completed graph for exactly this boundary release.
CREATE TABLE spatial.postal_graphs (
 release_id uuid PRIMARY KEY REFERENCES spatial.postal_releases,
 adjacency_release_id uuid NOT NULL,
 boundary_release_id uuid NOT NULL,
 algorithm_version text NOT NULL CHECK(length(algorithm_version)>0)
);
CREATE TABLE spatial.postal_relationships (
 release_id uuid NOT NULL REFERENCES spatial.postal_graphs,
 code_low text NOT NULL,
 code_high text NOT NULL CHECK(code_low<code_high),
 relation text NOT NULL CHECK(relation IN ('EDGE_NEIGHBOUR','POINT_CONTACT')),
 shared_border_m double precision NOT NULL CHECK(
   (relation='EDGE_NEIGHBOUR' AND shared_border_m>0 AND shared_border_m<'Infinity'::float8) OR
   (relation='POINT_CONTACT' AND shared_border_m=0)),
 PRIMARY KEY(release_id,code_low,code_high),
 FOREIGN KEY(release_id,code_low) REFERENCES spatial.postal_boundaries,
 FOREIGN KEY(release_id,code_high) REFERENCES spatial.postal_boundaries
);
GRANT SELECT ON spatial.postal_releases, spatial.postal_sources,
 spatial.postal_codes, spatial.postal_offices, spatial.postal_boundaries,
 spatial.postal_coverage, spatial.postal_graphs, spatial.postal_relationships TO maps_spatial;

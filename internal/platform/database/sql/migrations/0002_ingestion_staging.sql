-- Inactive technical staging only. No active pointer or source admission.
CREATE TABLE ingest.objects (
  release_id uuid NOT NULL,
  source_id text NOT NULL CHECK (source_id ~ '^[a-z0-9][a-z0-9_-]{0,79}$'),
  source_sha256 text NOT NULL CHECK (source_sha256 ~ '^[0-9a-f]{64}$'),
  manifest_sha256 text NOT NULL CHECK (manifest_sha256 ~ '^[0-9a-f]{64}$'),
  original_uri text NOT NULL,
  source_srid integer NOT NULL CHECK (source_srid IN (4326,3857)),
  synthetic boolean NOT NULL,
  production_admitted boolean NOT NULL DEFAULT false CHECK (NOT production_admitted),
  feature_count integer NOT NULL CHECK (feature_count BETWEEN 1 AND 1000),
  PRIMARY KEY (release_id, source_id)
);
CREATE TABLE ingest.features (
  release_id uuid NOT NULL,
  source_id text NOT NULL,
  ordinal integer NOT NULL CHECK (ordinal BETWEEN 0 AND 999),
  source_geometry jsonb NOT NULL,
  properties jsonb NOT NULL,
  canonical public.geometry(Geometry,4326) NOT NULL,
  display public.geometry(Geometry,3857),
  PRIMARY KEY (release_id,source_id,ordinal),
  FOREIGN KEY (release_id,source_id) REFERENCES ingest.objects,
  CHECK (NOT public.ST_IsEmpty(canonical) AND public.ST_IsValid(canonical)),
  CHECK (public.ST_XMin(public.Box3D(canonical)) >= -180 AND public.ST_XMax(public.Box3D(canonical)) <= 180
     AND public.ST_YMin(public.Box3D(canonical)) >= -90 AND public.ST_YMax(public.Box3D(canonical)) <= 90)
);
GRANT SELECT, INSERT ON ingest.objects, ingest.features TO maps_ingest;

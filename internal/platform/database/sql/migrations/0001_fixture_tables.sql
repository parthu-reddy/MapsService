-- Engineering fixtures only. These are not product resources or admitted data.
CREATE TABLE spatial.engineering_fixtures (
  id uuid PRIMARY KEY,
  source_kind text NOT NULL CHECK (source_kind='synthetic'),
  label text NOT NULL,
  revision integer NOT NULL CHECK (revision > 0),
  geom public.geometry(Polygon,4326) NOT NULL CHECK (public.ST_IsValid(geom) AND NOT public.ST_IsEmpty(geom)),
  private_value jsonb NOT NULL
);
CREATE TABLE routing.engineering_fixtures (
  id uuid PRIMARY KEY,
  source_kind text NOT NULL CHECK (source_kind='synthetic'),
  label text NOT NULL,
  revision integer NOT NULL CHECK (revision > 0),
  geom public.geometry(LineString,4326) NOT NULL CHECK (public.ST_IsValid(geom) AND NOT public.ST_IsEmpty(geom)),
  private_value jsonb NOT NULL
);
CREATE TABLE tiles_public.engineering_fixtures (
  id uuid PRIMARY KEY,
  source_kind text NOT NULL CHECK (source_kind='synthetic'),
  label text NOT NULL,
  revision integer NOT NULL CHECK (revision > 0),
  geom public.geometry(Polygon,4326) NOT NULL CHECK (public.ST_IsValid(geom) AND NOT public.ST_IsEmpty(geom))
);
GRANT SELECT, INSERT, UPDATE, DELETE ON spatial.engineering_fixtures TO maps_spatial;
GRANT SELECT, INSERT, UPDATE, DELETE ON routing.engineering_fixtures TO maps_routing;
GRANT SELECT ON tiles_public.engineering_fixtures TO maps_martin;

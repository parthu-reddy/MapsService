-- Disposable, synthetic fixtures. No India coverage or source-rights assertion.
\set ON_ERROR_STOP on
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS postgis_raster;
CREATE SCHEMA probe;
CREATE TABLE probe.topology_cases (
  name text PRIMARY KEY, a geometry(Polygon,4326), b geometry(Polygon,4326),
  expected text NOT NULL
);
INSERT INTO probe.topology_cases VALUES
 ('edge', ST_MakeEnvelope(76,10,77,11,4326), ST_MakeEnvelope(77,10,78,11,4326), 'edge'),
 ('corner', ST_MakeEnvelope(76,10,77,11,4326), ST_MakeEnvelope(77,11,78,12,4326), 'corner'),
 ('positive_micro_gap', ST_MakeEnvelope(76,10,77,11,4326), ST_MakeEnvelope(77.000000001,10,78,11,4326), 'disjoint'),
 ('gap', ST_MakeEnvelope(76,10,77,11,4326), ST_MakeEnvelope(77.01,10,78,11,4326), 'disjoint'),
 ('interior_overlap', ST_MakeEnvelope(76,10,77,11,4326), ST_MakeEnvelope(76.5,10,78,11,4326), 'interior_intersection'),
 ('containment', ST_MakeEnvelope(76,10,78,12,4326), ST_MakeEnvelope(76.5,10.5,77,11,4326), 'interior_intersection'),
 ('equal', ST_MakeEnvelope(76,10,77,11,4326), ST_MakeEnvelope(76,10,77,11,4326), 'equal'),
 ('inside_hole', ST_GeomFromText('POLYGON((76 10,80 10,80 14,76 14,76 10),(77 11,77 13,79 13,79 11,77 11))',4326), ST_MakeEnvelope(77.5,11.5,78.5,12.5,4326), 'disjoint');
CREATE VIEW probe.topology_results AS
 SELECT name, expected,
 CASE WHEN ST_Equals(a,b) THEN 'equal'
      WHEN ST_Relate(a,b,'T********') THEN 'interior_intersection'
      WHEN NOT ST_IsEmpty(ST_Intersection(ST_Boundary(a),ST_Boundary(b)))
       AND ST_Dimension(ST_Intersection(ST_Boundary(a),ST_Boundary(b))) = 1 THEN 'edge'
      WHEN NOT ST_IsEmpty(ST_Intersection(ST_Boundary(a),ST_Boundary(b)))
       AND ST_Dimension(ST_Intersection(ST_Boundary(a),ST_Boundary(b))) = 0 THEN 'corner'
      ELSE 'disjoint' END actual,
 ST_Relate(a,b) de9im
 FROM probe.topology_cases;
SELECT json_agg(t ORDER BY name) FROM probe.topology_results t;
DO $$ BEGIN
 IF EXISTS (SELECT 1 FROM probe.topology_results WHERE actual <> expected) THEN
   RAISE EXCEPTION 'Exact topology disagrees with frozen fixture answers';
 END IF;
END $$;

-- Point coverage includes boundaries and returns every match. A hole excludes
-- its interior; multipart components are not joined by a fabricated edge.
CREATE TABLE probe.areas(name text PRIMARY KEY, geom geometry(MultiPolygon,4326));
INSERT INTO probe.areas VALUES
 ('left', ST_Multi(ST_MakeEnvelope(76,10,77,11,4326))),
 ('right', ST_Multi(ST_MakeEnvelope(77,10,78,11,4326))),
 ('hole_and_part',ST_GeomFromText('MULTIPOLYGON(((76 10,80 10,80 14,76 14,76 10),(77 11,77 13,79 13,79 11,77 11)),((82 10,83 10,83 11,82 11,82 10)))',4326));
DO $$ BEGIN
 IF (SELECT count(*) FROM probe.areas WHERE name IN ('left','right') AND ST_Covers(geom,ST_SetSRID(ST_Point(77,10.5),4326))) <> 2 THEN
   RAISE EXCEPTION 'Shared-edge point must return both matches';
 END IF;
 IF (SELECT ST_Covers(geom,ST_SetSRID(ST_Point(78,12),4326)) FROM probe.areas WHERE name='hole_and_part') THEN
   RAISE EXCEPTION 'Hole interior must remain excluded';
 END IF;
 IF NOT (SELECT ST_Covers(geom,ST_SetSRID(ST_Point(82.5,10.5),4326)) FROM probe.areas WHERE name='hole_and_part') THEN
   RAISE EXCEPTION 'Disconnected second part must remain covered';
 END IF;
END $$;

CREATE TABLE public.probe_features (
 fid bigint PRIMARY KEY, kind text NOT NULL, name text NOT NULL,
 geom geometry(Geometry,4326) NOT NULL
);
INSERT INTO public.probe_features VALUES
 (101,'road','Fixture Road',ST_GeomFromText('LINESTRING(77.590 12.970,77.610 12.980)',4326)),
 (102,'water','Fixture Lake',ST_MakeEnvelope(77.593,12.972,77.597,12.976,4326)),
 (103,'building','Fixture Building',ST_MakeEnvelope(77.600,12.973,77.601,12.974,4326)),
 (104,'label','ಪರೀಕ್ಷೆ / परीक्षण',ST_SetSRID(ST_Point(77.6005,12.9735),4326));
CREATE INDEX ON public.probe_features USING gist(geom);
ANALYZE public.probe_features;
CREATE TABLE probe.metadata (id text PRIMARY KEY, subject text NOT NULL, fields jsonb NOT NULL);
INSERT INTO probe.metadata VALUES ('record-a','synthetic-road-101',
 '{"contractor":"optional example","inspection":{"passed":true,"count":2},"nullable":null,"costing":"descriptive only","exclude_polygons":"descriptive only","role":"descriptive only","Unicode":"ಕನ್ನಡ / हिन्दी","array":[1,"two",false]}'::jsonb);
DO $$ BEGIN
 IF (SELECT fields->'inspection'->>'passed' FROM probe.metadata WHERE id='record-a') <> 'true'
 OR (SELECT jsonb_typeof(fields->'nullable') FROM probe.metadata WHERE id='record-a') <> 'null'
 OR (SELECT fields->>'Unicode' FROM probe.metadata WHERE id='record-a') <> 'ಕನ್ನಡ / हिन्दी' THEN
   RAISE EXCEPTION 'JSONB value/type round trip failed';
 END IF;
END $$;
SELECT 'P02_RESULT:' || jsonb_build_object(
 'postgres',version(),'postgis',PostGIS_Full_Version(),
 'topology',(SELECT jsonb_agg(t ORDER BY name) FROM probe.topology_results t),
 'feature_count',(SELECT count(*) FROM public.probe_features),
 'metadata',(SELECT fields FROM probe.metadata WHERE id='record-a'),
 'scope','Synthetic engine primitives only; no application or national-scale acceptance'
)::text;

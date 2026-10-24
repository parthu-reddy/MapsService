-- Bounded inactive graph engineering. Runtime roles cannot build or alter it.
ALTER TABLE spatial.postal_boundaries ADD CONSTRAINT postal_graph_coordinate_bounds CHECK(
 public.ST_NDims(canonical)=2 AND public.ST_XMin(public.Box3D(canonical))>=-180
 AND public.ST_XMax(public.Box3D(canonical))<=180 AND public.ST_YMin(public.Box3D(canonical))>=-90
 AND public.ST_YMax(public.Box3D(canonical))<=90);
CREATE INDEX postal_boundaries_geography ON spatial.postal_boundaries USING gist((canonical::public.geography));
CREATE TABLE spatial.postal_graph_builds (
 release_id uuid PRIMARY KEY REFERENCES spatial.postal_releases,
 boundary_release_id uuid NOT NULL,
 algorithm_version text NOT NULL,
 engine_version text NOT NULL,
 canonical_sha256 text NOT NULL CHECK(canonical_sha256 ~ '^[0-9a-f]{64}$'),
 result_sha256 text NOT NULL CHECK(result_sha256 ~ '^[0-9a-f]{64}$'),
 status text NOT NULL CHECK(status IN ('built','quality_rejected')),
 report jsonb NOT NULL CHECK(jsonb_typeof(report)='object'),
 created_at timestamptz NOT NULL DEFAULT now()
);
-- Findings stay separate from public adjacency and remain operator-only.
-- Invalid source geometry is rejected by the canonical table constraints first.
CREATE FUNCTION spatial.postal_relation_v1(a public.geometry,b public.geometry) RETURNS jsonb
LANGUAGE plpgsql IMMUTABLE STRICT SET search_path=pg_catalog AS $$
DECLARE r text; m double precision:=0; d double precision; matrix text;
BEGIN
 IF public.ST_SRID(a)<>4326 OR public.ST_SRID(b)<>4326
 OR public.GeometryType(a) NOT IN ('POLYGON','MULTIPOLYGON')
 OR public.GeometryType(b) NOT IN ('POLYGON','MULTIPOLYGON')
 OR public.ST_IsEmpty(a) OR public.ST_IsEmpty(b)
 OR public.ST_NDims(a)<>2 OR public.ST_NDims(b)<>2
 OR NOT (public.ST_XMin(public.Box3D(a))>=-180 AND public.ST_XMax(public.Box3D(a))<=180
 AND public.ST_YMin(public.Box3D(a))>=-90 AND public.ST_YMax(public.Box3D(a))<=90
 AND public.ST_XMin(public.Box3D(b))>=-180 AND public.ST_XMax(public.Box3D(b))<=180
 AND public.ST_YMin(public.Box3D(b))>=-90 AND public.ST_YMax(public.Box3D(b))<=90)
 OR NOT public.ST_IsValid(a) OR NOT public.ST_IsValid(b) THEN
  RETURN jsonb_build_object('relation','INVALID_GEOMETRY','shared_border_m',0);
 END IF;
 matrix:=public.ST_Relate(a,b);
 IF public.ST_Equals(a,b) THEN r:='IDENTICAL';
 ELSIF public.ST_Covers(a,b) THEN r:='CONTAINS';
 ELSIF public.ST_Covers(b,a) THEN r:='WITHIN';
 ELSIF public.ST_RelateMatch(matrix,'T********') THEN r:='OVERLAP_DEFECT';
 ELSE
  m:=public.ST_Length(public.ST_CollectionExtract(public.ST_Intersection(public.ST_Boundary(a),public.ST_Boundary(b)),2)::public.geography);
  IF m>0 THEN r:='EDGE_NEIGHBOUR';
  ELSIF public.ST_Touches(a,b) THEN r:='POINT_CONTACT';
  ELSE
   d:=public.ST_Distance(a::public.geography,b::public.geography);
   -- Geography distance is reported to 1e-8 m by this pinned engine. Freeze
   -- inclusive <=3 on that reported value; never alter the exact relation.
   IF d<=3 THEN r:='PROXIMITY_DIAGNOSTIC'; ELSE r:='DISJOINT'; END IF;
  END IF;
 END IF;
 RETURN jsonb_build_object('relation',r,'shared_border_m',m,'distance_m',d,'de9im',matrix);
END $$;
REVOKE ALL ON FUNCTION spatial.postal_relation_v1(public.geometry,public.geometry) FROM PUBLIC;

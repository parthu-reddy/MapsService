-- Engineering candidate only. No application endpoint or admitted postal release.
CREATE SCHEMA topology_probe;
CREATE FUNCTION topology_probe.relation(a geometry, b geometry) RETURNS jsonb
LANGUAGE plpgsql IMMUTABLE STRICT AS $$
DECLARE common_line_m double precision := 0; result text;
BEGIN
 IF ST_SRID(a) <> 4326 OR ST_SRID(b) <> 4326
    OR GeometryType(a) NOT IN ('POLYGON','MULTIPOLYGON')
    OR GeometryType(b) NOT IN ('POLYGON','MULTIPOLYGON')
    OR ST_IsEmpty(a) OR ST_IsEmpty(b) OR NOT ST_IsValid(a) OR NOT ST_IsValid(b) THEN
  RETURN jsonb_build_object('relation','INVALID_GEOMETRY','default_neighbour',false);
 END IF;
 IF ST_Equals(a,b) THEN result := 'IDENTICAL';
 ELSIF ST_Covers(a,b) THEN result := 'CONTAINS';
 ELSIF ST_Covers(b,a) THEN result := 'WITHIN';
 ELSIF ST_Relate(a,b,'T********') THEN result := 'OVERLAP_DEFECT';
 ELSE
  common_line_m := ST_Length(ST_CollectionExtract(ST_Intersection(ST_Boundary(a),ST_Boundary(b)),2)::geography);
  IF common_line_m > 0 THEN result := 'EDGE_NEIGHBOUR';
  ELSIF ST_Touches(a,b) THEN result := 'POINT_CONTACT';
  ELSIF ST_DWithin(a::geography,b::geography,3) THEN result := 'PROXIMITY_DIAGNOSTIC';
  ELSE result := 'DISJOINT'; END IF;
 END IF;
 RETURN jsonb_build_object('relation',result,'default_neighbour',result='EDGE_NEIGHBOUR','common_line_m',common_line_m);
END $$;

-- Explicit public, synthetic-only table projection. No private schema access,
-- SECURITY DEFINER, dynamic SQL or implicit table/function publication.
CREATE FUNCTION tiles_public.public_fixture(z integer,x integer,y integer,query_params json)
RETURNS bytea LANGUAGE plpgsql STABLE PARALLEL SAFE SECURITY INVOKER
SET search_path = pg_catalog, public, tiles_public AS $function$
DECLARE result bytea; envelope public.geometry; wanted integer; n integer;
BEGIN
 IF z<0 OR z>14 OR x<0 OR y<0 OR x>=2^z OR y>=2^z THEN
  RAISE EXCEPTION 'tile bounds';
 END IF;
 IF query_params IS NULL OR json_typeof(query_params)<>'object'
    OR (SELECT count(*) FROM json_object_keys(query_params))<>1
    OR query_params->>'revision' IS NULL
    OR NOT (query_params->>'revision' ~ '^[1-9][0-9]{0,8}$') THEN
  RAISE EXCEPTION 'revision required';
 END IF;
 wanted:=(query_params->>'revision')::integer;
 envelope:=public.ST_TileEnvelope(z,x,y);
 SELECT count(*) INTO n FROM tiles_public.engineering_fixtures f
 WHERE f.source_kind='synthetic' AND f.revision=wanted AND f.geom && public.ST_Transform(public.ST_TileEnvelope(z,x,y,margin=>0.03125),4326);
 IF n>128 THEN RAISE EXCEPTION 'tile feature budget exceeded'; END IF;
 SELECT public.ST_AsMVT(q,'public_fixtures',4096,'geom') INTO result FROM (
  SELECT f.id::text AS feature_ref,f.label,f.revision,
   public.ST_AsMVTGeom(public.ST_Transform(f.geom,3857),envelope,4096,128,true) AS geom
  FROM tiles_public.engineering_fixtures f
  WHERE f.source_kind='synthetic' AND f.revision=wanted AND f.geom && public.ST_Transform(public.ST_TileEnvelope(z,x,y,margin=>0.03125),4326)
  ORDER BY f.id
 ) q;
 IF octet_length(result)>262144 THEN RAISE EXCEPTION 'tile byte budget exceeded'; END IF;
 RETURN coalesce(result,''::bytea);
END
$function$;
REVOKE ALL ON FUNCTION tiles_public.public_fixture(integer,integer,integer,json) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION tiles_public.public_fixture(integer,integer,integer,json) TO maps_martin;

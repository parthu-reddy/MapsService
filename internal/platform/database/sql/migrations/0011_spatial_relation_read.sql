-- A fixed, bounded wrapper reuses the operator-only canonical classifier.
-- The runtime cannot execute the unbounded helper, write graph tables or build.
CREATE FUNCTION spatial.bounded_relation_v1(a public.geometry,b public.geometry) RETURNS jsonb
LANGUAGE plpgsql IMMUTABLE STRICT SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE parts integer; holes integer;
BEGIN
 IF public.ST_NPoints(a)+public.ST_NPoints(b)>25000 THEN
  RAISE EXCEPTION 'relation complexity limit' USING ERRCODE='54000';
 END IF;
 SELECT max(n),max(h) INTO parts,holes FROM (
  SELECT count(*) n,coalesce(sum(public.ST_NumInteriorRings(d.geom)),0) h FROM public.ST_Dump(a) d
  UNION ALL
  SELECT count(*),coalesce(sum(public.ST_NumInteriorRings(d.geom)),0) FROM public.ST_Dump(b) d
 ) counts;
 IF parts>100 OR holes>100 THEN
  RAISE EXCEPTION 'relation complexity limit' USING ERRCODE='54000';
 END IF;
 RETURN spatial.postal_relation_v1(a,b);
END $$;
REVOKE ALL ON FUNCTION spatial.bounded_relation_v1(public.geometry,public.geometry) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION spatial.bounded_relation_v1(public.geometry,public.geometry) TO maps_spatial;

-- P08-W04 canonical validated snapshots. No active release or old revision is
-- rewritten. Existing drafts stay explicitly unvalidated and undiscoverable.
ALTER TABLE spatial.area_records DROP CONSTRAINT area_records_lifecycle_check;
ALTER TABLE spatial.area_records ADD CHECK(lifecycle IN ('draft','active','archived'));
ALTER TABLE spatial.area_revisions DROP CONSTRAINT area_revisions_geometry_state_check;
ALTER TABLE spatial.area_revisions ADD CHECK(geometry_state IN ('unvalidated','validated'));
ALTER TABLE spatial.area_revisions
 ADD COLUMN canonical public.geometry(Geometry,4326),
 ADD COLUMN canonical_document bytea,
 ADD COLUMN geometry_summary jsonb,
 ADD COLUMN lifecycle text NOT NULL DEFAULT 'draft' CHECK(lifecycle IN ('draft','active','archived')),
 ADD COLUMN operation text NOT NULL DEFAULT 'create-draft' CHECK(operation IN ('create-draft','create','replace','archive','restore')),
 ADD CONSTRAINT area_validation_binding CHECK(COALESCE(
  (geometry_state='unvalidated' AND canonical IS NULL AND canonical_document IS NULL AND geometry_summary IS NULL AND lifecycle<>'active') OR
  (geometry_state='validated' AND canonical IS NOT NULL AND canonical_document IS NOT NULL AND geometry_summary IS NOT NULL
   AND public.GeometryType(canonical) IN ('POLYGON','MULTIPOLYGON') AND NOT public.ST_IsEmpty(canonical)
   AND public.ST_IsValid(canonical) AND public.ST_IsPolygonCCW(canonical)
   AND octet_length(canonical_document)<=10000000
   AND convert_from(canonical_document,'UTF8')::jsonb=document
   AND encode(sha256(canonical_document),'hex')=document_sha256
   AND public.ST_AsEWKB(public.ST_SetSRID(public.ST_GeomFromGeoJSON(document->'geometry'),4326),'NDR')=public.ST_AsEWKB(canonical,'NDR')
   AND geometry_summary->>'shape_sha256'='sha256:'||encode(sha256(public.ST_AsEWKB(canonical,'NDR')),'hex')
   AND geometry_summary ?& ARRAY['policy','coverage_snapshot','source_release','coverage_release','area_m2','perimeter_m','parts','holes','vertices']
   AND (geometry_summary->>'area_m2')::double precision>0 AND (geometry_summary->>'perimeter_m')::double precision>0),false));
CREATE INDEX area_canonical_lookup ON spatial.area_revisions USING gist(canonical) WHERE geometry_state='validated';
GRANT UPDATE(current_revision,lifecycle) ON spatial.area_records TO maps_spatial;
-- Enforce coherent heads even if a trusted adapter forgets to append a snapshot.
-- No additional UPDATE or DELETE privilege on immutable revision rows.
CREATE FUNCTION spatial.guard_area_head() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF EXISTS(SELECT FROM spatial.area_records a
   JOIN spatial.resource_authorities r ON r.id=a.id
   JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(a.id,a.current_revision)
   WHERE a.id=NEW.id AND (r.revision<>a.current_revision OR a.lifecycle<>v.lifecycle)) THEN
   RAISE EXCEPTION 'Incoherent area head' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION spatial.guard_area_head() FROM PUBLIC;
CREATE CONSTRAINT TRIGGER area_head_consistent AFTER INSERT OR UPDATE ON spatial.area_records
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION spatial.guard_area_head();
CREATE CONSTRAINT TRIGGER area_authority_head_consistent AFTER UPDATE ON spatial.resource_authorities
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION spatial.guard_area_head();
-- Publication stays denied by 0013 until the separate product projection work.

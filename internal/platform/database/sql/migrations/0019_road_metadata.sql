-- Routing-owned descriptive road records. Publication exposes the complete
-- record and exact binding; it never publishes the road/section authority.
CREATE TABLE routing.metadata_records (
 id uuid PRIMARY KEY,
 kind text NOT NULL DEFAULT 'metadata' CHECK(kind='metadata'),
 current_revision bigint NOT NULL DEFAULT 1 CHECK(current_revision>0),
 FOREIGN KEY(id,kind) REFERENCES routing.resource_authorities(id,kind)
);
CREATE TABLE routing.metadata_revisions (
 record_id uuid NOT NULL REFERENCES routing.metadata_records(id),
 revision bigint NOT NULL CHECK(revision>0),
 section_id uuid NOT NULL,
 section_revision bigint NOT NULL,
 canonical_document bytea NOT NULL CHECK(octet_length(canonical_document)<=65536),
 document_sha256 text NOT NULL CHECK(encode(sha256(canonical_document),'hex')=document_sha256),
 lifecycle text NOT NULL CHECK(lifecycle IN ('draft','published','withdrawn')),
 author_issuer text NOT NULL,
 author_subject text NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(record_id,revision),
 FOREIGN KEY(section_id,section_revision) REFERENCES routing.road_section_revisions(section_id,revision),
 FOREIGN KEY(author_issuer,author_subject) REFERENCES routing.actor_authorities(issuer,subject),
 CHECK(COALESCE(convert_from(canonical_document,'UTF8')::jsonb->>'subject_kind'='road_section' AND
  convert_from(canonical_document,'UTF8')::jsonb->>'subject_id'=section_id::text AND
  convert_from(canonical_document,'UTF8')::jsonb->>'subject_revision'=section_revision::text,false))
);
ALTER TABLE routing.metadata_records ADD FOREIGN KEY(id,current_revision)
 REFERENCES routing.metadata_revisions(record_id,revision) DEFERRABLE INITIALLY DEFERRED;
CREATE INDEX road_metadata_subject ON routing.metadata_revisions(section_id,section_revision,record_id,revision);
CREATE FUNCTION routing.guard_metadata_head() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF EXISTS(SELECT FROM routing.metadata_records o JOIN routing.resource_authorities r ON r.id=o.id
    WHERE o.id=NEW.id AND (r.revision<>o.current_revision OR NOT EXISTS(
     SELECT FROM routing.metadata_revisions v WHERE (v.record_id,v.revision)=(o.id,o.current_revision)
      AND CASE WHEN v.lifecycle='published' THEN r.visibility='public' AND r.publication='published'
       ELSE r.visibility='private' AND r.publication='draft' END))) THEN
   RAISE EXCEPTION 'Incoherent road metadata head' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION routing.guard_metadata_head() FROM PUBLIC;
CREATE CONSTRAINT TRIGGER metadata_head_consistent AFTER INSERT OR UPDATE ON routing.metadata_records
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION routing.guard_metadata_head();
CREATE CONSTRAINT TRIGGER metadata_authority_consistent AFTER INSERT OR UPDATE ON routing.resource_authorities
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION routing.guard_metadata_head();
GRANT SELECT,INSERT ON routing.metadata_records,routing.metadata_revisions TO maps_routing;
GRANT UPDATE(current_revision) ON routing.metadata_records TO maps_routing;

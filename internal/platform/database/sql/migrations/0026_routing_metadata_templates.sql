-- Routing owns its optional descriptive templates. Existing documents and
-- spatial definitions are unchanged; no template is published as a resource.
CREATE TABLE routing.metadata_templates (
 id uuid PRIMARY KEY,
 kind text NOT NULL DEFAULT 'metadata' CHECK(kind='metadata'),
 current_revision bigint NOT NULL DEFAULT 1 CHECK(current_revision>0),
 FOREIGN KEY(id,kind) REFERENCES routing.resource_authorities(id,kind)
);
CREATE TABLE routing.metadata_template_revisions (
 template_id uuid NOT NULL REFERENCES routing.metadata_templates(id),
 revision bigint NOT NULL CHECK(revision>0),
 canonical_document bytea NOT NULL CHECK(octet_length(canonical_document)<=65536),
 document_sha256 text NOT NULL CHECK(encode(sha256(canonical_document),'hex')=document_sha256),
 retired boolean NOT NULL DEFAULT false,
 author_issuer text NOT NULL,
 author_subject text NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(template_id,revision),
 FOREIGN KEY(author_issuer,author_subject) REFERENCES routing.actor_authorities(issuer,subject),
 CHECK(COALESCE(convert_from(canonical_document,'UTF8')::jsonb->>'schema_version'='1' AND
  jsonb_typeof(convert_from(canonical_document,'UTF8')::jsonb->'fields')='object',false))
);
ALTER TABLE routing.metadata_templates ADD FOREIGN KEY(id,current_revision)
 REFERENCES routing.metadata_template_revisions(template_id,revision) DEFERRABLE INITIALLY DEFERRED;
ALTER TABLE routing.metadata_revisions ADD COLUMN template_id uuid,
 ADD COLUMN template_revision bigint,
 ADD FOREIGN KEY(template_id,template_revision) REFERENCES routing.metadata_template_revisions(template_id,revision),
 ADD CHECK((template_id IS NULL)=(template_revision IS NULL)),
 ADD CHECK(COALESCE(
  (template_id IS NULL AND (NOT convert_from(canonical_document,'UTF8')::jsonb ? 'template' OR
   convert_from(canonical_document,'UTF8')::jsonb->'template'='null'::jsonb)) OR
  (template_id IS NOT NULL AND
   convert_from(canonical_document,'UTF8')::jsonb->'template'->>'id'=template_id::text AND
   convert_from(canonical_document,'UTF8')::jsonb->'template'->>'revision'=template_revision::text),false));
CREATE FUNCTION routing.guard_metadata_template_head() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF EXISTS(SELECT FROM routing.metadata_templates t JOIN routing.resource_authorities r ON r.id=t.id
   WHERE t.id=NEW.id AND (r.revision<>t.current_revision OR r.visibility<>'private' OR r.publication<>'draft' OR
    EXISTS(SELECT FROM routing.metadata_records o WHERE o.id=t.id))) THEN
   RAISE EXCEPTION 'Incoherent routing template head' USING ERRCODE='23514';
  END IF;
  -- A resource cannot simultaneously be a template and a road metadata record.
  IF EXISTS(SELECT FROM routing.metadata_templates t JOIN routing.metadata_records o ON o.id=t.id WHERE t.id=NEW.id) THEN
   RAISE EXCEPTION 'Ambiguous routing metadata kind' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION routing.guard_metadata_template_head() FROM PUBLIC;
CREATE CONSTRAINT TRIGGER metadata_template_head_consistent AFTER INSERT OR UPDATE ON routing.metadata_templates
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION routing.guard_metadata_template_head();
CREATE CONSTRAINT TRIGGER metadata_template_authority_consistent AFTER INSERT OR UPDATE ON routing.resource_authorities
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION routing.guard_metadata_template_head();
CREATE CONSTRAINT TRIGGER metadata_record_template_disjoint AFTER INSERT OR UPDATE ON routing.metadata_records
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION routing.guard_metadata_template_head();
GRANT SELECT,INSERT ON routing.metadata_templates,routing.metadata_template_revisions TO maps_routing;
GRANT UPDATE(current_revision) ON routing.metadata_templates TO maps_routing;
-- Immutable definitions have no UPDATE/DELETE grants. Other roles get no access.

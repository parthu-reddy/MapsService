-- P10-W01 spatial-owned metadata. No routing/private product adapter, source,
-- existing record, active release or prior migration is changed.
CREATE TABLE spatial.metadata_objects (
 id uuid PRIMARY KEY,
 resource_kind text NOT NULL DEFAULT 'metadata' CHECK(resource_kind='metadata'),
 object_kind text NOT NULL CHECK(object_kind IN ('record','template')),
 current_revision bigint NOT NULL DEFAULT 1 CHECK(current_revision>0),
 UNIQUE(id,object_kind),
 FOREIGN KEY(id,resource_kind) REFERENCES spatial.resource_authorities(id,kind)
);
CREATE TABLE spatial.metadata_template_revisions (
 object_id uuid NOT NULL,
 object_kind text NOT NULL DEFAULT 'template' CHECK(object_kind='template'),
 revision bigint NOT NULL CHECK(revision>0),
 document jsonb NOT NULL CHECK(jsonb_typeof(document)='object' AND document ?& ARRAY['schema_version','name','fields']),
 canonical_document bytea NOT NULL CHECK(octet_length(canonical_document)<=65536),
 document_sha256 text NOT NULL CHECK(document_sha256 ~ '^[0-9a-f]{64}$'),
 retired boolean NOT NULL DEFAULT false,
 author_issuer text NOT NULL,
 author_subject text NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(object_id,revision),
 FOREIGN KEY(object_id,object_kind) REFERENCES spatial.metadata_objects(id,object_kind),
 FOREIGN KEY(author_issuer,author_subject) REFERENCES spatial.actor_authorities(issuer,subject),
 CHECK(convert_from(canonical_document,'UTF8')::jsonb=document AND encode(sha256(canonical_document),'hex')=document_sha256)
);
CREATE TABLE spatial.metadata_record_revisions (
 object_id uuid NOT NULL,
 object_kind text NOT NULL DEFAULT 'record' CHECK(object_kind='record'),
 revision bigint NOT NULL CHECK(revision>0),
 subject_kind text NOT NULL DEFAULT 'custom_area' CHECK(subject_kind='custom_area'),
 subject_id uuid NOT NULL,
 subject_revision bigint NOT NULL CHECK(subject_revision>0),
 document jsonb NOT NULL CHECK(COALESCE(jsonb_typeof(document)='object' AND document->>'schema_version'='1' AND jsonb_typeof(document->'attributes')='object',false)),
 canonical_document bytea NOT NULL CHECK(octet_length(canonical_document)<=65536),
 document_sha256 text NOT NULL CHECK(document_sha256 ~ '^[0-9a-f]{64}$'),
 template_id uuid,
 template_revision bigint,
 author_issuer text NOT NULL,
 author_subject text NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(object_id,revision),
 FOREIGN KEY(object_id,object_kind) REFERENCES spatial.metadata_objects(id,object_kind),
 FOREIGN KEY(subject_id,subject_revision) REFERENCES spatial.area_revisions(area_id,revision),
 FOREIGN KEY(template_id,template_revision) REFERENCES spatial.metadata_template_revisions(object_id,revision),
 FOREIGN KEY(author_issuer,author_subject) REFERENCES spatial.actor_authorities(issuer,subject),
 CHECK((template_id IS NULL)=(template_revision IS NULL)),
 CHECK(COALESCE(document->>'subject_kind'=subject_kind AND document->>'subject_id'=subject_id::text AND document->>'subject_revision'=subject_revision::text,false)),
 CHECK(COALESCE((template_id IS NULL AND (NOT document ? 'template' OR document->'template'='null'::jsonb)) OR (document->'template'->>'id'=template_id::text AND (document->'template'->>'revision')::bigint=template_revision),false)),
 CHECK(convert_from(canonical_document,'UTF8')::jsonb=document AND encode(sha256(canonical_document),'hex')=document_sha256)
);
CREATE FUNCTION spatial.guard_metadata_head() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF EXISTS(SELECT FROM spatial.metadata_objects o JOIN spatial.resource_authorities r ON r.id=o.id
   WHERE o.id=NEW.id AND (r.visibility<>'private' OR r.publication<>'draft' OR r.revision<>o.current_revision OR
    (o.object_kind='template' AND NOT EXISTS(SELECT FROM spatial.metadata_template_revisions v WHERE (v.object_id,v.revision)=(o.id,o.current_revision))) OR
    (o.object_kind='record' AND NOT EXISTS(SELECT FROM spatial.metadata_record_revisions v WHERE (v.object_id,v.revision)=(o.id,o.current_revision))))) THEN
   RAISE EXCEPTION 'Incoherent or published metadata head' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION spatial.guard_metadata_head() FROM PUBLIC;
CREATE CONSTRAINT TRIGGER metadata_head_consistent AFTER INSERT OR UPDATE ON spatial.metadata_objects
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION spatial.guard_metadata_head();
CREATE CONSTRAINT TRIGGER metadata_authority_head_consistent AFTER INSERT OR UPDATE ON spatial.resource_authorities
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION spatial.guard_metadata_head();
GRANT SELECT,INSERT ON spatial.metadata_objects,spatial.metadata_template_revisions,spatial.metadata_record_revisions TO maps_spatial;
GRANT UPDATE(current_revision) ON spatial.metadata_objects TO maps_spatial;
-- Immutable revisions have no UPDATE/DELETE privilege. No other domain role,
-- Martin or PUBLIC receives access. Publication remains deliberately blocked.

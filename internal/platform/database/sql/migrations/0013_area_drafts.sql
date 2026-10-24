-- P08-W01 unmounted area drafts. Existing authority/grant/audit/outbox tables
-- remain the only ownership and grant ledger. No geometry is validated or
-- exposed; W02 must add canonical geometry and coverage/metric evidence.
ALTER TABLE spatial.resource_authorities ADD CONSTRAINT resource_id_kind UNIQUE(id,kind);
CREATE TABLE spatial.area_records (
 id uuid PRIMARY KEY,
 resource_kind text NOT NULL DEFAULT 'area' CHECK(resource_kind='area'),
 current_revision bigint NOT NULL DEFAULT 1 CHECK(current_revision>0),
 lifecycle text NOT NULL DEFAULT 'draft' CHECK(lifecycle IN ('draft','archived')),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 FOREIGN KEY(id,resource_kind) REFERENCES spatial.resource_authorities(id,kind)
);
CREATE TABLE spatial.area_revisions (
 area_id uuid NOT NULL REFERENCES spatial.area_records(id),
 revision bigint NOT NULL CHECK(revision>0),
 document jsonb NOT NULL CHECK (COALESCE((
  jsonb_typeof(document)='object' AND document ?& ARRAY['name','attributes','geometry'] AND
  jsonb_typeof(document->'name')='string' AND length(btrim(document->>'name'))>0 AND
  octet_length(document->>'name')<=16384 AND
  jsonb_typeof(document->'attributes')='object' AND
  jsonb_typeof(document->'geometry')='object' AND
  document->'geometry'->>'type' IN ('Polygon','MultiPolygon') AND
  jsonb_typeof(document->'geometry'->'coordinates')='array' AND
  octet_length(document::text)<=10000000),false)),
 document_sha256 text NOT NULL CHECK(document_sha256 ~ '^[0-9a-f]{64}$'),
 geometry_state text NOT NULL DEFAULT 'unvalidated' CHECK(geometry_state='unvalidated'),
 author_issuer text NOT NULL,
 author_subject text NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(area_id,revision),
 FOREIGN KEY(author_issuer,author_subject) REFERENCES spatial.actor_authorities(issuer,subject)
);
-- Creation can insert head and snapshot in either order in one transaction;
-- no commit may acknowledge a head without an actual immutable snapshot.
ALTER TABLE spatial.area_records ADD CONSTRAINT area_current_snapshot
 FOREIGN KEY(id,current_revision) REFERENCES spatial.area_revisions(area_id,revision)
 DEFERRABLE INITIALLY DEFERRED;
CREATE FUNCTION spatial.guard_unvalidated_area() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF NEW.publication='published' AND EXISTS(SELECT 1 FROM spatial.area_records WHERE id=NEW.id) THEN
   RAISE EXCEPTION 'Unvalidated area cannot be published' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION spatial.guard_unvalidated_area() FROM PUBLIC;
CREATE TRIGGER guard_unvalidated_area BEFORE UPDATE ON spatial.resource_authorities
 FOR EACH ROW EXECUTE FUNCTION spatial.guard_unvalidated_area();
CREATE FUNCTION spatial.guard_area_draft_insert() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  PERFORM 1 FROM spatial.resource_authorities
   WHERE id=NEW.id AND kind='area' AND visibility='private' AND publication='draft' FOR SHARE;
  IF NOT FOUND THEN
   RAISE EXCEPTION 'Area requires private draft authority' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION spatial.guard_area_draft_insert() FROM PUBLIC;
CREATE TRIGGER guard_area_draft_insert BEFORE INSERT ON spatial.area_records
 FOR EACH ROW EXECUTE FUNCTION spatial.guard_area_draft_insert();
GRANT SELECT,INSERT ON spatial.area_records,spatial.area_revisions TO maps_spatial;
-- No UPDATE/DELETE, PUBLIC, routing, ingest or Martin privileges. W04 owns
-- lifecycle/head edits. Current-grant checks remain mandatory in application
-- adapters; service SQL privileges do not authenticate a product user.

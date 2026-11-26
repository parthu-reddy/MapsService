-- Routing-domain authority ledger. No existing content is made public, and
-- authentication alone never inserts or approves an actor.
CREATE TABLE routing.actor_authorities (
  issuer text NOT NULL CHECK (length(issuer) BETWEEN 1 AND 2048),
  subject text NOT NULL CHECK (length(subject) BETWEEN 1 AND 256),
  role text NOT NULL CHECK (role IN ('viewer','unapproved','editor','publisher','operator')),
  approved boolean NOT NULL DEFAULT false,
  active boolean NOT NULL DEFAULT true,
  epoch bigint NOT NULL DEFAULT 1 CHECK (epoch > 0),
  PRIMARY KEY (issuer,subject)
);
CREATE TABLE routing.resource_authorities (
  id uuid PRIMARY KEY,
  kind text NOT NULL CHECK (kind IN ('road','road_section','metadata','saved_route')),
  owner_issuer text NOT NULL,
  owner_subject text NOT NULL,
  visibility text NOT NULL DEFAULT 'private' CHECK (visibility IN ('private','public')),
  publication text NOT NULL DEFAULT 'draft' CHECK (publication IN ('draft','published')),
  revision bigint NOT NULL DEFAULT 1 CHECK (revision > 0),
  epoch bigint NOT NULL DEFAULT 1 CHECK (epoch > 0),
  FOREIGN KEY (owner_issuer,owner_subject) REFERENCES routing.actor_authorities(issuer,subject),
  CHECK ((visibility='public')=(publication='published'))
);
CREATE TABLE routing.resource_grants (
  resource_id uuid NOT NULL REFERENCES routing.resource_authorities(id),
  issuer text NOT NULL,
  subject text NOT NULL,
  permissions text[] NOT NULL CHECK (
    cardinality(permissions) BETWEEN 1 AND 4 AND
    permissions <@ ARRAY['read','edit','export','publish']::text[]),
  PRIMARY KEY (resource_id,issuer,subject),
  FOREIGN KEY (issuer,subject) REFERENCES routing.actor_authorities(issuer,subject)
);
CREATE TABLE routing.permission_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  resource_id uuid NOT NULL REFERENCES routing.resource_authorities(id),
  actor_hash text NOT NULL CHECK (actor_hash ~ '^[0-9a-f]{64}$'),
  operation text NOT NULL CHECK (operation IN ('create','edit','grant','revoke','publish','withdraw')),
  revision bigint NOT NULL,
  epoch bigint NOT NULL,
  recorded_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- Service credentials can use current approvals but cannot provision, approve
-- or elevate themselves. Operator management remains a separate trusted path.
GRANT SELECT ON routing.actor_authorities TO maps_routing;
-- Row locks require UPDATE privilege; one inert column is sufficient. The
-- service cannot change role, approval, active state or the authority epoch.
ALTER TABLE routing.actor_authorities ADD COLUMN lock_marker boolean NOT NULL DEFAULT false;
GRANT UPDATE(lock_marker) ON routing.actor_authorities TO maps_routing;
GRANT SELECT, INSERT, UPDATE ON routing.resource_authorities TO maps_routing;
GRANT SELECT, INSERT, UPDATE, DELETE ON routing.resource_grants TO maps_routing;
GRANT SELECT, INSERT ON routing.permission_events TO maps_routing;

-- Append-only redacted audit is permission_events. A trigger guarantees its
-- outbox identity is committed atomically, including legacy mutation callers.
CREATE TABLE routing.mutation_receipts (
 actor_hash text NOT NULL CHECK(actor_hash ~ '^[0-9a-f]{64}$'),
 key_hash text NOT NULL CHECK(key_hash ~ '^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 event_id uuid NOT NULL UNIQUE REFERENCES routing.permission_events(id),
 PRIMARY KEY(actor_hash,key_hash)
);
CREATE TABLE routing.mutation_outbox (
 event_id uuid PRIMARY KEY REFERENCES routing.permission_events(id),
 resource_id uuid NOT NULL,
 actor_hash text NOT NULL,
 operation text NOT NULL,
 revision bigint NOT NULL,
 epoch bigint NOT NULL,
 recorded_at timestamptz NOT NULL,
 attempts integer NOT NULL DEFAULT 0 CHECK(attempts>=0),
 delivered_at timestamptz,
 -- A failed delivery is retried no earlier than next_attempt_at (bounded, jittered
 -- backoff). After the attempt ceiling it is dead-lettered: retained and visible,
 -- never retried automatically and never counted as delivered.
 next_attempt_at timestamptz NOT NULL DEFAULT '-infinity',
 dead_lettered_at timestamptz,
 CHECK(delivered_at IS NULL OR dead_lettered_at IS NULL)
);
CREATE INDEX mutation_outbox_pending ON routing.mutation_outbox(next_attempt_at,recorded_at,event_id) WHERE delivered_at IS NULL AND dead_lettered_at IS NULL;
-- The delivered invalidation watermark: the newest authorisation epoch whose
-- event has been applied for each resource. Epoch increases on every mutation of
-- a resource, so a duplicate or older (reordered/replayed) event never moves it.
CREATE TABLE routing.resource_invalidations (
 resource_id uuid PRIMARY KEY,
 epoch bigint NOT NULL CHECK(epoch>0),
 revision bigint NOT NULL CHECK(revision>=0),
 event_id uuid NOT NULL REFERENCES routing.permission_events(id),
 applied_at timestamptz NOT NULL
);
CREATE FUNCTION routing.enqueue_permission_event() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
 BEGIN
  INSERT INTO routing.mutation_outbox(event_id,resource_id,actor_hash,operation,revision,epoch,recorded_at)
  VALUES(NEW.id,NEW.resource_id,NEW.actor_hash,NEW.operation,NEW.revision,NEW.epoch,NEW.recorded_at);
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION routing.enqueue_permission_event() FROM PUBLIC;
CREATE TRIGGER permission_event_outbox AFTER INSERT ON routing.permission_events
 FOR EACH ROW EXECUTE FUNCTION routing.enqueue_permission_event();
GRANT SELECT,INSERT ON routing.mutation_receipts TO maps_routing;
GRANT SELECT ON routing.mutation_outbox TO maps_routing;
GRANT UPDATE(attempts,delivered_at,next_attempt_at,dead_lettered_at) ON routing.mutation_outbox TO maps_routing;
GRANT SELECT,INSERT,UPDATE(epoch,revision,event_id,applied_at) ON routing.resource_invalidations TO maps_routing;

ALTER TABLE routing.resource_authorities ADD CONSTRAINT routing_resource_id_kind UNIQUE(id,kind);
-- Immutable operator-configured graph evidence. A service cannot admit/import a
-- graph or mutate the catalog it uses. No active release pointer is changed.
CREATE TABLE routing.road_graph_catalogs (
 graph_release text NOT NULL CHECK(length(graph_release) BETWEEN 1 AND 128),
 profile_release text NOT NULL CHECK(length(profile_release) BETWEEN 1 AND 128),
 catalog_sha256 text NOT NULL CHECK(catalog_sha256 ~ '^[0-9a-f]{64}$'),
 canonical_document bytea NOT NULL CHECK(octet_length(canonical_document)<=1048576),
 lock_marker boolean NOT NULL DEFAULT false,
 PRIMARY KEY(graph_release,profile_release),
 UNIQUE(graph_release,profile_release,catalog_sha256),
 CHECK(encode(sha256(canonical_document),'hex')=catalog_sha256)
);
CREATE TABLE routing.road_assets (
 id uuid PRIMARY KEY,
 kind text NOT NULL DEFAULT 'road' CHECK(kind='road'),
 label text NOT NULL CHECK(octet_length(label) BETWEEN 1 AND 256),
 FOREIGN KEY(id,kind) REFERENCES routing.resource_authorities(id,kind)
);
CREATE TABLE routing.road_sections (
 id uuid PRIMARY KEY,
 kind text NOT NULL DEFAULT 'road_section' CHECK(kind='road_section'),
 road_id uuid NOT NULL REFERENCES routing.road_assets(id),
 current_revision bigint NOT NULL DEFAULT 1 CHECK(current_revision>0),
 UNIQUE(id,road_id),
 FOREIGN KEY(id,kind) REFERENCES routing.resource_authorities(id,kind)
);
CREATE TABLE routing.road_section_revisions (
 section_id uuid NOT NULL,
 revision bigint NOT NULL CHECK(revision>0),
 road_id uuid NOT NULL,
 graph_release text NOT NULL,
 profile_release text NOT NULL,
 catalog_sha256 text NOT NULL,
 binding_state text NOT NULL CHECK(binding_state IN ('matched','review_required')),
 document jsonb NOT NULL,
 canonical_document bytea NOT NULL CHECK(octet_length(canonical_document)<=65536),
 document_sha256 text NOT NULL CHECK(document_sha256 ~ '^[0-9a-f]{64}$'),
 author_issuer text NOT NULL,
 author_subject text NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(section_id,revision),
 FOREIGN KEY(section_id,road_id) REFERENCES routing.road_sections(id,road_id),
 FOREIGN KEY(graph_release,profile_release,catalog_sha256) REFERENCES routing.road_graph_catalogs(graph_release,profile_release,catalog_sha256),
 FOREIGN KEY(author_issuer,author_subject) REFERENCES routing.actor_authorities(issuer,subject),
 CHECK(convert_from(canonical_document,'UTF8')::jsonb=document AND encode(sha256(canonical_document),'hex')=document_sha256),
 CHECK(COALESCE(document->>'schema_version'='1' AND document->>'graph_release'=graph_release AND document->>'profile_release'=profile_release AND document->>'catalog_sha256'=catalog_sha256 AND document->>'state'=binding_state AND document->'selection'->>'road_id'=road_id::text,false))
);
-- Needed by composite foreign keys; neither domain role gets DDL privileges.

CREATE FUNCTION routing.guard_road_head() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF EXISTS(SELECT FROM routing.resource_authorities r WHERE r.id=NEW.id AND
   ((r.kind='road' AND EXISTS(SELECT FROM routing.road_assets a WHERE a.id=r.id) AND
     (r.visibility<>'private' OR r.publication<>'draft' OR r.revision<>1)) OR
    (r.kind='road_section' AND EXISTS(SELECT FROM routing.road_sections s WHERE s.id=r.id) AND
     (r.visibility<>'private' OR r.publication<>'draft' OR NOT EXISTS(
      SELECT FROM routing.road_sections s JOIN routing.road_section_revisions v
       ON (v.section_id,v.revision)=(s.id,s.current_revision)
       WHERE s.id=r.id AND r.revision=s.current_revision))))) THEN
   RAISE EXCEPTION 'Incoherent or published road head' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION routing.guard_road_head() FROM PUBLIC;
CREATE CONSTRAINT TRIGGER road_head_consistent AFTER INSERT OR UPDATE ON routing.road_sections
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION routing.guard_road_head();
CREATE CONSTRAINT TRIGGER road_asset_head_consistent AFTER INSERT OR UPDATE ON routing.road_assets
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION routing.guard_road_head();
CREATE CONSTRAINT TRIGGER road_authority_head_consistent AFTER INSERT OR UPDATE ON routing.resource_authorities
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION routing.guard_road_head();
GRANT SELECT ON routing.road_graph_catalogs TO maps_routing;
GRANT UPDATE(lock_marker) ON routing.road_graph_catalogs TO maps_routing;
GRANT SELECT,INSERT ON routing.road_assets,routing.road_sections,routing.road_section_revisions TO maps_routing;
GRANT UPDATE(current_revision) ON routing.road_sections TO maps_routing;
-- No UPDATE/DELETE of immutable revisions/catalog/road identities and no private
-- cross-domain, Martin, ingestion or PUBLIC grants. Product HTTP is unmounted.

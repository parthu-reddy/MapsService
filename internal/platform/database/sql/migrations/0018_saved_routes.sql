-- Private, routing-owned saved selections. Path and annotation revisions are
-- append-only; archive retains identity/history and never cascades road facts.
CREATE TABLE routing.saved_routes (
 id uuid PRIMARY KEY,
 kind text NOT NULL DEFAULT 'saved_route' CHECK(kind='saved_route'),
 current_revision bigint NOT NULL DEFAULT 1 CHECK(current_revision>0),
 FOREIGN KEY(id,kind) REFERENCES routing.resource_authorities(id,kind)
);
CREATE TABLE routing.path_revisions (
 route_id uuid NOT NULL REFERENCES routing.saved_routes(id),
 revision bigint NOT NULL CHECK(revision>0),
 canonical_document bytea NOT NULL CHECK(octet_length(canonical_document)<=524288),
 document_sha256 text NOT NULL CHECK(document_sha256 ~ '^[0-9a-f]{64}$'),
 graph_release text NOT NULL,
 profile_release text NOT NULL,
 author_issuer text NOT NULL,
 author_subject text NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(route_id,revision),
 FOREIGN KEY(author_issuer,author_subject) REFERENCES routing.actor_authorities(issuer,subject),
 CHECK(encode(sha256(canonical_document),'hex')=document_sha256),
 CHECK(COALESCE(convert_from(canonical_document,'UTF8')::jsonb->>'schema_version'='1' AND
  convert_from(canonical_document,'UTF8')::jsonb->'direction'->>'graph_release'=graph_release AND
  convert_from(canonical_document,'UTF8')::jsonb->'direction'->>'profile_release'=profile_release,false))
);
CREATE TABLE routing.saved_route_revisions (
 route_id uuid NOT NULL REFERENCES routing.saved_routes(id),
 revision bigint NOT NULL CHECK(revision>0),
 name text NOT NULL CHECK(octet_length(name) BETWEEN 1 AND 256),
 state text NOT NULL CHECK(state IN ('active','archived')),
 path_revision bigint NOT NULL CHECK(path_revision>0 AND path_revision<=revision),
 author_issuer text NOT NULL,
 author_subject text NOT NULL,
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(route_id,revision),
 FOREIGN KEY(route_id,path_revision) REFERENCES routing.path_revisions(route_id,revision),
 FOREIGN KEY(author_issuer,author_subject) REFERENCES routing.actor_authorities(issuer,subject)
);
ALTER TABLE routing.saved_routes ADD FOREIGN KEY(id,current_revision)
 REFERENCES routing.saved_route_revisions(route_id,revision) DEFERRABLE INITIALLY DEFERRED;
CREATE TABLE routing.annotations (
 route_id uuid NOT NULL,
 id uuid NOT NULL,
 revision bigint NOT NULL CHECK(revision>0),
 path_revision bigint NOT NULL,
 route_revision bigint NOT NULL,
 canonical_document bytea NOT NULL CHECK(octet_length(canonical_document)<=131072),
 document_sha256 text NOT NULL CHECK(document_sha256 ~ '^[0-9a-f]{64}$'),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(route_id,id,revision),
 FOREIGN KEY(route_id,path_revision) REFERENCES routing.path_revisions(route_id,revision),
 FOREIGN KEY(route_id,route_revision) REFERENCES routing.saved_route_revisions(route_id,revision) DEFERRABLE INITIALLY DEFERRED,
 CHECK(encode(sha256(canonical_document),'hex')=document_sha256),
 CHECK(COALESCE(convert_from(canonical_document,'UTF8')::jsonb->>'id'=id::text AND
  (convert_from(canonical_document,'UTF8')::jsonb->>'revision')::bigint=revision AND
  (convert_from(canonical_document,'UTF8')::jsonb->>'path_revision')::bigint=path_revision AND
  convert_from(canonical_document,'UTF8')::jsonb->'record'->>'subject_kind'='saved_route' AND
  convert_from(canonical_document,'UTF8')::jsonb->'record'->>'subject_id'=route_id::text AND
  convert_from(canonical_document,'UTF8')::jsonb->'record'->>'subject_revision'=path_revision::text,false))
);
CREATE INDEX saved_annotation_history ON routing.annotations(route_id,path_revision,route_revision,id,revision DESC);
CREATE FUNCTION routing.guard_saved_head() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF EXISTS(SELECT FROM routing.resource_authorities r JOIN routing.saved_routes s ON s.id=r.id
   WHERE r.id=NEW.id AND (r.kind<>'saved_route' OR r.visibility<>'private' OR r.publication<>'draft'
    OR r.revision<>s.current_revision)) THEN
   RAISE EXCEPTION 'Incoherent or published saved route' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION routing.guard_saved_head() FROM PUBLIC;
CREATE CONSTRAINT TRIGGER saved_head_consistent AFTER INSERT OR UPDATE ON routing.saved_routes
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION routing.guard_saved_head();
CREATE CONSTRAINT TRIGGER saved_authority_consistent AFTER INSERT OR UPDATE ON routing.resource_authorities
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION routing.guard_saved_head();
GRANT SELECT,INSERT ON routing.saved_routes,routing.saved_route_revisions,routing.path_revisions,routing.annotations TO maps_routing;
GRANT UPDATE(current_revision) ON routing.saved_routes TO maps_routing;
-- No other domain or PUBLIC receives private data; no revision UPDATE/DELETE,
-- graph catalog mutation, active release pointer or HTTP mounting is introduced.

-- Public native calculation staging, never private authority. Only the native
-- publisher may write it; the private edge can resolve exact random references.
CREATE TABLE routing.direction_selections (
 token_sha256 text PRIMARY KEY CHECK(token_sha256 ~ '^[0-9a-f]{64}$'),
 canonical_paths bytea NOT NULL CHECK(octet_length(canonical_paths) BETWEEN 2 AND 1572868),
 paths_sha256 text NOT NULL CHECK(paths_sha256 ~ '^[0-9a-f]{64}$'),
 created_at timestamptz NOT NULL DEFAULT statement_timestamp(),
 expires_at timestamptz NOT NULL DEFAULT (statement_timestamp()+interval '30 minutes'),
 CHECK(encode(sha256(canonical_paths),'hex')=paths_sha256),
 CHECK(expires_at>created_at AND expires_at<=created_at+interval '30 minutes')
);
CREATE INDEX direction_selection_expiry ON routing.direction_selections(expires_at,token_sha256);
GRANT SELECT,INSERT,DELETE ON routing.direction_selections TO maps_route_results;
GRANT SELECT ON routing.direction_selections TO maps_routing;

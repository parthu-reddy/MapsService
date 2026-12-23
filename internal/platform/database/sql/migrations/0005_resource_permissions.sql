-- Spatial-domain authority ledger. No existing content is made public, and
-- signing in never approves an actor. Saving a first private place adds the
-- account as an unapproved viewer.
CREATE TABLE spatial.actor_authorities (
  issuer text NOT NULL CHECK (length(issuer) BETWEEN 1 AND 2048),
  subject text NOT NULL CHECK (length(subject) BETWEEN 1 AND 256),
  role text NOT NULL DEFAULT 'viewer' CHECK (role IN ('viewer','unapproved','editor','publisher','operator')),
  approved boolean NOT NULL DEFAULT false,
  active boolean NOT NULL DEFAULT true,
  epoch bigint NOT NULL DEFAULT 1 CHECK (epoch > 0),
  PRIMARY KEY (issuer,subject)
);
CREATE TABLE spatial.resource_authorities (
  id uuid PRIMARY KEY,
  kind text NOT NULL CHECK (kind IN ('area','metadata','saved_route','place')),
  owner_issuer text NOT NULL,
  owner_subject text NOT NULL,
  visibility text NOT NULL DEFAULT 'private' CHECK (visibility IN ('private','public')),
  publication text NOT NULL DEFAULT 'draft' CHECK (publication IN ('draft','published')),
  revision bigint NOT NULL DEFAULT 1 CHECK (revision > 0),
  epoch bigint NOT NULL DEFAULT 1 CHECK (epoch > 0),
  FOREIGN KEY (owner_issuer,owner_subject) REFERENCES spatial.actor_authorities(issuer,subject),
  CHECK ((visibility='public')=(publication='published'))
);
CREATE TABLE spatial.resource_grants (
  resource_id uuid NOT NULL REFERENCES spatial.resource_authorities(id),
  issuer text NOT NULL,
  subject text NOT NULL,
  permissions text[] NOT NULL CHECK (
    cardinality(permissions) BETWEEN 1 AND 4 AND
    permissions <@ ARRAY['read','edit','export','publish']::text[]),
  PRIMARY KEY (resource_id,issuer,subject),
  FOREIGN KEY (issuer,subject) REFERENCES spatial.actor_authorities(issuer,subject)
);
CREATE TABLE spatial.permission_events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  resource_id uuid NOT NULL REFERENCES spatial.resource_authorities(id),
  actor_hash text NOT NULL CHECK (actor_hash ~ '^[0-9a-f]{64}$'),
  operation text NOT NULL CHECK (operation IN ('create','edit','grant','revoke','publish','withdraw')),
  revision bigint NOT NULL,
  epoch bigint NOT NULL,
  recorded_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
-- The service can add an account with the defaults (an unapproved viewer), but
-- cannot choose a role, approve, block or unblock one. Operator management
-- remains a separate trusted path.
GRANT SELECT, INSERT(issuer,subject) ON spatial.actor_authorities TO maps_spatial;
-- Row locks require UPDATE privilege; one inert column is sufficient. The
-- service cannot change role, approval, active state or the authority epoch.
ALTER TABLE spatial.actor_authorities ADD COLUMN lock_marker boolean NOT NULL DEFAULT false;
GRANT UPDATE(lock_marker) ON spatial.actor_authorities TO maps_spatial;
GRANT SELECT, INSERT, UPDATE ON spatial.resource_authorities TO maps_spatial;
GRANT SELECT, INSERT, UPDATE, DELETE ON spatial.resource_grants TO maps_spatial;
GRANT SELECT, INSERT ON spatial.permission_events TO maps_spatial;
-- No private reads for Martin, ingestion, routing or PUBLIC. Routing will use
-- its own domain adapter and capability grant in the owning integration work.

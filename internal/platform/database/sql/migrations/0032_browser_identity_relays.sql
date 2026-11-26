-- Opaque browser relay state only. Human authority remains Java's current
-- account/person-session authority; Maps grants remain in their existing ledger.
-- The edge alone holds the external AES-GCM key; a DB snapshot contains no bearer.
CREATE TABLE platform.browser_identity_relays (
 lookup_hash text PRIMARY KEY CHECK (lookup_hash ~ '^[0-9a-f]{64}$'),
 generation text NOT NULL CHECK (length(generation)=43),
 sealed bytea NOT NULL CHECK (octet_length(sealed) BETWEEN 16 AND 16384),
 pending_logout boolean NOT NULL DEFAULT false,
 upstream_revoked boolean NOT NULL DEFAULT false CHECK(NOT upstream_revoked OR pending_logout),
 quarantine_cause text CHECK(quarantine_cause IN ('invalid_envelope','invalid_pending_state')),
 lease_until timestamptz NOT NULL DEFAULT '-infinity',
 retain_until timestamptz NOT NULL
);
CREATE INDEX browser_identity_relays_retention ON platform.browser_identity_relays(retain_until);
CREATE INDEX browser_identity_relays_pending ON platform.browser_identity_relays(retain_until) WHERE pending_logout AND quarantine_cause IS NULL;
REVOKE ALL ON platform.browser_identity_relays FROM PUBLIC;
GRANT SELECT,INSERT,UPDATE,DELETE ON platform.browser_identity_relays TO maps_relay;
CREATE TABLE platform.browser_identity_admission (
 actor_hash text NOT NULL CHECK(actor_hash ~ '^[0-9a-f]{64}$'),
 operation text NOT NULL CHECK(operation IN ('status','read','write','export','job','activity','refresh')),
 window_start timestamptz NOT NULL,
 used integer NOT NULL CHECK(used>0),
 PRIMARY KEY(actor_hash,operation)
);
CREATE INDEX browser_identity_admission_retention ON platform.browser_identity_admission(window_start);
REVOKE ALL ON platform.browser_identity_admission FROM PUBLIC;
GRANT SELECT,INSERT,UPDATE,DELETE ON platform.browser_identity_admission TO maps_relay;
-- Heavy-operation (route/matrix/trace/isochrone/optimise/elevation/export)
-- budgets shared by every edge replica. bucket_hash is SHA-256 of a bucket name
-- that itself carries only hashed client/actor keys; no raw value is stored.
CREATE TABLE platform.heavy_operation_admission (
 bucket_hash text PRIMARY KEY CHECK(bucket_hash ~ '^[0-9a-f]{64}$'),
 window_start timestamptz NOT NULL,
 used integer NOT NULL CHECK(used>0)
);
CREATE INDEX heavy_operation_admission_retention ON platform.heavy_operation_admission(window_start);
REVOKE ALL ON platform.heavy_operation_admission FROM PUBLIC;
GRANT SELECT,INSERT,UPDATE,DELETE ON platform.heavy_operation_admission TO maps_relay;
-- No data, plaintext credential, actor approval or grant is inserted by migration.

GRANT USAGE ON SCHEMA platform TO maps_relay;
GRANT SELECT ON platform.application_schema TO maps_relay;

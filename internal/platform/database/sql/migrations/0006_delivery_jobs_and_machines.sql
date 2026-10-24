-- Opaque operator-provisioned machine credentials cannot become user grants.
CREATE TABLE spatial.machine_clients (
 id uuid PRIMARY KEY,
 active boolean NOT NULL DEFAULT true,
 requests_per_minute integer NOT NULL CHECK(requests_per_minute BETWEEN 1 AND 600),
 window_start timestamptz NOT NULL DEFAULT clock_timestamp(),
 used integer NOT NULL DEFAULT 0 CHECK(used>=0)
);
CREATE TABLE spatial.machine_credentials (
 token_sha256 text PRIMARY KEY CHECK(token_sha256 ~ '^[0-9a-f]{64}$'),
 client_id uuid NOT NULL REFERENCES spatial.machine_clients(id),
 scope text NOT NULL CHECK(scope='jobs:execute'),
 expires_at timestamptz NOT NULL,
 revoked boolean NOT NULL DEFAULT false,
 lock_marker boolean NOT NULL DEFAULT false
);
CREATE TABLE spatial.delivery_jobs (
 id uuid PRIMARY KEY,
 resource_id uuid NOT NULL REFERENCES spatial.resource_authorities(id),
 issuer text NOT NULL,
 subject text NOT NULL,
 mfa boolean NOT NULL,
 expires_at timestamptz NOT NULL,
 state text NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','complete')),
 result bytea,
 result_type text,
 result_epoch bigint,
 FOREIGN KEY(issuer,subject) REFERENCES spatial.actor_authorities(issuer,subject),
 CHECK(octet_length(result)<=1048576),
 CHECK((state='complete')=(result IS NOT NULL))
);
GRANT SELECT ON spatial.machine_clients,spatial.machine_credentials TO maps_spatial;
GRANT UPDATE(window_start,used) ON spatial.machine_clients TO maps_spatial;
GRANT UPDATE(lock_marker) ON spatial.machine_credentials TO maps_spatial;
GRANT SELECT,INSERT,UPDATE ON spatial.delivery_jobs TO maps_spatial;
-- No grants to Martin, routing, ingestion or PUBLIC. No token provisioning API.

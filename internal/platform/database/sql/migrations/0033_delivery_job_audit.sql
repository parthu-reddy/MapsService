-- Append-only lifecycle receipts. No artifact, session or credential material.
CREATE TABLE spatial.delivery_job_audit (
 job_id uuid NOT NULL,
 actor_hash text NOT NULL CHECK(actor_hash ~ '^[0-9a-f]{64}$'),
 revision bigint NOT NULL CHECK(revision>0),
 epoch bigint NOT NULL CHECK(epoch>0),
 event text NOT NULL CHECK(event IN ('queued','completed')),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(job_id,event,epoch)
);
REVOKE ALL ON spatial.delivery_job_audit FROM PUBLIC;
GRANT INSERT ON spatial.delivery_job_audit TO maps_spatial;

-- Operator-admitted immutable artifacts; spatial may read but never admit or
-- rewrite bytes. This bounded domain store does not serve national artifacts.
CREATE TABLE platform.release_artifacts (
 sha256 text PRIMARY KEY CHECK(sha256 ~ '^[0-9a-f]{64}$'),
 document bytea NOT NULL CHECK(octet_length(document)<=32768 AND sha256=encode(sha256(document),'hex')),
 payload bytea NOT NULL CHECK(octet_length(payload) BETWEEN 1 AND 1048576),
 payload_sha256 text NOT NULL CHECK(payload_sha256=encode(sha256(payload),'hex')),
 eligible boolean NOT NULL DEFAULT false,
 synthetic boolean NOT NULL,
 lock_guard boolean NOT NULL DEFAULT true CHECK(lock_guard),
 evidence_sha256 text NOT NULL CHECK(evidence_sha256 ~ '^[0-9a-f]{64}$')
);
CREATE TABLE platform.release_sets (
 sha256 text PRIMARY KEY CHECK(sha256 ~ '^[0-9a-f]{64}$'),
 document bytea NOT NULL CHECK(octet_length(document)<=32768 AND sha256=encode(sha256(document),'hex')),
 owner_issuer text NOT NULL,
 owner_subject text NOT NULL,
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0),
 state text NOT NULL DEFAULT 'candidate' CHECK(state IN ('candidate','admitted','rejected')),
 review_evidence text CHECK(review_evidence ~ '^[0-9a-f]{64}$'),
 FOREIGN KEY(owner_issuer,owner_subject) REFERENCES spatial.actor_authorities(issuer,subject),
 CHECK(state<>'admitted' OR review_evidence IS NOT NULL)
);
CREATE TABLE platform.release_active (
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
 release_sha256 text REFERENCES platform.release_sets(sha256),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0)
);
INSERT INTO platform.release_active(singleton) VALUES(true);
CREATE TABLE platform.release_events (
 id text PRIMARY KEY CHECK(id ~ '^[0-9a-f]{64}$'),
 actor_issuer text NOT NULL,
 actor_subject text NOT NULL,
 key_sha256 text NOT NULL CHECK(key_sha256 ~ '^[0-9a-f]{64}$'),
 request_sha256 text NOT NULL CHECK(request_sha256 ~ '^[0-9a-f]{64}$'),
 operation text NOT NULL CHECK(operation IN ('prepare','admit','reject','publish','revert')),
 release_sha256 text NOT NULL REFERENCES platform.release_sets(sha256),
 receipt bytea NOT NULL CHECK(octet_length(receipt)<=4096),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(actor_issuer,actor_subject,key_sha256),
 FOREIGN KEY(actor_issuer,actor_subject) REFERENCES spatial.actor_authorities(issuer,subject)
);
CREATE TABLE platform.release_outbox (
 event_id text PRIMARY KEY REFERENCES platform.release_events(id),
 delivered_at timestamptz
);
GRANT SELECT ON platform.release_artifacts,platform.release_sets,platform.release_active,platform.release_events,platform.release_outbox TO maps_spatial;
GRANT INSERT ON platform.release_sets,platform.release_events,platform.release_outbox TO maps_spatial;
GRANT UPDATE(state,revision,review_evidence) ON platform.release_sets TO maps_spatial;
GRANT UPDATE(release_sha256,revision) ON platform.release_active TO maps_spatial;
GRANT UPDATE(delivered_at) ON platform.release_outbox TO maps_spatial;

-- PostgreSQL row locks require an UPDATE privilege. This constant guard permits
-- locking without granting changes to artifact bytes, identity or admission.
GRANT UPDATE(lock_guard) ON platform.release_artifacts TO maps_spatial;

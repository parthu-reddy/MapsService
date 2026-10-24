-- Logical platform catalogue; maps_spatial hosts the unmounted adapter. Martin,
-- routing and ingestion cannot enumerate candidates or switch release pointers.
GRANT USAGE ON SCHEMA platform TO maps_spatial;
CREATE TABLE platform.layer_catalogue (
 id uuid PRIMARY KEY,
 owner_issuer text NOT NULL,
 owner_subject text NOT NULL,
 document bytea NOT NULL CHECK(octet_length(document)<=32768),
 bundle_sha256 text NOT NULL CHECK(bundle_sha256=encode(sha256(document),'hex')),
 state text NOT NULL DEFAULT 'candidate' CHECK(state IN ('candidate','admitted','rejected')),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0),
 review_document jsonb,
 review_evidence text CHECK(review_evidence ~ '^[0-9a-f]{64}$'),
 health text NOT NULL DEFAULT 'unknown' CHECK(health IN ('unknown','healthy','degraded','unavailable')),
 FOREIGN KEY(owner_issuer,owner_subject) REFERENCES spatial.actor_authorities(issuer,subject),
 CHECK(state<>'admitted' OR COALESCE(review_document @> '{"rights":true,"qa":true,"public_fields":true,"compatible_assets":true,"health":"healthy"}'::jsonb AND review_evidence=review_document->>'evidence_sha256' AND health='healthy',false))
);
CREATE TABLE platform.catalogue_active (
 singleton boolean PRIMARY KEY DEFAULT true CHECK(singleton),
 candidate_id uuid REFERENCES platform.layer_catalogue(id),
 revision bigint NOT NULL DEFAULT 1 CHECK(revision>0)
);
INSERT INTO platform.catalogue_active(singleton) VALUES(true);
CREATE TABLE platform.catalogue_jobs (
 id uuid PRIMARY KEY,
 candidate_id uuid NOT NULL REFERENCES platform.layer_catalogue(id),
 owner_issuer text NOT NULL,
 owner_subject text NOT NULL,
 identity_expires timestamptz NOT NULL,
 kind text NOT NULL CHECK(kind IN ('build','rebinding')),
 state text NOT NULL DEFAULT 'queued' CHECK(state IN ('queued','running','cancelled','complete')),
 generation integer NOT NULL DEFAULT 1 CHECK(generation BETWEEN 1 AND 8),
 progress integer NOT NULL DEFAULT 0 CHECK(progress BETWEEN 0 AND 100),
 result_sha256 text CHECK(result_sha256 ~ '^[0-9a-f]{64}$'),
 FOREIGN KEY(owner_issuer,owner_subject) REFERENCES spatial.actor_authorities(issuer,subject),
 CHECK((state='complete')=(result_sha256 IS NOT NULL)),
 CHECK(state<>'complete' OR progress=100)
);
CREATE UNIQUE INDEX catalogue_one_pending_job ON platform.catalogue_jobs(candidate_id) WHERE state<>'complete';
CREATE TABLE platform.catalogue_reviews (
 job_id uuid NOT NULL REFERENCES platform.catalogue_jobs(id),
 review_id uuid NOT NULL,
 proof_sha256 text NOT NULL CHECK(proof_sha256 ~ '^[0-9a-f]{64}$'),
 state text NOT NULL DEFAULT 'review_required' CHECK(state IN ('review_required','reviewed')),
 decision_sha256 text CHECK(decision_sha256 ~ '^[0-9a-f]{64}$'),
 PRIMARY KEY(job_id,review_id),
 CHECK((state='reviewed')=(decision_sha256 IS NOT NULL))
);
CREATE TABLE platform.catalogue_events (
 id uuid PRIMARY KEY,
 actor_issuer text NOT NULL,
 actor_subject text NOT NULL,
 key_sha256 text NOT NULL,
 request_sha256 text NOT NULL,
 operation text NOT NULL,
 candidate_id uuid NOT NULL REFERENCES platform.layer_catalogue(id),
 bundle_sha256 text NOT NULL,
 receipt bytea NOT NULL CHECK(octet_length(receipt)<=4096),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(actor_issuer,actor_subject,key_sha256),
 FOREIGN KEY(actor_issuer,actor_subject) REFERENCES spatial.actor_authorities(issuer,subject),
 CHECK(key_sha256 ~ '^[0-9a-f]{64}$' AND request_sha256 ~ '^[0-9a-f]{64}$' AND bundle_sha256 ~ '^[0-9a-f]{64}$')
);
CREATE TABLE platform.catalogue_outbox (
 event_id uuid PRIMARY KEY REFERENCES platform.catalogue_events(id),
 delivered_at timestamptz
);
-- Candidates and exact payloads are append-only. Only reviewed state changes;
-- no operation can silently replace the bytes behind an admitted hash.
GRANT SELECT,INSERT ON platform.layer_catalogue,platform.catalogue_jobs,platform.catalogue_reviews,platform.catalogue_events,platform.catalogue_outbox TO maps_spatial;
GRANT SELECT ON platform.catalogue_active TO maps_spatial;
GRANT UPDATE(state,revision,review_evidence,health,review_document) ON platform.layer_catalogue TO maps_spatial;
GRANT UPDATE(candidate_id,revision) ON platform.catalogue_active TO maps_spatial;
GRANT UPDATE(state,generation,progress,result_sha256) ON platform.catalogue_jobs TO maps_spatial;
GRANT UPDATE(state,decision_sha256) ON platform.catalogue_reviews TO maps_spatial;
GRANT UPDATE(delivered_at) ON platform.catalogue_outbox TO maps_spatial;

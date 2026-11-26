-- Append-only redacted audit is permission_events. A trigger guarantees its
-- outbox identity is committed atomically, including legacy mutation callers.
CREATE TABLE spatial.mutation_receipts (
 actor_hash text NOT NULL CHECK(actor_hash ~ '^[0-9a-f]{64}$'),
 key_hash text NOT NULL CHECK(key_hash ~ '^[0-9a-f]{64}$'),
 request_hash text NOT NULL CHECK(request_hash ~ '^[0-9a-f]{64}$'),
 event_id uuid NOT NULL UNIQUE REFERENCES spatial.permission_events(id),
 PRIMARY KEY(actor_hash,key_hash)
);
CREATE TABLE spatial.mutation_outbox (
 event_id uuid PRIMARY KEY REFERENCES spatial.permission_events(id),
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
CREATE INDEX mutation_outbox_pending ON spatial.mutation_outbox(next_attempt_at,recorded_at,event_id) WHERE delivered_at IS NULL AND dead_lettered_at IS NULL;
-- The delivered invalidation watermark: the newest authorisation epoch whose
-- event has been applied for each resource. Epoch increases on every mutation of
-- a resource, so a duplicate or older (reordered/replayed) event never moves it.
CREATE TABLE spatial.resource_invalidations (
 resource_id uuid PRIMARY KEY,
 epoch bigint NOT NULL CHECK(epoch>0),
 revision bigint NOT NULL CHECK(revision>=0),
 event_id uuid NOT NULL REFERENCES spatial.permission_events(id),
 applied_at timestamptz NOT NULL
);
CREATE FUNCTION spatial.enqueue_permission_event() RETURNS trigger
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
 BEGIN
  INSERT INTO spatial.mutation_outbox(event_id,resource_id,actor_hash,operation,revision,epoch,recorded_at)
  VALUES(NEW.id,NEW.resource_id,NEW.actor_hash,NEW.operation,NEW.revision,NEW.epoch,NEW.recorded_at);
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION spatial.enqueue_permission_event() FROM PUBLIC;
CREATE TRIGGER permission_event_outbox AFTER INSERT ON spatial.permission_events
 FOR EACH ROW EXECUTE FUNCTION spatial.enqueue_permission_event();
GRANT SELECT,INSERT ON spatial.mutation_receipts TO maps_spatial;
GRANT SELECT ON spatial.mutation_outbox TO maps_spatial;
GRANT UPDATE(attempts,delivered_at,next_attempt_at,dead_lettered_at) ON spatial.mutation_outbox TO maps_spatial;
GRANT SELECT,INSERT,UPDATE(epoch,revision,event_id,applied_at) ON spatial.resource_invalidations TO maps_spatial;
-- No payload, keys, credentials or domain values are copied. Historical events
-- are not republished. Receipt expiry/archival needs an operator policy; keys
-- are not silently forgotten and replayed as new mutations.

-- Integration-only additive rehearsal on the actual area schema. Never installed.
SET LOCAL lock_timeout='250ms';
SET LOCAL statement_timeout='1s';
ALTER TABLE spatial.area_records ADD COLUMN current_revision_v2 bigint;
CREATE INDEX active_backfill_revision_v2 ON spatial.area_records(current_revision_v2);
CREATE FUNCTION spatial.active_backfill_revision() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  NEW.current_revision_v2 := NEW.current_revision;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION spatial.active_backfill_revision() FROM PUBLIC;
CREATE TRIGGER active_backfill_revision BEFORE INSERT OR UPDATE OF current_revision
 ON spatial.area_records FOR EACH ROW EXECUTE FUNCTION spatial.active_backfill_revision();
CREATE TABLE platform.active_backfill_checkpoint (
 singleton boolean PRIMARY KEY CHECK(singleton),
 last_id uuid NOT NULL,
 batches integer NOT NULL DEFAULT 0 CHECK(batches>=0),
 rows_done integer NOT NULL DEFAULT 0 CHECK(rows_done>=0)
);
INSERT INTO platform.active_backfill_checkpoint(singleton,last_id)
 VALUES(true,'00000000-0000-0000-0000-000000000000');

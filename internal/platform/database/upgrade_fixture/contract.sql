SET LOCAL lock_timeout='250ms';
DO $$ BEGIN
 IF NOT pg_try_advisory_xact_lock(556681678923) THEN RAISE EXCEPTION 'old fixture consumer remains' USING ERRCODE='55000'; END IF;
 IF EXISTS(SELECT FROM spatial.upgrade_content WHERE display IS NULL) THEN RAISE EXCEPTION 'backfill incomplete' USING ERRCODE='55000'; END IF;
END $$;
UPDATE spatial.upgrade_policy SET minimum_app=2;
DROP TRIGGER upgrade_dual_write ON spatial.upgrade_content;
DROP FUNCTION spatial.upgrade_dual_write();
ALTER TABLE spatial.upgrade_content ALTER COLUMN display SET NOT NULL;
ALTER TABLE spatial.upgrade_content DROP COLUMN label;

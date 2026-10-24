SET LOCAL lock_timeout='250ms';
ALTER TABLE spatial.upgrade_content ADD COLUMN display text;
CREATE FUNCTION spatial.upgrade_dual_write() RETURNS trigger LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN NEW.display:=NEW.label; RETURN NEW; END $$;
REVOKE ALL ON FUNCTION spatial.upgrade_dual_write() FROM PUBLIC;
CREATE TRIGGER upgrade_dual_write BEFORE INSERT OR UPDATE ON spatial.upgrade_content FOR EACH ROW EXECUTE FUNCTION spatial.upgrade_dual_write();

-- Permanent retirement precedes physical native-cache effects. This journal
-- contains release identities only; existing registry/user bytes stay immutable.
CREATE TABLE platform.release_native_retirements (
 release_sha256 text PRIMARY KEY REFERENCES platform.release_sets(sha256),
 graph_release text NOT NULL CHECK(graph_release ~ '^sha256:[0-9a-f]{64}$'),
 profile_release text NOT NULL CHECK(profile_release ~ '^sha256:[0-9a-f]{64}$'),
 ownership_sha256 text NOT NULL CHECK(ownership_sha256 ~ '^[0-9a-f]{64}$'),
 policy_sha256 text NOT NULL CHECK(policy_sha256 ~ '^[0-9a-f]{64}$'),
 retired_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE INDEX release_native_retirements_graph ON platform.release_native_retirements(graph_release);
GRANT SELECT ON platform.release_native_retirements TO maps_spatial;
-- No domain role may insert, revoke or rewrite retirement. Operator collection
-- checks current publication/policy/all references in the same transaction.
CREATE FUNCTION platform.preserve_native_retirement() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog AS $$
BEGIN
 RAISE EXCEPTION 'native retirement is immutable' USING ERRCODE='55000';
END $$;
CREATE TRIGGER preserve_native_retirement BEFORE UPDATE OR DELETE ON platform.release_native_retirements
FOR EACH ROW EXECUTE FUNCTION platform.preserve_native_retirement();

-- Saved-reference inserts cannot resurrect a physically retired graph after
-- the collector commits its SHARE table fences. Existing history is never edited.
CREATE FUNCTION platform.refuse_retired_native_graph() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 IF EXISTS (SELECT 1 FROM platform.release_native_retirements WHERE graph_release=NEW.graph_release) THEN
  RAISE EXCEPTION 'native graph is retired' USING ERRCODE='55000';
 END IF;
 RETURN NEW;
END $$;
CREATE TRIGGER refuse_retired_catalog_graph BEFORE INSERT ON routing.road_graph_catalogs
FOR EACH ROW EXECUTE FUNCTION platform.refuse_retired_native_graph();
CREATE TRIGGER refuse_retired_saved_graph BEFORE INSERT ON routing.path_revisions
FOR EACH ROW EXECUTE FUNCTION platform.refuse_retired_native_graph();
CREATE TRIGGER refuse_retired_section_graph BEFORE INSERT ON routing.road_section_revisions
FOR EACH ROW EXECUTE FUNCTION platform.refuse_retired_native_graph();

-- Explicit reviewed publication of a complete immutable area document.
-- Metadata is a separate resource; no field-level ACL or implicit publication.
ALTER TABLE spatial.area_revisions DROP CONSTRAINT area_revisions_operation_check;
ALTER TABLE spatial.area_revisions ADD CHECK(operation IN ('create-draft','create','replace','archive','restore','publish','withdraw'));
CREATE TABLE spatial.area_publication_reviews (
 area_id uuid NOT NULL,
 publication_revision bigint NOT NULL,
 content_revision bigint NOT NULL,
 document_sha256 text NOT NULL CHECK(document_sha256 ~ '^[0-9a-f]{64}$'),
 reviewer_issuer text NOT NULL,
 reviewer_subject text NOT NULL,
 mfa_verified boolean NOT NULL CHECK(mfa_verified),
 reason_code text NOT NULL CHECK(reason_code='explicit_complete_area_publication'),
 recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 PRIMARY KEY(area_id,publication_revision),
 FOREIGN KEY(area_id,publication_revision) REFERENCES spatial.area_revisions(area_id,revision),
 FOREIGN KEY(area_id,content_revision) REFERENCES spatial.area_revisions(area_id,revision),
 FOREIGN KEY(reviewer_issuer,reviewer_subject) REFERENCES spatial.actor_authorities(issuer,subject),
 CHECK(content_revision<publication_revision)
);
CREATE FUNCTION spatial.guard_area_publication_review() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  PERFORM 1 FROM spatial.actor_authorities a
   WHERE (a.issuer,a.subject)=(NEW.reviewer_issuer,NEW.reviewer_subject)
    AND a.active AND a.approved AND a.role='publisher' FOR SHARE;
  IF NOT FOUND THEN
   RAISE EXCEPTION 'Area review requires a current approved publisher' USING ERRCODE='23514';
  END IF;
  PERFORM 1 FROM spatial.area_revisions source
   JOIN spatial.area_revisions published ON published.area_id=source.area_id
   WHERE source.area_id=NEW.area_id AND source.revision=NEW.content_revision
    AND source.operation IN ('create','replace') AND source.geometry_state='validated'
    AND (source.author_issuer,source.author_subject)<>(NEW.reviewer_issuer,NEW.reviewer_subject)
    AND source.document_sha256=NEW.document_sha256
    AND published.revision=NEW.publication_revision AND published.operation='publish'
    AND published.lifecycle='active' AND published.geometry_state='validated'
    AND published.document_sha256=source.document_sha256;
  IF NOT FOUND THEN
   RAISE EXCEPTION 'Area review must bind a distinct author and exact validated document' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION spatial.guard_area_publication_review() FROM PUBLIC;
CREATE TRIGGER guard_area_publication_review BEFORE INSERT ON spatial.area_publication_reviews
 FOR EACH ROW EXECUTE FUNCTION spatial.guard_area_publication_review();
GRANT SELECT,INSERT ON spatial.area_publication_reviews TO maps_spatial;
-- No UPDATE/DELETE, PUBLIC, Martin, routing or ingestion grants.

-- Keep direct/unvalidated publication refusal. Inspect final transaction state
-- so a normal edit/archive can withdraw before commit. Intermediate mutations
-- never expose rows because all public reads authorize through current locks.
DROP TRIGGER guard_unvalidated_area ON spatial.resource_authorities;
CREATE OR REPLACE FUNCTION spatial.guard_unvalidated_area() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 DECLARE published boolean;
 BEGIN
  SELECT r.visibility='public' AND r.publication='published' INTO published
   FROM spatial.resource_authorities r WHERE r.id=NEW.id;
  IF published AND EXISTS(SELECT FROM spatial.area_records WHERE id=NEW.id) AND NOT EXISTS(
   SELECT FROM spatial.area_records a JOIN spatial.resource_authorities r ON r.id=a.id
   JOIN spatial.area_revisions v ON (v.area_id,v.revision)=(a.id,a.current_revision)
   JOIN spatial.area_publication_reviews p ON (p.area_id,p.publication_revision)=(v.area_id,v.revision)
   WHERE a.id=NEW.id AND a.lifecycle='active' AND r.revision=a.current_revision
    AND v.operation='publish' AND v.geometry_state='validated' AND v.lifecycle='active'
    AND p.document_sha256=v.document_sha256) THEN
   RAISE EXCEPTION 'Area publication requires an exact reviewed active snapshot' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;
CREATE CONSTRAINT TRIGGER guard_unvalidated_area AFTER UPDATE ON spatial.resource_authorities
 DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION spatial.guard_unvalidated_area();

-- P10-W03 immutable metadata lifecycle. Existing drafts remain private.
ALTER TABLE spatial.metadata_record_revisions
 ADD COLUMN lifecycle text NOT NULL DEFAULT 'draft' CHECK(lifecycle IN ('draft','published','withdrawn')),
 ADD COLUMN reason text NOT NULL DEFAULT 'Initial private record' CHECK(length(btrim(reason))>0 AND octet_length(reason)<=1024);
CREATE OR REPLACE FUNCTION spatial.guard_metadata_head() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF EXISTS(SELECT FROM spatial.metadata_objects o JOIN spatial.resource_authorities r ON r.id=o.id
   WHERE o.id=NEW.id AND (r.revision<>o.current_revision OR
    (o.object_kind='template' AND (r.visibility<>'private' OR r.publication<>'draft' OR NOT EXISTS(SELECT FROM spatial.metadata_template_revisions v WHERE (v.object_id,v.revision)=(o.id,o.current_revision)))) OR
    (o.object_kind='record' AND NOT EXISTS(SELECT FROM spatial.metadata_record_revisions v WHERE (v.object_id,v.revision)=(o.id,o.current_revision)
     AND CASE WHEN v.lifecycle='published' THEN r.visibility='public' AND r.publication='published' ELSE r.visibility='private' AND r.publication='draft' END)))) THEN
   RAISE EXCEPTION 'Incoherent metadata lifecycle head' USING ERRCODE='23514';
  END IF;
  RETURN NEW;
 END $$;

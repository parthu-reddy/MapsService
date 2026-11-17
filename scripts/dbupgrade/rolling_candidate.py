"""Confined, independently compiled current/expanded/contracted applications.

Only owned copies change. Their actual area-store SQL changes across the schema
window; these are explicit derived builds, never historical shipped releases.
"""
import json
import re
import shutil

EXPAND = """-- Owned additive active-user schema; no down migration.
SET LOCAL lock_timeout='250ms';
ALTER TABLE spatial.area_records ADD COLUMN current_revision_v2 bigint;
CREATE INDEX rolling_revision_v2 ON spatial.area_records(current_revision_v2);
CREATE FUNCTION spatial.rolling_revision() RETURNS trigger
 LANGUAGE plpgsql SET search_path=pg_catalog AS $$
 BEGIN
  IF TG_OP='INSERT' THEN NEW.current_revision_v2:=NEW.current_revision;
  ELSIF NEW.current_revision_v2 IS DISTINCT FROM OLD.current_revision_v2 AND NEW.current_revision IS DISTINCT FROM OLD.current_revision AND NEW.current_revision_v2 IS DISTINCT FROM NEW.current_revision THEN
   RAISE EXCEPTION 'inconsistent revision representations' USING ERRCODE='23514';
  ELSIF NEW.current_revision IS DISTINCT FROM OLD.current_revision THEN NEW.current_revision_v2:=NEW.current_revision;
  ELSIF NEW.current_revision_v2 IS DISTINCT FROM OLD.current_revision_v2 THEN NEW.current_revision:=NEW.current_revision_v2;
  END IF;
  RETURN NEW;
 END $$;
REVOKE ALL ON FUNCTION spatial.rolling_revision() FROM PUBLIC;
CREATE TRIGGER rolling_revision BEFORE INSERT OR UPDATE ON spatial.area_records
 FOR EACH ROW EXECUTE FUNCTION spatial.rolling_revision();
GRANT UPDATE(current_revision_v2) ON spatial.area_records TO maps_spatial;
CREATE TABLE platform.rolling_checkpoint(singleton boolean PRIMARY KEY CHECK(singleton),last_id uuid NOT NULL,batches int NOT NULL DEFAULT 0);
INSERT INTO platform.rolling_checkpoint VALUES(true,'00000000-0000-0000-0000-000000000000',0);
"""


def prepare(root, runtime, evidence, sha):
    version = len(list((root/'internal/platform/database/sql/migrations').glob('*.sql'))) + 1
    if version != 35:
        raise ValueError('rolling_fixture_requires_review_of_current_catalogue')
    expansion_name = f'{version:04d}_rolling_area_expand.sql'
    contract_name = f'{version+1:04d}_rolling_area_contract.sql'
    # Reuse the actual installed immutable-head consistency function, changing
    # only its head-column reference after the old column is contracted.
    source=(root/'internal/platform/database/sql/migrations/0014_area_revisions.sql').read_text()
    guard=source[source.index('CREATE FUNCTION spatial.guard_area_head()'):source.index('REVOKE ALL ON FUNCTION spatial.guard_area_head()')]
    guard=guard.replace('CREATE FUNCTION','CREATE OR REPLACE FUNCTION',1).replace('a.current_revision','a.current_revision_v2')
    publication=(root/'internal/platform/database/sql/migrations/0029_reviewed_area_publication.sql').read_text()
    publication_guard=publication[publication.index('CREATE OR REPLACE FUNCTION spatial.guard_unvalidated_area()'):publication.index('CREATE CONSTRAINT TRIGGER guard_unvalidated_area')]
    guard += publication_guard.replace('a.current_revision','a.current_revision_v2')
    contract="""-- Owned reviewed contract; migration runner fences live consumers first.
SET LOCAL lock_timeout='250ms';
DO $$ BEGIN
 IF EXISTS(SELECT FROM spatial.area_records WHERE current_revision_v2 IS NULL OR current_revision_v2<>current_revision) THEN
  RAISE EXCEPTION 'backfill incomplete' USING ERRCODE='55000';
 END IF;
END $$;
ALTER TABLE spatial.area_records DROP CONSTRAINT area_current_snapshot;
DROP TRIGGER rolling_revision ON spatial.area_records;
DROP FUNCTION spatial.rolling_revision();
""" + guard + """
ALTER TABLE spatial.area_records DROP COLUMN current_revision;
ALTER TABLE spatial.area_records ALTER COLUMN current_revision_v2 SET DEFAULT 1;
ALTER TABLE spatial.area_records ALTER COLUMN current_revision_v2 SET NOT NULL;
ALTER TABLE spatial.area_records ADD CONSTRAINT area_current_snapshot FOREIGN KEY(id,current_revision_v2)
 REFERENCES spatial.area_revisions(area_id,revision) DEFERRABLE INITIALLY DEFERRED;
"""
    trees={}
    for phase in ['baseline','candidate','contract']:
        tree=runtime/(phase+'-source');tree.mkdir()
        for name in ['go.mod','go.sum']:shutil.copyfile(root/name,tree/name)
        for name in ['internal','cmd']:shutil.copytree(root/name,tree/name)
        migration_dir=tree/'internal/platform/database/sql/migrations'
        if phase!='baseline':(migration_dir/expansion_name).write_text(EXPAND)
        if phase=='contract':(migration_dir/contract_name).write_text(contract)
        future=[dict(version=version,name=expansion_name,sha256=__import__('hashlib').sha256(EXPAND.encode()).hexdigest())] if phase=='baseline' else []
        window=dict(version=1,minimum=version-1 if phase=='baseline' else version if phase=='candidate' else version+1,consumer=version-1 if phase=='baseline' else version if phase=='candidate' else version+1,future=future,contracts=[dict(migration=version+1,minimum_consumer=version+1)] if phase=='contract' else [])
        (tree/'internal/platform/database/schema_window.json').write_text(json.dumps(window,indent=2)+'\n')
        changes=[]
        if phase!='baseline':
            protocol=tree/'internal/releasepool/http.go'
            raw=protocol.read_text()
            if raw.count('const MaxPublicContract = 1')!=1:raise ValueError('review_public_contract_admission')
            protocol.write_text(raw.replace('const MaxPublicContract = 1','const MaxPublicContract = 2',1))
            changes.append('internal/releasepool/http.go')
            for path in (tree/'internal/areas').glob('*.go'):
                if path.name.endswith('_test.go'):continue
                original=path.read_text()
                def replace(match):
                    body=match.group()
                    if 'spatial.area_records' not in body:return body
                    if phase=='contract':return re.sub(r'\bcurrent_revision\b','current_revision_v2',body)
                    if body.startswith('`UPDATE '):return body.replace('SET current_revision=','SET current_revision_v2=')
                    body=body.replace('a.current_revision','COALESCE(a.current_revision_v2,a.current_revision)')
                    return body.replace('SELECT current_revision,','SELECT COALESCE(current_revision_v2,current_revision),')
                updated=re.sub(r'`[^`]*`',replace,original)
                if original!=updated:path.write_text(updated);changes.append(str(path.relative_to(tree)))
            if not changes:raise ValueError('real_area_application_sql_unchanged')
        inventory={}
        for path in tree.rglob('*'):
            if not path.is_file():continue
            n=str(path.relative_to(tree));q=evidence/(phase+'-source')/(n+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,q);inventory[n]=sha(path)
            if sha(q)!=inventory[n]:raise ValueError('candidate_snapshot_mismatch')
        trees[phase]=dict(directory=str(tree.relative_to(runtime)),source_sha256=inventory,application_sql_changes=changes,window=window)
    return trees,dict(expansion_version=version,contract_version=version+1,trees=trees,
                      expansion_sql_sha256=__import__('hashlib').sha256(EXPAND.encode()).hexdigest(),contract_sql_sha256=__import__('hashlib').sha256(contract.encode()).hexdigest(),
                      scope=f'Three confined derived current Go applications with explicit {version-1}/{version}/{version+1} schema windows and actual area-store SQL changes. No historical shipped-release, installed migration or Java integration claim.')

#!/usr/bin/env python3
"""Compose P13-W04 proof, preserving exact predecessor bytes and original scope."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
CACHE={}
def sha(p):
 p=p.resolve();st=p.stat();key=(str(p),st.st_size,st.st_mtime_ns)
 if key not in CACHE:CACHE[key]=hashlib.sha256(p.read_bytes()).hexdigest()
 return CACHE[key]
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def success(d):return not d.get('errors') and (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_'))
NOTE='Verified P13-W04 unmounted graph-upgrade engineering: private bounded durable queues pinned to exact source/target release reviews and trusted catalog/profile bridges, owner pagination, generation/delegation fencing, current subject ACL/revision checks, atomic explicit split/merge/quarantine reviews with audit/receipt/outbox, immutable saved-path history and non-migrated typed-control approval, cancellation after revoked inputs, SQL isolation and actual database/process restart. Synthetic release payloads/catalogs/path observations establish bounded domain behavior only. Actual native source/catalog adapters and retirement/replay, rendered product review and identity, distributed workers/catalogue verifier/retention, full original/source/India/operator/device/production acceptance remain open.'
NEXT='Continue P13-W05 / OG07 expand/migrate/contract database upgrade and application rollback tests using exact P13-W01/P03-W04 maps prerequisites. Read owner contracts, common pitfalls and prerequisite observations first. P13-W02 remains source-admission-gated and P13-W06 waits on its full dependencies. Keep identity/session and further language/source/corpus follow-up deferred. Full original/native source/operator/device/production gates remain open. No next package is started.'
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['baseline','native','regressions']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();base=a.baseline.resolve();now=dt.datetime.now(dt.timezone.utc).isoformat();out=ROOT/'evidence/P13/rebinding-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 reports={};inputs={};artifacts={}
 def accept(p):
  p=p.resolve();rel=str(p.relative_to(ROOT))
  if rel in reports:return reports[rel]
  d=json.loads(p.read_text())
  if not success(d):raise ValueError('Unpassed report '+rel)
  reports[rel]=d;artifacts[rel]=sha(p)
  for n,h in d.get('inputs_sha256',{}).items():
   if sha(ROOT/n)!=h:raise ValueError('Input drift '+rel+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Skew '+n)
   inputs[n]=h
  for n,h in d.get('artifacts_sha256',{}).items():
   q=(p.parent/n).resolve();q.relative_to(ROOT)
   if sha(q)!=h:raise ValueError('Artifact drift '+str(q))
   artifacts[str(q.relative_to(ROOT))]=h
  for rel in d.get('reports',{}).values():accept(ROOT/rel)
  return d
 native=accept(a.native);reg=accept(a.regressions)
 if len(native.get('integration_cases_passed',[]))!=16 or not native.get('restart_recovery_passed') or not native.get('preexisting_containers_preserved'):raise ValueError('Incomplete native/restart/preservation inventory')
 required={'database','releases','roads','saved','typed','jobs','metadata','catalogue','permissions','controls','foundation','lifecycle','ci','packaging'}
 if set(reg.get('reports',{}))!=required:raise ValueError('Incomplete regression inventory')
 foundation=reports[reg['reports']['foundation']]
 if foundation.get('stats',{}).get('expected')!=70 or any(foundation['stats'].get(n) for n in ['unexpected','skipped','flaky']):raise ValueError('Incomplete foundation browser inventory')
 runtime=ROOT/native['runtime_directory']
 for n,h in native['binary_sha256'].items():
  if sha(runtime/n)!=h:raise ValueError('Native binary changed')
  artifacts[str((runtime/n).relative_to(ROOT))]=h
 baseline=json.loads((base/'report.json').read_text());old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/resource changed')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=baseline['inputs_sha256'][n]:raise ValueError('Original source changed')
  inputs[n]=sha(ROOT/n)
 prior=json.loads((ROOT/'evidence/P12/P12-W05/manifest.json').read_text())
 web={n:h for n,h in prior['inputs_sha256'].items() if n not in {'Makefile','internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go'}}
 if any(sha(ROOT/n)!=h for n,h in web.items()):raise ValueError('Unchanged browser input drift')
 preservation=out/'browser-preservation.json';write(preservation,dict(status='passed',inputs_sha256=web,scope='Exact unchanged P12-W05 input closure, including application, browser tests and all retained harness inputs; the three shared-file changes have separate current migration/CI proof. The 850 non-foundation browser checks retain historical scope; 70 foundation browser checks are fresh. No new release or authenticated publisher UI, physical-device or production proof.',production_ready=False));artifacts[str(preservation.relative_to(ROOT))]=sha(preservation)
 changed=['internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go','Makefile']
 def previous(n):return base/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
 for n in changed:
  if sha(previous(n))!=baseline['inputs_sha256'][n]:raise ValueError('Baseline changed '+n)
  diff=out/(Path(n).name+'.diff');diff.write_text(''.join(difflib.unified_diff(previous(n).read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')));artifacts[str(diff.relative_to(ROOT))]=sha(diff)
 context='P13-W04 adds only an unmounted routing-owned graph-upgrade queue, a release admission-hold API and forward migration 0024. Existing application behavior and migrations 0001-0023 remain unchanged. The Makefile adds graph-upgrade-test; database test counts advance to 24 and injected future versions derive from the embedded catalogue, with structured test SQL arguments. Exact before bytes/diffs and actual current database, release/road/saved/control native, jobs/metadata/catalogue/permissions/controls, CI, 70 foundation-browser, lifecycle and packaging proof verify the continuation. Added release-hold compilation and SQL migration closure are explicit. Prior bytes and failures remain versioned; all original/product/source/India/operator/device/production limits remain open.'
 pending=[]
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not row.get('evidence_path') or not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if set(drift)-set(changed):raise ValueError('Unverified predecessor drift '+wid+' '+str(set(drift)-set(changed)))
   add={}
   if any(n.startswith('internal/platform/database/sql/') for n in m['inputs_sha256']):
    n='internal/platform/database/sql/migrations/0024_graph_upgrade_reviews.sql'
    if n not in m['inputs_sha256']:add[n]=sha(ROOT/n)
   if any(n.startswith('internal/releases/') for n in m['inputs_sha256']):
    n='internal/releases/hold.go'
    if n not in m['inputs_sha256']:add[n]=sha(ROOT/n)
   if not drift and not add:continue
   for n,v in drift.items():
    if sha(previous(n))!=v['before']:raise ValueError('Wrong previous bytes '+wid+' '+n)
   kept=[];relocated=[]
   for artifact in m['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:
     n=artifact['path']
     if n not in changed or sha(previous(n))!=artifact['sha256']:raise ValueError('Historical artifact drift '+wid+' '+n)
     preserved=str(previous(n).relative_to(ROOT));relocated.append(dict(previous_path=n,preserved_path=preserved,sha256=artifact['sha256']));artifact=dict(path=preserved,sha256=artifact['sha256'])
    kept.append(artifact)
   backup=out/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),baseline=str(base.relative_to(ROOT)),historical_artifact_relocations=relocated,changed_inputs=drift,added_migration_closure=add,scope=context,reports=list(reports)))
   m={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**add},'artifacts':[*kept,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   # Every byte above has been checked before committing any canonical change.
   pending.append((row,path,m))
 for folder in ['scripts/graphupgrade','internal/graphupgrade']:
  for p in (ROOT/folder).glob('*'):
   if p.is_file():inputs[str(p.relative_to(ROOT))]=sha(p)
 for n in ['contracts/schemas/graph-upgrade-job.schema.json','docs/development/GRAPH-UPGRADE-REVIEWS.md','internal/releases/hold.go']:inputs[n]=sha(ROOT/n)
 for n,h in inputs.items():
  if n.startswith(('internal/graphupgrade/','internal/releases/','scripts/graphupgrade/','contracts/')):
   p=out/'source'/(n+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 for p in base.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 # First attempts are historical artifacts, never current-input proof.
 for folder in ['rebinding-native','rebinding-regressions','rebinding-build','rebinding-preflight']:
  for p in (ROOT/'evidence/P13'/folder).glob('*/report.json'):
   d=json.loads(p.read_text());artifacts[str(p.relative_to(ROOT))]=sha(p)
   for q in p.parent.rglob('*'):
    if q.is_file() and q.name!='.DS_Store':artifacts[str(q.relative_to(ROOT))]=sha(q)
   for n,h in d.get('artifacts_sha256',{}).items():
    q=(p.parent/n).resolve();q.relative_to(ROOT)
    if sha(q)!=h:raise ValueError('Retained attempt artifact drift '+str(q))
    artifacts[str(q.relative_to(ROOT))]=h
   for rel in d.get('reports',{}).values():
    q=ROOT/rel;history=json.loads(q.read_text())
    if success(history):continue
    artifacts[rel]=sha(q)
    for n,h in history.get('artifacts_sha256',{}).items():
     q2=(q.parent/n).resolve();q2.relative_to(ROOT)
     if sha(q2)!=h:raise ValueError('Failed child artifact drift')
     artifacts[str(q2.relative_to(ROOT))]=h
 limits=[context,NOTE,'Complete release payloads, road catalogs and route observations are synthetic. Trusted profile-descriptor bridges are engineering configuration, not native decoder/admission proof. No old engine retirement/replay or India/source rights claim.','The adapter is unmounted; fixed-principal native tests do not establish product identity or rendered private review. No product browser flow changed; 850 feature browser checks retain P12-W05 historical scope, while 70 foundation checks are fresh.','Saved paths and approvals are never migrated by this queue. Explicit recalculation, metadata correction/publication and new typed-control approval remain owning-domain operations. Distributed workers, catalogue review-verifier integration, retention/scale and all full original/production gates remain open. No whole-unit lessons or immediate human upload is due.']
 manifest=dict(schema_version=1,id='P13-W04',status='passed',scope=NOTE,command=[sys.executable,'scripts/graphupgrade/record.py',*sys.argv[1:]],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limits)
 if issues:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(issues))
 for row,path,m in pending:write(path,m);row['input_sha256']=m['inputs_sha256']
 target=ROOT/'evidence/P13/P13-W04/manifest.json';write(target,manifest)
 maps=dict(status='verified',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P13-W04']=dict(id='P13-W04',status='in_progress',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(x for x in tracker['work_packages'] if x['id']=='P13-W04');row.update(status='in_progress',execution_note=NOTE,maps_implementation=maps,last_validated_at_utc=now)
 next(x for x in tracker['implementation_units'] if x['id']=='OG07')['status']='in_progress'
 state.update(active_unit_id='OG07',current_work_package_id='P13-W04',updated_at_utc=now,rebinding_evidence=dict(manifest=str(target.relative_to(ROOT)),native=str(a.native.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT))))
 cp.update(current_task_id='P13-W04',updated_at_utc=now,next_safe_action=NEXT,rebinding_evidence=state['rebinding_evidence'])
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(out/'receipt.json',dict(status='passed',baseline=str(base.relative_to(ROOT)),manifest=str(target.relative_to(ROOT)),refreshed_predecessor_proofs=len(pending),reports=list(reports),scope=NOTE));print(json.dumps(dict(status='passed',receipt=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending)),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e:
  out=ROOT/'evidence/P13/rebinding-recorder-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True);write(out/'report.json',dict(status='failed',error=type(e).__name__+': '+str(e),command=[sys.executable,*sys.argv]));raise

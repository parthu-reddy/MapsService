#!/usr/bin/env python3
"""Compose exact current P12-W04 proof and preserve every changed predecessor."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def success(d):return not d.get('errors') and (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_'))
NOTE='Verified P12-W04 unmounted catalogue/domain engineering: immutable safe source/layer/style bundles, current distinct publisher admission, private preview, atomic whole-bundle publish/revert and rejection withdrawal, durable audit/receipts/outbox, bounded generation-fenced jobs and opaque review queue. Fifteen native inventories, fifteen retained/schema-checked TLS observations, actual database/process restart and current required regressions pass. No rendered publisher UI, product session/mounting, real source/India admission, asset deployment, actual build/rebinding worker or road-review verifier integration, full original scenarios, physical devices or production acceptance.'
NEXT='Continue P12-W05 / OG25 client accessibility and compatibility using the verified P12-W01 maps prerequisite. Read its owning plan/checklist/validation and actual prerequisite observations first. Preserve the English-only stopping point; further languages/source/corpus follow-up remain parked. Physical-device, source/DEM, pilot latency, privileged publisher/session, operator deployment and full original acceptance gates remain open. No next package is started.'
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['baseline','native','regressions']:ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--guard-baseline',type=Path,required=True)
 a=ap.parse_args();base=a.baseline.resolve();guard_base=a.guard_baseline.resolve();guard_sources=json.loads(guard_base.read_text())['sources'];now=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P12/catalogue-acceptance'/stamp;out.mkdir(parents=True)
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
   q=(p.parent/n).resolve()
   if sha(q)!=h:raise ValueError('Artifact drift '+str(q))
   artifacts[str(q.relative_to(ROOT))]=h
  for n in d.get('reports',{}).values():accept(ROOT/n)
  return d
 native=accept(a.native);reg=accept(a.regressions)
 if len(native.get('integration_cases_passed',[]))!=15 or native.get('tls_observations')!=15 or not native.get('restart_recovery_passed') or not native.get('preexisting_containers_preserved'):raise ValueError('Incomplete native/restart/preservation inventory')
 required={'database','permissions','controls','roads','foundation','lifecycle','ci','packaging'}
 if set(reg.get('reports',{}))!=required:raise ValueError('Incomplete regression inventory')
 foundation=reports[reg['reports']['foundation']]
 if foundation.get('stats',{}).get('expected')!=70 or any(foundation['stats'].get(n) for n in ['unexpected','skipped','flaky']):raise ValueError('Incomplete foundation browser matrix')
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
 prior=json.loads((ROOT/'evidence/P12/P12-W01/manifest.json').read_text())
 web={n:h for n,h in prior['inputs_sha256'].items() if n.startswith(('apps/web/','tests/e2e/','tests/map/'))}
 if any(sha(ROOT/n)!=h for n,h in web.items()):raise ValueError('Unchanged browser input drift')
 preservation=out/'browser-preservation.json';write(preservation,dict(status='passed',inputs_sha256=web,scope='740 unchanged non-foundation browser cells retain P12-W01 historical scope; 70 foundation cells are current. No new rendered catalogue/publisher, identity or physical-device proof.',production_ready=False));artifacts[str(preservation.relative_to(ROOT))]=sha(preservation)
 changed=['internal/platform/database/sql/bootstrap.sql','internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go','scripts/dev/repository_guard.py','tests/foundation/test_repository_guard.py','Makefile']
 def previous_source(n):return ROOT/guard_sources[n]['path'] if n in guard_sources else base/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
 for n in changed:
  before=previous_source(n)
  expected=guard_sources[n]['sha256'] if n in guard_sources else baseline['inputs_sha256'][n]
  if sha(before)!=expected:raise ValueError('Baseline changed '+n)
  diff=out/(Path(n).name+'.diff');diff.write_text(''.join(difflib.unified_diff(before.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')));artifacts[str(diff.relative_to(ROOT))]=sha(diff)
 context='P12-W04 adds unmounted platform catalogue domain state in migration 0022 and operator-created platform schema hosted by the spatial capability. Existing migration bodies, grants and other domain application behavior remain unchanged. Earlier-file diffs add the reusable catalogue target and schema, advance migration-count/failure-injection oracles and repair complete source-guard runtime using one file-metadata inspection and four bounded workers with unchanged rules and ordered findings; an independent parity test passes. Current 22-migration database, permissions/controls, prerequisite road/restart, CI, 70 foundation browser, lifecycle and packaging gates support this composition. Exact earlier manifests and sources remain retained. No earlier source/India, rendered publisher/session, operator serving/build/rebinding, full original, physical-device or production gate is closed.'
 pending=[]
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not row.get('evidence_path') or not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if set(drift)-set(changed):raise ValueError('Unverified predecessor drift '+wid+' '+str(set(drift)-set(changed)))
   add={}
   if any(n.startswith('internal/platform/database/sql/') for n in m['inputs_sha256']):
    n='internal/platform/database/sql/migrations/0022_layer_catalogue.sql'
    if n not in m['inputs_sha256']:add[n]=sha(ROOT/n)
   if not drift and not add:continue
   for n,v in drift.items():
    if sha(previous_source(n))!=v['before']:raise ValueError('Wrong previous bytes '+wid+' '+n)
   preserved_artifacts=[];relocated=[]
   for artifact in m['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:
     n=artifact['path']
     if n not in changed or sha(previous_source(n))!=artifact['sha256']:raise ValueError('Historical artifact drift '+wid+' '+n)
     preserved=str(previous_source(n).relative_to(ROOT));relocated.append(dict(previous_path=n,preserved_path=preserved,sha256=artifact['sha256']));artifact=dict(path=preserved,sha256=artifact['sha256'])
    preserved_artifacts.append(artifact)
   backup=out/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),baseline=str(base.relative_to(ROOT)),guard_previous_sources=str(guard_base.relative_to(ROOT)),historical_artifact_relocations=relocated,changed_inputs=drift,added_migration_closure=add,scope=context,reports=list(reports)))
   m={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**add},'artifacts':[*preserved_artifacts,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if issues:=evidence_errors(ROOT,m,m['inputs_sha256']):raise ValueError(wid+str(issues))
   pending.append((row,path,m))
 for p in [*list((ROOT/'scripts/catalogue').glob('*.*')),ROOT/'contracts/schemas/layer-bundle.schema.json',ROOT/'contracts/openapi/catalogue-candidate-v1.json',ROOT/'docs/development/LAYER-CATALOGUE.md']:
  if p.is_file():inputs[str(p.relative_to(ROOT))]=sha(p)
 for n,h in inputs.items():
  if n.startswith(('internal/catalogue/','scripts/catalogue/','contracts/')):
   p=out/'source'/(n+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 for p in guard_base.parent.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for p in base.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for p in (ROOT/'evidence/P12/catalogue-native').glob('*/report.json'):artifacts[str(p.relative_to(ROOT))]=sha(p)
 for folder in ['catalogue-regressions','catalogue-guard-diagnostic','catalogue-baseline-relocation']:
  for p in (ROOT/'evidence/P12'/folder).glob('*/report.json'):
   d=json.loads(p.read_text());artifacts[str(p.relative_to(ROOT))]=sha(p)
   for n,h in d.get('artifacts_sha256',{}).items():
    if sha(p.parent/n)!=h:raise ValueError('Retained failed/diagnostic artifact drift')
    artifacts[str((p.parent/n).relative_to(ROOT))]=h
   if folder=='catalogue-guard-diagnostic':
    for q in p.parent.glob('guard.*'):artifacts[str(q.relative_to(ROOT))]=sha(q)
   for rel in d.get('reports',{}).values():
    q=ROOT/rel;history=json.loads(q.read_text())
    if success(history):continue
    artifacts[rel]=sha(q)
    for n,h in history.get('artifacts_sha256',{}).items():
     if sha(q.parent/n)!=h:raise ValueError('Failed child artifact drift')
     artifacts[str((q.parent/n).relative_to(ROOT))]=h
 for folder in ['ci-runs','lifecycle-commands']:
  for run in (ROOT/'evidence/P03'/folder).iterdir():
   if run.name>=base.name:
    for p in run.rglob('*'):
     if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for p in (ROOT/'evidence/P03/foundation-e2e').glob('*/report.json'):
  if p.parent.name>=base.name:
   d=json.loads(p.read_text());artifacts[str(p.relative_to(ROOT))]=sha(p)
   for n,h in d.get('artifacts_sha256',{}).items():
    if sha(p.parent/n)!=h:raise ValueError('Retained browser artifact drift')
    artifacts[str((p.parent/n).relative_to(ROOT))]=h
 limits=[context,'Synthetic bundle descriptors and publisher decisions do not establish actual rights, India coverage, artifact/style rendering compatibility, source health or production admission. No source bytes are served.','VerifyRebinding defaults to nil; native injected verifier tests only its exact proof boundary. Actual routing-owned current review integration and worker orchestration remain P13/open.','All catalogue handlers remain unmounted. No mutation HTTP/session adapter or rendered publisher journey is claimed.','Cancelled jobs reserve bounded slots for restart. No distributed queue, outbox delivery, asset-store/CDN switch, national data processing or measured production capacity is claimed.','Full original OG18/P12 scenarios, authenticated product, physical devices and production remain open. No new immediate human action or whole-unit lessons is due.']
 manifest=dict(schema_version=1,id='P12-W04',status='passed',scope=NOTE,command=[sys.executable,'scripts/catalogue/record.py',*sys.argv[1:]],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limits)
 if issues:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(issues))
 for row,path,m in pending:write(path,m);row['input_sha256']=m['inputs_sha256']
 target=ROOT/'evidence/P12/P12-W04/manifest.json';write(target,manifest)
 maps=dict(status='verified',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P12-W04']=dict(id='P12-W04',status='in_progress',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(x for x in tracker['work_packages'] if x['id']=='P12-W04');row.update(status='in_progress',execution_note=NOTE,maps_implementation=maps,last_validated_at_utc=now)
 next(x for x in tracker['implementation_units'] if x['id']=='OG18')['status']='in_progress'
 state.update(active_unit_id='OG18',current_work_package_id='P12-W04',updated_at_utc=now,catalogue_evidence=dict(manifest=str(target.relative_to(ROOT)),native=str(a.native.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT))))
 cp.update(current_task_id='P12-W04',updated_at_utc=now,next_safe_action=NEXT)
 if not any(x.get('unit_id')=='OG18' for x in state['human_responsibilities']):state['human_responsibilities'].append(dict(unit_id='OG18',status='open',path='phased-plan/04_MapAndSpatialFeatures/OG18_SourceLayerStyleAdministration/HumanResponsibility/human-responsibility.md',note='No immediate new upload action. Existing source, privileged publisher/session and operator serving/job gates remain open and deferred.'))
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(out/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed_predecessor_proofs=len(pending),reports=list(reports),scope=NOTE));print(json.dumps(dict(status='passed',receipt=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending)),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e:
  out=ROOT/'evidence/P12/catalogue-recorder-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True);write(out/'report.json',dict(status='failed',error=type(e).__name__+': '+str(e),command=[sys.executable,*sys.argv]));raise

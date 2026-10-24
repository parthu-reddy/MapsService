#!/usr/bin/env python3
"""Compose P13-W05 test evidence with exact predecessor continuation receipts."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
CACHE={}
def sha(p):
 p=p.resolve();s=p.stat();k=(str(p),s.st_size,s.st_mtime_ns)
 if k not in CACHE:CACHE[k]=hashlib.sha256(p.read_bytes()).hexdigest()
 return CACHE[k]
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def success(d):return not d.get('errors') and (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_'))
NOTE='Verified P13-W05 owned database-upgrade regression engineering: six test-only SQL consumer/expand/backfill/contract inventories exercise the actual forward migration runner, kill/retry, lock budgets, ACL/revision and future-field preservation, live-old/incomplete-backfill contract gates and unsafe migrator downgrade refusal. Actual release/area/metadata/saved-route stores retain all 55 spatial/routing base-table hashes, grants/revocations, immutable history, receipts/outbox and selected path through synthetic whole-set rollback and real database/process restart. Installed migrations and application/browser behavior are unchanged. Actual prior/current product binaries, API/browser mixed-version negotiation, production startup/contract gates, distributed draining, large backfills, full original/source/India/operator/device/production acceptance remain open.'
NEXT='Continue the maps-core completion review against every remaining tracker implementation and exact prerequisite evidence. P13-W05 bounded upgrade tests are verified; actual product-version/startup/distributed upgrade gates remain open. P13-W02 and P13-W06 remain source-admission/dependency-gated. Identify independent unfinished maps implementation before any next package; do not unlock identity/session until the required recorded maps completion review. Further language/source/corpus follow-up stays deferred. Preserve original scenarios, sources, uploads and active resources/releases.'
CONTEXT='P13-W05 adds integration-only database upgrade fixtures/consumer helpers and actual-domain rollback/restart tests, plus one Makefile target. No application Go source, installed migration 0001-0024, schema, browser source or prior test is changed. Exact Makefile before/diff and current upgrade/database/release native, ordinary race/integration compilation, CI/lifecycle and packaging evidence support this continuation. Exact prior browser input hashes retain their historical 920-check scope; no browser journey is rerun or newly accepted. Previous canonical manifests and failures remain versioned with their original scope.'
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['baseline','native','regressions']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();base=a.baseline.resolve();now=dt.datetime.now(dt.timezone.utc).isoformat();out=ROOT/'evidence/P13/upgrade-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 reports={};inputs={};artifacts={}
 def accept(p):
  p=p.resolve();rel=str(p.relative_to(ROOT))
  if rel in reports:return reports[rel]
  d=json.loads(p.read_text())
  if not success(d):raise ValueError('Unpassed report '+rel)
  reports[rel]=d;artifacts[rel]=sha(p)
  for n,h in d.get('inputs_sha256',{}).items():
   if sha(ROOT/n)!=h:raise ValueError('Input drift '+rel+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Input skew '+n)
   inputs[n]=h
  for n,h in d.get('artifacts_sha256',{}).items():
   q=(p.parent/n).resolve();q.relative_to(ROOT)
   if sha(q)!=h:raise ValueError('Artifact drift '+str(q))
   artifacts[str(q.relative_to(ROOT))]=h
  for child in d.get('reports',{}).values():accept(ROOT/child)
  return d
 native=accept(a.native);reg=accept(a.regressions)
 if len(native.get('integration_cases_passed',[]))!=7 or not native.get('restart_recovery_passed') or not native.get('domain_restart_recovery_passed') or native.get('preserved_user_tables')!=55 or not native.get('preexisting_containers_preserved'):raise ValueError('Incomplete native inventory')
 if set(reg['reports'])!={'database','releases','lifecycle','ci','packaging'}:raise ValueError('Incomplete regression inventory')
 for n,h in native['binary_sha256'].items():
  q=ROOT/native['runtime_directory']/n
  if sha(q)!=h:raise ValueError('Binary drift')
  artifacts[str(q.relative_to(ROOT))]=h
 baseline=json.loads((base/'report.json').read_text());old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text());state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/resource changed')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=baseline['inputs_sha256'][n]:raise ValueError('Original source changed')
  inputs[n]=sha(ROOT/n)
 previous=base/'inputs/Makefile'
 if sha(previous)!=baseline['inputs_sha256']['Makefile']:raise ValueError('Makefile baseline drift')
 diff=out/'Makefile.diff';diff.write_text(''.join(difflib.unified_diff(previous.read_text().splitlines(True),(ROOT/'Makefile').read_text().splitlines(True),fromfile='Makefile previous',tofile='Makefile current')));artifacts[str(diff.relative_to(ROOT))]=sha(diff)
 expected=previous.read_text()+'\n.PHONY: database-upgrade-test\ndatabase-upgrade-test:\n\tpython3 scripts/dbupgrade/probe.py\n'
 if (ROOT/'Makefile').read_text()!=expected:raise ValueError('Unexpected Makefile change')
 prior=json.loads((ROOT/'evidence/P12/P12-W05/manifest.json').read_text());web={n:h for n,h in prior['inputs_sha256'].items() if n!='Makefile'}
 if any(sha(ROOT/n)!=h for n,h in web.items()):raise ValueError('Prior browser closure changed')
 p=out/'browser-preservation.json';write(p,dict(status='passed',inputs_sha256=web,scope='920 existing browser checks retain exact historical P12-W05 scope. One test-only Makefile target has a separate exact diff and current native/CI proof. No product/browser implementation, dependencies or prior browser tests change; no fresh browser acceptance.',production_ready=False));artifacts[str(p.relative_to(ROOT))]=sha(p)
 pending=[]
 added=['internal/platform/database/rolling_native_integration_test.go',*[str(p.relative_to(ROOT)) for p in (ROOT/'internal/platform/database/upgrade_fixture').glob('*.sql')],'internal/releases/user_rollback_native_integration_test.go']
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not row.get('evidence_path') or not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if set(drift)-{'Makefile'}:raise ValueError('Unverified predecessor drift '+wid+' '+str(set(drift)-{'Makefile'}))
   extra={n:sha(ROOT/n) for n in added if n not in m['inputs_sha256'] and any(k.startswith(str(Path(n).parent)+'/' if 'upgrade_fixture' not in n else 'internal/platform/database/') for k in m['inputs_sha256'])}
   if not drift and not extra:continue
   if drift and drift['Makefile']['before']!=sha(previous):raise ValueError('Wrong predecessor Makefile '+wid)
   kept=[]
   for artifact in m['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:
     if artifact['path']!='Makefile' or artifact['sha256']!=sha(previous):raise ValueError('Historical artifact drift '+wid+' '+artifact['path'])
     artifact=dict(path=str(previous.relative_to(ROOT)),sha256=artifact['sha256'])
    kept.append(artifact)
   backup=out/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),baseline=str(base.relative_to(ROOT)),changed_inputs=drift,added_integration_test_inputs=extra,scope=CONTEXT,reports=list(reports)))
   m={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**extra},'artifacts':[*kept,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],CONTEXT]}
   pending.append((row,path,m))
 for folder in ['scripts/dbupgrade','internal/platform/database/upgrade_fixture']:
  for p in (ROOT/folder).glob('*'):
   if p.is_file():inputs[str(p.relative_to(ROOT))]=sha(p)
 for n in added+['docs/development/DATABASE-UPGRADES.md']:inputs[n]=sha(ROOT/n)
 for n,h in inputs.items():
  if n.startswith(('scripts/dbupgrade/','internal/platform/database/','internal/releases/')):
   p=out/'source'/(n+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 for p in base.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for folder in ['upgrade-native','upgrade-regressions','upgrade-recorder-failures']:
  for p in (ROOT/'evidence/P13'/folder).glob('*/report.json'):
   artifacts[str(p.relative_to(ROOT))]=sha(p)
   for q in p.parent.rglob('*'):
    if q.is_file() and q.name!='.DS_Store':artifacts[str(q.relative_to(ROOT))]=sha(q)
 limitations=[NOTE,CONTEXT,'Test-only schema/app floors, SQL consumers and backfill/contract policies are rehearsal fixtures, not installed product startup protections. Real old/new application binaries, API/browser mixed-version and distributed consumer/drain/operator acceptance remain open.','Tiny synthetic sets, coverage and route observations establish domain/integrity behavior only; no India rights/coverage, national resources, native source decoding, physical devices or production readiness. Original scenario statuses remain unchanged; no full OG07 completion or lessons claim.']
 manifest=dict(schema_version=1,id='P13-W05',status='passed',scope=NOTE,command=[sys.executable,'scripts/dbupgrade/record.py',*sys.argv[1:]],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
 if issues:=evidence_errors(ROOT,manifest,inputs):raise ValueError(str(issues))
 for row,path,m in pending:write(path,m);row['input_sha256']=m['inputs_sha256']
 target=ROOT/'evidence/P13/P13-W05/manifest.json';write(target,manifest);maps=dict(status='verified',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P13-W05']=dict(id='P13-W05',status='in_progress',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(x for x in tracker['work_packages'] if x['id']=='P13-W05');row.update(status='in_progress',execution_note=NOTE,maps_implementation=maps,last_validated_at_utc=now)
 state.update(active_unit_id='OG07',current_work_package_id='P13-W05',updated_at_utc=now,database_upgrade_evidence=dict(manifest=str(target.relative_to(ROOT)),native=str(a.native.resolve().relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT))))
 cp.update(current_task_id='P13-W05',updated_at_utc=now,next_safe_action=NEXT,database_upgrade_evidence=state['database_upgrade_evidence'])
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(out/'receipt.json',dict(status='passed',baseline=str(base.relative_to(ROOT)),manifest=str(target.relative_to(ROOT)),refreshed_predecessor_proofs=len(pending),reports=list(reports),scope=NOTE));print(json.dumps(dict(status='passed',receipt=str((out/'receipt.json').relative_to(ROOT)),refreshed=len(pending)),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as e:
  p=ROOT/'evidence/P13/upgrade-recorder-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');p.mkdir(parents=True);write(p/'report.json',dict(status='failed',error=type(e).__name__+': '+str(e),command=[sys.executable,*sys.argv]));raise

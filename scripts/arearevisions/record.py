#!/usr/bin/env python3
"""Record verified W04 maps evidence and version only affected predecessor proofs."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--native',required=True,type=Path);ap.add_argument('--regressions',required=True,type=Path);ap.add_argument('--baseline',required=True,type=Path);a=ap.parse_args()
 run=ROOT/'evidence/P08/revision-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 reports={};inputs={};artifacts={};queue=[a.native,a.regressions]
 while queue:
  path=queue.pop(0).resolve();key=str(path.relative_to(ROOT))
  if key in reports:continue
  d=json.loads(path.read_text())
  if not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) or d.get('errors'):raise ValueError('Failed report '+key)
  for n,h in d['inputs_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('Input drift '+key+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Composition skew '+n)
   inputs[n]=h
  artifacts[key]=sha(path)
  for n,h in d['artifacts_sha256'].items():
   p=(path.parent/n).resolve()
   if sha(p)!=h:raise ValueError('Artifact drift '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
  reports[key]=d
  for rel in d.get('reports',{}).values():queue.append(ROOT/(rel if rel.endswith('/report.json') else rel+'/report.json'))
 native=reports[str(a.native.resolve().relative_to(ROOT))]
 if native['outcome']!='passed_area_revisions' or len(native['revision_cases_passed'])!=12 or len(native['integration_cases_passed'])!=9 or len(native['schema_regression_cases_passed'])!=6 or not native['restart_recovery_passed']:raise ValueError('Incomplete W04 native inventory')
 regressions=reports[str(a.regressions.resolve().relative_to(ROOT))]
 if set(regressions['reports'])!={'database','ci','permissions','controls','editor-native','lifecycle','packaging'}:raise ValueError('Missing regression gate')
 for name,h in native['binary_sha256'].items():
  p=ROOT/'.tools/P08/revisions'/native['run_id']/name
  if sha(p)!=h:raise ValueError('Retained binary mismatch')
  artifacts[str(p.relative_to(ROOT))]=h
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text());base=json.loads((a.baseline/'receipt.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/release/resource drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=base['inputs_sha256'][n]:raise ValueError('Original source changed')
  inputs[n]=sha(ROOT/n)
 now=dt.datetime.now(dt.timezone.utc).isoformat()
 context='Current W04 saved-revision/native restart and W01/W02 regressions, database fourteen-migration inventory, current CI, permission/control, native editor, lifecycle and packaging checks verify the additive shared SQL/authority composition. Existing ErrConflict compatibility and Page behavior are retained. Historical scenario/API/browser/source/device claims remain at their original scope; no new historical rendered journey, identity integration, source admission or production acceptance is inferred.'
 allowed=set(base['previous_sources']);refresh=[]
 closure=[str(p.relative_to(ROOT)) for p in (ROOT/'internal/areas').glob('*.go')]
 migration='internal/platform/database/sql/migrations/0014_area_revisions.sql'
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h};additions={}
   if any(n.startswith('internal/platform/database/') for n in m['inputs_sha256']) and migration not in m['inputs_sha256']:additions[migration]=sha(ROOT/migration)
   if any(n.startswith('internal/areas/') for n in m['inputs_sha256']):additions.update({n:sha(ROOT/n) for n in closure if n not in m['inputs_sha256']})
   if not drift and not additions:continue
   if set(drift)-allowed or any(inputs.get(n)!=v['after'] for n,v in drift.items()) or any(inputs.get(n)!=h for n,h in additions.items()):raise ValueError('Unverified predecessor change '+wid)
   previous={}
   for n,v in drift.items():
    p=ROOT/base['previous_sources'][n]
    if sha(p)!=v['before']:raise ValueError('Missing exact prior bytes '+n)
    previous[n]=str(p.relative_to(ROOT));artifacts[str(p.relative_to(ROOT))]=sha(p)
   historical=[];relocated=[]
   for artifact in m['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:
     n=artifact['path']
     if n not in allowed:raise ValueError('Historical artifact drift '+n)
     immutable=ROOT/base['previous_sources'][n]
     if sha(immutable)!=artifact['sha256']:raise ValueError('Historical artifact has no exact previous bytes '+n)
     relocated.append(dict(original_path=n,retained_path=str(immutable.relative_to(ROOT)),sha256=artifact['sha256']))
     artifact=dict(path=str(immutable.relative_to(ROOT)),sha256=artifact['sha256'])
    historical.append(artifact)
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=run/(wid+'-refresh.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,exact_previous_sources=previous,added_dependency_closure=additions,relocated_live_source_artifacts=relocated,scope=context,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**additions},'artifacts':[*historical,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(errors))
   refresh.append((row,path,updated))
 for p in [Path(__file__),ROOT/'scripts/arearevisions/regressions.py',ROOT/'docs/development/AREA-REVISIONS.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for n,h in inputs.items():
  p=run/'source'/(n+'.snapshot' if n.endswith('.go') else n);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 # Keep every first failure and exact run input snapshot as immutable evidence.
 for folder in [a.baseline,ROOT/'evidence/P08/revision-runs',ROOT/'evidence/P08/revision-record-failures']:
  for p in folder.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 note='Verified P08-W04 unmounted maps/domain slice: canonical validated saves and explicit typed replacement/removal, immutable history and strong revision tags, current-authority idempotent retries, concurrent single commits, reversible archive/restore and permission-filtered bounded covers-style point/list queries. Exact saved/export/import bytes, both save/revoke orderings, rollback/cancellation, original draft isolation and actual database/process restart are verified. Fixed-principal native fixtures are not authenticated/rendered journeys; product HTTP/UI/private overlays, full original scenarios, actual source/India, devices and production remain open.'
 proof=dict(schema_version=1,id='P08-W04',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=native['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,context,'No new rendered browser inventory: browser sources/builds and old rendered evidence retain their historical scope. W05 owns saved-editor integration; identity remains deferred. No full original scenario, unit closeout/lessons or new human resource is due.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 for row,path,m in refresh:write(path,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 target=ROOT/'evidence/P08/P08-W04/manifest.json';write(target,proof)
 maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P08-W04']=dict(id='P08-W04',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P08-W04');row.update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 state.update(active_unit_id='OG13',current_work_package_id='P08-W04',updated_at_utc=now,area_revision_evidence=dict(native=str(a.native.relative_to(ROOT)),regressions=str(a.regressions.relative_to(ROOT)),acceptance=str(target.relative_to(ROOT))))
 cp.update(current_task_id='P08-W04',updated_at_utc=now,next_safe_action='Continue P08-W05 saved-area editor/read-your-write maps slice under maps-first dependencies after reading its owning prerequisites. W04 domain saves/history/lifecycle/point queries are verified. Identity and mounted private overlays remain deferred; no anonymous private writes. Source/language follow-up stays parked; full original/source/device/production acceptance remains open.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note))
 print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':main()

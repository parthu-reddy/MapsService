#!/usr/bin/env python3
"""Record complete current P08-W03 maps evidence and version affected proofs."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--native',action='append',required=True,type=Path);ap.add_argument('--report',action='append',default=[],type=Path);ap.add_argument('--baseline',required=True,type=Path);ap.add_argument('--visual',required=True,type=Path);ap.add_argument('--tooling-before',type=Path);a=ap.parse_args()
 run=ROOT/'evidence/P08/editor-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 reports={};inputs={};artifacts={};browsers=[];queue=[*a.native,*a.report]
 while queue:
  path=queue.pop(0).resolve();key=str(path.relative_to(ROOT))
  if key in reports:continue
  d=json.loads(path.read_text())
  if not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) or d.get('errors'):raise ValueError('Failed report '+key)
  for n,h in d['inputs_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('Input changed '+key+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Composition skew '+n)
   inputs[n]=h
  artifacts[key]=sha(path)
  for n,h in d['artifacts_sha256'].items():
   if Path(n).name=='.DS_Store':continue
   p=(path.parent/n).resolve()
   if sha(p)!=h:raise ValueError('Artifact changed '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
  reports[key]=d
  if 'stats' in d and 'selection' in d:
   if any(d['stats'].get(n) for n in ['unexpected','skipped','flaky']):raise ValueError('Incomplete browser report '+key)
   browsers.append((key,d))
  nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
  for rel in [d.get('browser_report'),d.get('routing_report'),d.get('rendered_report'),*d.get('browser_reports',[]),*d.get('regression_browser_reports',[]),*nested.values()]:
   if rel:queue.append(ROOT/(rel if rel.endswith('/report.json') else rel+'/report.json'))
 for path in a.native:
  d=reports[str(path.resolve().relative_to(ROOT))]
  if d['outcome']!='passed_area_editor' or len(d['integration_cases_passed'])!=3 or len(d['schema_regression_cases_passed'])!=6 or not d.get('https_responses_checked'):raise ValueError('Incomplete native editor inventory')
 studio=[d for n,d in browsers if n.startswith('evidence/P08/editor-browser-runs/')]
 if len(studio)!=2 or {d['selection']['base'] for d in studio}!={'/','/maps-service/'} or any(d['stats']['expected']!=50 or d['selection']['kind']!='fresh_current_inventory' for d in studio):raise ValueError('Missing complete root/subpath area matrices')
 for prefix,expected,count in [('evidence/P06/map-runs/',60,2),('evidence/P07/explorer-runs/',40,2),('evidence/P09/directions-browser/',40,2),('evidence/P11/search-browser/',40,2)]:
  found=[d for n,d in browsers if n.startswith(prefix)]
  if len(found)!=count or any(d['stats']['expected']!=expected for d in found):raise ValueError('Missing affected matrix '+prefix)
 if not any(d.get('selection',{}).get('kind')=='full_foundation_inventory' and d.get('stats',{}).get('expected')==70 for d in reports.values()):raise ValueError('Foundation matrix incomplete')
 if not any(d.get('outcome')=='passed_area_geometry' and len(d.get('integration_cases_passed',[]))==9 for d in reports.values()):raise ValueError('Current W02 regression missing')
 visual=json.loads(a.visual.read_text());artifacts[str(a.visual.resolve().relative_to(ROOT))]=sha(a.visual)
 if visual['status']!='passed' or len(visual['reviewed_images'])<3:raise ValueError('Visual review missing')
 for n,h in visual['artifacts_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('Visual artifact changed')
  artifacts[n]=h
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Scenario/release/resource drift')
 original=json.loads((a.baseline/'receipt.json').read_text())['inputs_sha256']
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=original[n]:raise ValueError('Original source changed')
  inputs[n]=original[n]
 now=dt.datetime.now(dt.timezone.utc).isoformat();refresh=[]
 allowed={'apps/web/package.json','apps/web/package-lock.json','scripts/mapexperience/probe.py','apps/web/src/map/Workspace.tsx','tests/e2e/serve-workspace.mjs','internal/areas/geometry_native_integration_test.go','scripts/dev/repository_guard.py','tests/foundation/test_repository_guard.py'}
 context='Current W03 native/read-only HTTP, W02 geometry regression, root/subpath area/search/directions/map/postal browser inventories, foundation matrix and current CI/database/lifecycle/packaging verify the changed shared composition. Historical sources/artifacts remain preserved. Added UI dependencies and integration-only fixture hooks do not create new historical native, identity, source, saved-revision or production acceptance.'
 closure=[str(p.relative_to(ROOT)) for p in (ROOT/'apps/web/src/areas').glob('*') if p.is_file()]
 area_closure=[str(p.relative_to(ROOT)) for p in (ROOT/'internal/areas').glob('*.go')]
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   p=ROOT/row['evidence_path'];m=json.loads(p.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   additions={}
   if 'scripts/mapexperience/probe.py' in m['inputs_sha256'] and 'scripts/dev/owned_process.py' not in m['inputs_sha256']:additions['scripts/dev/owned_process.py']=sha(ROOT/'scripts/dev/owned_process.py')
   if 'apps/web/src/map/Workspace.tsx' in m['inputs_sha256']:additions.update({n:sha(ROOT/n) for n in closure if n not in m['inputs_sha256']})
   if any(n.startswith('internal/areas/') for n in m['inputs_sha256']):additions.update({n:sha(ROOT/n) for n in area_closure if n not in m['inputs_sha256']})
   if not drift and not additions:continue
   if set(drift)-allowed or any(inputs.get(n)!=v['after'] for n,v in drift.items()) or any(inputs.get(n)!=h for n,h in additions.items()):raise ValueError('Unverified predecessor drift '+wid)
   for item in m['artifacts']:
    if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('Historical artifact changed '+item['path'])
   before_paths={}
   for n,change in drift.items():
    source=(a.tooling_before/n) if n in {'scripts/dev/repository_guard.py','tests/foundation/test_repository_guard.py'} and a.tooling_before else a.baseline/(n+'.snapshot' if n.endswith('.go') else n)
    if not source.is_file() or sha(source)!=change['before']:raise ValueError('Missing exact previous source '+n)
    before_paths[n]=str(source.relative_to(ROOT));artifacts[str(source.relative_to(ROOT))]=sha(source)
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,backup)
   receipt=run/(wid+'-refresh.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,exact_previous_sources=before_paths,added_dependency_closure=additions,scope=context,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**additions},'artifacts':[*m['artifacts'],*[dict(path=str(q.relative_to(ROOT)),sha256=sha(q)) for q in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(errors))
   refresh.append((row,p,updated))
 # Retain exact final input source and the failed runs with their original bytes.
 for n,h in inputs.items():
  p=run/'source'/(n+'.snapshot' if n.endswith('.go') else n);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 for folder in [a.baseline,*([a.tooling_before] if a.tooling_before else []),ROOT/'evidence/P08/editor-resource-baseline',ROOT/'evidence/P08/editor-runs',ROOT/'evidence/P08/editor-browser-runs']:
  for p in folder.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 inputs[str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__))
 note='Verified P08-W03 maps editor slice: native drawing/vertex edits with stable parts/holes, bounded undo/redo, explicit CRS/schema import preview, canonical full-precision export, server coverage/geodesic validation, explicit repair preview/acceptance with recoverable original draft, cancellation/stale-response fencing, style and in-tab reopen recovery. Bounded history bytes, streaming response caps and explicit map/request/download/process cleanup are verified; one hundred fresh root/subpath rendered area cells and current affected regressions pass. Read-only HTTP remains unmounted; durable canonical saves, identity/permissions, original scenarios, actual source/India, physical devices and production acceptance remain open.'
 proof=dict(schema_version=1,id='P08-W03',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=min(reports[str(p.resolve().relative_to(ROOT))]['started_at_utc'] for p in a.native),finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,context,'Consent history is in-memory draft evidence. Durable consent audit, authorised saved export/history and saved canonical round-trips belong to W04/W05. No original scenario or whole OG13 acceptance is closed; no new human action or source/language follow-up.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 for row,p,m in refresh:write(p,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 target=ROOT/'evidence/P08/P08-W03/manifest.json';write(target,proof)
 for p in [ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json']:shutil.copyfile(p,run/p.name)
 maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P08-W03']=dict(id='P08-W03',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 w=next(w for w in tracker['work_packages'] if w['id']=='P08-W03');w.update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 state.update(active_unit_id='OG13',current_work_package_id='P08-W03',updated_at_utc=now,area_editor_evidence=dict(native=[str(p.relative_to(ROOT)) for p in a.native],reports=[str(p.relative_to(ROOT)) for p in a.report],acceptance=str(target.relative_to(ROOT))))
 cp.update(current_task_id='P08-W03',updated_at_utc=now,next_safe_action='Continue P08-W04 canonical validated area saves, CRUD/history, optimistic concurrency, archive/restore and covers-style point queries after reading its owning prerequisites. P08-W03 maps editor slice is verified. Identity integration remains deferred; source/language follow-up stays parked and full original/source/device/production gates remain open.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note));print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':main()

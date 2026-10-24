#!/usr/bin/env python3
"""Record P10-W03 metadata forms/lifecycle engineering and predecessor proof continuations."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--verification',required=True,type=Path);ap.add_argument('--baseline',required=True,type=Path);ap.add_argument('--visual',required=True,type=Path);a=ap.parse_args()
 a.verification=a.verification.resolve();a.baseline=a.baseline.resolve();a.visual=a.visual.resolve()
 run=ROOT/'evidence/P10/editor-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 reports={};inputs={};artifacts={};queue=[a.verification]
 while queue:
  p=queue.pop(0).resolve();key=str(p.relative_to(ROOT))
  if key in reports:continue
  d=json.loads(p.read_text())
  if not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) or d.get('errors'):raise ValueError('Failed report '+key)
  for n,h in d['inputs_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('Input drift '+key+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Composition skew '+n)
   inputs[n]=h
  reports[key]=d;artifacts[key]=sha(p)
  for n,h in d['artifacts_sha256'].items():
   if Path(n).name=='.DS_Store':continue
   target=(p.parent/n).resolve()
   if sha(target)!=h:raise ValueError('Artifact drift '+str(target))
   artifacts[str(target.relative_to(ROOT))]=h
  nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
  for rel in [d.get('browser_report'),d.get('routing_report'),d.get('rendered_report'),*d.get('browser_reports',[]),*d.get('regression_browser_reports',[]),*nested.values()]:
   if rel:queue.append(ROOT/(rel if rel.endswith('/report.json') else rel+'/report.json'))
 browsers=[(n,d) for n,d in reports.items() if 'stats'in d and 'selection'in d]
 for n,d in browsers:
  if any(d['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('Incomplete browser '+n)
 for name,expected in [('metadata-root',35),('metadata-subpath',35),('saved-root',60),('saved-subpath',60),('editor-root',50),('editor-subpath',50),('map-root',60),('map-subpath',60),('postal-root',40),('postal-subpath',40)]:
  parent=reports[json.loads(a.verification.read_text())['reports'][name]];child=parent.get('browser_report') or parent.get('rendered_report');d=reports[child] if child else parent
  if d.get('stats',{}).get('expected')!=expected:raise ValueError('Missing complete '+name)
 if not any(d.get('stats',{}).get('expected')==70 and d.get('selection',{}).get('kind')=='full_foundation_inventory' for d in reports.values()):raise ValueError('Foundation missing')
 for prefix in ['evidence/P09/directions-browser/','evidence/P11/search-browser/']:
  found=[d for n,d in browsers if n.startswith(prefix)]
  if len(found)!=2 or any(d['stats']['expected']!=40 for d in found):raise ValueError('Missing search/directions matrix')
 if not any(d.get('outcome')=='passed_area_revisions' and len(d.get('revision_cases_passed',[]))==12 and d.get('restart_recovery_passed') for d in reports.values()):raise ValueError('Native revision restart missing')
 native=reports[json.loads(a.verification.read_text())['reports']['metadata-native']]
 if native.get('outcome')!='passed_metadata_editor_native' or len(native.get('integration_cases_passed',[]))!=14 or not native.get('restart_recovery_passed'):raise ValueError('Metadata lifecycle native/restart missing')
 roads=reports[json.loads(a.verification.read_text())['reports']['roads']]
 if roads.get('outcome')!='passed_road_bindings' or not roads.get('restart_recovery_passed'):raise ValueError('Road migration regression missing')
 visual=json.loads(a.visual.read_text())
 if visual['status']!='passed' or len(visual['reviewed_images'])<3:raise ValueError('Visual review missing')
 artifacts[str(a.visual.relative_to(ROOT))]=sha(a.visual)
 for n,h in visual['artifacts_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('Visual artifact drift')
  artifacts[n]=h
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text());base=json.loads((a.baseline/'receipt.json').read_text());old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original acceptance/release/resource drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=base['inputs_sha256'][n]:raise ValueError('Original source drift')
  inputs[n]=sha(ROOT/n)
 now=dt.datetime.now(dt.timezone.utc).isoformat();refresh=[]
 context='P10-W03 adds unmounted spatial metadata HTTP/lifecycle and raw-value product forms, using migration 0017 without changing 0001–0016 or active data. Only the database test counts/injected next versions, saved-area test transport, saved-area composition hook and owned browser runner/ingress change in existing runtime sources. The search audit begins capture at response headers using the existing directions audit pattern after the first subpath run missed a delivered route body at requestfinished. Current metadata and all affected rendered/native/CI regressions verify this composition. Historic proof versions and exact previous source bytes remain retained. No original scenario, product identity, private-overlay, physical-device, actual-source/India or production acceptance is inferred.'
 allowed={'Makefile','internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go','internal/areas/saved_maps_native_integration_test.go','internal/metadata/native_integration_test.go','internal/metadata/store.go','apps/web/src/areas/useSavedAreas.tsx','scripts/mapexperience/probe.py','tests/e2e/serve-workspace.mjs','tests/e2e/search/search.spec.ts'}
 browser_closure=[str(p.relative_to(ROOT)) for p in (ROOT/'apps/web/src/metadata').glob('*') if p.is_file()]
 native_closure=[str(p.relative_to(ROOT)) for p in (ROOT/'internal/metadata').glob('*.go')]
 migration='internal/platform/database/sql/migrations/0017_metadata_lifecycle.sql'
 for n in allowed:
  before=ROOT/base['previous_sources'][n]
  if n=='Makefile' and (ROOT/n).read_text()!=before.read_text()+'\n.PHONY: metadata-editor-test\nmetadata-editor-test:\n\t$(PYTHON) scripts/implementation/probe_metadata_editor.py\n':raise ValueError('Unexpected Makefile change')
  import difflib
  target=run/'reviewed-diffs'/(n+'.diff');target.parent.mkdir(parents=True,exist_ok=True);target.write_text(''.join(difflib.unified_diff(before.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' prior',tofile=n+' current')));artifacts[str(target.relative_to(ROOT))]=sha(target)
 inputs['Makefile']=sha(ROOT/'Makefile')
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status')in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h};additions={}
   if 'apps/web/src/map/Workspace.tsx'in m['inputs_sha256']:additions.update({n:sha(ROOT/n) for n in browser_closure if n not in m['inputs_sha256']})
   if any(n.startswith('internal/metadata/') or n=='internal/areas/saved_maps_native_integration_test.go' or n=='scripts/dev/ci.py' for n in m['inputs_sha256']):additions.update({n:sha(ROOT/n) for n in native_closure if n not in m['inputs_sha256']})
   if any(n.startswith('internal/platform/database/') for n in m['inputs_sha256']) and migration not in m['inputs_sha256']:additions[migration]=sha(ROOT/migration)
   if not drift and not additions:continue
   if set(drift)-allowed or any(inputs.get(n)!=v['after'] for n,v in drift.items()) or any(inputs.get(n)!=h for n,h in additions.items()):raise ValueError('Unverified historical change '+wid)
   previous={}
   for n,v in drift.items():
    before=ROOT/base['previous_sources'][n]
    if sha(before)!=v['before']:raise ValueError('Missing original bytes '+n)
    previous[n]=str(before.relative_to(ROOT));artifacts[str(before.relative_to(ROOT))]=sha(before)
   historical=[]
   for item in m['artifacts']:
    target=ROOT/item['path']
    if sha(target)!=item['sha256']:
     if item['path'] not in base['previous_sources']:raise ValueError('Historical artifact drift '+item['path'])
     retained=ROOT/base['previous_sources'][item['path']]
     if sha(retained)!=item['sha256']:raise ValueError('Missing historical artifact bytes')
     item=dict(path=str(retained.relative_to(ROOT)),sha256=item['sha256'])
    historical.append(item)
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup);receipt=run/(wid+'-refresh.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=additions,exact_previous_sources=previous,scope=context,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**additions},'artifacts':[*historical,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(errors))
   refresh.append((row,path,updated))
 for p in [Path(__file__),ROOT/'scripts/implementation/verify_metadata_editor.py',ROOT/'docs/development/METADATA-EDITOR.md']:
  inputs[str(p.relative_to(ROOT))]=sha(p)
 for n,h in inputs.items():
  target=run/'source'/(n+'.snapshot' if n.endswith('.go') else n);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,target);artifacts[str(target.relative_to(ROOT))]=h
 # Keep first failures, cancellation and exact input bytes without rewriting them.
 failed_recorders=[p.parent for p in (ROOT/'evidence/P10/editor-acceptance').glob('*/failure.json')]
 for folder in [a.baseline,ROOT/'evidence/P10/editor-native-runs',ROOT/'evidence/P10/editor-browser-runs',ROOT/'evidence/P10/editor-verification',ROOT/'evidence/P10/editor-development',*failed_recorders]:
  for p in folder.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 # Failed browser wrappers retain the nested Playwright tree separately.
 for output in (ROOT/'evidence/P10/editor-browser-runs').glob('*/editor-browser.stdout'):
  try:rel=json.loads(output.read_text())['evidence']
  except (ValueError,KeyError):continue
  nested=(ROOT/rel).parent
  for p in nested.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 # Keep failed regression descendants, including the original search audit
 # failure, even when the successful retry lives in a different run tree.
 pending_reports=[];seen_failure_reports=set()
 for parent in (ROOT/'evidence/P10/editor-verification').glob('*/report.json'):
  d=json.loads(parent.read_text())
  if d.get('status')=='failed':pending_reports.extend(ROOT/rel for rel in d.get('reports',{}).values())
 while pending_reports:
  failed=pending_reports.pop().resolve()
  if failed in seen_failure_reports or not failed.is_file():continue
  seen_failure_reports.add(failed)
  data=json.loads(failed.read_text())
  if data.get('status')!='failed' and data.get('outcome')!='failed':continue
  for file in failed.parent.rglob('*'):
   if file.is_file() and file.name!='.DS_Store':artifacts[str(file.relative_to(ROOT))]=sha(file)
  for output in failed.parent.glob('*.stdout'):
   try:result=json.loads(output.read_text());rel=result.get('evidence') if isinstance(result,dict) else None
   except (ValueError,TypeError):continue
   if isinstance(rel,str) and rel.startswith('evidence/'):
    pending_reports.append(ROOT/(rel if rel.endswith('/report.json') else rel+'/report.json'))
 note='Verified P10-W03 maps-only metadata engineering: raw arbitrary JSON and optional typed template builder, immutable history, exact decimals/Unicode/presence, UTC effective dates, explicit complete replacement, separate current publisher approval and private draft corrections/withdrawal. Fourteen native inventories plus database/process restart, seventy metadata browser cells and all 650 affected browser cells pass with current CI/database/permission/control/area/road/lifecycle/packaging proof. Lost/cancelled response recovery and denied reads preserve drafts and exact mutation targets. Product routes remain unmounted; fixed-principal fixture publication is not an authenticated journey. Road/saved-route adapters and enrichment/rebinding, full original scenarios, source/India, devices and production remain open.'

 proof=dict(schema_version=1,id='P10-W03',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=min(d.get('started_at_utc',now) for d in reports.values()),finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,context,'The injected 401 and fixed publisher are transport/domain fixtures, not session expiry or reauthentication. Viewport/touch emulation is not physical-device acceptance. Full original scenario/unit acceptance remains open; no early lessons or new human resource. Publication approves only the entire record/template/subject-reference projection, never private area geometry or other records. Historical effective-time queries are not as-known-at queries.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 for row,path,m in refresh:write(path,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 target=ROOT/'evidence/P10/P10-W03/manifest.json';write(target,proof);maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P10-W03']=dict(id='P10-W03',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P10-W03');row.update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 state.update(active_unit_id='OG19',current_work_package_id='P10-W03',updated_at_utc=now,metadata_editor_evidence=dict(verification=str(a.verification.relative_to(ROOT)),acceptance=str(target.relative_to(ROOT))))
 cp.update(current_task_id='P10-W03',updated_at_utc=now,next_safe_action='Continue P10-W04 / OG21 saved-route identity, immutable selected-path revisions and path-specific annotations under the verified P10-W01/P09-W05 maps prerequisites. Read its owner and actual predecessor evidence first. Metadata road/saved-route adapters and enrichment remain with W04/W05; product identity/private/session integration remains deferred and source/corpus/language follow-up remains parked. This continuation starts no next package.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker);write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note));print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Compose current client proof and retain exact historical source/proof versions."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
sys.path.insert(0,str(ROOT/'scripts/workflows'))
from regress import success

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
NOTE='Verified P12-W05 English maps client engineering: keyboard region navigation and actual-store area import/edit/validation/save/export, labelled map controls, resize/DPR retention, reduced-motion/forced-colour/enlarged layout checks, bounded one-shot location uncertainty/age/cancellation/revocation, real WebGL loss/restore and unsupported-graphics retry with retained forms/results/drafts. Pinned Chromium/Firefox/WebKit and emulated mobile evidence does not establish physical-device, screen-reader, full authenticated product/source/India or production acceptance.'
NEXT='Continue P13-W01 / OG07 compatible release-set manifests and atomic active pointers using P04-W05/P10-W01 maps prerequisites. Read its owner and exact prerequisite evidence first. Keep identity/session, further languages/corpus/source follow-up and full original acceptance deferred; physical-device and real-source/operator gates remain open. No next package is started.'
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for name in ['baseline','matrix','regressions','workflows','visual','unit']:ap.add_argument('--'+name,type=Path,required=True)
 a=ap.parse_args();base=a.baseline.resolve();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');now=dt.datetime.now(dt.timezone.utc).isoformat();out=ROOT/'evidence/P12/compatibility-acceptance'/stamp;out.mkdir(parents=True)
 reports={};inputs={};artifacts={};browsers=[]
 def accept(path):
  path=path.resolve();rel=str(path.relative_to(ROOT))
  if rel in reports:return reports[rel]
  d=json.loads(path.read_text())
  if not success(d):raise ValueError('Unpassed report '+rel)
  reports[rel]=d;artifacts[rel]=sha(path)
  for n,h in d.get('inputs_sha256',{}).items():
   if sha(ROOT/n)!=h:raise ValueError('Current input drift '+rel+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Input skew '+n)
   inputs[n]=h
  for n,h in d.get('artifacts_sha256',{}).items():
   p=(path.parent/n).resolve();p.relative_to(ROOT)
   if sha(p)!=h:raise ValueError('Artifact drift '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
  if rel.startswith('evidence/P12/compatibility-runs/'):
   for n,h in d.get('binary_sha256',{}).items():
    binary=ROOT/'.tools/P10/editor-browser'/d['run_id']/n
    if sha(binary)!=h:raise ValueError('Native binary drift '+str(binary))
    artifacts[str(binary.relative_to(ROOT))]=h
  for n,h in d.get('build_sha256',{}).items():
   if sha(ROOT/n)!=h:raise ValueError('Build drift '+n)
   artifacts[n]=h
  def child(value):
   if isinstance(value,dict):
    for v in value.values():child(v)
   elif isinstance(value,list):
    for v in value:child(v)
   elif isinstance(value,str) and value.endswith('/report.json') and not Path(value).is_absolute():accept(ROOT/value)
  for key in ['reports','browser_report','rendered_report','routing_report','browser_reports','regression_browser_reports','browsers','ci_evidence']:
   if key in d:child(d[key])
  if 'stats' in d:
   stats=d['stats']
   if stats.get('expected',0)==0 or any(stats.get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('Incomplete browser inventory '+rel)
   browsers.append(dict(report=rel,cells=stats['expected'],selection=d.get('selection',{})))
  return d
 matrix=accept(a.matrix);reg=accept(a.regressions);workflow=accept(a.workflows);accept(a.visual);accept(a.unit)
 if set(matrix.get('reports',{}))!={'root','subpath'} or set(workflow.get('reports',{}))!={'root','subpath'}:raise ValueError('Missing base path')
 compatibility=[x for x in browsers if '/compatibility-browser/' in x['report']]
 projects={'chromium-desktop','firefox-desktop','webkit-desktop','chromium-android-emulated','webkit-ios-emulated'}
 if len(compatibility)!=2 or {x['selection'].get('base') for x in compatibility}!={'/','/maps-service/'} or any(x['cells']!=55 or x['selection'].get('grep') or x['selection'].get('kind')!='fresh_current_inventory' or set(x['selection'].get('projects',[]))!=projects for x in compatibility):raise ValueError('Missing full compatibility project/base inventory')
 required={'saved-native','area-native','map-root','map-subpath','postal-root','postal-subpath','search-directions','editor-root','editor-subpath','saved-root','saved-subpath','metadata-root','metadata-subpath','foundation','lifecycle','packaging'}
 if not required.issubset(reg.get('reports',{})):raise ValueError('Missing required regression')
 if sum(x['cells'] for x in browsers)!=920:raise ValueError('Current compatibility/workflow/shared inventory does not total 920 cells')
 old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text());baseline=json.loads((base/'report.json').read_text());state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 if set(state['scenarios'])!=set(old['scenarios']):raise ValueError('Original scenario inventory changed')
 bookkeeping=[]
 for cid,row in state['scenarios'].items():
  previous=old['scenarios'][cid]
  if row==previous:continue
  manifest=json.loads((ROOT/row['evidence_path']).read_text())
  if 'input_sha256' in previous or row!={**previous,'input_sha256':manifest['inputs_sha256']}:raise ValueError('Original scenario changed '+cid)
  bookkeeping.append(cid)
 if cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Active resource changed')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=baseline['inputs_sha256'][n]:raise ValueError('Original source changed')
  inputs[n]=sha(ROOT/n)
 supplemental_before={'tests/e2e/directions/routes.spec.ts':ROOT/'evidence/P12/compatibility-directions-capture/20261022T095037.277208Z/routes.spec.ts.snapshot'}
 failed_capture=json.loads((ROOT/'evidence/P09/directions-browser/20261022T094839.352339Z/report.json').read_text())
 for n,p in supplemental_before.items():
  if sha(p)!=failed_capture['inputs_sha256'][n]:raise ValueError('Unverified supplemental before-source '+n)
 def before_source(n):return supplemental_before[n] if n in supplemental_before else base/'inputs'/n
 before_hashes={**baseline['inputs_sha256'],**{n:sha(p) for n,p in supplemental_before.items()}}
 changed=['Makefile','scripts/mapexperience/probe.py','scripts/implementation/probe_metadata_browser.py','apps/web/src/map/Workspace.tsx','apps/web/src/map/workspace.css','apps/web/src/areas/AreaStudio.tsx','tests/e2e/mapexperience/workspace.spec.ts','tests/e2e/directions/routes.spec.ts']
 for n in changed:
  previous=before_source(n)
  if sha(previous)!=before_hashes[n]:raise ValueError('Changed baseline '+n)
  diff=out/(n.replace('/','__')+'.diff');diff.write_text(''.join(difflib.unified_diff(previous.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' previous',tofile=n+' current')));artifacts[str(diff.relative_to(ROOT))]=sha(diff)
 context='P12-W05 changes the configured client accessibility/location/graphics/resize paths, initializes selected-ring coordinates before edits, and adds an optional compatibility suite selection to existing owned runners. Current semantic browser regressions, native fixture stores, CI/lifecycle/packaging support these shared-source continuations. The granted-location regression fixture declares its synthetic receipt timestamp after a raw Firefox override arrived nearly 24 hours ahead of the page clock; raw values and the unchanged freshness rejection are retained. Native device timestamp behavior is not certified. Directions capture observes a clone of the current browser fetch response after immediate protocol reads still lost bodies; no request/response replacement or replay occurs. Unchanged credential/order/geometry and native cancellation assertions and first capture failures are retained. New imports are included in dependency closure. Exact original proof/source versions remain retained; their original native/source/ACL/device/production scope is unchanged. No historical native execution or full scenario pass is inferred.'
 pending=[]
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not row.get('evidence_path') or not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if set(drift)-set(changed):raise ValueError('Unverified historical drift '+wid+' '+str(set(drift)-set(changed)))
   add={}
   if 'apps/web/src/map/Workspace.tsx' in m['inputs_sha256']:
    add['apps/web/src/map/location.ts']=sha(ROOT/'apps/web/src/map/location.ts')
   add={n:h for n,h in add.items() if n not in m['inputs_sha256']}
   if not drift and not add:continue
   for n,v in drift.items():
    if sha(before_source(n))!=v['before']:raise ValueError('Wrong historical source '+wid+' '+n)
   preserved=[];relocations=[]
   for artifact in m['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:
     n=artifact['path'];previous=before_source(n)
     if n not in changed or sha(previous)!=artifact['sha256']:raise ValueError('Unpreserved historical artifact '+wid+' '+n)
     relocations.append(dict(previous_path=n,preserved_path=str(previous.relative_to(ROOT)),sha256=artifact['sha256']));artifact=dict(path=str(previous.relative_to(ROOT)),sha256=artifact['sha256'])
    preserved.append(artifact)
   backup=out/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=out/(wid+'-continuation.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=add,historical_artifact_relocations=relocations,reports=list(reports),scope=context))
   m={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**add},'artifacts':[*preserved,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if errors:=evidence_errors(ROOT,m,m['inputs_sha256']):raise ValueError(wid+str(errors))
   pending.append((row,path,m))
 for p in [*list((ROOT/'scripts/compatibility').glob('*.py')),ROOT/'scripts/workflows/fixtures.py',ROOT/'tests/e2e/compatibility.config.ts',*list((ROOT/'tests/e2e/compatibility').glob('*.ts')),ROOT/'tests/map/location.test.mjs',ROOT/'Makefile',ROOT/'docs/development/CLIENT-COMPATIBILITY.md']:
  inputs[str(p.relative_to(ROOT))]=sha(p)
 historical_folders=[ROOT/'evidence/P12'/folder for folder in ['compatibility-runs','compatibility-browser','compatibility-matrix','compatibility-resume','compatibility-validation','compatibility-focus-adjustment','compatibility-pitfalls-review','compatibility-coordinate-initialization','compatibility-capture-adjustment','compatibility-render-diagnostic','compatibility-overlay-review','compatibility-resize-regression','compatibility-location-platform','compatibility-directions-capture','compatibility-host-pressure','compatibility-record-preflight','workflow-runs','workflow-browser','workflow-matrix','workflow-regressions']]+[ROOT/'evidence/P06/map-runs',ROOT/'evidence/P07/explorer-fixture-runs',ROOT/'evidence/P07/explorer-runs',ROOT/'evidence/P09/directions-runs',ROOT/'evidence/P09/directions-browser',ROOT/'evidence/P11/ui-runs',ROOT/'evidence/P11/search-browser']
 for folder in historical_folders:
  for p in folder.glob('*/report.json'):
   if p.parent.name<base.name:continue
   d=json.loads(p.read_text());artifacts[str(p.relative_to(ROOT))]=sha(p)
   for n,h in d.get('artifacts_sha256',{}).items():
    q=(p.parent/n).resolve();q.relative_to(ROOT)
    if sha(q)!=h:raise ValueError('Failed/partial artifact drift '+str(q))
    artifacts[str(q.relative_to(ROOT))]=h
 for p in base.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for n,h in inputs.items():
  if n.startswith(('apps/web/src/','tests/e2e/compatibility','scripts/compatibility/')) or n in ['tests/e2e/mapexperience/workspace.spec.ts','tests/e2e/directions/routes.spec.ts']:
   p=out/'source'/(n+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 limits=[context,'English only; language/corpus/source follow-up remains parked.','Public search/postal/directions replay verifies rendered interaction/recovery, not a fresh native-engine calculation. Private mutation uses actual isolated stores with fixed principals; product routes remain unmounted.','Geolocation/permission/GPU failure injection uses platform APIs, not application-state injection. Real extension loss/restoration is measured only on the pinned automated browsers.','DPR/viewport/touch emulation, enlarged CSS layout and forced colours do not establish physical mobile GPU/touch/performance, real browser zoom or screen-reader usability.','All six full original OG25 scenarios remain open; authenticated/product, source/India/operator and production gates remain open. No whole-unit lessons file is due.']
 proof=dict(schema_version=1,id='P12-W05',status='passed',scope=NOTE,command=[sys.executable,*sys.argv],started_at_utc=matrix['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limits)
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 for row,path,m in pending:write(path,m);row['input_sha256']=m['inputs_sha256']
 target=ROOT/'evidence/P12/P12-W05/manifest.json';write(target,proof);maps=dict(status='verified',scope=NOTE,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P12-W05']=dict(id='P12-W05',status='in_progress',maps_implementation=maps,evidence_path=str(target.relative_to(ROOT)),input_sha256=inputs,evidence=[str(target.relative_to(ROOT))])
 row=next(x for x in tracker['work_packages'] if x['id']=='P12-W05');row.update(status='in_progress',execution_note=NOTE,maps_implementation=maps,last_validated_at_utc=now)
 next(x for x in tracker['implementation_units'] if x['id']=='OG25')['status']='in_progress'
 state.update(active_unit_id='OG25',current_work_package_id='P12-W05',updated_at_utc=now,compatibility_evidence=dict(matrix=str(a.matrix.relative_to(ROOT)) if a.matrix.is_absolute() else str(a.matrix),regressions=str(a.regressions),manifest=str(target.relative_to(ROOT))))
 cp.update(current_task_id='P12-W05',updated_at_utc=now,next_safe_action=NEXT)
 if not any(x.get('unit_id')=='OG25' for x in state['human_responsibilities']):state['human_responsibilities'].append(dict(unit_id='OG25',status='open',path='phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/HumanResponsibility/human-responsibility.md',note='No immediate upload needed. Physical Android/iOS and assistive-technology evidence missing; receipt and validation remain separate.'))
 owner='phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/HumanResponsibility/'
 for item in state['human_responsibilities']:
  if item.get('unit_id')=='OG25':item.update(checklist_path=owner+'checklist.md',resources_directory=owner+'resources')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(out/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),predecessor_proofs_versioned=len(pending),verified_additive_scenario_input_bookkeeping=bookkeeping,browser_inventories=browsers,browser_cells=sum(x['cells'] for x in browsers),reports=list(reports),scope=NOTE));print(json.dumps(dict(status='passed',evidence=str((out/'receipt.json').relative_to(ROOT)),versioned=len(pending),browser_cells=sum(x['cells'] for x in browsers)),indent=2))
if __name__=='__main__':main()

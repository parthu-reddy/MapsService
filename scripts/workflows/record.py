#!/usr/bin/env python3
"""Version shared proof and record the verified P12-W01 maps integration slice."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
from regress import success

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--workflow',type=Path,action='append',required=True);ap.add_argument('--regressions',type=Path,required=True);ap.add_argument('--matrix',type=Path,required=True);ap.add_argument('--fixtures',type=Path,required=True);ap.add_argument('--visual',type=Path,required=True);ap.add_argument('--capture-adjustment',type=Path);ap.add_argument('--capture',type=Path,action='append',default=[]);a=ap.parse_args();baseline=a.baseline.resolve()
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P12/workflow-acceptance'/rid;run.mkdir(parents=True)
 inputs={};artifacts={};reports={};browser=[];original=json.loads((baseline/'receipt.json').read_text());recovered=json.loads((baseline/'recovered-sources.json').read_text())
 capture_old=None
 if a.capture_adjustment:
  capture_old=a.capture_adjustment.resolve()/'before.ts'
  before=capture_old.read_text();after=(ROOT/'tests/e2e/workflows/flows.spec.ts').read_text()
  old="await page.getByRole('region',{name:'Saved routes'}).screenshot({path:info.outputPath('saved-path.png'),animations:'disabled'});"
  new="await page.getByLabel('Saved route reference',{exact:true}).scrollIntoViewIfNeeded();await page.screenshot({path:info.outputPath('saved-path.png'),animations:'disabled',fullPage:false});"
  if after!=before.replace(old,new) or before==after:raise ValueError('Capture adjustment changed application assertions')
  artifacts[str(capture_old.relative_to(ROOT))]=sha(capture_old)
 def accept(path,required=True):
  path=path.resolve();rel=str(path.relative_to(ROOT))
  if rel in reports:return reports[rel]
  d=json.loads(path.read_text())
  if required and not success(d):raise ValueError('Unpassed report '+rel)
  reports[rel]=d;artifacts[rel]=sha(path)
  for n,h in d.get('inputs_sha256',{}).items():
   current=sha(ROOT/n)
   if current!=h:
    if not(capture_old and n=='tests/e2e/workflows/flows.spec.ts' and sha(capture_old)==h):raise ValueError('Current report source drift '+rel+' '+n)
   if n in inputs and inputs[n]!=current:raise ValueError('Input composition skew '+n)
   inputs[n]=current
  for n,h in d.get('artifacts_sha256',{}).items():
   p=(path.parent/n).resolve();p.relative_to(ROOT)
   if sha(p)!=h:raise ValueError('Changed report artifact '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
  for n,h in d.get('build_sha256',{}).items():
   p=ROOT/n
   if sha(p)!=h:raise ValueError('Changed served build '+n)
   artifacts[n]=h
  def children(v):
   if isinstance(v,dict):
    for x in v.values():children(x)
   elif isinstance(v,list):
    for x in v:children(x)
   elif isinstance(v,str) and v.endswith('/report.json') and not Path(v).is_absolute() and (ROOT/v).is_file():accept(ROOT/v)
  # Follow explicit child inventories; historical archive/source references keep
  # their scope and are not counted as additional current browser invocations.
  for key in ['reports','browser_report','rendered_report','routing_report','browser_reports','regression_browser_reports','browsers']:
   if key in d:children(d[key])
  if 'stats' in d:
   stats=d['stats']
   if any(stats.get(k) for k in ['skipped','unexpected','flaky']) or stats.get('expected',0)==0:raise ValueError('Incomplete browser inventory '+rel)
   browser.append(dict(report=rel,passed=stats['expected'],selection=d.get('selection'),scope=d.get('scope')))
  return d
 matrix=accept(a.matrix)
 if set(matrix.get('reports',{}))!={'root','subpath'} or set(matrix['reports'].values())!={str(p.resolve().relative_to(ROOT)) for p in a.workflow}:raise ValueError('Workflow matrix roots differ')
 workflow=[]
 for p in a.workflow:
  d=accept(p);workflow.append(d)
  if set(d.get('integration_cases_passed',[]))!={'SavedMapsTransportCanonicalAckAndNonOwnerDenial','WorkflowReadReauthorizesAndPreservesPath','WorkflowArchivedPathReadAndAnonymousDenial'}:raise ValueError('Incomplete current workflow native inventory')
  runtime=ROOT/'.tools/P10/editor-browser'/d['run_id']
  for n,h in d['binary_sha256'].items():
   if sha(runtime/n)!=h:raise ValueError('Workflow binary drift '+n)
   artifacts[str((runtime/n).relative_to(ROOT))]=h
 if len(workflow)!=2:raise ValueError('Root and subpath workflow proof required')
 regression=accept(a.regressions)
 required={'ci','saved-native','area-native','map-root','map-subpath','postal-root','postal-subpath','search-directions','editor-root','editor-subpath','saved-root','saved-subpath','metadata-root','metadata-subpath','foundation','lifecycle','packaging'}
 if set(regression['reports'])!=required:raise ValueError('Missing current regression gate')
 accept(a.fixtures);accept(a.visual)
 for p in a.capture:accept(p)
 roots=[x for x in browser if x['report'].startswith('evidence/P12/workflow-browser') and x['passed']==35]
 shared=[x for x in browser if not x['report'].startswith('evidence/P12/workflow-browser')]
 if len(roots)!=2 or sum(x['passed'] for x in shared)!=740:raise ValueError('Browser workload differs: '+str(browser))
 write(run/'browser-inventory.json',dict(status='passed',workflow_cells=70,shared_cells=740,inventories=browser,capture_only_continuation=bool(capture_old),scope='810 current semantic browser cells. Capture-only selective repetitions do not increase unique coverage. Mobile projects are emulation; public workflow replay is not a fresh native public calculation.'))
 artifacts[str((run/'browser-inventory.json').relative_to(ROOT))]=sha(run/'browser-inventory.json')
 # Pure contract tests and complete runtime/fixture closure remain explicit.
 for folder in ['scripts/workflows','tests/map']:
  for p in (ROOT/folder).glob('*'):
   if p.is_file():inputs[str(p.relative_to(ROOT))]=sha(p)
 for n in ['Makefile','docs/development/MAP-WORKFLOWS.md','tests/fixtures/workflows/replay.json','tests/fixtures/savedroutes/native-directions.json']:
  inputs[n]=sha(ROOT/n)
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=original['inputs_sha256'][n]:raise ValueError('Original source drift')
  inputs[n]=sha(ROOT/n)
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text());oldstate=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text())
 if state['scenarios']!=oldstate['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/release/resource drift')
 allowed={'Makefile','apps/web/src/map/model.ts','apps/web/src/map/Workspace.tsx','apps/web/src/map/SearchPanel.tsx','apps/web/src/map/PostalExplorer.tsx','apps/web/src/map/discovery.ts','apps/web/src/map/workspace.css','apps/web/src/areas/useSavedAreas.tsx','scripts/mapexperience/probe.py','scripts/implementation/probe_metadata_browser.py','internal/areas/saved_maps_native_integration_test.go','tests/e2e/serve-workspace.mjs','tests/e2e/search/search.spec.ts','tests/e2e/savedareas/saved.spec.ts','scripts/implementation/probe_repository_hygiene.py'}
 def prior(n,h):
  p=baseline/n
  if p.is_file() and sha(p)==h:return p
  if n in recovered and recovered[n]['sha256']==h:return ROOT/recovered[n]['path']
  if n=='scripts/implementation/probe_repository_hygiene.py':
   p=ROOT/'evidence/P12/packaging-budget-fix/20261022T011456.230588Z/before.py'
   if sha(p)==h:return p
  raise ValueError('Missing exact previous source '+n)
 context='P12-W01 integrates stable public view selections and per-tab references, release-checked rehydration, PIN-to-boundary navigation and current-authority read-only saved paths with permitted path-specific metadata. Existing private stores and service mounts are unchanged. New sources/fixture hooks and shared composition are supported by current native/CI and 810 semantic browser cells; historical proof versions and original scenario outcomes remain preserved. Public workflow replay keeps its historical native scope. Creating live saved paths, actual-engine road selection, authenticated product/session, full original/source/India/physical-device/production acceptance remain open.'
 refresh=[];now=dt.datetime.now(dt.timezone.utc).isoformat()
 newweb=[str(p.relative_to(ROOT)) for p in (ROOT/'apps/web/src/map').glob('*') if p.is_file() and str(p.relative_to(ROOT)) not in original['inputs_sha256']]
 nativeclosure=[str(p.relative_to(ROOT)) for f in ['savedroutes','routinggraph'] for p in (ROOT/'internal'/f).glob('*.go')]+['internal/areas/workflows_native_integration_test.go']
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h};add={}
   if any(n.startswith('apps/web/src/') for n in m['inputs_sha256']):add.update({n:inputs[n] for n in newweb if n not in m['inputs_sha256']})
   if 'scripts/dev/ci.py' in m['inputs_sha256'] or any(n.startswith('internal/areas/') for n in m['inputs_sha256']):add.update({n:inputs[n] for n in nativeclosure if n not in m['inputs_sha256']})
   if not drift and not add:continue
   if set(drift)-allowed or any(inputs.get(n)!=v['after'] for n,v in drift.items()):raise ValueError('Unverified predecessor drift '+wid+' '+str(set(drift)-allowed))
   oldpaths={n:str(prior(n,v['before']).relative_to(ROOT)) for n,v in drift.items()}
   for item in m['artifacts']:
    if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('Historical artifact drift '+wid+' '+item['path'])
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=run/(wid+'-refresh.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=add,exact_previous_sources=oldpaths,scope=context,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**add},'artifacts':[*m['artifacts'],*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(errors))
   refresh.append((row,path,updated))
 # Keep exact current code bytes and the whole attempt interval independently
 # from accepted report roots; failures never become passing acceptance inputs.
 for n,h in inputs.items():
  p=run/'source'/(n+'.snapshot' if n.endswith('.go') else n);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 for folder in ['workflow-runs','workflow-browser','workflow-matrix','workflow-regressions']:
  for parent in (ROOT/'evidence/P12'/folder).glob('*/report.json'):
   if parent.parent.name<baseline.name:continue
   for p in parent.parent.rglob('*'):
    if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 for p in baseline.rglob('*'):
  if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 # These are historical observations, not accepted current report roots. Keep
 # the original failures and before/diff packets hash-pinned beside current proof.
 historical=['evidence/P06/map-runs/20261021T231805.792706Z','evidence/P11/ui-runs/20261021T235641.509477Z','evidence/P11/search-browser/20261021T235754.219452Z','evidence/P09/directions-runs/20261021T235726.018323Z','evidence/P08/editor-browser-runs/20261022T003434.511526Z','evidence/P08/saved-runs/20261022T003359.333163Z','evidence/P03/repository-hygiene/20261022T010805.576199Z']
 for folder in ['capture-adjustment','tile-restoration-fix','area-restoration-target-fix','search-audit-fix','saved-contract-update','packaging-budget-fix','packaging-guard-measurement']:
  historical.extend(str(p.relative_to(ROOT)) for p in (ROOT/'evidence/P12'/folder).iterdir() if p.is_dir())
 for folder in historical:
  parent=ROOT/folder
  if not parent.is_dir():raise ValueError('Missing historical failure packet '+folder)
  for p in parent.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 history=run/'historical-attempts.json';write(history,dict(status='retained_historical_attempts',paths=historical,scope='Failed and correction packets preserve their original source and outcome. They are excluded from current passing browser/native counts.'))
 artifacts[str(history.relative_to(ROOT))]=sha(history)
 note='Verified P12-W01 maps integration slice: bounded public view links and selected search/PIN/tile release identities, road/POI/highway/corner presentation state, current-source reload/style/retry rehydration, PIN search-to-boundary navigation, private area references without draft replacement, and current-authority read-only immutable saved paths with permitted exact-value metadata inspection. Current native stores, CI, required regressions and 810 semantic browser cells pass. Product identity/session mounting, live saved-path creation/road-catalog bridging, complete original scenarios, source/India/device/production acceptance remain open.'
 proof=dict(schema_version=1,id='P12-W01',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=dt.datetime.strptime(baseline.name,'%Y%m%dT%H%M%S.%fZ').replace(tzinfo=dt.timezone.utc).isoformat(),finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[context,'Current workflow public responses replay hash-attributed retained native captures; fixed principals and owned fixtures are not authenticated product journeys. Physical devices and source admission remain open. Whole-unit lessons are not due.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 target=ROOT/'evidence/P12/P12-W01/manifest.json'
 if target.exists():raise ValueError('Canonical proof exists; version it explicitly before replacement')
 for row,path,m in refresh:write(path,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 write(target,proof);maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P12-W01']=dict(id='P12-W01',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 next(w for w in tracker['work_packages'] if w['id']=='P12-W01').update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 next(u for u in tracker['implementation_units'] if u['id']=='OG24').update(status='in_progress')
 state.update(active_unit_id='OG24',current_work_package_id='P12-W01',updated_at_utc=now,workflow_evidence=dict(acceptance=str(target.relative_to(ROOT)),regressions=str(a.regressions.resolve().relative_to(ROOT)),workflows=[str(p.resolve().relative_to(ROOT)) for p in a.workflow]))
 cp.update(current_task_id='P12-W01',updated_at_utc=now,next_safe_action='Continue P12-W03 / OG17 bounded routing analyses under the verified P09-W04 maps prerequisite after reading its owner, contracts and exact native evidence. P12-W02 remains source-gated by P04-W06 and G-DEM-SOURCE; do not activate terrain or imagery. Keep identity/session and source/corpus/language follow-up deferred. Full original/authenticated/source/device/production acceptance remains open. No next package is started.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note));print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as exc:
  import traceback
  failed=ROOT/'evidence/P12/workflow-recorder-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');failed.mkdir(parents=True);shutil.copyfile(__file__,failed/'record.py');write(failed/'failure.json',dict(status='failed',command=[sys.executable,*sys.argv],error=type(exc).__name__+': '+str(exc),traceback=traceback.format_exc()));raise

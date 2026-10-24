#!/usr/bin/env python3
"""Record P10-W05 maps engineering with exact prior proof continuations."""
from pathlib import Path
import argparse,datetime as dt,difflib,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
CACHE={}
def sha(p):
 p=p.resolve();st=p.stat();key=(str(p),st.st_mtime_ns,st.st_size)
 if key not in CACHE:CACHE[key]=hashlib.sha256(p.read_bytes()).hexdigest()
 return CACHE[key]
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def children(d):
 nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
 return [n for n in [d.get('browser_report'),d.get('routing_report'),d.get('rendered_report'),*d.get('browser_reports',[]),*d.get('regression_browser_reports',[]),*nested.values()] if isinstance(n,str)]
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for k in ['native','regressions','verification','baseline','review','visual']:ap.add_argument('--'+k,required=True,type=Path)
 a=ap.parse_args()
 for k in vars(a):setattr(a,k,getattr(a,k).resolve())
 run=ROOT/'evidence/P10/enrichment-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 reports={};inputs={};artifacts={};queue=[a.native,a.regressions,a.verification]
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
  queue.extend(ROOT/(n if n.endswith('/report.json') else n+'/report.json') for n in children(d))
 verification=reports[str(a.verification.relative_to(ROOT))]
 for name,count in [('metadata-root',45),('metadata-subpath',45),('saved-root',60),('saved-subpath',60),('editor-root',50),('editor-subpath',50),('map-root',60),('map-subpath',60),('postal-root',40),('postal-subpath',40)]:
  parent=reports[verification['reports'][name]];child=parent.get('browser_report') or parent.get('rendered_report');d=reports[child] if child else parent
  if d.get('stats',{}).get('expected')!=count:raise ValueError('Incomplete '+name)
 browsers=[(n,d) for n,d in reports.items() if 'stats'in d and 'selection'in d]
 if any(any(d['stats'].get(k) for k in ['skipped','unexpected','flaky']) for _,d in browsers):raise ValueError('Incomplete browser result')
 if not any(d.get('stats',{}).get('expected')==70 and d.get('selection',{}).get('kind')=='full_foundation_inventory' for d in reports.values()):raise ValueError('Missing foundation inventory')
 for prefix in ['evidence/P09/directions-browser/','evidence/P11/search-browser/']:
  found=[d for n,d in browsers if n.startswith(prefix)]
  if len(found)!=2 or any(d['stats']['expected']!=40 for d in found):raise ValueError('Missing search/directions matrix')
 native=reports[str(a.native.relative_to(ROOT))];roads=reports[native['reports']['roads']];saved=reports[native['reports']['saved']]
 if len(roads.get('integration_cases_passed',[]))!=14 or not roads.get('restart_recovery_passed') or len(saved.get('integration_cases_passed',[]))!=14 or not saved.get('restart_recovery_passed'):raise ValueError('Missing native enrichment inventory')
 for kind,d in [('roads',roads),('saved-routes',saved)]:
  for name,h in d['binary_sha256'].items():
   p=ROOT/'.tools/P10'/kind/d['run_id']/name
   if sha(p)!=h:raise ValueError('Native binary drift '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
 regression=reports[str(a.regressions.relative_to(ROOT))]
 if set(regression['reports'])!={'database','ci','permissions','controls','metadata','areas','lifecycle','packaging'}:raise ValueError('Missing native regression gate')
 visual=json.loads(a.visual.read_text())
 if visual['status']!='passed' or len(visual['reviewed_images'])<3:raise ValueError('Missing visual review')
 artifacts[str(a.visual.relative_to(ROOT))]=sha(a.visual)
 for n,h in visual['artifacts_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('Visual image drift')
  artifacts[n]=h
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text());base=json.loads((a.baseline/'receipt.json').read_text());old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text());review=json.loads(a.review.read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/release/resource drift')
 if review['missing']:raise ValueError('Missing original input bytes')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=base['inputs_sha256'][n]:raise ValueError('Original source drift')
  inputs[n]=sha(ROOT/n)
 now=dt.datetime.now(dt.timezone.utc).isoformat()
 context='P10-W05 adds routing-owned immutable descriptive road metadata in migration 0019, bounded post-calculation area/road/saved-path projections with a second saved-path authority lock held through projection and an unmounted inspection transport with inert product UI. Migrations 0001–0018, existing authority rules and default service mounting are unchanged. Existing changes are limited to two migration test catalogues, Makefile, owned native/browser fixtures and their runners, the area metadata hook and route inspector integration. Current native/CI/database/permission/control/area/lifecycle/packaging and 740 browser cells support the composition; historical scenarios retain their scope. Exact original inputs, reviewed diffs and previous proof versions remain retained. No full actual-engine/private/session/source/India/device/production acceptance is inferred.'
 allowed={'internal/platform/database/native_integration_test.go','internal/platform/database/database_test.go','Makefile','apps/web/src/map/RoutePanel.tsx','internal/savedroutes/native_integration_test.go','scripts/mapexperience/probe.py','tests/e2e/serve-workspace.mjs','apps/web/src/metadata/useMetadata.tsx','internal/areas/saved_maps_native_integration_test.go','scripts/implementation/probe_roads.py','internal/roads/native_integration_test.go','tests/e2e/metadata/metadata.spec.ts','scripts/implementation/probe_metadata_browser.py','scripts/implementation/probe_saved_routes.py'}
 if set(review['changed'])!=allowed:raise ValueError('Unexpected historical change set')
 def prior(n,h):
  p=ROOT/review['exact_previous_sources'][n+'|'+h]
  if sha(p)!=h:raise ValueError('Prior bytes drift '+n)
  return p
 inputs['Makefile']=sha(ROOT/'Makefile')
 prior_make=ROOT/base['previous_sources']['Makefile']
 if (ROOT/'Makefile').read_text()!=prior_make.read_text()+'\n.PHONY: enrichment-test\nenrichment-test:\n\t$(PYTHON) scripts/implementation/probe_enrichment.py\n':raise ValueError('Unexpected Makefile edit')
 for n,hashes in review['changed'].items():
  if inputs.get(n)!=sha(ROOT/n):raise ValueError('Unverified existing change '+n)
  for h in hashes:
   p=prior(n,h);diff=run/'reviewed-diffs'/(n+'.diff');diff.parent.mkdir(parents=True,exist_ok=True);diff.write_text(''.join(difflib.unified_diff(p.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' prior',tofile=n+' current')));artifacts[str(diff.relative_to(ROOT))]=sha(diff)
 inputs['Makefile']=sha(ROOT/'Makefile')
 native_closure=[str(p.relative_to(ROOT)) for f in ['internal/metadata','internal/roads','internal/savedroutes','internal/inspection'] for p in (ROOT/f).glob('*.go')]
 browser_closure=['apps/web/src/metadata/Inspector.tsx'];migration='internal/platform/database/sql/migrations/0019_road_metadata.sql';refresh=[]
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status')in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h};additions={}
   if any(n.startswith(('internal/metadata/','internal/roads/','internal/savedroutes/')) or n=='internal/areas/saved_maps_native_integration_test.go' or n=='scripts/dev/ci.py' for n in m['inputs_sha256']):additions.update({n:sha(ROOT/n) for n in native_closure if n not in m['inputs_sha256']})
   if any(n.startswith('apps/web/src/') for n in m['inputs_sha256']):additions.update({n:sha(ROOT/n) for n in browser_closure if n not in m['inputs_sha256']})
   if any(n.startswith('internal/platform/database/') for n in m['inputs_sha256']) and migration not in m['inputs_sha256']:additions[migration]=sha(ROOT/migration)
   if not drift and not additions:continue
   if set(drift)-allowed or any(inputs.get(n)!=v['after'] for n,v in drift.items()) or any(inputs.get(n)!=h for n,h in additions.items()):raise ValueError('Unverified proof continuation '+wid)
   previous={n:str(prior(n,v['before']).relative_to(ROOT)) for n,v in drift.items()}
   historical=[]
   for item in m['artifacts']:
    if sha(ROOT/item['path'])!=item['sha256']:raise ValueError('Historical artifact drift '+item['path'])
    historical.append(item)
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup);receipt=run/(wid+'-refresh.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=additions,exact_previous_sources=previous,scope=context,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**additions},'artifacts':[*historical,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(errors))
   refresh.append((row,path,updated))
 for p in [Path(__file__),ROOT/'docs/development/METADATA-ENRICHMENT.md',ROOT/'scripts/implementation/regress_enrichment.py',ROOT/'scripts/implementation/probe_enrichment.py',ROOT/'scripts/implementation/verify_enrichment.py']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for n,h in inputs.items():
  target=run/'source'/(n+'.snapshot' if n.endswith('.go') else n);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,target);artifacts[str(target.relative_to(ROOT))]=h
 # Keep this turn's first failures and their complete nested browser trees.
 for parent in (ROOT/'evidence/P10/editor-browser-runs').glob('*/report.json'):
  if parent.parent.name<a.baseline.name:continue
  for p in parent.parent.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
  out=parent.parent/'editor-browser.stdout'
  if out.exists():
   try:d=json.loads(out.read_text());nested=(ROOT/d['evidence']).parent
   except (ValueError,KeyError):continue
   for p in nested.rglob('*'):
    if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 for folder in ['enrichment-verification','enrichment-regressions','enrichment-native','enrichment-recorder-failures']:
  for p in (ROOT/'evidence/P10'/folder).rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 failure_queue=[];seen_failed=set()
 for folder in ['enrichment-verification','enrichment-regressions','enrichment-native']:
  for p in (ROOT/'evidence/P10'/folder).glob('*/report.json'):
   d=json.loads(p.read_text())
   if d.get('status')=='failed':failure_queue.extend(ROOT/(n if n.endswith('/report.json') else n+'/report.json') for n in children(d))
 while failure_queue:
  p=failure_queue.pop().resolve()
  if p in seen_failed or not p.exists():continue
  seen_failed.add(p);d=json.loads(p.read_text())
  if d.get('status')!='failed' and d.get('passed') is not False and not str(d.get('outcome','')).startswith('failed'):continue
  for f in p.parent.rglob('*'):
   if f.is_file() and f.name!='.DS_Store':artifacts[str(f.relative_to(ROOT))]=sha(f)
  failure_queue.extend(ROOT/(n if n.endswith('/report.json') else n+'/report.json') for n in children(d))
 for p in a.baseline.rglob('*'):
  if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 artifacts[str(a.review.relative_to(ROOT))]=sha(a.review)
 note='Verified P10-W05 maps-only metadata enrichment: current published area/road snapshots and current-authority saved-path notes, exact graph/profile/catalog/directional intervals, record/occurrence deduplication, contradictory provenance retained, effective dates, bounded batch pages/bytes and cancellation. Descriptive fields leave paths/ETA unchanged. Separate routing publication and private corrections/withdrawal use immutable revisions and atomic authority/audit/outbox. HMAC inspection continuations reauthorize each request; generic UI preserves exact numeric tokens, renders strings inertly, clears denied/cancelled selections and ignores late responses. Fourteen road and fourteen saved-route native inventories with prerequisite restart, actual pinned-path/publication HTTP barrier, maximum 128-span measurement, required native/CI/database regressions and 740 browser cells pass. Product inspection routes remain unmounted. Actual-engine path/catalog bridging, private road/area enrichment and routing templates, authenticated product/session, full original scenarios, source/India, physical devices and production remain open.'
 proof=dict(schema_version=1,id='P10-W05',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=min(d.get('started_at_utc',now) for d in reports.values()),finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,context,'Road/saved-route enrichment is native/domain and owned transport evidence, not a mounted actual-engine authenticated journey. The rendered area fixture uses a fixed publisher. A five-second/262144-byte fixture limit is not production capacity. Private cached geometry is independently reauthorized before saved-note projection; bytes already delivered cannot be recalled. Default product routes remain unmounted; private road/area draft previews remain editor-only. Original scenario statuses stay unchanged. No new human resource or whole-unit lessons file is due.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 # All preparation and validation finishes before replacing any canonical proof.
 for row,path,m in refresh:write(path,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 target=ROOT/'evidence/P10/P10-W05/manifest.json';write(target,proof);maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P10-W05']=dict(id='P10-W05',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P10-W05');row.update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 next(u for u in tracker['implementation_units'] if u['id']=='OG22')['status']='in_progress'
 state.update(active_unit_id='OG22',current_work_package_id='P10-W05',updated_at_utc=now,metadata_enrichment_evidence=dict(native=str(a.native.relative_to(ROOT)),regressions=str(a.regressions.relative_to(ROOT)),verification=str(a.verification.relative_to(ROOT)),acceptance=str(target.relative_to(ROOT))))
 cp.update(current_task_id='P10-W05',updated_at_utc=now,next_safe_action='Continue P10-W06 / OG22 correction/revocation, graph rebinding and metadata import/export engineering under the verified P10-W05 maps slice. Read its owner and actual prerequisite evidence first. Keep actual-engine/private/session/source/device/production and full original acceptance open. Source/corpus/language follow-up stays parked and identity remains deferred. This continuation starts no next package.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker);write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note));print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as exc:
  import traceback
  failed=ROOT/'evidence/P10/enrichment-recorder-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');failed.mkdir(parents=True)
  shutil.copyfile(__file__,failed/'record_enrichment.py')
  write(failed/'failure.json',dict(status='failed',command=[sys.executable,*sys.argv],error=type(exc).__name__+': '+str(exc),traceback=traceback.format_exc(),script_sha256=sha(Path(__file__))))
  raise


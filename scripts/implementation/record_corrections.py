#!/usr/bin/env python3
"""Record scoped P10-W06 proof and version exact predecessor continuations."""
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
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for k in ['native','regressions','foundation','baseline']:ap.add_argument('--'+k,required=True,type=Path)
 a=ap.parse_args()
 for k in vars(a):setattr(a,k,getattr(a,k).resolve())
 run=ROOT/'evidence/P10/correction-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 reports={};inputs={};artifacts={};queue=[a.native,a.regressions,a.foundation]
 while queue:
  path=queue.pop(0).resolve();key=str(path.relative_to(ROOT))
  if key in reports:continue
  d=json.loads(path.read_text())
  if not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) or d.get('errors'):raise ValueError('Failed report '+key)
  for n,h in d['inputs_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('Input drift '+key+' '+n)
   if n in inputs and inputs[n]!=h:raise ValueError('Composition skew '+n)
   inputs[n]=h
  reports[key]=d;artifacts[key]=sha(path)
  for n,h in d['artifacts_sha256'].items():
   if Path(n).name=='.DS_Store':continue
   p=(path.parent/n).resolve()
   if sha(p)!=h:raise ValueError('Artifact drift '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
  queue.extend(ROOT/(n if n.endswith('/report.json') else n+'/report.json') for n in d.get('reports',{}).values())
  # The successful lifecycle harness deliberately expects some child commands
  # to fail or be interrupted. Preserve their actual outcomes; never relabel
  # those adverse command reports as passing acceptance roots.
  for rel in d.get('command_evidence',[]):
   child=ROOT/rel;cd=json.loads(child.read_text());artifacts[rel]=sha(child)
   for n,h in cd['inputs_sha256'].items():
    if sha(ROOT/n)!=h:raise ValueError('Child command input drift '+rel+' '+n)
    if n in inputs and inputs[n]!=h:raise ValueError('Child composition skew '+n)
    inputs[n]=h
   for n,h in cd['artifacts_sha256'].items():
    p=(child.parent/n).resolve()
    if sha(p)!=h:raise ValueError('Child command artifact drift '+str(p))
    artifacts[str(p.relative_to(ROOT))]=h

 native=reports[str(a.native.relative_to(ROOT))]
 if set(native['reports'])!={'contracts','metadata','roads','saved'}:raise ValueError('Missing native gate')
 for name,folder,count in [('metadata','editor-native',15),('roads','roads',22),('saved','saved-routes',15)]:
  d=reports[native['reports'][name]]
  if len(d.get('integration_cases_passed',[]))!=count or not d.get('restart_recovery_passed'):raise ValueError('Incomplete native inventory '+name)
  # Domain runner runtime folder names are pinned by their owning scripts.
  folders={'metadata':'editor-native','roads':'roads','saved':'saved-routes'}
  for n,h in d['binary_sha256'].items():
   p=ROOT/'.tools/P10'/folders[name]/d['run_id']/n
   if sha(p)!=h:raise ValueError('Retained binary drift '+str(p))
   artifacts[str(p.relative_to(ROOT))]=h
 regression=reports[str(a.regressions.relative_to(ROOT))]
 if set(regression['reports'])!={'database','ci','permissions','controls','metadata','areas','lifecycle','packaging'}:raise ValueError('Missing regression gate')
 foundation=reports[str(a.foundation.relative_to(ROOT))]
 if foundation.get('stats',{}).get('expected')!=70 or any(foundation['stats'].get(k) for k in ['skipped','unexpected','flaky']) or foundation['selection']['kind']!='full_foundation_inventory':raise ValueError('Incomplete foundation inventory')
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 base=json.loads((a.baseline/'receipt.json').read_text());supplement=json.loads((a.baseline/'supplemental-savedroute-snapshots.json').read_text())
 base['previous_sources'].update(supplement['previous_sources']);base['inputs_sha256'].update(supplement['inputs_sha256'])
 old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/release/resource drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=base['inputs_sha256'][n]:raise ValueError('Original source drift')
  inputs[n]=sha(ROOT/n)
 browser=json.loads((ROOT/'evidence/P10/P10-W05/manifest.json').read_text())
 browser={n:h for n,h in browser['inputs_sha256'].items() if n.startswith(('apps/web/','tests/e2e/'))}
 if not browser or any(sha(ROOT/n)!=h for n,h in browser.items()):raise ValueError('Browser source drift; fresh rendered regression needed')
 inputs.update(browser)
 preservation=run/'browser-preservation.json';write(preservation,dict(status='passed',inputs_sha256=browser,inputs_verified=len(browser),scope='Exact unchanged rendered inputs from W05; 670 non-foundation browser cells retain historical scope. Fresh foundation 70-cell matrix covers the changed Go closure. No new transfer/review UI journey.'))
 artifacts[str(preservation.relative_to(ROOT))]=sha(preservation)
 allowed={'internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go','Makefile','internal/metadata/store.go','internal/metadata/json.go','internal/metadata/lifecycle_native_integration_test.go','internal/roads/store.go','internal/roads/enrichment.go','internal/roads/native_integration_test.go','internal/savedroutes/store.go','internal/savedroutes/native_integration_test.go','scripts/implementation/probe_roads.py','scripts/implementation/probe_saved_routes.py','scripts/implementation/probe_metadata_editor.py'}
 prior_make=ROOT/base['previous_sources']['Makefile']
 if (ROOT/'Makefile').read_text()!=prior_make.read_text()+'\n.PHONY: metadata-corrections-test\nmetadata-corrections-test:\n\t$(PYTHON) scripts/implementation/probe_corrections.py\n':raise ValueError('Unexpected Makefile change')
 inputs['Makefile']=sha(ROOT/'Makefile')
 def prior(n,h):
  p=ROOT/base['previous_sources'][n]
  if sha(p)!=h:raise ValueError('Missing exact previous source '+n)
  artifacts[str(p.relative_to(ROOT))]=h
  return p
 for n in sorted(allowed):
  p=prior(n,base['inputs_sha256'][n]);target=run/'reviewed-diffs'/(n+'.diff');target.parent.mkdir(parents=True,exist_ok=True)
  target.write_text(''.join(difflib.unified_diff(p.read_text().splitlines(True),(ROOT/n).read_text().splitlines(True),fromfile=n+' prior',tofile=n+' current')));artifacts[str(target.relative_to(ROOT))]=sha(target)
  if inputs.get(n)!=sha(ROOT/n):raise ValueError('Unverified existing change '+n)
 context='P10-W06 adds immutable routing review/correction tables in migration 0020, explicit trace-constrained graph review/quarantine, a cross-graph edit guard and strict single-record transfer codecs/adapters for spatial areas, roads and saved-path annotations. Accepted mappings do not migrate or publish records implicitly. Current authority locks, exact source-key retries, immutable history and atomic audit/outbox remain in the owning stores. Earlier migrations, authority rules, browser sources and default service mounts are unchanged. Current native/restart, twenty-migration database, CI, permissions/controls, area, lifecycle/packaging and fresh foundation checks support this scoped composition; unchanged browser inputs retain their prior scope. Actual-engine/job/product/private/cache/source/India/device/production and full original acceptance remain open.'
 closure=[str(p.relative_to(ROOT)) for f in ['internal/metadata','internal/roads','internal/savedroutes'] for p in (ROOT/f).glob('*.go')]
 migration='internal/platform/database/sql/migrations/0020_road_corrections.sql';refresh=[];now=dt.datetime.now(dt.timezone.utc).isoformat()
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status')in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h};additions={}
   if any(n.startswith(('internal/metadata/','internal/roads/','internal/savedroutes/')) or n=='scripts/dev/ci.py' for n in m['inputs_sha256']):additions.update({n:sha(ROOT/n) for n in closure if n not in m['inputs_sha256']})
   if any(n.startswith('internal/platform/database/') for n in m['inputs_sha256']) and migration not in m['inputs_sha256']:additions[migration]=sha(ROOT/migration)
   if not drift and not additions:continue
   if set(drift)-allowed or any(inputs.get(n)!=v['after'] for n,v in drift.items()) or any(inputs.get(n)!=h for n,h in additions.items()):raise ValueError('Unverified continuation '+wid)
   previous={n:str(prior(n,v['before']).relative_to(ROOT)) for n,v in drift.items()};historical=[]
   for item in m['artifacts']:
    if sha(ROOT/item['path'])!=item['sha256']:
     p=prior(item['path'],item['sha256']);item=dict(path=str(p.relative_to(ROOT)),sha256=item['sha256'])
    historical.append(item)
   backup=run/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(path,backup)
   receipt=run/(wid+'-refresh.json');write(receipt,dict(previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,added_dependency_closure=additions,exact_previous_sources=previous,scope=context,reports=list(reports)))
   updated={**m,'finished_at_utc':now,'inputs_sha256':{**m['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**additions},'artifacts':[*historical,*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in [backup,receipt]]],'limitations':[*m['limitations'],context]}
   if errors:=evidence_errors(ROOT,updated,updated['inputs_sha256']):raise ValueError(wid+str(errors))
   refresh.append((row,path,updated))
 for p in [Path(__file__),ROOT/'scripts/implementation/probe_corrections.py',ROOT/'scripts/implementation/regress_corrections.py',ROOT/'docs/development/METADATA-CORRECTIONS.md',ROOT/'contracts/schemas/metadata-transfer.schema.json']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for n,h in inputs.items():
  p=run/'source'/(n+'.snapshot' if n.endswith('.go') else n);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 # Retain this interval's initial build/assertion failures separately.
 for folder in ['road-runs','editor-native-runs','saved-route-runs','correction-native','correction-regressions','enrichment-regressions']:
  for parent in (ROOT/'evidence/P10'/folder).glob('*/report.json'):
   if parent.parent.name<a.baseline.name:continue
   for p in parent.parent.rglob('*'):
    if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 note='Verified P10-W06 unmounted maps/domain engineering: explicit immutable split/merge graph reviews, quarantine for deleted/realigned/reused-ID associations, ordinary cross-graph edit refusal and separate private metadata rebinding plus publication. Strict bounded single-record import/export for road, area and saved-path metadata preserves exact fields, provenance, version/scope and inert values; source-key retries are idempotent and forged ownership/approval/context is refused. Current export/subject authority, revocation, path-change refusal, concurrency, rollback, cancellation, SQL isolation and database/process restart pass. Twenty-two road, fifteen area-metadata and fifteen saved-route inventories, transfer/race/schema checks, current required regressions and fresh 70-cell foundation browser proof pass; 670 unchanged rendered cells retain exact-source historical proof. Product transfer/review endpoints remain unmounted. Actual-engine catalog/path bridging, operator jobs/releases, authenticated product/distributed caches, full original scenarios, source/India, physical devices and production remain open.'
 proof=dict(schema_version=1,id='P10-W06',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=dt.datetime.strptime(a.baseline.name,'%Y%m%dT%H%M%S.%fZ').replace(tzinfo=dt.timezone.utc).isoformat(),finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,context,'No new human resource or whole-unit lessons is due. Identity remains deferred; source/corpus/language follow-up remains parked. Native fixed principals and straight-edge fixtures do not establish authenticated/source/engine/physical-device/production acceptance.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 target=ROOT/'evidence/P10/P10-W06/manifest.json'
 if target.exists():raise ValueError('Canonical proof exists; explicitly version before replacement')
 for row,path,m in refresh:write(path,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 write(target,proof);maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P10-W06']=dict(id='P10-W06',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P10-W06');row.update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 state.update(active_unit_id='OG22',current_work_package_id='P10-W06',updated_at_utc=now,metadata_correction_evidence=dict(native=str(a.native.relative_to(ROOT)),regressions=str(a.regressions.relative_to(ROOT)),foundation=str(a.foundation.relative_to(ROOT)),acceptance=str(target.relative_to(ROOT))))
 cp.update(current_task_id='P10-W06',updated_at_utc=now,next_safe_action='Continue P10-W07 / OG23 typed authorised routing controls and graph/time/profile-scoped compilation using the maps-first P02-W08/P09-W04/P10-W02 engineering prerequisites. Read its owner and actual evidence first. Operator release/rebinding jobs remain P13-W04. Keep identity deferred and source/corpus/language follow-up parked; full original/actual-engine/private/source/device/production acceptance stays open. This continuation starts no next package.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note));print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as exc:
  import traceback
  failed=ROOT/'evidence/P10/correction-recorder-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');failed.mkdir(parents=True)
  shutil.copyfile(__file__,failed/'record_corrections.py');write(failed/'failure.json',dict(status='failed',command=[sys.executable,*sys.argv],error=type(exc).__name__+': '+str(exc),traceback=traceback.format_exc(),script_sha256=sha(Path(__file__))))
  raise

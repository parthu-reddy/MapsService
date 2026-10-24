#!/usr/bin/env python3
"""Record scoped P10-W07 proof and version exact predecessor continuations."""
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
 run=ROOT/'evidence/P10/typed-control-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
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
 if len(native.get('integration_cases_passed',[]))!=10 or not native.get('restart_recovery_passed') or native.get('native_engine')!={'passed':True,'cases':13}:raise ValueError('Incomplete typed-control native inventory')
 for n,h in native['binary_sha256'].items():
  p=ROOT/'.tools/P10/typed-controls'/native['run_id']/n
  if sha(p)!=h:raise ValueError('Retained binary drift '+str(p))
  artifacts[str(p.relative_to(ROOT))]=h
 engine_results=json.loads((a.native.parent/'native/engine-results.json').read_text())
 if len(engine_results)!=13 or not all(x['passed'] for x in engine_results):raise ValueError('Native corridor matrix incomplete')
 no_route=json.loads((a.native.parent/'native/policy-no-route.decoded-response.json').read_text())
 if no_route['info']['errors'][0]['code']!='442':raise ValueError('Native no-route oracle was another failure')
 regression=reports[str(a.regressions.relative_to(ROOT))]
 if set(regression['reports'])!={'database','ci','permissions','controls','metadata','roads','saved','areas','lifecycle','packaging'}:raise ValueError('Missing regression gate')
 foundation=reports[str(a.foundation.relative_to(ROOT))]
 if foundation.get('stats',{}).get('expected')!=70 or any(foundation['stats'].get(k) for k in ['skipped','unexpected','flaky']) or foundation['selection']['kind']!='full_foundation_inventory':raise ValueError('Incomplete foundation inventory')
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
 base=json.loads((a.baseline/'receipt.json').read_text())
 old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('Original scenario/release/resource drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=base['inputs_sha256'][n]:raise ValueError('Original source drift')
  inputs[n]=sha(ROOT/n)
 browser=json.loads((ROOT/'evidence/P10/P10-W05/manifest.json').read_text())
 browser={n:h for n,h in browser['inputs_sha256'].items() if n.startswith(('apps/web/','tests/e2e/'))}
 if not browser or any(sha(ROOT/n)!=h for n,h in browser.items()):raise ValueError('Browser source drift; fresh rendered regression needed')
 inputs.update(browser)
 preservation=run/'browser-preservation.json';write(preservation,dict(status='passed',inputs_sha256=browser,inputs_verified=len(browser),scope='Exact unchanged rendered inputs from W05; 670 non-foundation browser cells retain historical scope. Fresh foundation 70-cell matrix covers the changed Go closure. No new privileged routing-control UI journey.'))
 artifacts[str(preservation.relative_to(ROOT))]=sha(preservation)
 allowed={'internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go','Makefile'}
 prior_make=ROOT/base['previous_sources']['Makefile']
 if (ROOT/'Makefile').read_text()!=prior_make.read_text()+'\n.PHONY: typed-routing-controls-test\ntyped-routing-controls-test:\n\t$(PYTHON) scripts/implementation/probe_typed_controls.py\n':raise ValueError('Unexpected Makefile change')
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
 context='P10-W07 adds a separate unmounted typed-control Go domain and migration 0021, with immutable approval/withdrawal records, current routing publisher authority, exact graph/profile/road scopes, pre-pathfinding compilation and departure-pinned policy. Existing application logic and migrations 0001–0020 are unchanged; only migration count/failure-injection oracles advance. The separate owned native bridge executes actual application-compiled payloads. Current native/restart, native engine, 21-migration database, CI, permission/control/road/saved/metadata/area/lifecycle/packaging and fresh foundation checks support this composition. Historical unchanged browser and native engine/control sources retain their original scopes. Full product/authenticated/cache/source/device/production and original acceptance remain open.'
 closure=[str(p.relative_to(ROOT)) for p in (ROOT/'internal/routingcontrols').glob('*.go')]
 engine_closure=[str(p.relative_to(ROOT)) for p in (ROOT/'experiments/P02/routing/cmd/policy-probe').glob('*.go')]
 migration='internal/platform/database/sql/migrations/0021_typed_routing_controls.sql';refresh=[];now=dt.datetime.now(dt.timezone.utc).isoformat()
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not(row.get('status')in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified') or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];m=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in m['inputs_sha256'].items() if sha(ROOT/n)!=h};additions={}
   if 'scripts/dev/ci.py' in m['inputs_sha256']:additions.update({n:sha(ROOT/n) for n in closure if n not in m['inputs_sha256']})
   if any(n.startswith('experiments/P02/routing/') for n in m['inputs_sha256']):additions.update({n:sha(ROOT/n) for n in engine_closure if n not in m['inputs_sha256']})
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
 for p in [Path(__file__),ROOT/'scripts/implementation/probe_typed_controls.py',ROOT/'scripts/implementation/regress_typed_controls.py',ROOT/'docs/development/TYPED-ROUTING-CONTROLS.md',ROOT/'contracts/schemas/routing-control.schema.json',ROOT/'scripts/implementation/check_routing_control_schema.mjs']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for n,h in inputs.items():
  p=run/'source'/(n+'.snapshot' if n.endswith('.go') else n);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,p);artifacts[str(p.relative_to(ROOT))]=h
 # Retain this interval's initial build/assertion failures separately.
 for folder in ['typed-control-runs','typed-control-regressions']:
  for parent in (ROOT/'evidence/P10'/folder).glob('*/report.json'):
   if parent.parent.name<a.baseline.name:continue
   for p in parent.parent.rglob('*'):
    if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 # Preserve failed lifecycle composition bytes without relabelling them as
 # acceptance roots. The current successful harness remains the only gate.
 for parent in (ROOT/'evidence/P10/typed-control-regressions').glob('*/report.json'):
  if parent.parent.name<a.baseline.name:continue
  prior_report=json.loads(parent.read_text())
  rel=prior_report.get('reports',{}).get('lifecycle')
  if rel:
   child=ROOT/rel;cd=json.loads(child.read_text())
   if cd.get('status')!='passed':
    artifacts[rel]=sha(child)
    for n,h in cd.get('artifacts_sha256',{}).items():
     p=child.parent/n
     if sha(p)!=h:raise ValueError('Failed lifecycle artifact drift '+str(p))
     artifacts[str(p.relative_to(ROOT))]=h
 # Preserve the first sandboxed browser launch failure alongside its full retry.
 for parent in (ROOT/'evidence/P03/foundation-e2e').glob('*/report.json'):
  if parent.parent.name<a.baseline.name:continue
  for p in parent.parent.rglob('*'):
   if p.is_file() and p.name!='.DS_Store':artifacts[str(p.relative_to(ROOT))]=sha(p)
 note='Verified P10-W07 unmounted maps/domain slice: separate typed routing controls, immutable proposal/revision/approval/withdrawal, distinct current MFA publisher, exact graph/profile/direction/fraction scopes, departure validity and current cross-instance policy acceptance. Conflicts, stale/self/forged/revoked approval, unknown capabilities/restrictions and graph changes fail closed. Accepted in-flight policy stays pinned; new requests observe withdrawal. Ten native inventories plus actual database/process restart and thirteen application-compiled policy cases on the pinned engine pass, with current required regressions and fresh seventy-cell foundation browser proof. Product control/route/cache adapters, authenticated approval UI, distributed deployment/recovery, general actual-engine catalog import, full original/source/India/device/production acceptance remain open.'
 proof=dict(schema_version=1,id='P10-W07',status='passed',scope=note,command=[sys.executable,*sys.argv],started_at_utc=dt.datetime.strptime(a.baseline.name,'%Y%m%dT%H%M%S.%fZ').replace(tzinfo=dt.timezone.utc).isoformat(),finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=[note,context,'No new human resource or whole-unit lessons is due. Identity remains deferred; source/corpus/language follow-up remains parked. Native fixed principals and straight-edge fixtures do not establish authenticated/source/general-engine-catalog/physical-device/production acceptance.'])
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 target=ROOT/'evidence/P10/P10-W07/manifest.json'
 if target.exists():raise ValueError('Canonical proof exists; explicitly version before replacement')
 for row,path,m in refresh:write(path,m);row['input_sha256']=m['inputs_sha256'];row['last_validated_at_utc']=now
 write(target,proof);maps=dict(status='verified',scope=note,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P10-W07']=dict(id='P10-W07',status='in_progress',scope=note,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=maps)
 row=next(w for w in tracker['work_packages'] if w['id']=='P10-W07');row.update(status='in_progress',execution_note=note,maps_implementation=maps,last_validated_at_utc=now)
 next(u for u in tracker['implementation_units'] if u['id']=='OG23').update(status='in_progress')
 state.update(active_unit_id='OG23',current_work_package_id='P10-W07',updated_at_utc=now,typed_control_evidence=dict(native=str(a.native.relative_to(ROOT)),regressions=str(a.regressions.relative_to(ROOT)),foundation=str(a.foundation.relative_to(ROOT)),acceptance=str(target.relative_to(ROOT))))
 cp.update(current_task_id='P10-W07',updated_at_utc=now,next_safe_action='Continue P12-W01 / OG24 integrated maps workflows and safe map-view links using P07-W04/P08-W05/P09-W05/P10-W05/P11-W05 maps prerequisites. Read its owner, current rendered suites and actual prerequisite evidence first. Keep identity deferred and source/corpus/language follow-up parked. Do not activate optional imagery or operator releases. Full product/authenticated/engine-catalog/source/device/production and original acceptance remain open. This continuation starts no next package.')
 write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(ROOT/'docs/implementation-plan/PLAN-TRACKER.json',tracker)
 write(run/'receipt.json',dict(status='passed',manifest=str(target.relative_to(ROOT)),refreshed=len(refresh),reports=list(reports),note=note));print(json.dumps(dict(status='passed',receipt=str((run/'receipt.json').relative_to(ROOT)),refreshed=len(refresh)),indent=2))
if __name__=='__main__':
 try:main()
 except Exception as exc:
  import traceback
  failed=ROOT/'evidence/P10/typed-control-recorder-failures'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');failed.mkdir(parents=True)
  shutil.copyfile(__file__,failed/'record_typed_controls.py');write(failed/'failure.json',dict(status='failed',command=[sys.executable,*sys.argv],error=type(exc).__name__+': '+str(exc),traceback=traceback.format_exc(),script_sha256=sha(Path(__file__))))
  raise

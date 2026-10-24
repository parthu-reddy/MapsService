#!/usr/bin/env python3
"""Accept W05 maps engineering with current native/browser/regression proof."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
from harness import checked,capture_drift
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def source_inventory(report,folders,suffixes=None):
 current={str(p.relative_to(ROOT)) for folder in folders for p in (ROOT/folder).rglob('*') if p.is_file() and (suffixes is None or p.suffix in suffixes)}
 recorded={n for n in report['inputs_sha256'] if any(n.startswith(folder+'/') for folder in folders) and (suffixes is None or Path(n).suffix in suffixes)}
 if current!=recorded:raise ValueError('source inventory added/removed files '+str(sorted(current^recorded)))

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['routes','maproot','mapsubpath','explorerroot','explorersubpath','foundation','regressions','visual','baseline','validation']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();names=['routes','maproot','mapsubpath','explorerroot','explorersubpath','foundation','regressions'];paths={n:getattr(a,n).resolve() for n in names};reports={n:checked(p) for n,p in paths.items()}
 paths['validation']=a.validation.resolve();reports['validation']=checked(paths['validation']);route=reports['routes']
 source_inventory(route,['internal/routing','internal/routinggraph'],{'.go'})
 if route['profile_corpus_cases']!=90 or len(route['browser_reports'])!=2 or len(route['cases_passed'])!=3:raise ValueError('native inventory incomplete')
 for i,base in enumerate(['/','/maps-service/']):
  n='route-'+str(i);paths[n]=ROOT/route['browser_reports'][i];reports[n]=checked(paths[n]);r=reports[n]
  source_inventory(r,['apps/web/src'])
  if r['selection']['kind']!='fresh_current_inventory' or r['selection']['base']!=base or r['stats']['expected']!=40 or any(r['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('route browser incomplete')
 for n,base in [('maproot','/'),('mapsubpath','/maps-service/')]:
  r=reports[n]
  if r['selection']['kind']!='fresh_current_inventory' or r['selection']['base']!=base or r['stats']['expected']!=60 or any(r['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('map regression incomplete '+n)
 for n,base in [('explorerroot','/'),('explorersubpath','/maps-service/')]:
  child=n+'-browser';paths[child]=ROOT/reports[n]['rendered_report'];reports[child]=checked(paths[child]);r=reports[child]
  if r['selection']['base']!=base or r['stats']['expected']!=40 or r['selection']['kind']!='fresh_current_inventory' or any(r['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('explorer regression incomplete')
 f=reports['foundation']
 if f['selection']['kind']!='full_foundation_inventory' or f['stats']['expected']!=70 or any(f['stats'].get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('foundation regression incomplete')
 for n,rel in reports['regressions']['reports'].items():paths[n]=ROOT/rel;reports[n]=checked(paths[n])
 if not {'ci','lifecycle','hygiene'}<=set(reports):raise ValueError('missing regressions')
 source_inventory(reports['ci'],['cmd','internal'],{'.go','.sql'});source_inventory(reports['ci'],['apps/web/src'])
 visualpath=a.visual.resolve();visual=json.loads(visualpath.read_text())
 if visual['status']!='passed' or len(visual['reviewed_images'])<3 or any(sha(ROOT/n)!=h for n,h in visual['artifacts_sha256'].items()) or any(sha(ROOT/n)!=h for n,h in visual['inputs_sha256'].items()):raise ValueError('visual review invalid')
 paths['visual']=visualpath
 baseline=a.baseline.resolve();old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text())
 for n,h in hashes.items():
  if n not in ['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json'] and sha(ROOT/n)!=h:raise ValueError('protected input changed '+n)
 sp=ROOT/'execution/STATE.json';cp=ROOT/'execution/CHECKPOINT.json';tp=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
 before={p:p.read_bytes() for p in [sp,cp,tp]};state=json.loads(before[sp]);checkpoint=json.loads(before[cp]);tracker=json.loads(before[tp]);work={x['id']:x for x in tracker['work_packages']}
 if state['scenarios']!=old['scenarios'] or checkpoint['active_release']!=oldcp['active_release'] or checkpoint['active_resources']!=oldcp['active_resources']:raise ValueError('scenario/release/resource drift')
 if work['P09-W05']['status']!='planned' or tracker['maps_first_execution']['active_stage']!='maps_core':raise ValueError('unexpected checkpoint')
 for wid in ['P09-W04','P06-W04']:
  if work[wid]['maps_implementation']['status']!='verified':raise ValueError('missing maps prerequisite')
 if work['P11-W03']['maps_implementation']['status']!='verified' or work['P11-W04']['status']!='planned':raise ValueError('search continuation changed')
 now=dt.datetime.now(dt.timezone.utc).isoformat();audit=ROOT/'evidence/P09/directions-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit.mkdir(parents=True)
 for p in before:shutil.copyfile(p,audit/p.name)
 searchpath=ROOT/work['P11-W03']['evidence_target'];search=json.loads(searchpath.read_text())
 if errors:=evidence_errors(ROOT,search,search['inputs_sha256']):raise ValueError('current independent search proof '+str(errors))
 searchsnapshot=audit/'independent-search-prerequisite.json';shutil.copyfile(searchpath,searchsnapshot)
 reuse='Within prior public-map scopes, the existing workspace composition and CSS changed, and the new route panel/model are now hash-bound dependencies. Fresh native directions checks, all 90 legality cases, 80 route browser cells, 120 map regression cells, 80 postal explorer cells, 70 foundation cells, current whole-workspace CI/lifecycle/packaging and focused model checks validate the changed composition. Historical proofs retain their original scopes and artifacts; these incidental UI inputs are explicitly refreshed with preserved manifest history. This is not a new native/identity/source pass for the historical package.'
 allowed={'apps/web/src/map/Workspace.tsx','apps/web/src/map/workspace.css'};prepared=[]
 reuse+=' Final screenshot capture budgets in map, postal and foundation fixtures changed only from the default 6000ms to 30000ms. Exact before snapshots and after hashes are retained; assertions and application timeouts are unchanged. The passed root map inventory is reused with that explicit capture-only receipt; the failed subpath attempt remains separate from the full rerun.'
 reuse+=' P09-W04 also hash-binds four incidental discovery source files changed by the separately verified P11-W03 search work. Their exact current hashes must match that intact prerequisite proof; current whole-workspace CI and the 90 routing legality cases cover their shared-code regression boundary. This refresh does not rerun the historical W04 HTTP inventory.'
 new_ui={n:sha(ROOT/n) for n in ['apps/web/src/map/RoutePanel.tsx','apps/web/src/map/directions.ts']}
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   accepted=row.get('status') in ['passed','locally_verified'] or row.get('maps_implementation',{}).get('status')=='verified'
   if not accepted or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];prior=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if not drift:
    if errors:=evidence_errors(ROOT,prior,prior['inputs_sha256']):raise ValueError(wid+str(errors))
    continue
   incidental={'internal/discovery/handler.go','internal/discovery/native_integration_test.go','internal/discovery/query.go','internal/discovery/store.go'} if wid=='P09-W04' else set()
   for n in set(drift)&incidental:
    if sha(ROOT/n)!=search['inputs_sha256'].get(n):raise ValueError('independent discovery input mismatch '+n)
   capture_drift({n:prior['inputs_sha256'][n] for n in set(drift)-allowed-incidental})
   for artifact in prior['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:raise ValueError('predecessor artifact drift')
   backup=audit/'previous-proofs'/group/wid/'manifest.json';backup.parent.mkdir(parents=True);backup.write_bytes(path.read_bytes())
   receipt=audit/(wid+'-refresh.json');receipt.write_text(json.dumps(dict(id=wid,changed_inputs=drift,added_ui_dependencies=new_ui,previous_manifest=str(backup.relative_to(ROOT)),independent_search_prerequisite=str(searchsnapshot.relative_to(ROOT)),reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},scope=reuse),indent=2)+'\n')
   new={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**new_ui},'artifacts':[*prior['artifacts'],dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=str(receipt.relative_to(ROOT)),sha256=sha(receipt))],'limitations':[*prior.get('limitations',[]),reuse]}
   if errors:=evidence_errors(ROOT,new,new['inputs_sha256']):raise ValueError(wid+str(errors))
   prepared.append((group,wid,row,path,new))
 inputs={};artifacts={str(searchsnapshot.relative_to(ROOT)):sha(searchsnapshot),str(visualpath.relative_to(ROOT)):sha(visualpath),**visual['artifacts_sha256']}
 revalidations={n:d['capture_only_revalidation'] for n,d in reports.items() if d.get('capture_only_revalidation')}
 (audit/'capture-revalidation.json').write_text(json.dumps(dict(reports=revalidations,scope=reuse),indent=2)+'\n');artifacts[str((audit/'capture-revalidation.json').relative_to(ROOT))]=sha(audit/'capture-revalidation.json')
 for n,d in reports.items():
  inputs.update(d['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n]);artifacts.update({str((paths[n].parent/rel).relative_to(ROOT)):h for rel,h in d['artifacts_sha256'].items()})
 cancellation=json.loads((paths['routes'].parent/'results/cancellation.json').read_text())
 if cancellation['holding'] or cancellation['cancelled']<10 or cancellation['api_cancelled']<10:raise ValueError('full browser cancellation observations incomplete')
 for rel,h in route['candidate_files_sha256'].items():
  p=ROOT/route['runtime_directory']/rel
  if sha(p)!=h:raise ValueError('candidate changed '+rel)
  artifacts[str(p.relative_to(ROOT))]=h
 for folder in [baseline,ROOT/'evidence/P09/directions-development',ROOT/'evidence/P09/directions-runs',ROOT/'evidence/P09/directions-browser',ROOT/'evidence/P09/directions-validation']:
  for p in folder.rglob('*'):
   if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for attempt in (ROOT/'evidence/P09/directions-runs').glob('*/report.json'):
  for name in ['acquired','g4','coverage','corpus.json','maps-graph','maps-graph-host','routing.test']:
   p=ROOT/'.tools/P09/directions'/attempt.parent.name/name
   for f in ([p] if p.is_file() else p.rglob('*')):
    if f.is_file():artifacts[str(f.relative_to(ROOT))]=sha(f)
 for attempt in (ROOT/'evidence/P09/directions-browser').glob('*/report.json'):
  runtime=ROOT/'.tools/directions-browser'/attempt.parent.name
  for f in (runtime/'web').rglob('*'):
   if f.is_file():artifacts[str(f.relative_to(ROOT))]=sha(f)
 for p in [*list((ROOT/'scripts/directions').glob('*.py')),ROOT/'docs/development/DIRECTIONS.md',ROOT/'tests/map/directions.test.mjs',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 scope='Verified P09-W05 inactive synthetic maps slice: native legal alternatives with exact directed walks, matching geometry/SI metrics/narratives, ordered waypoint and map editing, static ETA/dismount labels, cancellation/stale-response protection and style/retry reconstruction; 80 root/subpath rendered cells with current map/postal/foundation/native/CI regressions.'
 limits=[reuse,'Full W05/OG14/original scenario acceptance stays open, including P06-W04 full completion and selected-path saved-route reload under P10-W04/deferred identity. No source/rights/actual India coverage, 200-case reviewed India corpus, national capacity, fractional road binding/matching, physical-device, deployment or production acceptance. Default product routing stays unavailable; only the integration fixture mounts the inactive candidate.',
 'Native alternatives are limited to two additional choices for exactly two stops. All candidates pass source/profile/access/coverage/exact-walk gates; no optimization or costing change fabricates alternatives. Multipoint routes retain exact input order. Identical/sub-5m stops are explicit refusals. The pinned native engine can lose short reverse same-edge geometry; PATH_VERIFICATION_UNAVAILABLE keeps that separate from disconnected NO_ROUTE. No HMM/map_snap substitute.',
 'Fixture-only request delays/status endpoints are compiled under the integration build tag. Browser faults and held responses are identified separately from native journeys. Actual browser abort reaches the owned native proxy; bounded work cancellation and fresh capacity recovery are asserted. Local HTTPS certificate exception and emulated devices do not certify production TLS or physical touch.',
 'First attempts retain type/module-resolution failures, wrong coordinate field names, an unsuitable alternate fixture, a truck-clearance fixture mistake, short reverse native trace collapse, a sandboxed browser launch failure, and internal-network loopback connectivity failure. Supporting/selective passes do not replace the final full inventories.']
 proof=dict(schema_version=1,id='P09-W05',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=route['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limits)
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 if any(p.read_bytes()!=raw for p,raw in before.items()):raise ValueError('shared execution changed during acceptance')
 target=ROOT/work['P09-W05']['evidence_target'];target.parent.mkdir(parents=True,exist_ok=True)
 if target.exists():raise ValueError('canonical proof already exists')
 for group,wid,row,path,value in prepared:
  path.write_text(json.dumps(value,indent=2)+'\n')
  if group=='work_packages':row['input_sha256']=value['inputs_sha256'];work[wid]['last_validated_at_utc']=now
 target.write_text(json.dumps(proof,indent=2)+'\n');maps=dict(status='verified',scope=scope,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P09-W05']=dict(id='P09-W05',status='in_progress',maps_implementation=maps,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,note='Maps engineering verified; original full/scenario/save/product/source acceptance remains open.')
 work['P09-W05'].update(status='in_progress',maps_implementation=maps,last_validated_at_utc=now,execution_note=scope)
 next_action='P11-W04 / OG15: build the reviewed multilingual, typo and address relevance corpus on the verified inactive search candidate, retaining actual-source and corpus-review gates. P09-W06 reviewed India corpus waits on P04-W06/source admission; source follow-up stays parked. Preserve deferred identity, original full scenario gates and active resources/releases.'
 state.update(active_unit_id='OG15',current_work_package_id='P11-W04',updated_at_utc=now,routing_directions_browser_cells_passed=80)
 events=[json.loads(line) for line in (paths['ci'].parent/'8.stdout').read_text().splitlines() if line.startswith('{')]
 state['application_service_tests_executed']=sum(x.get('Action')=='pass' and 'Test' in x and '/' not in x['Test'] for x in events)
 checkpoint.update(current_task_id='P11-W04',next_safe_action=next_action,updated_at_utc=now)
 for obj in [state,checkpoint]:obj.update(routing_directions_acceptance=str(target.relative_to(ROOT)),routing_directions_evidence={n:str(p.relative_to(ROOT)) for n,p in paths.items()},foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
 for p,d in [(sp,state),(cp,checkpoint),(tp,tracker)]:p.write_text(json.dumps(d,indent=2)+'\n')
 (audit/'receipt.json').write_text(json.dumps(dict(status='passed',new_original_scenarios_passed=0,prior_proofs_refreshed=[wid for _,wid,_,_,_ in prepared],next_safe_action=next_action),indent=2)+'\n')
 print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()

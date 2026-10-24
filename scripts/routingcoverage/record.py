#!/usr/bin/env python3
"""Accept the scoped W03 engineering proof without closing source/product gates."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(path):
 d=json.loads(path.read_text())
 if not(d.get('status')=='passed' or d.get('passed') is True or d.get('outcome')=='passed_lifecycle') or d.get('errors'):raise ValueError('failed report '+str(path))
 if any(sha(ROOT/n)!=h for n,h in d['inputs_sha256'].items()):raise ValueError('input drift '+str(path))
 if any(sha(path.parent/n)!=h for n,h in d['artifacts_sha256'].items()):raise ValueError('artifact drift '+str(path))
 return d

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['native','regressions','baseline']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();paths=dict(native=a.native.resolve(),regressions=a.regressions.resolve());reports={n:checked(p) for n,p in paths.items()}
 if len(reports['native']['cases_passed'])!=9 or reports['native']['https_observations']<29 or reports['native']['dependency_controls']!=['database-down','database-up']:raise ValueError('native inventory incomplete')
 if set(reports['regressions']['reports'])!={'ci','lifecycle','hygiene'}:raise ValueError('regressions incomplete')
 for n,rel in reports['regressions']['reports'].items():paths[n]=ROOT/rel;reports[n]=checked(paths[n])
 for rel,h in reports['native']['candidate_files_sha256'].items():
  if sha(ROOT/reports['native']['runtime_directory']/rel)!=h:raise ValueError('candidate drift '+rel)
 statepath=ROOT/'execution/STATE.json';cppath=ROOT/'execution/CHECKPOINT.json';trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
 before={p:p.read_bytes() for p in [statepath,cppath,trackerpath]};state=json.loads(before[statepath]);cp=json.loads(before[cppath]);tracker=json.loads(before[trackerpath]);work={x['id']:x for x in tracker['work_packages']}
 baseline=a.baseline.resolve();old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('scenario/resource/release drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md','contracts/openapi/maps-v1.json','apps/web/src/api-schema.d.ts']:
  if sha(ROOT/n)!=hashes[n]:raise ValueError('preserved source/product changed '+n)
 if tracker['maps_first_execution']['active_stage']!='maps_core' or work['P09-W03']['status']!='planned':raise ValueError('unexpected checkpoint')
 if work['P04-W02']['status']!='locally_verified' or work['P09-W02']['maps_implementation']['status']!='verified':raise ValueError('missing prerequisites')
 for wid,row in state['work_packages'].items():
  if row.get('status')=='locally_verified' or row.get('maps_implementation',{}).get('status')=='verified':
   m=json.loads((ROOT/row['evidence_path']).read_text())
   if errors:=evidence_errors(ROOT,m,m['inputs_sha256']):raise ValueError('prior scope drift '+wid+str(errors))
 now=dt.datetime.now(dt.timezone.utc).isoformat();audit=ROOT/'evidence/P09/coverage-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit.mkdir(parents=True)
 for p in before:shutil.copyfile(p,audit/p.name)
 inputs={};artifacts={}
 for n,d in reports.items():
  inputs.update(d['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n]);artifacts.update({str((paths[n].parent/rel).relative_to(ROOT)):h for rel,h in d['artifacts_sha256'].items()})
 for rel,h in reports['native']['candidate_files_sha256'].items():artifacts[str(Path(reports['native']['runtime_directory'])/rel)]=h
 for p in [*list((ROOT/'scripts/routingcoverage').glob('*.py')),ROOT/'docs/development/ROUTING-COVERAGE.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for folder in [baseline,ROOT/'evidence/P09/coverage-runs',ROOT/'evidence/P09/coverage-regressions']:
  for p in folder.rglob('*'):
   if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 # Keep failed acquisition/build snapshots as immutable evidence too. Private
 # runtime credentials are deliberately excluded from every manifest/document.
 for attempt in (ROOT/'evidence/P09/coverage-runs').glob('*/report.json'):
  runtime=ROOT/'.tools/P09/coverage'/attempt.parent.name
  for name in ['acquired','g3','coverage']:
   for p in (runtime/name).rglob('*'):
    if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 scope='Verified P09-W03 inactive synthetic maps slice: graph/source-bound immutable PostGIS product-coverage snapshots, every requested point and snapped leg endpoint, entire original polyline6 segments, covers semantics across holes/islands/shared edges, genuine native disconnected NO_ROUTE, strict context/budgets and database outage/cancellation/recovery.'
 limits=[
  'Full W03/OG14/original scenario acceptance remains open. Only synthetic P04-derived candidate coverage is accepted. No actual-source rights/admission, India coverage, national build, paid provisioning, mounted product, active release, identity/private integration, physical-device or production acceptance is claimed.',
  'The separate CoveredCandidateHandler has only the calculation path. Existing W02 smoke capabilities, original product handler, mounted OpenAPI and browser types remain unchanged. Car remains an inactive smoke profile; full legality/exact-edge/matching and other modes/options remain W04/later gates.',
  'Native route geometry is checked at original polyline6 precision (1e-6 degrees), with covers boundaries and no admission buffer, clipping or simplification. The existing 50m search/51m serialization endpoint budget is separate from coverage. Requested, per-leg snapped endpoints and full geometry remain available in retained owned evidence.',
  'Explicit product polygons govern water spans; the runner compares separated islands and an explicitly admitted synthetic water corridor at the geometry layer. Actual ferry routing/exclusion and coastal/political/source acceptance remain open, and unsupported ferry options are rejected.',
  'The disconnected native graph disables the optional connectivity grid so actual pathfinding returns native442; this configuration is bound to its sealed graph release. Nine native/API inventories and current required CI/lifecycle/packaging pass. Snapshot budget fixtures use explicitly labelled structural SQL rows, separate from acquired source proof.',
  'Real owned database stop/restart and recovered query capacity pass. Cancellation proves database acquisition/query context propagation and recovered adapter capacity; earlier W02 native cancellation evidence keeps its original scope and does not prove immediate arbitrary CPU preemption.',
  'First graph sealing rejected the full acquisition manifest because the existing graph reader accepts a smaller manifest shape. The fixture retains the full acquisition manifest and supplies the same explicit minimal adapter fields used by W01. A subsequent native pass failed the new schema because OUT_OF_COVERAGE was omitted from its error enum; the schema was corrected and fresh native/API validation rerun. All first failures remain separate.',
  'Prior native/rendered results are reused only after exact current input/artifact checks. No browser input changed, no new rendered journey or original scenario pass is claimed, source follow-up stays parked and no new human action or whole-unit lessons file is due.'
 ]
 proof=dict(schema_version=1,id='P09-W03',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=reports['native']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limits)
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 if any(p.read_bytes()!=raw for p,raw in before.items()):raise ValueError('shared state changed during acceptance')
 target=ROOT/work['P09-W03']['evidence_target'];target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('x') as f:f.write(json.dumps(proof,indent=2)+'\n')
 maps_impl=dict(status='verified',scope=scope,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P09-W03']=dict(id='P09-W03',status='in_progress',input_sha256=inputs,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],maps_implementation=maps_impl,note='Inactive synthetic coverage verified; actual coverage admission, mounted product and full original scenario/source/profile acceptance remain open.')
 work['P09-W03'].update(status='in_progress',last_validated_at_utc=now,execution_note=scope,maps_implementation=maps_impl)
 next_action='P09-W04 / OG14: validate auto, truck, bicycle and pedestrian profiles against owned legality fixtures; advertise only modes that pass. Preserve actual-source/ferry/corpus/full scenario gates, deferred identity, active releases and resources.'
 state.update(active_unit_id='OG14',current_work_package_id='P09-W04',updated_at_utc=now,routing_coverage_native_cases_passed=9,routing_coverage_https_observations=reports['native']['https_observations'])
 cp.update(current_task_id='P09-W04',next_safe_action=next_action,updated_at_utc=now)
 events=[json.loads(line) for line in (paths['ci'].parent/'8.stdout').read_text().splitlines() if line.startswith('{')]
 state['application_service_tests_executed']=sum(x.get('Action')=='pass' and 'Test' in x and '/' not in x['Test'] for x in events)
 for d in [state,cp]:d.update(routing_coverage_acceptance=str(target.relative_to(ROOT)),routing_coverage_evidence={n:str(p.relative_to(ROOT)) for n,p in paths.items()},foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
 for p,d in [(statepath,state),(cppath,cp),(trackerpath,tracker)]:p.write_text(json.dumps(d,indent=2)+'\n')
 (audit/'receipt.json').write_text(json.dumps(dict(status='passed',accepted='P09-W03 inactive maps slice only',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},new_scenario_passes=0,preserved=True,next_safe_action=next_action),indent=2)+'\n')
 print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()

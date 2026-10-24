#!/usr/bin/env python3
"""Accept the scoped W04 engineering proof without closing source/product gates."""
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
 if len(reports['native']['cases_passed'])!=90 or reports['native']['https_observations']<121 or reports['native']['corpus_cases']!=90 or not reports['native']['profile_gate']:raise ValueError('native inventory incomplete')
 if set(reports['regressions']['reports'])!={'ci','lifecycle','hygiene'}:raise ValueError('regressions incomplete')
 for n,rel in reports['regressions']['reports'].items():paths[n]=ROOT/rel;reports[n]=checked(paths[n])
 for rel,h in reports['native']['candidate_files_sha256'].items():
  if sha(ROOT/reports['native']['runtime_directory']/rel)!=h:raise ValueError('candidate drift '+rel)
 statepath=ROOT/'execution/STATE.json';cppath=ROOT/'execution/CHECKPOINT.json';trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
 before={p:p.read_bytes() for p in [statepath,cppath,trackerpath]};state=json.loads(before[statepath]);cp=json.loads(before[cppath]);tracker=json.loads(before[trackerpath]);work={x['id']:x for x in tracker['work_packages']}
 baseline=a.baseline.resolve();old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('scenario/resource/release drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md','contracts/openapi/maps-v1.json','apps/web/src/api-schema.d.ts','go.mod','go.sum']:
  if sha(ROOT/n)!=hashes[n]:raise ValueError('preserved source/product changed '+n)
 if tracker['maps_first_execution']['active_stage']!='maps_core' or work['P09-W04']['status']!='planned':raise ValueError('unexpected checkpoint')
 if work['P09-W03']['maps_implementation']['status']!='verified':raise ValueError('missing W03 maps prerequisite')
 for wid,row in state['work_packages'].items():
  if row.get('status')=='locally_verified' or row.get('maps_implementation',{}).get('status')=='verified':
   m=json.loads((ROOT/row['evidence_path']).read_text())
   if errors:=evidence_errors(ROOT,m,m['inputs_sha256']):raise ValueError('prior scope drift '+wid+str(errors))
 now=dt.datetime.now(dt.timezone.utc).isoformat();audit=ROOT/'evidence/P09/profile-acceptance'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit.mkdir(parents=True)
 for p in before:shutil.copyfile(p,audit/p.name)
 inputs={};artifacts={}
 for n,d in reports.items():
  inputs.update(d['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n]);artifacts.update({str((paths[n].parent/rel).relative_to(ROOT)):h for rel,h in d['artifacts_sha256'].items()})
 for rel,h in reports['native']['candidate_files_sha256'].items():artifacts[str(Path(reports['native']['runtime_directory'])/rel)]=h
 for p in [*list((ROOT/'scripts/routingprofiles').glob('*.py')),ROOT/'docs/development/ROUTING-PROFILES.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for folder in [baseline,ROOT/'evidence/P09/profile-runs',ROOT/'evidence/P09/profile-regressions']:
  for p in folder.rglob('*'):
   if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 # Keep failed acquisition/build snapshots as immutable evidence too. Private
 # runtime credentials are deliberately excluded from every manifest/document.
 # Retain child reports from failed collectors without treating them as
 # current acceptance; their original artifact bytes remain hash-bound.
 for failed in (ROOT/'evidence/P09/profile-regressions').glob('*/report.json'):
  prior=json.loads(failed.read_text())
  if prior.get('status')!='failed':continue
  for rel in prior.get('reports',{}).values():
   child=ROOT/rel;d=json.loads(child.read_text());artifacts[rel]=sha(child)
   for name,h in d.get('artifacts_sha256',{}).items():
    f=child.parent/name
    if sha(f)!=h:raise ValueError('failed child artifact changed '+str(f))
    artifacts[str(f.relative_to(ROOT))]=h
 for attempt in (ROOT/'evidence/P09/profile-runs').glob('*/report.json'):
  runtime=ROOT/'.tools/P09/profiles'/attempt.parent.name
  for name in ['acquired','g4','coverage']:
   for p in (runtime/name).rglob('*'):
    if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 scope='Verified P09-W04 inactive synthetic maps slice: 90 independently authored car/truck/bicycle/pedestrian legality cases, exact directed way walks, hard ferry exclusion, source-access guards, dismount modes, SI truck dimension boundaries, immutable graph/profile/corpus gates and coverage-checked first-party HTTPS API with strict controls, stale-context denial and cancellation/recovery.'
 limits=[
  'Full W04/OG14/original scenario/India corpus acceptance remains open. The fixture-only profiles, coverage and graph are inactive and synthetic. No actual source/rights/admission, public product, national build, paid provisioning, identity/private journey, physical device or production acceptance is claimed.',
  'All 90 authored legality cases and at least 121 actual covered HTTPS observations pass; four modes advertise only with the matching runtime-created ProfileGate and available graph/coverage dependency. Motorcycle, transit, departure time, arbitrary/native options, conditional access, live traffic and unspecified truck dimensions remain unavailable. Default mounted product, OpenAPI and browser types are unchanged.',
  'Four private/destination-only bicycle/pedestrian through paths are conservatively rejected with ROUTE_ACCESS_REJECTED, separate from genuine native disconnected NO_ROUTE. Native penalties are not an access authorization and no alternate search is claimed after rejection. Private destinations are rejected; destination-only support is limited to the first/last directed traversal of a leg. Unknown conditional source tags fail closed.',
  'Truck requires four named finite SI fields in exact 0.01 m / 10 kg steps. Original JSON numbers are checked before float64 parsing can erase a tiny excess; finer precision is rejected. Metres remain metres; kilograms convert to metric tonnes. The corpus checks below/equal/above height3m, width2.5m, length8m and weight10000kg at native-tag precision. Public bounds have adjacent-float and nonfinite negative controls. All effective controls join immutable profile identity; clamped native options are rejected.',
  'Native bicycle dismount pedestrian/foot modes and metrics are retained per maneuver; W05 must render that walking-bike state explicitly because native instruction text can simply say Continue. Shared strict W02 shape/SI validation is reused only after independent actual native mode checks.',
  'Directed edge_walk validates the complete original route shape with lossless decimal JSON IDs. Only consecutive identical points and zero-geometric endpoint fragments are removed for comparison. No actual path difference or map_snap fallback is allowed. Full protobuf fractional/durable edge-binding and matching acceptance remain separate.',
  'The first 90-case run passed76 and failed14: reverse/exact-node trace endpoint handling, private/destination cycling/walking behavior and bicycle dismount normalization. A diagnostic rerun retained raw engine requests/responses; source access is now guarded before success, native walking-bike modes are retained and zero-traversal tails are handled narrowly. A native private-access penalty clamp was exposed and fixed to its supported bound; clamp warnings fail closed. First failures remain immutable.',
  'An expanded-protocol native attempt failed an existing W02 100ms unit route-context assertion while full CI ran concurrently. The same stable sources passed the full CI race inventory; a separate fresh native retry is recorded. No assertion or existing deadline was relaxed. Earlier supporting native/API passes remain separate from current expanded acceptance.',
  'A fresh expanded native/API run passed all 90 legality cases and 118 HTTPS observations, then failed only schema startup because the shared apps/web AJV installation was unavailable. The runner now installs its own exact package/lock dependency copy in its task-owned runtime; a fresh current native/API/schema run follows. No native assertion was weakened.',
  'A final precision review added exact rational validation of original vehicle JSON numbers and corresponding HTTP/unit controls. The earlier lifecycle/packaging checks passed but their collector failed prerequisite integrity because the independent discovery migration advanced two database catalogue tests. The owning discovery acceptance refreshed those prior proofs with retained snapshots and actual native migration evidence; current routing regression acceptance verifies the refreshed records and current precision sources.',
  'Current full CI/lifecycle/packaging pass. Prior native/rendered scopes are reused only after exact-current input/artifact verification; no new rendered journey is claimed. Source follow-up stays parked, parallel search work is preserved, and no new human action or whole-unit lessons file is due.'
 ]
 proof=dict(schema_version=1,id='P09-W04',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=reports['native']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limits)
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 if any(p.read_bytes()!=raw for p,raw in before.items()):raise ValueError('shared state changed during acceptance')
 target=ROOT/work['P09-W04']['evidence_target'];target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('x') as f:f.write(json.dumps(proof,indent=2)+'\n')
 maps_impl=dict(status='verified',scope=scope,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P09-W04']=dict(id='P09-W04',status='in_progress',input_sha256=inputs,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],maps_implementation=maps_impl,note='Inactive synthetic four-profile legality/API slice verified; actual-source/corpus/product/full original scenario acceptance remains open.')
 work['P09-W04'].update(status='in_progress',last_validated_at_utc=now,execution_note=scope,maps_implementation=maps_impl)
 next_action='P09-W05 / OG14: implement route panel, alternatives, instructions, ordered waypoint editing and cancellation/stale-request protection with the validated profile and coverage candidate. Preserve actual-source/profile completeness/original scenario/production gates, deferred identity and active resources/releases.'
 state.update(active_unit_id='OG14',current_work_package_id='P09-W05',updated_at_utc=now,routing_profile_legality_cases_passed=90,routing_profile_https_observations=reports['native']['https_observations'])
 cp.update(current_task_id='P09-W05',next_safe_action=next_action,updated_at_utc=now)
 events=[json.loads(line) for line in (paths['ci'].parent/'8.stdout').read_text().splitlines() if line.startswith('{')]
 state['application_service_tests_executed']=sum(x.get('Action')=='pass' and 'Test' in x and '/' not in x['Test'] for x in events)
 for d in [state,cp]:d.update(routing_profile_acceptance=str(target.relative_to(ROOT)),routing_profile_evidence={n:str(p.relative_to(ROOT)) for n,p in paths.items()},foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
 for p,d in [(statepath,state),(cppath,cp),(trackerpath,tracker)]:p.write_text(json.dumps(d,indent=2)+'\n')
 (audit/'receipt.json').write_text(json.dumps(dict(status='passed',accepted='P09-W04 inactive maps slice only',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},new_scenario_passes=0,preserved=True,next_safe_action=next_action),indent=2)+'\n')
 print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()

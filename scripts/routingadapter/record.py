#!/usr/bin/env python3
"""Record current W02 maps candidate evidence; preserve full scenario/admission gates."""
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
 for name in ['native','regressions','baseline']:ap.add_argument('--'+name,type=Path,required=True)
 a=ap.parse_args();paths=dict(native=a.native.resolve(),regressions=a.regressions.resolve());reports={n:checked(p) for n,p in paths.items()}
 if len(reports['native']['cases_passed'])!=7 or reports['native']['https_observations']<55:raise ValueError('native inventory incomplete')
 if set(reports['regressions']['reports'])!={'ci','lifecycle','hygiene'}:raise ValueError('regression inventory incomplete')
 for n,rel in reports['regressions']['reports'].items():paths[n]=ROOT/rel;reports[n]=checked(paths[n])
 for rel,h in reports['native']['candidate_files_sha256'].items():
  if sha(ROOT/reports['native']['runtime_directory']/rel)!=h:raise ValueError('candidate drift '+rel)
 statepath=ROOT/'execution/STATE.json';cppath=ROOT/'execution/CHECKPOINT.json';trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
 serialized_before={p:p.read_bytes() for p in [statepath,cppath,trackerpath]}
 state=json.loads(serialized_before[statepath]);cp=json.loads(serialized_before[cppath]);tracker=json.loads(serialized_before[trackerpath]);work={x['id']:x for x in tracker['work_packages']}
 baseline=a.baseline.resolve();old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('scenario/resource/release drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md','contracts/openapi/maps-v1.json','apps/web/src/api-schema.d.ts']:
  if sha(ROOT/n)!=hashes[n]:raise ValueError('preserved original/product contract changed '+n)
 if tracker['maps_first_execution']['active_stage']!='maps_core' or work['P09-W02']['status']!='planned':raise ValueError('unexpected checkpoint')
 if work['P09-W01']['status']!='locally_verified':raise ValueError('missing W01 prerequisite')
 for wid,row in state['work_packages'].items():
  if row.get('status')=='locally_verified' or row.get('maps_implementation',{}).get('status')=='verified':
   p=ROOT/row['evidence_path'];m=json.loads(p.read_text())
   if errors:=evidence_errors(ROOT,m,m['inputs_sha256']):raise ValueError('prior scope drift '+wid+str(errors))
 now=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit=ROOT/'evidence/P09/adapter-acceptance'/stamp;audit.mkdir(parents=True)
 for p in [statepath,cppath,trackerpath]:shutil.copyfile(p,audit/p.name)
 inputs={};artifacts={}
 for n,d in reports.items():
  inputs.update(d['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n]);artifacts.update({str((paths[n].parent/rel).relative_to(ROOT)):h for rel,h in d['artifacts_sha256'].items()})
 for rel,h in reports['native']['candidate_files_sha256'].items():artifacts[str(Path(reports['native']['runtime_directory'])/rel)]=h
 for p in [Path(__file__),ROOT/'docs/development/ROUTING-ADAPTER.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for folder in [baseline,ROOT/'evidence/P09/adapter-runs',ROOT/'evidence/P09/adapter-regressions',ROOT/'evidence/P03/fast-feedback/20261020T132615.906243Z',ROOT/'evidence/P09/adapter-concurrency-audit']:
  for p in folder.rglob('*'):
   if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 # Retain child evidence from failed attempts without treating it as current acceptance.
 for failed in (ROOT/'evidence/P09/adapter-regressions').glob('*/report.json'):
  prior=json.loads(failed.read_text())
  if prior.get('status')!='failed':continue
  for rel in prior.get('reports',{}).values():
   child=ROOT/rel;d=json.loads(child.read_text());artifacts[rel]=sha(child)
   for n,h in d.get('artifacts_sha256',{}).items():
    f=child.parent/n
    if sha(f)!=h:raise ValueError('failed evidence artifact changed '+str(f))
    artifacts[str(f.relative_to(ROOT))]=h
 scope='Verified P09-W02 maps engineering slice: bounded first-party inactive candidate routing and capability API against supervised native arm64 tiny owned W01 graphs, explicit car/auto mapping, immutable context, SI/polyline conversion, ordered waypoints, unsupported mode/options denial, strict budgets, timeout/cancellation/backpressure/recovery and safe telemetry.'
 limits=[
  'Full work-package/OG14/original scenario acceptance remains open. Default cmd/maps-routing still uses the existing unavailable handler. This candidate API is composed in isolated tests only, with a separate schema; no public feature, active release, source admission, India coverage, national build, identity/private journey or production acceptance is claimed.',
  'Car is a synthetic smoke candidate only; full legality/profile corpus belongs to W04. Truck, bicycle, pedestrian, motorcycle and transit remain unavailable. No alternatives, arbitrary options, truck dimensions, departure-time/traffic semantics, exact directed edges or matching are advertised. Existing P02 exact-edge/matching experiments are preserved; their product adapter/scenario assertions remain open.',
  'Coverage and full input/snap/path admission are W03. Requested coordinates and actual leg endpoints remain distinct. Native radius/cutoff is 50 m with a 51 m serialization/endpoint check, not geographic accuracy. Nearby finite native routes and identical-point denial are verified only on this fixture.',
  'Genuine disconnected native graph coverage is not exercised by W02. A frozen protocol-fault unit verifies native HTTP400/code442 NO_ROUTE classification; 503/code442 stays dependency unavailable. The new native API tests separately cover actual paths and explicit HTTP fault proxies, not a real disconnected-component corpus.',
  'Cancellation proves client/upstream connection closure and recovered adapter capacity with barriers; it does not prove immediate preemption of arbitrary Valhalla CPU work. Native timeout, one-handler concurrency and the existing per-peer network controls are bounded; actor/distributed quotas remain later integration.',
  'Seven native/API inventories and 55 HTTPS observations are fresh; full CI/lifecycle/packaging are fresh. Prior source/native/rendered scopes are reused only after exact unchanged input/artifact checks. No new rendered journey, physical-device pass, full scenario pass, whole-unit lessons or human resource action is due.',
  'A retained regression test first exposed explicit empty graph_release being treated as omitted; strict parsing now rejects it before engine work. The first native attempt passed native tests and failed the schema harness for GET-on-POST 405. The checker now uses the documented method-error schema; the failed attempt is retained separately. Main product OpenAPI, generated browser types, original sources, scenario states and active resources/releases are unchanged.'
 ]
 proof=dict(schema_version=1,id='P09-W02',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=reports['native']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limits)
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 if any(p.read_bytes()!=raw for p,raw in serialized_before.items()):raise ValueError('shared execution state changed during acceptance; rerun with the current state')
 target=ROOT/work['P09-W02']['evidence_target'];target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('x') as out:out.write(json.dumps(proof,indent=2)+'\n')
 maps_impl=dict(status='verified',scope=scope,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P09-W02']=dict(id='P09-W02',status='in_progress',input_sha256=inputs,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],maps_implementation=maps_impl,note='Inactive maps candidate verified; mounted product, coverage/profile/exact-edge/matching and full original scenario acceptance remain open.')
 work['P09-W02'].update(status='in_progress',last_validated_at_utc=now,execution_note=scope,maps_implementation=maps_impl)
 next_action='P09-W03 / OG14: implement and verify bounded input, snapped-point and full-path coverage plus genuine no-route states using owned fixtures and the W02 candidate adapter. Preserve product/admission/profile gates, identity deferral, active releases/resources and original scenarios.'
 state.update(active_unit_id='OG14',current_work_package_id='P09-W03',updated_at_utc=now,routing_candidate_native_cases_passed=7,routing_candidate_https_observations=reports['native']['https_observations'])
 cp.update(current_task_id='P09-W03',next_safe_action=next_action,updated_at_utc=now)
 events=[json.loads(line) for line in (paths['ci'].parent/'8.stdout').read_text().splitlines() if line.startswith('{')]
 state['application_service_tests_executed']=sum(x.get('Action')=='pass' and 'Test' in x and '/' not in x['Test'] for x in events)
 for d in [state,cp]:d.update(routing_candidate_acceptance=str(target.relative_to(ROOT)),routing_candidate_evidence={n:str(p.relative_to(ROOT)) for n,p in paths.items()},foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
 for p,d in [(statepath,state),(cppath,cp),(trackerpath,tracker)]:p.write_text(json.dumps(d,indent=2)+'\n')
 receipt=dict(status='passed',accepted='P09-W02 maps candidate slice only',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},new_scenario_passes=0,originals_scenarios_active_release_resources_product_contract_preserved=True,next_safe_action=next_action)
 (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Accept only current verified W01 evidence; preserve scenario/source gates."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(path):
 d=json.loads(path.read_text())
 if not(d.get('status')=='passed' or d.get('passed') is True) or d.get('errors'):raise ValueError('failed report '+str(path))
 if any(sha(ROOT/n)!=h for n,h in d['inputs_sha256'].items()):raise ValueError('input drift '+str(path))
 if any(sha(path.parent/n)!=h for n,h in d['artifacts_sha256'].items()):raise ValueError('artifact drift '+str(path))
 return d
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for name in ['native','regressions','baseline']:ap.add_argument('--'+name,type=Path,required=True)
 a=ap.parse_args();paths=dict(native=a.native.resolve(),regressions=a.regressions.resolve());reports={n:checked(p) for n,p in paths.items()}
 if len(reports['native']['cases_passed'])!=8 or not reports['native']['repeat_build_bytes_equal']:raise ValueError('incomplete native proof')
 if set(reports['regressions']['reports'])!={'ci','lifecycle','hygiene'}:raise ValueError('missing regression inventory')
 for n,rel in reports['regressions']['reports'].items():paths[n]=ROOT/rel;reports[n]=checked(paths[n])
 for rel,h in reports['native']['candidate_files_sha256'].items():
  if sha(ROOT/reports['native']['runtime_directory']/rel)!=h:raise ValueError('candidate drift '+rel)
 statepath=ROOT/'execution/STATE.json';cppath=ROOT/'execution/CHECKPOINT.json';trackerpath=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
 state=json.loads(statepath.read_text());cp=json.loads(cppath.read_text());tracker=json.loads(trackerpath.read_text());work={x['id']:x for x in tracker['work_packages']}
 baseline=a.baseline.resolve();old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text())
 if state['scenarios']!=old['scenarios'] or cp['active_release']!=oldcp['active_release'] or cp['active_resources']!=oldcp['active_resources']:raise ValueError('scenario/resource/release drift')
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md','Makefile']:
  if sha(ROOT/n)!=hashes[n]:raise ValueError('preserved input changed '+n)
 if tracker['maps_first_execution']['active_stage']!='maps_core' or work['P09-W01']['status']!='planned':raise ValueError('unexpected checkpoint')
 for wid in ['P02-W04','P04-W04']:
  if work[wid]['status']!='locally_verified':raise ValueError('prerequisite not verified')
  m=json.loads((ROOT/work[wid]['evidence_target']).read_text())
  if errors:=evidence_errors(ROOT,m,m['inputs_sha256']):raise ValueError(str(errors))
 now=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit=ROOT/'evidence/P09/graph-acceptance'/stamp;audit.mkdir(parents=True)
 for p in [statepath,cppath,trackerpath]:shutil.copyfile(p,audit/p.name)
 inputs={};artifacts={}
 for n,d in reports.items():
  inputs.update(d['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n]);artifacts.update({str((paths[n].parent/rel).relative_to(ROOT)):h for rel,h in d['artifacts_sha256'].items()})
 for rel,h in reports['native']['candidate_files_sha256'].items():artifacts[str((Path(reports['native']['runtime_directory'])/rel))]=h
 for p in [Path(__file__),ROOT/'docs/development/ROUTING-GRAPHS.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for root in [baseline,ROOT/'evidence/P09/graph-runs']:
  for p in root.rglob('*'):
   if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for wid,row in state['work_packages'].items():
  if row.get('status')=='locally_verified' or row.get('maps_implementation',{}).get('status')=='verified':
   p=ROOT/row['evidence_path'];m=json.loads(p.read_text())
   if errors:=evidence_errors(ROOT,m,m['inputs_sha256']):raise ValueError('prior scope drift '+wid+str(errors))
 scope='Locally verified bounded inactive routing graph candidates and supervised native arm64 Valhalla pools on tiny self-authored complete XML: immutable source/config/profile/engine/artifact identity, repeat build equality, graph-aware readiness, graph pinning, corruption/outage recovery and last-good isolation.'
 limits=[
  'No source/rights admission, actual India coverage, national build, production readiness, active release, authenticated/private integration, full graph/profile legality corpus or whole OG14 acceptance. Product calculation remains unavailable until W02 and coverage gates.',
  'P09-T001/T002 and T024 receive bounded synthetic support only; original scenario states remain unchanged. A graph canary is not exhaustive graph correctness or remote-engine attestation. The supervisor owns its engine child and read-only mount; the caller must use the recorded image digest.',
  'Four actual builds: two identical frozen inputs, one profile-only change, one translated source/compatible canary change. Every candidate contains native generated PBF and graph tiles; source snapshots are unmodified. Repeat-build byte equality is measured only for this tiny fixture and native platform.',
  'Eight native inventories and ordinary unit race checks are distinct. Tests include actual graphless liveness/failed route, supervisor refusal, corruption despite cached native graph, stop/restart and independent good pool. Cancellation/protocol fault unit servers are synthetic; full product route/trace cancellation and compatible active-set switching remain later work.',
  'Prior failures are immutable retained attempts: read-only unit corruption fixture, non-verbose/misconfigured status readiness, unread-body cancellation fixture, and an actual wrong graph accepted by distance alone before endpoint checks. No automatic test retries or waived failing assertion.',
  'Current CI, lifecycle and packaging are fresh. Existing unchanged prerequisite/native/map/postal/independent-client/foundation scopes are reused after exact input/artifact checks. No new browser journey or physical-device result is claimed. No new human resource action or whole-unit lessons file is due.'
 ]
 proof=dict(schema_version=1,id='P09-W01',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=reports['native']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limits)
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 target=ROOT/work['P09-W01']['evidence_target'];target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('x') as out:out.write(json.dumps(proof,indent=2)+'\n')
 state['work_packages']['P09-W01']=dict(id='P09-W01',status='locally_verified',input_sha256=inputs,evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],implementation_completed_at_utc=now,note=scope)
 work['P09-W01'].update(status='locally_verified',last_validated_at_utc=now,execution_note=scope)
 for collection in ['implementation_units','phases']:
  for row in tracker[collection]:
   if row['id'] in ['OG14','P09']:row['status']='in_progress'
 next_action='P09-W02 / OG14: implement the bounded first-party public routing adapter and capability discovery from verified W01 candidates under maps-first dependencies. Keep coverage/profile/source gates explicit, identity/session/private integration deferred, and active releases/resources preserved.'
 state.update(active_unit_id='OG14',current_work_package_id='P09-W02',updated_at_utc=now,routing_graph_native_cases_passed=8)
 cp.update(current_task_id='P09-W02',next_safe_action=next_action,updated_at_utc=now)
 events=[json.loads(line) for line in (paths['ci'].parent/'8.stdout').read_text().splitlines() if line.startswith('{')]
 state['application_service_tests_executed']=sum(x.get('Action')=='pass' and 'Test' in x and '/' not in x['Test'] for x in events)
 for d in [state,cp]:d.update(routing_graph_acceptance=str(target.relative_to(ROOT)),routing_graph_evidence={n:str(p.relative_to(ROOT)) for n,p in paths.items()},foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
 for p,d in [(statepath,state),(cppath,cp),(trackerpath,tracker)]:p.write_text(json.dumps(d,indent=2)+'\n')
 receipt=dict(status='passed',accepted='P09-W01 bounded local engineering',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},new_scenario_passes=0,originals_scenarios_active_release_resources_preserved=True,next_safe_action=next_action)
 (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()

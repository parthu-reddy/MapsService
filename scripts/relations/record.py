#!/usr/bin/env python3
"""Record the verified unmounted W06 maps slice without closing identity gates."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(p):
 d=json.loads(p.read_text())
 if not(d.get('status')=='passed' or d.get('passed') is True or d.get('outcome')=='passed_database_foundation') or d.get('errors'):raise ValueError('failed report '+str(p))
 for n,h in d['inputs_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('report input drift '+n)
 for n,h in d['artifacts_sha256'].items():
  if sha(p.parent/n)!=h:raise ValueError('report artifact drift '+n)
 return d

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['native','regressions','browser','baseline']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();baseline=a.baseline.resolve();paths={n:getattr(a,n).resolve() for n in ['native','regressions','browser']};reports={n:checked(p) for n,p in paths.items()}
 if len(reports['native']['cases_passed'])!=6:raise ValueError('incomplete new native inventory')
 if len(reports['browser']['rows'])!=6:raise ValueError('incomplete unchanged-browser verification')
 if set(reports['regressions']['reports'])!={'graph','postal','cache','database','import','telemetry','lifecycle','hygiene','ci'}:raise ValueError('incomplete regressions')
 for n,p in reports['regressions']['reports'].items():paths[n]=ROOT/p;reports[n]=checked(paths[n])
 if len(reports['graph']['cases_passed'])!=8 or len(reports['postal']['cases_passed'])!=9 or len(reports['cache']['cases_passed'])!=7 or len(reports['database']['integration_cases_passed'])!=6 or len(reports['import']['cases_passed'])!=10:raise ValueError('incomplete native regressions')
 observed=json.loads((paths['native'].parent/'results/relations.json').read_text());directions=[r for r in observed if 'fixture' in r]
 if len(directions)!=50:raise ValueError('missing valid directed classifications')
 # All 28 fixtures are invoked twice. Three invalid shapes produce typed errors.
 old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text())
 sp=ROOT/'execution/STATE.json';cp=ROOT/'execution/CHECKPOINT.json';tp=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
 state=json.loads(sp.read_text());checkpoint=json.loads(cp.read_text());tracker=json.loads(tp.read_text());work={w['id']:w for w in tracker['work_packages']}
 if state['scenarios']!=old['scenarios'] or checkpoint['active_release']!=oldcp['active_release'] or checkpoint['active_resources']!=oldcp['active_resources']:raise ValueError('scenario/release/resource drift')
 if any(sha(ROOT/n)!=hashes[n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']):raise ValueError('original source changed')
 if work['P07-W06']['status']!='planned' or tracker['maps_first_execution']['active_stage']!='maps_core':raise ValueError('unexpected checkpoint')
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');now=dt.datetime.now(dt.timezone.utc).isoformat();audit=ROOT/'evidence/P07/relations-acceptance'/stamp;audit.mkdir(parents=True)
 for p in [sp,cp,tp]:shutil.copyfile(p,audit/p.name)
 inputs={};artifacts={}
 for n,d in reports.items():
  inputs.update(d['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n]);artifacts.update({str((paths[n].parent/p).relative_to(ROOT)):h for p,h in d['artifacts_sha256'].items()})
 for p in [Path(__file__),ROOT/'scripts/relations/regressions.py',ROOT/'docs/development/SPATIAL-RELATIONS.md',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for p in baseline.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for p in (ROOT/'evidence/P07/relations-runs').glob('*/report.json'):
  artifacts[str(p.relative_to(ROOT))]=sha(p)
  for n,h in json.loads(p.read_text())['artifacts_sha256'].items():
   if sha(p.parent/n)!=h:raise ValueError('retained failure artifact drift')
   artifacts[str((p.parent/n).relative_to(ROOT))]=h
 reuse=('W06 adds an unmounted read-only relation domain and additive migration 0011, with a bounded SECURITY DEFINER wrapper around the unchanged operator-only exact classifier. '
        'Existing application handlers, stores, graph builder, previous migrations, frontend, provider/session/permissions and source originals are unchanged. '
        'Only Makefile appends a reusable native target and two database test catalogues advance to eleven migrations with version twelve reserved for injected failures. '
        'Current six relation inventories, eight graph inventories, nine postal API inventories, seven actual Valkey/cache inventories, six native database and ten postal-import inventories, telemetry/lifecycle/packaging and full local CI validate affected shared boundaries. '
        'Exact browser input and artifact checks reuse the prior 80 explorer, 120 map and 70 foundation rendered cells in their original scopes. No fresh browser, authenticated HTTP journey, private adapter, scenario-status advancement, source admission or production acceptance is claimed.')
 allowed={'Makefile','internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go'};prepared=[]
 for group in ['work_packages','scenarios']:
  for key,row in state[group].items():
   accepted=row.get('status') in ['passed','locally_verified'] or row.get('maps_implementation',{}).get('status')=='verified'
   if not accepted or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];prior=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if not drift:continue
   if set(drift)-allowed or any(hashes[n]!=v['before'] for n,v in drift.items()):raise ValueError('unexpected predecessor drift '+key+str(list(drift)))
   for artifact in prior['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:raise ValueError('historical artifact drift '+artifact['path'])
   backup=audit/'previous-proofs'/group/key/'manifest.json';backup.parent.mkdir(parents=True);backup.write_bytes(path.read_bytes())
   context=audit/(key+'-refresh.json');context.write_text(json.dumps(dict(id=key,changed_inputs=drift,previous_manifest=str(backup.relative_to(ROOT)),reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},scope=reuse),indent=2)+'\n');rel=str(context.relative_to(ROOT))
   migration='internal/platform/database/sql/migrations/0011_spatial_relation_read.sql'
   value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},migration:sha(ROOT/migration),rel:sha(context)},'artifacts':[*prior['artifacts'],dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=rel,sha256=sha(context)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
   if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
   prepared.append((group,key,row,path,value))
 scope='Verified P07-W06 maps/domain implementation: bounded unmounted explicit/public-postal spatial relations, exact canonical classification/metres, finite release-pinned signed pages, full inline geometry, strict budgets, cancellation and official-cache isolation on tiny owned fixtures.'
 limitations=[reuse,
  'Full work-package and P07-T032–T039 acceptance remain in progress: authenticated POST admission, private-resource integration and original cross-owner acceptance wait until the identity stage. Trusted fixed actors are engineering inputs, not user sessions. No new human resource request is necessary.',
  'Twenty-eight frozen fixtures run in both directions: fifty successful classifications and six typed invalid-input results. The three-metre diagnostic remains separate from exact DISJOINT. Independent GeographicLib metric tolerance is 2e-6 metres. No geometry repair or precision reduction is performed.',
  'Bounds: 1 MiB uncompressed request/response, 25000 aggregate vertices, 100 parts and 100 holes per geometry, 128 candidates, 32-result page, 3-second context, 2-second statement, 500-ms lock, one-second rollback cleanup. Request bytes, vertices, parts, holes and candidates have actual inclusive boundary checks. These engineering defaults are not national capacity evidence.',
  'Client cancellation and deadline tests observe real blocked SQL before cancellation, verify no active orphan remains and verify recovered pool capacity. No persistent job is created. Actual deployed transport compression, actor quota/concurrency integration and authenticated cancellation remain deferred.',
  'The first unit fixture exposed incompatible aggregate multipart and candidate budgets; per-geometry parts/holes with aggregate vertices corrected the usable independent limits. The first native oracle incorrectly expected topology status for a malformed geometry kind and denied an existing foundation spatial-fixture SELECT privilege. Both harness expectations were corrected without changing those existing privileges; failed runs and the initial gofmt parse failure are retained.',
  'Postal selection accepts only explicit finite public IN IDs and matching release/boundary provenance; private/unknown selectors are uniformly unavailable. Source/rights admission, full India coverage, geographic expansion, physical devices, active publication and production readiness stay open.'
 ]
 proof=dict(schema_version=1,id='P07-W06',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=reports['native']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 target=ROOT/work['P07-W06']['evidence_target']
 if target.exists():raise ValueError('canonical proof already exists')
 for group,key,row,path,value in prepared:
  path.write_text(json.dumps(value,indent=2)+'\n')
  if group=='work_packages':row['input_sha256']=value['inputs_sha256'];work[key]['last_validated_at_utc']=now
 target.parent.mkdir(parents=True);target.write_text(json.dumps(proof,indent=2)+'\n')
 slice=dict(status='verified',scope=scope,evidence_path=str(target.relative_to(ROOT)),verified_at_utc=now)
 state['work_packages']['P07-W06']=dict(id='P07-W06',status='in_progress',evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,maps_implementation=slice,scope=scope)
 work['P07-W06'].update(status='in_progress',last_validated_at_utc=now,maps_implementation=slice,execution_note=scope+' Authenticated/private/full original scenario acceptance remains deferred.')
 next_action='P09-W01 / OG14: build bounded versioned routing graph artifacts and a candidate serving pool using verified P04-W04/P02-W04 and tiny owned fixtures. Continue row-2 postal/routing/search priority before areas. Measure resources and preserve data/failed evidence/active releases. No national build, source admission, publication or login/session development.'
 state.update(active_unit_id='OG14',current_work_package_id='P09-W01',updated_at_utc=now,spatial_relations_native_cases_passed=6)
 checkpoint.update(current_task_id='P09-W01',next_safe_action=next_action,updated_at_utc=now)
 for u in tracker['implementation_units']:
  if u['id']=='OG12':u['status']='in_progress'
 ciout=paths['ci'].parent/'8.stdout';tests=[json.loads(line) for line in ciout.read_text().splitlines() if line.startswith('{')];state['application_service_tests_executed']=sum(r.get('Action')=='pass' and 'Test' in r and '/' not in r['Test'] for r in tests)
 for obj in [state,checkpoint]:obj.update(spatial_relations_acceptance=str(target.relative_to(ROOT)),spatial_relations_evidence={n:str(p.relative_to(ROOT)) for n,p in paths.items()},foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
 for p,d in [(sp,state),(cp,checkpoint),(tp,tracker)]:p.write_text(json.dumps(d,indent=2)+'\n')
 receipt=dict(status='passed',accepted='P07-W06 unmounted maps/domain slice only',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},prior_proofs_refreshed=[key for _,key,_,_,_ in prepared],new_original_scenarios_passed=0,full_work_package_status='in_progress',next_safe_action=next_action)
 (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()

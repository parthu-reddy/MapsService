#!/usr/bin/env python3
"""Record W03 measured API/cache proof and archive affected predecessor contexts."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checked(path):
 d=json.loads(path.read_text())
 if not (d.get('status')=='passed' or d.get('passed') is True or d.get('outcome')=='passed_database_foundation') or d.get('errors'):raise ValueError('failed report '+str(path))
 for n,h in d['inputs_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('report input drift '+n)
 for n,h in d['artifacts_sha256'].items():
  if sha(path.parent/n)!=h:raise ValueError('report artifact drift '+n)
 return d

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['cache','regressions','browser','baseline']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();baseline=a.baseline.resolve();paths={n:getattr(a,n).resolve() for n in ['cache','regressions','browser']};reports={n:checked(p) for n,p in paths.items()}
 if len(reports['cache']['cases_passed'])!=7 or set(reports['cache']['dependency_controls'])!={'cache-down','cache-up','database-down','database-up'}:raise ValueError('incomplete cache inventory')
 http=json.loads((paths['cache'].parent/'http-schemas.stdout').read_text())
 if http['http_observations']!=76 or len(http['response_families'])!=6:raise ValueError('incomplete HTTP schemas')
 if len(reports['browser']['cells'])!=4 or not all(c['exact_runtime_assets_equal'] for c in reports['browser']['cells']):raise ValueError('browser reuse not current')
 expected={'graph','postal','database','import','telemetry','lifecycle','hygiene','ci'}
 if set(reports['regressions']['reports'])!=expected:raise ValueError('incomplete regressions')
 for n,p in reports['regressions']['reports'].items():paths[n]=ROOT/p;reports[n]=checked(paths[n])
 if len(reports['graph']['cases_passed'])!=8 or len(reports['postal']['cases_passed'])!=9:raise ValueError('incomplete predecessor native checks')
 old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());basehash=json.loads((baseline/'hashes.json').read_text())
 sp=ROOT/'execution/STATE.json';cp=ROOT/'execution/CHECKPOINT.json';tp=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
 state=json.loads(sp.read_text());checkpoint=json.loads(cp.read_text());tracker=json.loads(tp.read_text());work={w['id']:w for w in tracker['work_packages']}
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=basehash[n]:raise ValueError('original source drift')
 if state['scenarios']!=old['scenarios'] or checkpoint['active_release']!=oldcp['active_release'] or checkpoint['active_resources']!=oldcp['active_resources']:raise ValueError('scenario/release/resource drift')
 if work['P07-W02']['status']!='locally_verified' or work['P07-W03']['status']!='planned' or tracker['maps_first_execution']['active_stage']!='maps_core':raise ValueError('unexpected work state')
 now=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit=ROOT/'evidence/P07/cache-acceptance'/stamp;audit.mkdir(parents=True)
 for p in [sp,cp,tp]:shutil.copyfile(p,audit/p.name)
 inputs={};artifacts={}
 for n,d in reports.items():
  inputs.update(d['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n]);artifacts.update({str((paths[n].parent/p).relative_to(ROOT)):h for p,h in d['artifacts_sha256'].items()})
 for p in [Path(__file__),ROOT/'scripts/postalcache/regressions.py',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 for p in baseline.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 for path in (ROOT/'evidence/P07/cache-runs').glob('*/report.json'):
  artifacts[str(path.relative_to(ROOT))]=sha(path)
  d=json.loads(path.read_text())
  for n,h in d['artifacts_sha256'].items():
   if sha(path.parent/n)!=h:raise ValueError('failed-run artifact drift')
   artifacts[str((path.parent/n).relative_to(ROOT))]=h
 reuse=('P07-W03 changes the opt-in public postal read path only: release/context-signed Valkey pages with bounded database fallback, signed pagination, explicit full canonical inline GeoJSON, response/query bounds and conditional geometry. '
        'Existing direct postal APIs retain their missing/incomplete/unknown meanings; native test setup adds an opt-in cache fixture hook. Makefile appends postal-cache-test; OpenAPI/generated erased types add page fields/inline schema/header parameters and the postal HTTP validator now accepts both observed formats. '
        'Current seven W03 native inventories and 76 actual HTTPS schema observations, eight graph inventories/28 frozen topology fixtures, nine W01 API inventories, native telemetry/lifecycle/packaging and full local CI pass. '
        'Exact unchanged database/import reports are reused after current input/artifact verification. Four current root/subpath map/foundation builds exactly equal the prior rendered assets. '
        'Existing identity/routing/ingestion/public-map/browser behavior is reused only within its original scope. There is no new rendered journey, full original scenario pass, actual-source admission, national capacity, active release or production acceptance.')
 allowed={'Makefile','contracts/openapi/maps-v1.json','apps/web/src/api-schema.d.ts','docs/development/POSTAL-API.md','scripts/postal/check_contract.mjs','internal/postal/store.go','internal/postal/handler.go','internal/postal/config.go','internal/postal/native_integration_test.go'}
 additions={str(p.relative_to(ROOT)):sha(p) for p in (ROOT/'internal/postal').glob('*.go')};prepared=[]
 for group in ['work_packages','scenarios']:
  for key,row in state[group].items():
   accepted=row.get('status') in ['passed','locally_verified'] or row.get('maps_implementation',{}).get('status')=='verified'
   if not accepted or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];prior=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if not drift:continue
   if set(drift)-allowed or any(n in basehash and basehash[n]!=v['before'] for n,v in drift.items()):raise ValueError('unexpected predecessor drift '+key+str(list(drift)))
   for artifact in prior['artifacts']:
    if sha(ROOT/artifact['path'])!=artifact['sha256']:raise ValueError('historical artifact drift')
   backup=audit/'previous-proofs'/group/key/'manifest.json';backup.parent.mkdir(parents=True);backup.write_bytes(path.read_bytes())
   context=audit/(key+'-refresh.json');context.write_text(json.dumps(dict(id=key,changed_inputs=drift,previous_manifest=str(backup.relative_to(ROOT)),previous_manifest_sha256=sha(backup),reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},scope=reuse),indent=2)+'\n');rel=str(context.relative_to(ROOT))
   value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{n:v['after'] for n,v in drift.items()},**additions,rel:sha(context)},'artifacts':[*prior['artifacts'],dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),dict(path=rel,sha256=sha(context)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
   if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
   prepared.append((group,key,row,path,value))
 scope='Locally verified P07-W03 synthetic postal Valkey cache/fallback, release-signed cursor pagination, explicit canonical inline neighbour GeoJSON, conditional geometry and bounded response/query contracts.'
 limitations=[reuse,
  'Seven new native inventories use a precomputed authored graph read fixture; W02 separately builds exact topology. Actual India-source/rights/quality admission, full original scenario procedures, rendered explorer and production gates remain open. Cache/database stops and 20 concurrent serving-configuration selections are fixture engineering, not a production activation or operator acceptance.',
  'The database remains the authority for release/source/graph metadata even on warm cache hits. Cache failures cannot mask database unavailability. Entries last 60 seconds; cursors last five minutes. Same private 32-byte signing key is needed across replicas/release configurations; default process-local random keys invalidate cursors on restart.',
  'Native Valkey uses authenticated plaintext on the isolated owned internal network. Verified production TLS/config guards and actual local TLS RESP transport/bad-frame checks pass in Go tests; no production certificate/deployment or cache-cluster capacity acceptance is implied. HTTP remains no-store with conditional canonical geometry, and there is no private data cache.',
  'Inclusive total candidate 128, inline vertices 20000, summary bytes 102400 and inline/detail bytes 1048576 are engineering limits. Actual 127/128/129 and 19999/20000/20001 boundaries pass. The existing encoded output L-1/L/L+1 unit test is retained. Smaller-page recovery never substitutes simplified geometry or links.',
  'First summary oracle incorrectly treated office point coordinates as bulk boundary geometry; the first restored admin connection was closed at a subtest boundary. A broad edit also inserted the opt-in suite hook in both normal and deferred output paths, causing a second setup invocation after DB restart. Both failed attempts are retained, the hook is singular and the final current full native inventory passes.'
 ]
 proof=dict(schema_version=1,id='P07-W03',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=reports['cache']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
 if errors:=evidence_errors(ROOT,proof,inputs):raise ValueError(str(errors))
 target=ROOT/work['P07-W03']['evidence_target']
 if target.exists():raise ValueError('canonical proof exists')
 for group,key,row,path,value in prepared:
  path.write_text(json.dumps(value,indent=2)+'\n')
  if group=='work_packages':row['input_sha256']=value['inputs_sha256'];work[key]['last_validated_at_utc']=now
 target.parent.mkdir(parents=True);target.write_text(json.dumps(proof,indent=2)+'\n')
 state['work_packages']['P07-W03']=dict(id='P07-W03',status='locally_verified',evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,implementation_completed_at_utc=now,scope=scope)
 work['P07-W03'].update(status='locally_verified',implementation_completed_at_utc=now,last_validated_at_utc=now,execution_note=scope+' Actual-source/full original scenarios/rendered explorer and production gates remain open.')
 state.update(active_unit_id='OG11',current_work_package_id='P07-W04',updated_at_utc=now)
 next_action='P07-W04 / OG11 implement the public postal explorer with select/search, bounded release-pinned neighbour pages, exact geometry highlighting, edge/corner distinctions and an accessible sidebar. Use verified P07-W03 and P06-W04 maps slices; add rendered root/subpath E2E with owned fixtures. Preserve source/graph/data/failed evidence and active previews. Actual India admission/rights/coverage and full acceptance stay open; login/sessions remain deferred.'
 checkpoint.update(current_task_id='P07-W04',next_safe_action=next_action,updated_at_utc=now)
 for obj in [state,checkpoint]:obj.update(postal_cache_evidence=str(paths['cache'].relative_to(ROOT)),postal_cache_acceptance=str(target.relative_to(ROOT)),postal_cache_regressions=str(paths['regressions'].relative_to(ROOT)),postal_cache_browser_reuse=str(paths['browser'].relative_to(ROOT)),foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
 state.update(postal_cache_native_cases_passed=7,postal_cache_http_observations=76)
 ciout=paths['ci'].parent/'8.stdout';tests=[json.loads(line) for line in ciout.read_text().splitlines() if line.startswith('{')];state['application_service_tests_executed']=sum(r.get('Action')=='pass' and 'Test' in r and '/' not in r['Test'] for r in tests)
 for p,d in [(sp,state),(cp,checkpoint),(tp,tracker)]:p.write_text(json.dumps(d,indent=2)+'\n')
 receipt=dict(status='passed',accepted='P07-W03 local synthetic cache/API engineering',reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},prior_proofs_refreshed=[key for _,key,_,_,_ in prepared],new_original_scenarios_passed=0,scenario_statuses_preserved=state['scenarios']==old['scenarios'],next_safe_action=next_action)
 (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()

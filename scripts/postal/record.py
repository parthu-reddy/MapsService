#!/usr/bin/env python3
"""Record verified W01 postal engineering and reconcile affected prior proof."""
from pathlib import Path
import argparse,copy,datetime as dt,hashlib,json,shutil,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(path):
 r=json.loads(path.read_text());ok=r.get('passed') is True or r.get('status')=='passed' or r.get('outcome')=='passed_database_foundation'
 if not ok or r.get('errors'):raise ValueError('failed report '+str(path))
 for n,h in r['inputs_sha256'].items():
  if sha(ROOT/n)!=h:raise ValueError('changed report input '+n)
 for n,h in r['artifacts_sha256'].items():
  if sha(path.parent/n)!=h:raise ValueError('changed report artifact '+n)
 return r

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['regressions','browser','gateway','baseline']:ap.add_argument('--'+n,type=Path,required=True)
 a=ap.parse_args();paths={n:getattr(a,n).resolve() for n in ['regressions','browser','gateway']};reports={n:read(p) for n,p in paths.items()}
 required={'postal','database','import','telemetry','lifecycle','hygiene','ci'}
 if set(reports['regressions']['reports'])!=required:raise ValueError('incomplete regression report set')
 for n,p in reports['regressions']['reports'].items():paths[n]=ROOT/p;reports[n]=read(paths[n])
 if len(reports['postal']['cases_passed'])!=9 or len(reports['database']['integration_cases_passed'])!=6 or len(reports['import']['cases_passed'])!=10:raise ValueError('incomplete native inventories')
 http=json.loads((paths['postal'].parent/'http-schemas.stdout').read_text())
 if http['status']!='passed' or http['http_observations']<36 or len(http['response_families'])!=5:raise ValueError('incomplete HTTP contracts')
 if len(reports['browser']['cells'])!=4 or not all(c['exact_runtime_assets_equal'] for c in reports['browser']['cells']):raise ValueError('browser reuse boundary not verified')
 baseline=a.baseline.resolve();basehash=json.loads((baseline/'hashes.json').read_text());oldstate=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text())
 for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
  if sha(ROOT/n)!=basehash[n]:raise ValueError('original changed')
 sp=ROOT/'execution/STATE.json';tp=ROOT/'docs/implementation-plan/PLAN-TRACKER.json';cp=ROOT/'execution/CHECKPOINT.json'
 state=json.loads(sp.read_text());tracker=json.loads(tp.read_text());checkpoint=json.loads(cp.read_text());work={w['id']:w for w in tracker['work_packages']}
 if state['scenarios']!=oldstate['scenarios'] or checkpoint['active_release']!=oldcp['active_release']:raise ValueError('scenario or active release drift')
 if work['P04-W02']['status']!='locally_verified' or tracker['maps_first_execution']['active_stage']!='maps_core':raise ValueError('missing prerequisite')
 if work['P07-W01']['status']!='planned':raise ValueError('existing postal progress; review before replacement')
 now=dt.datetime.now(dt.timezone.utc).isoformat();stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');audit=ROOT/'evidence/P07/acceptance'/stamp;audit.mkdir(parents=True)
 for p in [sp,tp,cp]:shutil.copyfile(p,audit/p.name)
 for n in ['PROGRESS.md','phased-plan/README.md','docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md']:
  dst=audit/'before-documents'/n;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,dst)
 inputs={};artifacts={}
 for n,r in reports.items():
  inputs.update(r['inputs_sha256']);artifacts[str(paths[n].relative_to(ROOT))]=sha(paths[n])
  for name,h in r['artifacts_sha256'].items():artifacts[str((paths[n].parent/name).relative_to(ROOT))]=h
 for p in [Path(__file__),ROOT/'scripts/postal/regressions.py',ROOT/'scripts/postal/browser_reuse.py',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md']:inputs[str(p.relative_to(ROOT))]=sha(p)
 reuse=('P07-W01 adds a separate public postal read model/migration 0009, an opt-in TLS/private-file configured spatial reader, canonical country-qualified routes and additive OpenAPI/generated types. '
        'Existing edge/identity/session/permission/delivery/routing/ingestion/engine logic, earlier migrations, dependency locks, source uploads and active releases are unchanged. '
        'Default postal lookup stays unavailable. Current nine-case postal, six-case database, ten-case P04 postal import, five-case native telemetry, eight-case lifecycle, five-case packaging and full local CI exercise the changed shared boundaries. '
        'Database catalogue/future-version cleanup expectations advance from eight/nine to nine/ten. Telemetry adds three finite postal operation labels and explicit safe error labels; its native test mounts the new country route. '
        'The Makefile only appends postal-api-test; the gateway example adds the country-qualified public postal matcher. Four freshly rebuilt root/subpath public-map/foundation browser asset sets match every prior emitted file exactly. '
        'Prior rendered/identity/data/engine/source evidence is reused only within its original unchanged behavior scope, with all old artifacts hash-verified. No fresh browser, engine, full scenario, source-rights, physical-device, publication or production acceptance is claimed.')
 allowed={'Makefile','cmd/maps-spatial/main.go','internal/spatial/handler.go','internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go','contracts/openapi/maps-v1.json','apps/web/src/api-schema.d.ts','deploy/Caddyfile.production.example','internal/platform/httpapi/telemetry.go','internal/platform/httpapi/telemetry_test.go'}
 additions={str(p.relative_to(ROOT)):sha(p) for p in [*list((ROOT/'internal/postal').glob('*.go')),ROOT/'internal/platform/database/sql/migrations/0009_postal_read_models.sql']}
 prepared=[]
 for group in ['work_packages','scenarios']:
  for identifier,row in state[group].items():
   accepted=row.get('status') in ['passed','locally_verified'] or row.get('maps_implementation',{}).get('status')=='verified'
   if not accepted or not row.get('evidence_path'):continue
   path=ROOT/row['evidence_path'];prior=json.loads(path.read_text());drift={n:dict(before=h,after=sha(ROOT/n)) for n,h in prior['inputs_sha256'].items() if sha(ROOT/n)!=h}
   if not drift:continue
   if set(drift)-allowed or any(basehash[n]!=v['before'] for n,v in drift.items()):raise ValueError('unexpected predecessor drift '+identifier+str(list(drift)))
   for f in prior['artifacts']:
    if sha(ROOT/f['path'])!=f['sha256']:raise ValueError('historical artifact changed '+f['path'])
   backup=audit/'previous-proofs'/group/identifier/'manifest.json';backup.parent.mkdir(parents=True);backup.write_bytes(path.read_bytes())
   context=audit/(identifier+'-refresh.json');context.write_text(json.dumps(dict(id=identifier,previous_manifest_sha256=sha(backup),previous_manifest=str(backup.relative_to(ROOT)),changed_inputs=drift,current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},scope=reuse),indent=2)+'\n');rel=str(context.relative_to(ROOT))
   value={**prior,'finished_at_utc':now,'command':[sys.executable,*sys.argv],'inputs_sha256':{**prior['inputs_sha256'],**{n:d['after'] for n,d in drift.items()},**additions,rel:sha(context)},'artifacts':[*prior['artifacts'],dict(path=rel,sha256=sha(context)),dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup)),*[dict(path=str(p.relative_to(ROOT)),sha256=sha(p)) for p in paths.values()]],'limitations':[*prior['limitations'],reuse]}
   if errors:=evidence_errors(ROOT,value,value['inputs_sha256']):raise ValueError(str(errors))
   prepared.append((group,identifier,row,path,value))
 # Include exact old sources, retained first failures and superseded inventories.
 for p in baseline.rglob('*'):
  if p.is_file():artifacts[str(p.relative_to(ROOT))]=sha(p)
 historical=[]
 for d in ['api-runs','regressions','regression-reconciliation','gateway']:
  for p in sorted((ROOT/'evidence/P07'/d).glob('*/report.json')):
   if p not in paths.values():historical.append(str(p.relative_to(ROOT)));artifacts[str(p.relative_to(ROOT))]=sha(p)
 for p in [ROOT/'evidence/P03/database-runs/20261020T092741.686619Z/report.json',ROOT/'evidence/P04/postal-import-runs/20261020T092741.705114Z/report.json',ROOT/'evidence/P03/telemetry/20261020T093102.160970Z/report.json']:
  artifacts[str(p.relative_to(ROOT))]=sha(p);historical.append(str(p.relative_to(ROOT)))
 limitations=[reuse,
  'Local synthetic public API engineering only. No actual India source admission, rights/coverage, public deployment, active data release, graph generation, capacity or production readiness. Original scenario statuses and all external gates are preserved.',
  'The actual P01/P04 adapters parse and stage self-authored tiny inputs; a test-only operator copies them into separate read tables. The API has SELECT only and no promotion/write or latest-release selection. A manually populated graph fixture tests complete-empty state, not W02 topology calculation.',
  'No W01 browser UI was added. Full P07-T004 sidebar and P07-W04 explorer journeys, actual source/graph pairs and full original scenario preconditions remain open. Existing browser results are reused only after four exact current rebuild comparisons.',
  'W03 owns cache/fallback, conditional requests, pagination and release-switch protocols. W01 uses no-store, a fixed snapshot, repeatable-read and explicit mismatch errors. Preliminary inclusive bounds are 128 offices/candidates/summary rows and 1 MiB encoded output; large results return TOO_COMPLEX, never silent truncation.',
  'The local native database is amd64-emulated PostGIS and Go is arm64 in a capped worker. HTTPS uses an owned test certificate; private-file/TLS configuration guards are unit-tested, not production database certificate/deployment acceptance.',
  'First runner path failure, stale database fault-cleanup oracle, telemetry test-route mount failure and pinned Caddy file-capability startup failure are retained. The Caddy syntax check passes with only its existing binary-required NET_BIND_SERVICE capability and no network. The original concurrent postal preservation failure remains failed; exact Docker events identify the concurrent owned database cleanup. Fresh required checks then ran sequentially; selective resume reuses only exact-current passing database/import reports.'
 ]
 scope='Locally verified P07-W01 public postal identity/directory/geometry/point and read-state APIs over pinned synthetic PostGIS snapshots; unknown, geometry-unavailable, incomplete and complete-empty are distinct.'
 proof=dict(schema_version=1,id='P07-W01',status='passed',scope=scope,command=[sys.executable,*sys.argv],started_at_utc=reports['postal']['started_at_utc'],finished_at_utc=now,inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
 if errors:=evidence_errors(ROOT,proof,proof['inputs_sha256']):raise ValueError(str(errors))
 target=ROOT/work['P07-W01']['evidence_target']
 if target.exists():raise ValueError('canonical proof already exists')
 # All verification completes before mutating recorded progress.
 for group,identifier,row,path,value in prepared:
  path.write_text(json.dumps(value,indent=2)+'\n')
  if group=='work_packages':
   row['input_sha256']=value['inputs_sha256'];work[identifier]['last_validated_at_utc']=now
 target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(proof,indent=2)+'\n')
 work['P07-W01'].update(status='locally_verified',implementation_completed_at_utc=now,last_validated_at_utc=now,execution_note=scope+' Actual-source admission and full original scenario/UI gates remain open.')
 for unit in tracker['implementation_units']:
  if unit['id']=='OG11':unit['status']='in_progress'
 state['work_packages']['P07-W01']=dict(id='P07-W01',status='locally_verified',evidence_path=str(target.relative_to(ROOT)),evidence=[str(target.relative_to(ROOT))],input_sha256=inputs,implementation_completed_at_utc=now,scope=scope)
 state.update(active_unit_id='OG11',current_work_package_id='P07-W02',updated_at_utc=now)
 next_action='P07-W02 / OG11 build exact edge/corner relationship graph and separate quality diagnostics from the verified P07-W01 postal read model and P02-W06 topology oracle. Preserve original sources, inactive candidates, failed evidence and previews. Actual-source admission/rights/India coverage stay open; login/sessions remain deferred under maps-first.'
 checkpoint.update(current_task_id='P07-W02',next_safe_action=next_action,updated_at_utc=now)
 for obj in [state,checkpoint]:obj.update(postal_api_evidence=str(paths['postal'].relative_to(ROOT)),postal_api_acceptance=str(target.relative_to(ROOT)),postal_api_regressions=str(paths['regressions'].relative_to(ROOT)),postal_api_browser_reuse=str(paths['browser'].relative_to(ROOT)),foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)))
 state['postal_api_native_cases_passed']=9;state['postal_api_http_observations']=http['http_observations']
 for p,v in [(sp,state),(tp,tracker),(cp,checkpoint)]:p.write_text(json.dumps(v,indent=2)+'\n')
 receipt=dict(status='passed',accepted='P07-W01 local synthetic public API',current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},prior_proofs_refreshed=[id for _,id,_,_,_ in prepared],new_full_scenarios_passed=0,original_scenario_statuses_preserved=state['scenarios']==oldstate['scenarios'],historical_runs=historical,next_safe_action=next_action)
 (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(status='passed',evidence=str(target.relative_to(ROOT)),receipt=str((audit/'receipt.json').relative_to(ROOT)),refreshed=len(prepared)),indent=2))
if __name__=='__main__':main()

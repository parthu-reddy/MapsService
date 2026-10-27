#!/usr/bin/env python3
"""Close the bounded functional batch with current proof and original-gate preservation."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/testing'),str(ROOT/'scripts/implementation'),str(ROOT/'scripts/dev'),str(ROOT/'tools')]
from audit_prerequisites import ObservedFiles
from review_maps_core import supported,audit_manifest,record_errors
from owned_process import install_cancellation,run as owned_run
import validate_execution

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--regional',type=Path,required=True);ap.add_argument('--shared',type=Path,required=True);ap.add_argument('--legacy',type=Path,required=True);ap.add_argument('--cleanup',type=Path,required=True);a=ap.parse_args();rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P13/regional-final'/rid;out.mkdir(parents=True);clock=time.monotonic();files=ObservedFiles(ROOT);errors=[];commands=[];proofs={};accepted={};inputs={};install_cancellation()
 def rel(p):return str(p.resolve().relative_to(ROOT))
 def sha(p):return files.sha(rel(p))
 def write(p,d,indent=2):p.write_text(json.dumps(d,indent=indent)+'\n')
 def call(stage,argv,timeout=240):
  at=time.monotonic();result=owned_run(argv,cwd=ROOT,timeout=timeout,grace=15);(out/(stage+'.stdout')).write_text(result.stdout);(out/(stage+'.stderr')).write_text(result.stderr);commands.append(dict(operation='regional_final',stage=stage,run_id=rid,argv=argv,exit_code=result.returncode,elapsed_seconds=time.monotonic()-at));print(json.dumps(dict(stage=stage,exit_code=result.returncode)),flush=True)
  if result.returncode:raise ValueError(stage+'_failed')
 def accept(path):
  path=path.resolve();d=json.load(open(path));name=rel(path)
  if d.get('errors') or not(d.get('status')=='passed' or d.get('passed') is True):raise ValueError('unpassed_report:'+name)
  for n,h in d.get('inputs_sha256',{}).items():
   if files.sha(n)!=h:raise ValueError('current_input_drift:'+name+':'+n)
  for n,h in d.get('artifacts_sha256',{}).items():
   if sha(path.parent/n)!=h:raise ValueError('report_artifact_drift:'+name+':'+n)
  accepted[name]=dict(sha256=sha(path),scope=d.get('scope'),status='passed');return d
 report=dict(status='running',errors=[],production_ready=False,scope='Functional local real-source Bengaluru application only. Original package/scenario/unit/source/India/device/operator and production acceptance are not promoted.')
 write(out/'report.json',report)
 try:
  regional=accept(a.regional);shared=accept(a.shared);legacy=accept(a.legacy)
  required={'twelve_actual_source_mode_canaries_and_exact_native_walks','actual_search_details_selected_postal_and_incomplete_states','coverage_duplicates_unknown_fields_and_query_rejection','native_outage_recovery_without_rebuild','persistent_restart_and_same_explicit_pin','browser-root_chromium_firefox','browser-subpath_chromium_firefox','current_models_and_focused_race'}
  if set(regional['cases_passed'])!=required:raise ValueError('regional_inventory_incomplete')
  if set(shared['reports'])!={'ci','lifecycle','packaging'}:raise ValueError('shared_inventory_incomplete')
  children={k:accept(ROOT/n) for k,n in shared['reports'].items()}
  if len(children['lifecycle']['cases_passed'])!=8 or len(children['packaging']['cases_passed'])!=5:raise ValueError('shared_case_inventory_incomplete')
  if legacy.get('stats',{}).get('expected')!=2 or any(legacy.get('stats',{}).get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('legacy_browser_inventory_incomplete')
  cleanup=json.load(open(a.cleanup));
  if cleanup.get('status') not in ['passed','refused_active_runtime'] or cleanup.get('errors'):raise ValueError('cleanup_receipt_incomplete')
  for label in ['audit','apply']:
   path=ROOT/cleanup[label];receipt=json.load(open(path))
   if receipt.get('status')!='passed' or receipt.get('errors'):raise ValueError('cleanup_'+label+'_failed')
   if label=='apply' and sha(path)!=cleanup['apply_sha256']:raise ValueError('cleanup_apply_drift')
   accepted[rel(path)]=dict(sha256=sha(path),scope=receipt.get('scope'),status='passed')
  accepted[rel(a.cleanup)]=dict(sha256=sha(a.cleanup),scope=cleanup.get('scope'),status=cleanup['status'])
  for stage,argv in [('syntax',['python3','-m','py_compile',*[str(p.relative_to(ROOT)) for p in (ROOT/'scripts/regional').glob('*.py')],'scripts/implementation/preserve_regional_history.py']),('diff',['git','diff','--check']),('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]:call(stage,argv)
  # Freeze final execution coordination only after the actual runtime/shared
  # gates pass. All original statuses/dependencies/active production remain.
  baseline=ROOT/'evidence/P13/regional-baseline/20261026T075627.325851Z';old=json.load(open(baseline/'sources/execution/STATE.json.snapshot'));oldcp=json.load(open(baseline/'sources/execution/CHECKPOINT.json.snapshot'));oldtracker=json.load(open(baseline/'sources/docs/implementation-plan/PLAN-TRACKER.json.snapshot'));state=json.load(open(ROOT/'execution/STATE.json'));cp=json.load(open(ROOT/'execution/CHECKPOINT.json'));tracker=json.load(open(ROOT/'docs/implementation-plan/PLAN-TRACKER.json'))
  preserved=dict(work_statuses={k:v['status'] for k,v in state['work_packages'].items()}=={k:v['status'] for k,v in old['work_packages'].items()},scenario_statuses={k:v['status'] for k,v in state['scenarios'].items()}=={k:v['status'] for k,v in old['scenarios'].items()},dependencies_and_statuses={w['id']:(w['status'],w['dependencies']) for w in tracker['work_packages']}=={w['id']:(w['status'],w['dependencies']) for w in oldtracker['work_packages']},production_active_release=cp['active_release']==oldcp['active_release'],maps_first=state['execution_priority']==old['execution_priority'],production_ready=state['production_ready'] is False,old_active_resources_retained=all(r in cp['active_resources'] for r in oldcp['active_resources']),no_new_unit_lessons=all(not(ROOT/u['mistakes_file_path']).exists() for u in tracker['implementation_units'] if u['status'] not in ['locally_verified','implementation_complete','production_validated']))
  if not all(preserved.values()):raise ValueError('original_state_preservation_failed')
  runtime=json.load(open(ROOT/'.tools/regional/functional-map/state.json'));summary=dict(status='verified_in_scope',items_completed=9,native_http_browser=rel(a.regional),shared=rel(a.shared),legacy=rel(a.legacy),cleanup=rel(a.cleanup),final_evidence=rel(out/'report.json'),url=runtime['url'],runtime_directory='.tools/regional/functional-map',bundle_directory='.tools/regional/bengaluru/v1',scope=report['scope'],production_ready=False)
  for d in [state,cp]:
   d['regional_functional_batch']=summary
   for r in d.get('active_resources',[]):
    if r.get('kind')=='regional_functional_application':r['pid']=runtime['pid']
  write(ROOT/'execution/STATE.json',state,1);write(ROOT/'execution/CHECKPOINT.json',cp)
  # Share the existing observer across original execution validation and all
  # 150 canonical closures. Every original assertion and final stability check
  # runs, without rehashing identical large files between validators.
  validate_execution.ObservedFiles=lambda root:files
  print(json.dumps(dict(stage='execution_and_canonical_integrity',event='started')),flush=True);execution=validate_execution.validate(ROOT);write(ROOT/'execution/VALIDATION.json',execution);write(out/'execution.json',execution)
  if not execution['passed']:errors.extend(execution['errors'])
  for group in ['work_packages','scenarios']:
   for wid,row in state[group].items():
    if not supported(row):continue
    manifest=json.load(open(ROOT/row['evidence_path']));issues=audit_manifest(files,manifest)+record_errors(group,row,manifest);proofs[wid]=dict(path=row['evidence_path'],status='failed' if issues else 'passed');errors.extend(wid+': '+i for i in issues)
  if len(proofs)!=150:errors.append('canonical_inventory_changed')
  protected=json.load(open(ROOT/'evidence/maintenance/performance-review/20261026T061650.488330Z/preserved-inputs-before.json'));preservation={n:files.sha(n)==h for n,h in protected.items()}
  if not all(preservation.values()):errors.append('original_upload_or_protected_input_changed')
  bundle=ROOT/runtime['bundle'];manifest=json.load(open(bundle/'manifest.json'))
  for n,h in manifest['files_sha256'].items():
   if sha(bundle/n)!=h:errors.append('bundle_artifact_drift:'+n)
  with urllib.request.urlopen(runtime['url'].rstrip('/')+'/readyz',timeout=10) as r:
   if r.status!=204:errors.append('final_runtime_unready')
  paths=[Path(__file__),ROOT/'PROGRESS.md',ROOT/'docs/development/COMMON-PITFALLS.md',ROOT/'docs/development/REGIONAL-FUNCTIONAL-BATCH.md',ROOT/'docs/development/RELEASE-POOLS.md',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'docs/implementation-plan/PLAN-VALIDATION.json',ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json',ROOT/'config/regional-release.example.json',ROOT/'.tools/regional/functional-map/config.json',bundle/'manifest.json']
  for p in paths:
   name=rel(p);inputs[name]=sha(p);snap=out/'sources'/(name+'.snapshot');snap.parent.mkdir(parents=True,exist_ok=True);snap.write_bytes(p.read_bytes())
  errors.extend(files.stable_errors());report.update(status='failed' if errors else 'passed',errors=errors,preserved=preserved,protected_inputs=preservation,accepted_reports=accepted,canonical_proofs=proofs,canonical_count=len(proofs),hashing=dict(unique_file_versions_hashed=len(files.cache),requests=files.hash_requests),inputs_sha256=inputs,commands=commands,elapsed_seconds=time.monotonic()-clock,artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p!=out/'report.json'})
 except BaseException as error:
  errors.append(str(error) if isinstance(error,ValueError) else type(error).__name__);report.update(status='failed',errors=errors,commands=commands,elapsed_seconds=time.monotonic()-clock)
 write(out/'report.json',report);print(json.dumps(dict(status=report['status'],report=rel(out/'report.json'),errors=report['errors'])),flush=True);return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

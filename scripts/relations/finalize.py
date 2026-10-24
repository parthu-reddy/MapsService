#!/usr/bin/env python3
"""Verify spatial relation evidence, plan and preserved source/state integrity."""
from pathlib import Path
import datetime as dt,hashlib,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def main():
 run=ROOT/'evidence/P07/relations-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);rel=str((run/'report.json').relative_to(ROOT));errors=[];commands=[]
 (run/'report.json').write_text(json.dumps(dict(status='in_progress',scope='Final checks running; no pass claimed.'))+'\n')
 for p in [ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json']:shutil.copyfile(p,run/p.name)
 for name in ['STATE','CHECKPOINT']:
  p=ROOT/'execution'/(name+'.json');d=json.loads(p.read_text());d['spatial_relations_final_integrity_evidence']=rel
  if name=='STATE':d['application_service_tests_executed']=71
  p.write_text(json.dumps(d,indent=2)+'\n')
 owner=ROOT/'phased-plan/04_MapAndSpatialFeatures/OG12_BoundedSpatialRelations'
 with (owner/'implementation.md').open('a') as out:out.write('\n[Final proof/plan/source/contracts/repository checks](../../../'+rel+') record the actual final outcome. Passed application inventories were not repeated.\n')
 coveragepath=ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json';before=json.loads(coveragepath.read_text());frozen={k:v for k,v in before.items() if k not in ['source_sha256','execution_summary']}
 sequence=[('coverage',[sys.executable,'phased-plan/tools/build_scenario_coverage.py']),('plan',[sys.executable,'phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',[sys.executable,'tools/validate_execution.py','--write-report']),('repository',[sys.executable,'scripts/dev/repository_guard.py']),('python-syntax',[sys.executable,'-m','py_compile',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'scripts/relations').glob('*.py'))]]),('staged',['git','diff','--cached','--name-only']),('doctor',['make','doctor'])]
 for name,argv in sequence:
  at=now()
  try:p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=180);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','bounded final integrity timeout',124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=now()))
  if code or (name=='staged' and out.strip()):errors.append(name+' failed')
 after=json.loads(coveragepath.read_text())
 if frozen!={k:v for k,v in after.items() if k not in ['source_sha256','execution_summary']}:errors.append('derived coverage changed beyond hashes/actual summary')
 baseline=ROOT/'evidence/P07/relations-baseline/20261020T113935.998417Z';old=json.loads((baseline/'execution/STATE.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text());state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text())
 originals=all(sha(ROOT/n)==hashes[n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']);scenarios=state['scenarios']==old['scenarios'];active=cp['active_release']==oldcp['active_release'];resources=cp['active_resources']==oldcp['active_resources']
 if not all([originals,scenarios,active,resources]):errors.append('original/scenario/active release/resource drift')
 sys.path.insert(0,str(ROOT/'tools'));from phase0_contracts import evidence_errors
 proof=json.loads((ROOT/'evidence/P07/P07-W06/manifest.json').read_text());errors.extend(evidence_errors(ROOT,proof,proof['inputs_sha256']))
 for wid in ['P07-W01','P07-W02','P07-W03','P07-W04','P06-W04','P06-W06']:
  m=json.loads((ROOT/state['work_packages'][wid]['evidence_path']).read_text());errors.extend(evidence_errors(ROOT,m,m['inputs_sha256']))
 files=[Path(__file__),ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',coveragepath,ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',*list(owner.glob('*.md'))]
 result=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,original_sources_preserved=originals,scenario_statuses_preserved=scenarios,active_release_preserved=active,active_resources_preserved=resources,scope='Current unmounted spatial relation maps/domain proof/plan/contract/source/state/repository/syntax integrity and doctor. No repeated application/browser inventories or production acceptance.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='report.json'})
 (run/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],evidence=rel,errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

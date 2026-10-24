#!/usr/bin/env python3
"""Current proof/plan/contract/source integrity, with immutable failed outputs."""
from pathlib import Path
import datetime as dt,hashlib,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=ROOT/'evidence/P09/directions-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);rel=str((run/'report.json').relative_to(ROOT));commands=[];errors=[]
 (run/'report.json').write_text(json.dumps(dict(status='in_progress'))+'\n')
 for n in ['execution/STATE.json','execution/CHECKPOINT.json','execution/VALIDATION.json','docs/implementation-plan/SCENARIO-COVERAGE.json']:
  shutil.copyfile(ROOT/n,run/Path(n).name)
 for n in ['STATE','CHECKPOINT']:
  p=ROOT/'execution'/(n+'.json');d=json.loads(p.read_text());d['routing_directions_final_integrity_evidence']=rel;p.write_text(json.dumps(d,indent=2)+'\n')
 owner=ROOT/'phased-plan/04_MapAndSpatialFeatures/OG14_RoutingAndDirections'
 with (owner/'implementation.md').open('a') as out:out.write('\n[Final proof/plan/contracts/source/state checks](../../../'+rel+') record their actual outcome. Previously passed application inventories were not repeated.\n')
 coverage=ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json';before=json.loads(coverage.read_text());frozen={k:v for k,v in before.items() if k not in ['source_sha256','execution_summary']}
 sequence=[('coverage',[sys.executable,'phased-plan/tools/build_scenario_coverage.py']),('plan',[sys.executable,'phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',[sys.executable,'tools/validate_execution.py','--write-report']),('repository',[sys.executable,'scripts/dev/repository_guard.py']),('python-syntax',[sys.executable,'-m','py_compile',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'scripts/directions').glob('*.py'))]]),('staged',['git','diff','--cached','--name-only']),('doctor',['make','doctor'])]
 for name,argv in sequence:
  at=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=180);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','bounded final check timeout',124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  if code or (name=='staged' and out.strip()):errors.append(name+' failed')
 after=json.loads(coverage.read_text())
 if frozen!={k:v for k,v in after.items() if k not in ['source_sha256','execution_summary']}:errors.append('scenario coverage semantics drift')
 baseline=ROOT/'evidence/P09/directions-baseline/20261020T151318.959508Z';old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());hashes=json.loads((baseline/'hashes.json').read_text());state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
 preserved=dict(original_sources=all(sha(ROOT/n)==hashes[n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),product_contract=all(sha(ROOT/n)==hashes[n] for n in ['contracts/openapi/maps-v1.json','apps/web/src/api-schema.d.ts']),original_scenario_states=state['scenarios']==old['scenarios'],active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'])
 if not all(preserved.values()):errors.append('preserved original/scenario/release/resource drift')
 sys.path.insert(0,str(ROOT/'tools'));from phase0_contracts import evidence_errors
 proof=json.loads((ROOT/'evidence/P09/P09-W05/manifest.json').read_text());errors.extend(evidence_errors(ROOT,proof,proof['inputs_sha256']))
 for wid,row in state['work_packages'].items():
  if row.get('maps_implementation',{}).get('status')=='verified':
   manifest=json.loads((ROOT/row['evidence_path']).read_text());errors.extend(wid+': '+x for x in evidence_errors(ROOT,manifest,manifest['inputs_sha256']))
 engine_logs=[]
 for item in proof['artifacts']:
  path=ROOT/item['path']
  if '/directions-runs/' in item['path'] and path.name.startswith('logs-') and '-g4.' in path.name and path.suffix in {'.stdout','.stderr'}:
   engine_logs.append(item['path'])
   if any(value in path.read_text() for value in ['77.592','12.97','77.655','12.95','profile-sensitive-canary','coordinate-token-canary','sensitive-native-canary']):errors.append('engine log canary leaked '+item['path'])
 if not engine_logs:errors.append('missing engine log privacy inventory')
 files=[Path(__file__),ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',coverage,ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',*list(owner.glob('*.md'))]
 report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,preserved=preserved,engine_logs_privacy_checked=engine_logs,scope='Current W05 directions candidate proof/plan/contracts/source/state/repository/syntax, retained engine-log privacy and local doctor integrity. No new application/browser/native inventory or production acceptance.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='report.json'})
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=rel,errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

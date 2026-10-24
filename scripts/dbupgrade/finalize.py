#!/usr/bin/env python3
"""Current P13-W05 proof, plan, source and execution integrity; no scope expansion."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',type=Path,required=True);a=ap.parse_args();base=a.baseline.resolve()
 out=ROOT/'evidence/P13/upgrade-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True);errors=[];commands=[];write(out/'report.json',dict(status='running',errors=errors,commands=commands))
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());state['database_upgrade_final_evidence']=cp['database_upgrade_final_evidence']=str((out/'report.json').relative_to(ROOT));write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp)
 files=[ROOT/n for n in ['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json','PROGRESS.md','README.md','phased-plan/README.md','docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md','docs/development/DATABASE-UPGRADES.md','docs/development/COMMON-PITFALLS.md','AGENTS.md','docs/testing/AUTOMATION.md']]
 files+=list((ROOT/'phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback').rglob('*.md'))+list((ROOT/'scripts/dbupgrade').glob('*.py'))
 inputs={str(p.relative_to(ROOT)):sha(p) for p in files}
 jobs=[('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('syntax',['python3','-m','py_compile',*[str(p.relative_to(ROOT)) for p in (ROOT/'scripts/dbupgrade').glob('*.py')]]),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]
 for name,argv in jobs:
  try:p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=600);stdout,stderr,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:stdout,stderr,code='','bounded final-check timeout',124
  (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr);commands.append(dict(name=name,argv=argv,exit_code=code));print(json.dumps(dict(check=name,exit_code=code)),flush=True)
  if code:errors.append(name+' failed')
 old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text());baseline=json.loads((base/'report.json').read_text())
 preserved=dict(original_sources=all(sha(ROOT/n)==baseline['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),scenario_outcomes=all(state['scenarios'][n]['status']==v['status'] for n,v in old['scenarios'].items()),active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'],no_early_lessons=not(ROOT/'phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/mistakes_and_improvements.md').exists(),next_work_not_started=state['work_packages'].get('P13-W06',{}).get('status','planned')==old['work_packages'].get('P13-W06',{}).get('status','planned'))
 if not all(preserved.values()):errors.append('Preservation failed')
 if state['work_packages']['P13-W05']['status']!='in_progress' or state['work_packages']['P13-W05']['maps_implementation']['status']!='verified' or cp['current_task_id']!='P13-W05':errors.append('Maps-only state mismatch')
 import os
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
 argv=[str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go'),'list','-deps','./cmd/maps-edge','./cmd/maps-spatial','./cmd/maps-routing']
 p=subprocess.run(argv,cwd=ROOT,env=env,text=True,capture_output=True,timeout=60);(out/'default-service-imports.stdout').write_text(p.stdout);(out/'default-service-imports.stderr').write_text(p.stderr);commands.append(dict(name='default-service-import-isolation',argv=argv,exit_code=p.returncode))
 if p.returncode or any(x in p.stdout.splitlines() for x in ['mapsservice.local/maps/internal/releases','mapsservice.local/maps/internal/releasepool','mapsservice.local/maps/internal/graphupgrade']):errors.append('Release domain reachable from default services')
 count=0
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not row.get('evidence_path') or not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified'):continue
   m=json.loads((ROOT/row['evidence_path']).read_text());errors.extend(wid+': '+e for e in evidence_errors(ROOT,m,m['inputs_sha256']));count+=1
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):errors.append('Final-check input drift')
 report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,inputs_sha256=inputs,preserved=preserved,canonical_proofs_verified=count,scope='P13-W05 exact proof/state/plan/source integrity and default-service import isolation. Fixture-consumer schema tests and actual-domain synthetic rollback keep their scope; exact prior browser evidence is historical. Full original/product/version/source/operator/device/production limits remain open.',artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'},production_ready=False)
 write(out/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

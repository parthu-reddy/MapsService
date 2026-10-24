#!/usr/bin/env python3
"""Check final client proof, original scenarios/resources and plan/contract integrity."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',type=Path,required=True);a=ap.parse_args();base=a.baseline.resolve();out=ROOT/'evidence/P12/compatibility-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());state['compatibility_final_evidence']=cp['compatibility_final_evidence']=str((out/'report.json').relative_to(ROOT));write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp)
 files=[ROOT/n for n in ['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json','PROGRESS.md','README.md','phased-plan/README.md','docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md','docs/development/CLIENT-COMPATIBILITY.md','docs/development/COMMON-PITFALLS.md','AGENTS.md']]+list((ROOT/'phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility').rglob('*.md'))+list((ROOT/'scripts/compatibility').glob('*.py'))
 inputs={str(p.relative_to(ROOT)):sha(p) for p in files};errors=[];commands=[]
 jobs=[('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]
 for name,argv in jobs:
  p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=600);(out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);commands.append(dict(name=name,argv=argv,exit_code=p.returncode));print(json.dumps(dict(check=name,exit_code=p.returncode)),flush=True)
  if p.returncode:errors.append(name+' failed')
 old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text());baseline=json.loads((base/'report.json').read_text());preserved=dict(original_sources=all(sha(ROOT/n)==baseline['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),original_scenario_states=set(state['scenarios'])==set(old['scenarios']) and all(state['scenarios'][n]['status']==v['status'] for n,v in old['scenarios'].items()),active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'],no_early_lessons=not(ROOT/'phased-plan/06_IntegrationAndAcceptance/OG25_ClientAccessibilityAndCompatibility/mistakes_and_improvements.md').exists(),next_not_started=state['work_packages'].get('P13-W01',{}).get('status','planned')==old['work_packages'].get('P13-W01',{}).get('status','planned'))
 if not all(preserved.values()):errors.append('Preservation failed')
 if state['work_packages']['P12-W05']['status']!='in_progress' or state['work_packages']['P12-W05']['maps_implementation']['status']!='verified' or cp['current_task_id']!='P12-W05':errors.append('Maps-only state mismatch')
 count=0
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not row.get('evidence_path') or not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified'):continue
   proof=json.loads((ROOT/row['evidence_path']).read_text());errors.extend(wid+': '+e for e in evidence_errors(ROOT,proof,proof['inputs_sha256']));count+=1
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):errors.append('Final input drift')
 write(out/'report.json',dict(status='failed' if errors else 'passed',errors=errors,commands=commands,inputs_sha256=inputs,preserved=preserved,canonical_proofs_verified=count,scope='Current P12-W05 proof/plan/contract/state integrity. All browser/native/replay/device and full-original limits remain explicit.',artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()},production_ready=False));print(json.dumps(dict(status='failed' if errors else 'passed',evidence=str((out/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

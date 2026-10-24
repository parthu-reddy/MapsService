#!/usr/bin/env python3
"""Audit W06 evidence, source/release/scenario preservation and owned cleanup."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',required=True,type=Path);a=ap.parse_args()
 run=ROOT/'evidence/P08/area-acceptance-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 errors=[];commands=[];state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());state['area_acceptance_final_evidence']=cp['area_acceptance_final_evidence']=str((run/'report.json').relative_to(ROOT));write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp)
 for name,argv in [('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]:
  at=dt.datetime.now(dt.timezone.utc).isoformat();p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=180);(run/(name+'.stdout')).write_text(p.stdout);(run/(name+'.stderr')).write_text(p.stderr);commands.append(dict(name=name,argv=argv,exit_code=p.returncode,started_at_utc=at))
  if p.returncode:errors.append(name+' failed; output retained')
 old=json.loads((a.baseline/'execution/STATE.json').read_text());oldcp=json.loads((a.baseline/'execution/CHECKPOINT.json').read_text());base=json.loads((a.baseline/'receipt.json').read_text())
 preserved=dict(original_scenario_statuses=all(state['scenarios'][n]['status']==v['status'] for n,v in old['scenarios'].items()),active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'],original_sources=all(sha(ROOT/n)==base['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),no_early_lessons=not(ROOT/'phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/mistakes_and_improvements.md').exists(),next_work_not_started=state['work_packages'].get('P10-W01',{}).get('status','planned')==old['work_packages'].get('P10-W01',{}).get('status','planned'))
 if not all(preserved.values()):errors.append('Preservation check failed')
 for name,argv in [('owned-containers',['docker','ps','--all','--filter','name=maps-area-saved-','--format','{{.Names}}']),('owned-volumes',['docker','volume','ls','--filter','name=maps-area-saved-','--format','{{.Name}}']),('owned-networks',['docker','network','ls','--filter','name=maps-area-saved-','--format','{{.Name}}'])]:
  p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=30);(run/(name+'.stdout')).write_text(p.stdout);(run/(name+'.stderr')).write_text(p.stderr);commands.append(dict(name=name,argv=argv,exit_code=p.returncode))
  if p.returncode or p.stdout.strip():errors.append(name+' cleanup unconfirmed')
 for wid in ['P08-W01','P08-W02','P08-W03','P08-W04','P08-W05','P08-W06','P11-W05','P09-W05']:
  p=ROOT/'evidence'/wid[:3]/wid/'manifest.json';proof=json.loads(p.read_text());errors += [wid+': '+e for e in evidence_errors(ROOT,proof,proof['inputs_sha256'])]
 if state['work_packages']['P08-W06']['status']!='in_progress' or state['work_packages']['P08-W06']['maps_implementation']['status']!='verified' or cp['current_task_id']!='P08-W06':errors.append('Scope/status mismatch')
 inputs=[Path(__file__),ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md',*list((ROOT/'phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas').glob('*.md'))]
 report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,preserved=preserved,scope='W06 maps evidence and current prerequisite integrity with source/scenario/active resource preservation. No full authenticated/private/source/device/production acceptance.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and p.name!='.DS_Store'});write(run/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

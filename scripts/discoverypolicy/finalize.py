#!/usr/bin/env python3
"""Current P11-W03 policy proof, plan and preserved-resource integrity checks."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    run=ROOT/'evidence/P11/policy-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
    rel=str((run/'report.json').relative_to(ROOT));commands=[];errors=[]
    (run/'report.json').write_text(json.dumps(dict(status='in_progress'))+'\n')
    for n in ['execution/STATE.json','execution/CHECKPOINT.json','execution/VALIDATION.json','docs/implementation-plan/SCENARIO-COVERAGE.json']:shutil.copyfile(ROOT/n,run/Path(n).name)
    for n in ['STATE','CHECKPOINT']:
        p=ROOT/'execution'/(n+'.json');d=json.loads(p.read_text());d['search_policy_final_integrity_evidence']=rel
        temp=p.with_name(p.name+'.discovery-final-tmp');temp.write_text(json.dumps(d,indent=2)+'\n');os.replace(temp,p)
    coverage=ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json';before=json.loads(coverage.read_text());frozen={k:v for k,v in before.items() if k not in ['source_sha256','execution_summary']}
    sequence=[('coverage',[sys.executable,'phased-plan/tools/build_scenario_coverage.py']),('plan',[sys.executable,'phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',[sys.executable,'tools/validate_execution.py','--write-report']),('repository',[sys.executable,'scripts/dev/repository_guard.py']),('automation-tests',[sys.executable,'-m','unittest','discover','-s','tests/testing','-v']),('python-syntax',[sys.executable,'-m','py_compile',*[str(p.relative_to(ROOT)) for p in sorted((ROOT/'scripts/discoverypolicy').glob('*.py'))]]),('staged',['git','diff','--cached','--name-only']),('doctor',['make','doctor'])]
    for name,argv in sequence:
        start=dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=180);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired:out,err,code='','bounded final timeout',124
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
        if code or (name=='staged' and out.strip()):errors.append(name+' failed')
    after=json.loads(coverage.read_text())
    if frozen!={k:v for k,v in after.items() if k not in ['source_sha256','execution_summary']}:errors.append('scenario coverage semantics changed')
    baseline=ROOT/'evidence/P11/policy-baseline/20261020T153431.736559Z'
    old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    originals={'Self-Hosted Maps Server Prompt.md':'ef72a08b1a05a71d391ed4e639a899b2c20db3de952c839b4a9488d13b90ca4b','maps-deep-research-report.md':'d2f5871126b822207b99dfe619fd36a7ffa4165cc9307f3b0fc1f959cf15ce82'}
    preserved=dict(original_sources=all(sha(ROOT/n)==h for n,h in originals.items()),scenario_states=state['scenarios']==old['scenarios'],active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'])
    sys.path.insert(0,str(ROOT/'tools'));from phase0_contracts import evidence_errors
    proof=json.loads((ROOT/'evidence/P11/P11-W03/manifest.json').read_text());errors.extend(evidence_errors(ROOT,proof,proof['inputs_sha256']))
    if not all(preserved.values()):errors.append('original/scenario/release/resource drift')
    files=[Path(__file__),ROOT/'PROGRESS.md',ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'execution/VALIDATION.json',*list((ROOT/'phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs').glob('*.md'))]
    report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,preserved=preserved,scope='Current P11-W03 policy proof/plan/contracts/source/state integrity. Current discovery/native inputs plus explicitly frozen-source full CI/lifecycle/packaging; no current foreign routing acceptance or new rendered result.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name not in {'report.json','.DS_Store'}})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=rel,errors=errors),indent=2));return bool(errors)

if __name__=='__main__':raise SystemExit(main())

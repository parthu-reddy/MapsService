#!/usr/bin/env python3
"""Retain controls continuation integrity/plan/doctor checks without repeating suites."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def main():
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P05/controls-final-checks'/stamp;run.mkdir(parents=True)
    for name in ['execution/VALIDATION.json','docs/implementation-plan/PLAN-VALIDATION.json','docs/implementation-plan/SCENARIO-COVERAGE.json','docs/implementation-plan/TEST-SCENARIO-COVERAGE.md']:
        path=ROOT/name
        if path.is_file():shutil.copyfile(path,run/('previous-'+path.parent.name+'-'+path.name))
    for name in ['STATE','CHECKPOINT']:
        path=ROOT/'execution'/(name+'.json');value=json.loads(path.read_text());value['controls_final_integrity_evidence']=str((run/'report.json').relative_to(ROOT));path.write_text(json.dumps(value,indent=2)+'\n')
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],scope='Current evidence/dependency/state, owning plan, contract, environment/source and empty-staging integrity. No repeat product/browser/native suites or production acceptance.')
    sequence=[('repository',[sys.executable,'scripts/dev/repository_guard.py']),('execution',[sys.executable,'tools/validate_execution.py','--write-report']),('coverage-index',[sys.executable,'phased-plan/tools/build_scenario_coverage.py']),('plan',[sys.executable,'phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contracts-tests',['make','contracts-test']),('doctor',['make','doctor']),('staging',['git','diff','--cached','--name-only'])]
    for name,argv in sequence:
        started=datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:
            p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=180);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired:out,err,code='','Bounded integrity command timed out',124
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        report['commands'].append(dict(name=name,argv=argv,cwd=str(ROOT),exit_code=code,started_at_utc=started,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        if code or (name=='staging' and out.strip()):report['errors'].append('Integrity check failed: '+name)
    documentation=sorted((ROOT/'evidence/P05/controls-documentation').glob('*/report.json'))[-1]
    report['documentation_evidence']=str(documentation.relative_to(ROOT))
    inputs=[documentation,*[p for p in documentation.parent.iterdir() if p.is_file()],Path(__file__),ROOT/'Makefile',ROOT/'scripts/dev/repository_guard.py',ROOT/'tools/validate_execution.py',ROOT/'phased-plan/tools/validate_plan.py',ROOT/'tools/check_contracts.py',ROOT/'scripts/dev/lifecycle.py',ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md',*list((ROOT/'phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions').glob('*.md'))]
    report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],errors=report['errors']),indent=2))
    return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())

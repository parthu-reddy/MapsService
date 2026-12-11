#!/usr/bin/env python3
"""Retain final W03 proof/document/source checks without repeating product tests."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P04/quality-final-checks'/stamp;run.mkdir(parents=True)
    (run/'report.json').write_text(json.dumps(dict(status='running',scope='Pending final integrity checks; no pass claimed.'))+'\n')
    if (ROOT/'execution/VALIDATION.json').exists():shutil.copyfile(ROOT/'execution/VALIDATION.json',run/'previous-execution-validation.json')
    report_path=str((run/'report.json').relative_to(ROOT))
    for name in ['STATE','CHECKPOINT']:
        path=ROOT/'execution'/(name+'.json');value=json.loads(path.read_text());value['quality_final_integrity_evidence']=report_path;path.write_text(json.dumps(value,indent=2)+'\n')
    owner=ROOT/'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md'
    with owner.open('a') as output:output.write('\nFinal sequential proof, plan, contract, repository/source and staging checks: ['+stamp+'](../../../'+report_path+'). These are integrity checks, not another product-suite run.\n')
    # Refresh only the two derived execution fields; preserve every scenario,
    # mapping, checked owner document and lesson rather than regenerating plans.
    coverage_path=ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json'
    coverage_md=ROOT/'docs/implementation-plan/TEST-SCENARIO-COVERAGE.md'
    shutil.copyfile(coverage_path,run/'previous-scenario-coverage.json')
    shutil.copyfile(coverage_md,run/'previous-scenario-coverage.md')
    coverage=json.loads(coverage_path.read_text());state=json.loads((ROOT/'execution/STATE.json').read_text())
    old_summary=coverage['execution_summary']
    new_summary=dict(passed_contract_scenarios=sum(r['status']=='passed' and r['scope']=='engineering_contract' for r in state['scenarios'].values()),application_service_tests_executed=state['application_service_tests_executed'],execution_state_path='execution/STATE.json')
    coverage['execution_summary']=new_summary
    coverage['source_sha256']={n:sha(ROOT/n) for n in coverage['source_sha256']}
    coverage_path.write_text(json.dumps(coverage,indent=2,ensure_ascii=False)+'\n')
    md=coverage_md.read_text().replace(str(old_summary['application_service_tests_executed'])+' application service tests executed',str(new_summary['application_service_tests_executed'])+' application service tests executed')
    md=md.replace('| Application service tests executed | '+str(old_summary['application_service_tests_executed'])+' |','| Application service tests executed | '+str(new_summary['application_service_tests_executed'])+' |')
    coverage_md.write_text(md)
    started=datetime.datetime.now(datetime.timezone.utc).isoformat();commands=[];errors=[]
    checks=[[sys.executable,'tools/validate_execution.py','--write-report'],['make','contracts-check'],[sys.executable,'phased-plan/tools/validate_plan.py'],[sys.executable,'scripts/dev/repository_guard.py'],['git','diff','--cached','--name-only'],[str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/gofmt'),'-l','cmd','internal']]
    for i,argv in enumerate(checks):
        at=datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=180);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired:out,err,code='','Bounded integrity check timed out',124
        (run/(str(i)+'.stdout')).write_text(out);(run/(str(i)+'.stderr')).write_text(err)
        commands.append(dict(argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        if code or (i in [4,5] and out.strip()):errors.append('Check failed: '+str(i))
    state=json.loads((ROOT/'execution/STATE.json').read_text());q=json.loads((ROOT/state['quality_evidence']).read_text())
    originals=q['original_source_sha256'];preserved=originals=={n:sha(ROOT/n) for n in originals}
    if not preserved:errors.append('Original source changed')
    inputs=[Path(__file__),ROOT/'scripts/dev/repository_guard.py',ROOT/'tools/validate_execution.py',ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',ROOT/'docs/testing/AUTOMATION.md',ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json',ROOT/'docs/implementation-plan/TEST-SCENARIO-COVERAGE.md',ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',*[ROOT/n for n in originals],*list(owner.parent.glob('*.md'))]
    report=dict(status='failed' if errors else 'passed',started_at_utc=started,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=commands,errors=errors,scope='Final W03 proof/dependency/plan/document/source/staging/format integrity; no product-suite rerun or production acceptance.',original_sources_preserved=preserved,original_source_sha256=originals,inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='report.json'})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(evidence=report_path,status=report['status'],errors=errors),indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())

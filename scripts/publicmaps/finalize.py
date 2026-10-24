#!/usr/bin/env python3
"""Finish W02 plan/proof/source integrity without rerunning passed inventories."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def main():
    run=ROOT/'evidence/P06/hosting-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
    reportpath=str((run/'report.json').relative_to(ROOT));started=now();commands=[];errors=[]
    (run/'report.json').write_text(json.dumps(dict(status='in_progress',scope='Integrity checks are running; no pass claimed.'))+'\n')
    coveragepath=ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json';shutil.copyfile(coveragepath,run/'previous-scenario-coverage.json')
    if (ROOT/'execution/VALIDATION.json').exists():shutil.copyfile(ROOT/'execution/VALIDATION.json',run/'previous-execution-validation.json')
    for name in ['STATE','CHECKPOINT']:
        p=ROOT/'execution'/(name+'.json');v=json.loads(p.read_text());v['public_hosting_final_integrity_evidence']=reportpath;p.write_text(json.dumps(v,indent=2)+'\n')
    owner=ROOT/'phased-plan/04_MapAndSpatialFeatures/OG08_PublicMapHosting/implementation.md'
    with owner.open('a') as out:out.write('\n[W02 final integrity checks](../../../'+reportpath+') retain current proof, plan, source, format and contract results. Product inventories are not repeated.\n')
    coverage=json.loads(coveragepath.read_text());preserved={k:v for k,v in coverage.items() if k not in ['source_sha256','execution_summary']}
    state=json.loads((ROOT/'execution/STATE.json').read_text())
    coverage['source_sha256']={n:sha(ROOT/n) for n in coverage['source_sha256']}
    coverage['execution_summary'].update(application_service_tests_executed=state['application_service_tests_executed'])
    coveragepath.write_text(json.dumps(coverage,indent=2,ensure_ascii=False)+'\n')
    if preserved!={k:v for k,v in json.loads(coveragepath.read_text()).items() if k not in ['source_sha256','execution_summary']}:errors.append('derived coverage changed beyond hashes/current method count')
    gofmt=str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/gofmt')
    sequence=[('plan',[sys.executable,'phased-plan/tools/validate_plan.py']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),
        ('execution',[sys.executable,'tools/validate_execution.py','--write-report']),('repository',[sys.executable,'scripts/dev/repository_guard.py']),
        ('format',[gofmt,'-l','internal/publicmaps','cmd/maps-public','internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go']),('staged',['git','diff','--cached','--name-only']),('doctor',['make','doctor'])]
    for name,argv in sequence:
        at=now()
        try:p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=180);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired:out,err,code='','bounded integrity command timeout',124
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=now()))
        if code or (name in ['format','staged'] and out.strip()):errors.append(name+' failed')
    baseline=ROOT/'evidence/P06/hosting-baseline/20261020T045316.880829Z';originals=json.loads((baseline/'hashes.json').read_text());old=json.loads((baseline/'execution/STATE.json').read_text())
    sources=all(sha(ROOT/n)==originals[n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md'])
    scenario_results_preserved={n:{k:v for k,v in row.items() if k not in ['last_validated_at_utc']} for n,row in state['scenarios'].items()}==old['scenarios']
    if not sources or not scenario_results_preserved:errors.append('source/scenario preservation failed')
    inputs=[Path(__file__),ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',coveragepath,
        ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'docs/development/PUBLIC-MAP-HOSTING.md',*list(owner.parent.glob('*.md'))]
    report=dict(status='failed' if errors else 'passed',started_at_utc=started,finished_at_utc=now(),errors=errors,commands=commands,original_sources_preserved=sources,scenario_results_preserved=scenario_results_preserved,
        scope='Final current W02 evidence/plan/contracts/repository/source/format integrity and doctor. No repeated product inventories, full scenario or production acceptance.',
        inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='report.json'})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=reportpath,errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

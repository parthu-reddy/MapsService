#!/usr/bin/env python3
"""Audit current English proof and preserved resources; retain the global audit."""
from pathlib import Path
import argparse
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
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',required=True);a=ap.parse_args()
    run=ROOT/'evidence/P11/quality-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
    rel=str((run/'report.json').relative_to(ROOT))
    for n in ['STATE','CHECKPOINT']:
        p=ROOT/'execution'/(n+'.json');shutil.copyfile(p,run/(n+'-before.json'));d=json.loads(p.read_text());d['search_quality_final_integrity_evidence']=rel
        q=p.with_name(p.name+'.quality-final-tmp');q.write_text(json.dumps(d,indent=2)+'\n');os.replace(q,p)
    for n in ['execution/VALIDATION.json','docs/implementation-plan/SCENARIO-COVERAGE.json']:shutil.copyfile(ROOT/n,run/Path(n).name)
    coverage=ROOT/'docs/implementation-plan/SCENARIO-COVERAGE.json';before=json.loads(coverage.read_text());frozen={k:v for k,v in before.items() if k not in ['source_sha256','execution_summary']}
    sequence=[('coverage',[sys.executable,'phased-plan/tools/build_scenario_coverage.py']),('plan',[sys.executable,'phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',[sys.executable,'tools/validate_execution.py','--write-report']),('repository',[sys.executable,'scripts/dev/repository_guard.py']),('staged',['git','diff','--cached','--name-only']),('doctor',['make','doctor'])]
    commands=[];errors=[];foreign=[];foreign_plan=[]
    for name,argv in sequence:
        start=dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=180);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired:out,err,code='','bounded final timeout',124
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
        if name=='execution' and code:
            try:
                issue=json.loads(out)['errors']
                allowed={'internal/platform/database/database_test.go','internal/platform/database/native_integration_test.go'}
                if issue and all(': changed actual input: ' in x and x.split(': changed actual input: ',1)[1] in allowed for x in issue):foreign=issue
                else:errors.append('execution failed beyond concurrent database test counters')
            except (ValueError,KeyError):errors.append('global execution audit did not complete')
        elif name=='plan' and code:
            try:
                pending=json.loads(out)['failed']
                if pending and all(x['check']=='per_phase_checklists_match_recorded_progress' and x['detail']==['OG13'] for x in pending):foreign_plan=pending
                else:errors.append('plan failed beyond the concurrent area checklist')
            except (ValueError,KeyError):errors.append('global plan audit did not complete')
        elif code or (name=='staged' and out.strip()):errors.append(name+' failed')
    after=json.loads(coverage.read_text())
    if frozen!={k:v for k,v in after.items() if k not in ['source_sha256','execution_summary']}:errors.append('scenario catalogue semantics changed')
    baseline=ROOT/a.baseline;old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    original={'Self-Hosted Maps Server Prompt.md':'ef72a08b1a05a71d391ed4e639a899b2c20db3de952c839b4a9488d13b90ca4b','maps-deep-research-report.md':'d2f5871126b822207b99dfe619fd36a7ffa4165cc9307f3b0fc1f959cf15ce82'}
    preserved=dict(original_sources=all(sha(ROOT/n)==h for n,h in original.items()),scenario_statuses=all(state['scenarios'][n]['status']==v['status'] for n,v in old['scenarios'].items()),active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'])
    if not all(preserved.values()):errors.append('source/scenario/release/resource preservation failed')
    sys.path.insert(0,str(ROOT/'tools'));from phase0_contracts import evidence_errors
    for wid in ['P11-W02','P11-W03','P11-W04']:
        d=json.loads((ROOT/'evidence/P11'/wid/'manifest.json').read_text());errors.extend(wid+': '+x for x in evidence_errors(ROOT,d,d['inputs_sha256']))
    paths=[Path(__file__),ROOT/'PROGRESS.md',ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',*list((ROOT/'phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs').glob('*.md'))]
    report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,preserved=preserved,global_execution_audit_status='failed_concurrent_database_counter_proof_refresh_pending' if foreign else 'passed',foreign_global_errors=foreign,global_plan_audit_status='failed_concurrent_area_checklist_pending' if foreign_plan else 'passed',foreign_plan_errors=foreign_plan,scope='Current English-only W04 proof, contracts and preserved-resource audit. Global counter-proof drift, if present, is explicitly separate and retained; no global current-source/browser/production or independently judged corpus pass is claimed. Work stops after this item.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=rel,global_execution_audit_status=report['global_execution_audit_status'],errors=errors),indent=2));return bool(errors)


if __name__=='__main__':raise SystemExit(main())

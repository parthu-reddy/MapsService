#!/usr/bin/env python3
"""Check current owned geometry proof/documents and preserve foreign status."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from phase0_contracts import evidence_errors


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prior',help='Selectively rerun plan/syntax after generated coverage refresh; retain prior passing commands and foreign execution diagnostic.')
    args=parser.parse_args()
    run = ROOT/'evidence/P08/geometry-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run.mkdir(parents=True)
    errors, commands, foreign_gaps = [], [], []
    prior_path=ROOT/args.prior if args.prior else None
    prior=json.loads(prior_path.read_text()) if prior_path else None
    if prior:
        for n,h in prior['inputs_sha256'].items():
            if n!=str(Path(__file__).relative_to(ROOT)) and sha(ROOT/n)!=h:
                raise ValueError('Prior final-check input changed '+n)
    steps = [
        ('plan', ['python3','phased-plan/tools/validate_plan.py','--write-report']),
        ('execution', ['python3','tools/validate_execution.py','--write-report']),
        ('contracts', ['make','contracts-check']),
        ('repository', ['python3','scripts/dev/repository_guard.py']),
        ('syntax', ['python3','-m','py_compile',*[str(p.relative_to(ROOT)) for p in (ROOT/'scripts/areageometry').glob('*.py')]]),
        ('staged', ['git','diff','--cached','--name-only']),
        ('doctor', ['make','doctor']),
    ]
    for name,argv in steps:
        if prior and name not in ('plan','syntax'):
            row=next(c for c in prior['commands'] if c['name']==name)
            out=(prior_path.parent/(name+'.stdout')).read_text()
            err=(prior_path.parent/(name+'.stderr')).read_text()
            code=row['exit_code']
            commands.append({**row,'reused_from':str(prior_path.relative_to(ROOT)),'original_report_sha256':sha(prior_path)})
            (run/(name+'.stdout')).write_text(out)
            (run/(name+'.stderr')).write_text(err)
            if code and name!='execution': errors.append(name+' previously failed')
            if name=='execution' and code:
                result=json.loads(out)
                allowed={'changed actual input: apps/web/src/map/RoutePanel.tsx','changed actual input: apps/web/src/map/Workspace.tsx','changed actual input: apps/web/src/map/workspace.css'}
                if not result.get('errors') or any(e.split(': ',1)[-1] not in allowed for e in result['errors']):
                    errors.append('Execution has errors outside declared concurrent UI scope')
                else: foreign_gaps=result['errors']
            continue
        start = dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            p = subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=120)
            out,err,code = p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired:
            out,err,code = '', 'Bounded final check timed out',124
        (run/(name+'.stdout')).write_text(out)
        (run/(name+'.stderr')).write_text(err)
        commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
        if name=='execution' and code:
            result=json.loads(out)
            allowed={'changed actual input: apps/web/src/map/RoutePanel.tsx','changed actual input: apps/web/src/map/Workspace.tsx','changed actual input: apps/web/src/map/workspace.css'}
            if result.get('errors') and all(e.split(': ',1)[-1] in allowed for e in result['errors']):
                foreign_gaps=result['errors']
            else: errors.append('execution failed outside declared concurrent UI scope')
        elif code or name == 'staged' and out.strip(): errors.append(name+' failed')
    for rel in ['evidence/P08/P08-W02/manifest.json','evidence/P08/P08-W01/manifest.json','evidence/P04/P04-W02/manifest.json']:
        m=json.loads((ROOT/rel).read_text())
        errors.extend(rel+': '+e for e in evidence_errors(ROOT,m,m['inputs_sha256']))
    state=json.loads((ROOT/'execution/STATE.json').read_text())
    tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
    row=next(w for w in tracker['work_packages'] if w['id']=='P08-W02')
    if row['status']!='in_progress' or row['maps_implementation']['status']!='verified' or state['work_packages']['P08-W02']['maps_implementation']['status']!='verified':
        errors.append('Scoped maps/full acceptance status mismatch')
    baseline=ROOT/'evidence/P08/geometry-baseline/20261021T004034.427352Z/receipt.json'
    before=json.loads(baseline.read_text())
    original_sources=all(sha(ROOT/n)==before['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md'])
    old_state=json.loads((ROOT/'evidence/P08/geometry-acceptance/20261021T005448.488257Z/STATE.json').read_text())
    area_scenarios={k:v for k,v in state['scenarios'].items() if k.startswith('P08-')}=={k:v for k,v in old_state['scenarios'].items() if k.startswith('P08-')}
    no_lessons=not (ROOT/'phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas/mistakes_and_improvements.md').exists()
    if not original_sources or not area_scenarios or not no_lessons:
        errors.append('Original/scenario/whole-unit lesson boundary changed')
    paths=[Path(__file__),ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'PROGRESS.md',ROOT/'evidence/P08/P08-W02/manifest.json',*list((ROOT/'phased-plan/04_MapAndSpatialFeatures/OG13_CustomAreas').glob('*.md'))]
    report=dict(status='passed_owned_geometry_scope' if not errors else 'failed',errors=errors,commands=commands,global_execution_passed=not foreign_gaps,concurrent_ui_proof_gaps=foreign_gaps,selective_continuation_of=str(prior_path.relative_to(ROOT)) if prior_path else None,preserved=dict(original_sources=original_sources,original_area_scenario_states=area_scenarios,no_premature_whole_unit_lessons=no_lessons),scope='Current P08-W02 and exact W01/P04-W02 prerequisite proof/document integrity only; no current whole-workspace, foreign-search, rendered journey or production acceptance. Explicit foreign UI hash gaps retain the original failed global audit; no foreign proof is rewritten.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='.DS_Store'})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2))
    return bool(errors)


if __name__=='__main__':
    raise SystemExit(main())

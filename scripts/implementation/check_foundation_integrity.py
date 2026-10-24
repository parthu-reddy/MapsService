#!/usr/bin/env python3
"""Retain final source/evidence/staging checks without repeating product suites."""
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P03/foundation-final'/rid
    run.mkdir(parents=True)
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    prior = ROOT/'execution/VALIDATION.json'
    if prior.is_file():
        shutil.copyfile(prior, run/'previous-execution-validation.json')
    for name in ['STATE','CHECKPOINT']:
        path = ROOT/'execution'/(name+'.json')
        state = json.loads(path.read_text())
        state['foundation_final_integrity_evidence'] = str((run/'report.json').relative_to(ROOT))
        path.write_text(json.dumps(state,indent=2)+'\n')
    commands, errors = [], []
    checks = [[sys.executable,'scripts/dev/repository_guard.py'],
              [sys.executable,'tools/validate_execution.py','--write-report'],
              ['git','diff','--cached','--name-only']]
    for i, argv in enumerate(checks):
        try:
            result = subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=180)
            out, err, code = result.stdout, result.stderr, result.returncode
        except subprocess.TimeoutExpired:
            out, err, code = '', 'Bounded integrity command timed out', 124
        (run/(str(i)+'.stdout')).write_text(out)
        (run/(str(i)+'.stderr')).write_text(err)
        commands.append(dict(argv=argv,exit_code=code,cwd=str(ROOT)))
        if code or (i==2 and out.strip()):
            errors.append('Final integrity/staging check failed: '+str(i))
    inputs = [Path(__file__),ROOT/'scripts/dev/repository_guard.py',ROOT/'tools/validate_execution.py',
              ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',
              ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',
              ROOT/'Self-Hosted Maps Server Prompt.md',ROOT/'maps-deep-research-report.md',
              *list((ROOT/'phased-plan/02_PlatformAndSecurity/OG04_EngineeringFoundation').glob('*.md'))]
    report = dict(run_id=rid,status='failed' if errors else 'passed',started_at_utc=started,
                  finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=commands,errors=errors,
                  scope='Final repository guard, current canonical evidence/dependency/state integrity and empty staging. Product suites are not repeated; this does not establish production readiness.',
                  inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},
                  artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],errors=errors),indent=2))
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())

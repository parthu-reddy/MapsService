#!/usr/bin/env python3
"""Retain sequential regressions affected by the additive OSM candidate migration."""
from pathlib import Path
import argparse
import shutil
import datetime
import hashlib
import json
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def selected_report(output,parent):
    summary=json.loads(output)
    path=(ROOT/summary['evidence']/'report.json').resolve()
    path.relative_to((ROOT/parent).resolve())
    if not path.is_file():raise ValueError('explicit report unavailable')
    return str(path.relative_to(ROOT))
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reconcile',type=Path,help='Replay only retained report selection after collector-only failure; do not rerun suites')
    args=parser.parse_args()
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P04/osm-regressions'/stamp;run.mkdir(parents=True)
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],reports={},errors=[],scope='Additive migration 0004 and OSM preparation regression checks; unchanged UI/native engine behavior is not rerun or newly accepted.')
    sequence=[('database','scripts/implementation/probe_database.py','evidence/P03/database-runs'),('ingestion','scripts/implementation/probe_ingestion.py','evidence/P04/ingestion-runs'),('postal','scripts/implementation/probe_postal_import.py','evidence/P04/postal-import-runs'),('quality','scripts/implementation/probe_quality.py','evidence/P04/quality-runs'),('lifecycle','scripts/implementation/probe_lifecycle.py','evidence/P03/lifecycle-commands'),('hygiene','scripts/implementation/probe_repository_hygiene.py','evidence/P03/repository-hygiene'),('ci','scripts/dev/ci.py','evidence/P03/ci-runs')]
    paths=[Path(__file__),ROOT/'Makefile',*[ROOT/script for _,script,_ in sequence]]
    report['collector_command']=[sys.executable,*sys.argv]
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    prior=None
    if args.reconcile:
        previous=args.reconcile.resolve();previous.relative_to(ROOT/'evidence/P04/osm-regressions')
        prior=json.loads(previous.read_text())
        if prior['errors']!=['Missing or ambiguous report lifecycle'] or len(prior['commands'])!=7 or any(c['exit_code'] for c in prior['commands']):raise ValueError('only collector-only lifecycle selection failure can be reconciled')
        for n,h in prior['artifacts_sha256'].items():
            if sha(previous.parent/n)!=h:raise ValueError('retained output changed')
        for n,h in prior['inputs_sha256'].items():
            if n!=str(Path(__file__).relative_to(ROOT)) and sha(ROOT/n)!=h:raise ValueError('executed regression source changed')
        shutil.copyfile(previous,run/'previous-report.json')
        report.update(mode='retained_output_report_selection_replay',previous_report=str(previous.relative_to(ROOT)),scope='Replayed corrected explicit report selection against all seven retained passing suite outputs. No product suites rerun; original collector failure preserved.')
    for name,script,parent in sequence:
        start=datetime.datetime.now(datetime.timezone.utc).isoformat()
        if prior:
            out=(previous.parent/(name+'.stdout')).read_text();err=(previous.parent/(name+'.stderr')).read_text();code=0
        else:
            try:
                p=subprocess.run([sys.executable,script],cwd=ROOT,text=True,capture_output=True,timeout=900)
                out,err,code=p.stdout,p.stderr,p.returncode
            except subprocess.TimeoutExpired:
                out,err,code='','Regression command exceeded bounded 900 seconds',124
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        observed=next(c for c in prior['commands'] if c['name']==name) if prior else dict(name=name,argv=[sys.executable,script],exit_code=code,started_at_utc=start,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
        report['commands'].append({**observed,'reused_from':str(previous.relative_to(ROOT)) if prior else None})
        try:report['reports'][name]=selected_report(out,parent)
        except (ValueError,KeyError,TypeError):report['errors'].append('Missing or ambiguous report '+name)
        if code:report['errors'].append(name+' failed; first failure retained')
        print(json.dumps(dict(regression=name,exit_code=code,report=report['reports'].get(name))),flush=True)
        if code:break
    if report['inputs_sha256']!={str(p.relative_to(ROOT)):sha(p) for p in paths}:report['errors'].append('regression inputs changed during run')
    report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str((run/'report.json').relative_to(ROOT)),status=report['status'],errors=report['errors'])),flush=True)
    return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())

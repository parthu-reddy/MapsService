#!/usr/bin/env python3
"""Retain schema and independent English metric-oracle regression checks."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--native',required=True);a=ap.parse_args()
    native_path=ROOT/a.native;native=json.loads(native_path.read_text())
    if native['status']!='passed':raise ValueError('native capture must pass before validation')
    observed=native_path.parent/'results/quality-observations.json'
    run=ROOT/'evidence/P11/quality-validation'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
    commands=[];errors=[]
    sequence=[('english-schema',['node','scripts/searchquality/check-schema.mjs',str(observed)]),('automation-tests',[sys.executable,'-m','unittest','discover','-s','tests/testing','-v']),('syntax',[sys.executable,'-m','py_compile',*[str(p.relative_to(ROOT)) for p in (ROOT/'scripts/searchquality').glob('*.py')]])]
    for label,argv in sequence:
        start=dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=120);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired:out,err,code='','bounded validation timeout',124
        (run/(label+'.stdout')).write_text(out);(run/(label+'.stderr')).write_text(err)
        commands.append(dict(name=label,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
        if code:errors.append(label+' failed')
    paths=[native_path,observed,*[p for p in (ROOT/'scripts/searchquality').glob('*') if p.is_file()],ROOT/'tests/testing/test_searchquality.py',ROOT/'tests/fixtures/discovery/english-corpus.json']
    report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)


if __name__=='__main__':raise SystemExit(main())

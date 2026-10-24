#!/usr/bin/env python3
"""Retain final W02 document/evidence/dependency/source checks, without rerunning product suites."""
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
    run=ROOT/'evidence/P04/final-checks'/stamp;run.mkdir(parents=True)
    before=ROOT/'execution/VALIDATION.json'
    if before.exists():shutil.copyfile(before,run/'previous-execution-validation.json')
    report_path=str((run/'report.json').relative_to(ROOT))
    for name in ['STATE','CHECKPOINT']:
        path=ROOT/'execution'/(name+'.json');value=json.loads(path.read_text())
        value['postal_import_final_integrity_evidence']=report_path
        path.write_text(json.dumps(value,indent=2)+'\n')
    owner=ROOT/'phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality/implementation.md'
    with owner.open('a') as output:
        output.write('\nFinal sequential document/proof checks are retained at ['+stamp+'](../../../'+report_path+'). They check evidence/dependencies, contracts, repository policy, unchanged original-source hashes and empty staging; they do not repeat product suites.\n')
    started=datetime.datetime.now(datetime.timezone.utc).isoformat();commands=[];errors=[]
    checks=[[sys.executable,'tools/validate_execution.py','--write-report'],['make','contracts-check'],[sys.executable,'scripts/dev/repository_guard.py'],['git','diff','--cached','--name-only']]
    for i,argv in enumerate(checks):
        at=datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:
            p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=180);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired:
            out,err,code='','Bounded check timed out',124
        (run/(str(i)+'.stdout')).write_text(out);(run/(str(i)+'.stderr')).write_text(err)
        commands.append(dict(argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        if code or (i==3 and out.strip()):errors.append('Check failed: '+str(i))
    evidence=ROOT/'evidence/P04/postal-import-runs/20261019T173407.111291Z/report.json'
    originals=json.loads(evidence.read_text())['original_source_sha256']
    preserved=originals=={name:sha(ROOT/name) for name in originals}
    if not preserved:errors.append('Original source changed')
    inputs=[Path(__file__),ROOT/'scripts/dev/repository_guard.py',ROOT/'tools/validate_execution.py',ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'execution/VALIDATION.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',*[ROOT/name for name in originals],*list(owner.parent.glob('*.md'))]
    report=dict(status='failed' if errors else 'passed',started_at_utc=started,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=commands,errors=errors,original_sources_preserved=preserved,original_source_sha256=originals,scope='Final W02 proof/dependency/document/source/staging integrity only; no product suite rerun or production acceptance.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
    (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=report_path,status=report['status'],errors=errors),indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())

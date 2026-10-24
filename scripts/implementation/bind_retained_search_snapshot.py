#!/usr/bin/env python3
"""Bind W04's historical native source artifact to already retained exact bytes."""
from pathlib import Path
import datetime as dt,hashlib,json,os,shutil
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def main():
    target=ROOT/'evidence/P11/P11-W04/manifest.json';m=json.loads(target.read_text())
    name='internal/discovery/native_integration_test.go'
    prior=next(a for a in m['artifacts'] if a['path']==name)
    snapshot=ROOT/'evidence/P11/quality-acceptance/20261021T001950.114607Z/source/internal/discovery/native_integration_test.go.snapshot'
    if sha(snapshot)!=prior['sha256']:raise ValueError('Exact historical source is missing')
    for a in m['artifacts']:
        if a['path']!=name and sha(ROOT/a['path'])!=a['sha256']:raise ValueError('Unreviewed artifact drift '+a['path'])
    run=ROOT/'evidence/P11/ui-snapshot-binding'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
    backup=run/'previous-manifest.json';shutil.copyfile(target,backup)
    note='The historical W04 artifact list also pointed to mutable live native integration source. Its exact recorded bytes already exist in the retained W04 source snapshot, with the identical SHA-256. Retire only the redundant live artifact pointer; retain the original manifest and exact snapshot. Current source/input compatibility remains for the separate W05 native/browser composition; no historical native, original scenario or production acceptance is added.'
    receipt=run/'binding.json';write(receipt,dict(scope=note,retired_live_artifact=prior,retained_exact_snapshot=str(snapshot.relative_to(ROOT)),snapshot_sha256=sha(snapshot)))
    m['artifacts']=[a for a in m['artifacts'] if a['path']!=name]+[dict(path=str(q.relative_to(ROOT)),sha256=sha(q)) for q in [backup,receipt]]
    m['limitations'].append(note);write(target,m)
    write(run/'report.json',dict(status='passed',errors=[],scope=note,command=['python3','scripts/implementation/bind_retained_search_snapshot.py'],inputs_sha256={str(q.relative_to(ROOT)):sha(q) for q in [Path(__file__),snapshot]},artifacts_sha256={os.path.relpath(q,run):sha(q) for q in [backup,receipt,snapshot]}))
    print(json.dumps(dict(status='passed',evidence=str((run/'report.json').relative_to(ROOT))),indent=2))
if __name__=='__main__':main()

#!/usr/bin/env python3
"""Repair ancillary audit metadata only; preserve exact earlier search manifests."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):
    q=p.with_name(p.name+'.context-tmp');q.write_text(json.dumps(d,indent=2)+'\n');os.replace(q,p)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--validation',required=True);a=ap.parse_args()
    validation_path=ROOT/a.validation;validation=json.loads(validation_path.read_text())
    if validation['status']!='passed':raise ValueError('current validation incomplete')
    for n,h in validation['inputs_sha256'].items():
        if sha(ROOT/n)!=h:raise ValueError('validation source drift '+n)
    allowed={'scripts/searchquality/record.py','scripts/searchquality/finalize.py'}
    run=ROOT/'evidence/P11/quality-context-repair'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
    scope='Audit metadata only: register the parked OG15 human checklist/resources paths; distinguish the concurrent OG13 checklist and database counter-proof failures from this current search proof. Native/runtime/schema/evaluator data and passing observations are unchanged. Earlier failing global audits remain failed, and no full global or original-scenario acceptance is granted.'
    context=run/'context.json';write(context,dict(scope=scope,command=[sys.executable,*sys.argv],allowed_inputs=sorted(allowed),validation=a.validation,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
    artifacts={str(context.relative_to(ROOT)):sha(context),a.validation:sha(validation_path),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))}
    for n,h in validation['artifacts_sha256'].items():
        q=validation_path.parent/n
        if sha(q)!=h:raise ValueError('validation artifact drift')
        artifacts[str(q.relative_to(ROOT))]=h
    for n in allowed:
        q=run/Path(n).name;shutil.copyfile(ROOT/n,q);artifacts[str(q.relative_to(ROOT))]=sha(q)
    failed=ROOT/'evidence/P11/quality-final-checks/20261021T002027.916570Z'
    for p in failed.iterdir():
        if p.is_file():
            q=run/'first-final'/p.name;q.parent.mkdir(exist_ok=True);shutil.copyfile(p,q);artifacts[str(q.relative_to(ROOT))]=sha(q)
    state_path=ROOT/'execution/STATE.json';state_raw=state_path.read_bytes();state=json.loads(state_raw);updates={}
    for wid in ['P11-W02','P11-W03','P11-W04']:
        p=ROOT/'evidence/P11'/wid/'manifest.json';d=json.loads(p.read_text());backup=run/(wid+'-before.json');shutil.copyfile(p,backup)
        drift={n for n,h in d['inputs_sha256'].items() if sha(ROOT/n)!=h}
        if drift-allowed:raise ValueError('runtime or other drift cannot be repaired '+str(drift-allowed))
        for item in d['artifacts']:
            if sha(ROOT/item['path'])!=item['sha256']:
                if item['path'] not in allowed:raise ValueError('old artifact drift '+item['path'])
                archive=next((x for x in d['artifacts'] if x['path'] not in allowed and x['sha256']==item['sha256'] and sha(ROOT/x['path'])==item['sha256']),None)
                if archive is None:raise ValueError('earlier ancillary script bytes not preserved')
                # Keep the originally checked bytes as an artifact; the current
                # script is a separately validated input. Original path/hash
                # remains visible in the archived predecessor manifest.
                item['path']=archive['path']
        for n in drift:d['inputs_sha256'][n]=sha(ROOT/n)
        d['artifacts'] += [dict(path=n,sha256=h) for n,h in artifacts.items()]+[dict(path=str(backup.relative_to(ROOT)),sha256=sha(backup))]
        d['limitations'].append(scope)
        if e:=evidence_errors(ROOT,d,d['inputs_sha256']):raise ValueError(str(e))
        updates[p]=d;state['work_packages'][wid]['input_sha256']=d['inputs_sha256']
    if state_path.read_bytes()!=state_raw:raise ValueError('concurrent state update; nothing applied')
    for p,d in updates.items():write(p,d)
    write(state_path,state)
    write(run/'receipt.json',dict(status='passed',scope=scope,commands=[sys.executable,*sys.argv],new_original_scenarios_passed=0))
    print(json.dumps(dict(status='passed',evidence=str((run/'receipt.json').relative_to(ROOT))),indent=2))


if __name__=='__main__':main()

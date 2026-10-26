#!/usr/bin/env python3
"""Verify recorded main-plan execution against current actual evidence."""
from pathlib import Path
import argparse
import json
import sys
from phase0_contracts import evidence_errors, safe_artifact

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts/testing'))
from audit_prerequisites import ObservedFiles
ACCEPTED={'implementation_complete','locally_verified','staging_accepted','production_validated'}

def validate(root):
    root=root.resolve()
    files=ObservedFiles(root)
    digest_file=lambda path:files.sha(str(path.relative_to(root)))
    tracker=json.loads((root/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
    state=json.loads((root/'execution/STATE.json').read_text())
    work={w['id']:w for w in tracker['work_packages']}
    errors=[]
    errors.extend('unknown execution work: '+wid for wid in set(state['work_packages'])-set(work))
    for wid,row in work.items():
        recorded=state['work_packages'].get(wid)
        if row['status'] in ACCEPTED and not recorded:
            errors.append(wid+': accepted work has no execution record');continue
        if not recorded:continue
        if not isinstance(recorded,dict) or recorded.get('id')!=wid:
            errors.append(wid+': invalid task-state identity');continue
        if recorded['status']!=row['status']:errors.append(wid+': tracker/execution states disagree')
        if row['status'] not in ACCEPTED:continue
        for dep in row['dependencies']:
            if work[dep]['status'] not in ACCEPTED:errors.append(wid+': incomplete predecessor '+dep)
        for gate in row.get('external_gates',[]):
            if state.get('external_gates',{}).get(gate,{}).get('status')!='admitted':
                errors.append(wid+': unresolved external gate '+gate)
        if recorded.get('evidence_path')!=row['evidence_target']:
            errors.append(wid+': canonical evidence target differs');continue
        try:
            path=safe_artifact(root,recorded['evidence_path'])
            files.sha(recorded['evidence_path'])
            manifest=json.loads(path.read_text())
            errors.extend(wid+': '+e for e in evidence_errors(root,manifest,manifest['inputs_sha256'],digest_file=digest_file))
            if manifest['id']!=wid:errors.append(wid+': evidence identity mismatch')
            if recorded.get('input_sha256')!=manifest['inputs_sha256'] or recorded['evidence_path'] not in recorded.get('evidence',[]):
                errors.append(wid+': task-state proof context differs from manifest')
        except (OSError,ValueError,KeyError,TypeError) as exc:errors.append(wid+': invalid/missing evidence '+type(exc).__name__)
    for cid,row in state['scenarios'].items():
        if row['status']!='passed':continue
        try:
            files.sha(row['evidence_path'])
            manifest=json.loads(safe_artifact(root,row['evidence_path']).read_text())
            errors.extend(cid+': '+e for e in evidence_errors(root,manifest,manifest['inputs_sha256'],digest_file=digest_file))
            if manifest['id']!=cid:errors.append(cid+': evidence identity mismatch')
        except (OSError,ValueError,KeyError,TypeError) as exc:errors.append(cid+': invalid/missing evidence '+type(exc).__name__)
    for unit in tracker['implementation_units']:
        if unit['status'] in ACCEPTED:
            if not unit.get('implementation_completed_at_utc') or not (root/unit['mistakes_file_path']).is_file():
                errors.append(unit['id']+': missing actual closeout time/lessons')
            if any(work[wid]['status'] not in ACCEPTED for wid in unit['primary_work_package_ids']):
                errors.append(unit['id']+': unaccepted owned work')
    for item in state['human_responsibilities']:
        if item['status']=='open' and not safe_artifact(root,item['path']).is_file():
            errors.append(item['unit_id']+': missing human-responsibility.md')
    errors.extend(files.stable_errors())
    return {'passed':not errors,'errors':errors,'scope':'Actual recorded main-plan evidence integrity and dependency/state consistency. It does not establish source rights or production approval.',
            'hashing':{'requests':files.hash_requests,'unique_file_versions_hashed':len(files.cache)},
            'verified_work_packages':sum(w['status'] in ACCEPTED for w in work.values()),
            'passed_contract_scenarios':sum(s['status']=='passed' and s['scope']=='engineering_contract' for s in state['scenarios'].values()),
            'application_service_tests_executed':state['application_service_tests_executed'],
            'production_ready':False}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--write-report',action='store_true');args=parser.parse_args()
    result=validate(ROOT)
    if args.write_report:(ROOT/'execution/VALIDATION.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2));return 0 if result['passed'] else 1

if __name__=='__main__':raise SystemExit(main())

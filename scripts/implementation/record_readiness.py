#!/usr/bin/env python3
"""Refresh changed foundation proof from actual runs, preserving all prior versions."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools'))
from phase0_contracts import evidence_errors


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ['foundation', 'ci', 'adverse', 'tls', 'recovery']:
        ap.add_argument('--'+name, type=Path, required=True)
    args = ap.parse_args()
    reports = {}
    for name, value in vars(args).items():
        path = value.resolve()
        path.relative_to(ROOT/'evidence/P03')
        record = json.loads(path.read_text())
        for relative, digest in record['inputs_sha256'].items():
            if sha(ROOT/relative) != digest:
                raise ValueError('Changed actual '+name+' input '+relative)
        for relative, digest in record['artifacts_sha256'].items():
            if sha(path.parent/relative) != digest:
                raise ValueError('Changed actual '+name+' artifact '+relative)
        if record.get('errors'):
            raise ValueError('Failed '+name+' report')
        expected = dict(foundation='passed_local_foundation', tls='passed_bounded_https_and_infrastructure_recovery', recovery='passed_infrastructure_dependency_recovery')
        if (name in expected and record.get('outcome') != expected[name]) or (name in ['ci','adverse'] and record.get('passed') is not True):
            raise ValueError('Unaccepted actual '+name+' outcome')
        reports[name] = (path, record)
    recovery = reports['recovery'][1]
    if [p['phase'] for p in recovery['phases']] != ['initial','database-down','database-up','cache-down','cache-up','cancelled'] or not recovery.get('bad_credentials_rejected') or not recovery.get('database_sentinel_preserved'):
        raise ValueError('Incomplete native dependency recovery')
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit = ROOT/'evidence/P03/readiness-records'/stamp
    audit.mkdir(parents=True)
    tracker_path = ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    state_path = ROOT/'execution/STATE.json'
    tracker, state = json.loads(tracker_path.read_text()), json.loads(state_path.read_text())
    work = {w['id']:w for w in tracker['work_packages']}
    changed = []

    def manifest(identifier, scope, sources, command, boot=False):
        inputs, artifacts = {}, {}
        starts, finishes = [], []
        for source in sources:
            path, record = reports[source]
            selected = record['inputs_sha256']
            if boot:
                names = ['scripts/dev/bootstrap.py','.gitignore','.editorconfig','.gitattributes','config/toolchain/foundation.json','config/technology/P02-candidates.json','go.mod','go.sum','apps/web/package.json','apps/web/package-lock.json','tools/api-types/package.json','tools/api-types/package-lock.json','Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']
                preservation=json.loads((path.parent/'bootstrap-preservation.json').read_text())
                for original in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']:
                    if preservation['files_before_sha256'][original] != sha(ROOT/original) or preservation['files_after_sha256'][original] != sha(ROOT/original):
                        raise ValueError('Original source preservation mismatch')
                selected = {n:sha(ROOT/n) for n in names}
            inputs.update(selected)
            inputs[str(path.relative_to(ROOT))] = sha(path)
            for artifact in path.parent.iterdir():
                if artifact.is_file(): artifacts[str(artifact.relative_to(ROOT))] = sha(artifact)
            # Older CI reports do not contain start/end fields. Their UTC run ID
            # and report filesystem mtime are retained explicitly as the fallback.
            start = record.get('started_at_utc')
            if start is None:
                start = datetime.datetime.strptime(path.parent.name,'%Y%m%dT%H%M%S.%fZ').replace(tzinfo=datetime.timezone.utc).isoformat()
            starts.append(start)
            finishes.append(record.get('finished_at_utc') or datetime.datetime.fromtimestamp(path.stat().st_mtime,datetime.timezone.utc).isoformat())
        inputs[str(Path(__file__).relative_to(ROOT))] = sha(Path(__file__))
        value = dict(schema_version=1,id=identifier,status='passed',scope=scope,command=command,
                     started_at_utc=min(starts),finished_at_utc=max(finishes),inputs_sha256=inputs,
                     artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],
                     limitations=['Local foundation acceptance only; no actual source/identity/usable-release or production admission.',
                                  'Full P03-T008 ready identity/data recovery and future P03-T010 authentication redirects remain open. W04/W06 remain planned.',
                                  'No rendered UI changed or browser journey executed in this continuation.',
                                  'CI/adverse legacy report intervals use recorded UTC run IDs and report filesystem mtimes; hosted CI was not dispatched.'])
        issues = evidence_errors(ROOT,value,inputs)
        if issues: raise ValueError(str(issues))
        return value

    def preserve_write(path, value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            history=path.parent/'history';history.mkdir(exist_ok=True)
            (history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
        changed.append(str(path.relative_to(ROOT)))

    foundation_command=['python3','scripts/implementation/run_foundation_checks.py']
    specs=[('P03-W01','Repository/bootstrap and checksum-pinned dependency preservation',['foundation'],foundation_command,True),
           ('P03-W02','First-party Go scaffold, readiness transport/logic and typed browser contract/build',['foundation'],foundation_command,False),
           ('P03-W05','Actual local CI gates and independently failing secret/schema controls',['ci','adverse'],['python3','scripts/dev/ci.py'],False)]
    for wid, scope, sources, command, boot in specs:
        if any(work[d]['status']!='locally_verified' for d in work[wid]['dependencies']):
            raise ValueError('Unaccepted predecessor '+wid)
        proof=manifest(wid,scope,sources,command,boot)
        target=ROOT/work[wid]['evidence_target']
        preserve_write(target,proof)
        state['work_packages'][wid].update(input_sha256=proof['inputs_sha256'],implementation_completed_at_utc=proof['finished_at_utc'])
        for source in sources:
            path=str(reports[source][0].relative_to(ROOT))
            if path not in state['work_packages'][wid]['evidence']: state['work_packages'][wid]['evidence'].append(path)
        cid={'P03-W01':'P03-T003','P03-W02':'P03-T004','P03-W05':'P03-T015'}[wid]
        scenario={**proof,'id':cid}
        preserve_write(ROOT/state['scenarios'][cid]['evidence_path'],scenario)
        state['scenarios'][cid]['run_id']=reports[sources[0]][0].parent.name
    for cid in ['P03-T005','P03-T007','P03-T009']:
        proof=manifest(cid,'Actual local private-network/TLS/prefix and liveness-versus-missing-release checks',['foundation','tls'],['python3','scripts/implementation/probe_tls_recovery.py'])
        preserve_write(ROOT/state['scenarios'][cid]['evidence_path'],proof)
        state['scenarios'][cid]['run_id']=reports['tls'][0].parent.name
    row=state['work_packages']['P03-W03']
    if row['status']!='in_progress' or work['P03-W03']['status']!='in_progress':
        raise ValueError('Expected incomplete W03 before first infrastructure acceptance')
    if any(work[d]['status']!='locally_verified' for d in work['P03-W03']['dependencies']):
        raise ValueError('Unaccepted W03 predecessor')
    proof=manifest('P03-W03','Bounded foundation infrastructure: isolated Compose networks/volumes, fail-closed readiness, authenticated dependency probes/recovery and external host/prefix/TLS/renewal configuration contract',['foundation','tls','recovery'],['python3','scripts/implementation/probe_readiness.py'])
    target=ROOT/work['P03-W03']['evidence_target']
    preserve_write(target,proof)
    work['P03-W03']['status']='locally_verified'
    row.update(status='locally_verified',input_sha256=proof['inputs_sha256'],evidence_path=str(target.relative_to(ROOT)),implementation_completed_at_utc=proof['finished_at_utc'])
    row['evidence'].append(str(target.relative_to(ROOT)))
    for source in ['tls','recovery']:
        path=str(reports[source][0].relative_to(ROOT))
        if path not in row['evidence']:row['evidence'].append(path)
    row['note']='Stated W03 infrastructure acceptance is locally verified. Full ready domain/identity scenarios remain open until their owners implement prerequisites: P05-W01 depends on W03, and P04-W01 depends on W04 which depends on W03. These later integration scenarios cannot become extra W03 prerequisites. Required missing runtime checks fail closed; W04 is next.'
    state['scenarios']['P03-T008']=dict(status='in_progress',scope='supporting_infrastructure_recovery_only',supporting_evidence_path=str(reports['recovery'][0].relative_to(ROOT)),note='Actual data/identity-ready stack and permission enforcement remain open; no scenario pass claimed.')
    state.update(active_unit_id='OG04',current_work_package_id='P03-W04',updated_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),application_service_tests_executed=reports['foundation'][1]['go_test_top_level_methods_passed'],application_http_responses_validated=reports['foundation'][1]['actual_http_observations'],foundation_readiness_recovery_evidence=str(reports['recovery'][0].relative_to(ROOT)))
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n')
    state_path.write_text(json.dumps(state,indent=2)+'\n')
    receipt=dict(recorded_at_utc=state['updated_at_utc'],command=sys.argv,refreshed_manifests=changed,reports={n:str(p.relative_to(ROOT)) for n,(p,_) in reports.items()},work_package_accepted='P03-W03',whole_implementation_unit_accepted=False,source_sha256={n:sha(ROOT/n) for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']})
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(audit.relative_to(ROOT)),refreshed_manifests=len(changed),w03='locally_verified',next_work='P03-W04',tests=state['application_service_tests_executed'],http_responses=state['application_http_responses_validated']),indent=2))


if __name__=='__main__':
    main()

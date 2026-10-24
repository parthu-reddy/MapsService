#!/usr/bin/env python3
"""Admit current scoped W06 evidence; retain earlier failed commands and proof history."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(path, success=True):
    path = path.resolve()
    path.relative_to(ROOT/'evidence/P03')
    record = json.loads(path.read_text())
    for name, digest in record['inputs_sha256'].items():
        if sha(ROOT/name) != digest:
            raise ValueError('Changed input '+name)
    for name, digest in record['artifacts_sha256'].items():
        if sha(path.parent/name) != digest:
            raise ValueError('Changed artifact '+name)
    if success and (record.get('errors') or record.get('status')!='passed'):
        raise ValueError('Failed current lifecycle evidence')
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lifecycle',type=Path,required=True)
    parser.add_argument('--previous-failure',type=Path,required=True)
    args = parser.parse_args()
    report = verify(args.lifecycle)
    required = ['DoctorMissingToolNonzeroAndRemediation','MeasuredResourceAdmissionBeforeMutation',
                'FreshLockedBootWithConcreteImages','ExplicitMigrationAndSyntheticIdempotence',
                'OrdinaryShutdownPreservesRevisionGeometryAndSecrets','DestructiveResetRequiresExactOwner',
                'SignalCancellationRemovesJobConnectionAndPreservesRevision','DocumentedValidateRunsCurrentCI']
    if report.get('cases_passed') != required or not all(report.get(k) for k in ['original_sources_preserved','lockfiles_preserved','independent_volume_preserved']):
        raise ValueError('Incomplete W06 evidence')
    if report['connection_release_seconds'] > 10 or report['cancellation_seconds'] > 10:
        raise ValueError('Cancellation deadline not met')
    prior_path = args.previous_failure.resolve()
    prior_path.relative_to(ROOT/'evidence/P03')
    prior = json.loads(prior_path.read_text())
    if prior['status']!='failed' or not prior['errors']:
        raise ValueError('Missing original failure')
    for name,digest in prior['artifacts_sha256'].items():
        if sha(prior_path.parent/name)!=digest:
            raise ValueError('Changed first-failure output')
    inputs = {**report['inputs_sha256'],**report['source_sha256']}
    artifacts = {}
    command_reports = []
    for relative in report['command_evidence']:
        path = ROOT/relative
        nested = verify(path,success=False)
        # Expected denied commands and signal cancellation are part of native acceptance.
        if nested['status'] not in ['passed','failed','interrupted']:
            raise ValueError('Unknown command outcome')
        inputs.update(nested['inputs_sha256'])
        inputs[relative] = sha(path)
        artifacts[relative] = sha(path)
        for name in nested['artifacts_sha256']:
            child = path.parent/name
            artifacts[str(child.relative_to(ROOT))] = sha(child)
        command_reports.append(dict(path=relative,status=nested['status'],action=nested['action']))
    for path in [args.lifecycle.resolve(),prior_path]:
        artifacts[str(path.relative_to(ROOT))] = sha(path)
        for name in json.loads(path.read_text())['artifacts_sha256']:
            child=path.parent/name
            artifacts[str(child.relative_to(ROOT))]=sha(child)
    for name in ['Makefile','docs/development/LIFECYCLE.md','docs/development/README.md','scripts/implementation/record_lifecycle.py']:
        inputs[name]=sha(ROOT/name)
    ci_path = ROOT/report['ci_evidence']
    ci = json.loads(ci_path.read_text())
    if ci.get('passed') is not True or ci.get('errors'):
        raise ValueError('Actual validate CI did not pass')
    for name,digest in ci['inputs_sha256'].items():
        if sha(ROOT/name)!=digest:
            raise ValueError('Changed CI input '+name)
    inputs.update(ci['inputs_sha256'])
    inputs[str(ci_path.relative_to(ROOT))]=sha(ci_path)
    artifacts[str(ci_path.relative_to(ROOT))]=sha(ci_path)
    for name,digest in ci['artifacts_sha256'].items():
        path=ci_path.parent/name
        if sha(path)!=digest:
            raise ValueError('Changed CI artifact')
        artifacts[str(path.relative_to(ROOT))]=digest
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit = ROOT/'evidence/P03/lifecycle-records'/stamp
    audit.mkdir(parents=True)
    tracker_path=ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    state_path=ROOT/'execution/STATE.json'
    tracker,state=json.loads(tracker_path.read_text()),json.loads(state_path.read_text())
    work={w['id']:w for w in tracker['work_packages']}
    if any(work[d]['status']!='locally_verified' for d in work['P03-W06']['dependencies']):
        raise ValueError('Unaccepted W06 prerequisite')
    limitations = ['Tiny owned local engineering stack, arm64 Go and amd64-emulated PostGIS; no source admission, India coverage, national capacity or production acceptance.',
                   'Measured resource refusal was exercised by raising required budgets above actual available disk/Docker memory. No disk filling, physical memory starvation or production OOM exercise was performed.',
                   'Native database setup and HTTP checks are integration evidence; rendered foundation UI is still open. No UI changed.',
                   'Original cancellation run required immediate PostgreSQL disappearance; corrected test verifies connection release within the adopted 10-second budget. Both attempts are retained.',
                   'OG04 remains in progress: ready identity/data recovery, future auth redirects and other unrun full scenarios retain their owning gates. No unit lessons file is due.']
    base = dict(schema_version=1,status='passed',command=['python3','scripts/implementation/probe_lifecycle.py'],
                started_at_utc=report['started_at_utc'],finished_at_utc=report['finished_at_utc'],
                inputs_sha256=inputs,artifacts=[dict(path=p,sha256=h) for p,h in sorted(artifacts.items())],limitations=limitations)
    changed=[]
    def save(path,value):
        problems=evidence_errors(ROOT,value,value['inputs_sha256'])
        if problems:
            raise ValueError(str(problems))
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            history=path.parent/'history'
            history.mkdir(exist_ok=True)
            (history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')
        changed.append(str(path.relative_to(ROOT)))
    proof={**base,'id':'P03-W06','scope':'Owned doctor/dev-up/dev-down/migrate/synthetic-fixtures/validate commands; locked startup, persistent ordinary shutdown, explicit reset and bounded cancellation'}
    target=ROOT/work['P03-W06']['evidence_target']
    save(target,proof)
    work['P03-W06'].update(status='locally_verified',execution_note='Current native local lifecycle acceptance; '+str(target.relative_to(ROOT))+'. Whole OG04 acceptance remains open.')
    state['work_packages']['P03-W06']=dict(id='P03-W06',status='locally_verified',input_sha256=inputs,
        evidence=[str(target.relative_to(ROOT)),str(args.lifecycle.resolve().relative_to(ROOT)),str(prior_path.relative_to(ROOT))],
        evidence_path=str(target.relative_to(ROOT)),implementation_completed_at_utc=report['finished_at_utc'])
    for cid, scope in {'P03-T001':'actual missing-tool doctor entry point with remediation and nonzero exit',
                       'P03-T002':'locked concrete-image boot, six live services, product readiness remains unavailable without data/identity',
                       'P03-T014':'acknowledged area revision and exact geometry survive ordinary down/up; private credentials preserved',
                       'P03-T017':'actual command signal at a controlled DB advisory-lock wait; no orphan job/connection within deadline; acknowledged data preserved',
                       'P03-T020':'original failed native run and current corrected run retain exact commands, independent outputs and digests'}.items():
        path=ROOT/'evidence/P03/scenarios'/cid/'manifest.json'
        save(path,{**base,'id':cid,'scope':scope})
        state['scenarios'][cid]=dict(status='passed',scope='engineering_lifecycle',evidence_path=str(path.relative_to(ROOT)),run_id=args.lifecycle.parent.name)
    state['scenarios']['P03-T019']=dict(status='in_progress',scope='measured_resource_admission_only',supporting_evidence_path=str(args.lifecycle.resolve().relative_to(ROOT)),
                                      note='Actual available disk/Docker-memory below raised operator requirements rejects before runtime mutation; original documents, locks and sentinel preserved. Physical constrained-volume/VM exhaustion variants remain unrun.')
    state.update(updated_at_utc=now,active_unit_id='OG04',current_work_package_id='P03-W06',
                 foundation_lifecycle_evidence=str(args.lifecycle.resolve().relative_to(ROOT)),foundation_lifecycle_cases_passed=len(required),
                 foundation_current_ci_evidence=str(ci_path.relative_to(ROOT)))
    checkpoint_path=ROOT/'execution/CHECKPOINT.json'
    checkpoint=json.loads(checkpoint_path.read_text())
    next_action='Read OG04 current acceptance gaps and exact dependency graph. W01-W06 have scoped local engineering acceptance; the owning unit stays in progress without a lessons file. Continue remaining independent P03 hygiene/telemetry/foundation-rendered-UI acceptance and track constrained-resource variants honestly; P03-T008 ready identity/data recovery and future T010 auth redirects require their owning P04/P05 implementations. P04-W01 ingestion staging or P05-W01 identity are now eligible by exact prerequisites; use tiny synthetic fixtures and preserve parked source follow-up. No national build, paid provisioning, deployment or new human action is required. Preserve current previews, source uploads, failed runs and original Markdown documents.'
    checkpoint.update(updated_at_utc=now,current_task_id='P03-W06',next_safe_action=next_action,
                      foundation_lifecycle_evidence=str(args.lifecycle.resolve().relative_to(ROOT)),foundation_ci_evidence=str(ci_path.relative_to(ROOT)))
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n')
    state_path.write_text(json.dumps(state,indent=2)+'\n')
    checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    receipt=dict(recorded_at_utc=now,command=sys.argv,accepted='P03-W06',refreshed_manifests=changed,
                 lifecycle_evidence=str(args.lifecycle.resolve().relative_to(ROOT)),prior_failed_evidence=str(prior_path.relative_to(ROOT)),
                 commands=command_reports,whole_implementation_unit_accepted=False,next_safe_action=next_action)
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(audit.relative_to(ROOT)),accepted='P03-W06',whole_unit_accepted=False),indent=2))


if __name__=='__main__':
    main()

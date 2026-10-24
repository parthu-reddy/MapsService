#!/usr/bin/env python3
"""Admit bounded P03-T019 resource evidence and version affected proof."""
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


def read_report(path, current=True):
    path = path.resolve()
    path.relative_to(ROOT/'evidence/P03')
    record = json.loads(path.read_text())
    for name, digest in record['artifacts_sha256'].items():
        if sha(path.parent/name) != digest:
            raise ValueError('Changed raw artifact: '+str(path.parent/name))
    if current:
        for name, digest in record['inputs_sha256'].items():
            if sha(ROOT/name) != digest:
                raise ValueError('Changed current input: '+name)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ['resources','lifecycle','hygiene','rejections']:
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--prior-failure',type=Path,action='append',required=True)
    args = parser.parse_args()
    paths = {name:getattr(args,name).resolve() for name in ['resources','lifecycle','hygiene','rejections']}
    records = {name:read_report(path) for name,path in paths.items()}
    expected = dict(resources=5,lifecycle=8,hygiene=5)
    for name in expected:
        record = records[name]
        if record.get('status')!='passed' or record.get('errors') or len(record['cases_passed'])!=expected[name]:
            raise ValueError('Incomplete acceptance: '+name)
    rejections = records['rejections']
    if rejections.get('passed') is not True or not rejections.get('canary_removed') or len(rejections['commands'])!=2 or not all(c['exit_code'] for c in rejections['commands']):
        raise ValueError('Missing actual CI rejection controls')
    resource = records['resources']
    if (resource['disk_failure']['errno']!=28 or resource['disk_failure']['partial_bytes']<=0 or
        resource['oom_state']['OOMKilled'] is not True or resource['oom_state']['ExitCode']!=137 or
        resource['recovery']['sha256']!=resource['built_artifact']['sha256'] or
        not all(resource.get(k) for k in ['independent_volume_preserved','original_sources_and_locks_preserved','preexisting_containers_preserved'])):
        raise ValueError('Missing actual ENOSPC/OOM/recovery/preservation proof')
    paths['ci'] = ROOT/records['lifecycle']['ci_evidence']
    records['ci'] = read_report(paths['ci'])
    if records['ci'].get('passed') is not True or records['ci'].get('errors'):
        raise ValueError('Current CI failed')
    prior = []
    for path in args.prior_failure:
        record = read_report(path,current=False)
        if record['status']!='failed' or not record['errors']:
            raise ValueError('Prior failure must be actual retained failed evidence')
        prior.append(dict(path=str(path.resolve().relative_to(ROOT)),errors=record['errors']))
    # Check nested lifecycle command proof, including deliberate refusals and
    # interrupted actions. Expected nonzero outcomes remain evidence.
    nested = [ROOT/p for p in records['lifecycle']['command_evidence']]
    for path in nested:
        read_report(path)
    inputs, artifacts = {}, {}
    for path, record in [*[(paths[n],r) for n,r in records.items()],
                         *[(p,read_report(p)) for p in nested]]:
        inputs.update(record['inputs_sha256'])
        artifacts[str(path.relative_to(ROOT))] = sha(path)
        for name, digest in record['artifacts_sha256'].items():
            artifacts[str((path.parent/name).relative_to(ROOT))] = digest
    for path in args.prior_failure:
        path = path.resolve()
        artifacts[str(path.relative_to(ROOT))] = sha(path)
        for name,digest in read_report(path,current=False)['artifacts_sha256'].items():
            artifacts[str((path.parent/name).relative_to(ROOT))] = digest
    for name in ['Makefile','docs/development/LIFECYCLE.md','docs/development/RESOURCES.md',
                 'scripts/implementation/record_resource_constraints.py']:
        inputs[name] = sha(ROOT/name)
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    audit = ROOT/'evidence/P03/resource-records'/stamp
    audit.mkdir(parents=True)
    state_path,tracker_path = ROOT/'execution/STATE.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json'
    state,tracker = json.loads(state_path.read_text()),json.loads(tracker_path.read_text())
    work = {w['id']:w for w in tracker['work_packages']}
    allowed = {'Makefile','scripts/dev/lifecycle.py','scripts/dev/prepare_stack.py','tests/foundation/test_lifecycle.py',
               'scripts/implementation/probe_repository_hygiene.py','docs/development/LIFECYCLE.md'}
    limitations = [
        'Current resource continuation supersedes earlier T019-unrun notes only for measured admission, actual tiny constrained-runtime rejection, real artifact ENOSPC, capped synthetic child kernel OOM and checkpoint-preserving retry.',
        'The real Go edge artifact is compiled normally; its staging runs out of actual tmpfs space. The kernel OOM is a bounded synthetic allocation child supervised through the actual lifecycle Runner, not a Go compiler or whole-VM OOM.',
        'Current full eight-case native lifecycle and five-case hygiene/build probes plus CI validate the disk-admission change. Browser/client, HTTP handlers, SQL/database/roles, TLS/proxy and telemetry implementations are unchanged; their previous bounded acceptance evidence is reused explicitly, not rerun.',
        'No host/evidence filesystem is filled, no shared VM RAM setting is reduced, and no production/resource-capacity/source-admission/physical-device acceptance is claimed. T008 ready identity/data and T010 auth redirects keep OG04 open.'
    ]
    prepared = []
    for group in ['work_packages','scenarios']:
        for identifier,row in state[group].items():
            if row.get('status') not in ['passed','locally_verified'] or not row.get('evidence_path'):
                continue
            path = ROOT/row['evidence_path']
            old = json.loads(path.read_text())
            drift = [n for n,h in old['inputs_sha256'].items() if sha(ROOT/n)!=h]
            if not drift:
                continue
            if not identifier.startswith('P03-') or not set(drift)<=allowed:
                raise ValueError('Unexpected acceptance drift: '+identifier+' '+str(drift))
            for artifact in old['artifacts']:
                if sha(ROOT/artifact['path'])!=artifact['sha256']:
                    raise ValueError('Historical artifact changed: '+artifact['path'])
            context = dict(id=identifier,previous_manifest_sha256=sha(path),changed_inputs=drift,
                           current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},
                           reused_scope=limitations[2])
            context_path = audit/(identifier+'-refresh.json')
            context_path.write_text(json.dumps(context,indent=2)+'\n')
            relative = str(context_path.relative_to(ROOT))
            proof = {**old,'finished_at_utc':now,'command':['python3',*sys.argv],
                     'inputs_sha256':{**old['inputs_sha256'],**inputs,relative:sha(context_path)},
                     'artifacts':[dict(path=n,sha256=h) for n,h in sorted({**{a['path']:a['sha256'] for a in old['artifacts']},**artifacts,relative:sha(context_path)}.items())],
                     'limitations':[*old['limitations'],*limitations]}
            errors = evidence_errors(ROOT,proof,proof['inputs_sha256'])
            if errors:
                raise ValueError(str(errors))
            prepared.append((group,identifier,row,path,proof))
    target = ROOT/'evidence/P03/scenarios/P03-T019/manifest.json'
    proof = dict(schema_version=1,id='P03-T019',status='passed',
                 scope='Local isolated resource admission and actual tmpfs ENOSPC/cgroup OOM with resumable artifact staging, independent sentinel/lock/source preservation and current complete lifecycle regression.',
                 command=['make','resource-test'],started_at_utc=resource['started_at_utc'],finished_at_utc=now,
                 inputs_sha256=inputs,artifacts=[dict(path=n,sha256=h) for n,h in sorted(artifacts.items())],limitations=limitations)
    errors = evidence_errors(ROOT,proof,inputs)
    if errors:
        raise ValueError(str(errors))

    def save(path,value):
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            history = path.parent/'history'
            history.mkdir(exist_ok=True)
            (history/(stamp+'-'+sha(path)[:12]+'.json')).write_bytes(path.read_bytes())
        path.write_text(json.dumps(value,indent=2)+'\n')

    for group,identifier,row,path,value in prepared:
        save(path,value)
        if group=='work_packages':
            row.update(input_sha256=value['inputs_sha256'],last_validated_at_utc=now)
            work[identifier]['last_validated_at_utc'] = now
    save(target,proof)
    state['scenarios']['P03-T019'] = dict(status='passed',scope='engineering_contained_resource_failure',
                                        evidence_path=str(target.relative_to(ROOT)),run_id=paths['resources'].parent.name)
    state.update(updated_at_utc=now,foundation_resource_constraints_evidence=str(paths['resources'].relative_to(ROOT)),
                 foundation_lifecycle_evidence=str(paths['lifecycle'].relative_to(ROOT)),
                 foundation_current_ci_evidence=str(paths['ci'].relative_to(ROOT)),
                 foundation_hygiene_evidence=str(paths['hygiene'].relative_to(ROOT)))
    checkpoint_path = ROOT/'execution/CHECKPOINT.json'
    checkpoint = json.loads(checkpoint_path.read_text())
    next_action = 'Continue P04-W01 synthetic ingestion staging by its exact accepted P01-W01/P03-W04 prerequisites after reading OG06 plan/checklist/validation and available prerequisite lessons. P05-W01 is also eligible. OG04 remains open only for T008 ready identity/data and T010 auth redirects until owning integrations exist. T019 isolated constrained-resource acceptance is locally verified; whole-host/VM exhaustion and production capacity are unclaimed. Preserve source follow-up deferral, originals, uploads, previews, failures and active resources. No new human input, national build, paid provisioning or whole-unit lessons is due.'
    checkpoint.update(updated_at_utc=now,next_safe_action=next_action,
                      foundation_resource_constraints_evidence=state['foundation_resource_constraints_evidence'],
                      foundation_lifecycle_evidence=state['foundation_lifecycle_evidence'],
                      foundation_ci_evidence=state['foundation_current_ci_evidence'],foundation_hygiene_evidence=state['foundation_hygiene_evidence'])
    checkpoint['failed_checks'] = [x for x in checkpoint['failed_checks'] if not x.startswith('OG04 whole-unit acceptance')]
    checkpoint['failed_checks'].append('OG04 whole-unit acceptance remains open for T008 ready identity/data and T010 authentication redirects. T019 isolated constrained-resource variants are locally verified; host/whole-VM exhaustion is unclaimed.')
    state_path.write_text(json.dumps(state,indent=2)+'\n')
    tracker_path.write_text(json.dumps(tracker,indent=2,ensure_ascii=False)+'\n')
    checkpoint_path.write_text(json.dumps(checkpoint,indent=2)+'\n')
    receipt = dict(recorded_at_utc=now,command=sys.argv,accepted='P03-T019',refreshed_manifests=len(prepared),
                   current_reports={n:str(p.relative_to(ROOT)) for n,p in paths.items()},prior_failures=prior,
                   evidence_reuse=limitations[2],whole_unit_accepted=False,next_safe_action=next_action)
    (audit/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(audit.relative_to(ROOT)),accepted='P03-T019',refreshed=len(prepared),whole_unit_accepted=False),indent=2))


if __name__=='__main__':
    main()

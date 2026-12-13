#!/usr/bin/env python3
"""Record one staging-nine target as passed from a retained passing run.

Usage: python3 execution/maps-priority/staging-nine/record.py <P15-T007|P15-T002> runs/<id>/<run_id>

Writes the canonical receipt (audited by review_maps_core.audit_manifest), then updates the ledger row and counts,
execution/STATE.json, the batch plan target, and the owning checklist/validation entries together. Refuses a run that
did not pass, a target that is already passed, and counts that disagree before or after.

--refresh re-records an already passed target from a newer passing run when its receipt's inputs moved (a ship changes
deploy/pins): it rewrites the receipt, the row's decision and STATE, and changes no count or checklist.
"""
from datetime import datetime, timedelta, timezone
from pathlib import Path
import hashlib, json, shutil, subprocess, sys

ROOT = Path(__file__).resolve().parents[3]
BATCH = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT/'scripts/implementation'))
from review_maps_core import Files, audit_manifest  # noqa: E402

# The deployed stack and its supply-chain scan; both change after every ship (CP-107).
DEPLOY_RECEIPT = 'evidence/deploy/oracle-staging/stack/20261213T065903Z-deploy.json'
SCAN_RUN = '49079018648'

# Per target: the receipt scope, decision, inputs that define what ran, and limitations of the run.
TARGETS = {
    'P15-T007': dict(
        evidence='evidence/P15/P15-T007',
        command=['python3', 'execution/maps-priority/staging-nine/harness/boundary.py'],
        report_name='network-boundary-report.json',
        extra_artifacts=[],
        scope=('Original procedure executed against Oracle staging (maps.labouffe.in) from the public network and, for '
               'database grants and Martin sources, on the VM. Not production acceptance.'),
        decision=('Staging probe run {run}: documented public paths answer, enumeration and /public/<rev>/ variants '
                  'serve nothing undocumented, 18 direct TCP ports are closed, Martin lists only basemap and '
                  'public_fixture, martin_runtime/maps_martin read no private relation and are refused every SELECT, '
                  'only the proxy binds publicly, and query/header/bearer bypass variants of private reads match the '
                  'anonymous refusal. First found topology tables readable; fixed by dropping unused PostGIS '
                  'extensions (0dda1f7c8, deployed via pins {pins}).'),
        inputs=['execution/maps-priority/staging-nine/harness/boundary.py',
                'execution/maps-priority/staging-nine/harness/test_boundary.py',
                'internal/platform/database/sql/bootstrap.sql',
                'deploy/compose.production.json',
                'deploy/pins/postgis.env', 'deploy/pins/martin.env', 'deploy/pins/caddy.env',
                'deploy/pins/gateway.env', 'deploy/pins/app.env', 'deploy/pins/tools.env'],
        deploy_receipt=DEPLOY_RECEIPT,
        limitations=[
            'Bypass variants use the anonymous public actor; a signed-in non-privileged labouffe actor needs a real '
            'phone OTP and was not exercised.',
            'Direct TCP probes cover the ports listed in harness/boundary.py DIRECT_PORTS from one public vantage point.',
            'Staging only; production_ready stays false.'],
    ),
    'P15-T002': dict(
        evidence='evidence/P15/P15-T002',
        command=['python3', 'execution/maps-priority/staging-nine/harness/supply.py', '--scan-run', SCAN_RUN,
                 '--deploy-receipt', DEPLOY_RECEIPT],
        report_name='supply-chain-review-report.json',
        extra_artifacts=['security-supply-chain-dossier.json'],
        scope=('Original procedure executed against the images Oracle staging (maps.labouffe.in) runs: supply-chain-scan '
               'run ' + SCAN_RUN + ' on the deployed pins, every container digest and platform read on the VM, per-image '
               'licence and support review, and the production compose trust boundaries. Not production acceptance.'),
        decision=('Staging review run {run}: supply-chain-scan ' + SCAN_RUN + ' is launch eligible with no critical, high or '
                  'unknown finding and no exception; all 13 containers run their pinned digest on linux/arm64; no '
                  'floating tag; no denied licence; every image OS and runtime is in support (Martin 2.0.0 on its newest '
                  'major line); only the proxy publishes ports and app/data are internal. First fixed the blocking '
                  'findings (Go 1.27.5, Caddy, PostGIS sqlite, Planetiler pebble, Valhalla and gateway Ubuntu updates, '
                  'one Valhalla image), deployed via pins {pins}.'),
        inputs=['execution/maps-priority/staging-nine/harness/supply.py',
                'execution/maps-priority/staging-nine/harness/test_supply.py',
                'deploy/compose.production.json', 'scripts/security/ci_scan.py', 'scripts/security/supply_chain.py',
                'evidence/P15/P15-T007/manifest.json'] + [f'deploy/pins/{n}.env' for n in (
                    'app', 'assets', 'cache', 'caddy', 'gateway', 'martin', 'nominatim', 'planetiler', 'postgis', 'public',
                    'redis', 'release', 'tools', 'valhalla')],
        deploy_receipt=DEPLOY_RECEIPT,
        limitations=[
            'Medium, low and negligible findings stay reported per image (dossier); they are not waived and do not block.',
            'Licences: Go modules Syft leaves unlabelled were classified from their own licence files; the remaining '
            'unresolved packages (mostly gateway and Planetiler Java archives) are listed per image in the dossier.',
            'Support dates come from endoflife.date and the Martin GitHub releases on the run date; gateway Ubuntu 22.04 '
            'ends 2027-06-01 and Martin 2.1.0 is available.',
            'Trust boundaries are the deployed compose plus the P15-T007 receipt; a signed-in labouffe actor was not used.',
            'Staging only; production_ready stays false.'],
    ),
}


def sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def load(path):
    return json.loads((ROOT/path).read_text())


def dump(path, value, indent=2):
    (ROOT/path).parent.mkdir(parents=True, exist_ok=True)
    (ROOT/path).write_text(json.dumps(value, indent=indent, ensure_ascii=False) + '\n')


def counts_agree(ledger):
    passed = sum(r['status'] == 'passed' for r in ledger['rows'])
    return (ledger['new_passed'] == passed and ledger['current_passed'] == ledger['baseline_passed'] + passed
            and ledger['remaining'] == ledger['delivery_target'] - passed)


def main(sid, run_dir, *flags):
    refresh = flags == ('--refresh',)
    assert flags in ((), ('--refresh',)), 'unknown flag'
    spec = TARGETS[sid]
    run = BATCH/run_dir
    report = json.loads((run/'report.json').read_text())
    assert report['scenario_id'] == sid and report['passed'] is True and report['error_kind'] is None, 'run did not pass'
    assert all(report['checks'].values()), 'a check is red'
    plan_path = 'execution/maps-priority/staging-nine/PLAN.json'
    plan = load(plan_path)
    ledger_path = plan['ledger_path']
    ledger = load(ledger_path)
    assert counts_agree(ledger), 'ledger counts disagree before recording'
    row = next(r for r in ledger['rows'] if r['scenario_id'] == sid)
    assert (row['status'] == 'passed') == refresh, 'already passed (use --refresh)' if not refresh else 'not passed yet'

    pins = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    evidence = Path(spec['evidence'])
    copied = evidence/spec['report_name']
    (ROOT/evidence).mkdir(parents=True, exist_ok=True)
    shutil.copyfile(run/'report.json', ROOT/copied)
    extras = []
    for name in spec['extra_artifacts']:
        shutil.copyfile(run/name, ROOT/evidence/name)
        extras.append(evidence/name)
    start = datetime.strptime(report['run_id'], '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
    finish = start + timedelta(seconds=report['elapsed_seconds'])
    run_rel = str((run/'report.json').relative_to(ROOT))
    manifest_path = evidence/'manifest.json'
    manifest = {
        'schema_version': 1, 'id': sid, 'status': 'passed', 'scope': spec['scope'],
        'command': spec['command'],
        'started_at_utc': start.isoformat(), 'finished_at_utc': finish.isoformat(),
        'inputs_sha256': {p: sha(p) for p in spec['inputs'] + [spec['deploy_receipt']]},
        'artifacts': [{'path': str(p), 'sha256': sha(p)} for p in [copied] + extras] + [{'path': run_rel, 'sha256': sha(run_rel)}],
        'limitations': spec['limitations'],
    }
    dump(manifest_path, manifest)
    errors = audit_manifest(Files(ROOT), manifest)
    assert not errors, errors

    decision = spec['decision'].format(run=report['run_id'], pins=pins[:9])
    row.update(status='passed', decision=decision, verified_receipt=str(manifest_path))
    if not refresh:
        ledger['current_passed'] += 1
        ledger['new_passed'] += 1
        ledger['remaining'] -= 1
    ledger['updated_at_utc'] = datetime.now(timezone.utc).isoformat()
    assert counts_agree(ledger), 'ledger counts disagree after recording'
    dump(ledger_path, ledger)

    state = load('execution/STATE.json')
    state['scenarios'][sid] = dict(status='passed', evidence_path=str(manifest_path), scope=spec['scope'],
                                   run_id=report['run_id'], previous_state=state['scenarios'].get(sid))
    dump('execution/STATE.json', state)

    target = next(t for t in plan['targets'] if t['scenario_id'] == sid)
    target['supporting_reports'] = [{'path': str(p), 'sha256': sha(p)} for p in [copied] + extras]
    target['remaining_work'] = ['Recorded original acceptance in ' + str(manifest_path) + '.']
    dump(plan_path, plan)
    dump('execution/CURRENT-BATCH.json', plan)  # prepare_plan.py writes the same plan to both; acceptance_batch.py reads this one

    if refresh:
        print(json.dumps({'refreshed': sid, 'run': report['run_id'], 'receipt': str(manifest_path)}))
        return
    checklist, validation = ROOT/row['checklist_path'], ROOT/row['validation_path']
    old = '- [ ] `' + sid + '` —'
    text = checklist.read_text()
    assert text.count(old) == 1, 'checklist entry not found once'
    line = next(l for l in text.splitlines() if l.startswith(old))
    checklist.write_text(text.replace(line, line.replace('- [ ]', '- [x]', 1) + ' **Passed on staging** — [receipt](../../../'
                                      + str(manifest_path) + ').'))
    text = validation.read_text()
    head = '### ' + sid + ' '
    section = text[text.index(head):]
    status_line = next(l for l in section.splitlines() if l.startswith('**Status:**'))
    assert status_line.startswith('**Status:** planned / not run.'), 'unexpected validation status'
    new_status = status_line.replace('**Status:** planned / not run.', '**Status:** passed on staging, run '
                                     + report['run_id'] + ' ([receipt](../../../' + str(manifest_path) + ')).', 1)
    validation.write_text(text[:text.index(head)] + section.replace(status_line, new_status, 1))
    print(json.dumps({'recorded': sid, 'receipt': str(manifest_path), 'counts': {k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')}}))


if __name__ == '__main__':
    main(*sys.argv[1:])

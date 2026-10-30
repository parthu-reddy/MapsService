#!/usr/bin/env python3
"""Check original-procedure delivery targets; CI success alone cannot finish a batch.

Read-only: this never edits ledger status, publishes, deletes, runs suites or
admits data. Exit 0 means valid preflight / verified completed targets; exit 2
means unfinished (including evidenced blockers); exit 1 means invalid evidence.
"""
from pathlib import Path
import argparse
import hashlib
import json
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/implementation'))
from review_maps_core import Files, audit_manifest


class InvalidBatch(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise InvalidBatch(message)


def procedure_hash(procedure):
    raw = json.dumps(procedure, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def read(root, name):
    require(isinstance(name, str) and name and not Path(name).is_absolute(), 'expected workspace-relative evidence path')
    path = root / name
    require(path.resolve().is_relative_to(root.resolve()) and path.is_file(), 'missing or escaped evidence: ' + name)
    return json.loads(path.read_text())


def check(root, plan, finish=False):
    require(plan.get('schema_version') == 1 and plan.get('batch_id'), 'invalid batch version/identity')
    ledger = read(root, plan['ledger_path'])
    frozen_path = root / plan['baseline_ledger']['path']
    baseline = read(root, plan['baseline_ledger']['path'])
    require(hashlib.sha256(frozen_path.read_bytes()).hexdigest() == plan['baseline_ledger']['sha256'], 'baseline ledger bytes changed')
    require(set(plan['baseline_counts']) == {'current_passed', 'new_passed', 'remaining'}, 'missing baseline acceptance counts')
    require(plan['baseline_counts'] == {key: baseline[key] for key in plan['baseline_counts']}, 'baseline counts changed')
    for record in [baseline, ledger]:
        passed = sum(row['status'] == 'passed' for row in record['rows'])
        require(record['delivery_target'] == len(record['rows']) and record['new_passed'] == passed
                and record['current_passed'] == record['baseline_passed'] + passed
                and record['remaining'] == record['delivery_target'] - passed,
                'ledger counts disagree with original scenario statuses')
    by_id = {row['scenario_id']: row for row in ledger['rows']}
    before = {row['scenario_id']: row for row in baseline['rows']}
    require(len(by_id) == len(ledger['rows']), 'duplicate ledger scenario')
    tracker = read(root, plan['tracker_path'])
    packages = {row['id']: row for row in tracker['work_packages']}
    targets = plan.get('targets', [])
    ids = [target['scenario_id'] for target in targets]
    require(ids and len(ids) == len(set(ids)), 'select unique original acceptance targets')
    require(finish or any(by_id.get(i, {}).get('status') != 'passed' for i in ids), 'targets already passed; finish/archive before another campaign')
    require(plan.get('verification', {}).get('heavy_concurrency') == 1, 'heavy verification must preserve measured serial policy')
    require(plan['verification'].get('shared_gates') == 'once_after_related_changes', 'group source changes before shared gates')
    files = Files(root)
    results = []
    for target in targets:
        identity = target['scenario_id']
        require(identity in by_id and identity in before, 'target missing from current/baseline ledger')
        row, original = by_id[identity], target['original_procedure']
        require(before[identity]['status'] != 'passed', 'a baseline pass is not a new closure target')
        require(target['owner'] == row['owner'], 'target owner changed')
        require(original == before[identity]['original_procedure'] == row['original_procedure'], 'original procedure omitted or changed')
        require(target['original_procedure_sha256'] == procedure_hash(original), 'original procedure hash changed')
        expected_dependencies = {wid: packages[wid]['dependencies'] for wid in original['work_package_ids']}
        require(target['dependencies'] == row['dependencies'] == expected_dependencies, 'exact dependency edges changed')
        keys = {kind + ':' + str(i) for kind in ['preconditions', 'steps', 'expected'] for i in range(len(original[kind]))}
        require(set(target['acceptance_mapping']) == keys, 'map every original precondition/step/assertion')
        for mapping in target['acceptance_mapping'].values():
            require(mapping.get('remaining_checks') or mapping.get('existing_coverage'), 'empty acceptance mapping')
        require(target.get('remaining_work'), 'record the complete remaining work, not a component-only checkpoint')
        require(target.get('implementation_scope'), 'missing implementation scope')
        for support in target.get('supporting_reports', []):
            read(root, support['path'])
            require(hashlib.sha256((root / support['path']).read_bytes()).hexdigest() == support['sha256'], 'supporting report bytes changed')
        status = 'ready_for_implementation'
        if finish:
            status = 'unfinished'
            if row['status'] == 'passed':
                receipt = read(root, row.get('verified_receipt'))
                require(receipt.get('id') == identity, 'acceptance receipt targets another scenario')
                errors = audit_manifest(files, receipt)
                require(not errors, 'acceptance receipt audit failed: ' + '; '.join(errors))
                status = 'passed'
            elif target.get('blocker'):
                blocker = target['blocker']
                require(blocker.get('reason') and blocker.get('affected_criteria'), 'blocker must identify cause and affected original criteria')
                require(set(blocker['affected_criteria']) <= keys, 'blocker names unknown criteria')
                files.path(blocker['evidence_path'])
                status = 'blocked_unfinished'
        results.append(dict(scenario_id=identity, status=status, remaining_work=[] if status == 'passed' else target['remaining_work']))
    completed = finish and all(row['status'] == 'passed' for row in results)
    return dict(status='complete' if completed else 'unfinished' if finish else 'preflight_valid',
                batch_complete=completed, targets=results, acceptance_passes_added=sum(by_id[i]['status'] == 'passed' for i in ids),
                counts={key: ledger[key] for key in plan['baseline_counts']},
                net_acceptance_count_change=ledger['current_passed'] - plan['baseline_counts']['current_passed'],
                scope='Delivery control only. Original canonical evidence and prerequisites determine acceptance; no status is mutated.',
                production_ready=False), 0 if completed or not finish else 2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', default='execution/CURRENT-BATCH.json')
    parser.add_argument('--finish', action='store_true', help='refuse completion while any original target is unfinished')
    args = parser.parse_args()
    started = time.monotonic()
    run = secrets.token_hex(16)
    try:
        result, code = check(ROOT, read(ROOT, args.plan), finish=args.finish)
    except InvalidBatch as exc:
        result, code = dict(status='invalid', batch_complete=False, errors=[str(exc)], production_ready=False), 1
    except (ValueError, KeyError, TypeError, OSError):
        result, code = dict(status='invalid', batch_complete=False, errors=['delivery_contract_unavailable'], production_ready=False), 1
    result.update(operation='acceptance_batch', stage='finish' if args.finish else 'preflight', run_id=run, duration_seconds=time.monotonic()-started, error_kind='invalid_delivery_contract' if code == 1 else 'original_acceptance_unfinished' if code == 2 else 'none')
    print(json.dumps(result, indent=2))
    return code


if __name__ == '__main__':
    raise SystemExit(main())

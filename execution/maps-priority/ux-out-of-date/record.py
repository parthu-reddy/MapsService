#!/usr/bin/env python3
"""Mark the acceptance passes whose recorded journey used controls the rebuilt page no longer has (LiquidGlassMapsUX P9.4).

  python3 execution/maps-priority/ux-out-of-date/record.py --receipts FILE [--write]

FILE is the output of scripts/testing/ui_receipts.mjs. Its "read" rows know only the pinned browser files, so a person's
reading decides them: readings.json beside this script, one line each with the reason. A row without a reading stops the
run, and so does a reading for a row that needs none.

An out-of-date pass is not a failure: the services it proved are unchanged, but nobody has run its steps on this page.
Its receipt stays as history. Passes from before the 168-row ledger get a row there, so the total of 507 stays the same.
Without --write only the counts are printed.
"""
import argparse
import datetime as dt
import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LEDGER = ROOT / 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
STATE = ROOT / 'execution/STATE.json'
STATUS = 'out_of_date'


def classify(receipts, readings):
    """{scenario: why} for every pass whose journey changed."""
    unread = {r['scenario'] for r in receipts if r['class'] == 'read'}
    if unread != set(readings):
        raise ValueError(f'readings missing {sorted(unread - set(readings))}, not needed {sorted(set(readings) - unread)}')
    absent = [r['scenario'] for r in receipts if r['class'] == 'receipt_absent']
    if absent:
        raise ValueError(f'receipts not found: {absent}; pass --evidence with the checkout that holds them')
    changed = {}
    for row in receipts:
        if row['class'] == 'journey_changed':
            names = sorted({name for test in row['lost'] for name in test['gone']})
            changed[row['scenario']] = 'its browser test used ' + ', '.join(names[:3]) + (f' and {len(names) - 3} more' if len(names) > 3 else '')
        elif row['class'] == 'read' and readings[row['scenario']]['class'] == 'journey_changed':
            changed[row['scenario']] = readings[row['scenario']]['why']
    return changed


def procedures():
    found = {}
    for name in sorted(glob.glob(str(ROOT / 'docs/implementation-plan/SCENARIOS-*.json'))):
        def walk(node):
            if isinstance(node, dict):
                if re.fullmatch(r'(P\d\d|XC)-T\d+', str(node.get('id'))) and node.get('title'):
                    found.setdefault(node['id'], node)
                node = list(node.values())
            if isinstance(node, list):
                for child in node:
                    walk(child)
        walk(json.loads(Path(name).read_text()))
    return found


def apply(ledger, state, changed, known, now):
    rows = {r['scenario_id']: r for r in ledger['rows']}
    for scenario, why in sorted(changed.items()):
        entry = state['scenarios'].get(scenario)
        row = rows.get(scenario)
        if row is None:
            row = dict(scenario_id=scenario, title=known[scenario]['title'], status='passed', original_procedure=known[scenario],
                       verified_receipt=entry['evidence_path'])
            ledger['rows'].append(row)
            ledger['baseline_passed'] -= 1
            ledger['delivery_target'] += 1
        if row['status'] != 'passed':
            raise ValueError(f'{scenario} is {row["status"]}, not passed')
        row.update(status=STATUS, out_of_date_receipt=row['verified_receipt'], verified_receipt=None,
                   decision=f'Out of date since the page was rebuilt (LiquidGlassMapsUX, December 2026): {why}. The earlier pass stays as history and is not a failure.',
                   blocked_by=None, next_action='Run the original procedure on the rebuilt page when the user asks for it.')
        if entry:
            entry['status'] = STATUS
    passed = sum(r['status'] == 'passed' for r in ledger['rows'])
    ledger.update(new_passed=passed, current_passed=ledger['baseline_passed'] + passed, remaining=ledger['delivery_target'] - passed, updated_at_utc=now)
    state['updated_at_utc'] = now


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--receipts', type=Path, required=True)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    receipts = json.loads(args.receipts.read_text())
    changed = classify(receipts['rows'], json.loads((Path(__file__).parent / 'readings.json').read_text()))
    ledger, state = json.loads(LEDGER.read_text()), json.loads(STATE.read_text())
    before = {k: ledger[k] for k in ('baseline_passed', 'current_passed', 'new_passed', 'remaining', 'delivery_target')}
    apply(ledger, state, changed, procedures(), dt.datetime.now(dt.timezone.utc).isoformat())
    after = {k: ledger[k] for k in before}
    if before['current_passed'] + before['remaining'] != after['current_passed'] + after['remaining']:
        raise ValueError('the total number of procedures changed')
    if args.write:
        LEDGER.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + '\n')
        STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(base=receipts['base'], out_of_date=len(changed), before=before, after=after, written=args.write)))


if __name__ == '__main__':
    sys.exit(main())

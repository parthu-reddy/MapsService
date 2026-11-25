#!/usr/bin/env python3
"""Sync this batch's outcomes into the shared projections, idempotently.

The ledger rows are the source of truth. The script reads them, together with
each audited receipt, and writes the same outcome into:
- execution/STATE.json, the scenario map and batch pointers;
- execution/CHECKPOINT.json, the batch pointers;
- each owning validation.md `**Status:**` line;
- this batch's CHECKPOINT.json and REMAINING.json projection.

A pass is written only when its receipt passes review_maps_core.audit_manifest.
A scenario the user took out of scope keeps its earlier pass under
`historical_execution`. Running the script twice leaves the files unchanged.
"""
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts/implementation'))
from review_maps_core import Files, audit_manifest  # noqa: E402

BATCH = 'next-java-combined-runtime'
OUT = ROOT / 'execution/maps-priority' / BATCH
LEDGER = ROOT / 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
STATE, CHECKPOINT = ROOT / 'execution/STATE.json', ROOT / 'execution/CHECKPOINT.json'
RUN_ID = '20261125T112850Z'
PASSED = ['P05-T022', 'P10-T023', 'P15-T003', 'XC-T010', 'XC-T013']
USER_SCOPED = {
    'P05-T028': 'execution/maps-priority/next-java-combined-runtime/P05-T028-BLOCKER.md',
    'XC-T011': 'execution/maps-priority/next-java-combined-runtime/DECISIONS.md',
}
OPEN = ['P05-T028', 'P15-T007', 'P13-T025', 'P13-T028']


def load(path):
    return json.loads(path.read_text())


def dump(path, value):
    text = json.dumps(value, indent=2, ensure_ascii=False) + '\n'
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def set_status(validation, sid, status):
    text = validation.read_text()
    new, changed = re.subn(r'(### ' + re.escape(sid) + r'[^\n]*\n\n)\*\*Status:\*\*[^\n]+?(?= \*\*Category:\*\*)',
                           lambda m: m[1] + '**Status:** ' + status, text)
    if changed != 1:
        raise SystemExit(f'{sid}: status line not found exactly once in {validation}')
    if new != text:
        validation.write_text(new)


def main():
    ledger, state, checkpoint = load(LEDGER), load(STATE), load(CHECKPOINT)
    rows = {r['scenario_id']: r for r in ledger['rows']}
    files = Files(ROOT)
    for sid in PASSED:
        row = rows[sid]
        receipt = row['verified_receipt']
        manifest = load(ROOT / receipt)
        errors = audit_manifest(files, manifest)
        if row['status'] != 'passed' or errors:
            raise SystemExit(f'{sid}: ledger row is not an audited pass: {errors}')
        entry = {'status': 'passed', 'scope': manifest['scope'], 'evidence_path': receipt, 'run_id': RUN_ID}
        previous = state['scenarios'].get(sid)
        if previous and previous.get('evidence_path') != receipt:
            entry['previous_state'] = previous
        elif previous and 'previous_state' in previous:
            entry['previous_state'] = previous['previous_state']
        state['scenarios'][sid] = entry
        depth = '../' * (len(Path(row['validation_path']).parts) - 1)
        set_status(ROOT / row['validation_path'], sid,
                   f'original acceptance passed on the owned Java/Go composition. [Evidence]({depth}{receipt}).')
    for sid, decision in USER_SCOPED.items():
        row = rows[sid]
        if row['status'] != 'deferred_by_existing_scope' or not row.get('parked_by_user'):
            raise SystemExit(f'{sid}: ledger row is not user-scoped')
        previous = state['scenarios'].get(sid)
        entry = {'status': 'deferred_by_existing_scope', 'scope': 'user_scoped_unsupported_compressed_request_bodies',
                 'reason': row['decision'], 'decision_path': decision}
        historical = previous.get('historical_execution') if previous and previous.get('status') != 'passed' else previous
        if historical:
            entry['historical_execution'] = historical
        state['scenarios'][sid] = entry
        depth = '../' * (len(Path(row['validation_path']).parts) - 1)
        note = ' The earlier local pass is historical.' if historical else ''
        set_status(ROOT / row['validation_path'], sid,
                   'unfinished, user-scoped: compressed request bodies are unsupported (user decision, 25 November 2026), '
                   f'so the compressed variant has no product path.{note} [Decision]({depth}{decision}).')
    counts = {k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')}
    projection = OUT / 'REMAINING.json'
    dump(projection, {'counts': counts, 'ledger': str(LEDGER.relative_to(ROOT)),
                      'remaining_procedures': [{'scenario_id': r['scenario_id'], 'owner': r['owner'], 'status': r['status']}
                                               for r in ledger['rows'] if r['status'] != 'passed'],
                      'production_ready': False})
    batch_checkpoint = OUT / 'CHECKPOINT.json'
    dump(batch_checkpoint, {'status': 'unfinished', 'batch_id': BATCH, 'counts': counts, 'original_passes_added': len(PASSED),
                            'closed_targets': PASSED, 'user_scoped': sorted(USER_SCOPED), 'remaining_targets': OPEN,
                            'finish': f'execution/maps-priority/{BATCH}/finish-4.json', 'production_ready': False})
    next_action = (f'Batch {BATCH} closed P05-T022, P10-T023, P15-T003, XC-T010 and XC-T013. P05-T028 and XC-T011 are '
                   'user-scoped (compressed request bodies unsupported). P15-T007 and P13-T025/T028 stay blocked. '
                   'Choose the next dependency-ready original batch from REMAINING.json.')
    pointer = {'status': 'unfinished', 'checkpoint': str(batch_checkpoint.relative_to(ROOT)), 'counts': counts, 'open': OPEN}
    for record in (state, checkpoint):
        changed = (record.get('current_maps_remaining_projection'), record.get('next_safe_action'), record.get('current_maps_next_java_combined_runtime')) != (str(projection.relative_to(ROOT)), next_action, pointer)
        record['current_maps_remaining_projection'] = str(projection.relative_to(ROOT))
        record['next_safe_action'] = next_action
        record['current_maps_next_java_combined_runtime'] = pointer
        if changed:
            record['updated_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
    dump(STATE, state)
    dump(CHECKPOINT, checkpoint)
    passed_in_state = sum(v.get('status') == 'passed' for v in state['scenarios'].values())
    print(json.dumps({'counts': counts, 'state_passed_entries': passed_in_state}))


if __name__ == '__main__':
    main()

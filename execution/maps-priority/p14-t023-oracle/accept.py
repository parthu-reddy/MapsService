#!/usr/bin/env python3
"""Record the coordinator's acceptance of P14-T023 with version B's capacity gate still blocked.

    python3 execution/maps-priority/p14-t023-oracle/accept.py [--check]

Reads record.py's retained decisions and never re-judges the run. It refuses unless A was refused as stale, B's own run
was refused as not passed, and every check held, so it cannot record B as having capacity proof. --check writes nothing.
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'scripts/implementation'))
from review_maps_core import Files, audit_manifest  # noqa: E402

spec = importlib.util.spec_from_file_location('record_staging_result', ROOT/'execution/maps-priority/record_staging_result.py')
shared = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shared)
SID, EVIDENCE = 'P14-T023', 'evidence/P14/P14-T023'
RECEIPT = f'{EVIDENCE}/manifest.json'
BLOCKED = ('Accepted with the B gate BLOCKED: B\'s rated run did not pass (one of 402,600 offers was never sent by the generator), so no '
           'current capacity proof exists for B and P14-T005 remains proof for A only.')


def load(path):
    return json.loads((ROOT/path).read_text())


def main(*flags):
    assert flags in ((), ('--check',)), __doc__
    manifest, seen = load(RECEIPT), load(f'{EVIDENCE}/observations.json')
    a, b = load(f'{EVIDENCE}/a-submitted-for-b/decision.json'), load(f'{EVIDENCE}/b-submitted/decision.json')
    assert manifest['id'] == SID and manifest['status'] == 'blocked' and all(seen['checks'].values()), 'not an unaccepted blocked receipt'
    assert not a['eligible'] and 'stale_serving_inputs' in a['reasons'] and a['changed_inputs'], 'A was not refused as stale'
    assert not b['eligible'] and b['reasons'] == ['run_not_passed'] and not seen['summary']['passed'], 'B gate is not blocked by its own run'
    manifest.update(status='passed', limitations=[BLOCKED, *manifest['limitations']])
    assert audit_manifest(Files(ROOT), manifest) == [], audit_manifest(Files(ROOT), manifest)
    run = seen['run_id']
    decision = (f'A (P14-T005 run 20261215T104510Z) submitted as B\'s result is refused as stale: {len(a["changed_inputs"])} changed serving and workload '
                f'files. B was measured by the same rated workload on Oracle staging (run {run}): every exercised latency budget met, no error '
                f'response. {BLOCKED} One 4-CPU VM; capacity_rated and production_ready false.')
    ledger, state = load(shared.LEDGER), load(shared.STATE)
    row = shared.update_ledger(ledger, SID, True, RECEIPT, decision, dict(blocked_by=None, next_action='None for this procedure. A passing rated run is needed before any capacity claim for the current version.'))
    state['scenarios'][SID] = dict(status=row['status'], evidence_path=RECEIPT, scope=manifest['scope'], run_id=run, previous_state=state['scenarios'].get(SID))
    link = f'[receipt](../../../{RECEIPT})'
    checklist, body = ((ROOT/row[k]).read_text() for k in ('checklist_path', 'validation_path'))
    lines = [x for x in checklist.splitlines() if x.startswith(f'- [ ] `{SID}` —')]
    assert len(lines) == 1, 'checklist entry not found once'
    checklist = checklist.replace(lines[0], lines[0].replace('- [ ]', '- [x]', 1) + f' **Passed on staging**, B capacity gate blocked — {link}.')
    at, old = body.index(f'### {SID} '), '**Status:** planned / not run.'
    line = next(x for x in body[at:].splitlines() if x.startswith('**Status:**'))
    assert line.startswith(old), 'unexpected validation status'
    body = body[:at] + body[at:].replace(line, f'**Status:** passed on staging, run {run} ({link}); B capacity gate blocked.' + line[len(old):], 1)
    if not flags:
        for path, value in ((RECEIPT, manifest), (shared.LEDGER, ledger), (shared.STATE, state)):
            (ROOT/path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
        (ROOT/row['checklist_path']).write_text(checklist)
        (ROOT/row['validation_path']).write_text(body)
    print(json.dumps(dict(id=SID, written=not flags, counts={k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')})))


if __name__ == '__main__':
    main(*sys.argv[1:])

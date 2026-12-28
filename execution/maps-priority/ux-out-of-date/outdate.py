#!/usr/bin/env python3
"""Mark the passes named in a phase's list as out of date, so that only a run on the present page can renew them.

  python3 execution/maps-priority/ux-out-of-date/outdate.py LIST.md [--write]

LIST.md names them in lines such as "- P05: T004, T024". The earlier receipt stays as history. Without --write only the counts
print.
"""
import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import record  # noqa: E402
from rerun import PAGE  # noqa: E402

COUNTS = ('current_passed', 'new_passed', 'remaining')


def listed(text):
    return [f'{phase}-{test}' for phase, tests in re.findall(r'^- (P\d\d|XC): (.+)$', text, re.M) for test in tests.split(', ')]


def outdate(ledger, state, checks, now):
    """record.py marks them; only its words about the page are this list's own."""
    if len(checks) != len(set(checks)) or not checks:
        raise ValueError('the list is empty or names a check twice')
    record.apply(ledger, state, dict.fromkeys(checks, 'its journey changed'), {}, now)
    for row in ledger['rows']:
        if row['scenario_id'] in checks:
            row.update(decision=f'Out of date: its journey changed with {PAGE}. The earlier pass stays as history and is not a failure.',
                       next_action='Run the original procedure on the present page.')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('list', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    ledger, state = json.loads(record.LEDGER.read_text()), json.loads(record.STATE.read_text())
    before, checks = {k: ledger[k] for k in COUNTS}, listed(args.list.read_text())
    outdate(ledger, state, checks, dt.datetime.now(dt.timezone.utc).isoformat())
    if args.write:
        record.LEDGER.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + '\n')
        record.STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + '\n')
    print(json.dumps(dict(out_of_date=len(checks), before=before, after={k: ledger[k] for k in COUNTS}, written=args.write)))


if __name__ == '__main__':
    main()

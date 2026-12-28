#!/usr/bin/env python3
"""Which passed acceptance checks name a file as an input, and would a change of it put them out of date? Read only.

  python3 scripts/testing/receipts_of.py FILE...     paths from the repository root

For each check the receipt that counts is the one CURRENT-LEDGER.json names, else the newest passed one on this disk
(evidence/**/manifest.json). A receipt holds a file in one of two ways:
  live   its hash of the file itself: any change of the file puts the receipt out of date
  copy   its hash of a copy kept beside it (inputs/<file>.snapshot): the receipt stays whole when the file changes
`current` says whether every input of a live receipt still has its recorded hash today.
"""
import functools
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'


def receipts(root):
    """{check: (receipt path, receipt)}"""
    found = {}
    for path in root.glob('evidence/**/manifest.json'):
        try:
            receipt = json.loads(path.read_text())
        except ValueError:
            continue
        if isinstance(receipt, dict) and receipt.get('id') and receipt.get('status') == 'passed' and isinstance(receipt.get('inputs_sha256'), dict):
            found.setdefault(receipt['id'], []).append((receipt.get('finished_at_utc') or '', str(path.relative_to(root)), receipt))
    ledger = root/LEDGER
    named = {row['scenario_id']: row.get('verified_receipt') for row in json.loads(ledger.read_text())['rows']} if ledger.is_file() else {}
    return {check: next((row[1:] for row in rows if row[1] == named.get(check)), max(rows, key=lambda row: row[:2])[1:]) for check, rows in found.items()}


def holds(receipt, file):
    """'live', 'copy' or None."""
    names = receipt['inputs_sha256']
    if file in names:
        return 'live'
    return 'copy' if any(name.endswith(f'inputs/{file}.snapshot') for name in names) else None


def of(root, files):
    """{file: [(check, 'live' or 'copy', current, receipt path)]}"""
    @functools.cache
    def digest(name):
        path = root/name
        return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
    known = receipts(root)
    return {file: [(check, how, all(digest(name) == value for name, value in receipt['inputs_sha256'].items()), path)
                   for check, (path, receipt) in sorted(known.items()) if (how := holds(receipt, file))] for file in files}


def main(argv):
    if not argv or argv[0].startswith('-'):
        sys.exit(__doc__)
    if missing := [file for file in argv if not (ROOT/file).is_file()]:
        sys.exit(f'not a file of this repository: {", ".join(missing)}')
    for file, rows in of(ROOT, argv).items():
        print(f'{file}: {len(rows)} checks, {sum(how == "live" and current for _, how, current, _ in rows)} of them current and lost by a change')
        for check, how, current, path in rows:
            print(f'  {check}  {how}  {"current" if current else "out of date"}  {path}')


if __name__ == '__main__':
    main(sys.argv[1:])

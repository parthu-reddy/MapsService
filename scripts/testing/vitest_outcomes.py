#!/usr/bin/env python3
"""Compare two vitest JSON reports test by test (CP-075: a skip or a missing test is not a pass).

  python3 scripts/testing/vitest_outcomes.py BEFORE.json AFTER.json [--moved OLD_PREFIX=NEW_PREFIX ...]
      [--split OLD_FILE=NEW_FILE ...]

Each test is identified by its file (relative to the report's root) plus its full name. --moved maps a
file path prefix in BEFORE to its new location in AFTER, for files moved without renaming tests. --split
is for a file only some of whose tests moved: each must be in exactly one of the two files. Exits 1
if any BEFORE test is missing, or not passed, in AFTER. Tests new in AFTER are listed, with their status.
"""
from __future__ import annotations

import argparse
import json
import os
import sys


def outcomes(path: str) -> dict[tuple[str, str], str]:
    report = json.load(open(path, encoding='utf-8'))
    files = [r['name'] for r in report['testResults']]
    root = os.path.commonpath(files) if len(files) > 1 else os.path.dirname(files[0])
    # Anchor at the repository: the common path is at least the checkout root's src/ or packages/ parent.
    while root and not os.path.isfile(os.path.join(root, 'package.json')):
        root = os.path.dirname(root)
    out = {}
    for result in report['testResults']:
        rel = os.path.relpath(result['name'], root)
        for test in result['assertionResults']:
            out[(rel, test['fullName'])] = test['status']
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('before')
    parser.add_argument('after')
    parser.add_argument('--moved', action='append', default=[], help='OLD_PREFIX=NEW_PREFIX')
    parser.add_argument('--split', action='append', default=[], help='OLD_FILE=NEW_FILE')
    args = parser.parse_args()
    splits = dict(s.split('=', 1) for s in args.split)
    moves = [tuple(m.split('=', 1)) for m in args.moved]
    before, after = outcomes(args.before), outcomes(args.after)

    def moved(rel: str) -> str:
        for old, new in moves:
            if rel == old or rel.startswith(old):
                return new + rel[len(old):]
        return rel

    def key(rel: str, name: str) -> tuple[str, str]:
        if rel in splits and (rel, name) not in after:
            return splits[rel], name
        return moved(rel), name

    lost, regressed = [], []
    lost += [f'{rel} :: {name} (still in both files of a split)' for rel, name in before
             if rel in splits and (rel, name) in after and (splits[rel], name) in after]
    for (rel, name), status in sorted(before.items()):
        now = after.get(key(rel, name))
        if now is None:
            lost.append(f'{rel} :: {name}')
        elif status == 'passed' and now != 'passed':
            regressed.append(f'{key(rel, name)[0]} :: {name} ({now})')
    mapped = {key(rel, name) for rel, name in before}
    added = sorted(f'{rel} :: {name} ({status})' for (rel, name), status in after.items() if (rel, name) not in mapped)
    summary = {
        'before': {'tests': len(before), 'passed': sum(s == 'passed' for s in before.values())},
        'after': {'tests': len(after), 'passed': sum(s == 'passed' for s in after.values())},
        'missing_in_after': lost, 'no_longer_passing': regressed, 'new_in_after': added,
    }
    print(json.dumps(summary, indent=1))
    return 1 if lost or regressed or any(not a.endswith('(passed)') for a in added) else 0


if __name__ == '__main__':
    sys.exit(main())

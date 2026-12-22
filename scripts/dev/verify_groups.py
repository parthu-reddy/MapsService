#!/usr/bin/env python3
"""The last job of foundation-checks: pass only when every check group succeeded.

NEEDS holds the workflow's `needs` context as JSON. The jobs it must hold come from ci.GROUPS. The Node shards are one
matrix job, whose single result is `success` only when every shard succeeded.
"""
import json
import os

import ci

SHARD_JOB = 'performance-node'
RESULTS = ('success', 'failure', 'cancelled', 'skipped')


def group_jobs():
    return tuple(dict.fromkeys(SHARD_JOB if group in ci.SHARDS else group for group in ci.GROUPS))


def problems(needs):
    found = []
    for job in group_jobs():
        entry = needs.get(job)
        result = entry.get('result') if isinstance(entry, dict) else None
        if result != 'success':
            found.append(f'{job}: {result if result in RESULTS else "no result"}')
    return found + [f'{job}: not a check group' for job in sorted(set(needs) - set(group_jobs()))]


def main():
    try:
        needs = json.loads(os.environ['NEEDS'])
        found = problems(needs)
    except (KeyError, ValueError, TypeError, AttributeError):
        found = ['the group results could not be read']
    for line in found:
        print(line)
    if not found:
        print(f'all {len(group_jobs())} group jobs succeeded')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())

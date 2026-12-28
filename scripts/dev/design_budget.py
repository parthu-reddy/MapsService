#!/usr/bin/env python3
"""Hold the code to config/design-budget.json: it may get simpler, never worse. Run from anywhere in the repository.

  python3 scripts/dev/design_budget.py            compare; exit 1 on anything worse, or better but not yet recorded
  python3 scripts/dev/design_budget.py --record   write today's lower numbers; refuses while anything is worse

The budget lists what design_audit.go and design_audit.py count, by name:
  go_complexity   functions over complexity 30, each with its value
  go_identical    groups of Go functions with the same body
  python_copies   groups of Python functions with the same body in the live tools
  silent_5xx      Go files whose failure helper can answer 5xx and logs no cause, with how many
A number that must rise (a function that moved or was renamed keeps its value under the new name) is changed in the file
by hand, where a reviewer sees it.
"""
import collections
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
BUDGET = ROOT/'config/design-budget.json'
SPLIT = 'split it, or make it simpler; the limit is 30'
SHARE = 'move the shared body to one place and call it'
LOG = 'record the cause (httpapi.DependencyFailure) before answering 5xx'


def count():
    """What the two audits find now, in the shape of the budget file."""
    go = shutil.which('go') or str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    found = []
    for argv in ([go, 'run', 'scripts/dev/design_audit.go'], [sys.executable, 'scripts/dev/design_audit.py']):
        done = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, timeout=110, env=dict(os.environ, GOFLAGS='-mod=readonly'))
        if done.returncode:
            sys.exit(f'{argv[-1]} failed:\n{done.stderr[-2000:]}')
        found.append(json.loads(done.stdout))
    code, tools = found
    return {'go_complexity': code['complex'], 'go_identical': code['identical'], 'python_copies': tools['python']['identical'],
            'silent_5xx': dict(collections.Counter(place.rsplit(':', 1)[0] for place in tools['silent']))}


def numbers(kind, held, now, advice):
    """(worse, better) for a table of name to number."""
    worse = [f'{kind}: {name} is {value}, ' + (f'the budget is {held[name]}' if name in held else 'and not in the budget') + f': {advice}'
             for name, value in sorted(now.items()) if value > held.get(name, 0)]
    better = [f'{kind}: {name} fell from {value} to {now.get(name, 0)}' for name, value in sorted(held.items()) if now.get(name, 0) < value]
    return worse, better


def groups(kind, held, now, advice):
    """(worse, better) for groups of names. A group may lose members, or fall apart into smaller ones; it may not gain one."""
    # Counted, because one name can hold a body twice (two files of one package main).
    known, current = [collections.Counter(group) for group in held], [collections.Counter(group) for group in now]
    worse = [f'{kind}: {", ".join(group)} have the same body: {advice}' for group, members in zip(now, current)
             if not any(members <= allowed for allowed in known)]
    better = [f'{kind}: {", ".join(group)} no longer all have the same body' for group, members in zip(held, known) if members not in current]
    return worse, better


def compare(budget, now):
    worse, better = [], []
    for test, kind, advice in ((numbers, 'go_complexity', SPLIT), (groups, 'go_identical', SHARE), (groups, 'python_copies', SHARE), (numbers, 'silent_5xx', LOG)):
        for found, more in zip((worse, better), test(kind, budget[kind], now[kind], advice)):
            found += more
    return worse, better


def main(argv):
    if argv not in ([], ['--record']):
        sys.exit(__doc__)
    budget, now = json.loads(BUDGET.read_text()), count()
    worse, better = compare(budget, now)
    if worse:
        print('Worse than config/design-budget.json:', *worse, sep='\n  ')
        return 1
    if better and argv:
        BUDGET.write_text(json.dumps({**budget, **now}, indent=1, ensure_ascii=False) + '\n')
        print('Recorded:', *better, sep='\n  ')
    elif better:
        print('Better than config/design-budget.json. Keep the gain: python3 scripts/dev/design_budget.py --record', *better, sep='\n  ')
        return 1
    print(f'{len(now["go_complexity"])} Go functions over complexity 30, {len(now["go_identical"])} identical groups in Go, '
          f'{sum(len(g) - 1 for g in now["python_copies"])} extra copies in Python tools, {sum(now["silent_5xx"].values())} silent failure helpers')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

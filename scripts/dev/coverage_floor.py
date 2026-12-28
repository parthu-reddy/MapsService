#!/usr/bin/env python3
"""No Go package may lose test coverage: compare a `go test -cover -json ./...` output with config/design-budget.json.

  python3 scripts/dev/coverage_floor.py OUTPUT            exit 1 when a package is over a point below its floor, or has none
  python3 scripts/dev/coverage_floor.py OUTPUT --record   raise floors and add new packages; a floor is never lowered here

A floor is the measured share of statements, rounded down. The point of slack is for tests whose timing decides a branch.
Packages without a test, and those with nothing to cover, need no floor. A floor that must fall is lowered by hand.
"""
import json
import math
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
BUDGET = ROOT/'config/design-budget.json'
MODULE = 'mapsservice.local/maps/'
SLACK = 1
COVERAGE = re.compile(r'coverage: (\d+(?:\.\d+)?)% of statements')


def measured(output):
    found = {}
    for line in output.splitlines():
        record = json.loads(line)
        share = COVERAGE.search(record.get('Output', ''))
        if share:
            found[record['Package'].removeprefix(MODULE)] = float(share[1])
    return {package: share for package, share in found.items() if share}


def problems(floors, now):
    wrong = [f'{package}: {now.get(package, 0)} % of statements tested, the floor is {floor} %' for package, floor in sorted(floors.items())
             if now.get(package, 0) < floor - SLACK]
    return wrong + [f'{package}: {share} % tested and no floor yet; add it with --record' for package, share in sorted(now.items()) if package not in floors]


def main(argv):
    if len(argv) not in (1, 2) or argv[1:] not in ([], ['--record']):
        sys.exit(__doc__)
    budget, now = json.loads(BUDGET.read_text()), measured(Path(argv[0]).read_text())
    if not now:
        sys.exit(f'{argv[0]} holds no coverage: was it `go test -cover -json`?')
    floors = budget.get('go_coverage', {})
    if argv[1:]:
        floors = budget['go_coverage'] = dict(sorted({**floors, **{package: max(floors.get(package, 0), math.floor(share)) for package, share in now.items()}}.items()))
        BUDGET.write_text(json.dumps(budget, indent=1, ensure_ascii=False) + '\n')
    wrong = problems(floors, now)
    print(*(wrong or [f'{len(now)} packages keep their coverage']), sep='\n')
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

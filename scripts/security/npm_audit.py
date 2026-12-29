#!/usr/bin/env python3
"""Fails on a known high or critical fault in any npm lock file of the project (npm's own advisory list; needs the network).

  python3 scripts/security/npm_audit.py

A finding that is accepted for now stands in config/security/accepted-npm-findings.json as {"GHSA-...": {"reason": ..., "until":
"YYYY-MM-DD"}}. After that day it fails again, and an entry that npm no longer reports fails too, so the list stays short.
"""
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FOLDERS = ('apps/web', 'tests/e2e', 'tools/api-types')
ACCEPTED = ROOT/'config/security/accepted-npm-findings.json'
SERIOUS = ('high', 'critical')


def advisories(report):
    """{advisory: (severity, package, fixed by)} of one `npm audit --json`, serious ones only."""
    if 'vulnerabilities' not in report or 'metadata' not in report:
        raise ValueError('npm gave no audit: ' + str(report.get('message') or report.get('error'))[:200])
    found = {}
    for package, entry in report['vulnerabilities'].items():
        for cause in entry['via']:
            if isinstance(cause, dict) and cause['severity'] in SERIOUS:
                found[cause['url'].rsplit('/', 1)[-1]] = (cause['severity'], package, entry.get('fixAvailable'))
    counted = sum(report['metadata']['vulnerabilities'][level] for level in SERIOUS)
    if counted and not found:
        raise ValueError(f'npm counts {counted} serious faults and names none')
    return found


def problems(found, accepted, today):
    """`found` is {folder: advisories}. Every line is a reason to fail."""
    out, seen = [], set()
    for folder, faults in found.items():
        for name, (severity, package, fix) in sorted(faults.items()):
            seen.add(name)
            entry = accepted.get(name)
            if entry is None:
                out.append(f'{folder}: {package} has {name} ({severity}); ' + (f'fixed by {fix["name"]} {fix["version"]}' if isinstance(fix, dict) else 'npm audit fix' if fix else 'no fix yet'))
            elif entry['until'] < today:
                out.append(f'{folder}: {name} was accepted until {entry["until"]}')
    out += [f'{name} is accepted and no longer reported: remove it' for name in sorted(set(accepted) - seen)]
    return out


def read_accepted(path=ACCEPTED, pattern=r'GHSA(-[0-9a-z]{4}){3}'):
    accepted = json.loads(Path(path).read_text())
    for name, entry in accepted.items():
        if not re.fullmatch(pattern, name) or set(entry) != {'reason', 'until'} or not entry['reason'].strip():
            raise ValueError(f'{name}: needs a reason and an end date')
        # Python also reads 20270101, which sorts after every date with dashes and would never end.
        if datetime.date.fromisoformat(entry['until']).isoformat() != entry['until']:
            raise ValueError(f'{name}: the end date must be written YYYY-MM-DD')
    return accepted


def main():
    found = {}
    for folder in FOLDERS:
        done = subprocess.run(['npm', 'audit', '--json'], cwd=ROOT/folder, capture_output=True, text=True, timeout=100)
        found[folder] = advisories(json.loads(done.stdout or '{}'))
    wrong = problems(found, read_accepted(), datetime.date.today().isoformat())
    print(json.dumps(dict(operation='npm_audit', folders=len(found), serious=sum(map(len, found.values())), problems=wrong), indent=1))
    return int(bool(wrong))


if __name__ == '__main__':
    sys.exit(main())

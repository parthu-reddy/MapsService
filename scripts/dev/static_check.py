#!/usr/bin/env python3
"""Static analysis of both Go modules with staticcheck, tests and integration tests included.

  python3 scripts/dev/static_check.py

The checks stand in staticcheck.conf, at the root and, with its reason, beside code where one is switched off.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/lib'))
import go_scanners  # noqa: E402


def findings(folder, code, out, err):
    """Every line is a reason to fail: what staticcheck found, or why it cannot be said to have looked."""
    lines = [f'{folder}: {line}' for line in out.splitlines() if line.strip()]
    if code not in (0, 1) or code == 1 and not lines or 'matched no packages' in err:
        lines.append(f'{folder}: staticcheck gave no answer (exit {code}): {" ".join(err.split())[-300:]}')
    return lines


def main():
    binary, env = go_scanners.build('staticcheck')
    wrong = []
    for folder in go_scanners.MODULES:
        done = subprocess.run([binary, '-tags=integration', './...'], cwd=ROOT/folder, env=env, capture_output=True, text=True, timeout=250)
        wrong += findings(folder, done.returncode, done.stdout, done.stderr)
    for line in wrong:
        print('  staticcheck: ' + line)
    print(json.dumps(dict(operation='static_check', modules=len(go_scanners.MODULES), problems=len(wrong))))
    return int(bool(wrong))


if __name__ == '__main__':
    sys.exit(main())

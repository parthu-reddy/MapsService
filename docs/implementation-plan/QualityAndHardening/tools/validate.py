#!/usr/bin/env python3
"""Run one phase's checks: the ```python blocks of its validation.md, each under its own ### heading.

    python3 docs/implementation-plan/QualityAndHardening/tools/validate.py PHASE [--live] [--list]

A block passes when it raises nothing. A heading that ends in (live) asks the live site and runs only with --live; until
then it is reported as not run, never as passed. Exit 0 only when every block ran and passed; 2 when some were not run.
Blocks may use the helpers below without importing them.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

PLAN = Path(__file__).resolve().parents[1]
ROOT = PLAN.parents[2]
GATEWAY = ROOT.parent/'MapsDependenciesClones.nosync/ApiGateway'
SITE = 'https://maps.labouffe.in'
GO = ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
ENV = dict(os.environ, GOTOOLCHAIN='local', GOFLAGS='-mod=readonly', GOCACHE=str(ROOT/'.tools/go-cache'), GOPATH=str(ROOT/'.tools/go-path'))


def check(true, message):
    if not true:
        raise AssertionError(message)


def text(path):
    check((ROOT/path).is_file(), f'{path} does not exist')
    return (ROOT/path).read_text()


def run(*argv, cwd=ROOT, ok=(0,), timeout=900):
    done = subprocess.run([str(a) for a in argv], cwd=cwd, env=ENV, capture_output=True, text=True, timeout=timeout)
    check(done.returncode in ok, f'{" ".join(map(str, argv))} ended with {done.returncode}\n{(done.stdout + done.stderr)[-1500:]}')
    return done.stdout


def go_tests(package, *names):
    """Each named test ran and passed. A name that matches no test fails, which `go test -run` alone would not say."""
    out = run(GO, 'test', '-count=1', '-json', '-run', '^(' + '|'.join(names) + ')$', package, ok=(0, 1))
    ended = {e['Test']: e['Action'] for e in map(json.loads, filter(None, out.splitlines())) if e.get('Test') and e['Action'] in ('pass', 'fail', 'skip')}
    for name in names:
        check(ended.get(name) == 'pass', f'{package} {name}: {ended.get(name, "no such test")}')


def node_tests(path, minimum):
    text(path)
    out = run('node', '--test', '--test-reporter=tap', path, ok=(0, 1))
    count = {k: int(v) for k, v in re.findall(r'^# (pass|fail|skipped) (\d+)', out, re.M)}
    check(count.get('fail') == 0 and count.get('skipped') == 0 and count.get('pass', 0) >= minimum, f'{path}: {count}, at least {minimum} must pass')


def python_tests(path, minimum):
    text(path)
    done = subprocess.run([sys.executable, '-m', 'unittest', '-v', path], cwd=ROOT, capture_output=True, text=True, timeout=900)
    ran = re.search(r'Ran (\d+) test', done.stderr)
    check(done.returncode == 0 and 'skipped' not in done.stderr and ran and int(ran[1]) >= minimum, f'{path}: at least {minimum} must pass\n{done.stderr[-1200:]}')


def mutations(spec, minimum):
    """Every defect of the spec, put back on purpose, makes its own test fail."""
    check(len(json.loads(text(spec))) >= minimum, f'{spec}: fewer than {minimum} defects')
    with tempfile.TemporaryDirectory() as out:
        run(sys.executable, 'scripts/testing/mutate.py', spec, '--out', out, timeout=1800)


def headers(path='/'):
    out = run('curl', '-sS', '-m', '20', '-D', '-', '-o', os.devnull, SITE + path)
    return {k.lower(): v.strip() for k, v in (line.split(':', 1) for line in out.splitlines() if ':' in line)}


def live_tiles():
    """The fixed live sample of tools/live_tiles.py, for the map revision that the deploy configuration names."""
    found = set(re.findall(r'"snapshot_manifest_sha256": "([0-9a-f]{64})"', text('config/deploy/oracle-staging.json')))
    check(len(found) == 1, f'the deploy configuration names {len(found)} map revisions')
    return json.loads(run(sys.executable, PLAN/'tools/live_tiles.py', found.pop()))


def tool(name, *argv):
    """One of this plan's audit tools, or its permanent place in the repository once phase 2 or 4 has moved it there."""
    moved = {'tile_audit.py': 'scripts/national/basemap_audit.py', 'code_audit.py': 'scripts/dev/design_audit.py', 'analyse_go.go': 'scripts/dev/design_audit.go'}[name]
    path = ROOT/moved if (ROOT/moved).is_file() else PLAN/'tools'/name
    return json.loads(run(*((GO, 'run') if name.endswith('.go') else (sys.executable,)), path, *argv))


def main(argv):
    phases = sorted(PLAN.glob(f'Phase{argv[0]}_*')) if argv else []
    if len(phases) != 1:
        sys.exit(__doc__)
    blocks = re.findall(r'^### (.+?)\n(?:(?!^### ).*\n)*?```python\n(.*?)^```', (phases[0]/'validation.md').read_text(), re.M | re.S)
    tally = dict.fromkeys(('PASS', 'FAIL', 'NOT RUN'), 0)
    for name, code in blocks:
        compiled, why = compile(code, name, 'exec'), ''
        if '--list' in argv or (name.endswith('(live)') and '--live' not in argv):
            result = 'NOT RUN'
        else:
            try:
                exec(compiled, dict(globals()))
                result = 'PASS'
            except Exception as error:
                result, why = 'FAIL', str(error) if isinstance(error, AssertionError) else traceback.format_exc(limit=-1)
        tally[result] += 1
        print(f'{result:8}{name}' + (f'\n        {why.strip()}' if why else ''), flush=True)
    print(phases[0].name, tally)
    sys.exit(1 if tally['FAIL'] or not blocks else 2 if tally['NOT RUN'] else 0)


if __name__ == '__main__':
    main(sys.argv[1:])

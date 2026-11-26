#!/usr/bin/env python3
"""Fast development feedback; existing phase runners remain the acceptance gates."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
PROJECTS = ['chromium-desktop', 'firefox-desktop', 'webkit-desktop',
            'chromium-android-emulated', 'webkit-ios-emulated']
BROWSER_RUNNERS = {
    'foundation': 'scripts/e2e/foundation.py',
    'map': 'scripts/mapexperience/probe.py',
    'independent': 'scripts/independentmaps/probe.py',
    'assets': 'scripts/mapassets/probe.py',
    'editor': 'scripts/e2e/run.py',
}


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--suite', choices=['unit', *BROWSER_RUNNERS], default='unit')
    parser.add_argument('--package', action='append', help='Go package, e.g. ./internal/postal; default ./...')
    parser.add_argument('--project', action='append', choices=PROJECTS)
    parser.add_argument('--matrix', action='store_true', help='Run the selected browser suite in all five projects')
    parser.add_argument('--grep', help='Browser test title regex; selective, never full acceptance')
    parser.add_argument('--base', choices=['/', '/maps-service/'], default='/')
    parser.add_argument('--jobs', type=int, choices=[1, 2], default=2,
                        help='Independent unit/tool commands only; browser fixtures run serially')
    args = parser.parse_args(argv)
    if args.suite == 'unit' and (args.project or args.matrix or args.grep or args.base != '/'):
        parser.error('browser selection flags require a browser suite')
    if args.suite != 'unit' and args.package:
        parser.error('--package applies only to --suite unit')
    if args.matrix and args.project:
        parser.error('--matrix and --project are mutually exclusive')
    if args.base != '/' and args.suite in ('foundation', 'editor'):
        parser.error('foundation already tests both base paths; editor has no --base selection')
    if any(not re.fullmatch(r'\./(?:\.\.\.|(?:internal|cmd)(?:/[A-Za-z0-9_.-]+)*(?:/\.\.\.)?)', p)
           or '..' in p.split('/') for p in args.package or []):
        parser.error('--package must name ./..., ./internal/... or ./cmd/... inside this repository')
    return args


def commands(args, go):
    if args.suite == 'unit':
        return [
            ('go-race', [go, 'test', '-race', '-count=1', '-json', *(args.package or ['./...'])], 180),
            ('python-foundation', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests/foundation', '-v'], 120),
            ('python-runner', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests/testing', '-v'], 30),
            ('python-maintenance', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests/maintenance', '-v'], 60),
            ('map-model', ['node', '--test', 'tests/map/model.test.mjs', 'tests/map/postal.test.mjs'], 30),
            ('web-typecheck', ['npm', '--prefix', 'apps/web', 'run', 'typecheck'], 60),
        ]
    argv = [sys.executable, BROWSER_RUNNERS[args.suite]]
    if args.suite == 'editor':
        argv += ['--suite', 'editor']
    elif args.suite != 'foundation':
        argv += ['--base', args.base]
    if not args.matrix:
        for project in args.project or ['chromium-desktop']:
            argv += ['--project', project]
    if args.grep:
        argv += ['--grep', args.grep]
    return [('browser-' + args.suite, argv, 1200)]


def terminate(child):
    """Kill the owned process group, including children of a timed-out command."""
    try:
        os.killpg(child.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        child.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    # A parent can exit on TERM while one of its descendants remains alive.
    try:
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    child.wait(timeout=3)


def execute(task, run, env, root=ROOT):
    name, argv, timeout = task
    start = time.monotonic()
    row = dict(name=name, argv=[str(x) for x in argv], cwd=str(root),
               started_at_utc=now(), timeout_seconds=timeout, timed_out=False)
    print('Running ' + name, flush=True)
    try:
        with (run / (name + '.stdout')).open('w') as out, (run / (name + '.stderr')).open('w') as err:
            child = subprocess.Popen(argv, cwd=root, env=env, stdout=out, stderr=err, start_new_session=True)
            try:
                row['exit_code'] = child.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                terminate(child)
                row.update(exit_code=124, timed_out=True)
            except BaseException:
                terminate(child)
                raise
    except OSError as exc:
        row.update(exit_code=127, error=type(exc).__name__ + ': ' + str(exc))
    row.update(finished_at_utc=now(), duration_seconds=round(time.monotonic() - start, 3))
    print(f"{name}: exit {row['exit_code']} ({row['duration_seconds']}s)", flush=True)
    return row


def input_files(args):
    # Additive tooling: no changes to checksum-pinned acceptance runners/configs.
    if args.suite != 'unit':
        # The delegated runner checks its own exact fixture/application inputs.
        return [Path(__file__), ROOT / BROWSER_RUNNERS[args.suite]]
    files = [Path(__file__), ROOT / 'go.mod', ROOT / 'go.sum', ROOT / 'config/toolchain/foundation.json']
    for folder in ['cmd', 'internal', 'tests/foundation', 'tests/testing', 'tests/map', 'scripts/dev', 'apps/web/src']:
        files += [p for p in (ROOT / folder).rglob('*')
                  if p.is_file() and '__pycache__' not in p.parts and not p.name.startswith('.')]
    files += [ROOT / name for name in BROWSER_RUNNERS.values()]
    for folder in ['apps/web', 'tests/e2e']:
        files += [ROOT / folder / name for name in ['package.json', 'package-lock.json']]
    files += list((ROOT / 'tests/e2e').glob('*.config.ts'))
    files += [ROOT / 'apps/web' / name for name in ['vite.config.ts', 'tsconfig.json']]
    return sorted(set(files))


def browser_evidence(raw, root=ROOT):
    match = re.search(r'"evidence":\s*"([^"]+)"', raw)
    if not match:
        raise ValueError('Browser runner did not produce an evidence reference')
    path = root / match.group(1)
    if path.suffix != '.json':
        path /= 'report.json'
    if not path.resolve().is_relative_to((root / 'evidence').resolve()):
        raise ValueError('Browser evidence reference is outside repository evidence')
    child = json.loads(path.read_text())
    stats = child.get('stats', {})
    if child.get('errors') or not stats.get('expected') or any(stats.get(k) for k in ['unexpected', 'skipped', 'flaky']):
        raise ValueError('Browser report is failed, empty, skipped or flaky')
    return dict(path=str(path.relative_to(root)), sha256=sha(path), selection=child.get('selection'), stats=stats)


def main(argv=None):
    args = parse_args(argv)
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT / 'evidence/P03/fast-feedback' / stamp
    run.mkdir(parents=True)
    start = time.monotonic()
    inputs = {str(p.relative_to(ROOT)): sha(p) for p in input_files(args)}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly',
               GOCACHE=str(ROOT / '.tools/go-cache'), GOPATH=str(ROOT / '.tools/go-path'),
               npm_config_cache=str(ROOT / '.tools/npm-cache'),
               PLAYWRIGHT_BROWSERS_PATH=str(ROOT / '.tools/playwright-browsers'))
    go = shutil.which('go') or str(ROOT / '.tools/go/go1.27.3-darwin-arm64/go/bin/go')
    tasks = commands(args, go)
    report = dict(started_at_utc=now(), selection=vars(args), commands=[], errors=[],
                  kind='development_feedback', acceptance=False, automatic_retries=0,
                  scope='Fresh selected checks only. Existing full CI, native integration and required browser matrices remain completion gates.',
                  inputs_sha256=inputs)
    try:
        with ThreadPoolExecutor(max_workers=args.jobs if args.suite == 'unit' else 1) as pool:
            futures = [pool.submit(execute, task, run, env) for task in tasks]
            report['commands'] = [future.result() for future in futures]
        for row in report['commands']:
            if row['exit_code']:
                report['errors'].append(row['name'] + ' failed; stdout/stderr retained')
        if args.suite == 'unit':
            events = [json.loads(line) for line in (run / 'go-race.stdout').read_text().splitlines() if line.startswith('{')]
            report['go_tests_executed'] = sum(e.get('Action') == 'run' for e in events)
            if not report['go_tests_executed']:
                report['errors'].append('Go selection executed zero tests')
        else:
            raw = (run / tasks[0][0]).with_suffix('.stdout').read_text()
            # Preserve a direct link to the delegated runner's authoritative report.
            report['browser_evidence'] = browser_evidence(raw)
        for name, digest in inputs.items():
            if not (ROOT / name).is_file() or sha(ROOT / name) != digest:
                report['errors'].append('Input changed during run: ' + name)
    except (Exception, KeyboardInterrupt) as exc:
        report['errors'].append(type(exc).__name__ + ': ' + str(exc))
    finally:
        report.update(passed=not report['errors'], finished_at_utc=now(),
                      duration_seconds=round(time.monotonic() - start, 3),
                      artifacts_sha256={p.name: sha(p) for p in run.iterdir() if p.is_file()})
        (run / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)), passed=report['passed'],
                          duration_seconds=report['duration_seconds'], errors=report['errors']), indent=2))
    return int(not report['passed'])


if __name__ == '__main__':
    raise SystemExit(main())

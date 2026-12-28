#!/usr/bin/env python3
"""Run the cheap hosted checks on this Mac, on a clean copy of the exact commit, before a ship starts anything.

    python3 scripts/deploy/preflight.py [--commit REF]   # default origin/main

The repository guard, the foundation and deploy tests and contracts-check run side by side, with the commands the copy's
own scripts/dev/ci.py gives the hosted run, and beside them validate_plan.py's structure and address scan with this
checkout's target file. Nothing runs in the working folder, so ignored and uncommitted files cannot help a test pass
(CP-110). First, and also when a pass is reused, the @labouffe/ui package installed in this checkout must be the one the
commit's pin names: a ship builds the web app here. It cannot find Linux-only failures, and tests that need Go skip: it adds to the hosted checks and replaces none.

A pass is recorded in evidence/deploy/oracle-staging/preflight/<sha>.json and reused, so ship_public.py and then ship.py
run the checks once. A failure keeps each failed check's private log beside it. The copy is removed however the run ends;
after a SIGKILL the next run removes it.
"""
import argparse
import ast
import hashlib
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/deploy'), str(ROOT/'scripts/testing')]
import clean_group  # noqa: E402  (puts scripts/dev on the path)
import ci  # noqa: E402
import labouffe_ui  # noqa: E402
import remote  # noqa: E402
import validate_plan  # noqa: E402

RECORDS = ROOT/'evidence/deploy/oracle-staging/preflight'
# Seconds one check may take. Measured on this Mac side by side: the deploy tests are the longest, about 70 to 90 s.
CHECK_LIMIT = 4*60
HOSTED = ('repository-guard', 'foundation', 'deploy', 'contracts-check')  # stages of ci.py
SCAN = 'plan-scan'
CHECKS = (*HOSTED, SCAN)
SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


def record_path(commit):
    return RECORDS/f'{commit}.json'


def passed_before(commit):
    try:
        record = json.loads(record_path(commit).read_text())
    except (OSError, ValueError):
        return False
    return (isinstance(record, dict) and record.get('kind') == 'preflight' and record.get('passed') is True
            and record.get('commit') == commit and isinstance(record.get('seconds'), dict)
            and set(record['seconds']) == set(CHECKS))


def keep_pass(commit, seconds, elapsed):
    record = dict(schema_version=1, kind='preflight', commit=commit, passed=True,
                  finished=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), seconds=seconds,
                  elapsed_seconds=elapsed)
    RECORDS.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=RECORDS, suffix='.tmp', delete=False) as partial:
        partial.write(json.dumps(record, indent=2) + '\n')
    os.replace(partial.name, record_path(commit))


def copies_folder():
    return Path(tempfile.gettempdir()).resolve()/('maps-preflight-' + hashlib.sha256(str(ROOT).encode()).hexdigest()[:12])


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        pass
    return True


def remove_stale(folder):
    """Copies are named for their owner; a SIGKILL leaves one behind. This process has made none that is still there."""
    for path in folder.glob('*-*'):
        pid = path.name.split('-')[0]
        if pid.isdigit() and (int(pid) == os.getpid() or not alive(int(pid))):
            shutil.rmtree(path, ignore_errors=True)


def hosted_commands(copy, logs):
    """{stage: argv} as the copy's scripts/dev/ci.py writes them. They are a local of main(), so they are read, not
    imported."""
    tree = ast.parse((copy/'scripts/dev/ci.py').read_text())
    sequence = next(node.value for node in ast.walk(tree) if isinstance(node, ast.Assign)
                    and getattr(node.targets[0], 'id', None) == 'sequence')
    values = {key.value: value for key, value in zip(sequence.keys, sequence.values) if isinstance(key, ast.Constant)}
    return {stage: eval(compile(ast.Expression(values[stage]), 'ci.py', 'eval'),
                        {'__builtins__': {}, 'str': str, 'run': logs}) for stage in HOSTED}


def prepare(copy, logs):
    """({check: (argv, environment)}, {check that cannot start: error_kind})."""
    env = {k: v for k, v in os.environ.items() if k != 'PYTHONPATH' and not k.startswith('MAPS_')}
    # The clean copy has no .tools, so a check that runs Go gets this checkout's pinned one, as the hosted runner installs it.
    env['PATH'] = os.pathsep.join([str(ROOT/'.tools/go'/f"{ci.VERSIONS['go']}-darwin-arm64"/'go/bin'), env.get('PATH', os.defpath)])
    env.update(GOTOOLCHAIN='local', GOTELEMETRY='off', MAPS_DEPLOY_TARGET=str(logs/'no-deploy-target.json'),
               MAPS_HTTP_EVIDENCE=str(logs/'http-observations.jsonl'))
    commands, unstarted = {}, {}
    try:
        commands = {stage: (argv, env) for stage, argv in hosted_commands(copy, logs).items()}
    except (OSError, SyntaxError, ValueError, KeyError, NameError, AttributeError, StopIteration):
        unstarted = dict.fromkeys(HOSTED, 'command_unreadable')
    try:
        remote.load_target()
        commands[SCAN] = ([sys.executable, str(Path(__file__).resolve()), '--scan', str(copy)],
                          dict(env, MAPS_DEPLOY_TARGET=str(remote.target_path().resolve())))
    except remote.RemoteError as failure:
        unstarted[SCAN] = failure.kind
    except (OSError, ValueError, TypeError, KeyError):
        unstarted[SCAN] = 'target_invalid'
    return commands, unstarted


def run_checks(copy, logs, run_id, stopped):
    """Run every check side by side, each in its own process group; {check: (seconds, error_kind)}."""
    commands, unstarted = prepare(copy, logs)
    results, running = {}, {}

    def done(name, started, kind):
        results[name] = (round(time.monotonic()-started, 1), kind)
        kept = str(logs/f'{name}.log') if kind and name not in unstarted else None
        remote.log('preflight', name, run_id, started, kind, kept)

    for name, kind in unstarted.items():
        done(name, time.monotonic(), kind)
    try:
        for name, (argv, env) in commands.items():
            descriptor = os.open(logs/f'{name}.log', os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(descriptor, 'wb') as sink:
                try:
                    running[name] = (subprocess.Popen(argv, cwd=copy, env=env, stdin=subprocess.DEVNULL, stdout=sink,
                                                      stderr=subprocess.STDOUT, start_new_session=True), time.monotonic())
                except OSError:
                    done(name, time.monotonic(), 'check_unstartable')
        while running and not stopped:
            for name, (process, started) in list(running.items()):
                if process.poll() is None:
                    if time.monotonic()-started < CHECK_LIMIT:
                        continue
                    kind = 'check_timeout'
                else:
                    kind = 'check_failed' if process.returncode else None
                clean_group.end_group(process)
                del running[name]
                done(name, started, kind)
            time.sleep(0.05)
    finally:
        for process, _ in running.values():  # all at once, then each is waited for
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass
        for process, _ in running.values():
            clean_group.end_group(process)
    return results


def shown(path):
    return path.relative_to(ROOT) if path.is_relative_to(ROOT) else path


def check(commit, run_id, stopped):
    started = time.monotonic()
    folder = copies_folder()
    folder.mkdir(exist_ok=True)
    remove_stale(folder)
    logs = RECORDS/'logs'/f"{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}-{run_id}"
    logs.mkdir(parents=True, mode=0o700)
    copy = Path(tempfile.mkdtemp(prefix=f'{os.getpid()}-', dir=folder))
    try:
        clean_group.clone(ROOT, commit, copy/'tree')
        results = {} if stopped else run_checks(copy/'tree', logs, run_id, stopped)
    except (clean_group.Refused, OSError):
        remote.log('preflight', 'copy', run_id, started, 'copy_failed')
        print('preflight failed: no clean copy of the commit (copy_failed)', file=sys.stderr)
        return False
    finally:
        clean_group.remove_tree(copy)
    if stopped:
        return False
    failed = [name for name in CHECKS if results[name][1]]
    for name in failed:
        outcomes = ci.safe_unittest_outcomes(logs/f'{name}-outcomes.json')
        tests = ' '.join(test for test, outcome in outcomes.items() if outcome not in ('ok', 'skipped', 'expected_failure'))
        log = logs/f'{name}.log'
        print(f'preflight failed: {name} ({results[name][1]})' + (f' {tests}' if tests else '')
              + (f'; log: {shown(log)}' if log.exists() else ''), file=sys.stderr, flush=True)
    if failed:
        return False
    keep_pass(commit, {name: results[name][0] for name in CHECKS}, round(time.monotonic()-started, 1))
    shutil.rmtree(logs)
    times = ', '.join(f'{name} {results[name][0]} s' for name in CHECKS)
    print(f'preflight passed {commit} in {time.monotonic()-started:.1f} s: {times}', file=sys.stderr, flush=True)
    return True


def package_difference(commit):
    """Why the @labouffe/ui in this checkout is not the one that the commit's own pin names, else None."""
    def git(*argv):
        return subprocess.run(['git', *argv], cwd=ROOT, capture_output=True, text=True)
    if git('cat-file', '-e', commit + '^{commit}').returncode:
        return None  # no such commit: the copy says so by name
    shown_pin = git('show', f'{commit}:apps/web/labouffe-ui.pin.json')
    try:
        pin = labouffe_ui.valid(json.loads(shown_pin.stdout))
        return labouffe_ui.difference(pin, ROOT/'apps/web/.labouffe-ui', ROOT/'apps/web/node_modules/@labouffe/ui')
    except (labouffe_ui.Refusal, ValueError, KeyError, AttributeError, TypeError):
        return 'pin_unreadable'


def preflight(commit):
    """True when `commit` (a full sha) passes every check, now or in an earlier record. A SIGINT, SIGTERM or SIGHUP stops
    the checks and removes the copy, then reaches whatever handled it before, such as ship.py's receipt."""
    run_id, started = secrets.token_hex(8), time.monotonic()
    # Never from the record: the package is an ignored file, so it can be old while the commit has passed (24 Dec 2026).
    if kind := package_difference(commit):
        remote.log('preflight', 'interface-package', run_id, started, kind)
        print(f'preflight failed: the @labouffe/ui in {ROOT} is not the one that {commit[:12]} pins ({kind}). With that '
              'commit checked out there, run: python3 scripts/dev/labouffe_ui.py build && npm --prefix apps/web ci',
              file=sys.stderr, flush=True)
        return False
    if passed_before(commit):
        remote.log('preflight', 'reuse', run_id, started)
        print(f'preflight passed {commit} earlier: {shown(record_path(commit))}', file=sys.stderr, flush=True)
        return True
    stopped = []
    # Catching them also resets them to the default in the checks, even when this run was started with one ignored.
    previous = {s: signal.signal(s, lambda number, _: stopped.append(number)) for s in SIGNALS}
    try:
        return check(commit, run_id, stopped)
    finally:
        for number, handler in previous.items():
            signal.signal(number, handler)
        if stopped:
            signal.raise_signal(stopped[0])
            raise SystemExit(128 + stopped[0])


def scan(copy):
    """validate_plan.py's structure and address scan over the copy's files. File names only, never what matched."""
    copy = Path(copy).resolve()
    host = remote.load_target()['host']
    validate_plan.ROOT, validate_plan.PLAN = copy, copy/validate_plan.PLAN.relative_to(validate_plan.ROOT)
    failures = validate_plan.structure() + validate_plan.secrets_scan({'host': host})
    for failure in failures:
        print('FAIL', failure.replace(host, '<target>'))
    return 1 if failures else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--commit', default='origin/main')
    parser.add_argument('--scan', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.scan:
        return scan(args.scan)
    done = subprocess.run(['git', 'rev-parse', '--verify', f'{args.commit}^{{commit}}'], cwd=ROOT, capture_output=True,
                          text=True)
    if done.returncode:
        print(f'preflight: no commit {args.commit}', file=sys.stderr)
        return 2
    return 0 if preflight(done.stdout.strip()) else 1


if __name__ == '__main__':
    sys.exit(main())

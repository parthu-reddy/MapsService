#!/usr/bin/env python3
"""Run ship.py, or only the hosted checks, while the repository is public: private Actions runs are refused for billing.

    python3 scripts/deploy/ship_public.py --user-confirmed   # each window needs the user's own yes, in the moment
    python3 scripts/deploy/ship_public.py --user-confirmed --checks 2   # foundation-checks twice on main; ships nothing

Before the repository is made public, origin/main must pass the local preflight (preflight.py); ship.py then reuses its
record. The window closes at the first of these:
- once ship.py has fetched the pins, when the publish run's `cleanup` job has finished its checkout (or it, or the run, has
  ended): GitHub lets a running job finish in a private repository and refuses a job that starts later, and `cleanup` is
  the last job of that run. Three minutes without an answer from GitHub close it too;
- ship.py's output ends (success or any failure) or the command is interrupted;
- WINDOW (CHECKS_WINDOW for the checks).
A detached watchdog closes it if this process is killed. Exit 3 means it could not be confirmed private.
A shipping window leaves `<utc>-window.json` beside the ship receipts: when it was read back public and private, and
what closed it.
"""
import argparse
import json
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import preflight
import ship

ROOT = Path(__file__).resolve().parents[2]
WINDOW = 40*60
CHECKS_WINDOW = 20*60
CHECKS = 'foundation.yml'
TRIES = 5
SETTLE = 3*60
CLEANUP_POLL = 5
CLEANUP_PATIENCE = 3*60


def gh(*argv):
    return subprocess.run(['gh', *argv], cwd=ROOT, capture_output=True, text=True, timeout=60)


def visibility(call=gh):
    return call('repo', 'view', '--json', 'visibility', '--jq', '.visibility').stdout.strip()


def change(target, call=gh, sleep=time.sleep, times=None):
    """Set the visibility and read it back; True only when GitHub reports `target`. `times` keeps, per target, when
    GitHub first reported it."""
    for attempt in range(TRIES):
        try:
            call('repo', 'edit', '--visibility', target, '--accept-visibility-change-consequences')
            if visibility(call) == target.upper():
                at = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
                if times is not None:
                    times.setdefault(target, at)
                print(json.dumps({'operation': 'ship_public', 'stage': target, 'attempt': attempt+1, 'at': at}), flush=True)
                return True
        except (OSError, subprocess.SubprocessError):
            pass
        sleep(5)
    return False


def reachable(wait=SETTLE, pause=5, run=subprocess.run, sleep=time.sleep, clock=time.monotonic):
    """True once git can read the repository. GitHub answers "Your repository is disabled" for a while after a
    visibility change, and ship.py's first fetch then fails and wastes the window (20 December 2026)."""
    end = clock()+wait
    while True:
        try:
            if run(['git', 'ls-remote', '--exit-code', 'origin', 'refs/heads/main'], cwd=ROOT, capture_output=True,
                   timeout=30).returncode == 0:
                return True
        except (OSError, subprocess.SubprocessError):
            pass
        if clock() >= end:
            return False
        sleep(pause)


def ship_record(line):
    """The JSON record of a line ship.py logged, else {}."""
    try:
        record = json.loads(line)
    except ValueError:
        return {}
    return record if isinstance(record, dict) and record.get('operation') == 'ship' else {}


def cleanup_under_way(seen):
    """True once nothing more of the run needs a public repository: `cleanup` has checked out, or it or the run ended."""
    if seen['status'] == 'completed':
        return True
    return any(job['name'] == 'cleanup' and (job['status'] == 'completed' or any(
        step['name'].startswith('Run actions/checkout') and step['conclusion'] == 'success' for step in job['steps']))
        for job in seen['jobs'])


def await_cleanup(run_id, done, call=gh, clock=time.monotonic):
    """Poll the publish run until the window may close (True), or until `done` is set by another closer (False)."""
    answered = clock()
    while not done.is_set():
        try:
            if cleanup_under_way(json.loads(call('run', 'view', str(run_id), '--json', 'status,conclusion,jobs').stdout)):
                return True
            answered = clock()
        except Exception as failure:  # whatever it is, an unreadable run must not hold the repository public
            if clock()-answered >= CLEANUP_PATIENCE:
                print(json.dumps({'operation': 'ship_public', 'stage': 'cleanup_unobservable', 'github_run_id': run_id,
                                  'error_kind': type(failure).__name__}), flush=True)
                return True
        done.wait(CLEANUP_POLL)
    return False


def supervise(lines, close, window=WINDOW, watch=await_cleanup, why=None):
    """Echo ship.py's output and call `close` once: when `watch` says the publish run no longer needs the window, at the
    deadline, or when the output stops. `watch` runs beside the echo, so it holds up neither the output nor the others.
    `why` receives which of these closed it."""
    lock, closed, done = threading.Lock(), [], threading.Event()

    def once(reason):
        with lock:
            if not closed:
                if why is not None:
                    why.append(reason)
                closed.append(close())
                done.set()

    def after_cleanup(run_id):
        if watch(run_id, done):
            once('cleanup')
    timer = threading.Timer(window, once, ('deadline',))
    timer.daemon = True
    timer.start()
    run_id, ended = None, 'output_end'
    try:
        for line in lines:
            print(line, end='', flush=True)
            record = ship_record(line)
            if record.get('stage') == 'publish_run':
                run_id = record.get('github_run_id')
            elif record.get('stage') == 'fetch_pins' and record.get('error_kind') is None:
                if run_id is None:  # no run to watch: private is the safe side
                    once('cleanup')
                else:
                    threading.Thread(target=after_cleanup, args=(run_id,), daemon=True).start()
    except BaseException:
        ended = 'interrupted'
        raise
    finally:
        done.set()
        timer.cancel()
        once(ended)
    return closed[0]


def keep_window(times, closed_by, private):
    """The window receipt. `private`: GitHub's last answer confirmed it. A failure to write changes nothing else."""
    try:
        closed = times.get('private') if private else None
        ship.keep_receipt(ship.utc(), 'window', dict(schema_version=1, kind='window', opened=times['public'], closed=closed,
                                                    closed_by=closed_by, confirmed_private=closed is not None))
    except Exception as failure:
        print(f'window receipt not written: {type(failure).__name__}', file=sys.stderr, flush=True)


def run_checks(count, start=ship.run, listed=ship.runs, sleep=time.sleep, clock=time.monotonic):
    """Start `count` foundation-checks runs for the tip of origin/main, side by side, and wait for all of them. True when
    every one succeeded. A failed run does not end the wait: the others still say what they found."""
    sha = start(['git', 'ls-remote', '--exit-code', 'origin', 'refs/heads/main']).split()[0]
    old = {r['databaseId'] for r in listed(CHECKS, sha)}
    for _ in range(count):
        start(['gh', 'workflow', 'run', CHECKS, '--ref', 'main'])
    end = clock()+CHECKS_WINDOW
    while clock() < end:
        sleep(10)
        try:
            new = [r for r in listed(CHECKS, sha) if r['databaseId'] not in old]
        except ship.Failed:
            continue
        if len(new) >= count and all(r['status'] == 'completed' for r in new):
            for r in new:
                print(json.dumps({'operation': 'ship_public', 'stage': 'checks', 'commit': sha, 'run_id': r['databaseId'],
                                  'conclusion': r['conclusion']}), flush=True)
            return len(new) == count and all(r['conclusion'] == 'success' for r in new)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--user-confirmed', action='store_true', help='the user said yes to this one public window')
    parser.add_argument('--watchdog', type=int, help=argparse.SUPPRESS)
    parser.add_argument('--checks', type=int, choices=(1, 2), help='run foundation-checks this often instead of shipping')
    parser.add_argument('--run-checks', type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.run_checks:
        return 0 if run_checks(args.run_checks) else 1
    if args.watchdog is not None:
        time.sleep(args.watchdog)
        return 0 if change('private') else 3
    if not args.user_confirmed:
        parser.error('ask the user first; a public window shows the whole repository and its history')
    if visibility() != 'PRIVATE':
        raise SystemExit('expected a private repository; nothing changed')
    ship.run(['git', 'fetch', '-q', 'origin'])
    if not preflight.preflight(ship.full_sha('origin/main')):
        print('preflight failed: the repository was not made public', file=sys.stderr, flush=True)
        return 1

    window = CHECKS_WINDOW if args.checks else WINDOW
    command = [__file__, '--run-checks', str(args.checks)] if args.checks else ['scripts/deploy/ship.py']

    def stop(*_):
        raise SystemExit(130)
    for name in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(name, stop)
    watchdog = subprocess.Popen([sys.executable, __file__, '--watchdog', str(window+300)], cwd=ROOT,
                                start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    private, code = False, 1
    times, why = {}, []
    try:
        opened = time.monotonic()
        if change('public', times=times) and reachable():
            child = subprocess.Popen([sys.executable, *command], cwd=ROOT, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True)
            private = supervise(child.stdout, lambda: change('private', times=times), window-(time.monotonic()-opened),
                                why=why)
            code = child.wait()
    except BaseException:
        why.append('interrupted')  # counts only when nothing had closed the window before
        raise
    finally:
        private = private or change('private', times=times)
        if private:
            watchdog.terminate()
        else:
            print('NOT CONFIRMED PRIVATE: the watchdog will retry; check the repository now', file=sys.stderr, flush=True)
        if not args.checks and 'public' in times:
            keep_window(times, why[0] if why else 'output_end', private)
    return code if private else 3


if __name__ == '__main__':
    sys.exit(main())

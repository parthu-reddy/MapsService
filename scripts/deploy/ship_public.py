#!/usr/bin/env python3
"""Run ship.py, or only the hosted checks, while the repository is public: private Actions runs are refused for billing.

    python3 scripts/deploy/ship_public.py --user-confirmed   # each window needs the user's own yes, in the moment
    python3 scripts/deploy/ship_public.py --user-confirmed --checks 2   # foundation-checks twice on main; ships nothing

Before the repository is made public, origin/main must pass the local preflight (preflight.py); ship.py then reuses its
record. The repository is private again as soon as publish-images ends, when the command stops for any reason, or at WINDOW
(CHECKS_WINDOW for the checks) at the latest. A detached watchdog closes it if this process is killed. Exit 3 means it could not be confirmed private.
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


def gh(*argv):
    return subprocess.run(['gh', *argv], cwd=ROOT, capture_output=True, text=True, timeout=60)


def visibility(call=gh):
    return call('repo', 'view', '--json', 'visibility', '--jq', '.visibility').stdout.strip()


def change(target, call=gh, sleep=time.sleep):
    """Set the visibility and read it back; True only when GitHub reports `target`."""
    for attempt in range(TRIES):
        try:
            call('repo', 'edit', '--visibility', target, '--accept-visibility-change-consequences')
            if visibility(call) == target.upper():
                print(json.dumps({'operation': 'ship_public', 'stage': target, 'attempt': attempt+1,
                                  'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}), flush=True)
                return True
        except (OSError, subprocess.SubprocessError):
            pass
        sleep(5)
    return False


def publish_ended(line):
    """ship.py logs the `publish` stage once, when publish-images has succeeded or failed."""
    try:
        record = json.loads(line)
    except ValueError:
        return False
    return isinstance(record, dict) and record.get('operation') == 'ship' and record.get('stage') == 'publish'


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


def supervise(lines, close, window=WINDOW):
    """Echo ship.py's output and call `close` once: when publishing ends, at the deadline, or when the output stops."""
    lock, closed = threading.Lock(), []

    def once():
        with lock:
            if not closed:
                closed.append(close())
    timer = threading.Timer(window, once)
    timer.daemon = True
    timer.start()
    try:
        for line in lines:
            print(line, end='', flush=True)
            if publish_ended(line):
                once()
    finally:
        timer.cancel()
        once()
    return closed[0]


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
    try:
        opened = time.monotonic()
        if change('public') and reachable():
            child = subprocess.Popen([sys.executable, *command], cwd=ROOT, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True)
            private = supervise(child.stdout, lambda: change('private'), window-(time.monotonic()-opened))
            code = child.wait()
    finally:
        private = private or change('private')
        if private:
            watchdog.terminate()
        else:
            print('NOT CONFIRMED PRIVATE: the watchdog will retry; check the repository now', file=sys.stderr, flush=True)
    return code if private else 3


if __name__ == '__main__':
    sys.exit(main())

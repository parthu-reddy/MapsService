#!/usr/bin/env python3
"""Run ship.py while the repository is public, because private Actions runs are refused for billing.

    python3 scripts/deploy/ship_public.py --user-confirmed   # each window needs the user's own yes, in the moment

The repository is private again as soon as publish-images ends, when ship.py stops for any reason, or at WINDOW at the
latest. A detached watchdog closes it if this process is killed. Exit 3 means it could not be confirmed private.
"""
import argparse
import json
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WINDOW = 40*60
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


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('--user-confirmed', action='store_true', help='the user said yes to this one public window')
    parser.add_argument('--watchdog', type=int, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.watchdog is not None:
        time.sleep(args.watchdog)
        return 0 if change('private') else 3
    if not args.user_confirmed:
        parser.error('ask the user first; a public window shows the whole repository and its history')
    if visibility() != 'PRIVATE':
        raise SystemExit('expected a private repository; nothing changed')

    def stop(*_):
        raise SystemExit(130)
    for name in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(name, stop)
    watchdog = subprocess.Popen([sys.executable, __file__, '--watchdog', str(WINDOW+300)], cwd=ROOT,
                                start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    private, code = False, 1
    try:
        opened = time.monotonic()
        if change('public') and reachable():
            ship = subprocess.Popen([sys.executable, 'scripts/deploy/ship.py'], cwd=ROOT, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True)
            private = supervise(ship.stdout, lambda: change('private'), WINDOW-(time.monotonic()-opened))
            code = ship.wait()
    finally:
        private = private or change('private')
        if private:
            watchdog.terminate()
        else:
            print('NOT CONFIRMED PRIVATE: the watchdog will retry; check the repository now', file=sys.stderr, flush=True)
    return code if private else 3


if __name__ == '__main__':
    sys.exit(main())

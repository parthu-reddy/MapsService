#!/usr/bin/env python3
"""Run "The runs still to do" (HANDOVER.md) one at a time through the browser lock.

  python3 execution/maps-priority/ux-out-of-date/run_queue.py RUN [RUN ...]

It starts a run only with 35% memory free and a load under 10, ends its own run under 15%, and stops at the first failure.
The log, .tools/ux-queue/queue.txt, survives a restart. It names each run's evidence and how long the Mac slept meanwhile:
a failure in a run that slept says nothing about the page.
"""
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MAIN = Path(subprocess.check_output(['git', 'rev-parse', '--path-format=absolute', '--git-common-dir'], cwd=ROOT, text=True).strip()).parent
LOG = ROOT/'.tools/ux-queue'
ARCHIVE = ['--archive-report', 'evidence/P06/archive-runs/20261223T185245.086361Z/build-a/report.json']
PROBE = ['python3', 'scripts/implementation/probe_metadata_browser.py']
FLOWS = [*PROBE, '--workflows', '--project']
MEASURED = ['--grep', 'cold warm viewports|long session|private saved path|repeated saved route']
RUNS = {
    '1': [*FLOWS, 'chromium-desktop', *ARCHIVE], '1b': [*FLOWS, 'chromium-desktop', *MEASURED, *ARCHIVE],
    '2': [*FLOWS, 'chromium-desktop', '--base', '/maps-service/', *MEASURED, *ARCHIVE],
    '3a': [*FLOWS, 'firefox-desktop', *ARCHIVE], '3b': [*FLOWS, 'webkit-desktop', *ARCHIVE],
    '3c': [*FLOWS, 'chromium-android-emulated', *ARCHIVE], '3d': [*FLOWS, 'webkit-ios-emulated', *ARCHIVE],
    '4': [*PROBE, '--compatibility', *ARCHIVE],
    '4b': [*PROBE, '--compatibility', '--grep', 'high DPR viewport|dropped and stalled', *ARCHIVE],
    '5': ['python3', 'scripts/searchui/probe.py', '--grep', 'same-name state|PIN and coordinate|reverse and category'],
    '6': ['python3', 'scripts/mapassets/probe.py', *ARCHIVE],
    '7': [*PROBE, '--project', 'chromium-desktop', '--grep', 'arbitrary metadata round trips', *ARCHIVE],
    '8': ['python3', 'scripts/arearevisions/probe.py'], '9': ['python3', 'scripts/implementation/probe_ingestion.py'],
    '10': ['python3', 'scripts/mapexperience/probe.py', '--base', '/', '--grep', 'superseded resource'],
    '11': ['python3', 'scripts/postalexplorer/probe.py', '--base', '/', '--grep', 'canonical selection survives'],
    '12': ['python3', 'scripts/areasaved/probe.py', '--base', '/', '--grep', 'save reload and canonical', *ARCHIVE],
}


def free():
    return int(re.search(r'(\d+)%', subprocess.check_output(['memory_pressure', '-Q'], text=True)).group(1))


def say(text):
    line = time.strftime('%H:%M:%S ') + text
    print(line, flush=True)
    with (LOG/'queue.txt').open('a') as log:
        log.write(line + '\n')


def main(names):
    LOG.mkdir(parents=True, exist_ok=True)
    unknown = [n for n in names if n not in RUNS]
    if unknown or not names:
        raise SystemExit(f'unknown runs: {unknown}; choose from {json.dumps(list(RUNS))}')
    env = {**os.environ, 'MAPS_E2E_ANGLE': 'metal', 'MAPS_E2E_MAX_FAILURES': '0'}
    for name in names:
        asked = time.time()
        while free() < 35 or os.getloadavg()[0] >= 10:
            if time.time() - asked > 1800:
                say(f'{name} not started: free {free()}%, load {os.getloadavg()[0]:.1f}')
                return 3
            time.sleep(10)
        say(f'{name} start, free {free()}%, load {os.getloadavg()[0]:.1f}')
        wall, awake, low, path = time.time(), time.monotonic(), 100, LOG/f'run-{name}.log'
        with path.open('w') as log:
            run = subprocess.Popen(['/usr/bin/lockf', '-k', str(MAIN/'.tools/browser-run.lock'), *RUNS[name]], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=env)
            while run.poll() is None:
                time.sleep(5)
                now = free()
                low = min(low, now)
                if now < 15:
                    say(f'{name} STOPPED FOR MEMORY at {now}%')
                    for child in subprocess.run(['pgrep', '-P', str(run.pid)], capture_output=True, text=True).stdout.split():
                        os.kill(int(child), signal.SIGTERM)
                    run.wait()
                    return 4
        found, took = re.findall(r'evidence/P\d+/[\w-]+/[\w.]+Z', path.read_text()), time.time() - wall
        say(f'{name} exit {run.returncode} after {took:.0f} s, lowest free {low}%, asleep {max(0, took-(time.monotonic()-awake)):.0f} s, {found[-1:]}')
        if run.returncode:
            say('queue stopped')
            return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))

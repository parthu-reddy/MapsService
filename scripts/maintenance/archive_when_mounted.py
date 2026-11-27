#!/usr/bin/env python3
"""Archive cold evidence to the registered drive whenever it is mounted; queue it while it is not.

One command for the external-archive step of every idle boundary
(docs/development/EVIDENCE-ARCHIVE.md). It reuses the tested tools and adds no
archive rules of its own:

1. If /Volumes/Parthu is not the registered, writable archive volume, nothing
   moves. The cold data stays on the SSD where it is, and the queue
   (.tools/maintenance/archive-when-mounted/state.json) records that an archive
   run is owed, with the first and latest deferral and the cause. Exit 0.
2. If it is, and a run is owed (a queued deferral, no pass in the last 24 hours,
   or --force), it runs scripts/maintenance/archive_plan.py against this
   workspace, then `evidence_archive.py move` with the plan's own SHA-256. A plan
   with no files is not moved. A planner probe failure (Docker, git or lsof
   unavailable) keeps the run queued; it is retried on the next trigger.
3. Each executed run writes evidence/maintenance/archive-when-mounted/<run>/report.json
   beside the commands' stdout and stderr. The queue is cleared only when the
   mover reports `passed` (or the plan is empty).

`install` writes and loads a LaunchAgent that runs this script at login, on
every volume mount (StartOnMount) and hourly, so a disconnected drive is caught
up by script when it returns. `status` prints the agent and the queue.

Clone retirement and cleanup.py stay reviewed steps: they need per-item choices.
"""
import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
from owned_process import install_cancellation, run as owned_run  # noqa: E402

LABEL = 'com.mapsservice.archive-when-mounted'
VOLUME = '/Volumes/Parthu'
VOLUME_UUID = '721A2766-2199-3234-8998-980CDEA21479'  # registered 3 November 2026
CONSUMERS = ['/Users/parthureddy/Documents/MapsDependenciesClones.nosync']
RUN_EVERY_SECONDS = 24 * 3600
PLAN_TIMEOUT = 1800
MOVE_TIMEOUT = 6 * 3600


def utc_stamp():
    return dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')


def volume_state(volume=VOLUME, uuid=VOLUME_UUID):
    """None when the registered archive volume is mounted and writable, else the cause."""
    if not os.path.ismount(volume):
        return 'volume_not_mounted'
    try:
        proc = subprocess.run(['diskutil', 'info', '-plist', volume], capture_output=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return 'volume_probe_failed'
    if proc.returncode != 0:
        return 'volume_probe_failed'
    try:
        info = plistlib.loads(proc.stdout)
    except Exception:  # noqa: BLE001 - any unreadable probe output is one cause
        return 'volume_probe_failed'
    if info.get('VolumeUUID') != uuid or info.get('MountPoint') != volume:
        return 'volume_not_registered'
    if not info.get('Writable'):
        return 'volume_read_only'
    return None


def last_json(text):
    """The last top-level JSON object a tool printed (they print progress lines first)."""
    decoder = json.JSONDecoder()
    found = None
    for i, ch in enumerate(text):
        if ch != '{' or (i and text[i - 1] not in '\n'):
            continue
        try:
            found, _ = decoder.raw_decode(text[i:])
        except ValueError:
            continue
    return found


class Runner:
    """Executes the archive tools; replaced in tests."""

    def __init__(self, root, out):
        self.root, self.out = root, out

    def __call__(self, name, argv, timeout):
        result = owned_run(argv, cwd=self.root, timeout=timeout, grace=30)
        (self.out / (name + '.stdout')).write_text(result.stdout)
        (self.out / (name + '.stderr')).write_text(result.stderr)
        return result.returncode, result.stdout


def load_state(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def save_state(path, state):
    path.parent.mkdir(parents=True, exist_ok=True)
    scratch = path.with_suffix('.next')
    scratch.write_text(json.dumps(state, indent=2) + '\n')
    os.replace(scratch, path)


def log(event, **fields):
    print(json.dumps({'operation': 'archive_when_mounted', 'stage': event, **fields}), flush=True)


def defer(state, cause, now):
    pending = state.get('pending') or {'first_deferred_at_utc': now, 'deferrals': 0}
    pending.update(last_deferred_at_utc=now, last_cause=cause, deferrals=pending['deferrals'] + 1)
    state['pending'] = pending
    return state


def owed(state, now_epoch, force):
    if force or state.get('pending'):
        return True
    return now_epoch - state.get('last_passed_epoch', 0) >= RUN_EVERY_SECONDS


def archive_once(root, state_path, *, force=False, volume=volume_state, runner_for=Runner, now_epoch=None):
    """One trigger: defer, skip, or plan and move. Returns the result dict."""
    started = time.monotonic()
    now_epoch = time.time() if now_epoch is None else now_epoch
    stamp = utc_stamp()
    state = load_state(state_path)
    cause = volume()
    if cause:
        save_state(state_path, defer(state, cause, stamp))
        return {'status': 'deferred', 'cause': cause, 'pending': state['pending']}
    if not owed(state, now_epoch, force):
        return {'status': 'not_due', 'last_passed_at_utc': state.get('last_passed_at_utc')}
    out = root / 'evidence/maintenance/archive-when-mounted' / stamp
    out.mkdir(parents=True)
    run = runner_for(root, out)
    report = {'run_id': stamp, 'pending_before': state.get('pending'), 'commands': []}

    def step(name, argv, timeout):
        at = time.monotonic()
        code, stdout = run(name, argv, timeout)
        report['commands'].append({'stage': name, 'argv': argv, 'exit_code': code,
                                   'elapsed_seconds': round(time.monotonic() - at, 3)})
        return code, last_json(stdout)

    consumers = [a for c in CONSUMERS for a in ('--consumer', c)]
    code, planned = step('plan', [sys.executable, str(root / 'scripts/maintenance/archive_plan.py'),
                                  '--root', str(root), *consumers], PLAN_TIMEOUT)
    if code != 0 or not planned or 'plan' not in planned:
        report.update(status='deferred', cause='planner_failed',
                      planner_error=(planned or {}).get('error', 'no_result'))
    else:
        plan_path = Path(planned['plan'])
        report.update(plan=str(plan_path), plan_sha256=planned['plan_sha256'],
                      planned_files=planned['files'], planned_bytes=planned['logical_bytes'])
        if hashlib.sha256(plan_path.read_bytes()).hexdigest() != planned['plan_sha256']:
            report.update(status='failed', cause='plan_digest_mismatch')
        elif planned['files'] == 0:
            report.update(status='passed', files_moved=0)
        else:
            code, moved = step('move', [sys.executable, str(root / 'scripts/maintenance/evidence_archive.py'), 'move',
                                        '--plan', str(plan_path), '--plan-sha256', planned['plan_sha256']], MOVE_TIMEOUT)
            if code == 0 and moved and moved.get('status') == 'passed':
                report.update(status='passed', files_moved=moved['files_moved'],
                              moved_bytes=moved['logical_bytes'], transfer_receipt=moved['receipt'])
            else:
                report.update(status='failed', cause='mover_failed')
    if report['status'] == 'passed':
        state.pop('pending', None)
        state.update(last_passed_at_utc=stamp, last_passed_epoch=now_epoch,
                     last_report=str((out / 'report.json').relative_to(root)))
    else:
        defer(state, report['cause'], stamp)
    report.update(elapsed_seconds=round(time.monotonic() - started, 3), ssd_free_bytes=shutil.disk_usage(root).free)
    (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    save_state(state_path, state)
    return {'status': report['status'], 'cause': report.get('cause'), 'report': str((out / 'report.json').relative_to(root))}


def stable_python():
    """A python3 path that survives interpreter upgrades (not a versioned Cellar binary)."""
    for candidate in ('/opt/homebrew/bin/python3', '/usr/local/bin/python3', shutil.which('python3')):
        if candidate and os.access(candidate, os.X_OK):
            return candidate
    return sys.executable


def agent_plist(root, runtime, python=None):
    python = python or stable_python()
    path = os.pathsep.join(dict.fromkeys([
        str(Path(shutil.which('docker') or '/usr/local/bin/docker').parent),
        str(Path(shutil.which('git') or '/usr/bin/git').parent),
        str(Path(python).parent), '/usr/bin', '/bin', '/usr/sbin', '/sbin']))
    return {
        'Label': LABEL,
        'ProgramArguments': [python, str(root / 'scripts/maintenance/archive_when_mounted.py'), 'run'],
        'WorkingDirectory': str(root),
        'RunAtLoad': True,
        'StartOnMount': True,
        'StartInterval': 3600,
        'ProcessType': 'Background',
        'LowPriorityIO': True,
        'EnvironmentVariables': {'PATH': path},
        'StandardOutPath': str(runtime / 'launchd.stdout'),
        'StandardErrorPath': str(runtime / 'launchd.stderr'),
    }


def install(root, runtime, destination):
    domain = 'gui/' + str(os.getuid())
    if destination.exists():
        existing = plistlib.loads(destination.read_bytes())
        if destination.is_symlink() or existing.get('Label') != LABEL:
            raise SystemExit('refusing to replace a launch agent this script did not write: ' + str(destination))
        subprocess.run(['launchctl', 'bootout', domain, str(destination)], capture_output=True, timeout=30)
    destination.parent.mkdir(exist_ok=True)
    destination.write_bytes(plistlib.dumps(agent_plist(root, runtime)))
    destination.chmod(0o600)
    subprocess.run(['launchctl', 'bootstrap', domain, str(destination)], check=True, capture_output=True, timeout=30)
    return {'status': 'installed', 'launch_agent': str(destination), 'label': LABEL}


def main(argv=None, root=ROOT):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('action', nargs='?', default='run', choices=['run', 'install', 'status'])
    ap.add_argument('--force', action='store_true', help='run even when no run is owed')
    args = ap.parse_args(argv)
    runtime = root / '.tools/maintenance/archive-when-mounted'
    runtime.mkdir(parents=True, exist_ok=True)
    state_path = runtime / 'state.json'
    destination = Path.home() / 'Library/LaunchAgents' / (LABEL + '.plist')
    if args.action == 'install':
        print(json.dumps(install(root, runtime, destination), indent=2))
        return 0
    if args.action == 'status':
        probe = subprocess.run(['launchctl', 'print', f'gui/{os.getuid()}/{LABEL}'], capture_output=True, timeout=10)
        print(json.dumps({'agent_loaded': probe.returncode == 0, 'volume_cause': volume_state(),
                          'state': load_state(state_path)}, indent=2))
        return 0
    install_cancellation()
    with (runtime / 'run.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            log('skipped', status='already_running')
            return 0
        started = time.monotonic()
        try:
            result = archive_once(root, state_path, force=args.force)
        except RuntimeError as exc:
            if not str(exc).startswith('Owned fixture cancelled by signal'):
                raise
            # Cancelled (logout, launchctl bootout): the queue is unchanged and the next trigger runs again.
            log('cancelled', status='cancelled', cause='signal', elapsed_seconds=round(time.monotonic() - started, 3))
            return 1
    log('finished', **result, elapsed_seconds=round(time.monotonic() - started, 3))
    return 1 if result['status'] == 'failed' else 0


if __name__ == '__main__':
    sys.exit(main())

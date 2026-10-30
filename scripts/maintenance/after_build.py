#!/usr/bin/env python3
"""Retire superseded successful fixture binaries at a safe build-completion boundary."""
from pathlib import Path
import datetime as dt
import fcntl
import hashlib
import json
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/dev'))
from owned_process import run, install_cancellation


def trailing_receipt(raw):
    decoder = json.JSONDecoder()
    for i, char in enumerate(raw):
        if char == '{':
            try:
                value, end = decoder.raw_decode(raw[i:])
                if isinstance(value, dict) and not raw[i+end:].strip():
                    return value
            except json.JSONDecodeError:
                continue
    raise ValueError('RECEIPT_UNAVAILABLE')


def main():
    install_cancellation()
    started = time.monotonic()
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT/'evidence/maintenance/build-completion'/rid
    out.mkdir(parents=True)
    report = dict(status='running', operation='completed_build_retirement', run_id=rid,
                  commands=[], receipts=[], free_bytes_before=shutil.disk_usage(ROOT).free,
                  scope='Only superseded, exact-successor-certified disposable executables. No graph, source, failed output, evidence, toolchain, active or current proof deletion.')
    lock = None
    def step(stage, flags):
        argv = [sys.executable, str(ROOT/'scripts/maintenance/retire_builds.py'), '--after-build', *flags]
        before = time.monotonic()
        result = run(argv, cwd=ROOT, timeout=180, grace=10)
        (out/(stage+'.stdout')).write_text(result.stdout)
        (out/(stage+'.stderr')).write_text(result.stderr)
        report['commands'].append(dict(stage=stage, argv=argv, exit_code=result.returncode,
                                       elapsed_seconds=time.monotonic()-before))
        value = trailing_receipt(result.stdout)
        path = Path(value.get('evidence', ''))
        if path.is_absolute() or '..' in path.parts or len(path.parts) != 5 or path.parts[:3] != ('evidence', 'maintenance', 'build-retirement'):
            raise ValueError('UNSAFE_RECEIPT')
        path = ROOT/path
        if path.is_symlink() or path.resolve() != path:
            raise ValueError('UNSAFE_RECEIPT')
        data = json.loads(path.read_text())
        report['receipts'].append(dict(path=str(path.relative_to(ROOT)), sha256=hashlib.sha256(path.read_bytes()).hexdigest(), status=data['status']))
        if data['status'] == 'deferred':
            return path, data
        if result.returncode or data['status'] != 'passed':
            raise ValueError('RETIREMENT_REFUSED')
        return path, data
    try:
        (ROOT/'.tools').mkdir(exist_ok=True)
        lock = (ROOT/'.tools/maintenance-build-completion.lock').open('a')
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path, audit = step('audit', [])
        if audit['status'] == 'deferred':
            report['status'] = 'deferred'
        elif not audit['items']:
            report['status'] = 'not_needed'
        else:
            _, applied = step('apply', ['--apply', '--approved-report', str(path)])
            report['status'] = 'deferred' if applied['status'] == 'deferred' else 'passed'
            report['deleted_files'] = len(applied['deleted'])
            report['deleted_logical_bytes'] = applied['deleted_logical_bytes']
    except BlockingIOError:
        report['status'] = 'deferred'
    except BaseException as error:
        report['status'] = 'failed'
        report['cause'] = str(error) if isinstance(error, ValueError) and str(error) in {'RECEIPT_UNAVAILABLE','UNSAFE_RECEIPT','RETIREMENT_REFUSED'} else type(error).__name__
    finally:
        if lock:
            lock.close()
        report.update(elapsed_seconds=time.monotonic()-started, finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), free_bytes_after=shutil.disk_usage(ROOT).free)
        report['inputs_sha256'] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__), ROOT/'scripts/maintenance/retire_builds.py', ROOT/'scripts/maintenance/cleanup.py', ROOT/'scripts/maintenance/reclaim_builds.py', ROOT/'scripts/dev/owned_process.py']}
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(dict(status=report['status'], evidence=str((out/'report.json').relative_to(ROOT)), deleted_files=report.get('deleted_files',0))))
    return report['status'] == 'failed'


if __name__ == '__main__':
    raise SystemExit(main())

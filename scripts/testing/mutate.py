#!/usr/bin/env python3
"""Prove guards red from a JSON mutation spec: mutate, run, restore, check the kill.

The spec is a JSON list. Each entry has:
  name      unique mutation name
  file      repository-relative (or absolute) file to mutate
  old, new  exact snippet and its replacement; `old` must occur exactly once
  command   argv run from `cwd` (default the repository root)
  expect    text the failing output must contain, normally the target test's
            name, so a kill counts only when it lands on the intended
            assertion (COMMON-PITFALLS CP-066)

Each distinct command first runs unmutated and must pass; otherwise nothing is
mutated. For every selected entry it then writes the mutation, runs the command, restores the
original bytes (also on Ctrl-C, SIGTERM and SIGHUP) and checks the restored SHA-256. The
outcome is `killed` (non-zero exit and `expect` present), `killed_elsewhere`
(non-zero exit without `expect`) or `survived`. It writes each output to
<out>/<name>.log and the results to <out>/mutations.json, and exits 1 unless
every entry was killed.

Before a file is mutated, its original bytes are journalled under .tools/mutate/pending
(MAPS_MUTATE_JOURNAL overrides). One run at a time holds a lock in that directory for its whole
duration, and a second run exits without touching anything (CP-113); the kernel releases the lock
however the holder dies, so a journal found under the lock is a dead run's. A run killed outright (SIGKILL, a host crash) leaves the
mutation in place; the next run restores every journalled file first and reports it. On
3 Dec 2026 a run killed by a tool timeout left scripts/deploy/stack.py mutated, and a later
suite run tested the mutant.

  python3 scripts/testing/mutate.py SPEC --out DIR [NAME ...]
"""
import argparse
import contextlib
import fcntl
import hashlib
import base64
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# A mutant of the same size written in the same second as the file it replaces looks unchanged to Python's bytecode cache,
# so the old code runs and the mutant survives (P14-T020, 20 Dec 2026). Commands here never write that cache.
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
JOURNAL = Path(os.environ.get('MAPS_MUTATE_JOURNAL', ROOT / '.tools/mutate/pending'))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def failure_lines(output, limit=8):
    keep = []
    for line in output.splitlines():
        s = line.strip()
        if s.startswith(('FAIL:', 'ERROR:', '--- FAIL', 'AssertionError', 'Traceback')) or '_test.go:' in s:
            if s not in keep:
                keep.append(s)
    return keep[:limit]


@contextlib.contextmanager
def exclusive(journal=None):
    """Hold the journal's lock for a whole run; exit without touching anything if another run holds it."""
    journal = Path(journal or JOURNAL)
    journal.mkdir(parents=True, exist_ok=True)
    with open(journal / 'lock', 'a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            lock.seek(0)
            raise SystemExit(f'mutate: another run (pid {lock.read().strip() or "unknown"}) is active in this '
                             f'checkout; wait for it to finish or stop it (lock {journal / "lock"})')
        lock.truncate(0)
        lock.write(str(os.getpid()))
        lock.flush()
        yield


def recover(journal=None):
    """Restore every file a killed run left mutated; returns the restored paths. Call under exclusive()."""
    journal = Path(journal or JOURNAL)
    restored = []
    for record_path in sorted(journal.glob('*.json')) if journal.is_dir() else []:
        record = json.loads(record_path.read_text())
        original = base64.b64decode(record['original'])
        if sha(original) != record['sha256']:
            raise SystemExit(f'{record_path}: journal is corrupt; restore {record["path"]} by hand')
        Path(record['path']).write_bytes(original)
        record_path.unlink()
        restored.append(record['path'])
    return restored


def stop_on_signal(signum, frame):
    # SIGTERM and SIGHUP end Python without unwinding; as SystemExit, run_one's finally restores the file and
    # subprocess.run kills the running command.
    raise SystemExit(128 + signum)


def run_one(entry, out, root=ROOT, timeout=1200, journal=None):
    path = Path(entry['file'])
    path = path if path.is_absolute() else root / path
    original = path.read_bytes()
    text = original.decode()
    if text.count(entry['old']) != 1:
        raise SystemExit(f"{entry['name']}: snippet not found exactly once in {entry['file']}")
    started = time.monotonic()
    journal = Path(journal or JOURNAL)
    journal.mkdir(parents=True, exist_ok=True)
    record_path = journal / (sha(str(path.resolve()).encode()) + '.json')
    record_path.write_text(json.dumps({'path': str(path.resolve()), 'sha256': sha(original),
                                       'original': base64.b64encode(original).decode()}))
    try:
        path.write_text(text.replace(entry['old'], entry['new']))
        proc = subprocess.run(entry['command'], cwd=entry.get('cwd', root), env=ENV, capture_output=True, text=True, timeout=timeout)
    finally:
        path.write_bytes(original)
        if sha(path.read_bytes()) == sha(original):
            record_path.unlink(missing_ok=True)
    if sha(path.read_bytes()) != sha(original):
        raise SystemExit(f"{entry['name']}: restore failed")
    output = proc.stdout + proc.stderr
    log = out / (entry['name'] + '.log')
    log.write_text(output)
    if proc.returncode == 0:
        outcome = 'survived'
    else:
        outcome = 'killed' if entry['expect'] in output else 'killed_elsewhere'
    return {'mutation': entry['name'], 'file': entry['file'], 'exit_code': proc.returncode, 'outcome': outcome,
            'expect': entry['expect'], 'first_failures': failure_lines(output), 'log': str(log),
            'restored_sha256': sha(original), 'elapsed_seconds': round(time.monotonic() - started, 3)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('spec', type=Path)
    ap.add_argument('names', nargs='*')
    ap.add_argument('--out', type=Path, required=True)
    args = ap.parse_args(argv)
    with exclusive():
        return run(args)


def run(args):
    restored = recover()
    if restored:
        print(json.dumps({'operation': 'mutate', 'stage': 'recover', 'restored': restored}, indent=2))
    spec = json.loads(args.spec.read_text())
    names = [e['name'] for e in spec]
    if len(set(names)) != len(names):
        raise SystemExit('duplicate mutation names in spec')
    unknown = set(args.names) - set(names)
    if unknown:
        raise SystemExit('unknown mutations: ' + ', '.join(sorted(unknown)))
    args.out.mkdir(parents=True, exist_ok=True)
    selected = [e for e in spec if not args.names or e['name'] in args.names]
    baseline = []
    for command, cwd in dict.fromkeys((tuple(e['command']), e.get('cwd', str(ROOT))) for e in selected):
        proc = subprocess.run(list(command), cwd=cwd, env=ENV, capture_output=True, text=True, timeout=1200)
        baseline.append({'command': list(command), 'cwd': cwd, 'exit_code': proc.returncode})
        if proc.returncode != 0:
            # A suite that already fails would count every mutant as killed.
            (args.out / 'baseline.log').write_text(proc.stdout + proc.stderr)
            print(json.dumps({'operation': 'mutate', 'stage': 'baseline', 'error': 'suite_fails_unmutated',
                              'command': list(command), 'log': str(args.out / 'baseline.log')}, indent=2))
            return 1
    results = [run_one(e, args.out) for e in selected]
    report = {'operation': 'mutate', 'spec': str(args.spec), 'spec_sha256': sha(args.spec.read_bytes()),
              'baseline': baseline, 'results': results}
    (args.out / 'mutations.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({'operation': 'mutate', 'killed': sum(r['outcome'] == 'killed' for r in results),
                      'not_killed': [r['mutation'] for r in results if r['outcome'] != 'killed'],
                      'report': str(args.out / 'mutations.json')}, indent=2))
    return 0 if all(r['outcome'] == 'killed' for r in results) else 1


if __name__ == '__main__':
    for signum in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, stop_on_signal)
    sys.exit(main())

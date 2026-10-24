#!/usr/bin/env python3
"""Scoped shared Go regressions for native road catalogue changes."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
from owned_process import run, install_cancellation


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P10/native-road-shared' / stamp
    out.mkdir(parents=True)
    files = [Path(__file__), ROOT/'scripts/dev/owned_process.py', ROOT/'go.mod', ROOT/'go.sum']
    files += [p for folder in ['cmd', 'internal'] for p in (ROOT/folder).rglob('*') if p.suffix in {'.go', '.sql'}]
    inputs = {str(p.relative_to(ROOT)): sha(p) for p in files}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOMAXPROCS='2',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'), GOFLAGS='-mod=readonly')
    go = str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go')
    commands, errors = [], []
    install_cancellation()
    started = dt.datetime.now(dt.timezone.utc)
    for name, argv in [
        ('integration-compile', [go, 'test', '-tags', 'integration', '-run', '^$', './...']),
        ('vet', [go, 'vet', './...']),
        ('race', [go, 'test', '-race', '-count=1', '-timeout=90s', '-json', './...']),
    ]:
        at = dt.datetime.now(dt.timezone.utc)
        try:
            result = run(argv, cwd=ROOT, env=env, timeout=120)
            stdout, stderr, code = result.stdout, result.stderr, result.returncode
        except subprocess.TimeoutExpired as exc:
            stdout = exc.stdout or ''
            if isinstance(stdout, bytes): stdout = stdout.decode(errors='replace')
            stderr, code = 'bounded shared regression timeout', 124
        (out/(name+'.stdout')).write_text(stdout)
        (out/(name+'.stderr')).write_text(stderr)
        commands.append(dict(name=name, argv=argv, exit_code=code,
                             elapsed_seconds=(dt.datetime.now(dt.timezone.utc)-at).total_seconds()))
        if code: errors.append(name+' failed; original attempt retained')
    passed = []
    for line in (out/'race.stdout').read_text().splitlines():
        try: row = json.loads(line)
        except ValueError: continue
        if row.get('Action') == 'pass' and row.get('Test') and '/' not in row['Test']:
            passed.append(row['Package']+'/'+row['Test'])
    if any(sha(ROOT/n) != h for n, h in inputs.items()): errors.append('Input drift')
    report = dict(status='failed' if errors else 'passed', commands=commands, errors=errors,
                  inputs_sha256=inputs, race_methods_passed=passed,
                  started_at_utc=started.isoformat(), finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  artifacts_sha256={p.name:sha(p) for p in out.iterdir()},
                  scope='Scoped shared Go race/vet/integration compilation. No browser/full CI/lifecycle/source/product acceptance.',
                  production_ready=False)
    (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(dict(status=report['status'], evidence=str((out/'report.json').relative_to(ROOT)),
                          race_methods=len(passed), errors=errors), indent=2))
    return bool(errors)


if __name__ == '__main__': sys.exit(main())

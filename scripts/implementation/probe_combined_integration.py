#!/usr/bin/env python3
"""Run the combined integration selection with one shared regression gate."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
from owned_process import install_cancellation, run


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def main():
    go = str(ROOT / '.tools/go/go1.27.3-darwin-arm64/go/bin/go')
    jobs = {
        'focused': ([go, 'test', '-race', '-count=1', '-timeout=75s', './internal/releasestartup', './internal/releasegraph', './internal/routing', './internal/catalogue', './internal/graphupgrade', './internal/enginejobs'], 110),
        'catalogue': (['python3','scripts/catalogue/probe.py','--engine-plan'], 300),
        'rebinding': (['python3', 'scripts/graphupgrade/probe.py','--native-graphs'], 450),
        'analysis': (['python3', 'scripts/analyses/probe.py'], 500),
        'composition-root': (['python3', 'scripts/releasecomposition/probe.py', '--startup', '--analyses'], 600),
        'composition-subpath': (['python3', 'scripts/releasecomposition/probe.py', '--startup', '--analyses', '--base', '/maps-service/'], 600),
        'lifecycle': (['make', 'lifecycle-test'], 600),
        'packaging': (['python3', 'scripts/implementation/probe_repository_hygiene.py'], 300),
        'contracts': (['make', 'contracts-test', 'contracts-check', 'doctor'], 180),
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage', choices=list(jobs), action='append')
    args = parser.parse_args()
    selected = args.stage or ['catalogue', 'rebinding', 'analysis', 'composition-root', 'composition-subpath', 'lifecycle', 'packaging', 'contracts']
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P13/combined-integration-runs' / stamp
    out.mkdir(parents=True)
    files = [ROOT / x for x in ['go.mod', 'go.sum', 'Makefile', 'AGENTS.md', 'config/data-source-selection.json', 'docs/development/COMBINED-INTEGRATION-2026-10-26.md']]
    for folder in ['internal', 'cmd', 'scripts', 'apps/web/src']:
        files += [p for p in (ROOT / folder).rglob('*') if p.is_file() and p.suffix in {'.go', '.sql', '.py', '.sh', '.ts', '.tsx', '.css'}]
    inputs = {str(p.relative_to(ROOT)): sha(p) for p in files}
    originals = {n: sha(ROOT / n) for n in ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md']}
    report = dict(status='running', run_id=stamp, started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  scope='Combined bounded engineering; no automatic source admission, national capacity, original scenario, identity/private, operator/device or production acceptance.',
                  production_ready=False, inputs_sha256=inputs, original_documents_sha256=originals,
                  selection=selected, commands=[], errors=[])
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly',
               GOPATH=str(ROOT / '.tools/go-path'), GOCACHE=str(ROOT / '.tools/go-cache'), GOMAXPROCS='2')

    def write():
        report['artifacts_sha256'] = {p.name: sha(p) for p in out.iterdir() if p.is_file() and p.name != 'report.json'}
        (out / 'report.json').write_text(json.dumps(report, indent=2) + '\n')

    install_cancellation()
    write()
    for name in selected:
        argv, timeout = jobs[name]
        start = time.monotonic()
        try:
            result = run(argv, cwd=ROOT, env=env, timeout=timeout, grace=45)
            stdout, stderr, code = result.stdout, result.stderr, result.returncode
        except subprocess.TimeoutExpired:
            stdout, stderr, code = '', 'bounded command timeout', 124
        (out / (name + '.stdout')).write_text(stdout)
        (out / (name + '.stderr')).write_text(stderr)
        report['commands'].append(dict(stage=name, argv=argv, exit_code=code, elapsed_seconds=round(time.monotonic()-start, 3)))
        if code:
            report['errors'].append(name + ' failed; first attempt retained')
        write()
        print(json.dumps(dict(stage=name, exit_code=code, elapsed_seconds=report['commands'][-1]['elapsed_seconds'], evidence=str(out.relative_to(ROOT)))), flush=True)
        if code:
            break
    if any(not (ROOT / n).is_file() or sha(ROOT / n) != h for n, h in inputs.items()):
        report['errors'].append('source drift during selected run')
    if any(sha(ROOT / n) != h for n, h in originals.items()):
        report['errors'].append('original source document drift')
    report.update(status='failed' if report['errors'] else 'passed', finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    write()
    print(json.dumps(dict(status=report['status'], evidence=str((out / 'report.json').relative_to(ROOT)), errors=report['errors'])), flush=True)
    return bool(report['errors'])


if __name__ == '__main__':
    raise SystemExit(main())

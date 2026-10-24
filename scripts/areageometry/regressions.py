#!/usr/bin/env python3
"""Compose accepted foreign source with current area-only changes for regression."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import traceback

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT/'evidence/P08/frozen-regressions/20261020T235639.682716Z/_source'
OWNED = ['internal/areas', 'scripts/areageometry', 'tests/fixtures/areas', 'docs/development/AREA-GEOMETRY.md']


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P08/geometry-regressions'/stamp
    source = run/'_source'
    run.mkdir(parents=True)
    report = dict(status='in_progress', started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), commands=[], reports={}, errors=[], baseline=str(BASELINE.relative_to(ROOT)), authority='Accepted P08-W01 canonical manifest plus its selective regression continuation; original failed baseline lifecycle inventory is not counted as passing.', scope='Current P08-W02 area source over preserved accepted predecessor source. Foreign search/UI remains at its frozen baseline; no current whole-workspace or browser claim. No root package installation or other chat edits.')
    skip = {'.git', '.tools', '.aws', '.codex', '.agents', '.env', 'evidence', 'data', 'node_modules', 'dist', 'build', '__pycache__', '.DS_Store'}

    def ignore(folder, names):
        return [n for n in names if n in skip or n.startswith('.env.') or (Path(folder).name == 'HumanResponsibility' and n == 'resources') or (Path(folder).name == 'config' and n == 'local')]

    try:
        if not BASELINE.is_dir():
            raise ValueError('Accepted predecessor source is missing')
        proof = ROOT/'evidence/P08/P08-W01/manifest.json'
        continuation = ROOT/'evidence/P08/regression-continuation/20261021T002011.071947Z/report.json'
        report['predecessor_proofs_sha256'] = {str(p.relative_to(ROOT)): sha(p) for p in [proof, continuation]}
        if json.loads(proof.read_text())['status'] != 'passed' or json.loads(continuation.read_text())['status'] != 'passed':
            raise ValueError('Predecessor evidence is not accepted')
        shutil.copytree(BASELINE, source, ignore=ignore)
        for p in list(source.rglob('*.go.snapshot')):
            p.rename(p.with_name(p.name.removesuffix('.snapshot')))
        # Shared prerequisites must match the actual workspace; foreign UI and
        # discovery code intentionally retain their separately scoped baseline.
        prereqs = [p for folder in ['internal/platform/database', 'internal/access'] for p in (ROOT/folder).rglob('*') if p.suffix in {'.go', '.sql'}]
        prereqs += [ROOT/'go.mod', ROOT/'go.sum', ROOT/'config/contracts/limits.v1.json', ROOT/'config/contracts/metadata.v1.json']
        if any(not (source/p.relative_to(ROOT)).is_file() or sha(p) != sha(source/p.relative_to(ROOT)) for p in prereqs):
            raise ValueError('Shared area prerequisites differ from accepted baseline')
        for rel in OWNED:
            src, dst = ROOT/rel, source/rel
            if src.is_dir():
                if dst.exists(): shutil.rmtree(dst)
                shutil.copytree(src, dst, ignore=ignore)
            else:
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
        (source/'.tools').mkdir()
        for name in ['go', 'go-cache', 'go-path', 'topology-oracle']:
            if (ROOT/'.tools'/name).is_dir():
                (source/'.tools'/name).symlink_to(ROOT/'.tools'/name, target_is_directory=True)
        for rel in ['apps/web/node_modules', 'tools/api-types/node_modules', 'tests/e2e/node_modules', 'experiments/P02/node_modules']:
            if (BASELINE/rel).is_dir():
                shutil.copytree(BASELINE/rel, source/rel, symlinks=True)
        subprocess.run(['git', 'init', '--quiet'], cwd=source, check=True, capture_output=True)
        frozen = {str(p.relative_to(source)): sha(p) for p in source.rglob('*') if p.is_file() and not p.is_symlink() and not any(n in p.relative_to(source).parts for n in ['.git', '.tools', 'node_modules'])}
        report['frozen_source_sha256'] = frozen
        owned_before = {str(p.relative_to(ROOT)): sha(p) for rel in OWNED for p in ([ROOT/rel] if (ROOT/rel).is_file() else (ROOT/rel).rglob('*')) if p.is_file() and '__pycache__' not in p.parts}
        report['owned_inputs_sha256'] = owned_before
        steps = [('ci', ['python3', 'scripts/dev/ci.py']), ('contracts', ['make', 'contracts-test']), ('lifecycle', ['python3', 'scripts/implementation/probe_lifecycle.py']), ('hygiene', ['python3', 'scripts/implementation/probe_repository_hygiene.py'])]
        for name, argv in steps:
            start = dt.datetime.now(dt.timezone.utc).isoformat()
            p = subprocess.run(argv, cwd=source, capture_output=True, text=True, timeout=600)
            (run/(name+'.stdout')).write_text(p.stdout)
            (run/(name+'.stderr')).write_text(p.stderr)
            report['commands'].append(dict(name=name, argv=argv, cwd=str(source), exit_code=p.returncode, started_at_utc=start, finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
            if p.returncode:
                raise ValueError(name+' failed; original output retained')
            if name != 'contracts':
                value = json.loads(p.stdout[p.stdout.find('{'):])
                rel = value['evidence']
                path = source/(rel if rel.endswith('/report.json') else rel+'/report.json')
                report['reports'][name] = str(path.relative_to(ROOT))
            print(json.dumps(dict(completed=name)), flush=True)
        report['current_owned_inputs_match'] = all((ROOT/n).is_file() and sha(ROOT/n) == h for n,h in owned_before.items())
        if not report['current_owned_inputs_match']:
            raise ValueError('Owned source changed during frozen regression')
        report['status'] = 'passed'
    except Exception as exc:
        report['status'] = 'failed'
        report['errors'].append(str(exc))
        (run/'failure.txt').write_text(traceback.format_exc())
    finally:
        # Keep original bytes while avoiding recursive discovery by future Go
        # commands at the workspace root, even after a failed regression.
        if source.is_dir():
            for p in source.rglob('*.go'):
                if not p.is_symlink() and 'node_modules' not in p.parts:
                    p.rename(p.with_name(p.name+'.snapshot'))
        report['source_relocation'] = 'Every retained source *.go is stored as *.go.snapshot after commands; original invocation paths and frozen hashes are retained.'
        report['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        report['inputs_sha256'] = {str(Path(__file__).relative_to(ROOT)): sha(Path(__file__))}
        report['artifacts_sha256'] = {p.name: sha(p) for p in run.iterdir() if p.is_file()}
        (run/'report.json').write_text(json.dumps(report, indent=2)+'\n')
        print(json.dumps(dict(status=report['status'], evidence=str((run/'report.json').relative_to(ROOT)), errors=report['errors']), indent=2), flush=True)
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())

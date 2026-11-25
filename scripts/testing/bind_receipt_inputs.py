#!/usr/bin/env python3
"""Bind changed receipt inputs to their exact recorded bytes from git.

An acceptance receipt pins each input file by path and SHA-256. A later source
change to a pinned path makes review_maps_core.audit_manifest report a digest
mismatch, even though the run itself is unchanged. This tool keeps the receipt
truthful without re-running it. For each named input it:

1. reads that path at a git revision and refuses unless the bytes hash to the
   digest the receipt recorded;
2. writes those bytes beside the receipt as inputs/<path>.snapshot;
3. repoints the receipt's input key at that snapshot, keeping the digest;
4. appends a limitation that names the path, the reason, the snapshot and the
   revision;
5. keeps the previous manifest bytes as manifest.<stamp>.previous.json.

The rebound manifest must then pass audit_manifest. Plans passed with --plan
have their supporting_reports digests refreshed for the rebound manifests.
Status, scope, command, timing and every other input stay as they were. Nothing
is re-executed or promoted.
"""
import argparse
import datetime as dt
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/implementation'))
from review_maps_core import Files, audit_manifest  # noqa: E402


class BindError(Exception):
    pass


def git_bytes(root, revision, path):
    proc = subprocess.run(['git', 'show', f'{revision}:{path}'], cwd=root, capture_output=True)
    if proc.returncode != 0:
        raise BindError(f'{path} is not present at {revision}')
    return proc.stdout


def bind(root, receipt, paths, revision, reason, stamp):
    """Rebind the named changed inputs of one receipt; return what changed."""
    manifest_path = root / receipt
    original = manifest_path.read_bytes()
    manifest = json.loads(original)
    inputs = manifest['inputs_sha256']
    current = Files(root)
    rebound = []
    for path in paths:
        if path not in inputs:
            continue
        recorded = inputs[path]
        if (root / path).is_file() and current.sha(path) == recorded:
            continue
        data = git_bytes(root, revision, path)
        if hashlib.sha256(data).hexdigest() != recorded:
            raise BindError(f'{path} at {revision} does not match the digest {receipt} recorded')
        snapshot = manifest_path.parent / 'inputs' / (path + '.snapshot')
        if snapshot.exists() and snapshot.read_bytes() != data:
            raise BindError(f'{snapshot} already holds different bytes')
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(data)
        rebound.append((path, str(snapshot.relative_to(root))))
    if not rebound:
        return None
    renamed = dict(rebound)
    manifest['inputs_sha256'] = {renamed.get(k, k): v for k, v in inputs.items()}
    for path, snapshot in rebound:
        manifest['limitations'].append(
            f'Input {path} changed after this run ({reason}). It is bound to its exact recorded bytes at {snapshot}, '
            f'retrieved from git {revision}. The run was not re-executed and its result is unchanged.')
    errors = audit_manifest(Files(root), manifest)
    if errors:
        raise BindError(f'{receipt} still fails audit after rebinding: ' + '; '.join(errors))
    previous = manifest_path.with_name(f'manifest.{stamp}.previous.json')
    if previous.exists():
        raise BindError(f'{previous} already exists')
    previous.write_bytes(original)
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    return {'receipt': receipt, 'previous': str(previous.relative_to(root)), 'rebound': rebound,
            'sha256': hashlib.sha256(manifest_path.read_bytes()).hexdigest()}


def refresh_plans(root, plans, changed):
    digests = {c['receipt']: c['sha256'] for c in changed}
    for plan_path in plans:
        plan = json.loads((root / plan_path).read_text())
        for target in plan.get('targets', []):
            for support in target.get('supporting_reports', []):
                if support['path'] in digests:
                    support['sha256'] = digests[support['path']]
        (root / plan_path).write_text(json.dumps(plan, indent=2, ensure_ascii=False) + '\n')


def main(argv=None, root=ROOT):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--receipt', action='append', required=True, help='receipt manifest path, relative to the repository')
    parser.add_argument('--path', action='append', required=True, help='changed input path to rebind')
    parser.add_argument('--revision', required=True, help='git revision that holds the recorded bytes')
    parser.add_argument('--reason', required=True, help='why the input changed after the run')
    parser.add_argument('--plan', action='append', default=[], help='plan whose supporting_reports digests to refresh')
    args = parser.parse_args(argv)
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    try:
        changed = [c for c in (bind(root, r, args.path, args.revision, args.reason, stamp) for r in args.receipt) if c]
        refresh_plans(root, args.plan, changed)
    except BindError as exc:
        print(json.dumps({'operation': 'bind_receipt_inputs', 'error': str(exc)}))
        return 1
    print(json.dumps({'operation': 'bind_receipt_inputs', 'revision': args.revision, 'changed': changed}, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())

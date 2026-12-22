#!/usr/bin/env python3
"""Bind changed receipt inputs to their exact recorded bytes, found in git history.

An acceptance receipt pins each input file by path and SHA-256. A later source
change to a pinned path makes review_maps_core.audit_manifest report a digest
mismatch, even though the run itself is unchanged. Receipts recorded across
several batches pin different paths at different revisions, so no single
revision holds every recorded input. This tool keeps each receipt truthful
without re-running it. For every input whose current bytes differ from the
recorded digest (or only the --path inputs, when given), it:

1. finds the recorded bytes:
   - in the path's full history on HEAD, merges included
     (`git log --raw --full-history -m HEAD -- <path>`): the newest commit whose
     blob hashes to the recorded SHA-256;
   - otherwise in one of this receipt's own artifacts with the same SHA-256 (a
     snapshot the run kept, such as a build-cache file it copied), re-hashed
     before use;
   and refuses the receipt when neither holds them: nothing is guessed;
2. writes those bytes beside the receipt as inputs/<path>.snapshot (for a receipt
   not named manifest.json, <stem>.inputs/<path>.snapshot, so receipts sharing a
   folder never share snapshots);
3. repoints the receipt's input key at that snapshot, keeping the digest;
4. appends a limitation that names the path, the reason, the snapshot and where
   the bytes came from;
5. keeps the previous receipt bytes as <stem>.<stamp>.previous.json.

An artifact that is a repository source or document file (outside evidence/,
execution/ and .tools/) is rebound the same way, from git history only. So is
another receipt's evidence/**/manifest.json, which this run read and did not
produce. A changed run output is never rebound: the audit then refuses the receipt.

The rebound manifest must then pass audit_manifest, or that receipt is refused
and every snapshot this run created for it is removed. Each receipt is decided
on its own; the exit status is 1 if any receipt was refused. Plans passed with
--plan have their supporting_reports digests refreshed for rebound manifests.
Status, scope, command, timing and every other entry stay as they were. Nothing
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


class History:
    """SHA-256 of every committed version of a path on HEAD, newest first."""

    def __init__(self, root):
        self.root = root
        self.versions = {}
        self.blobs = {}

    def git(self, *args, data=None):
        proc = subprocess.run(['git', *args], cwd=self.root, input=data, capture_output=True)
        if proc.returncode != 0:
            raise BindError('git ' + ' '.join(args[:2]) + ' failed')
        return proc.stdout

    def blob_sha256(self, blobs):
        wanted = [b for b in blobs if b not in self.blobs]
        if not wanted:
            return
        out = self.git('cat-file', '--batch', data=''.join(b + '\n' for b in wanted).encode())
        at = 0
        for blob in wanted:
            header_end = out.index(b'\n', at)
            name, kind, size = out[at:header_end].decode().split()
            if name != blob or kind != 'blob':
                raise BindError(f'git object {blob} is not a blob')
            start = header_end + 1
            self.blobs[blob] = hashlib.sha256(out[start:start + int(size)]).hexdigest()
            at = start + int(size) + 1

    def of(self, path):
        if path not in self.versions:
            # --full-history -m: a version first written by a merge (a conflict resolution)
            # or kept on a merged side branch is part of HEAD's history too; the default
            # simplification and merge-diff suppression would hide it.
            raw = self.git('log', '--format=commit %H', '--raw', '--no-abbrev', '--no-renames', '--full-history', '-m', 'HEAD', '--', path).decode()
            versions, commit = [], None
            for line in raw.splitlines():
                if line.startswith('commit '):
                    commit = line.split()[1]
                elif line.startswith(':') and commit:
                    meta, name = line.split('\t', 1)
                    blob = meta.split()[3]
                    if name == path and set(blob) != {'0'} and (commit, blob) not in versions:
                        versions.append((commit, blob))
            self.blob_sha256({blob for _, blob in versions})
            self.versions[path] = [(commit, blob, self.blobs[blob]) for commit, blob in versions]
        return self.versions[path]

    def find(self, path, digest):
        """The newest commit on HEAD whose path has the recorded digest, and its bytes."""
        for commit, blob, sha in self.of(path):
            if sha == digest:
                data = self.git('cat-file', 'blob', blob)
                if hashlib.sha256(data).hexdigest() != digest:
                    raise BindError(f'{path} at {commit} changed while reading')
                return commit, data
        raise BindError(f'no commit on HEAD holds {path} with the recorded digest')


# Paths a run produced or used as runtime state: never rebound from history.
RUN_OUTPUTS = ('evidence/', 'execution/', '.tools/')


def run_output(path, manifest_path, root):
    """Whether an artifact is this run's own output or runtime state. Another folder's receipt is neither."""
    other_receipt = path.startswith('evidence/') and path.endswith('/manifest.json') and manifest_path.parent not in (root / path).parents
    return path.startswith(RUN_OUTPUTS) and not other_receipt


def kept_artifact(root, manifest, path, digest):
    """An artifact of this receipt that holds the input's recorded bytes (a snapshot the run kept), or None."""
    for item in manifest['artifacts']:
        if item['sha256'] != digest or item['path'] == path:
            continue
        try:
            data = (root / item['path']).read_bytes()
        except OSError:
            continue  # archived or unreadable: the bytes are not here to copy
        if hashlib.sha256(data).hexdigest() == digest:
            return item['path'], data
    return None


def inputs_dir(manifest_path):
    """Snapshots sit beside the receipt; receipts that share a folder each get their own."""
    if manifest_path.name == 'manifest.json':
        return manifest_path.parent / 'inputs'
    return manifest_path.parent / (manifest_path.stem + '.inputs')


def bind(root, history, receipt, paths, reason, stamp):
    """Rebind one receipt's changed inputs; return what changed, or None."""
    manifest_path = root / receipt
    original = manifest_path.read_bytes()
    manifest = json.loads(original)
    inputs = manifest['inputs_sha256']
    current = Files(root)
    planned = []  # (kind, path, snapshot, origin, data)

    def changed(path, recorded):
        try:
            return current.sha(path) != recorded
        except (OSError, ValueError, TypeError):
            return True  # absent now: still recoverable

    def plan(kind, path, data, origin):
        snapshot = inputs_dir(manifest_path) / (path + '.snapshot')
        if snapshot.exists() and snapshot.read_bytes() != data:
            raise BindError(f'{snapshot.relative_to(root)} already holds different bytes')
        planned.append((kind, path, snapshot, origin, data))

    for path, recorded in inputs.items():
        if paths and path not in paths or not changed(path, recorded):
            continue
        try:
            commit, data = history.find(path, recorded)
            plan('input', path, data, f'git history at {commit} (the newest commit on HEAD whose {path} has the recorded SHA-256)')
        except BindError:
            kept = kept_artifact(root, manifest, path, recorded)
            if kept is None:
                raise
            artifact, data = kept
            plan('input', path, data, f'this receipt\'s own artifact {artifact}, which records the same SHA-256')
    for item in manifest['artifacts']:
        path, recorded = item['path'], item['sha256']
        if paths and path not in paths or not changed(path, recorded):
            continue
        if run_output(path, manifest_path, root):
            continue  # a changed run output is never rebound; the audit refuses the receipt
        commit, data = history.find(path, recorded)
        plan('artifact', path, data, f'git history at {commit} (the newest commit on HEAD whose {path} has the recorded SHA-256)')
    if not planned:
        errors = audit_manifest(current, manifest)
        if errors:
            raise BindError('fails audit and nothing can be rebound: ' + '; '.join(sorted(set(errors))[:6]))
        return None
    created, made = [], []
    try:
        for _, _, snapshot, _, data in planned:
            if not snapshot.exists():
                missing = [d for d in reversed(snapshot.parents) if d.is_relative_to(manifest_path.parent) and not d.exists()]
                for d in missing:
                    d.mkdir()
                made.extend(missing)
                snapshot.write_bytes(data)
                created.append(snapshot)
        renamed = {(kind, path): str(snapshot.relative_to(root)) for kind, path, snapshot, _, _ in planned}
        manifest['inputs_sha256'] = {renamed.get(('input', k), k): v for k, v in inputs.items()}
        manifest['artifacts'] = [dict(a, path=renamed.get(('artifact', a['path']), a['path'])) for a in manifest['artifacts']]
        for kind, path, snapshot, origin, _ in planned:
            manifest['limitations'].append(
                f'{kind.capitalize()} {path} changed after this run ({reason}). It is bound to its exact recorded bytes at '
                f'{snapshot.relative_to(root)}, found in {origin}. The run was not re-executed and its result is unchanged.')
        errors = audit_manifest(Files(root), manifest)
        if errors:
            raise BindError('still fails audit after rebinding: ' + '; '.join(sorted(set(errors))[:6]))
        previous = manifest_path.with_name(f'{manifest_path.stem}.{stamp}.previous.json')
        if previous.exists():
            raise BindError(f'{previous.relative_to(root)} already exists')
    except BindError:
        for snapshot in created:
            snapshot.unlink()
        for d in reversed(made):
            d.rmdir()
        raise
    previous.write_bytes(original)
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    return {'receipt': receipt, 'previous': str(previous.relative_to(root)),
            'rebound': [{'kind': k, 'path': p, 'snapshot': str(s.relative_to(root)), 'origin': o} for k, p, s, o, _ in planned],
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
    parser.add_argument('--path', action='append', default=[], help='only rebind this input (default: every mismatched input)')
    parser.add_argument('--reason', required=True, help='why the inputs changed after the run')
    parser.add_argument('--plan', action='append', default=[], help='plan whose supporting_reports digests to refresh')
    args = parser.parse_args(argv)
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    history = History(root)
    changed, refused, unchanged = [], [], []
    for receipt in dict.fromkeys(args.receipt):
        try:
            result = bind(root, history, receipt, set(args.path), args.reason, stamp)
        except (BindError, OSError, ValueError, KeyError) as exc:
            refused.append({'receipt': receipt, 'error': str(exc)})
            continue
        (changed if result else unchanged).append(result or receipt)
    refresh_plans(root, args.plan, changed)
    print(json.dumps({'operation': 'bind_receipt_inputs', 'changed': changed, 'unchanged': unchanged, 'refused': refused}, indent=2))
    return 1 if refused else 0


if __name__ == '__main__':
    sys.exit(main())

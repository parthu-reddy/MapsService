#!/usr/bin/env python3
"""Audit finished dependency clones and retire the ones that hold no unique work.

A clone is retirable only when every check passes:

- it is a standalone git repository (not a worktree, not a bare repository);
- `git status --porcelain` is empty (no changed or untracked files);
- there is no stash, no other worktree is linked to it, and no other
  repository borrows its objects through objects/info/alternates;
- after `git fetch --prune`, every local branch tip is contained in a
  remote-tracking branch, so all of its commits exist on the remote;
- no process holds a file or working directory inside it;
- nothing in its working tree changed within --min-idle-hours.

Gitignored local files are not on the remote. Every gitignored file outside the
reproducible directories in DISPOSABLE (.tools builds, caches, node_modules,
build outputs) is copied to the registered external archive
(`/Volumes/Parthu/MapsService-Archives/clones/<clone>/<stamp>/`); that includes
the clone's `evidence/` tree. Each copied file's SHA-256 is recorded in
manifest.json and re-read from the drive before anything is deleted.

Without --apply the tool only reports. --apply NAME retires only the named
clones, re-running every check first. Directories that are not git repositories
are always kept and listed for review.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
import time
from pathlib import Path

CLONES = Path('/Users/parthureddy/Documents/MapsDependenciesClones.nosync')
ARCHIVE = Path('/Volumes/Parthu/MapsService-Archives/clones')
VOLUME = '/Volumes/Parthu'
VOLUME_UUID = '721A2766-2199-3234-8998-980CDEA21479'


class RetireError(Exception):
    pass


def git(repo, *args, timeout=120):
    proc = subprocess.run(['git', '-C', str(repo), *args], capture_output=True, timeout=timeout)
    if proc.returncode != 0:
        raise RetireError(f'git_{args[0]}_failed')
    return proc.stdout.decode()


def size(path):
    total = 0
    for parent, dirs, files in os.walk(path):
        for name in files:
            try:
                s = os.lstat(os.path.join(parent, name))
            except FileNotFoundError:
                continue
            total += s.st_blocks * 512
    return total


def newest_mtime(path):
    newest = 0
    for parent, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d != '.git']
        for name in files:
            try:
                newest = max(newest, os.lstat(os.path.join(parent, name)).st_mtime)
            except FileNotFoundError:
                continue
    return newest


def held_paths(lsof='lsof'):
    proc = subprocess.run([lsof, '-n', '-P', '-F', 'n', '+c', '0'], capture_output=True, timeout=300)
    if proc.returncode not in (0, 1) or not proc.stdout:
        raise RetireError(f'probe_failed:lsof:exit_{proc.returncode}')
    return [line[1:] for line in proc.stdout.decode(errors='replace').splitlines() if line.startswith('n/')]


def borrowers(repo, siblings):
    """Repositories whose objects/info/alternates borrow this repository's objects."""
    objects = os.path.realpath(repo / '.git/objects')
    found = []
    for other in siblings:
        alternates = other / '.git/objects/info/alternates'
        if other == repo or not alternates.is_file():
            continue
        for line in alternates.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith('#'):
                target = line if os.path.isabs(line) else os.path.join(other / '.git/objects', line)
                if os.path.realpath(target) == objects:
                    found.append(other.name)
    return found


def check(repo, held, now, min_idle_hours, fetch=True, siblings=()):
    """Return (retirable, reasons)."""
    reasons = []
    dot = repo / '.git'
    if not dot.exists():
        return False, ['not_a_git_repository']
    if not dot.is_dir():
        return False, ['git_worktree']
    try:
        if git(repo, 'status', '--porcelain').strip():
            reasons.append('uncommitted_changes')
        if git(repo, 'stash', 'list').strip():
            reasons.append('stash_present')
        # Deleting a repository breaks every repository that borrows its objects.
        reasons.extend('alternates_source_for:' + name for name in borrowers(repo, siblings))
        # Deleting a repository breaks every worktree linked to it.
        if git(repo, 'worktree', 'list', '--porcelain').count('worktree ') > 1:
            reasons.append('has_linked_worktrees')
        if fetch:
            git(repo, 'fetch', '--prune', '--quiet', timeout=300)
        for line in git(repo, 'for-each-ref', '--format=%(refname:short) %(objectname)', 'refs/heads').splitlines():
            branch, sha = line.split(' ', 1)
            if not git(repo, 'branch', '-r', '--contains', sha).strip():
                reasons.append('unpushed:' + branch)
    except RetireError as exc:
        reasons.append(str(exc))
    prefix = str(repo) + '/'
    if any(p == str(repo) or p.startswith(prefix) for p in held):
        reasons.append('in_use_by_process')
    if now - newest_mtime(repo) < min_idle_hours * 3600:
        reasons.append('recently_modified')
    return not reasons, reasons


# Gitignored directories that are reproducible from the repository and its pinned
# tools. Every other gitignored file is unique to the clone and is archived.
DISPOSABLE = {'.tools', 'node_modules', 'target', 'build', 'dist', '.gradle', '.cache', '__pycache__',
              '.pytest_cache', '.mypy_cache', '.idea', '.vscode', 'coverage', 'test-results', 'playwright-report'}


def ignored_to_keep(repo):
    """Gitignored files outside reproducible directories; they exist only in this clone."""
    out = git(repo, 'ls-files', '-z', '--others', '--ignored', '--exclude-standard', '--directory')
    keep = []
    for entry in sorted(p for p in out.split('\0') if p):
        parts = Path(entry).parts
        if any(part in DISPOSABLE for part in parts) or entry.endswith('.DS_Store'):
            continue
        path = repo / entry
        if path.is_dir() and not path.is_symlink():
            for parent, dirs, files in os.walk(path):
                dirs[:] = [d for d in dirs if d not in DISPOSABLE]
                keep.extend(str((Path(parent) / f).relative_to(repo)) for f in files)
        else:
            keep.append(entry)
    return sorted(keep)


def digest(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def copy_evidence(repo, files, destination):
    """Copy files, fsync them, re-read them from the drive, then write manifest.json."""
    rows = []
    for rel in files:
        source = repo / rel
        if source.is_symlink() or not source.is_file():
            rows.append({'path': rel, 'kind': 'symlink' if source.is_symlink() else 'other',
                         'target': os.readlink(source) if source.is_symlink() else None})
            continue
        expected = digest(source)
        target = destination / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        with open(target, 'rb') as stream:
            os.fsync(stream.fileno())
        if digest(target) != expected:
            raise RetireError('copy_digest_mismatch:' + rel)
        rows.append({'path': rel, 'sha256': expected, 'bytes': source.stat().st_size})
    manifest = destination / 'manifest.json'
    manifest.write_text(json.dumps({'source': str(repo), 'head': git(repo, 'rev-parse', 'HEAD').strip(),
                                    'remotes': git(repo, 'remote', '-v').split('\n')[:2], 'files': rows}, indent=2) + '\n')
    with open(manifest, 'rb') as stream:
        os.fsync(stream.fileno())
    for row in rows:
        if 'sha256' in row and digest(destination / row['path']) != row['sha256']:
            raise RetireError('reverify_failed:' + row['path'])
    return rows


def volume_ok():
    proc = subprocess.run(['diskutil', 'info', '-plist', VOLUME], capture_output=True, timeout=20)
    if proc.returncode != 0:
        return False
    info = plistlib.loads(proc.stdout)
    return info.get('VolumeUUID') == VOLUME_UUID and info.get('MountPoint') == VOLUME and bool(info.get('Writable'))


def remove_tree(root):
    """Delete root, including Go's module cache, which `go` writes read-only.

    A refused unlink or rmdir makes the containing directory (and the entry
    itself) owner-writable and retries once; any other error still raises.
    """
    def writable(path):
        os.chmod(path, os.lstat(path).st_mode | 0o700, follow_symlinks=False)

    def onexc(func, path, exc):
        if not isinstance(exc, PermissionError):
            raise exc
        writable(os.path.dirname(path))
        if not os.path.islink(path) and os.path.isdir(path):
            writable(path)
            shutil.rmtree(path, onexc=onexc)
        else:
            func(path)

    shutil.rmtree(root, onexc=onexc)


def retire(repo, archive_root, stamp, held, now, min_idle_hours, fetch=True, siblings=()):
    ok, reasons = check(repo, held, now, min_idle_hours, fetch, siblings)
    if not ok:
        raise RetireError(f'{repo.name}: not retirable: {reasons}')
    files = ignored_to_keep(repo)
    destination = archive_root / repo.name / stamp
    destination.mkdir(parents=True, exist_ok=False)
    rows = copy_evidence(repo, files, destination)
    freed = size(repo)
    remove_tree(repo)
    return {'clone': repo.name, 'archived_files': sum('sha256' in r for r in rows),
            'archived_bytes': sum(r.get('bytes', 0) for r in rows), 'archive': str(destination), 'freed_bytes': freed}


def siblings(clones):
    return sorted(p for p in clones.iterdir() if p.is_dir() and not p.is_symlink())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--clones', type=Path, default=CLONES)
    ap.add_argument('--min-idle-hours', type=float, default=24)
    ap.add_argument('--apply', action='append', default=[], metavar='NAME', help='retire this clone (repeatable)')
    ap.add_argument('--receipt', type=Path, help='write the JSON report here as well')
    args = ap.parse_args(argv)
    started = time.monotonic()
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    now = time.time()
    report = {'operation': 'clone_retire', 'stamp': stamp, 'clones': []}

    def write(value):
        if args.receipt:
            args.receipt.parent.mkdir(parents=True, exist_ok=True)
            args.receipt.write_text(json.dumps(value, indent=2) + '\n')

    try:
        held = held_paths()
        if args.apply:
            if not volume_ok():
                raise RetireError('external_volume_unavailable')
            for name in args.apply:
                repo = args.clones / name
                if repo.parent != args.clones or not repo.is_dir():
                    raise RetireError('unknown_clone:' + name)
                # Re-read siblings each time: the previous retirement changed the set.
                report['clones'].append(retire(repo, ARCHIVE, stamp, held, now, args.min_idle_hours, siblings=siblings(args.clones)))
                write(report)
        else:
            for repo in siblings(args.clones):
                ok, reasons = check(repo, held, now, args.min_idle_hours, siblings=siblings(args.clones))
                row = {'clone': repo.name, 'retirable': ok, 'reasons': reasons, 'bytes': size(repo)}
                if ok:
                    row['ignored_files_to_archive'] = len(ignored_to_keep(repo))
                report['clones'].append(row)
            report['retirable_bytes'] = sum(r['bytes'] for r in report['clones'] if r['retirable'])
    except RetireError as exc:
        # Keep the clones already retired in the receipt, beside the first failure.
        report.update(error=str(exc), elapsed_seconds=round(time.monotonic() - started, 3))
        write(report)
        print(json.dumps(report, indent=2))
        return 1
    report['elapsed_seconds'] = round(time.monotonic() - started, 3)
    write(report)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())

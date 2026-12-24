#!/usr/bin/env python3
"""Fetch, build and verify the pinned @labouffe/ui package (the shared labouffe sign-in) for apps/web.

  python3 scripts/dev/labouffe_ui.py build                 # fetch the pinned FoodDeliveryAppUI commit, build, verify
  python3 scripts/dev/labouffe_ui.py build --source DIR    # use an existing checkout at the pinned commit (CI)
  python3 scripts/dev/labouffe_ui.py check                 # verify the build and the installed copy against the pin
  python3 scripts/dev/labouffe_ui.py pin --commit SHA      # re-pin: build that commit and record its version and digest

apps/web/package.json depends on "file:.labouffe-ui" and apps/web/.npmrc sets install-links=true, so
`npm --prefix apps/web ci` copies exactly this verified build into node_modules. Run `build` before that install.
The package source lives once, in FoodDeliveryAppUI packages/labouffe-ui; nothing here copies or edits it.
The package has no toolchain of its own: it builds with FoodDeliveryAppUI's root lockfile (one React, one
TypeScript, one Tailwind), so the build installs at the repository root and then runs the package's build script.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PIN = ROOT / 'apps/web/labouffe-ui.pin.json'
TARGET = ROOT / 'apps/web/.labouffe-ui'
INSTALLED = ROOT / 'apps/web/node_modules/@labouffe/ui'
CACHE = ROOT / '.tools/labouffe-ui'
RUN_ID = uuid.uuid4().hex
STARTED = time.monotonic()


class Refusal(Exception):
    """A safe, fixed failure class. Never carries command output, URLs with credentials or file contents."""

    def __init__(self, stage: str, kind: str):
        super().__init__(f'{stage}: {kind}')
        self.stage, self.kind = stage, kind


def log(stage: str, outcome: str, **fields: object) -> None:
    record = {'operation': 'labouffe_ui', 'stage': stage, 'outcome': outcome, 'run_id': RUN_ID,
              'elapsed_ms': round((time.monotonic() - STARTED) * 1000), **fields}
    print(json.dumps(record, sort_keys=True), file=sys.stderr)


def run(stage: str, argv: list[str], cwd: Path, timeout: int) -> str:
    try:
        result = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        raise Refusal(stage, 'timeout') from error
    except OSError as error:
        raise Refusal(stage, 'command_unavailable') from error
    if result.returncode:
        # The tool's own output stays on this terminal for the operator; the structured record keeps only the class.
        sys.stderr.write(result.stdout[-4000:] + result.stderr[-4000:])
        raise Refusal(stage, f'exit_{result.returncode}')
    return result.stdout


def tree_sha256(base: Path) -> str:
    """Path-and-content digest of every file under base, independent of timestamps and file order."""
    digest = hashlib.sha256()
    for path in sorted(p for p in base.rglob('*') if p.is_file()):
        rel = path.relative_to(base).as_posix()
        digest.update(rel.encode() + b'\0' + hashlib.sha256(path.read_bytes()).hexdigest().encode() + b'\n')
    return digest.hexdigest()


# The repository and package directory every pin names; only the commit, version and digest change.
SOURCE = {'repository': 'parthu-reddy/FoodDeliveryAppUI', 'package_dir': 'packages/labouffe-ui'}


def valid(pin: dict) -> dict:
    if len(pin.get('commit', '')) != 40 or not all(c in '0123456789abcdef' for c in pin['commit']):
        raise Refusal('pin', 'commit_not_full_sha')
    if {k: pin.get(k) for k in SOURCE} != SOURCE:
        raise Refusal('pin', 'source_differs')
    return pin


def load_pin() -> dict:
    return valid(json.loads(PIN.read_text()))


def difference(pin: dict, build: Path, installed: Path) -> str | None:
    """Why these are not the package the pin names, else None. Both the verified build and the copy npm installed from it:
    a web build reads the installed copy, so a pin changed without rerunning `build` and `npm ci` must stop the build
    rather than ship the old screen."""
    for name, tree in (('build', build), ('installed', installed)):
        digest = tree_sha256(tree) if tree.is_dir() and not tree.is_symlink() else None
        if digest != pin['tree_sha256']:
            return f'{name}_absent' if digest is None else f'{name}_differs_from_pin'
    return None


def checkout(pin: dict, source: Path | None) -> Path:
    """A clean FoodDeliveryAppUI tree at exactly the pinned commit. The whole tree, because the package builds
    with the root lockfile and toolchain."""
    if source is not None:
        head = run('source', ['git', 'rev-parse', 'HEAD'], source, 30).strip()
        if head != pin['commit']:
            raise Refusal('source', 'commit_differs_from_pin')
        if run('source', ['git', 'status', '--porcelain'], source, 60).strip():
            raise Refusal('source', 'tree_modified')
        return source
    tree = CACHE / pin['commit']
    if (tree / '.git').is_dir() and run('fetch', ['git', 'rev-parse', 'HEAD'], tree, 30).strip() == pin['commit']:
        if not run('fetch', ['git', 'status', '--porcelain'], tree, 60).strip():
            log('fetch', 'reused', commit=pin['commit'])
            return tree
    shutil.rmtree(tree, ignore_errors=True)
    tree.mkdir(parents=True)
    url = f"https://github.com/{pin['repository']}.git"
    run('fetch', ['git', 'init', '--quiet'], tree, 30)
    run('fetch', ['git', 'remote', 'add', 'origin', url], tree, 30)
    run('fetch', ['git', 'fetch', '--quiet', '--depth', '1', 'origin', pin['commit']], tree, 300)
    run('fetch', ['git', 'checkout', '--quiet', '--detach', 'FETCH_HEAD'], tree, 120)
    if run('fetch', ['git', 'rev-parse', 'HEAD'], tree, 30).strip() != pin['commit']:
        raise Refusal('fetch', 'commit_differs_from_pin')
    log('fetch', 'fetched', commit=pin['commit'])
    return tree


def assemble(package: Path, commit: str, out: Path) -> dict:
    """Copy exactly the package's published files, stamping the source commit into its package.json."""
    meta = json.loads((package / 'package.json').read_text())
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    for entry in meta['files']:
        source = package / entry
        if source.is_dir():
            shutil.copytree(source, out / entry)
        elif source.is_file():
            (out / entry).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, out / entry)
        else:
            raise Refusal('assemble', 'declared_file_missing')
    stamped = {**meta, 'labouffeUiCommit': commit}
    stamped.pop('devDependencies', None)
    stamped.pop('scripts', None)
    (out / 'package.json').write_text(json.dumps(stamped, indent=2) + '\n')
    return meta


def build(pin: dict, source: Path | None, out: Path) -> tuple[str, str]:
    tree = checkout(pin, source)
    package = tree / pin['package_dir']
    run('install', ['npm', 'ci', '--ignore-scripts', '--no-audit', '--no-fund'], tree, 900)
    run('build', ['npm', '--prefix', pin['package_dir'], 'run', 'build'], tree, 600)
    meta = assemble(package, pin['commit'], out)
    digest = tree_sha256(out)
    log('build', 'built', commit=pin['commit'], version=meta['version'], tree_sha256=digest)
    return meta['version'], digest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    b = sub.add_parser('build')
    b.add_argument('--source', type=Path)
    sub.add_parser('check')
    p = sub.add_parser('pin')
    p.add_argument('--commit', required=True)
    p.add_argument('--source', type=Path)
    args = parser.parse_args()
    stage = args.command
    try:
        if args.command == 'pin':
            pin = valid({**SOURCE, 'commit': args.commit})
            with tempfile.TemporaryDirectory(prefix='labouffe-ui-') as scratch:
                version, digest = build(pin, args.source.resolve() if args.source else None, Path(scratch) / 'package')
            PIN.write_text(json.dumps({**pin, 'version': version, 'tree_sha256': digest}, indent=2) + '\n')
            log('pin', 'recorded', commit=args.commit, version=version, tree_sha256=digest)
            return 0
        pin = load_pin()
        if args.command == 'check':
            if kind := difference(pin, TARGET, INSTALLED):
                raise Refusal('check', kind)
            log('check', 'verified', commit=pin['commit'], tree_sha256=pin['tree_sha256'])
            return 0
        # build: reuse a verified build of the same pin; otherwise build into a scratch directory and move it in
        # only once its digest matches, so a failed or drifted build never replaces a good one.
        if TARGET.is_dir() and tree_sha256(TARGET) == pin['tree_sha256']:
            log('build', 'reused', commit=pin['commit'], tree_sha256=pin['tree_sha256'])
            return 0
        with tempfile.TemporaryDirectory(prefix='labouffe-ui-', dir=TARGET.parent) as scratch:
            out = Path(scratch) / 'package'
            version, digest = build(pin, args.source.resolve() if args.source else None, out)
            if version != pin['version']:
                raise Refusal('verify', 'version_differs_from_pin')
            if digest != pin['tree_sha256']:
                raise Refusal('verify', 'tree_differs_from_pin')
            shutil.rmtree(TARGET, ignore_errors=True)
            os.replace(out, TARGET)
        log('build', 'installed', commit=pin['commit'], tree_sha256=digest)
        return 0
    except Refusal as refusal:
        log(refusal.stage, 'refused', error_kind=refusal.kind)
        return 1
    except (OSError, ValueError, KeyError) as error:
        log(stage, 'refused', error_kind=type(error).__name__)
        return 1


if __name__ == '__main__':
    sys.exit(main())

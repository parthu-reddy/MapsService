#!/usr/bin/env python3
"""Move the pinned Go SDK to another official release in one step.

    python3 scripts/dev/bump_go.py --to go1.27.5 [--check]

Reads go.dev's release metadata, retains it under evidence/acceptance/supply-chain/<UTC>/<version>-release.json,
rewrites config/technology/P02-candidates.json's go block (version, metadata evidence, the three pinned archives),
config/toolchain/foundation.json, go.mod's go line, the workflows' setup-go versions and every live reference to the old
version string (scripts, tests, skills, configs, Go mutation configs). Historical records are never rewritten: evidence/,
execution/, docs/, phased-plan/ and PROGRESS.md describe what ran with the old SDK.

Then it validates, and --check only validates: no tracked live file names any Go version other than the pinned one.
Install the SDK afterwards with scripts/technology/bootstrap_go.py.
"""
from pathlib import Path
import argparse
import datetime
import json
import re
import subprocess
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
HISTORICAL = ('evidence/', 'execution/', 'docs/', 'phased-plan/', 'PROGRESS.md')
PLATFORMS = ('darwin/arm64', 'linux/amd64', 'linux/arm64')
VERSION = re.compile(r'go1\.\d+\.\d+')
# Version strings a live file may carry without being a pin: historical module bytes a recorder verifies.
ALLOWED = {('scripts/implementation/record_identity.py', 'go 1.27.3')}


def live_files(root):
    names = subprocess.run(['git', 'ls-files'], cwd=root, capture_output=True, text=True, check=True).stdout.splitlines()
    return [n for n in names if not n.startswith(HISTORICAL) and (root/n).is_file()]


def pinned(root):
    return json.loads((root/'config/technology/P02-candidates.json').read_text())['go']['version']


def stale_references(root, version):
    """Every (file, string) in a live file that names a Go SDK version other than the pinned one."""
    number = version[2:]
    found = []
    for name in live_files(root):
        try:
            text = (root/name).read_text()
        except UnicodeDecodeError:
            continue
        for match in set(VERSION.findall(text)) - {version}:
            found.append((name, match))
        # A nested module's go line is a language minimum; only the root module's is kept equal to the SDK.
        patterns = [r"go-version: '(\d+\.\d+\.\d+)'"] + ([r'(?m)^go (\d+\.\d+\.\d+)$'] if name == 'go.mod' else [])
        for pattern in patterns:
            for value in set(re.findall(pattern, text)) - {number}:
                if (name, 'go ' + value) not in ALLOWED:
                    found.append((name, value))
    return sorted(found)


def release(version):
    request = urllib.request.Request('https://go.dev/dl/?mode=json&include=all', headers={'User-Agent': 'MapsService-toolchain'})
    with urllib.request.urlopen(request, timeout=30) as response:
        for entry in json.load(response):
            if entry['version'] == version:
                if not entry['stable']:
                    raise ValueError(version + ' is not a stable release')
                return entry
    raise ValueError(version + ' is not on go.dev')


def bump(root, new, metadata):
    candidates_path = root/'config/technology/P02-candidates.json'
    candidates = json.loads(candidates_path.read_text())
    old = candidates['go']['version']
    if old == new:
        return old, []
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    evidence = Path('evidence/acceptance/supply-chain')/stamp/(new + '-release.json')
    (root/evidence).parent.mkdir(parents=True)
    (root/evidence).write_text(json.dumps(metadata, indent=2) + '\n')
    archives = {}
    for platform in PLATFORMS:
        system, arch = platform.split('/')
        spec = next(f for f in metadata['files'] if f['kind'] == 'archive' and f['os'] == system and f['arch'] == arch)
        archives[platform] = {'filename': spec['filename'], 'sha256': spec['sha256'], 'size': spec['size']}
    candidates['go'] = {'version': new, 'metadata_evidence': str(evidence), 'archives': archives}
    candidates_path.write_text(json.dumps(candidates, indent=2, ensure_ascii=False) + '\n')
    changed = ['config/technology/P02-candidates.json']
    old_number, new_number = old[2:], new[2:]
    for name in live_files(root):
        if name == 'config/technology/P02-candidates.json':
            continue
        path = root/name
        try:
            text = path.read_text()
        except UnicodeDecodeError:
            continue
        updated = text.replace(old, new)
        updated = updated.replace(f"go-version: '{old_number}'", f"go-version: '{new_number}'")
        if name == 'go.mod':
            updated = re.sub(r'(?m)^go ' + re.escape(old_number) + '$', 'go ' + new_number, updated)
        if updated != text:
            path.write_text(updated)
            changed.append(name)
    return old, changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--to', help='official release, e.g. go1.27.5')
    parser.add_argument('--check', action='store_true', help='validate only')
    args = parser.parse_args(argv)
    if not args.check:
        if not args.to or not VERSION.fullmatch(args.to):
            parser.error('--to goX.Y.Z is required')
        old, changed = bump(ROOT, args.to, release(args.to))
        print(json.dumps({'from': old, 'to': args.to, 'files_changed': len(changed)}))
    version = pinned(ROOT)
    stale = stale_references(ROOT, version)
    print(json.dumps({'pinned': version, 'stale_references': stale[:50], 'stale_count': len(stale)}))
    return 1 if stale else 0


if __name__ == '__main__':
    sys.exit(main())

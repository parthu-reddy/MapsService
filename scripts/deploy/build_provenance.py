#!/usr/bin/env python3
"""Refuse a Go binary whose embedded build info is not the exact, clean source commit.

publish-images runs this on every binary it puts in an image. Go stamps each binary with the
checkout's revision and whether the working tree was modified (untracked files count). A binary
stamped `vcs.modified=true` or with another revision cannot be traced to the commit the image
claims, so the job stops before anything is pushed.
"""
import argparse
import subprocess
import sys


def build_settings(go, binary):
    out = subprocess.run([go, 'version', '-m', binary], capture_output=True, text=True, check=True).stdout
    settings = {}
    for line in out.splitlines():
        parts = line.strip().split('\t')
        if len(parts) == 2 and parts[0] == 'build' and '=' in parts[1]:
            key, value = parts[1].split('=', 1)
            settings[key] = value
    return settings


def problems(settings, revision):
    found = []
    if settings.get('vcs') != 'git':
        found.append('no git build info')
    if settings.get('vcs.revision') != revision:
        found.append(f"revision {settings.get('vcs.revision')!r} is not {revision!r}")
    if settings.get('vcs.modified') != 'false':
        found.append(f"vcs.modified={settings.get('vcs.modified')!r}")
    return found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--go', default='go')
    parser.add_argument('--revision', required=True, help='the full commit the binaries must come from')
    parser.add_argument('binaries', nargs='+')
    args = parser.parse_args(argv)
    failed = 0
    for binary in args.binaries:
        found = problems(build_settings(args.go, binary), args.revision)
        if found:
            failed += 1
            print(f'::error::{binary}: ' + '; '.join(found))
        else:
            print(f'{binary}: clean build of {args.revision}')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())

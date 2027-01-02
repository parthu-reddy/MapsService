#!/usr/bin/env python3
"""The SQL of internal/businessplaces, or the browser records of internal/identity, against a real PostgreSQL, without a container.

    python3 scripts/businessplaces/probe.py --postgres <folder with initdb and pg_ctl> [--suite identity]

Makes a database in a temporary folder, reachable only through a socket in it, runs the integration tests, and removes it.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUITES = {'businessplaces': ('MAPS_BUSINESS_PLACES_FIXTURE', 'Real|TwoEdges|LargeList'), 'identity': ('MAPS_RECORD_FIXTURE', '^TestReal')}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--postgres', required=True, type=Path)
    parser.add_argument('--suite', choices=SUITES, default='businessplaces')
    args = parser.parse_args(argv)
    variable, tests = SUITES[args.suite]
    config = json.loads((ROOT/'config/deploy/oracle-staging.json').read_text())
    started = time.monotonic()
    folder = Path(tempfile.mkdtemp(prefix='mbp-', dir='/tmp'))  # a socket path has room for about 100 characters
    data = folder/'data'
    run = lambda *command: subprocess.run([str(c) for c in command], check=True, stdout=subprocess.DEVNULL)  # noqa: E731
    up = False
    try:
        run(args.postgres/'initdb', '-D', data, '-U', 'fixture', '-A', 'trust', '-E', 'UTF8', '--no-locale')
        run(args.postgres/'pg_ctl', '-D', data, '-w', '-l', folder/'log', '-o', f"-c listen_addresses='' -k {folder}", 'start')
        up = True
        environment = dict(os.environ, **{variable: f'host={folder} user=fixture dbname=postgres'}, GOTOOLCHAIN='local', GOTELEMETRY='off',
                           GOCACHE=str(ROOT/'.tools/go-cache'), GOPATH=str(ROOT/'.tools/go-path'), GOFLAGS='-mod=readonly')
        return subprocess.run([str(ROOT/config['build']['go']), 'test', '-tags', 'integration', '-count=1', '-v', '-run', tests, f'./internal/{args.suite}'],
                              cwd=ROOT, env=environment).returncode
    finally:
        if up:
            run(args.postgres/'pg_ctl', '-D', data, '-w', '-m', 'immediate', 'stop')
        shutil.rmtree(folder, ignore_errors=True)
        print(json.dumps(dict(operation=args.suite + '_probe', elapsed_ms=round((time.monotonic() - started) * 1000))), file=sys.stderr)


if __name__ == '__main__':
    sys.exit(main())

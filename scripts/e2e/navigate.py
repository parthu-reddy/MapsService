#!/usr/bin/env python3
"""Run the live navigation journeys: the product's page from its sources, made-up positions, no Docker and no build.

    python3 scripts/e2e/navigate.py [--project NAME ...] [--grep TEXT] [--spec NAME]

Pictures, traces and the report stay in evidence/navigation/e2e/<run>. The default is the emulated iPhone, which the phase asks for.
"""
import argparse
import datetime
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROJECTS = ['chromium-desktop', 'firefox-desktop', 'webkit-desktop', 'chromium-android-emulated', 'webkit-ios-emulated']


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--project', action='append', choices=PROJECTS)
    parser.add_argument('--grep')
    parser.add_argument('--spec', choices=['trip', 'accessible'], help='one file only')
    args = parser.parse_args()
    run = ROOT/'evidence/navigation/e2e'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run.mkdir(parents=True)
    env = dict(os.environ, MAPS_E2E_RUN_DIR=str(run), MAPS_E2E_MAX_FAILURES='0')
    env.setdefault('PLAYWRIGHT_BROWSERS_PATH', str(ROOT/'.tools/playwright-browsers'))
    command = ['node', 'node_modules/@playwright/test/cli.js', 'test', '--config', 'navigate.config.ts']
    command += [f'--project={name}' for name in args.project or ['webkit-ios-emulated']]
    command += (['--grep', args.grep] if args.grep else [])+([f'navigate/{args.spec}'] if args.spec else [])
    code = subprocess.run(command, cwd=ROOT/'tests/e2e', env=env, timeout=1200).returncode
    print(run.relative_to(ROOT))
    return code


if __name__ == '__main__':
    sys.exit(main())

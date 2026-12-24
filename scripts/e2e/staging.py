#!/usr/bin/env python3
"""Browser journeys against the deployed staging site (tests/e2e/staging/, anonymous, pinned browsers).

    python3 scripts/e2e/staging.py [--project chromium-desktop] [--grep TITLE] [--origin https://maps.labouffe.in]

The origin defaults to config/deploy/oracle-staging.json public_hostname. Each run keeps its inputs, the Playwright
JSON/JUnit/HTML reports and failure traces, screenshots and video under evidence/deploy/oracle-staging/e2e/<run>/, and
writes report.json there. Exit 0 only when Playwright reports every selected test passed (and at least one ran).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT/'tests/e2e'
CONFIG = PACKAGE/'staging.config.ts'
STAGING = ROOT/'config/deploy/oracle-staging.json'
RUNS = ROOT/'evidence/deploy/oracle-staging/e2e'
PROJECTS = ('chromium-desktop', 'chromium-android-emulated')  # after a deploy; the others when named
ALL_PROJECTS = (*PROJECTS, 'firefox-desktop', 'webkit-desktop', 'webkit-ios-emulated')
TIMEOUT_SECONDS = 660  # the config's 600 s global timeout plus start-up


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inputs():
    files = [Path(__file__), CONFIG, PACKAGE/'playwright.config.ts', PACKAGE/'package.json', PACKAGE/'package-lock.json',
             *sorted((PACKAGE/'staging').glob('*.ts'))]
    return {str(p.relative_to(ROOT)): sha(p) for p in files}


def browser_package():
    """The installed Playwright must be the pinned one; its browser revisions are recorded."""
    declared = json.loads((PACKAGE/'package.json').read_text())['devDependencies']['@playwright/test']
    installed = json.loads((PACKAGE/'node_modules/@playwright/test/package.json').read_text())['version']
    if installed != declared:
        raise SystemExit(f'installed Playwright {installed} is not the pinned {declared}')
    return declared, json.loads((PACKAGE/'node_modules/playwright-core/browsers.json').read_text())


def command(projects, grep=None):
    argv = ['node', str(PACKAGE/'node_modules/@playwright/test/cli.js'), 'test', '--config', str(CONFIG)]
    for project in projects:
        argv += ['--project', project]
    return argv + (['--grep', grep] if grep else [])


def outcome(report):
    """Counts from Playwright's JSON report; passed only when tests ran and none failed, flaked or was skipped."""
    stats = report.get('stats') or {}
    counts = {key: int(stats.get(key, 0)) for key in ('expected', 'unexpected', 'flaky', 'skipped')}
    return counts['expected'] > 0 and counts['unexpected'] == counts['flaky'] == counts['skipped'] == 0, counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--project', action='append', choices=ALL_PROJECTS)
    parser.add_argument('--grep', help='only the tests whose title matches')
    parser.add_argument('--origin', default='https://' + json.loads(STAGING.read_text())['public_hostname'])
    args = parser.parse_args(argv)
    if not re.fullmatch(r'https://[a-z0-9.-]+', args.origin):
        raise SystemExit('origin must be https://<host>')
    run_id = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    run = RUNS/run_id
    run.mkdir(parents=True)
    version, revisions = browser_package()
    projects = args.project or list(PROJECTS)
    report = dict(run_id=run_id, origin=args.origin, projects=projects, inputs_sha256=inputs(), playwright=version,
                  browser_revisions=revisions, command=command(projects, args.grep), production_ready=False,
                  scope='Anonymous browser journeys on the deployed staging site. No account, physical device or capacity claim.')
    env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'), MAPS_E2E_RUN_DIR=str(run),
               MAPS_STAGING_ORIGIN=args.origin)
    started = time.monotonic()
    try:
        done = subprocess.run(report['command'], cwd=ROOT, env=env, capture_output=True, timeout=TIMEOUT_SECONDS)
        (run/'stdout').write_bytes(done.stdout)
        (run/'stderr').write_bytes(done.stderr)
        report['exit_code'] = done.returncode
    except subprocess.TimeoutExpired:
        report['exit_code'] = None
        report['error_kind'] = 'timeout'
    report['elapsed_seconds'] = round(time.monotonic() - started, 1)
    results = run/'playwright.json'
    passed, counts = outcome(json.loads(results.read_text())) if results.is_file() else (False, {})
    report.update(passed=passed and report['exit_code'] == 0, counts=counts)
    (run/'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps(dict(operation='staging_e2e', run_id=run_id, passed=report['passed'], counts=counts,
                          elapsed_seconds=report['elapsed_seconds'], error_kind=report.get('error_kind'))))
    print(run.relative_to(ROOT) if run.is_relative_to(ROOT) else run)
    return 0 if report['passed'] else 2


if __name__ == '__main__':
    sys.exit(main())

#!/usr/bin/env python3
"""Bounded isolated browser checks of the immutable local city preview."""
import argparse
import sys
import datetime
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/lib'))
from files import sha256 as sha


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--preparation', type=Path, required=True)
    ap.add_argument('--project', choices=['chromium-desktop', 'firefox-desktop'], action='append')
    a = ap.parse_args()
    preparation = a.preparation.resolve()
    parent = preparation.parents[2]
    prepared = json.loads(preparation.read_text())
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = parent/'browser-runs'/rid
    run.mkdir(parents=True)
    started = time.monotonic()
    report = dict(status='running', run_id=rid, production_ready=False,
                  selection=a.project or ['chromium-desktop', 'firefox-desktop'],
                  scope='Isolated temporary browser profiles and rendered controls, reusing the immutable readonly city tiles. Local browsing only.')
    sources = [Path(__file__), preparation, ROOT/'AGENTS.md', ROOT/'docs/testing/AUTOMATION.md',
               ROOT/'tests/e2e/bengaluru-city.config.ts', ROOT/'tests/e2e/city-preview/bengaluru.spec.ts',
               ROOT/'tests/e2e/playwright.config.ts', ROOT/'tests/e2e/specs/fixtures.ts',
               ROOT/'tests/e2e/package.json', ROOT/'tests/e2e/package-lock.json',
               parent/'building-checkpoint.json']
    if (parent/'address-checkpoints.json').is_file():
        sources.append(parent/'address-checkpoints.json')
    inputs = {str(p.relative_to(ROOT)): sha(p) for p in sources}
    report['inputs_sha256'] = inputs
    for i, p in enumerate(sources):
        (run/(str(i)+'-'+p.name+'.snapshot')).write_bytes(p.read_bytes())
    try:
        if prepared['status'] != 'prepared_pending_browser':
            raise ValueError('verified_preparation_required')
        viewer = ROOT/prepared['viewer']
        for file, digest in prepared['preview_assets_sha256'].items():
            if sha(viewer/file) != digest:
                raise ValueError('asset_drift')
        viewer_origin=prepared.get('viewer_origin','http://127.0.0.1:8800')
        tile_origin=prepared.get('tile_origin','http://127.0.0.1:8801')
        for path in ['index.html', 'browser.js', 'style.json', 'places.json']:
            with urllib.request.urlopen(viewer_origin+'/'+path, timeout=3) as response:
                served = hashlib.sha256(response.read()).hexdigest()
            if served != prepared['preview_assets_sha256'][path]:
                raise ValueError('serving_identity_mismatch')
        pkg = ROOT/'tests/e2e'
        declared = json.loads((pkg/'package.json').read_text())['devDependencies']['@playwright/test']
        if json.loads((pkg/'node_modules/@playwright/test/package.json').read_text())['version'] != declared:
            raise ValueError('browser_package_drift')
        report['browser_package_version'] = declared
        report['browser_revisions'] = json.loads((pkg/'node_modules/playwright-core/browsers.json').read_text())
        env = dict(os.environ, PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),
                   MAPS_E2E_RUN_DIR=str(run), MAPS_E2E_ACTUAL_URL=viewer_origin,
                   MAPS_E2E_TILE_URL=tile_origin, MAPS_CITY_BUILDING_CHECKPOINT=str(parent/'building-checkpoint.json'))
        if (parent/'address-checkpoints.json').is_file():
            env['MAPS_CITY_ADDRESS_CHECKPOINTS']=str(parent/'address-checkpoints.json')
            report['address_checkpoints_sha256']=sha(parent/'address-checkpoints.json')
        argv = ['node', str(pkg/'node_modules/@playwright/test/cli.js'), 'test',
                '--config', str(pkg/'bengaluru-city.config.ts')]
        for project in a.project or []:
            argv.extend(['--project', project])
        report['command'] = dict(operation='bengaluru_preview', stage='browser_journey', run_id=rid, argv=argv)
        p = subprocess.run(argv, cwd=ROOT, env=env, capture_output=True, timeout=270)
        (run/'stdout').write_bytes(p.stdout)
        (run/'stderr').write_bytes(p.stderr)
        report['command'].update(exit_code=p.returncode, elapsed_seconds=time.monotonic()-started,
                                 error_kind='none' if p.returncode == 0 else 'browser_check_failed')
        if (run/'playwright.json').is_file():
            stats = json.loads((run/'playwright.json').read_text())['stats']
            report['stats'] = stats
        else:
            stats = {}
        if p.returncode or stats.get('expected') != len(report['selection']) or stats.get('unexpected') or stats.get('skipped'):
            raise RuntimeError('browser_inventory_failed')
        for file, digest in inputs.items():
            if sha(ROOT/file) != digest:
                raise ValueError('input_drift')
        report['status'] = 'passed'
    except Exception as error:
        report.update(status='failed', error_kind=type(error).__name__)
    finally:
        report['elapsed_seconds'] = time.monotonic()-started
        report['artifacts_sha256'] = {str(p.relative_to(run)): sha(p) for p in run.rglob('*') if p.is_file()}
        (run/'report.json').write_text(json.dumps(report, indent=2)+'\n')
        print(json.dumps(dict(status=report['status'], report=str((run/'report.json').relative_to(ROOT)),
                              stats=report.get('stats'), elapsed_seconds=report['elapsed_seconds'])))
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())

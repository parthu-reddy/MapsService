#!/usr/bin/env python3
"""Rendered Maps boundary/projection checks; real MapLibre optional, mock API, no identity claim."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
sys.path.insert(0, str(ROOT / 'scripts/testing'))
from browser_inventory import verify


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', choices=['/', '/maps-service/'], default='/')
    parser.add_argument('--project', action='append', choices=['chromium-desktop', 'firefox-desktop', 'webkit-desktop'])
    parser.add_argument('--grep')
    args = parser.parse_args()
    install_cancellation()
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    evidence = ROOT / 'evidence/P12/private-projections' / rid
    runtime = ROOT / '.tools/private-projections' / rid
    evidence.mkdir(parents=True)
    runtime.mkdir(parents=True)
    package = ROOT / 'tests/e2e'
    env = dict(os.environ, MAPS_E2E_RUN_DIR=str(evidence), MAPS_PUBLIC_BASE=args.base,
               VITE_MAPS_AUTH_MODE='oidc-fixture',
               PLAYWRIGHT_BROWSERS_PATH=str(ROOT / '.tools/playwright-browsers'),
               npm_config_cache=str(ROOT / '.tools/npm-cache'))
    paths = [Path(__file__), ROOT / 'scripts/dev/owned_process.py', ROOT / 'scripts/testing/browser_inventory.py',
             package / 'playwright.config.ts', package / 'private-projections.config.ts',
             package / 'private-projections-vite.config.ts', package / 'session-vite.config.ts',
             package / 'serve-static.mjs', package / 'package.json', package / 'package-lock.json',
             ROOT / 'apps/web/package.json', ROOT / 'apps/web/package-lock.json',
             ROOT / 'tests/fixtures/savedroutes/native-directions.json', ROOT / 'tests/fixtures/workflows/replay.json',
             ROOT / 'scripts/dev/maplibre-assets.mjs', *[ROOT / 'apps/web/node_modules/maplibre-gl/dist' / n for n in ['maplibre-gl.mjs','maplibre-gl-worker.mjs','maplibre-gl-shared.mjs']]]
    paths += [p for folder in [ROOT / 'apps/web/src', package / 'private-projections', package / 'private-projections-app']
              for p in folder.rglob('*') if p.is_file() and p.name != '.DS_Store']
    report = dict(status='running', scope=__doc__, base=args.base, projects=args.project or ['chromium-desktop', 'firefox-desktop', 'webkit-desktop'],
                  commands=[], errors=[], inputs_sha256={str(p.relative_to(ROOT)): sha(p) for p in paths},
                  production_ready=False, identity_gateway_acceptance=False, original_acceptance_delta=0,
                  started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat())
    report.update(operation='private_projection_component_checks', run_id=rid, stage='input_capture')
    for p in paths:
        target = evidence / 'inputs' / (str(p.relative_to(ROOT)) + '.snapshot')
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(p.read_bytes())
    child = log = None

    def call(name, argv, timeout=90):
        report['stage'] = name
        started = time.monotonic()
        try:
            result = owned_run([str(v) for v in argv], cwd=ROOT, env=env, timeout=timeout, grace=3)
            out, err, code = result.stdout, result.stderr, result.returncode
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout or ''
            err = exc.stderr or ''
            if isinstance(out, bytes): out = out.decode(errors='replace')
            if isinstance(err, bytes): err = err.decode(errors='replace')
            code = 124
        (evidence / (name + '.stdout')).write_text(out)
        (evidence / (name + '.stderr')).write_text(err)
        report['commands'].append(dict(name=name, argv=[str(v) for v in argv], exit_code=code, elapsed_seconds=time.monotonic() - started))
        if code:
            raise RuntimeError(name + '_failed')
        return out

    try:
        report['stage'] = 'toolchain'
        declared = json.loads((package / 'package.json').read_text())['devDependencies']['@playwright/test']
        if json.loads((package / 'node_modules/@playwright/test/package.json').read_text())['version'] != declared:
            raise ValueError('pinned_browser_package_unavailable')
        report['browser_revisions'] = json.loads((package / 'node_modules/playwright-core/browsers.json').read_text())
        output = runtime / 'public' / args.base.strip('/')
        call('build', ['node', ROOT / 'apps/web/node_modules/vite/bin/vite.js', 'build', '--config', package / 'private-projections-vite.config.ts', '--outDir', output])
        report['build_sha256'] = {str(p.relative_to(runtime)): sha(p) for p in output.rglob('*') if p.is_file()}
        ready = runtime / 'ready.json'
        report['stage'] = 'owned_server_readiness'
        log = (evidence / 'server.log').open('w')
        argv = ['node', str(package / 'serve-static.mjs'), str(runtime / 'public'), str(ready)]
        child = subprocess.Popen(argv, cwd=ROOT, env=env, stdout=log, stderr=log, start_new_session=True)
        report['server'] = dict(argv=argv, owned_pid=child.pid)
        deadline = time.monotonic() + 10
        while not ready.exists():
            if child.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError('owned_fixture_not_ready')
            time.sleep(.05)
        origin = json.loads(ready.read_text())['origin']
        env['MAPS_PRIVATE_PROJECTIONS_URL'] = origin + args.base + 'index.html'
        with urllib.request.urlopen(env['MAPS_PRIVATE_PROJECTIONS_URL'], timeout=3) as response:
            if response.status != 200:
                raise ValueError('owned_fixture_unavailable')
        selection = []
        for project in report['projects']:
            selection += ['--project', project]
        if args.grep:
            selection += ['--grep', args.grep]
        cli = ['node', package / 'node_modules/@playwright/test/cli.js', 'test', '--config', package / 'private-projections.config.ts', *selection]
        planned = json.loads(call('discovery', [*cli, '--list', '--reporter=json']))
        (evidence / 'planned-inventory.json').write_text(json.dumps(planned, indent=2) + '\n')
        call('browser', cli, timeout=240)
        observed = json.loads((evidence / 'playwright.json').read_text())
        report['passed_cells'] = verify(planned, observed)
        report['status'] = 'passed'
        report['stage'] = 'verified'
    except Exception as exc:
        # Error text is restricted to our finite stages; browser raw failures
        # remain in their owning artifacts, not ordinary product diagnostics.
        report['errors'].append(type(exc).__name__)
        report['first_failure'] = dict(operation=report['operation'], stage=report['stage'], run_id=rid,
                                      error_kind=type(exc).__name__, failed_command=next((c['name'] for c in report['commands'] if c['exit_code']), None))
        report['status'] = 'failed'
    finally:
        if child is not None:
            try:
                os.killpg(child.pid, signal.SIGTERM)
                child.wait(timeout=3)
            except ProcessLookupError:
                pass
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait(timeout=3)
        if log is not None:
            log.close()
        report['owned_server_stopped'] = child is None or child.poll() is not None
        if any(not (ROOT / name).is_file() or sha(ROOT / name) != digest for name, digest in report['inputs_sha256'].items()):
            report['errors'].append('input_drift')
            report['status'] = 'failed'
        # Static exports are disposable only after every case passed and the
        # owned server stopped. Failed build/browser artifacts remain intact.
        if report['status'] == 'passed' and report['owned_server_stopped']:
            shutil.rmtree(runtime)
            report['successful_runtime_export_removed'] = True
        report['finished_at_utc'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        report['artifacts_sha256'] = {str(p.relative_to(evidence)): sha(p) for p in evidence.rglob('*') if p.is_file()}
        (evidence / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(evidence=str((evidence / 'report.json').relative_to(ROOT)), status=report['status'], passed_cells=report.get('passed_cells', 0), errors=report['errors'])))
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())

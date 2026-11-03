#!/usr/bin/env python3
"""Native release-tile composition; reuse tiny pack/build fixtures, zero retries."""
from pathlib import Path
import argparse
import base64
import datetime as dt
import gzip
import hashlib
import importlib.util
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/dev'))
sys.path.insert(0, str(ROOT/'scripts/implementation'))
from owned_process import run as owned_run, install_cancellation
from fixture_diagnostics import stage_event
PACK = ROOT / 'scripts/publicmaps/pack.py'
BUILD = ROOT / 'scripts/mapassets/build.py'
PACKAGES = ['releasetiles', 'releasepool', 'publicmaps', 'mapassets', 'releases']
PREREQUISITES = ['P13/P13-W01', 'P09/P09-W01', 'P06/P06-W06', 'P06/P06-W02', 'P06/P06-W03']


def sha(p):
    h = hashlib.sha256()
    with p.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reuse-regressions', type=Path, help='Passed prior native runner report; exact unchanged regression dependencies/artifacts required')
    parser.add_argument('--transport-baseline', type=Path, help='Pre-edit immutable baseline for the explicitly reviewed release-pool transport continuation')
    args = parser.parse_args()
    if args.transport_baseline and args.reuse_regressions:
        parser.error('Transport changes require fresh affected race regressions')
    baseline = args.transport_baseline.resolve() if args.transport_baseline else None
    baseline_doc = json.loads((baseline/'report.json').read_text()) if baseline else {}
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / 'evidence/P13/tile-adapter-runs' / stamp
    runtime = ROOT / '.tools/P13/tile-adapter' / stamp
    out.mkdir(parents=True)
    runtime.mkdir(parents=True)
    go = ROOT / '.tools/go/go1.27.3-darwin-arm64/go/bin/go'
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly',
               GOPATH=str(ROOT / '.tools/go-path'), GOCACHE=str(ROOT / '.tools/go-cache'))
    started = time.monotonic()
    report = dict(status='failed', run_id=stamp, started_at_utc=now(), commands=[], errors=[], logging_failures=[], production_ready=False,
                  scope='Unmounted release-tile adapter and bounded public transport, actual pinned Martin and retained tiny authored map/assets. Graph/search/registry adapters in composition are synthetic. No browser, full original scenario, source/India/device/operator/production acceptance.',
                  selection=dict(native='all new adapter integration assertions at root/subpath',
                                 regression=PACKAGES[1:], browser_executions=0, automatic_retries=0),
                  inputs_sha256={}, prerequisites=[], cases_passed=[])
    name = 'maps-release-tiles-' + secrets.token_hex(5)
    container_id = None
    originals = {n: sha(ROOT/n) for n in ['Self-Hosted Maps Server Prompt.md', 'maps-deep-research-report.md']}
    state_before = json.loads((ROOT/'execution/STATE.json').read_text())
    checkpoint = json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    active = {k: checkpoint[k] for k in ['active_release', 'active_resources']}

    def call(key, argv, timeout=90, check=True, extra=None):
        at = now()
        clock = time.monotonic()
        if stage_event(out, stamp, key, 'started', operation='release_tile_fixture'): report['logging_failures'].append(key+':started')
        argv = [str(x) for x in argv]
        with (out/(key+'.stdout')).open('wb') as stdout, (out/(key+'.stderr')).open('wb') as stderr:
            try:
                p = owned_run(argv, cwd=ROOT, env={**env, **(extra or {})}, stdout=stdout, stderr=stderr, timeout=timeout, grace=15)
                code = p.returncode
            except subprocess.TimeoutExpired:
                code = 124
        report['commands'].append(dict(name=key, argv=argv, exit_code=code, started_at_utc=at, finished_at_utc=now()))
        if stage_event(out, stamp, key, 'completed', operation='release_tile_fixture', exit_code=code, elapsed_seconds=time.monotonic()-clock, error_kind='none' if code==0 else 'deadline_exceeded' if code==124 else 'command_failed'): report['logging_failures'].append(key+':completed')
        if code and check:
            raise RuntimeError(key+' failed; retained command logs')
        return (out/(key+'.stdout')).read_text(), code

    def observe(p):
        p = p.resolve()
        n = str(p.relative_to(ROOT))
        h = sha(p)
        if n in report['inputs_sha256'] and report['inputs_sha256'][n] != h:
            raise ValueError('Input changed during observation '+n)
        report['inputs_sha256'][n] = h

    install_cancellation()
    try:
        if baseline:
            baseline.relative_to(ROOT/'evidence')
            observe(baseline/'report.json')
        # Resolve actual local runtime imports. Integration-test-only imports of
        # other packages are not runtime dependencies of this new adapter.
        raw, _ = call('runtime-closure', [go, 'list', '-deps', '-json', './internal/releasetiles'])
        dec = json.JSONDecoder()
        while raw.strip():
            doc, end = dec.raw_decode(raw.lstrip())
            raw = raw.lstrip()[end:]
            directory = Path(doc.get('Dir', '/'))
            if directory.is_relative_to(ROOT) and doc.get('Module', {}).get('Main'):
                for n in doc.get('GoFiles', []) + doc.get('EmbedFiles', []):
                    observe(directory/n)
        for package in PACKAGES:
            for p in (ROOT/'internal'/package).glob('*_test.go'):
                if package == 'releasetiles' or not p.read_text().startswith('//go:build integration'):
                    observe(p)
        for p in [Path(__file__), PACK, BUILD, ROOT/'scripts/dev/owned_process.py', ROOT/'scripts/implementation/fixture_diagnostics.py', go, ROOT/'go.mod', ROOT/'go.sum',
                  ROOT/'config/technology/P02-candidates.json', ROOT/'pipelines/basemap/schema.v1.json',
                  ROOT/'AGENTS.md', ROOT/'docs/testing/AUTOMATION.md']:
            observe(p)
        font_lock = ROOT/'experiments/P02/cartographic/fonts/font-lock.json'
        observe(font_lock)
        for row in json.loads(font_lock.read_text())['files']:
            observe(font_lock.parent/row['file'])
        glyphs = ROOT/'evidence/P02/cartographic-preview/20261019T122436.003801Z'
        for p in [glyphs/'report.json', *[glyphs/('glyph-'+str(n)+'.bin') for n in [0, 2304, 3072]]]:
            observe(p)

        # Retain exact prerequisite manifests. Existing broad fingerprints may
        # drift in concurrent route/web work. Require matching actual dependencies
        # or an explicit pre-edit transport continuation; never call changed
        # sources unchanged reuse. Fresh affected gates execute below.
        for prerequisite in PREREQUISITES:
            p = ROOT/'evidence'/prerequisite/'manifest.json'
            before = sha(p)
            doc = json.loads(p.read_text())
            if doc.get('status') != 'passed':
                raise ValueError('Unpassed prerequisite '+prerequisite)
            relevant = {n: h for n, h in doc['inputs_sha256'].items() if n in report['inputs_sha256']}
            drift = [n for n, h in relevant.items() if report['inputs_sha256'][n] != h]
            changes = {}
            if baseline:
                if baseline_doc['proofs_sha256'].get(str(p.relative_to(ROOT))) != before:
                    raise ValueError('Baseline manifest mismatch')
                allowed = {'internal/releasepool/http.go', 'internal/releasepool/pool_test.go', 'internal/releasepool/browser_fixture_test.go', 'internal/releasetiles/adapter.go', 'internal/releasetiles/native_integration_test.go', 'scripts/releasetiles/probe.py'}
                for n in drift:
                    previous = baseline/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
                    if n not in allowed or baseline_doc['inputs_sha256'].get(n) != relevant[n] or sha(previous) != relevant[n]:
                        raise ValueError('Unreviewed prerequisite change '+n)
                    changes[n] = dict(before=relevant[n], after=report['inputs_sha256'][n], previous=str(previous.relative_to(ROOT)))
            if not relevant or drift and not baseline:
                raise ValueError('Actual prerequisite dependency drift '+prerequisite+': '+str(drift))
            dest = out/'prerequisites'/prerequisite/'manifest.json'
            dest.parent.mkdir(parents=True)
            shutil.copyfile(p, dest)
            if sha(dest) != before or sha(p) != before:
                raise ValueError('Prerequisite changed while copying '+prerequisite)
            report['prerequisites'].append(dict(id=doc['id'], original_manifest_sha256=before,
                snapshot=str(dest.relative_to(ROOT)), relevant_unchanged_inputs={n:h for n,h in relevant.items() if n not in changes},
                reviewed_changed_inputs=changes,
                reuse='Historical owning scope retained with exact pre-edit snapshots for any declared transport changes; changed runtime/transport contracts and all affected ordinary race methods execute fresh below. Unchanged actual dependencies remain hash-checked. Full historical execution or canonical integrity is not inferred.'))

        ref = ROOT/'evidence/P06/archive-runs/20261020T044240.680458Z/build-a/report.json'
        prior = json.loads(ref.read_text())
        archive = ref.parent/'archive/basemap.mbtiles'
        if prior['status'] != 'passed' or sha(archive) != prior['archive']['sha256']:
            raise ValueError('Unverified retained tiny archive')
        for n, h in prior['inputs_sha256'].items():
            if sha(ROOT/n) != h:
                raise ValueError('Changed archive provenance '+n)
            observe(ROOT/n)
        observe(ref)
        observe(archive)
        revision, tiles = module('release_tile_pack', PACK).pack(archive, ROOT/'pipelines/basemap/schema.v1.json', runtime/'snapshot')
        module('release_tile_assets', BUILD).build(runtime/'assets')
        # S2 changes actual style bytes, not just the URL/release name. Reuse the
        # existing immutable font/glyph/tile build and retain the exact derivative.
        shutil.copytree(runtime/'assets', runtime/'assets-green')
        green_style = runtime/'assets-green/styles/streets.json'
        style = json.loads(green_style.read_text())
        style['name'] = 'MapsService green streets'
        green_style.write_text(json.dumps(style, indent=2, ensure_ascii=False)+'\n')
        green_manifest = runtime/'assets-green/manifest.json'
        manifest = json.loads(green_manifest.read_text())
        manifest['files']['styles/streets.json']['sha256'] = sha(green_style)
        green_manifest.write_text(json.dumps(manifest, indent=2, sort_keys=True)+'\n')
        expected = [dict(Path=f'{z}/{x}/{y}', Base64=base64.b64encode(gzip.decompress(blob)).decode()) for z, x, y, blob in tiles]
        (runtime/'expected-tiles.json').write_text(json.dumps(expected)+'\n')
        for directory in ['snapshot', 'assets', 'assets-green']:
            shutil.copytree(runtime/directory, out/'fixtures'/directory)
        shutil.copyfile(runtime/'expected-tiles.json', out/'fixtures/expected-tiles.json')
        report['archive_revision'] = revision
        report['expected_tile_count'] = len(tiles)

        endpoint, _ = call('local-docker', ['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://'):
            raise ValueError('Local Docker required')
        pins = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())
        image = pins['images']['martin']['platforms']['linux/arm64']
        report['martin_image'] = image
        with socket.socket() as listener:
            listener.bind(('127.0.0.1', 0))
            port = listener.getsockname()[1]
        argv = ['docker', 'run', '--detach', '--name', name, '--label', 'mapsservice.release.tiles.run='+stamp,
                '--pull', 'never', '--platform', 'linux/arm64', '--read-only', '--memory', '256m',
                '--memory-swap', '256m', '--cpus', '1', '--pids-limit', '96', '--cap-drop', 'ALL',
                '--security-opt', 'no-new-privileges:true', '--publish', f'127.0.0.1:{port}:3000',
                '--mount', 'type=bind,src='+str(runtime/'snapshot')+',dst=/snapshot,readonly',
                image, '--workers', '2', '--cache-size', '16', '/snapshot/basemap.mbtiles']
        raw, _ = call('start-martin', argv)
        container_id = raw.strip()
        if len(container_id) != 64 or any(c not in '0123456789abcdef' for c in container_id):
            raise ValueError('Invalid created container identity')
        martin = f'http://127.0.0.1:{port}'
        for _ in range(60):
            try:
                with urllib.request.urlopen(martin+'/catalog', timeout=1) as response:
                    if response.status == 200:
                        break
            except OSError:
                pass
            time.sleep(.15)
        else:
            raise RuntimeError('Bounded native readiness failed')
        regression_argv = [str(x) for x in [go, 'test', '-race', '-count=1', '-json', '-timeout', '60s',
                            *['./internal/'+p for p in PACKAGES[1:]]]]
        if args.reuse_regressions:
            previous = args.reuse_regressions.resolve()
            previous.relative_to(ROOT/'evidence/P13/tile-adapter-runs')
            prior = json.loads(previous.read_text())
            excluded = {'scripts/releasetiles/probe.py', 'internal/releasetiles/native_integration_test.go'}
            if prior.get('status') != 'passed' or not prior.get('scoped-race_passed'):
                raise ValueError('Unpassed regression reuse')
            for n, h in report['inputs_sha256'].items():
                if n not in excluded and prior['inputs_sha256'].get(n) != h:
                    raise ValueError('Current regression dependency not reusable '+n)
            for n, h in prior['inputs_sha256'].items():
                if n not in excluded and sha(ROOT/n) != h:
                    raise ValueError('Prior regression dependency changed '+n)
            for n, h in prior['artifacts_sha256'].items():
                if sha(previous.parent/n) != h:
                    raise ValueError('Prior regression artifact changed '+n)
            command = next(c for c in prior['commands'] if c['name'] == 'scoped-race')
            if command['argv'] != regression_argv or command['exit_code'] != 0:
                raise ValueError('Different or failed regression command')
            for suffix in ['stdout', 'stderr']:
                shutil.copyfile(previous.parent/('scoped-race.'+suffix), out/('scoped-race.'+suffix))
            shutil.copyfile(previous, out/'reused-regression-report.json')
            report['regression_reuse'] = dict(original_report=str(previous.relative_to(ROOT)), sha256=sha(previous),
                original_command=command, changed_inputs_outside_regression_scope=sorted(excluded),
                tests_executed_again=0, scope='Only unchanged four-package ordinary race inventory; the new adapter integration suite is fresh below.')
        else:
            call('scoped-race', regression_argv, timeout=90)
        native_env = dict(MAPS_RELEASE_TILES_FIXTURE='owned-disposable', MAPS_RELEASE_TILES_MAP=str(runtime/'snapshot'),
                          MAPS_RELEASE_TILES_ASSETS=str(runtime/'assets'), MAPS_RELEASE_TILES_MARTIN=martin,
                          MAPS_RELEASE_TILES_GREEN_ASSETS=str(runtime/'assets-green'),
                          MAPS_RELEASE_TILES_EXPECTED=str(runtime/'expected-tiles.json'))
        call('native-adapter', [go, 'test', '-tags', 'integration', '-race', '-count=1', '-json', '-timeout', '90s',
                                './internal/releasetiles'], timeout=110, extra=native_env)
        call('vet', [go, 'vet', '-tags', 'integration', './internal/releasetiles'])
        for key in ['scoped-race', 'native-adapter']:
            events = [json.loads(line) for line in (out/(key+'.stdout')).read_text().splitlines() if line.startswith('{')]
            if any(e['Action'] in ['fail', 'skip'] for e in events):
                raise ValueError('Unexpected failure/skip in '+key)
            report[key+'_passed'] = [e['Package']+'/'+e['Test'] for e in events if e['Action'] == 'pass' and e.get('Test') and '/' not in e['Test']]
            if not report[key+'_passed']:
                raise ValueError('Zero-test result '+key)
        report['cases_passed'] = [e['Test'] for e in events if e['Action'] == 'pass' and e.get('Test')]
        report['status'] = 'passed'
    except Exception as exc:
        report['errors'].append(type(exc).__name__+': '+str(exc))
    finally:
        if container_id:
            try:
                raw, _ = call('verify-owned-container', ['docker', 'inspect', '--format', '{{.Id}} {{index .Config.Labels "mapsservice.release.tiles.run"}}', container_id])
                if raw.strip() != container_id+' '+stamp:
                    raise ValueError('Owned container identity/label mismatch')
                call('martin-logs', ['docker', 'logs', container_id], check=False)
                call('remove-owned-container', ['docker', 'rm', '--force', container_id])
            except Exception as exc:
                report['status'] = 'failed'
                report['errors'].append('Cleanup '+str(exc))
        changed = [n for n, h in report['inputs_sha256'].items() if not (ROOT/n).is_file() or sha(ROOT/n) != h]
        if report['logging_failures']:
            report['status'] = 'failed'
            report['errors'].append('Diagnostic sink failed; owned cleanup retained')
        if changed:
            report['status'] = 'failed'
            report['errors'].append('Changed actual inputs: '+str(changed))
        current_checkpoint = json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
        current_state = json.loads((ROOT/'execution/STATE.json').read_text())
        report['preservation'] = dict(originals_sha256=originals,
            originals_unchanged=all(sha(ROOT/n) == h for n, h in originals.items()),
            original_scenarios_unchanged=state_before['scenarios'] == current_state['scenarios'],
            active_unchanged=all(current_checkpoint[k] == v for k, v in active.items()))
        if not all(report['preservation'][k] for k in ['originals_unchanged', 'original_scenarios_unchanged', 'active_unchanged']):
            report['status'] = 'failed'
            report['errors'].append('Preservation mismatch; inspect concurrent changes')
        for n in report['inputs_sha256']:
            if n.endswith(('.go', '.py')) and not n.startswith('.tools/'):
                dest = out/'source'/(n+'.snapshot')
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT/n, dest)
        report.update(finished_at_utc=now(), duration_seconds=round(time.monotonic()-started, 3),
                      command=[sys.executable, 'scripts/releasetiles/probe.py', *sys.argv[1:]], runtime=str(runtime.relative_to(ROOT)))
        report['artifacts_sha256'] = {str(p.relative_to(out)): sha(p) for p in out.rglob('*') if p.is_file()}
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
        if report['status'] == 'passed':
            artifacts = {**report['artifacts_sha256'], 'report.json': sha(out/'report.json')}
            proof = dict(schema_version=1, id='P13-W03-tile-adapter', status='passed',
                scope=report['scope'], command=report['command'],
                started_at_utc=report['started_at_utc'], finished_at_utc=report['finished_at_utc'],
                inputs_sha256=report['inputs_sha256'],
                artifacts=[dict(path=str((out/n).relative_to(ROOT)), sha256=h) for n, h in sorted(artifacts.items())],
                limitations=['Independent additive backend slice; canonical P13-W03/tracker/scenario acceptance is unchanged.',
                    'Graph/search/registry are synthetic composition fixtures. No rendered journey or actual source/India/device/operator/production acceptance.',
                    'Existing pool transport is bounded identity GET/HEAD; PMTiles ranges, compression/CORS and product mounting remain open.',
                    'Full broad prerequisite integrity may drift during concurrent route/web work; only the recorded exact backend dependency overlap is reused.'])
            (out/'manifest.json').write_text(json.dumps(proof, indent=2)+'\n')
    print(json.dumps(dict(status=report['status'], report=str((out/'report.json').relative_to(ROOT)),
                          duration_seconds=report['duration_seconds'], errors=report['errors']), indent=2))
    return int(report['status'] != 'passed')


if __name__ == '__main__':
    raise SystemExit(main())

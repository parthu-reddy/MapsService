#!/usr/bin/env python3
"""Run only the distinct tiny national-search worker/native-restore inventory."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/dev'))
from owned_process import run, install_cancellation


def sha(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore-fixture', type=Path, help='Selective restore-only retry of an exact retained tiny output; no reimport')
    args = parser.parse_args()
    out = ROOT/'evidence/P04/national-search-native'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out.mkdir(parents=True)
    native = out/'native'
    native.mkdir()
    sources = [Path(__file__).resolve(), *sorted((ROOT/'internal/nationaltiles').glob('*.go')),
               ROOT/'internal/nationaltiles/search-native.sh', ROOT/'pipelines/national-search/nominatim.json',
               *sorted((ROOT/'internal/nativeosm/pb').glob('*.go')), ROOT/'go.mod', ROOT/'go.sum',
               ROOT/'scripts/dev/owned_process.py']
    hashes = {str(path.relative_to(ROOT)): sha(path) for path in sources}
    for path in sources:
        snapshot = out/'sources'/(str(path.relative_to(ROOT))+'.snapshot')
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_bytes(path.read_bytes())
    planned = {'scope': 'Tiny synthetic search worker and new-cluster dump restore; no country import/admission',
               'cases': ['success + 2 independent source queries + restore + query role denial + no-clobber',
                         'file quota', 'observed native import cancellation'],
               'reuse': 'Existing independent PBF with explicit source object versions; fixed installed image. No unchanged basemap/routing/browser suite repeated.',
               'expected_seconds': 90, 'maximum_supervisor_seconds': 600,
               'native_memory_bytes': 2147483648, 'native_cpus': 1,
               'native_restore_scratch_bytes': 536870912, 'inputs_sha256': hashes,
               'production_ready': False}
    (out/'preflight.json').write_text(json.dumps(planned, indent=2)+'\n')
    report = {'status': 'running', 'operation':'national_search_native_verification', 'run_id':out.name, 'stage':'native_suite', 'scope': planned['scope'], 'inputs_sha256': hashes,
              'started_at_utc': dt.datetime.now(dt.timezone.utc).isoformat(), 'production_ready': False}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOMAXPROCS='2',
               GOFLAGS='-mod=readonly -p=2', GOCACHE=str(ROOT/'.tools/go-cache'),
               GOPATH=str(ROOT/'.tools/go-path'), MAPS_NATIONAL_NATIVE_OUTPUT=str(native))
    argv = [str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go'), 'test', '-tags', 'integration',
            '-race', '-count=1', '-v', '-run', '^TestNativeSearchRecipeAndSharedOwnedCleanup$', './internal/nationaltiles']
    if args.restore_fixture:
        fixture = args.restore_fixture.absolute()
        if fixture.resolve() != fixture or not fixture.is_relative_to(ROOT/'evidence/P04/national-search-native'):
            raise ValueError('RETAINED_FIXTURE_REQUIRED')
        env['MAPS_SEARCH_RESTORE_FIXTURE'] = str(fixture)
        argv[-2] = '^TestNativeSearchRestoreFromRetainedOutput$'
        planned.update(cases=['read-only restored original snapshot/new cluster/source-node forward+reverse/query-role denial'],
                       reuse='Exact prior tiny successful import and dump; first failed parent retained. No native import/quota/cancel repetition.',
                       expected_seconds=15, retained_fixture_sha256={str(fixture/name):sha(fixture/name) for name in ['build.json','index.dump','native-proof.json','search.json']})
        (out/'preflight.json').write_text(json.dumps(planned, indent=2)+'\n')
    started = time.monotonic()
    install_cancellation()
    try:
        # Serialise heavy native work: no new country fixture while any other
        # labelled country builder is running. This is a preflight observation,
        # not a cross-process reservation or authority to stop another job.
        active = run(['docker', 'ps', '--filter', 'label=mapsservice.national.job', '--format', '{{.Names}}'], cwd=ROOT, timeout=10)
        if active.returncode or active.stdout.strip():
            report.update(status='blocked_running_native_builder', exit_code=2)
        else:
            report['argv'] = argv
            with (out/'native.stdout').open('w') as stdout, (out/'native.stderr').open('w') as stderr:
                result = run(argv, cwd=ROOT, env=env, timeout=600, grace=30, stdout=stdout, stderr=stderr)
            report.update(status='passed' if result.returncode == 0 else 'failed', exit_code=result.returncode)
    except subprocess.TimeoutExpired:
        report.update(status='failed', cause='CANCELLED_OR_DEADLINE', exit_code=124)
    except BaseException:
        report.update(status='interrupted', cause='SUPERVISOR_INTERRUPTED', exit_code=130)
    finally:
        # Parent TERM can end Go tests before their defers. Reconcile only the
        # three exact pin files below this runner's newly created native root.
        cleanup = []
        for variant in ['success', 'quota', 'cancel']:
            pins = native/('search-'+variant)/'pins.json'
            if pins.is_file() and not pins.is_symlink():
                identity = json.loads(pins.read_text()).get('run_id', '')
                if len(identity) == 32 and all(c in '0123456789abcdef' for c in identity):
                    cleanup.append(('mapsservice.national.job', 'maps-national-'+identity))
        restore_id = hashlib.sha256(str(args.restore_fixture.absolute() if args.restore_fixture else native/'search-success').encode()).hexdigest()[:16]
        cleanup.append(('mapsservice.search.restore', 'maps-search-restore-'+restore_id))
        for label, name in cleanup:
            try:
                check = run(['docker', 'inspect', '--format', '{{index .Config.Labels "'+label+'"}}', name], cwd=ROOT, timeout=10)
                if check.returncode == 0 and check.stdout.strip() == name:
                    removed = run(['docker', 'rm', '--force', name], cwd=ROOT, timeout=15)
                    if removed.returncode:
                        report.update(status='failed', cause='OWNED_CLEANUP_FAILED', exit_code=1)
                elif check.returncode == 0:
                    report.update(status='failed', cause='OWNERSHIP_CHANGED', exit_code=1)
            except BaseException:
                report.update(status='failed', cause='OWNED_CLEANUP_FAILED', exit_code=1)
        # Keep failed DB scratch and the successful custom dump/source/native
        # proof; the native success path removes only its checked disposable DB.
        report.update(elapsed_seconds=time.monotonic()-started, finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        report['artifacts_sha256'] = {path.name: sha(path) for path in out.iterdir() if path.is_file() and path.name != 'report.json'}
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'status': report['status'], 'operation':report['operation'], 'run_id':report['run_id'], 'stage':report['stage'], 'cause':report.get('cause','none'), 'report': str((out/'report.json').relative_to(ROOT)), 'elapsed_seconds': report['elapsed_seconds']}))
    return report.get('exit_code', 1)


if __name__ == '__main__':
    raise SystemExit(main())

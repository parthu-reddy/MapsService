#!/usr/bin/env python3
"""Complete the bounded, explicitly approved actual-local search lifecycle.

Reuse the existing native engine script and Go regional application. Never
activate a release or edit the retained source/index, serving preview or Java.
"""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/dev'), str(ROOT/'scripts/testing')]
from owned_process import run as owned_run, install_cancellation
from go_closure import project_inputs
from native_bridge import NativeBridge

SOURCE_SHA = '301c12cfd54b2865143d9d1e2a1f60520706b654148d9ba21ae2cbe4ea8d6ac1'
DUMP_SHA = '2c2862ed7ada6bd6f102d64979446e303a98ee19dfcc0c7460fb6536f1278b7c'
IMAGE = 'mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'
BUNDLE = ROOT/'.tools/regional/bengaluru/v1'
DECISION = ROOT/'phased-plan/04_MapAndSpatialFeatures/OG15_LocationSearchAndPOIs/HumanResponsibility/resources/local-search-source-use-decision-2026-11-02.json'
PRIOR = ROOT/'evidence/P04/actual-region-runs/20261025T184845.955377Z/report.json'
LABEL = 'mapsservice.actual-local-search.run'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--case-review', type=Path, help='Approved frozen four-case decision; enables native and rendered P11-T004 acceptance')
    parser.add_argument('--reuse-lifecycle', type=Path, help='Exact-current completed native lifecycle from an enclosing browser-discovery failure')
    args = parser.parse_args()
    out = args.output.resolve()
    if not out.is_relative_to(ROOT/'evidence'):
        parser.error('new output must be inside evidence/')
    out.mkdir(parents=True, exist_ok=False)
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    runtime = ROOT/'.tools/P11/actual-local'/stamp
    runtime.mkdir(parents=True)
    owner = 'maps-local-search-'+secrets.token_hex(5)
    network = owner+'-internal'
    names, app, bridges = [], None, []
    network_created = False
    started = time.monotonic()
    go = ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly',
               GOMAXPROCS='2', GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'))
    report = dict(status='running', started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  operation='actual_local_search', run_id=stamp, commands=[], errors=[],
                  inputs_sha256={}, cases_passed=[], queries=[], production_ready=False,
                  source_admission_scope='explicit user-approved bounded local OSM/search tests only',
                  source_sha256=SOURCE_SHA, saved_index_sha256=DUMP_SHA,
                  budget=dict(memory_per_native=2<<30, maximum_simultaneous_native=2,
                              readonly_graph_memory=512<<20,
                              maximum_working_bytes=4<<30, minimum_free_bytes=8<<30,
                              candidate_deadline_seconds=180),
                  scope='Original P11-T001 bounded actual-source local import/last-good lifecycle, compiled Go query provenance and isolated native egress. No national, production, private identity, relevance-corpus or P11-T004 acceptance.')

    def save():
        report['elapsed_seconds'] = time.monotonic()-started
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')

    def call(stage, argv, *, required=True, timeout=60, custom=None):
        at = time.monotonic()
        code, stdout, stderr = 124, '', 'bounded command deadline'
        try:
            result = owned_run([str(x) for x in argv], cwd=ROOT, env=custom or env,
                               timeout=timeout, grace=5)
            code, stdout, stderr = result.returncode, result.stdout, result.stderr
        except subprocess.TimeoutExpired as error:
            stdout = error.stdout or ''
            if isinstance(stdout, bytes):
                stdout = stdout.decode(errors='replace')
        n = len(report['commands'])
        (out/f'{n}-{stage}.stdout').write_text(stdout)
        (out/f'{n}-{stage}.stderr').write_text(stderr)
        report['commands'].append(dict(operation='actual_local_search', stage=stage,
                                       run_id=stamp, argv=[str(x) for x in argv],
                                       exit_code=code, elapsed_seconds=time.monotonic()-at,
                                       error_kind='none' if code == 0 else 'deadline' if code == 124 else 'command_failed'))
        save()
        if required and code:
            raise ValueError(stage+'_failed')
        return stdout, code

    def native(stage, name, argv, **kwargs):
        return call(stage, ['docker', 'exec', name, *argv], **kwargs)

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def request(url, stage, expected=200):
        at = time.monotonic()
        try:
            response = opener.open(url, timeout=8)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read((2<<20)+1)
            assert len(raw) <= 2<<20, 'public_response_budget'
            value = json.loads(raw) if raw else None
            n = len(report['queries'])
            path = out/f'http-{n}.json'
            path.write_text(json.dumps(dict(stage=stage, url=url, status=response.status,
                                            headers=dict(response.headers), response=value), indent=2)+'\n')
            report['queries'].append(dict(stage=stage, status=response.status,
                                           elapsed_seconds=time.monotonic()-at,
                                           path=str(path.relative_to(out))))
            assert response.status == expected, 'unexpected_public_status:'+stage
            return value

    def check_budget(name):
        raw, _ = native('native-budget', name, ['sh', '-c',
            'cat /sys/fs/cgroup/memory.peak; du -sb /var/lib/postgresql /nominatim'])
        lines = raw.splitlines()
        peak = int(lines[0])
        size = sum(int(line.split()[0]) for line in lines[1:])
        report.setdefault('resource_observations', []).append(dict(name=name, peak_bytes=peak, disk_bytes=size,
                                                                   free_bytes=shutil.disk_usage(ROOT).free))
        assert peak <= 2<<30 and size <= 2<<30 and shutil.disk_usage(ROOT).free >= 8<<30, 'native_resource_gate'
        return size

    def start_native(suffix, candidate, mode, expose=False):
        name = owner+'-'+suffix
        names.append(name)
        arguments = ['docker', 'create', '--name', name, '--label', LABEL+'='+stamp,
                     '--pull', 'never', '--platform', 'linux/arm64', '--network', 'none',
                     '--memory', '2g', '--memory-swap', '2g', '--cpus', '1', '--pids-limit', '256',
                     '--shm-size', '128m', '--security-opt', 'no-new-privileges:true',
                     '--env', 'MAPS_SEARCH_FIXTURE=owned-disposable',
                     '--mount', f'type=bind,src={candidate},dst=/candidate,readonly',
                     '--mount', f'type=bind,src={runtime}/native.sh,dst=/native.sh,readonly']
        call('create-'+suffix, arguments+['--entrypoint', '/bin/bash', IMAGE, '/native.sh', mode])
        call('start-'+suffix, ['docker', 'start', name])
        return name, None

    def ready(name):
        raw, code = native('native-readiness', name, ['python3', '-c',
            "import json,urllib.request;v=json.load(urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=1));assert v['status']==0;print(json.dumps(v))"],
            required=False, timeout=5)
        return code == 0

    install_cancellation()
    try:
        decision_raw = DECISION.read_bytes()
        decision = json.loads(decision_raw)
        assert decision['status'] == 'approved_bounded_local_use' and decision['exact_user_reply'] == 'Approve bounded local OSM/search use'
        assert decision['source_sha256'] == SOURCE_SHA and decision['saved_index_sha256'] == DUMP_SHA and decision['production_admitted'] is False
        assert sha(ROOT/decision['proposal_path']) == decision['proposal_sha256'] and sha(ROOT/decision['review_path']) == decision['review_sha256']
        assert shutil.disk_usage(ROOT).free >= 10<<30, 'preflight_free_reserve'
        assert sha(BUNDLE/'search/source.osm.pbf') == SOURCE_SHA and sha(BUNDLE/'search/index.dump') == DUMP_SHA
        context, _ = call('local-docker-context', ['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'])
        assert context.strip().startswith('unix://') and not env.get('DOCKER_HOST') and not env.get('DOCKER_CONTEXT')
        sources = [Path(__file__), DECISION, ROOT/decision['proposal_path'], ROOT/decision['review_path'],
                   ROOT/'scripts/searchindex/native.sh', ROOT/'scripts/dev/owned_process.py',
                   ROOT/'scripts/technology/real_region_native.py',
                   ROOT/'config/technology/P02-candidates.json',
                   ROOT/'scripts/searchindex/native_bridge.py',
                   ROOT/'go.mod', ROOT/'go.sum', ROOT/'config/searchindex/candidate-v1.json',
                   go, PRIOR, PRIOR.parent/'oracle.json', BUNDLE/'manifest.json']
        reviewed_cases = None
        if args.case_review:
            case_decision_path = args.case_review.resolve()
            assert case_decision_path.is_relative_to(ROOT)
            case_decision = json.loads(case_decision_path.read_text())
            assert case_decision['status'] == 'approved_four_bounded_local_expectations' and case_decision['exact_user_reply'] == 'Approve these four local expectations'
            case_path = ROOT/case_decision['proposal_path']
            assert sha(case_path) == case_decision['proposal_sha256'] and case_decision['source_sha256'] == SOURCE_SHA
            reviewed_cases = json.loads(case_path.read_text())
            source_records_path = ROOT/reviewed_cases['source_records']['path']
            assert sha(source_records_path) == reviewed_cases['source_records']['sha256']
            sources += [case_decision_path, case_path, source_records_path,
                        ROOT/'tests/e2e/regional/functional.spec.ts', ROOT/'tests/e2e/regional.config.ts',
                        ROOT/'tests/e2e/releasepool/workspace-fixture.ts', ROOT/'tests/e2e/playwright.config.ts',
                        ROOT/'tests/e2e/package-lock.json', ROOT/'scripts/testing/browser_inventory.py',
                        ROOT/'apps/web/package.json', ROOT/'apps/web/package-lock.json', ROOT/'apps/web/vite.config.ts']
            sources += [p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()]
        sources += project_inputs(ROOT, go, env, ['./cmd/maps-release'], report)
        manifest = json.loads((BUNDLE/'manifest.json').read_text())
        sources += [BUNDLE/name for name in manifest['files_sha256']]
        sources = sorted(set(sources))
        for path in sources:
            report['inputs_sha256'][str(path.relative_to(ROOT))] = sha(path)
            relative = path.relative_to(ROOT)
            if relative.parts[0] not in {'.tools', 'data', 'evidence'}:
                snapshot = out/'sources'/(str(relative)+'.snapshot')
                snapshot.parent.mkdir(parents=True, exist_ok=True)
                snapshot.write_bytes(path.read_bytes())
        for name, want in manifest['files_sha256'].items():
            assert report['inputs_sha256'][str((BUNDLE/name).relative_to(ROOT))] == want, 'bundle_input_drift'
        call('build-current-application', [go, 'build', '-trimpath', '-buildvcs=false', '-o', runtime/'maps-release', './cmd/maps-release'], timeout=120)
        report['application_binary_sha256'] = sha(runtime/'maps-release')
        # Preserve the original bundle. The isolated copy adds only the reviewed
        # lineage date; every underlying source, graph, tile and index hash stays.
        fixture_bundle = runtime/'bundle'
        shutil.copytree(BUNDLE, fixture_bundle)
        fixture_manifest = dict(manifest, source_effective_at=decision['source_effective_at'])
        (fixture_bundle/'manifest.json').write_text(json.dumps(fixture_manifest, indent=2)+'\n')
        (out/'fixture-manifest.json').write_bytes((fixture_bundle/'manifest.json').read_bytes())
        report['fixture_manifest_sha256'] = sha(fixture_bundle/'manifest.json')
        web_dir = ROOT/'.tools/regional/functional-map/web'
        if reviewed_cases:
            web_dir = runtime/'web'
            call('build-reviewed-root-web', ['npm', '--prefix', 'apps/web', 'run', 'build', '--', '--outDir', web_dir], timeout=120,
                 custom=dict(env, MAPS_PUBLIC_BASE='/'))
        script = (ROOT/'scripts/searchindex/native.sh').read_text().replace('/candidate/source.osm', '/candidate/source.osm.pbf').replace('127.0.0.1:8080', '0.0.0.0:8080')
        (runtime/'native.sh').write_text(script)
        notice = (BUNDLE/'assets/ATTRIBUTION.txt').read_text()+'\nOpen Database License 1.0: https://opendatacommons.org/licenses/odbl/1-0/\nBounded local tests only; source effective 2026-10-18T20:25:06Z.\n'
        (out/'source-use-notice.txt').write_text(notice)
        for suffix in ['last-good', 'candidate', 'invalid']:
            target = runtime/suffix
            target.mkdir()
            (target/'ATTRIBUTION.txt').write_text(notice)
            if suffix == 'last-good':
                shutil.copyfile(BUNDLE/'search/index.dump', target/'index.dump')
            raw_path = BUNDLE/'search/source.osm.pbf'
            if suffix == 'invalid':
                (target/'source.osm.pbf').write_bytes(raw_path.read_bytes()[:32])
            else:
                shutil.copyfile(raw_path, target/'source.osm.pbf')
        last_good, _ = start_native('last-good', runtime/'last-good', 'restore')
        until = time.monotonic()+90
        while not ready(last_good):
            assert time.monotonic() < until, 'last_good_restore_deadline'
            time.sleep(.5)
        report['last_good_database_before'], _ = native('last-good-identity-before', last_good, ['runuser', '-u', 'nominatim', '--', 'psql', '-At', 'nominatim', '-c', 'SELECT system_identifier FROM pg_control_system(); SELECT count(*),sum(osm_id::numeric) FROM placex;'])
        check_budget(last_good)
        search_bridge = NativeBridge(last_good, 8080)
        bridges.append(search_bridge)
        # An isolated 512MiB read-only graph reuses retained tiles. It never
        # restarts or borrows authority from a pre-existing serving process.
        app_port = port()
        graph_port = port()
        config = dict(version=1, mode='regional_development', listen=f'127.0.0.1:{app_port}',
                      public_url=f'http://127.0.0.1:{app_port}/',
                      web_directory=str(web_dir),
                      regional=dict(directory=str(fixture_bundle), manifest_sha256=sha(fixture_bundle/'manifest.json'),
                                    graph_url=f'http://127.0.0.1:{graph_port}', search_url=search_bridge.url))
        (runtime/'config.json').write_text(json.dumps(config, indent=2)+'\n')
        _, rejected = call('unavailable-graph-startup', [runtime/'maps-release'], required=False, timeout=15,
                           custom=dict(env, MAPS_RELEASE_CONFIG=str(runtime/'config.json')))
        failure_log = (out/f'{len(report["commands"])-1}-unavailable-graph-startup.stderr').read_text()
        assert rejected == 1 and 'panic:' not in failure_log and 'regional_startup_failed' in failure_log and 'native_graph' in failure_log, 'graph_failure_cleanup_must_return_without_panic'
        report['cases_passed'].append('UnavailableGraphStartupReturnsSafeFailureWithoutCleanupPanic')
        graph_name = owner+'-graph'
        names.append(graph_name)
        graph_image = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        call('create-readonly-graph', ['docker', 'create', '--name', graph_name, '--label', LABEL+'='+stamp,
             '--pull', 'never', '--network', 'none', '--read-only', '--memory', '512m', '--memory-swap', '512m',
             '--cpus', '1', '--pids-limit', '128', '--tmpfs', '/tmp:rw,size=64m',
             '--mount', f'type=bind,src={BUNDLE}/graph,dst=/output,readonly',
             '--entrypoint', 'valhalla_service', graph_image, '/output/valhalla.json', '1'])
        call('start-readonly-graph', ['docker', 'start', graph_name])
        graph_bridge = NativeBridge(graph_name, 8002)
        bridges.append(graph_bridge)
        config['regional']['graph_url'] = graph_bridge.url
        (runtime/'config.json').write_text(json.dumps(config, indent=2)+'\n')
        until = time.monotonic()+30
        while True:
            try:
                with opener.open(graph_bridge.url+'/status', timeout=5) as response:
                    assert response.status == 200
                break
            except OSError:
                assert time.monotonic() < until, 'owned_graph_readiness_deadline'
                time.sleep(.2)
        with (out/'application.log').open('w') as log:
            app = subprocess.Popen([str(runtime/'maps-release')], cwd=ROOT, env=dict(env, MAPS_RELEASE_CONFIG=str(runtime/'config.json')), stdout=log, stderr=log, start_new_session=True)
        base = f'http://127.0.0.1:{app_port}'
        until = time.monotonic()+60
        while True:
            assert app.poll() is None and time.monotonic() < until, 'application_readiness_deadline'
            try:
                request(base+'/readyz', 'application-readiness', 204)
                break
            except OSError:
                time.sleep(.2)
        pin = request(base+'/api/v1/release/v1/context', 'owned-release-context')
        search_path = pin['services']['search']
        if not search_path.startswith('/'):
            assert search_path.startswith(base+'/')
            search_path = search_path[len(base):]
        assert pin['synthetic'] is False
        options = request(base+'/api/v1/release/bootstrap', 'owned-search-capabilities')['search_options']
        assert options['scope'] == 'regional_development' and options['search_kind'] == 'regional_geocoder' and options['production_admitted'] is False
        assert options['search_source']['source_sha256'] == SOURCE_SHA and options['search_source']['bounds'] == manifest['bounds']
        assert options['search_source']['source_effective_at'] == decision['source_effective_at']
        expected = json.loads(PRIOR.read_text())['search']['canaries']
        before = {}

        def query_canary(row, stage, fixed=False):
            result = request(base+search_path+'features/osm:node:'+str(row['osm_id'])+'?lang=en', stage)
            release = result['release']
            assert release['source_sha256'] == SOURCE_SHA and release['production_admitted'] is False
            assert release['source_effective_at'] == decision['source_effective_at']
            assert release['index_release'].startswith('sha256:') and result['exhaustive'] is False
            match = [f for f in result['features'] if f['id'] == 'osm:node:'+str(row['osm_id'])]
            assert len(match) == 1 and match[0]['name'] == row['name']
            assert match[0]['geometry']['coordinates'] == [row['lon'], row['lat']] and match[0]['supported_coverage'] is True
            if fixed:
                assert result == before[row['osm_id']], 'last_good_response_changed'
            return result

        for row in expected:
            before[row['osm_id']] = query_canary(row, 'last-good-before')
        forward = request(base+search_path+'search?'+urllib.parse.urlencode(dict(q='Shanti Hospital', limit=10, lang='en')), 'last-good-forward-source-query')
        assert any(f['id'] == 'osm:node:303924572' for f in forward['features']), 'unambiguous_forward_source_canary_missing'
        report['owned_response_context'] = before[expected[0]['osm_id']]['release']
        report['actual_coverage_bounds'] = manifest['bounds']
        report['cases_passed'].append('ActualSourcePinnedOwnedGoQueriesAndRegionalCapabilities')
        lifecycle_reused = False
        if args.reuse_lifecycle:
            prior_path = args.reuse_lifecycle.resolve()
            assert prior_path.is_relative_to(ROOT/'evidence'), 'reuse_path_outside_evidence'
            prior = json.loads(prior_path.read_text())
            required = ['FreshActualCandidateImportDoesNotMutateLastGood', 'ObservedInvalidNativeImportLeavesSameLastGoodDatabaseAndAnswers',
                        'NativeInternalOrNoNetworkAndOwnedLoopbackOnlyApplicationDependencies']
            assert prior['errors'] == ['discover-reviewed-root_failed'] and all(c in prior['cases_passed'] for c in required), 'incomplete_native_reuse'
            assert prior['last_good_database_before'] == prior['last_good_database_after'], 'native_reuse_identity_mismatch'
            assert prior['source_sha256'] == SOURCE_SHA and prior['saved_index_sha256'] == DUMP_SHA
            wrapper = str(Path(__file__).relative_to(ROOT))
            for name, want in prior['inputs_sha256'].items():
                if name in {wrapper, 'tests/e2e/regional/functional.spec.ts', 'scripts/searchindex/native_bridge.py', 'apps/web/src/map/Workspace.tsx'}:
                    frozen = prior_path.parent/'sources'/(name+'.snapshot')
                    assert sha(frozen) == want
                    report['inputs_sha256'][str(frozen.relative_to(ROOT))] = want
                else:
                    assert sha(ROOT/name) == want, 'native_reuse_input_drift:'+name
            for name, want in prior['artifacts_sha256'].items():
                assert sha(prior_path.parent/name) == want, 'native_reuse_artifact_drift'
            report['inputs_sha256'][str(prior_path.relative_to(ROOT))] = sha(prior_path)
            report['native_lifecycle_reuse'] = dict(path=str(prior_path.relative_to(ROOT)), sha256=sha(prior_path),
                original_overall_status=prior['status'], original_enclosing_error=prior['errors'],
                completed_cases=required, candidate_import_seconds=prior['candidate_import_seconds'],
                injected_failure=prior['injected_failure'], all_native_data_toolchain_and_Go_inputs_match=True,
                distinction='Only completed native assertions reused; original zero-test discovery failure remains failed. Fresh Go response/rendered checks run separately.')
            report['cases_passed'] += required
            lifecycle_reused = True
        if not lifecycle_reused:
            candidate, _ = start_native('candidate', runtime/'candidate', 'import')
            at = time.monotonic()
            rounds = 0
            while not ready(candidate):
                assert time.monotonic()-at < 180, 'candidate_import_deadline'
                state, _ = call('candidate-state', ['docker', 'inspect', '--format', '{{json .State}}', candidate])
                assert json.loads(state)['Running'] and not json.loads(state)['OOMKilled'], 'candidate_import_failed'
                query_canary(expected[rounds % len(expected)], 'last-good-during-candidate', True)
                rounds += 1
                if rounds % 5 == 0:
                    assert check_budget(last_good)+check_budget(candidate) <= 4<<30, 'combined_disk_gate'
                time.sleep(.5)
            report['candidate_import_seconds'] = time.monotonic()-at
            report['last_good_query_rounds_during_import'] = rounds
            check_budget(candidate)
            oracle = json.loads((PRIOR.parent/'oracle.json').read_text())
            (out/'original-source-canaries.json').write_text(json.dumps(oracle, indent=2)+'\n')
            call('copy-source-canaries', ['docker', 'cp', str(out/'original-source-canaries.json'), candidate+':/oracle.json'])
            # Bank names are not unique within the regional top50. Retain all three
            # original point/name assertions with independently source-centred boxes,
            # rather than assuming a particular branch must rank in a broad cutoff.
            source_check = """import json,urllib.request,urllib.parse
    rows=json.load(open('/oracle.json'))['canaries'];result=[]
    for row in rows:
     root='http://127.0.0.1:8080'
     values=json.load(urllib.request.urlopen(root+'/lookup?format=jsonv2&osm_ids=N'+str(row['osm_id']),timeout=3))
     match=[v for v in values if v['osm_type']=='node' and v['osm_id']==row['osm_id']]
     assert len(match)==1 and abs(float(match[0]['lon'])-row['lon'])<1e-7 and abs(float(match[0]['lat'])-row['lat'])<1e-7
     lon,lat=row['lon'],row['lat'];box=[lon-.001,lat+.001,lon+.001,lat-.001]
     query=urllib.parse.urlencode(dict(format='jsonv2',q=row['name'],viewbox=','.join(map(str,box)),bounded=1,limit=50))
     values=json.load(urllib.request.urlopen(root+'/search?'+query,timeout=3))
     assert any(v['osm_type']=='node' and v['osm_id']==row['osm_id'] for v in values)
     result.append(dict(source_id='osm:node:'+str(row['osm_id']),name=row['name'],lon=lon,lat=lat,query_bounds=box,lookup=True,forward=True))
    print(json.dumps(result))
    """
            native('fresh-candidate-source-canaries', candidate, ['python3', '-c', source_check], timeout=30)
            report['cases_passed'].append('FreshActualCandidateImportDoesNotMutateLastGood')
            call('stop-successful-candidate', ['docker', 'stop', '--time', '5', candidate])
            invalid, _ = start_native('invalid', runtime/'invalid', 'import')
            at = time.monotonic()
            while True:
                state, _ = call('invalid-state', ['docker', 'inspect', '--format', '{{json .State}}', invalid])
                state = json.loads(state)
                query_canary(expected[0], 'last-good-during-invalid', True)
                if not state['Running']:
                    assert state['ExitCode'] != 0 and not state['OOMKilled'], 'invalid_candidate_did_not_fail_import'
                    report['injected_failure'] = dict(kind='truncated_owned_candidate_pbf', bytes=32,
                                                      sha256=sha(runtime/'invalid/source.osm.pbf'),
                                                      native_exit_code=state['ExitCode'], elapsed_seconds=time.monotonic()-at)
                    break
                assert time.monotonic()-at < 60, 'invalid_candidate_deadline'
                time.sleep(.5)
            after, _ = native('last-good-identity-after', last_good, ['runuser', '-u', 'nominatim', '--', 'psql', '-At', 'nominatim', '-c', 'SELECT system_identifier FROM pg_control_system(); SELECT count(*),sum(osm_id::numeric) FROM placex;'])
            assert after == report['last_good_database_before'], 'last_good_native_identity_changed'
            for row in expected:
                query_canary(row, 'last-good-after', True)
            report['last_good_database_after'] = after
            report['cases_passed'].append('ObservedInvalidNativeImportLeavesSameLastGoodDatabaseAndAnswers')
        raw, _ = call('owned-native-isolation', ['docker', 'inspect', *([last_good] if lifecycle_reused else [last_good, candidate, invalid])])
        containers = json.loads(raw)
        assert all(c['HostConfig']['Memory'] == 2<<30 and c['HostConfig']['NanoCpus'] == 1000000000 for c in containers)
        assert all(c['HostConfig']['NetworkMode'] == 'none' for c in containers)
        # Internal Docker network has no public route. This test never queries
        # public Nominatim or sends any source/query payload outside the host.
        native('no-public-route', last_good, ['python3', '-c',
            "import socket,json;rows=open('/proc/net/route').read().splitlines()[1:];assert not any(r.split()[1]=='00000000' for r in rows);s=socket.socket();s.settimeout(.3);code=s.connect_ex(('198.51.100.1',443));assert code!=0;print(json.dumps({'default_route':False,'documentation_network_connect_errno':code}));s.close()"])
        report['cases_passed'].append('NativeInternalOrNoNetworkAndOwnedLoopbackOnlyApplicationDependencies')
        if reviewed_cases:
            records = {r['id']: r for r in json.loads(source_records_path.read_text())['records']}
            for row in reviewed_cases['cases']:
                value = request(base+search_path+'search?'+urllib.parse.urlencode(dict(q=row['query'], limit=10, lang='en')), row['case_id'])
                found = [f for f in value['features'] if f['id'] == row['expected_source_id']]
                assert len(found) == 1 and found[0]['geometry'] == records[row['expected_source_id']]['geometry'], 'reviewed_source_query_missing'
                assert found[0]['label']['text'] == row['expected_label'] and value['release']['source_effective_at'] == decision['source_effective_at'], 'reviewed_source_context_mismatch'
            from browser_inventory import verify as verify_browser_inventory
            for prefix in ['/', '/maps-service/']:
                if prefix != '/':
                    os.killpg(app.pid, signal.SIGTERM)
                    app.wait(timeout=30)
                    app = None
                    web_dir = runtime/'web-subpath'
                    call('build-reviewed-subpath-web', ['npm', '--prefix', 'apps/web', 'run', 'build', '--', '--outDir', web_dir], timeout=120,
                         custom=dict(env, MAPS_PUBLIC_BASE=prefix))
                    config['public_url'], config['web_directory'] = base+prefix, str(web_dir)
                    (runtime/'config.json').write_text(json.dumps(config, indent=2)+'\n')
                    with (out/'subpath-application.log').open('w') as log:
                        app = subprocess.Popen([str(runtime/'maps-release')], cwd=ROOT, env=dict(env, MAPS_RELEASE_CONFIG=str(runtime/'config.json')), stdout=log, stderr=log, start_new_session=True)
                    until = time.monotonic()+60
                    while True:
                        assert app.poll() is None and time.monotonic() < until, 'subpath_readiness_deadline'
                        try:
                            request(base+'/readyz', 'subpath-readiness', 204)
                            break
                        except OSError:
                            time.sleep(.2)
                label = 'root' if prefix == '/' else 'subpath'
                browser = out/('browser-'+label)
                browser.mkdir()
                browser_env = dict(env, PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),
                    MAPS_E2E_RUN_DIR=str(browser), MAPS_POOL_BROWSER_ORIGIN=base,
                    MAPS_POOL_UI_BASE=prefix, MAPS_POOL_BASE=prefix+'api/v1/release/',
                    MAPS_RELEASE_STARTUP='owned-disposable', MAPS_COUNTRY_ROUTING='0',
                    MAPS_ACTUAL_SEARCH_REVIEW=str(case_path), MAPS_ACTUAL_SEARCH_RECORDS=str(source_records_path))
                command = ['node', 'tests/e2e/node_modules/@playwright/test/cli.js', 'test', '--config', 'tests/e2e/regional.config.ts',
                           '--project', 'chromium-desktop', '--grep', 'approved actual local place and structured address selection preserves source geometry']
                planned, _ = call('discover-reviewed-'+label, [*command, '--list', '--reporter=json'], custom=browser_env, timeout=30)
                plan = json.loads(planned)
                (browser/'planned-cases.json').write_text(json.dumps(plan, indent=2)+'\n')
                call('browser-reviewed-'+label, command, custom=browser_env, timeout=150)
                count = verify_browser_inventory(plan, json.loads((browser/'playwright.json').read_text()))
                assert count == 1
                report.setdefault('reviewed_browser_cells', {})[label] = count
            report['cases_passed'].append('FourUserReviewedActualSourceCasesThroughRenderedRootAndSubpathSelection')
        assert DECISION.read_bytes() == decision_raw, 'source_decision_changed'
        assert all(sha(ROOT/name) == want for name, want in report['inputs_sha256'].items()), 'input_changed'
        report['cases_passed'] = list(dict.fromkeys(report['cases_passed']))
        report['status'] = 'passed'
    except BaseException as error:
        report['status'] = 'failed'
        report['stage'] = 'local_source_acceptance'
        report['error_kind'] = 'fixture_assertion_or_native_dependency'
        report['errors'].append((str(error) or 'unnamed_fixture_assertion') if isinstance(error, (ValueError, AssertionError)) else type(error).__name__)
        report['failure_location'] = dict(file=Path(traceback.extract_tb(error.__traceback__)[-1].filename).name,
                                          line=traceback.extract_tb(error.__traceback__)[-1].lineno)
    finally:
        if app is not None:
            try:
                os.killpg(app.pid, signal.SIGTERM)
                app.wait(timeout=30)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                try:
                    os.killpg(app.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                app.wait(timeout=5)
        for bridge in bridges:
            bridge.close()
        (out/'native-transport.json').write_text(json.dumps([dict(container=b.name, native_port=b.native_port, events=b.events) for b in bridges], indent=2)+'\n')
        for name in reversed(names):
            try:
                label, code = call('verify-owned-native', ['docker', 'inspect', '--format', '{{index .Config.Labels "'+LABEL+'"}}', name], required=False)
                if code == 0 and label.strip() == stamp:
                    call('retain-native-logs', ['docker', 'logs', name], required=False)
                    _, code = call('cleanup-owned-native', ['docker', 'rm', '--force', '--volumes', name], required=False)
                    if code:
                        report['status'] = 'failed'
                        report['errors'].append('owned_native_cleanup_failed')
            except Exception:
                report['status'] = 'failed'
                report['errors'].append('owned_native_cleanup_inspection_failed')
        if network_created:
            _, code = call('cleanup-owned-network', ['docker', 'network', 'rm', network], required=False)
            if code:
                report['status'] = 'failed'
                report['errors'].append('owned_network_cleanup_failed')
        if report['status'] == 'passed':
            # Keep original data, the saved index and native failure logs. Only
            # this successful runner's copied inputs/build/config are disposable.
            report['successful_owned_scratch_removed'] = dict(path=str(runtime.relative_to(ROOT)),
                files_sha256={str(p.relative_to(runtime)):sha(p) for p in runtime.rglob('*') if p.is_file()})
            shutil.rmtree(runtime)
        report['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        report['artifacts_sha256'] = {str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p != out/'report.json'}
        save()
    print(json.dumps(dict(status=report['status'], report=str((out/'report.json').relative_to(ROOT)), errors=report['errors'])), flush=True)
    return int(report['status'] != 'passed')


if __name__ == '__main__':
    raise SystemExit(main())

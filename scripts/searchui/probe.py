#!/usr/bin/env python3
"""Rendered search and route endpoints over owned Nominatim/PostGIS/Valhalla fixtures."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import secrets
import sys
import subprocess
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
sys.path.insert(0,str(ROOT/'scripts/testing'))
from go_closure import project_inputs
IMAGE = 'mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    import argparse,socket,time
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--project',action='append');ap.add_argument('--grep');ap.add_argument('--reuse-graph',type=Path);ap.add_argument('--archive-report',type=Path);a=ap.parse_args()
    suite='searchui'
    policy=True
    quality=True
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P11/ui-runs'/stamp
    runtime = ROOT/'.tools/P11/searchui'/stamp
    candidate, acquired, results = runtime/'candidate', runtime/'acquired', run/'results'
    for p in [run, candidate, acquired, results]:
        p.mkdir(parents=True)
    candidate.chmod(0o777)
    results.chmod(0o777)
    fixture=ROOT/'tests/fixtures/discovery/ui.osm'
    name = 'maps-searchui-'+secrets.token_hex(5)
    network=name+'-net'
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));fixture_port=sock.getsockname()[1]
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2', GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'))
    go = str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    paths = [ROOT/'scripts/discovery/bbox_oracle.py',Path(__file__), ROOT/'scripts/discovery/native.py', ROOT/'scripts/discovery/check-schema.mjs', ROOT/'contracts/openapi/discovery-candidate-v1.json', ROOT/'scripts/searchindex/native.sh', fixture, ROOT/'config/searchindex/candidate-v1.json', ROOT/'tests/fixtures/osm/config.json', ROOT/'go.mod', ROOT/'go.sum']
    paths.extend([*sorted((ROOT/'scripts/searchui').glob('*.py')), ROOT/'scripts/directions/probe.py', ROOT/'scripts/directions/browser.py', ROOT/'tests/e2e/serve-directions.mjs',ROOT/'tests/e2e/release-fixture.mjs', *sorted((ROOT/'scripts/searchquality').glob('*.py')), ROOT/'scripts/searchquality/check-schema.mjs', ROOT/'tests/fixtures/discovery/english-corpus.json', ROOT/'tests/testing/test_searchquality.py'])
    for folder in ['internal/discovery', 'internal/searchindex', 'cmd/maps-search-index', 'internal/ingestion', 'internal/postal', 'internal/platform/database', 'internal/platform/httpapi']:
        paths.extend(p for p in (ROOT/folder).rglob('*') if p.suffix in {'.go', '.sql'})
    paths += [ROOT/'scripts/dev/owned_process.py',*project_inputs(ROOT,go,env,['./internal/discovery','./cmd/maps-search-index'])]
    for p in paths:
        snapshot=run/'inputs'/(str(p.relative_to(ROOT))+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(p.read_bytes())
    report = dict(status='in_progress', started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), inputs_sha256={str(p.relative_to(ROOT)): sha(p) for p in paths}, commands=[], errors=[], production_ready=False, engine_image=IMAGE,
                  scope='Inactive synthetic public discovery over actual Nominatim/PostGIS, predecessor native inventories and the English fixture corpus; native routing legality/directions and rendered search/directions matrices are retained in child reports. No admitted actual-source corpus, mounted private/product release, physical-device or India/production acceptance.')
    started = False
    network_started=False
    native_process=None

    def call(label, argv, timeout=90, custom=None, required=True):
        start = dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            p = owned_run([str(x) for x in argv], cwd=ROOT, env=custom or env, timeout=timeout)
            out, err, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout or b''
            if isinstance(out, bytes):
                out = out.decode(errors='replace')
            err, code = 'bounded command timeout', 124
        (run/(label+'.stdout')).write_text(out)
        (run/(label+'.stderr')).write_text(err)
        report['commands'].append(dict(name=label, argv=[str(x) for x in argv], exit_code=code, started_at_utc=start, finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
        if required and code:
            raise RuntimeError(label+' failed; retained logs')
        return out, code

    install_cancellation()
    try:
        endpoint, _ = call('docker-context', ['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'])
        assert endpoint.strip().startswith('unix://') and not env.get('DOCKER_HOST') and not env.get('DOCKER_CONTEXT')
        before,_=call('resources-before',['docker','ps','--all','--quiet','--no-trunc']);report['resources_before']=before.splitlines()
        call('unit-race', [go, 'test', '-race', '-count=1', '-json', '-timeout=60s', './internal/discovery', './internal/searchindex', './internal/platform/database', './internal/postal'])
        call('vet', [go, 'vet', './internal/discovery'])
        call('build-host', [go, 'build', '-trimpath', '-buildvcs=false', '-o', runtime/'index-host', './cmd/maps-search-index'])
        native = dict(env, GOOS='linux', GOARCH='arm64', CGO_ENABLED='0')
        call('build-native', [go, 'build', '-trimpath', '-buildvcs=false', '-o', runtime/'index', './cmd/maps-search-index'], custom=native)
        call('build-test', [go, 'test', '-tags', 'integration', '-c', '-o', runtime/'discovery.test', './internal/discovery'], custom=native)
        report['binaries_sha256'] = {p.name:sha(p) for p in runtime.glob('*') if p.is_file()}
        (acquired/'english-corpus.json').write_bytes((ROOT/'tests/fixtures/discovery/english-corpus.json').read_bytes())
        raw = fixture.read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        uri = 'data/originals/sha256/'+h[:2]+'/'+h+'/original'
        target = acquired/uri
        target.parent.mkdir(parents=True)
        target.write_bytes(raw)
        target.chmod(0o444)
        manifest = dict(schema_version=1, source_id='synthetic-discovery', record_kind='original', sha256=h, bytes=len(raw), original_object_uri=uri, crs_declared='EPSG:4326', synthetic=True, acquisition_status='acquired', availability_gate='passed')
        (acquired/'source-manifest.json').write_text(json.dumps(manifest, sort_keys=True)+'\n')
        (acquired/'osm-config.json').write_bytes((ROOT/'tests/fixtures/osm/config.json').read_bytes())
        (acquired/'config.json').write_bytes((ROOT/'config/searchindex/candidate-v1.json').read_bytes())
        coverage = dict(type='MultiPolygon', coordinates=[[[[77.59,12.97],[77.62,12.97],[77.62,12.99],[77.59,12.99],[77.59,12.97]]]])
        if policy: coverage['coordinates'].append([[[77.59,28.59],[77.62,28.59],[77.62,28.62],[77.59,28.62],[77.59,28.59]]])
        (acquired/'coverage.json').write_text(json.dumps(coverage)+'\n')
        oracle = "from geographiclib.geodesic import Geodesic;import json;print(json.dumps({'distance_m':Geodesic.WGS84.Inverse(12.98,77.6,12.981,77.601)['s12']}))"
        out, _ = call('independent-geodesic', [ROOT/'.tools/topology-oracle/bin/python', '-c', oracle])
        (acquired/'distance.json').write_text(out)
        out,_=call('independent-bbox-areas',[ROOT/'.tools/topology-oracle/bin/python','scripts/discovery/bbox_oracle.py'])
        (acquired/'bbox-areas.json').write_text(out)
        if policy:
            out,_=call('second-latitude-geodesic',[ROOT/'.tools/topology-oracle/bin/python','-c',"from geographiclib.geodesic import Geodesic;import json;print(json.dumps({'distance_m':Geodesic.WGS84.Inverse(28.6,77.6,28.601,77.601)['s12']}))"])
            (acquired/'second-distance.json').write_text(out)
        out, _ = call('prepare', [runtime/'index-host', 'prepare', '--root', candidate, '--acquired-root', acquired])
        report['index_plan'] = json.loads(out)
        corpus=json.loads((ROOT/'tests/fixtures/discovery/english-corpus.json').read_text());corpus['source_sha256']=h
        (acquired/'english-corpus.json').write_text(json.dumps(corpus,indent=2)+'\n')
        recipe = (ROOT/'scripts/searchindex/native.sh').read_text()
        original = 'exec runuser -u nominatim -- nominatim serve --server 127.0.0.1:8080 --threads 1'
        assert recipe.count(original) == 1, 'review changed native fixture recipe'
        (runtime/'native.sh').write_text(recipe.replace(original, 'exec runuser -u nominatim -- python3 /native.py'))
        call('fixture-network',['docker','network','create','--label','mapsservice.discovery.run='+stamp,network]);network_started=True
        args = ['docker', 'run', '--detach', '--name', name, '--label', 'mapsservice.discovery.run='+stamp, '--platform', 'linux/arm64', '--pull', 'never', '--network', network, '--publish', '127.0.0.1:'+str(fixture_port)+':8794', '--memory', '2g', '--memory-swap', '2g', '--cpus', '1', '--pids-limit', '256', '--shm-size', '128m', '--security-opt', 'no-new-privileges', '--env', 'MAPS_SEARCH_FIXTURE=owned-disposable', '--env', 'MAPS_DISCOVERY_FIXTURE=owned-disposable']
        for src, dst, readonly in [(candidate,'/candidate',False),(acquired,'/acquired',True),(results,'/results',False),(runtime/'index','/maps-search-index',True),(runtime/'discovery.test','/discovery.test',True),(runtime/'native.sh','/native.sh',True),(ROOT/'scripts/discovery/native.py','/native.py',True)]:
            args += ['--mount', 'type=bind,src='+str(src)+',dst='+dst+(',readonly' if readonly else '')]
        args+=['--env','MAPS_SEARCH_BROWSER=owned-disposable','--env','MAPS_DISCOVERY_POLICY=owned-disposable','--env','MAPS_DISCOVERY_QUALITY=owned-disposable']
        started = True
        call('start-engine', args+['--entrypoint','/bin/bash',IMAGE,'/native.sh'])
        waiter = "import urllib.request,time\nfor i in range(130):\n try:\n  print(urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=2).read().decode());break\n except OSError:time.sleep(1)\nelse:raise RuntimeError('native index unavailable')"
        call('wait-engine', ['docker','exec',name,'python3','-c',waiter], timeout=150)
        if policy:
            diagnostic="import json,urllib.request,urllib.parse;cfg=json.load(open('/candidate/config.json'));paths=['/status?format=json'];paths += [path for c in cfg['canaries'] for path in ['/search?format=jsonv2&limit=5&q='+urllib.parse.quote(c['query']),'/reverse?format=jsonv2&lat='+str(c['lat'])+'&lon='+str(c['lon'])]];print(json.dumps({p:json.load(urllib.request.urlopen('http://127.0.0.1:8080'+p,timeout=3)) for p in paths}))"
            call('native-canary-diagnostics',['docker','exec',name,'python3','-c',diagnostic])
        call('seal-index', ['docker','exec','--user','nominatim',name,'/maps-search-index','seal','--root','/candidate'])
        # Local Unix trust is confined to this loopback-published disposable
        # native fixture. Runtime still uses the actual non-superuser www-data
        # login, with only reviewed maps_spatial grants in a separate maps DB.
        local_auth = "from pathlib import Path;Path('/etc/postgresql/16/main/pg_hba.conf').write_text('local all all trust\\n')"
        call('fixture-local-auth', ['docker','exec',name,'python3','-c',local_auth])
        call('reload-local-auth', ['docker','exec',name,'pg_ctlcluster','16','main','reload'])
        call('create-app-db', ['docker','exec','--user','nominatim',name,'createdb','maps'])
        argv=['docker','exec','--user','nominatim',name,'/discovery.test','-test.v','-test.run','^TestNativeDiscovery$','-test.timeout','3000s']
        native_out=(run/'native-integration.stdout').open('w');native_err=(run/'native-integration.stderr').open('w')
        native_process=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=native_out,stderr=native_err)
        report['commands'].append(dict(name='native-integration',argv=argv,owned_pid=native_process.pid))
        try:
            for _ in range(1600):
                if (results/'browser-ready.json').exists():break
                if native_process.poll() is not None:raise RuntimeError('native fixture exited before browser readiness')
                time.sleep(.1)
            else:raise RuntimeError('native fixture readiness timeout')
            call('browser-ingress-ready',['python3','-c',"import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:"+str(fixture_port)+"/api/v1/search-fixture-status',timeout=4).read().decode())"])
            route_argv=['python3','scripts/directions/probe.py','--discovery-url','http://127.0.0.1:'+str(fixture_port)]
            if a.archive_report:route_argv+=['--archive-report',str(a.archive_report)]
            for project in a.project or []:route_argv+=['--project',project]
            if a.grep:route_argv+=['--grep',a.grep]
            if a.reuse_graph:route_argv+=['--reuse-graph',str(a.reuse_graph)]
            route_out,_=call('routes-and-browsers',route_argv,timeout=2600)
            report['routing_report']=json.loads(route_out)['evidence']
        finally:
            (results/'browser-done').write_text('done')
            try:native_process.wait(timeout=10)
            except subprocess.TimeoutExpired:native_process.kill();native_process.wait()
            native_out.close();native_err.close()
        out=(run/'native-integration.stdout').read_text()
        if native_process.returncode:raise RuntimeError('native inventory failed')
        cases = ['AcquiredProjectionSnapshotContextNoClobber','ExactDispatchPostalStatesAndOutageIndependence','NativeForwardReverseAndOwnedFeatureIntersection','StableTypedDetailsMissingOptionalFields','BoundedCategoryPaginationCursorReleaseIsolation','MetricRadiusIndependentGeodesicAndCoverageFiltering','NativeReadonlyCancellationAndRecovery','HTTPSControlsPrivacyAndUnavailableStates']
        assert all('--- PASS: TestNativeDiscovery/'+c+' (' in out for c in cases), 'native inventory incomplete'
        if policy:
            cases += ['CountryHintNeverExpandsProductFootprint','PolicyLanguageFallbackAndStableIdentity','PolicyCoverageHolesGapsWholeGeometryAndBorders','PolicyReverseCandidateOutsideCoverageAndHonestSemantics','PolicySecondLatitudeMetricAndLanguageCursor']
            assert all('--- PASS: TestNativeDiscovery/'+c+' (' in out for c in cases),'policy inventory incomplete'
        cases += ['EnglishCorpusCapture-native','EnglishCorpusCapture-english','EnglishSameNameStateAndTypoUncertainty','ReverseAddressRuralWaterSourceTruth','EnglishSourceContextCoverageAndNoNativeBypass']
        assert all('--- PASS: TestNativeDiscovery/'+c+' (' in out for c in cases), 'English inventory incomplete'
        report['cases_passed'] = cases
        observations = json.loads((results/'http.json').read_text())
        report['https_observations'] = len(observations)
        assert len(observations) >= 30
        call('https-schema',['node','scripts/discovery/check-schema.mjs',results/'http.json'])
        call('english-https-schema',['node','scripts/searchquality/check-schema.mjs',results/'quality-observations.json'])
        call('evaluate-english',['python3','scripts/searchquality/evaluate.py','--corpus',acquired/'english-corpus.json','--observations',results/'quality-observations.json','--output',results/'quality-metrics.json'])
        report['english_quality'] = json.loads((results/'quality-metrics.json').read_text())
        report['status'] = 'passed'
    except Exception as exc:
        report['status'] = 'failed'
        report['errors'].append(type(exc).__name__+': '+str(exc))
        (run/'failure.txt').write_text(traceback.format_exc())
    finally:
        if started:
            owner, code = call('owner', ['docker','inspect','--format','{{index .Config.Labels "mapsservice.discovery.run"}}',name],required=False)
            if not code and owner.strip()==stamp:
                call('engine-logs',['docker','logs',name],required=False)
                logs = (run/'engine-logs.stdout').read_text()+(run/'engine-logs.stderr').read_text()
                canaries = ['Meridian', 'Outside+Test', '77.6', '12.98', '/search?', '/reverse?', 'name%27', 'OR+1%3D1']
                report['native_log_privacy_passed'] = not any(c in logs for c in canaries)
                if not report['native_log_privacy_passed']:
                    report['status'] = 'failed'
                    report['errors'].append('raw query/location canary in native logs')
                call('resources',['docker','inspect','--format','{{json .HostConfig}}',name],required=False)
                call('peak-memory',['docker','exec',name,'cat','/sys/fs/cgroup/memory.peak'],required=False)
                call('versions',['docker','exec','--user','nominatim',name,'psql','-d','maps','-At','-c','SELECT version();SELECT PostGIS_Full_Version();'],required=False)
                _,code=call('cleanup',['docker','rm','--force',name],required=False)
                if code:report['errors'].append('owned container cleanup failed')
        if network_started:
            owner,code=call('network-owner',['docker','network','inspect','--format','{{index .Labels \"mapsservice.discovery.run\"}}',network],required=False)
            if not code and owner.strip()==stamp:
                _,code=call('network-cleanup',['docker','network','rm',network],required=False)
                if code:report['errors'].append('owned network cleanup failed')
            else:report['errors'].append('owned network label mismatch')
        after,_=call('resources-after',['docker','ps','--all','--quiet','--no-trunc'],required=False)
        if not set(report.get('resources_before',[])).issubset(after.splitlines()):report['errors'].append('unrelated resources missing')
        report['runtime_directory'] = str(runtime.relative_to(ROOT))
        report['retained_files_sha256'] = {str(p.relative_to(runtime)):sha(p) for p in runtime.rglob('*') if p.is_file()}
        report['inputs_unchanged'] = all(sha(ROOT/p)==h for p,h in report['inputs_sha256'].items())
        if not report['inputs_unchanged']:
            report['status']='failed'
            report['errors'].append('inputs changed during run')
        if report['errors']:report['status']='failed'
        report['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        report['artifacts_sha256'] = {str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],cases_passed=report.get('cases_passed',[]),errors=report['errors']),indent=2),flush=True)
    return report['status']!='passed'


if __name__=='__main__':
    raise SystemExit(main())

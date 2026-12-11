#!/usr/bin/env python3
"""Retain real native public search/POI candidate checks; no product publication."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import secrets
import subprocess
import traceback
import sys
import time
import argparse
import shutil

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation, run as owned_run
IMAGE = 'mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    install_cancellation()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-native-report",type=Path,help="restore exact current tiny synthetic source dump from retained attempt; re-execute all application assertions")
    options=parser.parse_args()
    suite='quality'
    policy=True
    quality=True
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P11/quality-runs'/stamp
    runtime = ROOT/'.tools/P11/searchquality'/stamp
    candidate, acquired, results = runtime/'candidate', runtime/'acquired', run/'results'
    for p in [run, candidate, acquired, results]:
        p.mkdir(parents=True)
    candidate.chmod(0o777)
    results.chmod(0o777)
    fixture=ROOT/'tests/fixtures/discovery/quality.osm'
    name = 'maps-discovery-'+secrets.token_hex(5)
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly -p=2', GOMAXPROCS='2', GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'))
    go = str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    paths = [Path(__file__), ROOT/'scripts/dev/owned_process.py', ROOT/'scripts/discovery/bbox_oracle.py', ROOT/'scripts/discovery/native.py', ROOT/'scripts/discovery/check-schema.mjs', ROOT/'contracts/openapi/discovery-candidate-v1.json', ROOT/'scripts/searchindex/native.sh', fixture, ROOT/'config/searchindex/candidate-v1.json', ROOT/'tests/fixtures/osm/config.json', ROOT/'go.mod', ROOT/'go.sum']
    paths.extend([*sorted((ROOT/'scripts/searchquality').glob('*.py')), ROOT/'scripts/searchquality/check-schema.mjs', ROOT/'tests/fixtures/discovery/english-corpus.json', ROOT/'tests/testing/test_searchquality.py'])
    for folder in ['internal/discovery', 'internal/searchindex', 'cmd/maps-search-index', 'internal/ingestion', 'internal/postal', 'internal/platform/database', 'internal/platform/httpapi']:
        paths.extend(p for p in (ROOT/folder).rglob('*') if p.suffix in {'.go', '.sql'})
    report = dict(status='in_progress', started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), inputs_sha256={str(p.relative_to(ROOT)): sha(p) for p in paths}, commands=[], errors=[], production_ready=False, engine_image=IMAGE,
                  scope='Inactive synthetic public discovery composition over actual Nominatim and PostGIS; P04 acquired OSM projection and W01 sealed index. Postal tables/coverage are labelled structural fixtures. No mounted product, private search, reviewed corpus, source admission, rendered journey or India/production acceptance.')
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    paths += project_inputs(ROOT,go,env,['./internal/discovery','./cmd/maps-search-index'],report)
    report['inputs_sha256'].update({str(p.relative_to(ROOT)):sha(p) for p in paths})
    for p in paths:
        snapshot=run/'sources'/(str(p.relative_to(ROOT))+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(p.read_bytes())
    started = False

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

    try:
        endpoint, _ = call('docker-context', ['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'])
        assert endpoint.strip().startswith('unix://') and not env.get('DOCKER_HOST') and not env.get('DOCKER_CONTEXT')
        before,_=call('preexisting-containers',['docker','ps','--all','--quiet','--no-trunc'])
        report['preexisting_container_ids']=before.splitlines()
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
        out,_=call('independent-bbox-areas',[ROOT/'.tools/topology-oracle/bin/python','scripts/discovery/bbox_oracle.py'])
        (acquired/'bbox-areas.json').write_text(out)
        oracle = "from geographiclib.geodesic import Geodesic;import json;print(json.dumps({'distance_m':Geodesic.WGS84.Inverse(12.98,77.6,12.981,77.601)['s12']}))"
        out, _ = call('independent-geodesic', [ROOT/'.tools/topology-oracle/bin/python', '-c', oracle])
        (acquired/'distance.json').write_text(out)
        if policy:
            out,_=call('second-latitude-geodesic',[ROOT/'.tools/topology-oracle/bin/python','-c',"from geographiclib.geodesic import Geodesic;import json;print(json.dumps({'distance_m':Geodesic.WGS84.Inverse(28.6,77.6,28.601,77.601)['s12']}))"])
            (acquired/'second-distance.json').write_text(out)
        out, _ = call('prepare', [runtime/'index-host', 'prepare', '--root', candidate, '--acquired-root', acquired])
        report['index_plan'] = json.loads(out)
        if options.reuse_native_report:
            previous=options.reuse_native_report.resolve();previous.relative_to(ROOT/'evidence/P11/quality-runs')
            old=json.loads(previous.read_text());old_runtime=ROOT/old['runtime_directory']
            source=old_runtime/'candidate/source.osm';dump=old_runtime/'candidate/index.dump'
            if sha(source)!=sha(fixture) or sha(source)!=old['retained_files_sha256']['candidate/source.osm'] or not 0<dump.stat().st_size<=256<<20 or sha(dump)!=old['retained_files_sha256']['candidate/index.dump'] or len(fixture.read_bytes())>32768:
                raise ValueError('retained_tiny_source_dump_identity_failed')
            # Source import is reused, not a previous application test outcome.
            # New cluster, current Go binary, all HTTP/SQL assertions and seal run.
            shutil.copyfile(dump,candidate/'index.dump')
            report['native_import_reuse']=dict(report=str(previous.relative_to(ROOT)),source_sha256=sha(source),dump_sha256=sha(dump),new_cluster=True,application_results_reused=False)
            report['inputs_sha256'][str(previous.relative_to(ROOT))]=sha(previous)
            report['inputs_sha256'][str(dump.relative_to(ROOT))]=sha(dump)
        recipe = (ROOT/'scripts/searchindex/native.sh').read_text()
        original = 'exec runuser -u nominatim -- nominatim serve --server 127.0.0.1:8080 --threads 1'
        assert recipe.count(original) == 1, 'review changed native fixture recipe'
        (runtime/'native.sh').write_text(recipe.replace(original, 'exec runuser -u nominatim -- python3 /native.py'))
        args = ['docker', 'run', '--detach', '--name', name, '--label', 'mapsservice.discovery.run='+stamp, '--platform', 'linux/arm64', '--pull', 'never', '--network', 'none', '--memory', '2g', '--memory-swap', '2g', '--cpus', '1', '--pids-limit', '256', '--shm-size', '128m', '--security-opt', 'no-new-privileges', '--env', 'MAPS_SEARCH_FIXTURE=owned-disposable', '--env', 'MAPS_DISCOVERY_FIXTURE=owned-disposable']
        for src, dst, readonly in [(candidate,'/candidate',False),(acquired,'/acquired',True),(results,'/results',False),(runtime/'index','/maps-search-index',True),(runtime/'discovery.test','/discovery.test',True),(runtime/'native.sh','/native.sh',True),(ROOT/'scripts/discovery/native.py','/native.py',True)]:
            args += ['--mount', 'type=bind,src='+str(src)+',dst='+dst+(',readonly' if readonly else '')]
        args+=['--env','MAPS_DISCOVERY_POLICY=owned-disposable','--env','MAPS_DISCOVERY_QUALITY=owned-disposable']
        started = True
        call('start-engine', args+['--entrypoint','/bin/bash',IMAGE,'/native.sh',*(['restore'] if options.reuse_native_report else [])])
        waiter = "import urllib.request,time\nfor i in range(130):\n try:\n  print(urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=2).read().decode());break\n except OSError:time.sleep(1)\nelse:raise RuntimeError('native index unavailable')"
        call('wait-engine', ['docker','exec',name,'python3','-c',waiter], timeout=150)
        if policy:
            diagnostic="import json,urllib.request,urllib.parse;cfg=json.load(open('/candidate/config.json'));paths=['/status?format=json'];paths += [path for c in cfg['canaries'] for path in ['/search?format=jsonv2&limit=5&q='+urllib.parse.quote(c['query']),'/reverse?format=jsonv2&lat='+str(c['lat'])+'&lon='+str(c['lon'])]];print(json.dumps({p:json.load(urllib.request.urlopen('http://127.0.0.1:8080'+p,timeout=3)) for p in paths}))"
            call('native-canary-diagnostics',['docker','exec',name,'python3','-c',diagnostic])
        diagnostic="import urllib.request,urllib.error,json;rows=[]\nfor q in ['lon=77.6&lat=12.98','lon=77.612&lat=28.612','lon=77.617&lat=28.617']:\n try:r=urllib.request.urlopen('http://127.0.0.1:8080/reverse?format=jsonv2&'+q,timeout=3)\n except urllib.error.HTTPError as e:r=e\n rows.append(dict(query=q,status=r.status,body=json.load(r)))\nprint(json.dumps(rows))"
        call('reverse-native-source-diagnostics',['docker','exec',name,'python3','-c',diagnostic])
        if options.reuse_native_report:
            if sha(candidate/'index.dump')!=report['native_import_reuse']['dump_sha256']:raise ValueError('restored_input_dump_changed')
            (candidate/'index.dump').unlink() # This runner's verified disposable copy; original remains retained.
        call('seal-index', ['docker','exec','--user','nominatim',name,'/maps-search-index','seal','--root','/candidate'])
        # Local Unix trust is confined to this network-disabled disposable
        # native fixture. Runtime still uses the actual non-superuser www-data
        # login, with only reviewed maps_spatial grants in a separate maps DB.
        local_auth = "from pathlib import Path;Path('/etc/postgresql/16/main/pg_hba.conf').write_text('local all all trust\\n')"
        call('fixture-local-auth', ['docker','exec',name,'python3','-c',local_auth])
        call('reload-local-auth', ['docker','exec',name,'pg_ctlcluster','16','main','reload'])
        call('create-app-db', ['docker','exec','--user','nominatim',name,'createdb','maps'])
        out, _ = call('native-integration', ['docker','exec','--user','nominatim',name,'/discovery.test','-test.v','-test.run','^TestNativeDiscovery$','-test.timeout','150s'], timeout=160)
        cases = ['AcquiredProjectionSnapshotContextNoClobber','ExactDispatchPostalStatesAndOutageIndependence','NativeForwardReverseAndOwnedFeatureIntersection','StableTypedDetailsMissingOptionalFields','BoundedCategoryPaginationCursorReleaseIsolation','MetricRadiusIndependentGeodesicAndCoverageFiltering','NativeReadonlyCancellationAndRecovery','HTTPSControlsPrivacyAndUnavailableStates']
        assert all('--- PASS: TestNativeDiscovery/'+c+' (' in out for c in cases), 'native inventory incomplete'
        if policy:
            cases += ['PolicyLanguageFallbackAndStableIdentity','PolicyCoverageHolesGapsWholeGeometryAndBorders','PolicyReverseCandidateOutsideCoverageAndHonestSemantics','PolicySecondLatitudeMetricAndLanguageCursor']
            assert all('--- PASS: TestNativeDiscovery/'+c+' (' in out for c in cases),'policy inventory incomplete'
        cases += ['EnglishCorpusCapture-native','EnglishCorpusCapture-english','EnglishSourceContextCoverageAndNoNativeBypass','EnglishSameNameStateAndTypoUncertainty','ReverseAddressRuralWaterSourceTruth']
        assert all('--- PASS: TestNativeDiscovery/'+c+' (' in out for c in cases), 'English inventory incomplete'
        report['cases_passed'] = cases
        observations = json.loads((results/'http.json').read_text())
        report['https_observations'] = len(observations)
        assert len(observations) >= 30
        call('https-schema',['node','scripts/discovery/check-schema.mjs',results/'http.json'])
        call('english-https-schema',['node','scripts/searchquality/check-schema.mjs',results/'quality-observations.json'])
        call('evaluate-english',['python3','scripts/searchquality/evaluate.py','--corpus','tests/fixtures/discovery/english-corpus.json','--observations',results/'quality-observations.json','--output',results/'quality-metrics.json'])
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
                _,cleanup_code=call('cleanup',['docker','rm','--force',name],required=False)
                if cleanup_code:report['status']='failed';report['errors'].append('owned_fixture_cleanup_failed')
        after,code=call('preexisting-containers-after',['docker','ps','--all','--quiet','--no-trunc'],required=False)
        report['preexisting_containers_preserved']=not code and set(report.get('preexisting_container_ids',[]))<=set(after.splitlines())
        if not report['preexisting_containers_preserved']:report['status']='failed';report['errors'].append('preexisting_container_disappeared')
        if report.get('status')=='passed' and not report['errors']:
            removed=[]
            for filename,digest in report['binaries_sha256'].items():
                file=runtime/filename
                if file.is_symlink() or not file.is_file() or file.stat().st_nlink!=1 or sha(file)!=digest:raise ValueError('owned_executable_identity_changed')
            for filename,digest in report['binaries_sha256'].items():
                (runtime/filename).unlink();removed.append(dict(path=str((runtime/filename).relative_to(ROOT)),sha256=digest))
            report['successful_scratch_cleanup']=dict(operation='discovery_fixture_cleanup',stage='verified_executables',run_id=stamp,error_kind='none',removed=removed)
        report['runtime_directory'] = str(runtime.relative_to(ROOT))
        report['retained_files_sha256'] = {str(p.relative_to(runtime)):sha(p) for p in runtime.rglob('*') if p.is_file()}
        report['inputs_unchanged'] = all(sha(ROOT/p)==h for p,h in report['inputs_sha256'].items())
        if not report['inputs_unchanged']:
            report['status']='failed'
            report['errors'].append('inputs changed during run')
        report['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        report['artifacts_sha256'] = {str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],cases_passed=report.get('cases_passed',[]),errors=report['errors']),indent=2),flush=True)
    return report['status']!='passed'


if __name__=='__main__':
    raise SystemExit(main())

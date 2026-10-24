#!/usr/bin/env python3
"""Retained, isolated native Nominatim lifecycle checks on tiny owned inputs."""
from pathlib import Path
import datetime as dt
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
IMAGE = 'mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT / 'evidence/P11/index-runs' / stamp
    runtime = ROOT / '.tools/P11' / stamp
    run.mkdir(parents=True)
    runtime.mkdir(parents=True)
    prefix = 'maps-search-' + secrets.token_hex(5)
    label = 'mapsservice.p11.run=' + stamp
    owned = []
    paths = [Path(__file__), ROOT/'scripts/searchindex/native.sh', ROOT/'go.mod', ROOT/'go.sum', ROOT/'config/searchindex/candidate-v1.json', ROOT/'tests/fixtures/searchindex/owned.osm', ROOT/'tests/fixtures/osm/config.json']
    for folder in ['internal/searchindex', 'cmd/maps-search-index', 'internal/ingestion']:
        paths.extend((ROOT/folder).rglob('*.go'))
    report = dict(status='in_progress', started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(), engine_image=IMAGE,
                  inputs_sha256={str(p.relative_to(ROOT)): sha(p) for p in paths}, commands=[], cases_passed=[], errors=[],
                  scope='Native arm64 inactive synthetic Nominatim import/snapshot/restore/readiness lifecycle. No public API, admission, actual India coverage, relevance, advanced prefix or production acceptance.', production_ready=False)
    go = str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go')
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly', GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'))

    def call(name, argv, required=True, timeout=90, custom=None):
        start = dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            p = subprocess.run([str(x) for x in argv], cwd=ROOT, env=custom or env, text=True, capture_output=True, timeout=timeout)
            out, err, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout or b''
            if isinstance(out, bytes):
                out = out.decode(errors='replace')
            err, code = 'bounded command timeout', 124
        (run/(name+'.stdout')).write_text(out)
        (run/(name+'.stderr')).write_text(err)
        report['commands'].append(dict(name=name, argv=[str(x) for x in argv], exit_code=code, started_at_utc=start, finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
        if code and required:
            raise RuntimeError(name+' failed; see retained logs')
        return out, code

    def exec_in(name, suffix, argv, required=True, timeout=60, user=None):
        args = ['docker', 'exec']
        if user:
            args += ['--user', user]
        return call(name, args+[prefix+'-'+suffix]+list(argv), required, timeout)

    def prepare(name, renamed=False):
        acq, candidate = runtime/(name+'-acquired'), runtime/name
        acq.mkdir()
        candidate.mkdir(mode=0o777)
        candidate.chmod(0o777)
        raw = (ROOT/'tests/fixtures/searchindex/owned.osm').read_bytes()
        cfg = json.loads((ROOT/'config/searchindex/candidate-v1.json').read_text())
        if renamed:
            raw = raw.replace(b'Meridian Test Cafe', b'Meridian Second Cafe')
            cfg['canaries'][0]['query'] = 'Meridian Second Cafe'
        digest = hashlib.sha256(raw).hexdigest()
        uri = 'data/originals/sha256/'+digest[:2]+'/'+digest+'/original'
        target = acq/uri
        target.parent.mkdir(parents=True)
        target.write_bytes(raw)
        target.chmod(0o400)
        manifest = dict(schema_version=1, source_id='synthetic-search', record_kind='original', sha256=digest, bytes=len(raw), original_object_uri=uri, crs_declared='EPSG:4326', synthetic=True, acquisition_status='acquired', availability_gate='passed')
        (acq/'source-manifest.json').write_text(json.dumps(manifest, sort_keys=True)+'\n')
        (acq/'osm-config.json').write_bytes((ROOT/'tests/fixtures/osm/config.json').read_bytes())
        (acq/'config.json').write_text(json.dumps(cfg, sort_keys=True)+'\n')
        argv = [runtime/'maps-search-index-host', 'prepare', '--root', candidate, '--acquired-root', acq]
        out, _ = call('prepare-'+name, argv)
        _, code = call('occupied-'+name, argv, required=False)
        assert code == 1, 'candidate clobbered'
        return json.loads(out)

    def start(name, mode='import', scratch=False):
        full = prefix+'-'+name
        owned.append(full)
        args = ['docker', 'run', '--detach', '--name', full, '--label', label, '--platform', 'linux/arm64', '--pull', 'never', '--network', 'none', '--memory', '2g', '--memory-swap', '2g', '--cpus', '1', '--pids-limit', '256', '--shm-size', '128m', '--security-opt', 'no-new-privileges', '--env', 'MAPS_SEARCH_FIXTURE=owned-disposable', '--mount', 'type=bind,src='+str(runtime/name)+',dst=/candidate', '--mount', 'type=bind,src='+str(runtime/'maps-search-index')+',dst=/maps-search-index,readonly', '--mount', 'type=bind,src='+str(ROOT/'scripts/searchindex/native.sh')+',dst=/native.sh,readonly', '--entrypoint', '/bin/bash']
        if scratch:
            # A deliberately constrained snapshot output; the real pg_dump must
            # fail with ENOSPC, with the good candidate still serving.
            args += ['--tmpfs', '/scratch:rw,size=64k,mode=1777']
        call('start-'+name, args+[IMAGE, '/native.sh', mode])
        deadline = time.monotonic()+150
        probe = "import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=2).read().decode())"
        # One retained wait command with bounded internal polling; no automatic
        # test retries, and raw engine logs are always retained.
        waiter = "import urllib.request,time\nfor i in range(145):\n try:\n  print(urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=2).read().decode());break\n except OSError:time.sleep(1)\nelse:raise RuntimeError('native index not ready')"
        exec_in('wait-'+name, name, ['python3', '-c', waiter], timeout=max(1, int(deadline-time.monotonic())))

    def probe(name, expected, required=True):
        return exec_in('probe-'+name+'-'+str(len(report['commands'])), name, ['/maps-search-index', 'probe', '--root', '/candidate', '--expected-release', expected], required=required, user='www-data')

    try:
        context, _ = call('docker-context', ['docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}'])
        assert context.strip().startswith('unix://') and not env.get('DOCKER_HOST') and not env.get('DOCKER_CONTEXT'), 'local Unix Docker context required'
        call('unit-race', [go, 'test', '-race', '-count=1', '-timeout=30s', '-json', './internal/searchindex', './cmd/maps-search-index'])
        call('vet', [go, 'vet', './internal/searchindex', './cmd/maps-search-index'])
        call('build-host', [go, 'build', '-trimpath', '-buildvcs=false', '-o', runtime/'maps-search-index-host', './cmd/maps-search-index'])
        call('build-native', [go, 'build', '-trimpath', '-buildvcs=false', '-o', runtime/'maps-search-index', './cmd/maps-search-index'], custom=dict(env, CGO_ENABLED='0', GOOS='linux', GOARCH='arm64'))
        report['binaries_sha256'] = {p.name:sha(p) for p in runtime.glob('maps-search-index*')}
        p1, repeat, p2 = prepare('s1'), prepare('repeat'), prepare('s2', renamed=True)
        assert p1 == repeat and p1['index_release'] != p2['index_release'], 'release identity not reproducible/source-specific'
        report['plans'] = [p1, p2]
        report['cases_passed'].append('FrozenAcquiredSourceAndConfigIdentityNoClobber')
        start('s1')
        observe = "import json,urllib.request;paths=['/status?format=json','/search?format=jsonv2&q=Meridian%20Test%20Cafe','/reverse?format=jsonv2&lat=12.98&lon=77.6'];print(json.dumps({p:json.load(urllib.request.urlopen('http://127.0.0.1:8080'+p,timeout=2)) for p in paths}))"
        exec_in('native-observations-s1', 's1', ['python3', '-c', observe])
        out, _ = exec_in('seal-s1', 's1', ['/maps-search-index', 'seal', '--root', '/candidate'], user='nominatim')
        m1 = json.loads(out)
        report['manifest_s1'] = m1
        out, _ = probe('s1', p1['index_release'])
        assert json.loads(out)['canaries_passed'] == 2
        # Independent result assertions use upstream HTTP directly, outside the
        # Go implementation's QA projection and expected-value calculation.
        query = "import json,urllib.request;u='http://127.0.0.1:8080/search?format=jsonv2&q=Meridian%20Test%20Cafe';rs=json.load(urllib.request.urlopen(u,timeout=2));assert len(rs)==1 and rs[0]['osm_id']==101 and rs[0]['osm_type']=='node' and rs[0]['name']=='Meridian Test Cafe' and float(rs[0]['lon'])==77.6 and float(rs[0]['lat'])==12.98;print(json.dumps(rs))"
        exec_in('independent-forward-s1', 's1', ['python3', '-c', query])
        report['cases_passed'].append('NativeNominatimForwardReverseSnapshotAndReadiness')
        for table in ['maps_search_release', 'placex']:
            _, code = exec_in('readonly-'+table, 's1', ['psql', '-v', 'ON_ERROR_STOP=1', '-d', 'nominatim', '-c', 'DELETE FROM '+table], required=False, user='www-data')
            assert code != 0, 'query role can mutate index'
        _, code = probe('s1', p2['index_release'], required=False)
        assert code == 1, 'stale release accepted'
        report['cases_passed'].append('ReadOnlyQueryRoleAndStaleReleaseDenial')
        start('s2', scratch=True)
        # Retain the complete native candidate inputs beside a failed snapshot.
        exec_in('scratch-inputs', 's2', ['runuser', '-u', 'nominatim', '--', 'sh', '-c', 'cp /candidate/source.osm /candidate/source-manifest.json /candidate/osm-config.json /candidate/config.json /candidate/plan.json /scratch/'])
        _, code = exec_in('scratch-seal-failure', 's2', ['/maps-search-index', 'seal', '--root', '/scratch'], required=False, user='nominatim')
        assert code == 1, 'scratch exhaustion did not fail'
        # Failed snapshot is an explicit, incomplete attempt, never a manifest.
        exec_in('scratch-failure-observation', 's2', ['sh', '-c', 'test -f /scratch/index.dump && test ! -e /scratch/manifest.json && df -B1 /scratch'])
        probe('s1', p1['index_release'])
        report['cases_passed'].append('RealSnapshotENOSPCPreservesLastGoodCandidate')
        # Retry the same input in a separate empty snapshot directory. Native
        # QA runs again and the matching private release marker is reconciled.
        out, _ = exec_in('seal-s2', 's2', ['/maps-search-index', 'seal', '--root', '/candidate'], user='nominatim')
        report['manifest_s2'] = json.loads(out)
        probe('s2', p2['index_release'])
        probe('s1', p1['index_release'])
        exec_in('wrong-database-marker', 's2', ['psql', '-v', 'ON_ERROR_STOP=1', '-d', 'nominatim', '-c', "UPDATE maps_search_release SET index_release='wrong-index'"], user='nominatim')
        out, code = probe('s2', p2['index_release'], required=False)
        assert code == 1 and json.loads(out)['code'] == 'SEARCH_UNAVAILABLE', 'native canaries alone accepted the wrong database identity'
        exec_in('restore-database-marker', 's2', ['psql', '-v', 'ON_ERROR_STOP=1', '-d', 'nominatim', '-c', "UPDATE maps_search_release SET index_release='"+p2['index_release']+"'"], user='nominatim')
        probe('s2', p2['index_release'])
        report['cases_passed'].append('SourceUpdateAndFreshQARetryStayIndependent')
        restored = runtime/'restored'
        shutil.copytree(runtime/'s1', restored)
        restored.chmod(0o777)
        start('restored', mode='restore')
        out, _ = probe('restored', p1['index_release'])
        restored_proof = json.loads(out)
        assert restored_proof['snapshot_sha256'] == m1['snapshot_sha256'] and restored_proof['database_system_id'] != m1['database_system_id'], 'restore must use a new real database cluster with the same snapshot'
        report['restore_proof'] = restored_proof
        exec_in('independent-forward-restored', 'restored', ['python3', '-c', query])
        report['cases_passed'].append('ActualNativeDumpRestoreOnNewDatabaseIdentity')
        call('stop-s2', ['docker', 'stop', '--time', '3', prefix+'-s2'])
        probe('s1', p1['index_release'])
        _, code = probe('s2', p2['index_release'], required=False)
        assert code != 0
        call('restart-s2', ['docker', 'start', prefix+'-s2'])
        waiter = "import urllib.request,time\nfor i in range(100):\n try:\n  urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=2).close();break\n except OSError:time.sleep(.2)\nelse:raise RuntimeError('restarted index unavailable')"
        exec_in('wait-restarted-s2', 's2', ['python3', '-c', waiter])
        out, _ = probe('s2', p2['index_release'])
        assert json.loads(out)['database_system_id'] == report['manifest_s2']['database_system_id'], 'restart rebuilt the database'
        # Observe a real native dependency outage while the API process and
        # container stay live. Earlier SIGSTOP attempts did not create the
        # intended fault and remain failed harness evidence, not recovery proof.
        exec_in('stop-database-restored', 'restored', ['pg_ctlcluster', '16', 'main', 'stop', '--mode', 'fast'])
        _, down = exec_in('observe-database-down', 'restored', ['pg_isready', '--host=/var/run/postgresql'], required=False)
        assert down != 0, 'native database outage was not observed'
        out, code = probe('restored', p1['index_release'], required=False)
        assert code == 1 and json.loads(out)['code'] == 'SEARCH_UNAVAILABLE', 'stopped native database was reported ready'
        settings = '-c listen_addresses= -c shared_buffers=64MB -c maintenance_work_mem=64MB -c work_mem=8MB -c max_connections=20 -c max_locks_per_transaction=512 -c max_parallel_workers_per_gather=0'
        exec_in('restart-database-restored', 'restored', ['pg_ctlcluster', '16', 'main', 'start', '-o', settings])
        recover = "import urllib.request,json,time\nfor i in range(40):\n try:\n  r=json.load(urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=2));assert r['status']==0;print(json.dumps(r));break\n except (OSError,AssertionError):time.sleep(.2)\nelse:raise RuntimeError('native database recovery not observed')"
        exec_in('observe-native-recovery', 'restored', ['python3', '-c', recover])
        probe('restored', p1['index_release'])
        report['cases_passed'].append('ActualEngineOutageRecoveryAndIndependentLastGood')
        dump = runtime/'s1/index.dump'
        original = dump.read_bytes()
        dump.write_bytes(b'corrupt')
        _, code = probe('s1', p1['index_release'], required=False)
        assert code == 1
        dump.write_bytes(original)
        probe('s1', p1['index_release'])
        report['cases_passed'].append('SnapshotCorruptionIsUnavailableAndRestorationRecovers')
        report['status'] = 'passed'
    except Exception as exc:
        report['errors'].append(type(exc).__name__+': '+str(exc))
        (run/'failure.txt').write_text(traceback.format_exc())
        report['status'] = 'failed'
    finally:
        for name in reversed(owned):
            owner, code = call('owner-'+name, ['docker', 'inspect', '--format', '{{index .Config.Labels "mapsservice.p11.run"}}', name], required=False)
            if code or owner.strip() != stamp:
                continue
            call('logs-'+name, ['docker', 'logs', name], required=False)
            call('resources-'+name, ['docker', 'inspect', '--format', '{{json .HostConfig}}', name], required=False)
            call('peak-'+name, ['docker', 'exec', name, 'sh', '-c', 'cat /sys/fs/cgroup/memory.peak; du -sb /var/lib/postgresql/16/main; df -B1 /'], required=False)
            call('scratch-evidence-'+name, ['docker', 'cp', name+':/scratch', str(run/('scratch-'+name))], required=False)
            call('remove-'+name, ['docker', 'rm', '-f', name], required=False)
        report['runtime_directory'] = str(runtime.relative_to(ROOT))
        report['candidate_files_sha256'] = {str(p.relative_to(runtime)):sha(p) for name in ['s1', 's2', 'restored', 'repeat'] for p in (runtime/name).glob('*') if p.is_file()}
        report['inputs_unchanged'] = all(sha(ROOT/p) == digest for p, digest in report['inputs_sha256'].items())
        if not report['inputs_unchanged']:
            report['status'] = 'failed'
            report['errors'].append('Inputs changed during run; retain and rerun affected scope')
        report['finished_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        report['artifacts_sha256'] = {str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
        (run/'report.json').write_text(json.dumps(report, indent=2)+'\n')
        print(json.dumps(dict(evidence=str(run.relative_to(ROOT)), status=report['status'], cases_passed=report['cases_passed'], errors=report['errors']), indent=2), flush=True)
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())

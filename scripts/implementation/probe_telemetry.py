#!/usr/bin/env python3
"""Native P03-T018 HTTP/log/span/metric canaries in a fresh owned workspace."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
CANARIES = ['synthetic-token-telemetry-9271', '41 Synthetic Private Street',
            '77.1234567', '12.7654321', 'private_metadata_key_9271', 'private_metadata_value_9271']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P03/telemetry'/rid
    runtime = ROOT/'.tools/P03/telemetry'/rid
    workspace = runtime/'workspace'
    run.mkdir(parents=True)
    workspace.mkdir(parents=True)
    files = [Path(__file__), ROOT/'go.mod', ROOT/'go.sum', ROOT/'config/toolchain/foundation.json',
             ROOT/'contracts/openapi/maps-v1.json',
             ROOT/'config/technology/P02-candidates.json', ROOT/'Makefile', ROOT/'docs/development/TELEMETRY.md',
             ROOT/'Self-Hosted Maps Server Prompt.md', ROOT/'maps-deep-research-report.md',
             *list((ROOT/'cmd').rglob('*.go')), *list((ROOT/'internal').rglob('*.go')),
             *list((ROOT/'internal/platform/database/sql').rglob('*.sql'))]
    inputs = {str(p.relative_to(ROOT)): sha(p) for p in files}
    for path in files:
        target = workspace/path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly',
               GOCACHE=str(ROOT/'.tools/go-cache'), GOPATH=str(ROOT/'.tools/go-path'),
               MAPS_TELEMETRY_EVIDENCE=str(run))
    go = ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
    commands, errors, cases, processes, handles = [], [], [], [], []
    volume = 'maps-telemetry-'+secrets.token_hex(6)
    label = 'mapsservice.p03.telemetry'
    created = False
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, cases_passed=cases,
                  scope='Fresh isolated Go workspace; actual loopback edge/spatial/routing processes, native HTTP race tests, structured request/span output and finite aggregate metrics. No cross-service DB/engine trace collector, identity/source admission, physical devices or production acceptance.')

    def call(name, argv, cwd=workspace, timeout=90, required=True):
        argv = [str(x) for x in argv]
        try:
            p = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
            out, err, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired:
            out, err, code = '', 'Bounded command timed out', 124
        (run/(name+'.stdout')).write_text(out)
        (run/(name+'.stderr')).write_text(err)
        commands.append(dict(name=name, argv=argv, cwd=str(cwd), exit_code=code))
        if code and required:
            raise RuntimeError(name+' failed; inspect retained output')
        return out, code

    def no_canaries(output):
        for canary in CANARIES:
            if any(value in output for value in [canary, canary.replace(' ', '%20'), canary.replace(' ', '+')]):
                raise ValueError('Synthetic private canary found in normal telemetry')

    def fetch(base, path, method='GET', body=None, expected=200):
        request = urllib.request.Request(base+path, data=body.encode() if body else None, method=method,
                                         headers={'Content-Type':'application/json', 'Authorization':'Bearer '+CANARIES[0],
                                                  'X-Request-ID':CANARIES[0], 'Cookie':'private='+CANARIES[5],
                                                  'Baggage':CANARIES[4]+'='+CANARIES[5],
                                                  'Traceparent':'00-11111111111111111111111111111111-2222222222222222-01'})
        try:
            response = urllib.request.urlopen(request, timeout=3)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read().decode()
            if response.status != expected:
                raise ValueError('Actual process returned an unexpected status')
            return dict(request_id=response.headers.get('X-Request-ID'), status=response.status, body=raw)

    try:
        call('go-version', [go, 'version'])
        platform, _ = call('go-platform', [go, 'env', 'GOOS', 'GOARCH'])
        report['go_platform'] = platform.splitlines()
        endpoint, _ = call('docker-local', ['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):
            raise ValueError('Local default Docker context required for owned sentinel')
        image = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['sentinel_image_pin'] = image
        call('create-sentinel', ['docker','volume','create','--label',label+'='+rid,volume]); created = True
        marker = secrets.token_hex(24)

        def sentinel(name, code):
            return call(name, ['docker','run','--rm','--network','none','--read-only','--memory','64m','--cpus','.5',
                               '--cap-drop','ALL','--mount','type=volume,src='+volume+',dst=/sentinel',image,'python3','-c',code])[0]

        sentinel('sentinel-write', "from pathlib import Path;Path('/sentinel/value').write_text('"+marker+"')")
        call('native-race-canaries', [go,'test','-race','-count=1','-json','-run','^TestTelemetry', './internal/platform/httpapi'], timeout=120)
        events = [json.loads(line) for line in (run/'native-race-canaries.stdout').read_text().splitlines() if line.startswith('{')]
        passed = [event['Test'] for event in events if event.get('Action')=='pass' and 'Test' in event]
        if passed != ['TestTelemetryNativeHTTPPrivacy','TestTelemetryPanicCancellationAndResponseSemantics/dependency_diagnostics_preserve_cause_and_privacy','TestTelemetryPanicCancellationAndResponseSemantics','TestTelemetryConcurrentCardinality']:
            raise ValueError('Incomplete native telemetry tests')
        # Keep the original three top-level inventories; require the new nested
        # diagnostic privacy assertion explicitly instead of hiding its result.
        cases.extend(name for name in passed if '/' not in name)
        ids = set()
        for kind in ['edge', 'spatial', 'routing']:
            binary = runtime/('maps-'+kind)
            call('build-'+kind, [go,'build','-trimpath','-buildvcs=false','-o',binary,'./cmd/maps-'+kind], timeout=120)
            with socket.socket() as reserved:
                reserved.bind(('127.0.0.1', 0)); port = reserved.getsockname()[1]
            base = 'http://127.0.0.1:'+str(port)
            stdout, stderr = (run/(kind+'.stdout')).open('w'), (run/(kind+'.stderr')).open('w')
            handles.extend([stdout, stderr])
            process = subprocess.Popen([str(binary)], cwd=workspace, env=dict(env, MAPS_LISTEN_ADDR='127.0.0.1:'+str(port)), stdout=stdout, stderr=stderr)
            processes.append(process)
            commands.append(dict(name='serve-'+kind, argv=[str(binary)], cwd=str(workspace), environment={'MAPS_LISTEN_ADDR':'127.0.0.1:'+str(port)}))
            deadline = time.monotonic()+8
            while True:
                if process.poll() is not None:
                    raise ValueError('Owned service stopped before accepting requests')
                try:
                    first = fetch(base, '/healthz'); break
                except (OSError, urllib.error.URLError):
                    if time.monotonic() >= deadline: raise TimeoutError('Owned service did not become live')
                    time.sleep(.05)
            observations = [first, fetch(base, '/readyz', expected=503),
                            fetch(base, '/synthetic-token-telemetry-9271/41%20Synthetic%20Private%20Street?private_metadata_key_9271=private_metadata_value_9271', expected=404)]
            if kind == 'edge':
                observations.append(fetch(base, '/api/v1/capabilities'))
            elif kind == 'spatial':
                observations.append(fetch(base, '/api/v1/postal-codes/at-point?lon=77.1234567&lat=12.7654321', expected=503))
            else:
                observations.append(fetch(base, '/api/v1/routes/calculate', method='POST', body='{"locations":[{"lon":77.1234567,"lat":12.7654321},{"lon":77.2,"lat":12.8}],"profile":"car"}', expected=503))
                observations.append(fetch(base, '/api/v1/routes/calculate', method='POST', body='{"address":"41 Synthetic Private Street","private_metadata_key_9271":"private_metadata_value_9271"}', expected=400))
            metrics = fetch(base, '/metrics')
            observations.append(metrics)
            if 'maps_http_requests_total{' not in metrics['body']:
                raise ValueError('Actual process metrics missing')
            no_canaries(metrics['body'])
            process.terminate(); process.wait(timeout=10)
            commands[-1]['exit_code'] = process.returncode
            stdout.close(); stderr.close()
            logs = (run/(kind+'.stderr')).read_text()
            no_canaries(logs)
            records = [json.loads(line) for line in logs.splitlines() if line.startswith('{')]
            if len(records) != 2*len(observations):
                raise ValueError('Actual process lost request/span observations')
            for observation in observations:
                identifier = observation['request_id']
                if not identifier or identifier in ids or identifier == '11111111111111111111111111111111':
                    raise ValueError('Invalid actual process correlation')
                ids.add(identifier)
                group = [row for row in records if row['request_id']==identifier]
                if len(group)!=2 or {r['event'] for r in group}!={'request','span'} or any(r['trace_id']!=identifier or r['service']!=kind or r['status']!=observation['status'] for r in group):
                    raise ValueError('Actual process response lost trace correlation')
                if identifier in metrics['body']:
                    raise ValueError('High-cardinality metric identifier leaked')
            report.setdefault('binary_sha256', {})[kind] = sha(binary)
            (run/(kind+'-observations.json')).write_text(json.dumps(observations, indent=2)+'\n')
        cases.append('ThreeActualProcessesEmitSafeCorrelatedTelemetry')
        if sentinel('sentinel-read', "from pathlib import Path;print(Path('/sentinel/value').read_text())").strip() != marker:
            raise ValueError('Independent sentinel volume changed')
        if any(sha(ROOT/name) != digest or sha(workspace/name) != digest for name, digest in inputs.items()):
            raise ValueError('Source/lock/isolated-input bytes changed during acceptance')
        report.update(independent_volume_preserved=True, original_sources_and_locks_preserved=True, actual_process_http_requests=len(ids))
        cases.append('IndependentVolumeOriginalSourcesAndLocksPreserved')
    except Exception as error:
        errors.append(type(error).__name__+': '+str(error))
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
                try: process.wait(timeout=10)
                except subprocess.TimeoutExpired: process.kill(); process.wait(timeout=3)
        for handle in handles:
            handle.close()
        if created:
            owner, _ = call('sentinel-owner', ['docker','volume','inspect','--format','{{index .Labels "'+label+'"}}', volume], required=False)
            if owner.strip() == rid:
                _, code = call('remove-owned-sentinel', ['docker','volume','rm',volume], required=False)
                if code: errors.append('Owned sentinel cleanup failed')
            else: errors.append('Sentinel owner mismatch; preserved')
        report.update(status='failed' if errors else 'passed', finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      inputs_sha256=inputs, artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
        (run/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)), status=report['status'], cases=len(cases), errors=errors), indent=2))
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Add the fixed tiny synthetic postal fixture to the owned local Maps stack.

Requires the existing local identity/routing fixture. Uses the actual intake,
importer and exact graph builder. No source admission or real source is changed.
"""
from pathlib import Path
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import uuid
import time

import local_identity_stack as stack

ROOT = stack.ROOT
sys.path.insert(0, str(ROOT / 'tools'))
from source_intake import ingest

DATABASE = 'maps-local-identity-database-1'


def call(*args, input=None, timeout=120, env=None):
    result = subprocess.run(list(map(str, args)), cwd=ROOT, input=input,
                            capture_output=True, timeout=timeout, env=env)
    if result.returncode:
        raise RuntimeError('Owned postal fixture operation failed: ' + str(args[0]))
    return result.stdout


def sql(query):
    return call('docker', 'exec', '-i', DATABASE, 'psql', '-X', '-q', '-At',
                '-v', 'ON_ERROR_STOP=1', '-U', 'maps_bootstrap', '-d', 'maps',
                input=query.encode(), timeout=25).decode().strip()


def main():
    if len(sys.argv) != 1 or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):
        raise RuntimeError('Only the default local Docker fixture is supported')
    endpoint = call('docker', 'context', 'inspect', '--format', '{{.Endpoints.docker.Host}}').decode().strip()
    owner = call('docker', 'inspect', '--format', '{{index .Config.Labels "com.docker.compose.project"}}', DATABASE).decode().strip()
    if not endpoint.startswith('unix://') or owner != stack.PROJECT:
        raise RuntimeError('Owned local Maps database required')
    go = Path(os.environ['GOROOT']) / 'bin/go'
    fixtures = ROOT / 'tests/fixtures/local-stack/postal'
    hashes = {name: hashlib.sha256((fixtures / (name + '.json')).read_bytes()).hexdigest()
              for name in ('directory', 'boundaries', 'coverage')}
    release = str(uuid.uuid5(uuid.NAMESPACE_URL, 'maps-local-postal-v1:' + json.dumps(hashes, sort_keys=True)))
    remote = '/tmp/maps-postal-fixture-' + uuid.uuid4().hex
    report = {'release': release, 'synthetic': True, 'production_admitted': False,
              'inputs_sha256': hashes, 'steps': [], 'remote_cleanup': False}
    with tempfile.TemporaryDirectory(prefix='maps-local-postal-') as raw:
        folder = Path(raw)
        source = folder / 'source'
        source.mkdir()
        for role in hashes:
            body = (fixtures / (role + '.json')).read_bytes()
            manifest, path = ingest(source, {'source_id': 'local-stack-synthetic-' + role,
                                            'synthetic': True, 'crs_declared': 'EPSG:4326'}, io.BytesIO(body))
            assert manifest['synthetic'] is True and manifest['production_admitted'] is False
            shutil.copyfile(path, source / (role + '-manifest.json'))
        # Socket access stays inside this owned container. This file contains
        # no password and is never mounted in an application service.
        dsn = folder / 'local-dsn'
        dsn.write_text('postgres://maps_bootstrap@localhost/maps?host=/var/run/postgresql&sslmode=disable\n')
        dsn.chmod(0o600)
        env = dict(os.environ, **stack.go_environment(), GOOS='linux', GOARCH='arm64')
        for tool in ('maps-postal-import', 'maps-postal-graph'):
            call(go, 'build', '-trimpath', '-o', folder / tool, './cmd/' + tool, env=env)
        try:
            call('docker', 'cp', str(folder) + '/.', DATABASE + ':' + remote)
            existing = sql(f"SELECT count(*) FROM ingest.postal_batches WHERE release_id='{release}'")
            if existing == '0':
                args = ['docker', 'exec', DATABASE, remote + '/maps-postal-import', '--root', remote + '/source',
                        '--release', release, '--dsn-file', remote + '/local-dsn', '--local-insecure']
                for role in hashes:
                    args += ['--' + role + '-manifest', role + '-manifest.json']
                staged = json.loads(call(*args))
                assert staged['status'] == 'staged' and staged['production_admitted'] is False
                report['steps'].append({'stage': 'import', 'counts': staged['counts']})
            # Reuse only the exact fixed source bytes; an unrelated existing
            # release is never treated as this fixture or overwritten.
            for role, digest in hashes.items():
                assert sql(f"SELECT source_sha256 FROM ingest.postal_sources WHERE release_id='{release}' AND role='{role}'") == digest
            sql(f"""BEGIN;
              INSERT INTO spatial.postal_releases VALUES('{release}','IN','synthetic','{release}','{release}','{release}',true,true) ON CONFLICT DO NOTHING;
              INSERT INTO spatial.postal_sources SELECT release_id,role,source_id,source_sha256,NULL,NULL FROM ingest.postal_sources WHERE release_id='{release}' ON CONFLICT DO NOTHING;
              INSERT INTO spatial.postal_codes SELECT release_id,postal_code,status,directory_present,true FROM ingest.postal_codes WHERE release_id='{release}' ON CONFLICT DO NOTHING;
              INSERT INTO spatial.postal_offices SELECT release_id,postal_code,source_office_id,original_record FROM ingest.postal_offices WHERE release_id='{release}' ON CONFLICT DO NOTHING;
              INSERT INTO spatial.postal_boundaries SELECT release_id,postal_code,array_agg(source_feature_id ORDER BY source_feature_id),public.ST_Multi(public.ST_CollectionExtract(public.ST_Collect(canonical),3)) FROM ingest.postal_boundaries WHERE release_id='{release}' GROUP BY release_id,postal_code ON CONFLICT DO NOTHING;
              INSERT INTO spatial.postal_coverage SELECT release_id,region_id,purpose,canonical FROM ingest.postal_coverage WHERE release_id='{release}' ON CONFLICT DO NOTHING;
              COMMIT;""")
            graph = json.loads(call('docker', 'exec', DATABASE, remote + '/maps-postal-graph', '--release', release,
                                    '--dsn-file', remote + '/local-dsn', '--synthetic', '--local-insecure'))
            assert graph['status'] == 'built'
            report['steps'].append({'stage': 'graph', 'codes': graph['codes'], 'candidate_pairs': graph['candidate_pairs']})
        finally:
            call('docker', 'exec', DATABASE, 'rm', '-rf', '--', remote)
            report['remote_cleanup'] = True
        compose = stack.RUNTIME / 'compose.env'
        lines = [line for line in compose.read_text().splitlines() if not line.startswith('MAPS_SYNTHETIC_POSTAL_RELEASE=')]
        values = dict(line.split('=', 1) for line in lines if '=' in line and not line.startswith('#'))
        volume = 'maps-local-identity-postal-inputs'
        exists = subprocess.run(['docker','volume','inspect',volume],capture_output=True)
        if exists.returncode == 0:
            owned = json.loads(exists.stdout)[0].get('Labels') or {}
            assert owned.get('maps.local.feature') == 'postal'
        else:
            call('docker','volume','create','--label','maps.local.feature=postal',volume)
        call('docker','run','--rm','--network','none','--read-only','--user','0',
             '--mount','type=volume,src='+values['MAPS_SYNTHETIC_ROUTING_INPUTS']+',dst=/source,readonly',
             '--mount','type=volume,src='+volume+',dst=/target',
             '--entrypoint','/bin/sh',values['MAPS_POSTGIS_IMAGE'],'-c',
             'install -o 65532 -g 65532 -m 0400 /source/coverage-dsn /target/coverage-dsn && install -o 65532 -g 65532 -m 0400 /source/database-ca.pem /target/database-ca.pem && test ! -e /target/selection-dsn')
        lines = [line for line in lines if not line.startswith('MAPS_SYNTHETIC_POSTAL_INPUTS=')]
        compose.write_text('\n'.join(lines) + '\nMAPS_SYNTHETIC_POSTAL_RELEASE=' + release + '\nMAPS_SYNTHETIC_POSTAL_INPUTS=' + volume + '\n')
        compose_args=stack.compose_command()
        if ROOT/'deploy/compose.local-postal.json' not in compose_args:compose_args+=['--file',ROOT/'deploy/compose.local-postal.json']
        call(*compose_args, 'up', '--no-deps',
             '--force-recreate', '--detach', '--wait', '--wait-timeout', '120', 'spatial',timeout=150)
        report['steps'].append({'stage': 'spatial', 'status': 'healthy'})
        receipt = stack.RUNTIME / 'postal-fixture.json'
        receipt.write_text(json.dumps(report, indent=2) + '\n')
        print('The local synthetic postal fixture is ready. Receipt: ' + str(receipt))


if __name__ == '__main__':
    started = time.monotonic()
    run_id = uuid.uuid4().hex
    try:
        main()
    except Exception as error:
        failure = {'operation':'local_postal_fixture','stage':'setup','run_id':run_id,
                   'elapsed_seconds':round(time.monotonic()-started,3),'cause':type(error).__name__,
                   'status':'failed','production_admitted':False}
        folder = stack.RUNTIME/'postal-attempts'
        folder.mkdir(exist_ok=True)
        (folder/(run_id+'.json')).write_text(json.dumps(failure,indent=2)+'\n')
        print(json.dumps(failure),file=sys.stderr)
        raise SystemExit(1)


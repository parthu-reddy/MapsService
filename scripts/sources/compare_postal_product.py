#!/usr/bin/env python3
"""Compare frozen actual-source references with the existing product SQL.

This uses an owned, network-isolated disposable PostGIS. No source is admitted,
no release is seeded, and no synthetic label is applied to the source geometry.
"""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/dev'))
from owned_process import install_cancellation, run


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def oriented_de9im(matrix, reverse=False):
    # I/B/E intersections form a3x3matrix. Swapping the two geometries transposes
    # it; a symmetric relation name does not make every matrix entry symmetric.
    if not isinstance(matrix,str) or not re.fullmatch(r'[F012]{9}',matrix):
        raise ValueError('INVALID_REFERENCE_TOPOLOGY')
    return ''.join(matrix[col*3+row]for row in range(3)for col in range(3)) if reverse else matrix


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--reference', type=Path, required=True)
    ap.add_argument('--output', type=Path, required=True)
    args = ap.parse_args(); install_cancellation()
    out = args.output.resolve(); out.relative_to(ROOT/'evidence')
    out.mkdir(parents=True, exist_ok=False)
    at = time.monotonic(); name = 'maps-postal-reference-'+secrets.token_hex(6)
    report = dict(status='failed', operation='postal_product_reference', stage='inputs',
                  run_id=name, errors=[], production_ready=False, source_admitted=False,
                  original_P07_T030_complete=False)
    owned = False

    def call(stage, argv, *, timeout=20, required=True):
        # SQL/geometry is retained only in the owned evidence, never error text.
        start = time.monotonic()
        result = run(argv, cwd=ROOT, timeout=timeout)
        (out/(stage+'.stdout')).write_text(result.stdout)
        (out/(stage+'.stderr')).write_text(result.stderr)
        report.setdefault('commands', []).append(dict(stage=stage, argv=argv,
            exit_code=result.returncode, elapsed_seconds=time.monotonic()-start))
        if required and result.returncode:
            raise ValueError('COMMAND_FAILED:'+stage)
        return result

    try:
        ref = args.reference.resolve(); parent = json.loads(ref.read_text())
        assert parent['status'] == 'passed_source_mathematics', 'REFERENCE_NOT_PASSED'
        assert all(sha(ROOT/n) == want for n,want in parent['inputs_sha256'].items()), 'REFERENCE_INPUT_CHANGED'
        features_path = ref.parent/'selected-source-features.geojson'
        assert sha(features_path) == parent['artifacts_sha256'][features_path.name], 'REFERENCE_CHANGED'
        features = json.loads(features_path.read_text())
        by_code = {str(f['properties']['Pincode']): f['geometry'] for f in features['features']}
        assert 1 <= len(by_code) <= 20, 'FEATURE_LIMIT'
        migration = ROOT/'internal/platform/database/sql/migrations/0010_postal_graph_builds.sql'
        original = migration.read_text()
        start = original.index('CREATE FUNCTION spatial.postal_relation_v1(')
        end = original.index('END $$;', start)+len('END $$;')
        function = original[start:end]
        assert function.count('CREATE FUNCTION') == 1, 'FUNCTION_BOUNDARY_CHANGED'
        (out/'setup.sql').write_text('CREATE EXTENSION IF NOT EXISTS postgis; CREATE SCHEMA spatial;\n'+function+'\n')
        pins = ROOT/'config/toolchain/stack-images.json'
        image = json.loads(pins.read_text())['postgis']
        report['inputs_sha256'] = {str(p.relative_to(ROOT)): sha(p) for p in
            [Path(__file__).resolve(), ROOT/'scripts/dev/owned_process.py', ref, features_path, migration, pins]}
        context = call('local-context', ['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        assert context.stdout.strip().startswith('unix://') and not os.environ.get('DOCKER_HOST') and not os.environ.get('DOCKER_CONTEXT'), 'LOCAL_DOCKER_REQUIRED'
        owned = True
        call('start', ['docker','run','--detach','--name',name,'--label','mapsservice.postal.reference='+name,
            '--pull','never','--network','none','--memory','268435456','--memory-swap','268435456',
            '--cpus','1','--pids-limit','128','--read-only','--security-opt','no-new-privileges:true',
            '--tmpfs','/var/lib/postgresql:rw,size=134217728','--tmpfs','/var/run/postgresql:rw,size=1048576',
            '--tmpfs','/tmp:rw,size=33554432','--env','POSTGRES_HOST_AUTH_METHOD=trust',
            '--mount',f'type=bind,src={out},dst=/qa,readonly', image], timeout=25)
        for _ in range(60):
            # The image starts a temporary Unix-only bootstrap server. Wait for
            # the final TCP listener so its normal bootstrap shutdown cannot
            # interrupt the first SQL command.
            if run(['docker','exec',name,'pg_isready','-h','127.0.0.1','-U','postgres'],cwd=ROOT,timeout=5).returncode == 0:
                break
            time.sleep(.2)
        else:
            raise ValueError('POSTGIS_NOT_READY')
        call('setup', ['docker','exec',name,'psql','-X','-v','ON_ERROR_STOP=1','-U','postgres','-f','/qa/setup.sql'])
        queries = ['BEGIN READ ONLY; SET LOCAL statement_timeout=\'10s\';']
        cases = parent['pairs']
        for case in cases:
            for reverse in [False, True]:
                left, right = case['left'], case['right']
                if reverse:
                    left, right = right, left
                # Parsed geometries are serialized as JSON, with no user SQL.
                a, b = [json.dumps(by_code[c], separators=(',',':')) for c in [left,right]]
                assert "'" not in a+b, 'GEOMETRY_ENCODING'
                key = case['id']+('_reverse' if reverse else '_forward')
                assert re.fullmatch(r'[a-z0-9_-]{1,80}',key), 'INVALID_CASE_ID'
                queries.append("SELECT jsonb_build_object('id', '"+key+"','actual',"
                    "spatial.postal_relation_v1(public.ST_SetSRID(public.ST_GeomFromGeoJSON('"+a+"'),4326),"
                    "public.ST_SetSRID(public.ST_GeomFromGeoJSON('"+b+"'),4326)))::text;")
        queries.append('ROLLBACK;')
        sql = '\n'.join(queries)+'\n'; (out/'queries.sql').write_text(sql)
        report['stage'] = 'product_comparison'
        actual = call('comparisons', ['docker','exec',name,'psql','-X','-q','-t','-A',
                      '-v','ON_ERROR_STOP=1','-U','postgres','-f','/qa/queries.sql'], timeout=30)
        rows = [json.loads(line) for line in actual.stdout.splitlines() if line.startswith('{')]
        assert len(rows) == 2*len(cases), 'INCOMPLETE_OBSERVATIONS'
        for number,(row, case) in enumerate(zip(rows, [c for c in cases for _ in range(2)])):
            value = row['actual']
            assert value['relation'] == case['relation'], 'PRODUCT_RELATION_MISMATCH'
            expected_topology=oriented_de9im(case['de9im'],reverse=number%2==1)
            assert value['de9im'] == expected_topology, 'PRODUCT_TOPOLOGY_MISMATCH'
            row['reference_de9im']=expected_topology
            error = abs(value['shared_border_m']-case['shared_boundary_m'])
            row['reference_shared_border_m'] = case['shared_boundary_m']
            row['length_error_m'] = error
            assert error <= .001, 'PRODUCT_LENGTH_MISMATCH'
        (out/'observations.json').write_text(json.dumps(rows,indent=2)+'\n')
        call('version', ['docker','exec',name,'psql','-X','-t','-A','-U','postgres','-c',
                        'SELECT public.PostGIS_Full_Version();'])
        assert all(sha(ROOT/n) == want for n,want in report['inputs_sha256'].items()), 'INPUT_CHANGED'
        report.update(status='passed', stage='complete', pairs=len(cases), directions=len(rows),
                      max_length_error_m=max(r['length_error_m'] for r in rows), image=image,
                      remaining_original_assertions=['Official canonical source admission',
                          'Admitted postal/adjacency release pair and product release acceptance'])
    except Exception as error:
        report['errors'].append(str(error) if isinstance(error,(AssertionError,ValueError)) else type(error).__name__)
    finally:
        if owned:
            try:
                call('database-logs', ['docker','logs','--tail','100',name], required=False)
                owner = call('cleanup-owner', ['docker','inspect','--format',
                    '{{index .Config.Labels "mapsservice.postal.reference"}}',name], required=False)
                if owner.returncode == 0:
                    assert owner.stdout.strip() == name, 'OWNER_CHANGED'
                    call('cleanup', ['docker','rm','--force',name])
                    report['owned_cleanup'] = 'removed'
                else:
                    absent = call('cleanup-absence', ['docker','ps','-a','--filter','name=^/'+name+'$',
                                                      '--format','{{.Names}}'])
                    assert not absent.stdout.strip(), 'CLEANUP_UNVERIFIED'
                    report['owned_cleanup'] = 'absent'
            except Exception:
                report.update(status='failed'); report['errors'].append('OWNED_CLEANUP_FAILED')
        report.update(elapsed_seconds=time.monotonic()-at, finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        report['artifacts_sha256'] = {p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps({k:report[k] for k in ['status','pairs','directions','errors','elapsed_seconds'] if k in report}))
    return report['status'] != 'passed'


if __name__ == '__main__':
    raise SystemExit(main())

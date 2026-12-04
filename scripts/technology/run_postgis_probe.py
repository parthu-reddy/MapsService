#!/usr/bin/env python3
"""Exercise pinned PostGIS and Martin in a bounded, isolated local experiment."""
from pathlib import Path
import datetime
import argparse
import base64
import hashlib
import json
import os
import secrets
import subprocess
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_probe_output(output):
    rows = [line[len('P02_RESULT:'):] for line in output.splitlines() if line.startswith('P02_RESULT:')]
    if len(rows) != 1:
        raise ValueError('Expected exactly one explicitly framed SQL result')
    result = json.loads(rows[0])
    if not isinstance(result, dict) or result.get('feature_count') != 4:
        raise ValueError('Unexpected probe result shape')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--local-native',action='store_true',help='Use the immutable local ARM64 fixture PostGIS pin');args=parser.parse_args()
    run_id = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P02/postgis-martin'/run_id
    run.mkdir(parents=True)
    runtime = ROOT/'.tools/P02'/run_id
    runtime.mkdir(parents=True, mode=0o700)
    lock_path = ROOT/'config/technology/P02-candidates.json'
    sql_path = ROOT/'experiments/P02/postgis-probe.sql'
    client_path = ROOT/'experiments/P02/http-probe-client.py'
    lock = json.loads(lock_path.read_text())
    local_pins=ROOT/'config/toolchain/stack-images.json'
    db_image=json.loads(local_pins.read_text())['postgis'] if args.local_native else lock['images']['postgis']['platforms']['linux/amd64']
    db_platform='linux/arm64' if args.local_native else 'linux/amd64'
    label = 'mapsservice.p02.run='+run_id
    prefix = 'maps-p02-'+secrets.token_hex(5)
    network, db, martin = prefix+'-net', prefix+'-db', prefix+'-martin'
    commands, resources, errors = [], [], []
    report = {'run_id':run_id, 'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'scope':'Synthetic PostGIS primitives and Martin SQL tile interoperability, not complete P02 acceptance',
              'inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in (lock_path,sql_path,client_path,Path(__file__))},
              'platforms':{'postgis':'linux/amd64 (emulated on local arm64)', 'martin':'linux/arm64 (native)'},
              'commands':commands, 'errors':errors, 'production_ready':False}
    if args.local_native:
        report['inputs_sha256'][str(local_pins.relative_to(ROOT))]=sha(local_pins)
        report['platforms']['postgis']='linux/arm64 (native local fixture)'
    report['database_image_pin']=db_image

    def command(name, argv, *, data=None, timeout=60, required=True):
        started = datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:
            p = subprocess.run(argv, input=data, capture_output=True, text=True, timeout=timeout)
            stdout, stderr, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as exc:
            stdout = (exc.stdout or b'').decode() if isinstance(exc.stdout,bytes) else (exc.stdout or '')
            stderr, code = 'Timed out', 124
        (run/(name+'.stdout')).write_text(stdout)
        (run/(name+'.stderr')).write_text(stderr)
        commands.append({'name':name,'argv':argv,'started_at_utc':started,
                         'exit_code':code,'stdin_sha256':hashlib.sha256(data.encode()).hexdigest() if data else None,
                         'stdout':name+'.stdout','stderr':name+'.stderr'})
        if required and code:
            raise RuntimeError(name+' failed; see retained stderr')
        return stdout, code

    try:
        context,_ = command('context',['docker','context','show'])
        server,_ = command('server',['docker','version','--format','{{json .Server}}'])
        report['engine'] = json.loads(server)
        # This runner must never operate against an arbitrary remote production daemon.
        if context.strip() not in ('desktop-linux','default'):
            raise RuntimeError('Select a local development Docker context before this experiment')
        endpoint,_ = command('endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://'):
            raise RuntimeError('Only a local Unix-socket development engine is supported')
        command('create-network',['docker','network','create','--internal','--label',label,network])
        resources.append(('network',network))
        password = secrets.token_urlsafe(30)
        env_file = runtime/'database.env'
        env_file.write_text('POSTGRES_PASSWORD='+password+'\nPOSTGRES_DB=probe\n')
        env_file.chmod(0o600)
        command('start-db',['docker','run','--detach','--name',db,'--label',label,
                           '--network',network,'--platform',db_platform,'--memory','768m','--cpus','1',
                           '--pids-limit','256','--tmpfs','/var/lib/postgresql:rw,size=536870912',
                           '--env-file',str(env_file),db_image],timeout=180)
        resources.append(('container',db))
        for attempt in range(60):
            # The image first starts a Unix-socket-only temporary server before
            # creating POSTGRES_DB. Probe TCP so that temporary readiness cannot
            # race the real database initialization.
            _,code = command('db-ready-'+str(attempt),['docker','exec',db,'pg_isready','-h','127.0.0.1','-U','postgres','-d','probe'],required=False)
            if code == 0:
                break
            time.sleep(1)
        else:
            raise RuntimeError('Database did not become ready within 60 probes')
        sql_result,_ = command('sql',['docker','exec','-i',db,'psql','-X','-At','-v','ON_ERROR_STOP=1','-U','postgres','-d','probe'],data=sql_path.read_text())
        report['database_results'] = parse_probe_output(sql_result)
        # Credentials live only in an ignored local file / transient stdin. Never
        # log an environment inspection or a connection URI containing a password.
        reader_password = secrets.token_hex(32)
        reader_sql = "CREATE ROLE probe_reader LOGIN PASSWORD '"+reader_password+"'; GRANT USAGE ON SCHEMA public TO probe_reader; GRANT SELECT ON public.probe_features TO probe_reader;"
        command('reader-role',['docker','exec','-i',db,'psql','-X','-At','-v','ON_ERROR_STOP=1','-U','postgres','-d','probe'],data=reader_sql)
        martin_env = runtime/'martin.env'
        martin_env.write_text('DATABASE_URL=postgres://probe_reader:'+reader_password+'@'+db+':5432/probe\n')
        martin_env.chmod(0o600)
        # Martin 2.0 reads no DATABASE_URL by itself; the config file names it (auto-publish of the probe table).
        martin_config = runtime/'martin.yaml'
        martin_config.write_text("postgres:\n  connection_string: '${DATABASE_URL}'\n")
        martin_image = lock['images']['martin']['platforms']['linux/arm64']
        command('start-martin',['docker','run','--detach','--name',martin,'--label',label,
                               '--network',network,'--platform','linux/arm64','--memory','256m','--cpus','1',
                               '--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
                               '--env-file',str(martin_env),'--mount','type=bind,src='+str(martin_config)+',dst=/martin.yaml,readonly',
                               martin_image,'--config','/martin.yaml'],timeout=180)
        resources.append(('container',martin))
        # Internal Docker networks intentionally do not publish host ports.
        # Fetch from a bounded client on that network; neither service receives
        # an external network or a database port exposed on the host.
        client_image=lock['images']['valhalla']['platforms']['linux/arm64']
        fetched,_=command('http-probe',['docker','run','--rm','--label',label,'--network',network,
                                      '--memory','128m','--cpus','0.5','--read-only','--cap-drop','ALL',
                                      '--mount','type=bind,src='+str(client_path)+',dst=/probe.py,readonly',
                                      client_image,'python3','/probe.py','http://'+martin+':3000'],timeout=90)
        fetched=json.loads(fetched)
        (run/'catalog.json').write_text(json.dumps(fetched['catalog'],indent=2)+'\n')
        if 'probe_features' not in fetched['catalog'].get('tiles',{}):
            raise RuntimeError('Expected published fixture table missing from Martin catalog')
        tile=base64.b64decode(fetched['tile_base64'],validate=True)
        report['tile']={**fetched['tile'],'path':'tile.mvt','bytes':len(tile),'sha256':hashlib.sha256(tile).hexdigest()}
        (run/'tile.mvt').write_bytes(tile)
        if not tile or len(tile)>1_000_000:
            raise RuntimeError('Tile empty or exceeds bounded probe limit')
        (run/'tilejson.json').write_text(json.dumps(fetched['tilejson'],indent=2)+'\n')
        # The reader must be unable to mutate its public source table.
        denied,_ = command('reader-denied',['docker','exec','-i',db,'psql','-X','-At','-v','ON_ERROR_STOP=1','-U','postgres','-d','probe'],
                           data='SET ROLE probe_reader; INSERT INTO public.probe_features SELECT * FROM public.probe_features;',required=False)
        if commands[-1]['exit_code'] == 0:
            raise RuntimeError('Read-only source role unexpectedly permitted writes')
        report['checks_passed']=['8 exact topology fixtures','shared boundary all matches','hole excluded','multipart coverage',
                                 'arbitrary JSONB types and Unicode','Martin catalog','HTTP MVT response','reader write denied']
        report['outcome']='passed_engine_primitives_pending_independent_tile_decode'
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
        report['outcome']='failed'
    finally:
        for kind,name in reversed(resources):
            if kind=='container':
                # Martin can print a connection URI; suppress password patterns
                # by not collecting its logs. Postgres logs contain no URI.
                if name==db:
                    command('database-log',['docker','logs',name],required=False)
                actual,_=command('verify-label-'+kind+name,['docker',kind,'inspect','--format','{{index .Config.Labels "mapsservice.p02.run"}}',name],required=False)
                if actual.strip()==run_id:
                    command('remove-'+kind+name,['docker','rm','--force','--volumes',name],required=False)
                else:
                    errors.append('Cleanup label mismatch for '+name)
            else:
                actual,_=command('verify-network-label',['docker','network','inspect','--format','{{index .Labels "mapsservice.p02.run"}}',name],required=False)
                if actual.strip()==run_id:
                    command('remove-network',['docker','network','rm',name],required=False)
                else:
                    errors.append('Cleanup network label mismatch')
        # Remove only the two generated credential files belonging to this run.
        for name in ('database.env','martin.env'):
            (runtime/name).unlink(missing_ok=True)
        report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'outcome':report['outcome'],'errors':errors,'evidence':str(run.relative_to(ROOT))},indent=2))
    return 1 if errors else 0


if __name__=='__main__':
    raise SystemExit(main())

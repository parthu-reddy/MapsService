#!/usr/bin/env python3
"""Bounded real-dependency readiness recovery; no data/identity admission."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import secrets
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P03/readiness-recovery'/rid
    runtime = ROOT/'.tools/P03/readiness'/rid
    private = runtime/'private'
    run.mkdir(parents=True)
    private.mkdir(parents=True, mode=0o700)
    control = runtime/'control'
    control.mkdir()
    project = 'maps-ready-'+secrets.token_hex(5)
    label = 'mapsservice.p03.run='+rid
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'),
               CGO_ENABLED='0', GOOS='linux', GOARCH='arm64', GOFLAGS='-mod=readonly')
    go = str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go')
    passwords = [secrets.token_hex(32) for _ in range(3)]
    commands, errors, phases = [], [], []
    started = client_started = False
    client = project+'-client'
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, phases=phases, compose_project=project,
                  scope='Authenticated PostGIS/Valkey dependency and real HTTP readiness adapter recovery. Synthetic isolated infrastructure harness; no usable data release, identity recovery, rendered journey, full P03-T008 or production acceptance.',
                  production_ready=False)

    def call(name, argv, *, required=True, timeout=90, input_text=None):
        try:
            p = subprocess.run(argv, cwd=ROOT, env=env, text=True, capture_output=True,
                               timeout=timeout, input=input_text)
            out, err, code = p.stdout, p.stderr, p.returncode
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout.decode() if isinstance(exc.stdout, bytes) else exc.stdout or ''
            err, code = 'Timed out', 124
        for password in passwords:
            out, err = out.replace(password, '[REDACTED]'), err.replace(password, '[REDACTED]')
        (run/(name+'.stdout')).write_text(out)
        (run/(name+'.stderr')).write_text(err)
        commands.append(dict(name=name, argv=argv, exit_code=code,
                             stdin='private fixture input withheld' if input_text else None))
        if required and code:
            raise RuntimeError(name+' failed; retained output')
        return out, code

    def wait_ack(phase):
        deadline = time.monotonic()+40
        while time.monotonic() < deadline:
            if (control/'ack.json').is_file():
                value = json.loads((control/'ack.json').read_text())
                if value.get('phase') == phase:
                    phases.append(value)
                    (run/(phase+'.json')).write_text(json.dumps(value, indent=2)+'\n')
                    return
            time.sleep(.1)
        raise TimeoutError('No acknowledged phase '+phase)

    def request(phase):
        (control/'request.tmp').write_text(phase)
        (control/'request.tmp').replace(control/'request')

    base = ['docker','compose','--project-name',project,'--file',str(run/'compose.json'),'--env-file',str(runtime/'compose.env')]
    try:
        endpoint, _ = call('docker-local',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://'):
            raise ValueError('Local Unix Docker required')
        pins = json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
        for name, password in zip(['database_password','cache_password'],passwords):
            (private/name).write_text(password+'\n')
            (private/name).chmod(0o444)
        (private/'cache.conf').write_text('bind 0.0.0.0\nprotected-mode yes\nsave ""\nappendonly no\nmaxmemory 96mb\nrequirepass '+passwords[1]+'\n')
        (private/'cache.conf').chmod(0o444)
        (private/'database_dsn').write_text('postgres://foundation_probe:'+passwords[2]+'@database:5432/maps?sslmode=disable\n')
        compose = json.loads((ROOT/'deploy/compose.json').read_text())
        compose['services'] = {name:compose['services'][name] for name in ['database','cache']}
        compose['networks'] = {'data':{'internal':True,'labels':{'mapsservice.p03.run':rid}}}
        compose['volumes']['database']['labels'] = {'mapsservice.p03.run':rid}
        for service in compose['services'].values():
            service['labels'] = {'mapsservice.p03.run':rid}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        values = dict(MAPS_REPO_ROOT=str(ROOT),MAPS_RUNTIME_DIR=str(runtime),MAPS_POSTGIS_IMAGE=pins['postgis'],MAPS_CACHE_IMAGE=pins['cache'])
        (runtime/'compose.env').write_text(''.join(k+'='+v+'\n' for k,v in values.items()))
        call('build-integration',[go,'test','-tags','integration','-c','-o',str(runtime/'readiness.test'),'./internal/platform/readiness'],timeout=120)
        report['binary_sha256'] = sha(runtime/'readiness.test')
        report['image_pins'] = pins
        started = True
        call('start-dependencies',base+['up','--detach','--wait','--wait-timeout','70'],timeout=110)
        call('private-fixture-role',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-v','ON_ERROR_STOP=1'],input_text="CREATE ROLE foundation_probe LOGIN PASSWORD '"+passwords[2]+"' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;\nCREATE TABLE public.readiness_sentinel(value text PRIMARY KEY);\nINSERT INTO public.readiness_sentinel VALUES ('preserved');\n")
        image = json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        client_started = True
        call('start-integration',['docker','run','--detach','--name',client,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','192m','--cpus','.5','--pids-limit','64','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_PROBE_CONTROL=/control','--mount','type=bind,src='+str(runtime/'readiness.test')+',dst=/probe,readonly','--mount','type=bind,src='+str(control)+',dst=/control','--mount','type=bind,src='+str(private/'database_dsn')+',dst=/secrets/database_dsn,readonly','--mount','type=bind,src='+str(private/'cache_password')+',dst=/secrets/cache_password,readonly',image,'/probe','-test.v','-test.run','^TestNativeDependencyRecovery$','-test.timeout','180s'])
        wait_ack('initial')
        for service in ['database','cache']:
            call('stop-'+service,base+['stop','--timeout','5',service],timeout=20)
            request(service+'-down');wait_ack(service+'-down')
            call('restore-'+service,base+['up','--detach','--wait','--wait-timeout','60',service],timeout=90)
            request(service+'-up');wait_ack(service+'-up')
        request('cancel');wait_ack('cancelled')
        code, _ = call('wait-integration',['docker','wait',client],timeout=20)
        if code.strip() != '0':
            raise ValueError('Integration test failed')
        value, _ = call('sentinel-after',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT value FROM public.readiness_sentinel'])
        if value.strip() != 'preserved':
            raise ValueError('Acknowledged fixture not preserved')
        report.update(outcome='passed_infrastructure_dependency_recovery',bad_credentials_rejected=True,database_sentinel_preserved=True)
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
    finally:
        if client_started:
            call('integration-logs',['docker','logs',client],required=False)
            owner, _ = call('client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p03.run"}}',client],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-owned-client',['docker','rm','--force',client],required=False)
                if code:errors.append('Owned client cleanup failed')
            else:errors.append('Client owner mismatch; retained')
        if started:
            call('dependency-logs',base+['logs','--no-color','--tail','60'],required=False)
            _,code=call('cleanup-owned-stack',base+['down','--volumes'],required=False)
            if code:errors.append('Owned stack cleanup failed')
        report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        inputs=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'deploy/cache-health.sh',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json']
        inputs+=list((ROOT/'internal').rglob('*.go'))
        report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in inputs}
        report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),outcome=report['outcome'],errors=errors),indent=2))
    return bool(errors)


if __name__=='__main__':
    raise SystemExit(main())

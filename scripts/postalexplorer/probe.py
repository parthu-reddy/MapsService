#!/usr/bin/env python3
"""Bounded release-pinned public postal API against isolated native PostGIS/HTTPS."""
from pathlib import Path
import datetime
import hashlib
import io
import socket,time,urllib.request
import json
import os
import secrets
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation,run as owned_run
sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    install_cancellation()
    forwarded=sys.argv[1:]
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P07/explorer-fixture-runs'/stamp
    runtime=ROOT/'.tools/P07/explorer'/stamp
    private=runtime/'private';fixtures=runtime/'fixtures';results=run/'results'
    run.mkdir(parents=True);private.mkdir(parents=True,mode=0o700);fixtures.mkdir();results.mkdir()
    project='maps-postal-explorer-'+secrets.token_hex(5);client=project+'-client'
    passwords={k:secrets.token_hex(32) for k in ['operator','spatial']}
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',
             GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
    for k in list(env):
        # How the browser suite draws and when it stops are the caller's to say.
        if k.startswith(('MAPS_','COMPOSE_')) and not k.startswith('MAPS_E2E_'):env.pop(k)
    go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],
                scope='Actual Go public postal API over HTTPS and real PostGIS with P04 intake/staging of tiny self-authored sources. Browser journeys use actual postal handler/store with authored synthetic graph, no graph generation/admission/India/production claim.',production_ready=False)
    paths=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/postal/update_contract.py',ROOT/'scripts/mapexperience/probe.py',ROOT/'tests/e2e/serve-workspace.mjs',ROOT/'tests/e2e/release-fixture.mjs',ROOT/'tests/e2e/postalexplorer.config.ts',*list((ROOT/'tests/e2e/postalexplorer').glob('*.ts')),*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()],ROOT/'Makefile',ROOT/'deploy/Caddyfile.production.example',ROOT/'tools/source_intake.py',ROOT/'contracts/schemas/source-manifest.schema.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json']
    for d in ['internal/postal','internal/spatial','internal/ingestion','internal/platform/database','internal/platform/httpapi','internal/platform/server','internal/platform/readiness','cmd/maps-spatial']:
        paths += [p for p in (ROOT/d).rglob('*') if p.suffix in {'.go','.sql'}]
    paths += [ROOT/'docs/development/POSTAL-API.md', ROOT/'contracts/openapi/maps-v1.json',ROOT/'scripts/postal/check_contract.mjs',ROOT/'apps/web/package-lock.json', *list((ROOT/'tests/fixtures/postal').glob('*.json'))]
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    sources={p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    started=client_started=False
    def call(name,args,required=True,timeout=120,custom_env=None):
        start=datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:
            p=owned_run(args,cwd=ROOT,env=custom_env or env,timeout=timeout)
            out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as e:
            out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out
            err='Bounded command timed out';code=124
        for password in passwords.values():out=out.replace(password,'[REDACTED]');err=err.replace(password,'[REDACTED]')
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        report['commands'].append(dict(name=name,argv=args,started_at_utc=start,exit_code=code,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        if required and code:raise ValueError(name+' failed; retained output')
        return out,code
    base=['docker','compose','--project-name',project,'--file',str(run/'compose.json'),'--env-file',str(runtime/'compose.env')]
    try:
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/postal','./internal/spatial'])
        call('vet',[go,'vet','./internal/postal','./internal/spatial'])
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local Unix Docker context required')
        before,_=call('existing-containers',['docker','ps','--all','--quiet','--no-trunc'])
        pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
        (private/'database_password').write_text(passwords['operator']+'\n');(private/'database_password').chmod(0o444)
        for name in passwords:
            user='maps_bootstrap' if name=='operator' else 'fixture_spatial'
            (private/(name+'_dsn')).write_text('postgres://'+user+':'+passwords[name]+'@database:5432/maps?sslmode=disable\n')
            (private/(name+'_dsn')).chmod(0o400)
        import shutil
        shutil.copytree(ROOT/'tests/fixtures/postal',fixtures/'postal');shutil.copyfile(ROOT/'tests/fixtures/postal/oracle.json',fixtures/'oracle.json')
        for role in ['directory','boundaries','coverage']:
            metadata=dict(source_id='p01-postal-'+role,synthetic=True,crs_declared='EPSG:4326')
            manifest,manifest_path=ingest(fixtures,metadata,io.BytesIO((fixtures/'postal'/(role+'.json')).read_bytes()))
            (fixtures/('postal-'+role+'-manifest.json')).write_bytes(manifest_path.read_bytes())
        report['fixture_sha256']={str(p.relative_to(fixtures)):sha(p) for p in fixtures.rglob('*') if p.is_file()}
        compose=json.loads((ROOT/'deploy/compose.json').read_text())
        compose['services']={'database':compose['services']['database']};compose['services']['database']['labels']={'mapsservice.p07.run':stamp}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':False,'labels':{'mapsservice.p07.run':stamp}}};compose['volumes']['database']['labels']={'mapsservice.p07.run':stamp}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
        call('build-native',[go,'test','-tags','integration','-c','-o',str(runtime/'postal.test'),'./internal/postal'],custom_env=native)
        report['binary_sha256']={n:sha(runtime/n) for n in ['postal.test']}
        started=True;call('start-db',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['database_image_pin']=pins['postgis'];report['worker_image_pin']=image
        client_started=True
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));fixture_port=sock.getsockname()[1]
        args=['docker','run','--detach','--name',client,'--label','mapsservice.p07.run='+stamp,'--platform','linux/arm64','--pull','never','--network',project+'_data','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=32m','--env','MAPS_POSTAL_FIXTURE=owned-disposable','--env','MAPS_POSTAL_EXPLORER=owned-disposable','--publish',f'127.0.0.1:{fixture_port}:8080']
        for src,dst in [(runtime/'postal.test','/postal.test'),(private,'/secrets'),(fixtures,'/fixtures')]:args+=['--mount','type=bind,src='+str(src)+',dst='+dst+',readonly']
        args+=['--mount','type=bind,src='+str(results)+',dst=/results']
        call('start-postal-fixture',args+[image,'/postal.test','-test.v','-test.run','^TestNativePostalAPI$','-test.timeout','19m'],timeout=15)
        fixture_url=f'http://127.0.0.1:{fixture_port}'
        for attempt in range(150):
            try:
                with urllib.request.urlopen(fixture_url+'/api/v1/countries/IN/postal-codes/123456/neighbors',timeout=1) as response:
                    if response.status==200:break
            except OSError as error:report['last_readiness_error']=str(error)
            time.sleep(.2)
        else:raise ValueError('postal fixture did not become ready')
        output,_=call('rendered-explorer',[sys.executable,'scripts/mapexperience/probe.py','--postal-url',fixture_url,*forwarded],timeout=1050)
        report['rendered_report']=json.loads(output)['evidence']
        report['cases_passed']=['ActualPostGISPostalHandlerWithOwnedAuthoredReadGraph','RenderedExplorerInventory']
        call('native-resources',['docker','inspect','--format','{{json .HostConfig}}',client])
        call('native-memory',['docker','inspect','--format','{{json .State}}',client])
        call('db-version',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        after,_=call('existing-containers-after',['docker','ps','--all','--quiet','--no-trunc'])
        if not set(before.splitlines())<=set(after.splitlines()):raise ValueError('pre-existing resource disappeared')
        report['originals_preserved']=sources=={p:sha(ROOT/p) for p in sources}
        if not report['originals_preserved']:raise ValueError('source documents changed')
        report['status']='passed'
    except Exception as e:
        report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
    finally:
        if client_started:
            call('postal-fixture-logs',['docker','logs','--tail','100',client],required=False)
            owner,code=call('client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p07.run"}}',client],required=False)
            if not code and owner.strip()==stamp:call('cleanup-client',['docker','rm','--force',client],required=False)
        if started:
            call('db-logs',base+['logs','--no-color','--tail','100'],required=False)
            owner,code=call('db-volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p07.run"}}',project+'_database'],required=False)
            if not code and owner.strip()==stamp:call('cleanup-stack',base+['down','--volumes'],required=False)
            else:report['errors'].append('owner mismatch; retained stack')
        if report['inputs_sha256']!={str(p.relative_to(ROOT)):sha(p) for p in paths}:report['errors'].append('inputs changed during run')
        report.update(finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),original_source_sha256=sources)
        if report['errors']:report['status']='failed'
        if report['status']=='passed':
            shutil.rmtree(runtime)
            report['successful_owned_runtime_removed']=True
        report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],errors=report['errors']),indent=2))
    return bool(report['errors'])

if __name__=='__main__':raise SystemExit(main())

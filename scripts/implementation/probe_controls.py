#!/usr/bin/env python3
"""Real BFF sessions and owned PostGIS authority/domain transaction integration."""
from pathlib import Path
import datetime, hashlib, json, os, secrets, socket, subprocess, sys, time, urllib.request
from identity_fixture import create
from fixture_diagnostics import stage_event, wait_for_discovery, ProviderStartupError

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def port():
    with socket.socket() as s:s.bind(('127.0.0.1',0));return s.getsockname()[1]
def main():
    install_cancellation()
    rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P05/controls-runs'/rid;run.mkdir(parents=True)
    runtime=ROOT/'.tools/P05/controls'/rid
    ip,bp,dp=port(),port(),port();material=create(runtime,ip,f'https://127.0.0.1:{bp}')
    passwords={k:secrets.token_hex(32) for k in ['operator','spatial','martin','ingest','routing']}
    dsns={k:f'postgres://'+('maps_bootstrap' if k=='operator' else 'permission_'+k)+':'+v+f'@127.0.0.1:{dp}/maps?sslmode=disable' for k,v in passwords.items()}
    material.update(operator_dsn=dsns['operator'],spatial_dsn=dsns['spatial'],denied_dsns={k:dsns[k] for k in ['martin','ingest','routing']})
    (runtime/'fixture.json').write_text(json.dumps(material));(runtime/'database-password').write_text(passwords['operator']);(runtime/'database-password').chmod(0o444)
    go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),MAPS_IDENTITY_FIXTURE=str(runtime/'fixture.json'))
    names={k:'maps-controls-'+k+'-'+secrets.token_hex(5) for k in ['provider','database']};started=[]
    files=[Path(__file__),ROOT/'scripts/implementation/fixture_diagnostics.py',ROOT/'scripts/implementation/identity_fixture.py',ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/identity/toolchain.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/contracts/permissions.v1.json',ROOT/'config/contracts/controls.v1.json',ROOT/'docs/development/MUTATION-CONTROLS.md']
    for folder in ['internal/access','internal/identity','internal/delivery','internal/platform/httpapi','internal/platform/server','internal/edge','internal/platform/database','internal/securityjournal','internal/securityrecovery']:
        files += [p for p in (ROOT/folder).rglob('*') if p.suffix in ['.go','.sql']]
    originals={p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in files},scope='W04 actual Keycloak/HTTPS BFF sessions and least-privilege PostGIS mutation transactions: lost response, concurrent retries, current-grant replay, atomic redacted audit/outbox, CSRF/CORS/body bounds and at-least-once local sink dispatch. Synthetic domain fixture, no rendered journey, real external delivery, source admission or active release.',production_ready=False)
    def emit(stage,event,**fields):
        failed=stage_event(run,rid,stage,event,**fields)
        if failed:report.setdefault('logging_failures',[]).append(dict(stage=stage,event=event,sinks=failed))
    def call(tag,args,timeout=120,required=True):
        begin=datetime.datetime.now(datetime.timezone.utc).isoformat();at=time.monotonic();emit(tag,'started')
        try:p=owned_run([str(a) for a in args],cwd=ROOT,env=env,timeout=timeout,grace=2);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as e:out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out;err='Bounded command deadline exceeded';code=124
        for secret in [material['password'],material['otp_secret'],material['admin_password'],*passwords.values()]:out=out.replace(secret,'[REDACTED]');err=err.replace(secret,'[REDACTED]')
        (run/(tag+'.stdout')).write_text(out);(run/(tag+'.stderr')).write_text(err)
        report['commands'].append(dict(name=tag,argv=[str(a) for a in args],started_at_utc=begin,exit_code=code,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),elapsed_seconds=time.monotonic()-at))
        emit(tag,'completed',exit_code=code,elapsed_seconds=time.monotonic()-at,stdout_path=tag+'.stdout',stderr_path=tag+'.stderr')
        if code and required:raise ValueError(tag+' failed; retained output')
        return out,code
    try:
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/access','./internal/identity','./internal/delivery','./internal/platform/httpapi','./internal/edge','./internal/platform/database'])
        call('vet',[go,'vet','./internal/access','./internal/identity','./internal/delivery','./internal/platform/httpapi'])
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):raise ValueError('local Unix Docker required')
        before,_=call('resources-before',['docker','ps','--all','--quiet','--no-trunc'])
        pins=json.loads((ROOT/'config/identity/toolchain.json').read_text());provider=pins['keycloak_arm64'];database_pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text());db=database_pins['postgis'];db_platform=database_pins['postgis_platform']
        report['image_pins']=dict(provider=provider,database=db);report['database_platform']=db_platform
        for key,image,platform in [('provider',provider,'linux/arm64'),('database',db,db_platform)]:
            call(key+'-image',['docker','image','inspect','--format','{{.Id}}',image]);started.append(key)
            args=['docker','run','--detach','--name',names[key],'--label','mapsservice.p05.controls='+rid,'--platform',platform,'--pull','never','--memory','768m','--memory-swap','768m','--cpus','2','--pids-limit','256','--security-opt','no-new-privileges:true']
            if key=='provider':args+=['--cap-drop','ALL','--env-file',str(runtime/'keycloak.env'),'--publish',f'127.0.0.1:{ip}:8080','--mount','type=bind,src='+str(runtime/'import')+',dst=/opt/keycloak/data/import,readonly',image,'start-dev','--import-realm','--hostname',f'http://127.0.0.1:{ip}','--http-access-log-enabled=false']
            else:args+=['--publish',f'127.0.0.1:{dp}:5432','--env','POSTGRES_USER=maps_bootstrap','--env','POSTGRES_DB=maps','--env','POSTGRES_PASSWORD_FILE=/run/secrets/database_password','--mount','type=bind,src='+str(runtime/'database-password')+',dst=/run/secrets/database_password,readonly',image]
            call('start-'+key,args,timeout=30)
        try:
            discovery,diagnostic=wait_for_discovery(material['issuer'],75,lambda event,**fields:emit('provider_discovery',event,**fields))
            report['discovery_sha256']=hashlib.sha256(discovery).hexdigest();report['provider_startup']=diagnostic
        except ProviderStartupError as error:
            report['provider_startup']=error.diagnostic
            raise
        call('database-ready',['docker','exec',names['database'],'pg_isready','-U','maps_bootstrap','-d','maps'])
        call('native',[go,'test','-race','-tags','integration','-run','^TestNativeMutationControls$','-count=1','-v','./internal/identity','-timeout','165s'],timeout=180)
        report['cases_passed']=[line.split('TestNativeMutationControls/')[1].split(' (')[0] for line in (run/'native.stdout').read_text().splitlines() if line.startswith('    --- PASS: TestNativeMutationControls/')]
        if len(report['cases_passed'])!=12:raise ValueError('incomplete case inventory')
        for key in names:call(key+'-stats',['docker','stats','--no-stream','--format','{{json .}}',names[key]])
        after,_=call('resources-after',['docker','ps','--all','--quiet','--no-trunc'])
        if not set(before.splitlines())<=set(after.splitlines()):raise ValueError('unrelated resource disappeared')
        report['status']='passed'
    except Exception as e:report['status']='failed';report['errors'].append(str(e))
    finally:
        for key in started:
            call(key+'-log',['docker','logs','--tail','100',names[key]],required=False)
            owner,code=call(key+'-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p05.controls"}}',names[key]],required=False)
            if not code and owner.strip()==rid:
                _,code=call('cleanup-'+key,['docker','rm','--force','--volumes',names[key]],required=False)
                if code:report['errors'].append('owned cleanup failed')
            else:report['errors'].append('owner not verified; no cleanup')
        if any(sha(ROOT/p)!=h for p,h in report['inputs_sha256'].items()):report['errors'].append('input drift during run')
        report['originals_preserved']=all(sha(ROOT/p)==h for p,h in originals.items());report['original_source_sha256']=originals
        if not report['originals_preserved']:report['errors'].append('original source changed')
        if report.get('logging_failures'):report['errors'].append('diagnostic sink failure; see logging_failures')
        if report['errors']:report['status']='failed'
        report.update(finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),private_fixture_sha256={p.name:sha(p) for p in runtime.iterdir() if p.is_file()},artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()})
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],cases_passed=report.get('cases_passed',[]),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())

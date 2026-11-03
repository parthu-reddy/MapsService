#!/usr/bin/env python3
"""Bounded release-pinned public postal API against isolated native PostGIS/HTTPS."""
from pathlib import Path
import datetime
import hashlib
import io
import json
import os
import signal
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
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P07/cache-runs'/stamp
    runtime=ROOT/'.tools/P07/cache'/stamp
    private=runtime/'private';fixtures=runtime/'fixtures';results=run/'results'
    run.mkdir(parents=True);private.mkdir(parents=True,mode=0o700);fixtures.mkdir();results.mkdir()
    project='maps-postal-cache-'+secrets.token_hex(5);client=project+'-client'
    passwords={k:secrets.token_hex(32) for k in ['operator','spatial','cache']}
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',
             GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
    for k in list(env):
        if k.startswith(('MAPS_','COMPOSE_')):env.pop(k)
    go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go')
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],
                scope='Actual Go public postal API over HTTPS and real PostGIS with P04 intake/staging of tiny self-authored sources. Actual authenticated Valkey cache, signed cursor, bounded inline pages, cache/database stop/restart and serving-snapshot switch. No rendered journey, actual India admission, rights, active publication or production capacity.',production_ready=False)
    paths=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/postalcache/update_contract.py',ROOT/'Makefile',ROOT/'deploy/Caddyfile.production.example',ROOT/'tools/source_intake.py',ROOT/'contracts/schemas/source-manifest.schema.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json']
    for d in ['internal/postal','internal/spatial','internal/ingestion','internal/platform/database','internal/platform/httpapi','internal/platform/server','internal/platform/readiness','cmd/maps-spatial']:
        paths += [p for p in (ROOT/d).rglob('*') if p.suffix in {'.go','.sql'}]
    paths += [ROOT/'docs/development/POSTAL-API.md', ROOT/'contracts/openapi/maps-v1.json',ROOT/'scripts/postal/check_contract.mjs',ROOT/'deploy/cache-health.sh',ROOT/'apps/web/package-lock.json', *list((ROOT/'tests/fixtures/postal').glob('*.json'))]
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    paths=sorted(set(paths+project_inputs(ROOT,go,env,['./internal/postal','./cmd/maps-spatial'],report)))
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    for source in paths:
        if source.suffix=='.go':
            snapshot=run/'inputs'/(str(source.relative_to(ROOT))+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(source.read_bytes())
    sources={p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    started=client_started=False
    def call(name,args,required=True,timeout=120,custom_env=None):
        start=datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:
            if name=='native-integration':
                import time
                stdout=run/(name+'.live.stdout');stderr=run/(name+'.live.stderr')
                with stdout.open('w') as out_file,stderr.open('w') as err_file:
                    process=subprocess.Popen(args,cwd=ROOT,env=custom_env or env,text=True,stdout=out_file,stderr=err_file,start_new_session=True)
                    deadline=time.monotonic()+timeout;completed=set()
                    try:
                        while process.poll() is None and time.monotonic()<deadline:
                            for action in ['cache-down','cache-up','database-down','database-up']:
                                if action not in completed and (results/(action+'.request')).exists():
                                    service='cache' if action.startswith('cache') else 'database'
                                    argv=base+(['stop','--timeout','1',service] if action.endswith('down') else ['up','--detach','--wait','--wait-timeout','20',service])
                                    call('control-'+action,argv,timeout=25)
                                    (results/(action+'.done')).write_text('completed');completed.add(action)
                            time.sleep(.05)
                        if process.poll() is None:raise subprocess.TimeoutExpired(args,timeout)
                        code=process.returncode
                    finally:
                        if process.poll() is None:
                            os.killpg(process.pid,signal.SIGTERM)
                            try:process.wait(timeout=5)
                            except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=3)
                out,err=stdout.read_text(),stderr.read_text()
                report['dependency_controls']=sorted(completed)
            else:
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
        for name in ['operator','spatial']:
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
        compose['services']={n:compose['services'][n] for n in ['database','cache']};compose['services']['database']['labels']={'mapsservice.p07.run':stamp}
        (private/'cache_password').write_text(passwords['cache']+'\n');(private/'cache_password').chmod(0o444)
        (private/'cache.conf').write_text('bind 0.0.0.0\nprotected-mode yes\nport 6379\nrequirepass '+passwords['cache']+'\nsave \"\"\nappendonly no\nmaxmemory 64mb\nmaxmemory-policy allkeys-lru\n');(private/'cache.conf').chmod(0o444)
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p07.run':stamp}}};compose['volumes']['database']['labels']={'mapsservice.p07.run':stamp}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\nMAPS_CACHE_IMAGE='+pins['cache']+'\nMAPS_REPO_ROOT='+str(ROOT)+'\n')
        native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
        call('build-native',[go,'test','-tags','integration','-c','-o',str(runtime/'postal.test'),'./internal/postal'],custom_env=native)
        report['binary_sha256']={n:sha(runtime/n) for n in ['postal.test']}
        started=True;call('start-db',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['database_image_pin']=pins['postgis'];report['worker_image_pin']=image
        client_started=True
        args=['docker','run','--name',client,'--label','mapsservice.p07.run='+stamp,'--platform','linux/arm64','--pull','never','--network',project+'_data','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=32m','--env','MAPS_POSTAL_FIXTURE=owned-disposable','--env','MAPS_POSTAL_CACHE_FIXTURE=owned-disposable']
        for src,dst in [(runtime/'postal.test','/postal.test'),(private,'/secrets'),(fixtures,'/fixtures')]:args+=['--mount','type=bind,src='+str(src)+',dst='+dst+',readonly']
        args+=['--mount','type=bind,src='+str(results)+',dst=/results']
        call('native-integration',args+[image,'/postal.test','-test.v','-test.run','^TestNativePostalAPI$','-test.timeout','180s'],timeout=200)
        cases=['SeededColdWarmHotspotGeographicDistributions','W03ColdBurstReducedDatabaseCapacityAndRecovery','W03WarmColdCacheDownAndPoisonFallback','W03InlinePagesCornersAndSummaryBudget','W03CursorValidationAndReleaseMismatchOnWarmCache','W03ConditionalCanonicalGeometry','W03PageCountVertexAndOutputLimits','W03DatabaseFailureIsNotCachedEmptyAndRecovery','W03ConcurrentServingSwitchPinsCompletePair']
        prior_cases=['KnownCodeOfficesAndProvenance','MalformedVersusUnknownAndDirectoryCompleteness','MissingIncompleteAndCompleteEmptyAreDistinct','CanonicalPartsHolesAndPrecision','PointInteriorSharedEdgeHoleIslandAndCoverage','ReleaseGatesAndDependenciesFailClosed','ReadRoleCannotWritePublishOrReadPrivateSources','InclusiveOfficeLimitAndCancellation','PinnedReadSnapshotAndCandidatePreservation']
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativePostalAPI/'+c+' (' not in output for c in cases+prior_cases):raise ValueError('incomplete native cases')
        report['cases_passed']=cases
        call('http-schemas',['node','scripts/postal/check_contract.mjs',str(results/'http.json'),str(results/'cache-http.json')])
        call('native-resources',['docker','inspect','--format','{{json .HostConfig}}',client])
        call('native-memory',['docker','inspect','--format','{{json .State}}',client])
        call('db-version',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        after,_=call('existing-containers-after',['docker','ps','--all','--quiet','--no-trunc'])
        report['resource_scope']='Only uniquely labelled owned resources are mutated; before/after inventory retained.'
        report['originals_preserved']=sources=={p:sha(ROOT/p) for p in sources}
        if not report['originals_preserved']:raise ValueError('source documents changed')
        report['status']='passed'
    except Exception as e:
        report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
    finally:
        if client_started:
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
            import shutil
            shutil.rmtree(runtime)
            report['successful_owned_runtime_removed']=True
        report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],errors=report['errors']),indent=2))
    return bool(report['errors'])

if __name__=='__main__':raise SystemExit(main())

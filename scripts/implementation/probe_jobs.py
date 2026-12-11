#!/usr/bin/env python3
"""Bounded inactive Go jobs with native crash, cancellation, ENOSPC and cleanup probes."""
from pathlib import Path
import datetime
import hashlib
import io
import json
import os
import secrets
import subprocess
import sys
import threading
import http.server
import urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts/dev"))
from owned_process import run as owned_run, install_cancellation

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P04/job-runs'/stamp
    runtime=ROOT/'.tools/P04/jobs'/stamp
    private=runtime/'private';fixtures=runtime/'fixtures'
    run.mkdir(parents=True);private.mkdir(parents=True,mode=0o700);fixtures.mkdir()
    project='maps-jobs-'+secrets.token_hex(5);client=project+'-client'
    passwords={k:secrets.token_hex(32) for k in ['operator','ingest']}
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',
             GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
    for k in list(env):
        if k.startswith(('MAPS_','COMPOSE_')):env.pop(k)
    go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],
                scope='Synthetic Go acquired-GeoJSON jobs only: durable checkpoints, killed workers, commit reconciliation, concurrent/repeated invocations, real tmpfs ENOSPC, parser/SQL deadline, signal cancellation, quotas and owner-safe cleanup. No rendered journey, source admission, other adapter/engine jobs or production capacity.',production_ready=False)
    paths=[Path(__file__),ROOT/'tools/source_intake.py',ROOT/'contracts/schemas/source-manifest.schema.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json']
    for d in ['internal/jobs','internal/ingestion','internal/platform/database','cmd/maps-jobs']:
        paths += [p for p in (ROOT/d).rglob('*') if p.suffix in {'.go','.sql'}]
    paths += [ROOT/'docs/development/INGESTION-JOBS.md']
    paths += [ROOT/'scripts/dev/owned_process.py']
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    paths=sorted(set(paths+project_inputs(ROOT,go,env,['./internal/jobs','./cmd/maps-jobs'],report)))
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    for n in report['inputs_sha256']:
        target=run/'inputs'/(n+'.snapshot');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/n).read_bytes())
    install_cancellation()
    sources={p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    started=client_started=False
    state_volume=project+"-state"
    state_created=False
    state_retained=False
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
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/jobs','./cmd/maps-jobs'])
        call('vet',[go,'vet','./internal/jobs','./cmd/maps-jobs'])
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local Unix Docker context required')
        before,_=call('existing-containers',['docker','ps','--all','--quiet','--no-trunc'])
        pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
        (private/'database_password').write_text(passwords['operator']+'\n');(private/'database_password').chmod(0o444)
        for name in passwords:
            user='maps_bootstrap' if name=='operator' else 'fixture_ingest'
            (private/(name+'_dsn')).write_text('postgres://'+user+':'+passwords[name]+'@database:5432/maps?sslmode=disable\n')
            (private/(name+'_dsn')).chmod(0o400)
        (run/'state').mkdir()
        small=dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(name='fixture-'+str(i)),geometry=dict(type='Point',coordinates=[77+i/100,12])) for i in range(2)])
        heavy=dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(values=list(range(120))),geometry=dict(type='Point',coordinates=[77+i/10000,12])) for i in range(900)])
        for name,body in [('small',json.dumps(small).encode()),('heavy',json.dumps(heavy).encode()),('malformed',b'{bad')]:
            manifest,manifest_path=ingest(fixtures,dict(source_id='job-'+name,synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(body))
            (fixtures/(name+'-manifest.json')).write_bytes(manifest_path.read_bytes())
        # Fetch two different bodies from the same real owned upstream URL.
        upstream_body=[json.dumps(small).encode()]
        class Upstream(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path!='/latest.json':self.send_error(404);return
                body=upstream_body[0];self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
            def log_message(self,*args):pass
        upstream=http.server.ThreadingHTTPServer(('127.0.0.1',0),Upstream)
        thread=threading.Thread(target=upstream.serve_forever,daemon=True);thread.start()
        try:
            upstream_url='http://127.0.0.1:'+str(upstream.server_port)+'/latest.json'
            acquired=[]
            for name,body in [('upstream-good',json.dumps(small).encode()),('upstream-changed',b'{changed-but-malformed')]:
                upstream_body[0]=body
                with urllib.request.urlopen(upstream_url,timeout=2) as response:
                    manifest,mp=ingest(fixtures,dict(source_id='job-changing-upstream',origin_url=upstream_url,synthetic=True,crs_declared='EPSG:4326'),response,max_bytes=1<<20)
                (fixtures/(name+'-manifest.json')).write_bytes(mp.read_bytes());acquired.append(manifest)
            assert acquired[0]['sha256']!=acquired[1]['sha256'] and acquired[0]['origin_url']==acquired[1]['origin_url']
            (run/'upstream-acquisition.json').write_text(json.dumps(acquired,indent=2)+'\n')
        finally:
            upstream.shutdown();upstream.server_close();thread.join(timeout=2)
        report['fixture_sha256']={str(p.relative_to(fixtures)):sha(p) for p in fixtures.rglob('*') if p.is_file()}
        compose=json.loads((ROOT/'deploy/compose.json').read_text())
        compose['services']={'database':compose['services']['database']};compose['services']['database']['labels']={'mapsservice.p04.run':stamp}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p04.run':stamp}}};compose['volumes']['database']['labels']={'mapsservice.p04.run':stamp}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
        call('build-native',[go,'test','-tags','integration','-c','-o',str(runtime/'jobs.test'),'./internal/jobs'],custom_env=native)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-jobs'),'./cmd/maps-jobs'],custom_env=native)
        report['binary_sha256']={n:sha(runtime/n) for n in ['jobs.test','maps-jobs']}
        started=True;call('start-db',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['database_image_pin']=pins['postgis'];report['worker_image_pin']=image
        state_created=True
        call("create-owned-state-volume",["docker","volume","create","--label","mapsservice.p04.run="+stamp,state_volume])
        client_started=True
        args=['docker','run','--name',client,'--label','mapsservice.p04.run='+stamp,'--platform','linux/arm64','--pull','never','--network',project+'_data','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=32m','--tmpfs','/scratch-full:rw,size=2m','--env','MAPS_INGEST_FIXTURE=owned-disposable']
        for src,dst in [(runtime/'jobs.test','/jobs.test'),(runtime/'maps-jobs','/maps-jobs'),(private,'/secrets'),(fixtures,'/fixtures')]:args+=['--mount','type=bind,src='+str(src)+',dst='+dst+',readonly']
        args+=['--mount','type=volume,src='+state_volume+',dst=/state']
        call('native-integration',args+[image,'/jobs.test','-test.v','-test.run','^TestNativeJobs$','-test.timeout','160s'],timeout=175)
        cases=['CheckpointCrashesPreserveConcurrentCandidateAndServing','ChangedUpstreamURLRetainsOriginalAndQuarantinesCandidate','P04T020ConcurrentAndRepeated','P04T021KilledAfterParsedCheckpoint','P04T021LostDatabaseCommitAcknowledgement','IdentityCorruptionAndCompletedCleanupDenied','P04T022ActualENOSPCAndRetry','P04T023SignalAndSQLDeadline','P04T023ParserDeadline','P04T026OwnedCleanupAndSentinels','WorkerAndRetryQuotas','RolesResourcesAndSourcePreservation']
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativeJobs/'+c+' (' not in output for c in cases):raise ValueError('incomplete native cases')
        report['cases_passed']=cases
        report['command_invocations']=output.count('argv=')
        report['retained_candidate_histories']=len(list((run/'state/jobs/candidates').glob('*')))
        call('native-resources',['docker','inspect','--format','{{json .HostConfig}}',client])
        call('native-memory',['docker','inspect','--format','{{json .State}}',client])
        call('db-version',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        after,_=call('existing-containers-after',['docker','ps','--all','--quiet','--no-trunc'])
        if not set(before.splitlines())<=set(after.splitlines()):raise ValueError('pre-existing resource disappeared')
        report['originals_preserved']=sources=={p:sha(ROOT/p) for p in sources}
        if not report['originals_preserved']:raise ValueError('source documents changed')
        report['state_storage']='owned labelled Linux volume; retained exact state export, APFS bind semantics not accepted by this fixture'
        report['status']='passed'
    except Exception as e:
        report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
    finally:
        if client_started:
            _,copy_code=call('retain-owned-native-state',['docker','cp',client+':/state/.',str(run/'state')],required=False)
            state_retained=copy_code==0
            if not state_retained:report['errors'].append('Native state export failed; preserve volume')
            owner,code=call('client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p04.run"}}',client],required=False)
            if not code and owner.strip()==stamp:call('cleanup-client',['docker','rm','--force',client],required=False)
        if state_created and state_retained:
            owner,code=call('state-volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p04.run"}}',state_volume],required=False)
            if not code and owner.strip()==stamp:call('cleanup-state-volume',['docker','volume','rm',state_volume],required=False)
            else:report['errors'].append('State volume owner mismatch; retained')
        if started:
            call('db-logs',base+['logs','--no-color','--tail','100'],required=False)
            owner,code=call('db-volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p04.run"}}',project+'_database'],required=False)
            if not code and owner.strip()==stamp:call('cleanup-stack',base+['down','--volumes'],required=False)
            else:report['errors'].append('owner mismatch; retained stack')
        if report['inputs_sha256']!={str(p.relative_to(ROOT)):sha(p) for p in paths}:report['errors'].append('inputs changed during run')
        report.update(finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),original_source_sha256=sources)
        if report['errors']:report['status']='failed'
        report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],errors=report['errors']),indent=2))
    return bool(report['errors'])

if __name__=='__main__':raise SystemExit(main())

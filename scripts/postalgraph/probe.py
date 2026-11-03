#!/usr/bin/env python3
"""Bounded synthetic postal graph builder against isolated native PostGIS."""
from pathlib import Path
import datetime
import argparse
import shutil
import hashlib
import io
import json
import os
import secrets
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation,run as owned_run

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--india-reference",type=Path);parser.add_argument("--accepted-only",action="store_true");options=parser.parse_args()
    if options.accepted_only and not options.india_reference:parser.error("--accepted-only requires --india-reference")
    install_cancellation()
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P07/graph-runs'/stamp
    runtime=ROOT/'.tools/P07/graph'/stamp
    private=runtime/'private';fixtures=runtime/'fixtures';results=run/'results'
    run.mkdir(parents=True);private.mkdir(parents=True,mode=0o700);fixtures.mkdir();results.mkdir()
    project='maps-postal-graph-'+secrets.token_hex(5);client=project+'-client'
    passwords={k:secrets.token_hex(32) for k in ['operator','spatial']}
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',
             GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
    for k in list(env):
        if k.startswith(('MAPS_','COMPOSE_')):env.pop(k)
    go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go')
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],
                scope='Actual Go atomic graph builder and postal read model against capped native PostGIS on frozen synthetic topology and independent GeographicLib metre oracles. No rendered journey, source admission, India coverage, rights, active publication or capacity claim.',production_ready=False)
    paths=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/postalgraph/fixtures.py',ROOT/'config/contracts/geospatial.v1.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json']
    for d in ['internal/postalgraph','internal/postal','cmd/maps-postal-graph','internal/spatial','internal/ingestion','internal/platform/database','internal/platform/httpapi','internal/platform/server','internal/platform/readiness','cmd/maps-spatial']:
        paths += [p for p in (ROOT/d).rglob('*') if p.suffix in {'.go','.sql'}]
    paths += [ROOT/'experiments/P02/topology/fixtures.json',ROOT/'experiments/P02/topology/requirements-oracle.lock']
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    if options.india_reference:
        reference=options.india_reference.resolve();proof=json.loads((reference/'report.json').read_text())
        if proof['status']!='passed' or any(sha(ROOT/name)!=expected for name,expected in proof['inputs_sha256'].items()):raise ValueError('source reference identity changed')
        for name in ['india.json','acceptance.json']:
            if sha(reference/name)!=proof['artifacts_sha256'][name]:raise ValueError('source reference changed')
            shutil.copyfile(reference/name,fixtures/name)
        report['india_reference']={'path':str(reference.relative_to(ROOT)),'sha256':sha(reference/'report.json')}
        report['scope']='Actual bounded user-accepted India postal source release/adjacency builder and Go HTTP handler against fullsource-envelope neighbour candidates for10targets, with original synthetic topology/independent metric controls. No national coverage, active release switch, Java or production acceptance.'
        paths += [reference/'report.json',reference/'india.json',reference/'acceptance.json']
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
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/postalgraph','./cmd/maps-postal-graph','./internal/postal','./internal/spatial'])
        call('vet',[go,'vet','./internal/postalgraph','./cmd/maps-postal-graph','./internal/postal','./internal/spatial'])
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local Unix Docker context required')
        before,_=call('existing-containers',['docker','ps','--all','--quiet','--no-trunc'])
        pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
        (private/'database_password').write_text(passwords['operator']+'\n');(private/'database_password').chmod(0o444)
        for name in passwords:
            user='maps_bootstrap' if name=='operator' else 'fixture_spatial'
            (private/(name+'_dsn')).write_text('postgres://'+user+':'+passwords[name]+'@database:5432/maps?sslmode=disable\n')
            (private/(name+'_dsn')).chmod(0o400)
        call('independent-oracles',[str(ROOT/'.tools/topology-oracle/bin/python'),'scripts/postalgraph/fixtures.py',str(fixtures/'graph.json')])
        report['fixture_sha256']={str(p.relative_to(fixtures)):sha(p) for p in fixtures.rglob('*') if p.is_file()}
        compose=json.loads((ROOT/'deploy/compose.json').read_text())
        compose['services']={'database':compose['services']['database']};compose['services']['database']['labels']={'mapsservice.p07.run':stamp}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p07.run':stamp}}};compose['volumes']['database']['labels']={'mapsservice.p07.run':stamp}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
        call('build-native',[go,'test','-tags','integration','-c','-o',str(runtime/'postal.test'),'./internal/postalgraph'],custom_env=native)
        call('build-cli',[go,'build','-o',str(runtime/'maps-postal-graph'),'./cmd/maps-postal-graph'],custom_env=native)
        report['binary_sha256']={n:sha(runtime/n) for n in ['postal.test','maps-postal-graph']}
        started=True;call('start-db',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['database_image_pin']=pins['postgis'];report['worker_image_pin']=image
        client_started=True
        args=['docker','run','--name',client,'--label','mapsservice.p07.run='+stamp,'--platform','linux/arm64','--pull','never','--network',project+'_data','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=32m','--env','MAPS_POSTAL_FIXTURE=owned-disposable']
        if options.india_reference:args+=['--env','MAPS_POSTAL_INDIA_REFERENCE=pinned-source-sample']
        for src,dst in [(runtime/'maps-postal-graph','/maps-postal-graph'),(runtime/'postal.test','/postal.test'),(private,'/secrets'),(fixtures,'/fixtures')]:args+=['--mount','type=bind,src='+str(src)+',dst='+dst+',readonly']
        args+=['--mount','type=bind,src='+str(results)+',dst=/results']
        call('native-integration',args+[image,'/postal.test','-test.v','-test.run','^TestNativePostalGraph$/^AcceptedIndiaSourceReleaseAndHTTP$' if options.accepted_only else '^TestNativePostalGraph$','-test.timeout','190s'],timeout=205)
        cases=['FrozenTopologyAndIndependentMetreOracles','InvalidCanonicalAdmissionAndSeparateFindings','SnapshotGuardsAndImmutableRetry','InclusiveGeometryAndCandidateBudgets','AtomicFailureAndCancelledBuild','ActualOperatorCLI','ConcurrentBuildersAndReadIsolation','RuntimeRolesCannotBuildAndFixturesPreserved']
        if options.india_reference:cases+=['AcceptedIndiaSourceReleaseAndHTTP']
        if options.accepted_only:cases=['AcceptedIndiaSourceReleaseAndHTTP']
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativePostalGraph/'+c+' (' not in output for c in cases):raise ValueError('incomplete native cases')
        report['cases_passed']=cases
        call('native-resources',['docker','inspect','--format','{{json .HostConfig}}',client])
        call('native-memory',['docker','inspect','--format','{{json .State}}',client])
        call('db-version',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        after,_=call('existing-containers-after',['docker','ps','--all','--quiet','--no-trunc'])
        report['resource_observation_scope']='Concurrent chats may create/remove their owned resources. Only uniquely labelled resources created by this runner are mutated; before/after inventories are retained, not treated as a global exclusive lock.'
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
            shutil.rmtree(runtime)
            report['successful_owned_runtime_removed']=True
        report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],errors=report['errors']),indent=2))
    return bool(report['errors'])

if __name__=='__main__':raise SystemExit(main())

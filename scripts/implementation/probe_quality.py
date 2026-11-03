#!/usr/bin/env python3
"""Bounded Go source-quality reports and immutable reviews against native PostGIS."""
from pathlib import Path
import datetime
import hashlib
import io
import json
import os
import secrets
import subprocess
import sys
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"scripts/dev"))
from owned_process import run as owned_run, install_cancellation

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P04/quality-runs'/stamp
    runtime=ROOT/'.tools/P04/quality'/stamp
    private=runtime/'private';fixtures=runtime/'fixtures'
    run.mkdir(parents=True);private.mkdir(parents=True,mode=0o700);fixtures.mkdir()
    project='maps-quality-'+secrets.token_hex(5);client=project+'-client'
    passwords={k:secrets.token_hex(32) for k in ['operator','ingest']}
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',
             GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
    for k in list(env):
        if k.startswith(('MAPS_','COMPOSE_')):env.pop(k)
    go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go')
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],
                scope='Synthetic immutable quality/quarantine/repair-review, WGS84 metrics, display lineage and stratified drift only. No UI, admitted baseline, actual-source review, staging, publication, rights or production capacity.',production_ready=False)
    paths=[Path(__file__),ROOT/'tools/source_intake.py',ROOT/'contracts/schemas/source-manifest.schema.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json']
    for d in ['internal/ingestion','internal/platform/database','internal/quality','cmd/maps-quality']:
        paths += [p for p in (ROOT/d).rglob('*') if p.suffix in {'.go','.sql'}]
    paths += [ROOT/'docs/development/QUALITY.md', ROOT/'experiments/P02/topology/requirements-oracle.lock', *list((ROOT/'tests/fixtures/quality').glob('*'))]
    paths += [ROOT/'scripts/dev/owned_process.py']
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    paths=sorted(set(paths+project_inputs(ROOT,go,env,['./internal/quality','./cmd/maps-quality'],report)))
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    for n in report['inputs_sha256']:
        target=run/'inputs'/(n+'.snapshot');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/n).read_bytes())
    install_cancellation()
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
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/quality','./cmd/maps-quality'])
        call('vet',[go,'vet','./internal/quality','./cmd/maps-quality'])
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local Unix Docker context required')
        before,_=call('existing-containers',['docker','ps','--all','--quiet','--no-trunc'])
        pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
        (private/'database_password').write_text(passwords['operator']+'\n');(private/'database_password').chmod(0o444)
        for name in passwords:
            user='maps_bootstrap' if name=='operator' else 'fixture_ingest'
            (private/(name+'_dsn')).write_text('postgres://'+user+':'+passwords[name]+'@database:5432/maps?sslmode=disable\n')
            (private/(name+'_dsn')).chmod(0o400)
        with zipfile.ZipFile(fixtures/'escape.zip','w') as z:
            z.writestr('../outside-sentinel','should not extract');z.writestr('/absolute-sentinel','should not extract')
        # Use actual P01 intake manifests for every synthetic acquired object.
        import shutil
        shutil.copytree(ROOT/'tests/fixtures/quality',fixtures/'quality')
        (fixtures/'reports').mkdir()
        (run/'review-artifacts').mkdir()
        report['oracle_generator_source_sha256']=sha(ROOT/'tests/fixtures/quality/generate_oracles.py')
        oracle=json.loads((fixtures/'quality/metric-oracles.json').read_text())
        if oracle['oracle_source_sha256']!=report['oracle_generator_source_sha256']:raise ValueError('stale independent metric oracle')
        same_count=json.loads((fixtures/'quality/baseline.json').read_text())
        replacement=same_count['features'][0];replacement['properties']['source_feature_id']='unreviewed-replacement';replacement['properties']['review_stratum']='unreviewed';replacement['properties']['state_id']='s-new'
        replacement['geometry']['coordinates']=[[[90,10],[90.01,10],[90.01,10.01],[90,10.01],[90,10]]]
        (fixtures/'quality/equal-count-drift.json').write_text(json.dumps(same_count)+'\n')
        for path in sorted((fixtures/'quality').glob('*.json')):
            if path.name=='metric-oracles.json':continue
            metadata=dict(source_id='quality-'+path.stem,synthetic=True,crs_declared='EPSG:4326')
            manifest,manifest_path=ingest(fixtures,metadata,io.BytesIO(path.read_bytes()))
            (fixtures/('qa-'+path.stem+'-manifest.json')).write_bytes(manifest_path.read_bytes())
        report['fixture_sha256']={str(p.relative_to(fixtures)):sha(p) for p in fixtures.rglob('*') if p.is_file()}
        compose=json.loads((ROOT/'deploy/compose.json').read_text())
        compose['services']={'database':compose['services']['database']};compose['services']['database']['labels']={'mapsservice.p04.run':stamp}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p04.run':stamp}}};compose['volumes']['database']['labels']={'mapsservice.p04.run':stamp}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
        call('build-native',[go,'test','-tags','integration','-c','-o',str(runtime/'quality.test'),'./internal/quality'],custom_env=native)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-quality'),'./cmd/maps-quality'],custom_env=native)
        report['binary_sha256']={n:sha(runtime/n) for n in ['quality.test','maps-quality']}
        started=True;call('start-db',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['database_image_pin']=pins['postgis'];report['worker_image_pin']=image
        client_started=True
        args=['docker','run','--name',client,'--label','mapsservice.p04.run='+stamp,'--platform','linux/arm64','--pull','never','--network',project+'_data','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=32m','--env','MAPS_INGEST_FIXTURE=owned-disposable']
        for src,dst in [(runtime/'quality.test','/quality.test'),(runtime/'maps-quality','/maps-quality'),(private,'/secrets'),(fixtures,'/fixtures')]:args+=['--mount','type=bind,src='+str(src)+',dst='+dst+',readonly']
        args+=['--mount','type=bind,src='+str(run/'review-artifacts')+',dst=/fixtures/reports']
        call('native-integration',args+[image,'/quality.test','-test.v','-test.run','^TestNativeQuality$','-test.timeout','110s'],timeout=125)
        cases=['P04T010UnchangedQuarantine','P04T011SplitApprovalDeclineStaleAndCollision','CollapsedAndCollectionRepairsFailClosed','P04T012HoleIslandPrecision','P04T013TinyEdgeSurvivesDisplayLoss','P04T014IndependentGeodesicAreaPerimeter','P04T027StratifiedDriftAndExplicitReview','DuplicateOverlapAndProximityDiagnostics','QualityBudgetAndCoordinateRejection','LexicalSourceAndUnknownMetadata','NoStagingMutationAndRestrictedPermissions']
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativeQuality/'+c+' (' not in output for c in cases):raise ValueError('incomplete native cases')
        report['cases_passed']=cases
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
            owner,code=call('client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p04.run"}}',client],required=False)
            if not code and owner.strip()==stamp:call('cleanup-client',['docker','rm','--force',client],required=False)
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

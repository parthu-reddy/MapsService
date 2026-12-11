#!/usr/bin/env python3
"""Bounded Go OSM input preparation against native PostGIS and a retained real sample."""
from pathlib import Path
import datetime
import hashlib
import io
import json
import os
import secrets
import subprocess
import sys
import time
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest,put_stream
from fixture_diagnostics import stage_event

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P04/osm-input-runs'/stamp
    runtime=ROOT/'.tools/P04/osm'/stamp
    private=runtime/'private';fixtures=runtime/'fixtures'
    run.mkdir(parents=True);private.mkdir(parents=True,mode=0o700);fixtures.mkdir()
    project='maps-osm-'+secrets.token_hex(5);client=project+'-client'
    passwords={k:secrets.token_hex(32) for k in ['operator','ingest']}
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',
             GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
    for k in list(env):
        if k.startswith(('MAPS_','COMPOSE_')):env.pop(k)
    go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],
                scope='Bounded XML/PBF reference-complete input preparation, unchanged grade-separated topology and inactive indexed features. Synthetic fixtures plus a retained actual Bengaluru 21-element/20-reference subset; no national import/coverage, engine rebuild, browser journey, source rights/admission or production capacity.',production_ready=False)
    paths=[Path(__file__),ROOT/'scripts/implementation/fixture_diagnostics.py',ROOT/'tools/source_intake.py',ROOT/'contracts/schemas/source-manifest.schema.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json']
    for d in ['internal/ingestion','internal/nativeosm','internal/platform/database','cmd/maps-osm-prepare']:
        paths += [p for p in (ROOT/d).rglob('*') if p.suffix in {'.go','.sql','.proto'}]
    paths += [ROOT/'docs/development/OSM-INPUTS.md', *list((ROOT/'tests/fixtures/osm').glob('*'))]
    paths += [ROOT/'scripts/implementation/pbf_fixtures.py',ROOT/'internal/nativeosm/pb/upstream.json',ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock',ROOT/'.tools/P01/20261019T090525.437721Z/fixture.osm.pbf',ROOT/'evidence/P01/actual-osm-probes/20261019T090525.437721Z/conversion.json']
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    sources={p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    started=client_started=False
    def call(name,args,required=True,timeout=120,custom_env=None):
        start=datetime.datetime.now(datetime.timezone.utc).isoformat()
        clock=time.monotonic()
        if stage_event(run,stamp,name,'started',operation='osm_input_verification'):report['errors'].append('diagnostic sink unavailable')
        try:
            p=subprocess.run(args,cwd=ROOT,env=custom_env or env,text=True,capture_output=True,timeout=timeout)
            out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as e:
            out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out
            err='Bounded command timed out';code=124
        for password in passwords.values():out=out.replace(password,'[REDACTED]');err=err.replace(password,'[REDACTED]')
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        elapsed=time.monotonic()-clock
        report['commands'].append(dict(name=name,argv=args,started_at_utc=start,exit_code=code,elapsed_seconds=elapsed,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
        if stage_event(run,stamp,name,'completed',operation='osm_input_verification',elapsed_seconds=elapsed,exit_code=code,error_kind='none' if not code else 'deadline_exceeded' if code==124 else 'command_failed'):report['errors'].append('diagnostic sink unavailable')
        if required and code:raise ValueError(name+' failed; retained output')
        return out,code
    base=['docker','compose','--project-name',project,'--file',str(run/'compose.json'),'--env-file',str(runtime/'compose.env')]
    try:
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/ingestion','./cmd/maps-osm-prepare'])
        call('vet',[go,'vet','./internal/ingestion','./cmd/maps-osm-prepare'])
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local Unix Docker context required')
        before,_=call('existing-containers',['docker','ps','--all','--quiet','--no-trunc'])
        pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
        (private/'database_password').write_text(passwords['operator']+'\n');(private/'database_password').chmod(0o444)
        for name in passwords:
            user='maps_bootstrap' if name=='operator' else 'fixture_ingest'
            (private/(name+'_dsn')).write_text('postgres://'+user+':'+passwords[name]+'@database:5432/maps?sslmode=disable\n')
            (private/(name+'_dsn')).chmod(0o400)
        import shutil
        shutil.copytree(ROOT/'tests/fixtures/osm',fixtures/'osm')
        (run/'bundles').mkdir()
        (fixtures/'bundles').mkdir()
        raw=(fixtures/'osm/complete.osm').read_text()
        variants={
            'complete':raw,
            'changed':raw.replace('Cafe one','Cafe revised'),
            'missing-node':raw.replace('<nd ref="1"/>','<nd ref="99"/>',1),
            'missing-way':raw.replace('type="way" ref="1"','type="way" ref="99"',1),
            'missing-via':raw.replace('type="node" ref="2"','type="node" ref="99"',1),
            'missing-relation':raw.replace('type="relation" ref="1"','type="relation" ref="99"',1),
            'duplicate':raw.replace('</osm>','<node id="1" lat="12" lon="77"/></osm>'),
            'nan':raw.replace('lat="12"','lat="NaN"',1),
            'invalid-area':raw.replace('<nd ref="3"/><nd ref="4"/><nd ref="5"/><nd ref="6"/><nd ref="3"/>','<nd ref="3"/><nd ref="5"/><nd ref="4"/><nd ref="6"/><nd ref="3"/>'),
            'dtd':'<!DOCTYPE osm>'+raw.replace('<?xml version="1.0" encoding="UTF-8"?>',''),
            'truncated':raw[:-30],
            'too-many':raw.replace('</osm>',''.join('<node id="'+str(i)+'" lat="12" lon="77"/>' for i in range(100,1088))+'</osm>'),
        }
        for name,body in variants.items():
            metadata=dict(source_id='osm-'+name,synthetic=True,crs_declared='EPSG:4326')
            manifest,manifest_path=ingest(fixtures,metadata,io.BytesIO(body.encode()))
            (fixtures/('osm-'+name+'-manifest.json')).write_bytes(manifest_path.read_bytes())
            if name in ['missing-node','invalid-area']:(fixtures/'osm'/(name+'.osm')).write_text(body)
        call('independent-pbf-fixtures',[str(ROOT/'.tools/pyosmium/bin/python'),str(ROOT/'scripts/implementation/pbf_fixtures.py'),'--fixtures',str(fixtures)])
        parent_path=ROOT/'.tools/P01/20261019T090525.437721Z/fixture.osm.pbf'
        shutil.copyfile(parent_path,run/'actual-parent.osm.pbf')
        parent=put_stream(fixtures,io.BytesIO(parent_path.read_bytes()),max_bytes=1048576)
        for source in fixtures.glob('pbf-*.osm.pbf'):
            name=source.name.removesuffix('.osm.pbf')
            metadata=dict(source_id=name,synthetic=name!='pbf-actual',crs_declared='EPSG:4326')
            manifest,manifest_path=ingest(fixtures,metadata,io.BytesIO(source.read_bytes()),**(dict(kind='derived',parent_sha256=parent['sha256']) if name=='pbf-actual' else {}))
            (fixtures/('osm-'+name+'-manifest.json')).write_bytes(manifest_path.read_bytes())
            if name=='pbf-bad-hash':
                # Own a separate malformed acquired object, preserving the valid fixture.
                bad=source.read_bytes()+b'\x00';badmanifest,badpath=ingest(fixtures,dict(source_id='pbf-bad-hash',synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(bad))
                badobject=fixtures/badmanifest['original_object_uri'];badobject.chmod(0o600);badobject.write_bytes(bad[:-1]+bytes([bad[-1]^1]));badobject.chmod(0o400)
                (fixtures/'osm-pbf-bad-hash-manifest.json').write_bytes(badpath.read_bytes())
        import shutil
        shutil.copyfile(fixtures/'pbf-oracle.json',run/'pbf-oracle.json')
        # Distinct acquired object corrupted without changing its byte length.
        body=raw.replace('Cafe one','Cafe two')
        manifest,manifest_path=ingest(fixtures,dict(source_id='osm-bad-hash',synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(body.encode()))
        original=fixtures/manifest['original_object_uri'];original.chmod(0o600);original.write_bytes(body.replace('Cafe two','Cafe bad').encode());original.chmod(0o400)
        (fixtures/'osm-bad-hash-manifest.json').write_bytes(manifest_path.read_bytes())
        report['fixture_sha256']={str(p.relative_to(fixtures)):sha(p) for p in fixtures.rglob('*') if p.is_file()}
        compose=json.loads((ROOT/'deploy/compose.json').read_text())
        compose['services']={'database':compose['services']['database']};compose['services']['database']['labels']={'mapsservice.p04.run':stamp}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p04.run':stamp}}};compose['volumes']['database']['labels']={'mapsservice.p04.run':stamp}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
        call('build-native',[go,'test','-tags','integration','-c','-o',str(runtime/'osm.test'),'./internal/ingestion'],custom_env=native)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-osm-prepare'),'./cmd/maps-osm-prepare'],custom_env=native)
        report['binary_sha256']={n:sha(runtime/n) for n in ['osm.test','maps-osm-prepare']}
        started=True;call('start-db',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['database_image_pin']=pins['postgis'];report['worker_image_pin']=image
        client_started=True
        args=['docker','run','--name',client,'--label','mapsservice.p04.run='+stamp,'--platform','linux/arm64','--pull','never','--network',project+'_data','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=32m','--env','MAPS_INGEST_FIXTURE=owned-disposable']
        for src,dst in [(runtime/'osm.test','/osm.test'),(runtime/'maps-osm-prepare','/maps-osm-prepare'),(private,'/secrets'),(fixtures,'/fixtures')]:args+=['--mount','type=bind,src='+str(src)+',dst='+dst+',readonly']
        args+=['--mount','type=bind,src='+str(run/'bundles')+',dst=/fixtures/bundles']
        call('native-integration',args+[image,'/osm.test','-test.v','-test.run','^TestNativeOSM$','-test.timeout','110s'],timeout=125)
        cases=['P04T017CompleteAndNestedReferences','P04T017MissingWayNodes','P04T017MissingRelationMembers','P04T018PreservedGradeAccessTurnTopology','P04T019TypeIDsUnknownsAndRevisionIsolation','DeterministicInputsAndIndexedSubset','RejectedInputsAndAtomicInvalidGeometry','PBFActualSourceAndAtomicRefusals','CandidateRoleAndSourcePreservation']
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativeOSM/'+c+' (' not in output for c in cases):raise ValueError('incomplete native cases')
        report['cases_passed']=cases
        report['exported_bundle_bytes']=sum(p.stat().st_size for p in (run/'bundles').rglob('*') if p.is_file())
        report['bundle_count']=len(list((run/'bundles').glob('*/build-inputs.json')))
        report['command_invocations']=output.count('argv=')
        if report['command_invocations']!=20:raise ValueError('incomplete command invocation evidence')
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

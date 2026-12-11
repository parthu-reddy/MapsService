#!/usr/bin/env python3
"""Bounded Go postal domain imports against isolated native PostGIS."""
from pathlib import Path
import argparse
import datetime
import hashlib
import io
import json
import os
import secrets
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--source-candidate",type=Path);options=parser.parse_args()
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P04/postal-import-runs'/stamp
    runtime=ROOT/'.tools/P04/postal-import'/stamp
    private=runtime/'private';fixtures=runtime/'fixtures'
    run.mkdir(parents=True);private.mkdir(parents=True,mode=0o700);fixtures.mkdir()
    project='maps-postal-'+secrets.token_hex(5);client=project+'-client'
    passwords={k:secrets.token_hex(32) for k in ['operator','ingest']}
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',
             GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
    for k in list(env):
        if k.startswith(('MAPS_','COMPOSE_')):env.pop(k)
    go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],errors=[],
                scope='Synthetic native postal office/PIN/part/provenance and whole-shape coverage import. No product API/browser journey, actual India source admission, country coverage, rights or production capacity.',production_ready=False)
    paths=[Path(__file__),ROOT/'tools/source_intake.py',ROOT/'contracts/schemas/source-manifest.schema.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json']
    for d in ['internal/ingestion','internal/platform/database','cmd/maps-postal-import']:
        paths += [p for p in (ROOT/d).rglob('*') if p.suffix in {'.go','.sql'}]
    paths += [ROOT/'docs/development/POSTAL-IMPORT.md', *list((ROOT/'tests/fixtures/ingestion/postal').glob('*.json'))]
    if options.source_candidate:paths.append(options.source_candidate.resolve())
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    sources={p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    started=client_started=False
    def call(name,args,required=True,timeout=120,custom_env=None):
        start=datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:
            p=subprocess.run(args,cwd=ROOT,env=custom_env or env,text=True,capture_output=True,timeout=timeout)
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
        call('unit-race',[go,'test','-race','-count=1','-json','./internal/ingestion','./cmd/maps-postal-import'])
        call('vet',[go,'vet','./internal/ingestion','./cmd/maps-postal-import'])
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
        # Real P01 intake output, not an independently invented manifest format.
        body=b'{"type":"FeatureCollection","features":[{"type":"Feature","properties":{},"geometry":{"type":"Point","coordinates":[1,1]}}]}'
        m,mp=ingest(fixtures,dict(source_id='p01-compatible',synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(body))
        report['p01_fixture_receipt']=dict(source_sha256=m['sha256'],manifest_sha256=sha(mp))
        (fixtures/'p01-manifest.json').write_bytes(mp.read_bytes())
        import shutil
        shutil.copytree(ROOT/'tests/fixtures/ingestion/postal',fixtures/'postal')
        for role in ['directory','boundaries','coverage']:
            metadata=dict(source_id='p01-postal-'+role,synthetic=True,crs_declared='EPSG:4326')
            manifest,manifest_path=ingest(fixtures,metadata,io.BytesIO((fixtures/'postal'/(role+'.json')).read_bytes()))
            (fixtures/('postal-'+role+'-manifest.json')).write_bytes(manifest_path.read_bytes())
        if options.source_candidate:
            candidate=json.loads(options.source_candidate.read_text())
            if candidate['status']!='prepared' or candidate['production_admitted'] is not False:raise ValueError('source candidate precondition')
            shutil.copyfile(options.source_candidate,fixtures/'source-candidate.json')
            for role in ['directory','boundaries']:
                body=candidate['derived_json'][role].encode()
                # These are explicitly engineering derivatives of the pinned
                # parent/sample, with their lineage retained in the parent run.
                parent=candidate['parents'][role]
                parent_path=(ROOT/parent['path']).resolve()
                if not parent_path.is_relative_to(ROOT) or sha(parent_path)!=parent['sha256']:raise ValueError('source parent drift')
                with parent_path.open('rb') as original:
                    ingest(fixtures,dict(source_id='selected-parent-'+role,synthetic=False,crs_declared='EPSG:4326',expected_sha256=parent['sha256']),original,max_bytes=32<<20)
                manifest,mp=ingest(fixtures,dict(source_id='selected-source-'+role,synthetic=False,crs_declared='EPSG:4326'),io.BytesIO(body),kind='derived',parent_sha256=parent['sha256'])
                (fixtures/('source-'+role+'-manifest.json')).write_bytes(mp.read_bytes())
            report['scope']+=' Selected actual-source sample/CSV derivatives are also staged inactive with synthetic engineering coverage only; no approved geographic coverage or source admission.'
        report['fixture_sha256']={str(p.relative_to(fixtures)):sha(p) for p in fixtures.rglob('*') if p.is_file()}
        compose=json.loads((ROOT/'deploy/compose.json').read_text())
        compose['services']={'database':compose['services']['database']};compose['services']['database']['labels']={'mapsservice.p04.run':stamp}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p04.run':stamp}}};compose['volumes']['database']['labels']={'mapsservice.p04.run':stamp}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
        call('build-native',[go,'test','-tags','integration','-c','-o',str(runtime/'postal.test'),'./internal/ingestion'],custom_env=native)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-postal-import'),'./cmd/maps-postal-import'],custom_env=native)
        report['binary_sha256']={n:sha(runtime/n) for n in ['postal.test','maps-postal-import']}
        started=True;call('start-db',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['database_image_pin']=pins['postgis'];report['worker_image_pin']=image
        client_started=True
        args=['docker','run','--name',client,'--label','mapsservice.p04.run='+stamp,'--platform','linux/arm64','--pull','never','--network',project+'_data','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=32m','--env','MAPS_INGEST_FIXTURE=owned-disposable']
        for src,dst in [(runtime/'postal.test','/postal.test'),(runtime/'maps-postal-import','/maps-postal-import'),(private,'/secrets'),(fixtures,'/fixtures')]:args+=['--mount','type=bind,src='+str(src)+',dst='+dst+',readonly']
        call('native-integration',args+[image,'/postal.test','-test.v','-test.run','^TestNativePostalImport$','-test.timeout','110s'],timeout=125)
        cases=['P04T008DistinctEntitiesAndProvenance','P04T009DuplicateIDsAndLegitimateSameCode','P04T012HoleIslandAndSourcePrecision','P04T015WholeShapeCoverage','P04T016CoveragePointSemanticsAndPurpose','DomainCRSAndMalformedRecords','InvalidNativeGeometryRollsBackEntireBatch','CandidatePermissionsAndRepeatPreservation','P01PostalManifestCompatibility','CoverageUnionAcrossSeparateRegions']
        if options.source_candidate:cases.append('SelectedActualSourceCandidate')
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativePostalImport/'+c+' (' not in output for c in cases):raise ValueError('incomplete native cases')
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
        report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),status=report['status'],errors=report['errors']),indent=2))
    return bool(report['errors'])

if __name__=='__main__':raise SystemExit(main())

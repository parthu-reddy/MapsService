#!/usr/bin/env python3
"""P10-W03 metadata editor/publication and rendered studio on isolated owned fixtures."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import argparse
import socket
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--base',default='/',choices=['/','/maps-service/']);parser.add_argument('--project',action='append');parser.add_argument('--grep');parser.add_argument('--workflows',action='store_true');parser.add_argument('--compatibility',action='store_true');parser.add_argument('--voiceover',action='store_true');parser.add_argument('--native-only',action='store_true');parser.add_argument('--archive-report',type=Path);args=parser.parse_args()
    # Compatibility journeys require the same explicit public replay and live
    # saved-store composition as the workflow fixture.
    args.compatibility = args.compatibility or args.voiceover
    args.workflows = args.workflows or args.compatibility
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));editor_port=sock.getsockname()[1]
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/('evidence/P12/compatibility-runs' if args.compatibility else 'evidence/P12/workflow-runs' if args.workflows else 'evidence/P10/editor-browser-runs')/rid
    runtime = ROOT/'.tools/P10/editor-browser'/rid
    private = runtime/'private'
    run.mkdir(parents=True)
    private.mkdir(parents=True, mode=0o700)
    project = 'maps-area-saved-'+secrets.token_hex(5)
    label = 'mapsservice.p08.run='+rid
    client = project+'-client'
    passwords = {name:secrets.token_hex(32) for name in ['operator','migrator','spatial','routing','martin']}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'),
               CGO_ENABLED='0', GOOS='linux', GOARCH='arm64', GOMAXPROCS='2', GOFLAGS='-mod=readonly -p=2')
    env['VITE_MAPS_AUTH_MODE'] = 'oidc-fixture'
    if args.workflows:
        env['VITE_MAPS_RESOURCE_OBSERVER'] = 'owned-test'
    go = str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    commands, errors = [], []
    started = client_started = False
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, compose_project=project,
                  scope='Fixture-only fixed-principal metadata lifecycle/publication transport and rendered product metadata forms in the saved area studio using pinned public-map assets and synthetic coverage, native arm64 Go and emulated amd64 PostGIS. Explicit import/repair consent, canonical export, precise edits and draft history. No authenticated private-overlay or product mutation integration, actual India coverage, source admission or production acceptance.',
                  production_ready=False)
    if args.workflows:report['scope']='Current private area and saved-route stores over actual PostGIS with fixed principals; browser public search/postal transport replays retained native captures. No fresh native public calculation, authenticated product, source/India/device/production or full original acceptance.'
    results=run/'results';results.mkdir()
    originals = {p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    inputs=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'cmd/maps-db/main.go',*(ROOT/'internal/platform').rglob('*.go')]
    inputs += [p for folder in ['internal/platform/database','internal/areas','internal/access','internal/metadata','internal/inspection','internal/platform/httpapi'] for p in (ROOT/folder).rglob('*') if p.is_file()]
    inputs += [ROOT/'config/contracts/limits.v1.json', ROOT/'config/contracts/metadata.v1.json']
    inputs += [ROOT/'tests/fixtures/areas/geometry.json',ROOT/'scripts/areageometry/fixtures.py',ROOT/'experiments/P02/topology/requirements-oracle.lock']
    inputs += [ROOT/'scripts/mapexperience/probe.py',ROOT/'tests/e2e/serve-workspace.mjs',ROOT/'apps/web/package.json',ROOT/'apps/web/package-lock.json',ROOT/'tests/e2e/metadata.config.ts']
    inputs += [p for folder in ['apps/web/src','scripts/areaeditor','tests/e2e/metadata','tests/areas','tests/metadata','scripts/areasaved'] for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    inputs += [ROOT/'contracts/openapi/area-editor-candidate-v1.json',ROOT/'contracts/schemas/area-draft.schema.json',ROOT/'docs/development/AREA-EDITOR.md',ROOT/'scripts/dev/owned_process.py',ROOT/'docs/development/AREA-SAVED-MAPS.md']
    if args.workflows:inputs += [*list((ROOT/'internal/savedroutes').glob('*.go')),*list((ROOT/'internal/routinggraph').glob('*.go')),ROOT/'tests/fixtures/savedroutes/native-directions.json',ROOT/'tests/fixtures/workflows/replay.json']
    if args.compatibility:inputs += [ROOT/'tests/e2e/compatibility.config.ts',*list((ROOT/'tests/e2e/compatibility').glob('*.ts'))]
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    inputs += project_inputs(ROOT,go,env,['./internal/areas','./cmd/maps-db'],report)
    inputs_before={str(p.relative_to(ROOT)):sha(p) for p in inputs}

    for n in inputs_before:
        target=run/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/n).read_bytes())
    def call(name, argv, *, required=True, timeout=90):
        try:
            if name=='native-integration':
                out_file=(run/'native.live.stdout').open('w');err_file=(run/'native.live.stderr').open('w')
                native_command=dict(name=name,argv=argv,exit_code=None);commands.append(native_command)
                try:process=subprocess.Popen(argv,cwd=ROOT,env=env,text=True,stdout=out_file,stderr=err_file)
                except BaseException:out_file.close();err_file.close();raise
                try:
                    ready=False
                    for _ in range(600):
                        try:
                            with urllib.request.urlopen(f'http://127.0.0.1:{editor_port}/fixture-status',timeout=.5) as response:
                                ready=response.status==200
                            if ready:break
                        except OSError:pass
                        if process.poll() is not None:break
                        time.sleep(.1)
                    if not ready:raise RuntimeError('native editor fixture did not become ready')
                    if not args.native_only:
                        browser=['python3','scripts/mapexperience/probe.py','--area-url',f'http://127.0.0.1:{editor_port}','--workflows' if args.workflows else '--metadata','--base',args.base]
                        if args.compatibility:browser+=['--compatibility']
                        if args.voiceover:browser+=['--voiceover']
                        if args.archive_report:browser+=['--archive-report',str(args.archive_report)]
                        for project_name in args.project or []:browser+=['--project',project_name]
                        if args.grep:browser+=['--grep',args.grep]
                        browser_out,_=call('editor-browser',browser,timeout=1800 if args.voiceover else 1000)
                        report['browser_report']=json.loads(browser_out)['evidence']
                        browser_path=ROOT/report['browser_report']
                        rows=[]
                        for diagnostics in (browser_path.parent/'artifacts').rglob('metadata-http.json'):
                            rows.extend(json.loads(diagnostics.read_text()))
                        (run/'editor-http.json').write_text(json.dumps(rows,indent=2)+'\n')
                        # Saved response integrity is checked by browser SHA-256 and canonical precision oracles.
                        report['https_responses_checked']=len(rows)
                finally:
                    (results/'browser.done').write_text('done')
                    try:process.wait(timeout=15)
                    except subprocess.TimeoutExpired:process.kill();process.wait()
                    out_file.close();err_file.close();native_command['exit_code']=process.returncode
                out,err,code=(run/'native.live.stdout').read_text(),(run/'native.live.stderr').read_text(),process.returncode
            else:
                p = owned_run(argv,cwd=ROOT,env=(dict(env,CGO_ENABLED="1",GOOS="darwin",GOARCH="arm64") if name=="editor-browser" else env),timeout=timeout)
                out, err, code = p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or ''
            err, code = 'Timed out',124
        for password in passwords.values():
            out,err=out.replace(password,'[REDACTED]'),err.replace(password,'[REDACTED]')
        (run/(name+'.stdout')).write_text(out)
        (run/(name+'.stderr')).write_text(err)
        if name!='native-integration':commands.append(dict(name=name,argv=argv,exit_code=code))
        if required and code:
            raise RuntimeError(name+' failed; raw evidence retained')
        return out,code

    base = ['docker','compose','--project-name',project,'--file',str(run/'compose.json'),'--env-file',str(runtime/'compose.env')]
    install_cancellation()
    try:
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://'):
            raise ValueError('Local Unix Docker required')
        pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
        (private/'database_password').write_text(passwords['operator']+'\n')
        (private/'database_password').chmod(0o444)
        for name,password in passwords.items():
            user='maps_bootstrap' if name=='operator' else 'fixture_'+name
            (private/(name+'_dsn')).write_text('postgres://'+user+':'+password+'@database:5432/maps?sslmode=disable\n')
            (private/(name+'_dsn')).chmod(0o400)
        compose=json.loads((ROOT/'deploy/compose.json').read_text())
        compose['services']={'database':compose['services']['database']}
        compose['services']['database']['labels']={'mapsservice.p08.run':rid}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':False,'labels':{'mapsservice.p08.run':rid}}}
        compose['volumes']['database']['labels']={'mapsservice.p08.run':rid}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        cross_env=env
        env=dict(env,CGO_ENABLED='1',GOOS='darwin',GOARCH='arm64')
        call('editor-model',['node','--test','tests/areas/document.test.mjs','tests/areas/saved.test.mjs','tests/metadata/client.test.mjs'])
        call('owned-process-tests',['python3','tests/areas/processes_test.py'])
        call('unit-contracts',[go,'test','-race','-count=1','-v','./internal/areas'],timeout=60)
        env=cross_env
        call('build-integration',[go,'test','-tags','integration','-c','-o',str(runtime/'areas.test'),'./internal/areas'],timeout=120)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-db'),'./cmd/maps-db'],timeout=120)
        report['binary_sha256']={name:sha(runtime/name) for name in ['areas.test','maps-db']}
        report['database_image_pin']=pins['postgis']
        started=True
        call('start-database',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        client_image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['client_image_pin']=client_image
        client_started=True
        _,code=call('native-integration',['docker','run','--name',client,'--label',label,'--network',project+'_data','--publish',f'127.0.0.1:{editor_port}:8080','--env','MAPS_SAVED_HOLD=owned','--env','MAPS_METADATA_FIXTURE=owned','--env','MAPS_WORKFLOW_FIXTURE='+('owned' if args.workflows else ''),'--mount','type=bind,src='+str(ROOT/'tests/fixtures/savedroutes')+',dst=/savedroute-fixtures,readonly','--mount','type=bind,src='+str(results)+',dst=/results','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(runtime/'areas.test')+',dst=/areas.test,readonly','--mount','type=bind,src='+str(runtime/'maps-db')+',dst=/maps-db,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(ROOT/'tests/fixtures/areas')+',dst=/fixtures,readonly',client_image,'/bin/sh','-c','/areas.test -test.v -test.run ^TestNativeAreas$ -test.timeout 115s && /areas.test -test.v -test.run ^TestNativeAreaGeometry$ -test.timeout 2200s'],required=False,timeout=2250)
        call('client-bounds-and-exit',['docker','inspect','--format','{{json .State}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}',client],required=False)
        if code:
            raise RuntimeError('Native integration failed; first attempt retained')
        expected=['PrivateSnapshotOwnerTypedValuesAndAtomicAudit','RetryCanonicalBodyConflictAndActorOperationScope','ConcurrentSameKeyOneSnapshotAndReceipt','CurrentActorReplayDenialsAndGrantLedger','ImmutableSnapshotsPrivateSQLIsolationAndPublicationGuard','DeferredHeadMissingOwnerWrongKindAndRollback']
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativeAreas/'+name+' (' not in output for name in expected):
            raise ValueError('Native integration returned without every required case passing')
        report['schema_regression_cases_passed']=expected
        geometry_cases=['SavedMapsTransportCanonicalAckAndNonOwnerDenial']+(['WorkflowReadReauthorizesAndPreservesPath','WorkflowArchivedPathReadAndAnonymousDenial'] if args.workflows else [])
        if any('--- PASS: TestNativeAreaGeometry/'+name+' (' not in output for name in geometry_cases):
            raise ValueError('Missing required editor case')
        report['integration_cases_passed']=geometry_cases
        call('database-versions',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        report['original_sources_preserved']=originals=={p:sha(ROOT/p) for p in originals}
        if not report['original_sources_preserved']:
            raise ValueError('Original source hash changed')
        report['outcome']='ran_voiceover_browser' if args.voiceover else 'passed_workflows_browser' if args.workflows else 'passed_metadata_browser'
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
        report['outcome']='failed'
    finally:
        if client_started:
            owner,_=call('client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p08.run"}}',client],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-owned-client',['docker','rm','--force',client],required=False)
                if code:errors.append('Owned client cleanup failed')
            else:errors.append('Client owner mismatch; retained')
        if started:
            call('database-logs',base+['logs','--no-color','--tail','100'],required=False)
            volume=project+'_database'
            owner,_=call('volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p08.run"}}',volume],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-owned-stack',base+['down','--volumes'],required=False)
                if code:errors.append('Owned stack cleanup failed')
            else:errors.append('Volume owner mismatch; retained')
        if errors: report['outcome']='failed'
        report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        report['inputs_sha256']=inputs_before
        if inputs_before!={str(p.relative_to(ROOT)):sha(p) for p in inputs}:
            errors.append('Inputs changed during execution; proof invalid');report['outcome']='failed'
        if not errors:
            try:shutil.rmtree(runtime);report['successful_owned_runtime_removed']=True
            except OSError:errors.append('Owned successful runtime cleanup failed');report['outcome']='failed'
        report['status']='failed' if errors else 'passed'
        report['source_sha256']=originals
        report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and p.name!='.DS_Store'}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),outcome=report['outcome'],errors=errors),indent=2))
    return bool(errors)


if __name__=='__main__':
    raise SystemExit(main())

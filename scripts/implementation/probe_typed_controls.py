#!/usr/bin/env python3
"""P10-W07 typed policy persistence, approval and bounded compilation."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P10/typed-control-runs'/rid
    runtime = ROOT/'.tools/P10/typed-controls'/rid
    private = runtime/'private'
    run.mkdir(parents=True)
    private.mkdir(parents=True, mode=0o700)
    project = 'maps-typed-controls-'+secrets.token_hex(5)
    label = 'mapsservice.p10.typedcontrols.run='+rid
    client = project+'-client'
    passwords = {name:secrets.token_hex(32) for name in ['operator','migrator','spatial','routing','martin']}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'),
               CGO_ENABLED='0', GOOS='linux', GOARCH='arm64', GOMAXPROCS='2', GOFLAGS='-mod=readonly -p=2')
    go = str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    commands, errors = [], []
    started = client_started = recovery_started = False
    recovery = client+'-recovery'
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, compose_project=project,
                  scope='Unmounted typed-control proposal, separate approval/withdrawal, current authority, exact graph/profile/direction/fraction bindings and departure-pinned policy. Ten fixed-principal native inventories and database/process restart. Twenty-six application-compiled policy payloads execute through an owned pinned native protobuf fixture bridge. No mounted product adapter, login, browser, general engine catalog importer, actual source/India/device/production acceptance.',
                  production_ready=False)
    originals = {p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    inputs=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'cmd/maps-db/main.go',*(ROOT/'internal/platform').rglob('*.go')]
    inputs += [p for folder in ['internal/platform/database','internal/roads','internal/routingcontrols','internal/access','internal/metadata','internal/inspection'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.name!='.DS_Store']
    inputs += [ROOT/'scripts/dev/owned_process.py',ROOT/'contracts/schemas/routing-control.schema.json',ROOT/'scripts/implementation/check_routing_control_schema.mjs']
    module=ROOT/'experiments/P02/routing'
    reference_path=ROOT/'evidence/P02/routing-adapter/20261019T112739.643893Z/report.json'
    reference=json.loads(reference_path.read_text())
    graphdir=ROOT/reference['runtime_directory']
    inputs += [reference_path,*[p for p in module.rglob('*') if p.is_file()]]
    inputs += [graphdir/n for n in reference['graph_files_sha256']]
    engine_name=project+'-engine'
    engine_started=False
    for n,h in reference['graph_files_sha256'].items():
        if sha(graphdir/n)!=h:raise ValueError('Retained native graph changed')
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    inputs += project_inputs(ROOT,go,env,['./internal/routingcontrols','./cmd/maps-db'],report)
    inputs_before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    for n in inputs_before:
        target=run/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/n).read_bytes())
    (run/'native').mkdir()
    install_cancellation()

    def call(name, argv, *, required=True, timeout=90,cwd=ROOT):
        try:
            p = owned_run(argv,cwd=cwd,env=env,timeout=timeout)
            out, err, code = p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or ''
            err, code = 'Timed out',124
        for password in passwords.values():
            out,err=out.replace(password,'[REDACTED]'),err.replace(password,'[REDACTED]')
        (run/(name+'.stdout')).write_text(out)
        (run/(name+'.stderr')).write_text(err)
        commands.append(dict(name=name,argv=argv,exit_code=code))
        if required and code:
            raise RuntimeError(name+' failed; raw evidence retained')
        return out,code

    base = ['docker','compose','--project-name',project,'--file',str(run/'compose.json'),'--env-file',str(runtime/'compose.env')]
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
        compose['services']['database']['labels']={'mapsservice.p10.typedcontrols.run':rid}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p10.typedcontrols.run':rid}}}
        compose['volumes']['database']['labels']={'mapsservice.p10.typedcontrols.run':rid}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        call('typed-control-schema',['node','scripts/implementation/check_routing_control_schema.mjs'])
        cross_env=env
        env=dict(env,CGO_ENABLED='1',GOOS='darwin',GOARCH='arm64')
        call('unit-contracts',[go,'test','-race','-count=1','-v','./internal/routingcontrols'],timeout=60)
        env=cross_env
        call('build-integration',[go,'test','-tags','integration','-c','-o',str(runtime/'controls.test'),'./internal/routingcontrols'],timeout=120)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-db'),'./cmd/maps-db'],timeout=120)
        saved_env=env
        env=dict(env,CGO_ENABLED='0')
        call('build-policy-bridge',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'policy-probe'),'./cmd/policy-probe'],timeout=120,cwd=module)
        env=saved_env
        report['binary_sha256']={name:sha(runtime/name) for name in ['controls.test','maps-db','policy-probe']}
        report['database_image_pin']=pins['postgis']
        started=True
        call('start-database',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        client_image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['client_image_pin']=client_image
        engine_started=True
        call('native-engine-start',['docker','run','--detach','--name',engine_name,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','512m','--cpus','1','--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=16777216','--mount','type=bind,src='+str(graphdir)+',dst=/data,readonly',reference['image'],'valhalla_service','/data/valhalla.json','1'])
        wait="import urllib.request,time;\nfor i in range(40):\n try:urllib.request.urlopen('http://"+engine_name+":8002/status',timeout=1).close();break\n except OSError:time.sleep(.2)\nelse:raise RuntimeError('Engine not ready')"
        call('native-engine-ready',['docker','run','--rm','--network',project+'_data','--platform','linux/arm64',client_image,'python3','-c',wait])
        bridge=['docker','run','--rm','--network',project+'_data','--platform','linux/arm64','--memory','128m','--cpus','1','--read-only','--cap-drop','ALL','--env','MAPS_PROBE_OUTPUT=/proof','--env','MAPS_ENGINE_URL=http://'+engine_name+':8002','--env','MAPS_GRAPH_RELEASE='+reference['graph_release'],'--mount','type=bind,src='+str(runtime/'policy-probe')+',dst=/policy-probe,readonly','--mount','type=bind,src='+str(run/'native')+',dst=/proof',client_image,'/policy-probe']
        call('native-current-restrictions',bridge+['inspect'])
        client_started=True
        _,code=call('native-integration',['docker','run','--name',client,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--env','MAPS_PROBE_OUTPUT=/proof','--mount','type=bind,src='+str(run/'native')+',dst=/proof','--mount','type=bind,src='+str(runtime/'controls.test')+',dst=/controls.test,readonly','--mount','type=bind,src='+str(runtime/'maps-db')+',dst=/maps-db,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly',client_image,'/bin/sh','-c','/controls.test -test.v -test.run ^TestNativeTypedControls$ -test.timeout 125s'],required=False,timeout=385)
        call('client-bounds-and-exit',['docker','inspect','--format','{{json .State}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}',client],required=False)
        if code:
            raise RuntimeError('Native integration failed; first attempt retained')
        expected=['SeparateApprovalAtomicAuditAndRetry','TimeOffsetsExpiryFutureAndProfileIsolation','WithdrawalAcrossInstancesAndPinnedInflightContext','SelfForgedStaleAndRevokedApproval','ConcurrentApprovalEditAndIdempotentRace','CurrentPublisherGrantAndGraphMismatchFailClosed','RoadDirectionFractionConflictAndHardLegality','RuleCountLimitCancellationAndSQLIsolation','ApplicationCompiledPoliciesForNativeEngine','DurableRecoverySeedAndIndependentContexts']
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativeTypedControls/'+name+' (' not in output for name in expected):
            raise ValueError('Missing required road native inventory')
        report['integration_cases_passed']=expected
        call('database-stop',base+['stop','database'])
        call('database-restart',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        recovery_started=True
        # Label and identical caps/mounts; separate process after actual restart.
        argv=['docker','run','--name',recovery,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--env','MAPS_PROBE_OUTPUT=/proof','--mount','type=bind,src='+str(run/'native')+',dst=/proof','--mount','type=bind,src='+str(runtime/'controls.test')+',dst=/controls.test,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly',client_image,'/controls.test','-test.v','-test.run','^TestNativeTypedControlsRecovery$','-test.timeout','25s']
        _,recovery_code=call('native-restart-recovery',argv,required=False,timeout=35)
        owner,_=call('recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p10.typedcontrols.run"}}',recovery],required=False)
        if owner.strip()==rid:
            call('cleanup-owned-recovery',['docker','rm','--force',recovery])
            recovery_started=False
        else:raise ValueError('Recovery owner mismatch')
        if recovery_code:raise ValueError('Restart recovery failed')
        report['restart_recovery_passed']=True
        native,_=call('native-compiled-policies',bridge)
        report['native_engine']=json.loads(native)
        policies=json.loads((run/'native/engine-cases.json').read_text())
        required={'baseline','draft-inert','polygon-approved','polygon-offset','future-after-expiry','polygon-withdrawn','truck-low','truck-high','directed-preference','reverse-unaffected','partial-outside','partial-inside','policy-no-route','truck-preference-unaffected','bicycle-preference-unaffected','future-departure-before-start','future-departure-at-start','future-departure-offset','departure-before-expiry-route-crosses','future-departure-at-expiry','future-departure-after-expiry','future-departure-withdrawn','inflight-pinned-across-expiry','new-acceptance-after-expiry','truck-preference-baseline','bicycle-preference-baseline','adjacent-before-boundary-pinned','adjacent-at-boundary-offset','adjacent-at-boundary-withdrawn'}
        if len(policies)!=29 or {p['name'] for p in policies}!=required or report['native_engine'].get('cases')!=29 or not report['native_engine'].get('passed'):raise ValueError('Incomplete native engine policy matrix')
        effects={x['name']:x for x in json.loads((run/'native/engine-results.json').read_text())}
        for mode in ['truck','bicycle']:
            if effects[mode+'-preference-baseline']['native_request_sha256']!=effects[mode+'-preference-unaffected']['native_request_sha256']:raise ValueError('Car preference changed another profile native request')
        call('database-versions',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        report['original_sources_preserved']=originals=={p:sha(ROOT/p) for p in originals}
        if not report['original_sources_preserved']:
            raise ValueError('Original source hash changed')
        report['outcome']='passed_typed_controls'
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
        report['outcome']='failed'
    finally:
        if engine_started:
            owner,_=call('engine-owner',['docker','inspect','--format','{{index .Config.Labels \"mapsservice.p10.typedcontrols.run\"}}',engine_name],required=False)
            if owner.strip()==rid:call('cleanup-owned-engine',['docker','rm','--force',engine_name],required=False)
            else:errors.append('Native engine owner mismatch; retained')
        if recovery_started:
            owner,_=call('cancelled-recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p10.typedcontrols.run"}}',recovery],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-cancelled-owned-recovery',['docker','rm','--force',recovery],required=False)
                if code:errors.append('Owned recovery cleanup failed')
            else:errors.append('Recovery owner mismatch; retained')
        if client_started:
            owner,_=call('client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p10.typedcontrols.run"}}',client],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-owned-client',['docker','rm','--force',client],required=False)
                if code:errors.append('Owned client cleanup failed')
            else:errors.append('Client owner mismatch; retained')
        if started:
            call('database-logs',base+['logs','--no-color','--tail','100'],required=False)
            volume=project+'_database'
            owner,_=call('volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p10.typedcontrols.run"}}',volume],required=False)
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

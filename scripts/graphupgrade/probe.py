#!/usr/bin/env python3
"""P13-W04 unmounted compatible release-set domain with actual PostGIS and process restart."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import secrets
import subprocess
import shutil
import sys
import argparse
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/implementation'))
from fixture_diagnostics import stage_event

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-graphs',action='store_true')
    args=parser.parse_args()
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P13/rebinding-native'/rid
    runtime = ROOT/'.tools/P13/rebinding'/rid
    private = runtime/'private'
    run.mkdir(parents=True)
    private.mkdir(parents=True, mode=0o700)
    project = 'maps-rebinding-'+secrets.token_hex(5)
    label = 'mapsservice.p13.rebinding.run='+rid
    client = project+'-client'
    passwords = {name:secrets.token_hex(32) for name in ['operator','migrator','spatial','routing','martin','ingest']}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'),
               CGO_ENABLED='0', GOOS='linux', GOARCH='arm64', GOMAXPROCS='2', GOFLAGS='-mod=readonly -p=2')
    go = str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    commands, errors = [], []
    started = client_started = recovery_started = False
    recovery = client+'-recovery'
    native_owned=[]
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, compose_project=project,
                  scope='P13-W04 unmounted durable graph-upgrade queue, actual cross-domain road reviews, immutable path/control retention, release admission locks and restart over synthetic admitted sets and straight-edge catalogs. Product UI, actual engine-catalog import, source/India/operator/distributed/device and full original/production acceptance remain open.',
                  production_ready=False)
    originals = {p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    inputs=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'cmd/maps-db/main.go',ROOT/'cmd/maps-db/main_test.go']
    if args.native_graphs:
        inputs += [ROOT/'scripts/graphupgrade/native_fixture.py',ROOT/'scripts/implementation/fixture_diagnostics.py',ROOT/'tests/fixtures/osm/config.json',ROOT/'experiments/P02/routing/fixtures/network.osm']
    inputs += [p for folder in ['internal','cmd'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.name!='.DS_Store' and (not p.name.endswith('_test.go') or 'graphupgrade' in p.parts)]
    inputs += [ROOT/'scripts/dev/owned_process.py',ROOT/'contracts/schemas/graph-upgrade-job.schema.json',ROOT/'scripts/graphupgrade/check-schema.mjs',ROOT/'apps/web/package.json',ROOT/'apps/web/package-lock.json',ROOT/'Makefile']
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    inputs=sorted(set(inputs+project_inputs(ROOT,go,env,['./internal/graphupgrade','./cmd/maps-db'],report)))
    inputs_before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    for n in inputs_before:
        target=run/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/n).read_bytes())
    (run/'native').mkdir()
    install_cancellation()

    def call(name, argv, *, required=True, timeout=90):
        clock=time.monotonic()
        stage_event(run,rid,name,'started',operation='graph_upgrade_verification')
        try:
            p = owned_run(argv,cwd=ROOT,env=env,timeout=timeout)
            out, err, code = p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or ''
            err, code = 'Timed out',124
        for password in passwords.values():
            out,err=out.replace(password,'[REDACTED]'),err.replace(password,'[REDACTED]')
        (run/(name+'.stdout')).write_text(out)
        (run/(name+'.stderr')).write_text(err)
        commands.append(dict(name=name,argv=argv,exit_code=code,elapsed_seconds=round(time.monotonic()-clock,3)))
        stage_event(run,rid,name,'completed',operation='graph_upgrade_verification',exit_code=code,elapsed_seconds=time.monotonic()-clock,error_kind='none' if not code else 'deadline_exceeded' if code==124 else 'command_failed')
        if required and code:
            raise RuntimeError(name+' failed; raw evidence retained')
        return out,code

    base = ['docker','compose','--project-name',project,'--file',str(run/'compose.json'),'--env-file',str(runtime/'compose.env')]
    try:
        endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://'):
            raise ValueError('Local Unix Docker required')
        before,_=call('preexisting-resources',['docker','ps','--all','--quiet','--no-trunc'])
        pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())
        (private/'database_password').write_text(passwords['operator']+'\n')
        (private/'database_password').chmod(0o444)
        for name,password in passwords.items():
            user='maps_bootstrap' if name=='operator' else 'fixture_'+name
            (private/(name+'_dsn')).write_text('postgres://'+user+':'+password+'@database:5432/maps?sslmode=disable\n')
            (private/(name+'_dsn')).chmod(0o400)
        compose=json.loads((ROOT/'deploy/compose.json').read_text())
        compose['services']={'database':compose['services']['database']}
        compose['services']['database']['labels']={'mapsservice.p13.rebinding.run':rid}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p13.rebinding.run':rid}}}
        compose['volumes']['database']['labels']={'mapsservice.p13.rebinding.run':rid}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        cross_env=env
        env=dict(env,CGO_ENABLED='1',GOOS='darwin',GOARCH='arm64')
        call('unit-contracts',[go,'test','-race','-count=1','-v','./internal/graphupgrade'],timeout=60)
        env=cross_env
        call('build-integration',[go,'test','-tags','integration','-c','-o',str(runtime/'rebinding.test'),'./internal/graphupgrade'],timeout=120)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-db'),'./cmd/maps-db'],timeout=120)
        report['binary_sha256']={name:sha(runtime/name) for name in ['rebinding.test','maps-db']}
        report['database_image_pin']=pins['postgis']
        started=True
        call('start-database',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        client_image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['client_image_pin']=client_image
        native_args=[]
        if args.native_graphs:
            from native_fixture import start
            # Build tool runs on this host; the integration binary remains ARM64 Linux.
            previous_goos,previous_goarch=env.pop('GOOS',None),env.pop('GOARCH',None)
            try: graphs=start(ROOT,run,runtime,client_image,project,rid,call,native_owned)
            finally:
                if previous_goos:env['GOOS']=previous_goos
                if previous_goarch:env['GOARCH']=previous_goarch
            native_args=['--env','MAPS_UPGRADE_NATIVE_GRAPHS=owned-disposable','--env','MAPS_UPGRADE_ENGINE_1=http://'+project+'-engine-1:8002','--env','MAPS_UPGRADE_ENGINE_2=http://'+project+'-engine-2:8002','--mount','type=bind,src='+str(graphs)+',dst=/native,readonly']
            report['native_graphs']=True
            report['binary_sha256']['maps-graph-host']=sha(runtime/'maps-graph-host')
            report['native_files_sha256']={str(p.relative_to(ROOT)):sha(p) for p in graphs.rglob('*') if p.is_file()}
            report['scope']='Two actual tiny engine-built graphs, imported native catalogue/profile descriptor bindings and the complete existing graph-upgrade queue inventory, exact native split/realignment/quarantine/history, current authority and actual database/process restart plus physical source engine retirement. Other release components/coverage/source admission are synthetic; no mounted product, authenticated/source/India/distributed/operator/device/production or whole-unit acceptance.'
        client_started=True
        _,code=call('native-integration',['docker','run','--name',client,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--env','MAPS_UPGRADE_EVIDENCE=/proof/manifest.json','--mount','type=bind,src='+str(run/'native')+',dst=/proof','--mount','type=bind,src='+str(runtime/'rebinding.test')+',dst=/rebinding.test,readonly','--mount','type=bind,src='+str(runtime/'maps-db')+',dst=/maps-db,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly']+native_args+[client_image,'/bin/sh','-c','/rebinding.test -test.v -test.run ^TestNativeUpgrade$ -test.timeout 145s'],required=False,timeout=160)
        call('client-bounds-and-exit',['docker','inspect','--format','{{json .State}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}',client],required=False)
        if code:
            raise RuntimeError('Native integration failed; first attempt retained')
        expected=['PinnedPrivateQueueAndDurableRetry', 'ReviewedSplitAndMetadataStaysDraft', 'ReviewedMergeDirectionAndScope', 'DeletedRealignedAndReusedIdentityQuarantine', 'SavedHistoryAndControlApprovalNotMigrated', 'StaleSubjectRevisionAndCurrentAvailability', 'CancelRestartAndLateGenerationFence', 'CurrentACLRevocationAndExpiredDelegation', 'ReleaseRejectionReadmissionFence', 'ConcurrentReviewOneLogicalDecision', 'AtomicDecisionFailureAndCancellation', 'BoundedQueueAndJobQuota', 'OwnerQueuePaginationAndRevocation', 'SQLIsolationAndImmutableDecisions', 'AdmissionLockHeldThroughDomainCommit', 'DurableSeedForRestart']
        output=(run/'native-integration.stdout').read_text()
        expected.append('CatalogueConsumesActualReviewedQueue')
        if args.native_graphs:expected+=['EngineBuiltCataloguesAndReviewedUpgrade','EngineBuiltCataloguesAndReviewedUpgrade/ControlGraphCompatibility']
        if any('--- PASS: TestNativeUpgrade/'+name+' (' not in output for name in expected):
            raise ValueError('Missing required release native inventory')
        report['integration_cases_passed']=expected
        schema=runtime/'schema';schema.mkdir()
        for n in ['package.json','package-lock.json']:shutil.copyfile(ROOT/'apps/web'/n,schema/n)
        call('schema-dependencies',['npm','--prefix',str(schema),'ci','--ignore-scripts','--no-audit','--no-fund','--cache',str(ROOT/'.tools/npm-cache')],timeout=120)
        call('schema',['node','scripts/graphupgrade/check-schema.mjs',str(run/'native/manifest.json'),str(schema/'package.json')])
        report['runtime_directory']=str(runtime.relative_to(ROOT))
        if args.native_graphs:
            owner,_=call('retire-source-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p13.rebinding.run"}}',project+'-engine-1'])
            if owner.strip()!=rid:raise ValueError('Source engine owner mismatch')
            call('retire-source-engine',['docker','stop','--time','3',project+'-engine-1'])
        call('database-stop',base+['stop','database'])
        call('database-restart',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        recovery_started=True
        # Label and identical caps/mounts; separate process after actual restart.
        argv=['docker','run','--name',recovery,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(runtime/'rebinding.test')+',dst=/rebinding.test,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(run/'native')+',dst=/proof,readonly']+native_args+[client_image,'/rebinding.test','-test.v','-test.run','^TestNativeUpgradeRecovery$','-test.timeout','25s']
        _,recovery_code=call('native-restart-recovery',argv,required=False,timeout=35)
        owner,_=call('recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p13.rebinding.run"}}',recovery],required=False)
        if owner.strip()==rid:
            call('cleanup-owned-recovery',['docker','rm','--force',recovery])
            recovery_started=False
        else:raise ValueError('Recovery owner mismatch')
        if recovery_code:raise ValueError('Restart recovery failed')
        report['restart_recovery_passed']=True
        if args.native_graphs:
            if 'native engine upgrade exact history recovered' not in (run/'native-restart-recovery.stdout').read_text():raise ValueError('Missing exact native restart proof')
            report['native_restart_and_source_retirement_passed']=True
        call('database-versions',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        report['original_sources_preserved']=originals=={p:sha(ROOT/p) for p in originals}
        if not report['original_sources_preserved']:
            raise ValueError('Original source hash changed')
        after,_=call('preexisting-resources-after',['docker','ps','--all','--quiet','--no-trunc'])
        if not set(before.splitlines())<=set(after.splitlines()):raise ValueError('Pre-existing container disappeared; no preservation claim')
        report['preexisting_containers_preserved']=True
        report['outcome']='passed_graph_upgrade_domain'
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
        report['outcome']='failed'
    finally:
        for name in reversed(native_owned):
            owner,code=call('native-owner-'+name,['docker','inspect','--format','{{index .Config.Labels "mapsservice.p13.rebinding.run"}}',name],required=False)
            if not code and owner.strip()==rid:
                call('native-logs-'+name,['docker','logs','--tail','80',name],required=False)
                _,code=call('native-cleanup-'+name,['docker','rm','--force',name],required=False)
                if code:errors.append('Owned native cleanup failed')
            elif not code:errors.append('Native owner mismatch; retained')
        if recovery_started:
            owner,_=call('cancelled-recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p13.rebinding.run"}}',recovery],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-cancelled-owned-recovery',['docker','rm','--force',recovery],required=False)
                if code:errors.append('Owned recovery cleanup failed')
            else:errors.append('Recovery owner mismatch; retained')
        if client_started:
            owner,_=call('client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p13.rebinding.run"}}',client],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-owned-client',['docker','rm','--force',client],required=False)
                if code:errors.append('Owned client cleanup failed')
            else:errors.append('Client owner mismatch; retained')
        if started:
            call('database-logs',base+['logs','--no-color','--tail','100'],required=False)
            volume=project+'_database'
            owner,_=call('volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p13.rebinding.run"}}',volume],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-owned-stack',base+['down','--volumes'],required=False)
                if code:errors.append('Owned stack cleanup failed')
            else:errors.append('Volume owner mismatch; retained')
        if errors: report['outcome']='failed'
        report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        report['inputs_sha256']=inputs_before
        if inputs_before!={str(p.relative_to(ROOT)):sha(p) for p in inputs}:
            errors.append('Inputs changed during execution; proof invalid');report['outcome']='failed'
        report['source_sha256']=originals
        report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and p.name!='.DS_Store'}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),outcome=report['outcome'],errors=errors),indent=2))
    return bool(errors)


if __name__=='__main__':
    raise SystemExit(main())

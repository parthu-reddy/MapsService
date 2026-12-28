#!/usr/bin/env python3
"""P10-W02 routing-owned road identity and graph-bound selection."""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import socket,time,urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--performance',action='store_true',help='three additional owned native load/tuning/freshness diagnostics; no rated/Java claim')
    parser.add_argument('--native-bridge',type=Path)
    parser.add_argument('--archive-report',type=Path,help='Explicit hash-checked existing archive passed to the owned browser fixture')
    parser.add_argument('--closed-loop',action='store_true',help='isolated self-authored single closed-edge browser variant; not native geometry proof')
    parser.add_argument('--browser',action='store_true');parser.add_argument('--base',default='/',choices=['/','/maps-service/']);parser.add_argument('--also-base',action='append',choices=['/','/maps-service/']);parser.add_argument('--project',action='append');parser.add_argument('--grep')
    args=parser.parse_args()
    if args.browser and not args.native_bridge:parser.error('--browser requires --native-bridge')
    if args.also_base and (not args.browser or len(set([args.base,*args.also_base]))!=1+len(args.also_base)):parser.error('--also-base requires a distinct browser hosting path')
    if args.closed_loop and not args.browser:parser.error('--closed-loop requires --browser')
    if args.closed_loop and not args.grep:args.grep='single closed physical edge'
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));browser_port=sock.getsockname()[1]
    bridge=args.native_bridge.resolve() if args.native_bridge else None
    if bridge and not all((bridge/n).is_file() for n in ['catalog.json','paths.json']):
        parser.error('native bridge results are missing')
    if bridge:
        native_report=json.loads((bridge.parent/'report.json').read_text())
        if native_report.get('status')!='passed' or native_report.get('errors'):
            parser.error('native bridge proof did not pass')
        bridge_names=['catalog.json','paths.json']
        breadth_names=['breadth.json','breadth-topology.json']
        if any((bridge/n).is_file() for n in breadth_names):
            if not all((bridge/n).is_file() for n in breadth_names):
                parser.error('native breadth inputs are incomplete')
            bridge_names += breadth_names
        if (bridge/'crossing.json').is_file():bridge_names.append('crossing.json')
        for n in bridge_names:
            if sha(bridge/n)!=native_report['artifacts_sha256']['results/'+n]:
                parser.error('native bridge result hash changed')
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P10/road-runs'/rid
    runtime = ROOT/'.tools/P10/roads'/rid
    private = runtime/'private'
    run.mkdir(parents=True)
    private.mkdir(parents=True, mode=0o700)
    project = 'maps-roads-'+secrets.token_hex(5)
    label = 'mapsservice.p10.roads.run='+rid
    client = project+'-client'
    passwords = {name:secrets.token_hex(32) for name in ['operator','migrator','spatial','routing','martin']}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'),
               CGO_ENABLED='0', GOOS='linux', GOARCH='arm64', GOMAXPROCS='2', GOFLAGS='-mod=readonly -p=2')
    env['MAPS_ROAD_CLOSED_EDGE']='owned' if args.closed_loop else ''
    go = str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    commands, errors = [], []
    started = client_started = recovery_started = False
    recovery = client+'-recovery'
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, compose_project=project,
                  scope='Unmounted road/section identity, exact point/interval/direction scopes and immutable graph/profile/catalog bindings. Fixed native principals and routing-owned authority, synthetic straight-edge catalog, pinned native arm64 Go/emulated amd64 PostGIS. No engine catalog import, HTTP/browser/product identity/source/India/production acceptance.',
                  production_ready=False)
    if bridge:
        report['scope']='Unmounted road/section identity and routing authority plus the exact hash-checked tiny native curved catalogue/fraction inputs: immutable real-native catalogue/selection persistence, exact partial match, reverse refusal and database/process restart. Fixed native principals and explicit durable-group remap remain engineering fixtures. No mounted HTTP/browser/identity, general catalogue enumeration/source/India/device/production acceptance.'
    originals = {p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    inputs=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'cmd/maps-db/main.go',*(ROOT/'internal/platform').rglob('*.go')]
    inputs += [p for folder in ['internal/platform/database','internal/roads','internal/access','internal/metadata','internal/inspection','internal/platform/httpapi'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.name!='.DS_Store']
    inputs += [ROOT/'scripts/dev/owned_process.py']
    if bridge:
        inputs += [bridge/n for n in ['catalog.json','paths.json']]+[bridge.parent/'report.json']
        inputs += [bridge/n for n in ['breadth.json','breadth-topology.json','crossing.json'] if (bridge/n).is_file()]
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    inputs += project_inputs(ROOT,go,env,['./internal/roads','./cmd/maps-db'],report)
    if args.archive_report:
        archive_report=args.archive_report.resolve()
        archive_report.relative_to(ROOT/'evidence/P06/archive-runs')
        inputs.append(archive_report)
    inputs_before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    for n in inputs_before:
        target=run/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/n).read_bytes())
    results=run/'results';results.mkdir()
    if args.browser:
        report['scope']='Rendered explicit road selection and routing-owned durable storage using exact retained native curved catalogue, fixed principal, pinned browser/asset fixtures. Native authority/strict HTTP, restart and existing road inventories remain integration evidence; identity/source/India/devices/full-original/production remain open.'
        report['selection']=dict(variant='self_authored_closed_edge' if args.closed_loop else 'retained_native',projects=args.project or [],base=args.base,also_base=args.also_base or [],grep=args.grep,automatic_retries=0)
        if args.closed_loop:report['scope']='Rendered self-authored single closed physical edge selection, exact seam/full/reverse scope, real routing-owned durable save/reload and database/process restart. Retained native bridge and other native road inventories remain separate. No native closed-edge geometry, source/India/identity/device/production or whole-unit acceptance.'
        inputs_before.update({str(p.relative_to(ROOT)):sha(p) for folder in ['apps/web/src','tests/e2e/roads','tests/roads','tests/metadata'] for p in (ROOT/folder).rglob('*') if p.is_file()})
        for p in [ROOT/'scripts/mapexperience/probe.py',ROOT/'tests/e2e/serve-workspace.mjs',ROOT/'tests/e2e/roads.config.ts']:inputs_before[str(p.relative_to(ROOT))]=sha(p)
    # Snapshot the complete browser/native closure after optional inputs join it.
    for n in inputs_before:
        target=run/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
        if not target.exists():
            target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/n).read_bytes())
    install_cancellation()

    def call(name, argv, *, required=True, timeout=90):
        try:
            if name=='native-integration' and args.browser:
                with (run/'native.live.stdout').open('w') as outlog,(run/'native.live.stderr').open('w') as errlog:
                    process=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=outlog,stderr=errlog)
                    try:
                        for _ in range(600):
                            try:
                                with urllib.request.urlopen(f'http://127.0.0.1:{browser_port}/fixture-status',timeout=.5) as response:ready=response.status==200
                                if ready:break
                            except OSError:pass
                            if process.poll() is not None:break
                            time.sleep(.1)
                        else:raise RuntimeError('native road fixture readiness timeout')
                        if process.poll() is not None:raise RuntimeError('native road fixture exited before browser')
                        report['browser_reports']=[]
                        for index,base_path in enumerate([args.base,*(args.also_base or [])]):
                            browser=['python3','scripts/mapexperience/probe.py','--area-url',f'http://127.0.0.1:{browser_port}','--roads','--base',base_path]
                            if args.archive_report:browser+=['--archive-report',str(args.archive_report)]
                            for project_name in args.project or []:browser+=['--project',project_name]
                            if args.grep:browser+=['--grep',args.grep]
                            browser_out,_=call('road-browser'+('' if index==0 else '-'+str(index+1)),browser,required=False,timeout=1100)
                            child=json.loads(browser_out)['evidence'];report['browser_reports'].append(child)
                            if index==0:report['browser_report']=child
                            browser_report=json.loads((ROOT/child).read_text())
                            if browser_report.get('status')!='passed':
                                errors.append('Rendered browser inventory failed; retained');break
                    finally:
                        (results/'browser.done').write_text('done')
                        try:process.wait(timeout=20)
                        except subprocess.TimeoutExpired:process.kill();process.wait()
                out,err,code=(run/'native.live.stdout').read_text(),(run/'native.live.stderr').read_text(),process.returncode
            else:
                p = owned_run(argv,cwd=ROOT,env=(dict(env,CGO_ENABLED="1",GOOS="darwin",GOARCH="arm64") if name.startswith("road-browser") else env),timeout=timeout)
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
        compose['services']['database']['labels']={'mapsservice.p10.roads.run':rid}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':not args.browser,'labels':{'mapsservice.p10.roads.run':rid}}}
        compose['volumes']['database']['labels']={'mapsservice.p10.roads.run':rid}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        cross_env=env
        env=dict(env,CGO_ENABLED='1',GOOS='darwin',GOARCH='arm64')
        if args.browser:call('road-client-model',['node','--test','tests/roads/client.test.mjs','tests/metadata/client.test.mjs'])
        call('unit-contracts',[go,'test','-race','-count=1','-v','./internal/roads'],timeout=60)
        env=cross_env
        call('build-integration',[go,'test','-tags','integration','-c','-o',str(runtime/'roads.test'),'./internal/roads'],timeout=120)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-db'),'./cmd/maps-db'],timeout=120)
        report['binary_sha256']={name:sha(runtime/name) for name in ['roads.test','maps-db']}
        report['database_image_pin']=pins['postgis']
        started=True
        call('start-database',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        client_image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['client_image_pin']=client_image
        client_started=True
        bridge_mount=(['--env','MAPS_NATIVE_ROAD_RESULTS=/native-road','--mount','type=bind,src='+str(bridge)+',dst=/native-road,readonly'] if bridge else [])
        results_mount=(['--env','MAPS_NINE_PERFORMANCE=owned'] if args.performance else [])+['--env','MAPS_ROAD_CROSSING_RESULTS=/results','--mount','type=bind,src='+str(results)+',dst=/results']
        browser_mount=(['--publish',f'127.0.0.1:{browser_port}:8080','--env','MAPS_ROAD_SELECTION_HOLD=owned','--env','MAPS_ROAD_SELECTION_RESULTS=/results'] if args.browser else [])
        if args.closed_loop:browser_mount += ['--env','MAPS_ROAD_SELECTION_CLOSED=owned']
        _,code=call('native-integration',['docker','run',*bridge_mount,*browser_mount,*results_mount,'--name',client,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(runtime/'roads.test')+',dst=/roads.test,readonly','--mount','type=bind,src='+str(runtime/'maps-db')+',dst=/maps-db,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly',client_image,'/bin/sh','-c','/roads.test -test.v -test.run ^TestNativeRoads$ -test.timeout '+('1250s' if args.browser else '215s' if args.performance else '125s')],required=False,timeout=1350 if args.browser else 385)
        call('client-bounds-and-exit',['docker','inspect','--format','{{json .State}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}',client],required=False)
        if code:
            raise RuntimeError('Native integration failed; first attempt retained')
        expected=['CanonicalSelectionIdentityAndAtomicAudit','ConcurrentRetriesBodyActorAndOperationScopes','ScopeMatchingDirectionPointAndRepeatedPaths','CurrentAuthorityGrantsRevocationAndReplay','PreconditionsConcurrentEditsAndImmutableHistory','GraphSwitchAndReviewRequiredHistoricalSelection','ImmutableSQLDomainAndPublicationIsolation','RollbackCancellationOutboxAndRecovery','DurableSeedAndPoolRelease','EnrichmentPublicationConflictProvenanceAndBatchPagination','EnrichmentWithdrawalCorrectionAndCurrentPublisher','EnrichmentCancellationRecoveryAndSQLDomainIsolation','EnrichmentLongPathMeasuredBudgetAndExplicitContinuation','EnrichmentHTTPCurrentPublicationAfterPinnedPathBarrier','EnrichmentExactPartialPointDirectionAndDisagreement','CorrectionReviewedGraph_split','CorrectionReviewedGraph_merge','CorrectionReviewedGraph_deleted','CorrectionReviewedGraph_realigned','CorrectionReviewedGraph_reused','CorrectionTransferIdempotencyAuthorityAndMalformed','CorrectionReviewConcurrencyRollbackCancellationAndSQLIsolation','CorrectionEnrichmentRechecksHeadBeforeProjection']
        expected.extend(['PrivateSectionInspectionCurrentParentSingleConnection','SelectionHTTPAuthorityPinsExactScopeAndStrictWire','RoutingTemplatesOwnershipAdmissionAndRecovery','CorrectionTemplateTransferAndAdmission'])
        if args.performance:expected.extend(['MixedActorConcurrencyRevocationAndDensePool','BeforeAfterIndexPreservesIndependentOracles','FreshnessActualScheduledSuccessFailure'])
        if args.browser:expected.append('RenderedNativeRoadSelectionFixture')
        if bridge: expected.extend(['NativeCurvedCatalogPersistenceAndExactPathMatch','NativeCurvedBindingCorrectionAndRecovery'])
        if bridge and (bridge/'breadth.json').is_file(): expected.append('NativeBreadthCatalogPersistenceAndExactPathMatch')
        if bridge and (bridge/'crossing.json').is_file():expected.append('NativeLevelSeparatedCrossingEnrichment')
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativeRoads/'+name+' (' not in output for name in expected):
            raise ValueError('Missing required road native inventory')
        report['integration_cases_passed']=expected
        call('database-stop',base+['stop','database'])
        call('database-restart',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        recovery_started=True
        # Label and identical caps/mounts; separate process after actual restart.
        argv=['docker','run',*bridge_mount,'--env','MAPS_ROAD_CROSSING_RESULTS=/results','--mount','type=bind,src='+str(results)+',dst=/results,readonly',*(['--env','MAPS_ROAD_SELECTION_RESULTS=/results'] if args.browser else []),'--name',recovery,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(runtime/'roads.test')+',dst=/roads.test,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly',client_image,'/roads.test','-test.v','-test.run','^TestNativeRoadsRecovery$','-test.timeout','25s']
        _,recovery_code=call('native-restart-recovery',argv,required=False,timeout=35)
        owner,_=call('recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p10.roads.run"}}',recovery],required=False)
        if owner.strip()==rid:
            call('cleanup-owned-recovery',['docker','rm','--force',recovery])
            recovery_started=False
        else:raise ValueError('Recovery owner mismatch')
        if recovery_code:raise ValueError('Restart recovery failed')
        report['restart_recovery_passed']=True
        report['native_bridge_results']=str(bridge.relative_to(ROOT)) if bridge else None
        call('database-versions',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        report['original_sources_preserved']=originals=={p:sha(ROOT/p) for p in originals}
        if not report['original_sources_preserved']:
            raise ValueError('Original source hash changed')
        report['outcome']='passed_road_bindings'
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
        report['outcome']='failed'
    finally:
        if recovery_started:
            owner,_=call('cancelled-recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p10.roads.run"}}',recovery],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-cancelled-owned-recovery',['docker','rm','--force',recovery],required=False)
                if code:errors.append('Owned recovery cleanup failed')
            else:errors.append('Recovery owner mismatch; retained')
        if client_started:
            owner,_=call('client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p10.roads.run"}}',client],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-owned-client',['docker','rm','--force',client],required=False)
                if code:errors.append('Owned client cleanup failed')
            else:errors.append('Client owner mismatch; retained')
        if started:
            call('database-logs',base+['logs','--no-color','--tail','100'],required=False)
            volume=project+'_database'
            owner,_=call('volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p10.roads.run"}}',volume],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-owned-stack',base+['down','--volumes'],required=False)
                if code:errors.append('Owned stack cleanup failed')
            else:errors.append('Volume owner mismatch; retained')
        if errors: report['outcome']='failed'
        report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        report['inputs_sha256']=inputs_before
        if any(sha(ROOT/n)!=h for n,h in inputs_before.items()):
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

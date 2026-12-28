#!/usr/bin/env python3
"""P08-W04 canonical saved revisions, concurrency, lifecycle and authorised point queries."""
from pathlib import Path
import argparse
import socket
import time
import urllib.request
import datetime
import hashlib
import json
import os
import secrets
import subprocess
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--browser',action='store_true');parser.add_argument('--archive-report',type=Path);args=parser.parse_args()
    with socket.socket() as sock:sock.bind(('127.0.0.1',0));browser_port=sock.getsockname()[1]
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P08/revision-runs'/rid
    runtime = ROOT/'.tools/P08/revisions'/rid
    private = runtime/'private'
    run.mkdir(parents=True)
    results=run/'results';results.mkdir()
    private.mkdir(parents=True, mode=0o700)
    project = 'maps-area-revisions-'+secrets.token_hex(5)
    label = 'mapsservice.p08.run='+rid
    client = project+'-client'
    passwords = {name:secrets.token_hex(32) for name in ['operator','migrator','spatial','routing','martin']}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'),
               CGO_ENABLED='0', GOOS='linux', GOARCH='arm64', GOMAXPROCS='2', GOFLAGS='-mod=readonly -p=2')
    go = str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    commands, errors = [], []
    started = client_started = False
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, compose_project=project,
                  scope='Unmounted canonical validated save/replacement/history/archive/restore/export and covers-point domain methods; trusted fixed principals, synthetic coverage, native arm64 Go/emulated amd64 PostGIS. W01/W02 regressions and actual database/process restart. Reviewed complete area publication, private/public record isolation and current anonymous projection, plus optional rendered fixed-publisher root/subpath journey. Narrow unmounted adapters tested; no rendered authenticated journey, identity/private overlay, source/India, devices or production acceptance.',
                  production_ready=False)
    originals = {p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    inputs=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'cmd/maps-db/main.go',*(ROOT/'internal/platform').rglob('*.go')]
    inputs += [p for folder in ['internal/platform/database','internal/areas','internal/access','internal/areapublication'] for p in (ROOT/folder).rglob('*') if p.is_file()]
    inputs += [ROOT/'config/contracts/limits.v1.json', ROOT/'config/contracts/metadata.v1.json',ROOT/'contracts/openapi/area-publication-candidate-v1.json']
    inputs += [ROOT/'tests/fixtures/areas/geometry.json',ROOT/'scripts/areageometry/fixtures.py',ROOT/'experiments/P02/topology/requirements-oracle.lock']
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    inputs += project_inputs(ROOT,go,env,['./internal/areas','./internal/areapublication','./cmd/maps-db'],report)
    if args.browser:
        inputs += [ROOT/'scripts/mapexperience/probe.py',ROOT/'tests/e2e/areapublication.config.ts',ROOT/'tests/e2e/savedareas/fixtures.ts',ROOT/'tests/e2e/serve-workspace.mjs']
        inputs += [p for folder in ['apps/web/src','tests/e2e/areapublication'] for p in (ROOT/folder).rglob('*') if p.is_file()]
    inputs_before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    for n in inputs_before:
        target=run/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/n).read_bytes())
    install_cancellation()

    def call(name, argv, *, required=True, timeout=90):
        try:
            p = owned_run(argv,cwd=ROOT,env=env,timeout=timeout)
            out, err, code = p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as exc:
            out = exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or ''
            err, code = 'Timed out',124
        except OSError as failure:
            out,err,code='',json.dumps({'operation':'area_revision_verification','stage':name,'run_id':rid,'error_kind':type(failure).__name__,'errno':failure.errno,'underlying_kind':type(failure.__context__).__name__ if failure.__context__ else 'unknown'}),125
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
        compose['services']['database']['labels']={'mapsservice.p08.run':rid}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':not args.browser,'labels':{'mapsservice.p08.run':rid}}}
        compose['volumes']['database']['labels']={'mapsservice.p08.run':rid}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        cross_env=env
        env=dict(env,CGO_ENABLED='1',GOOS='darwin',GOARCH='arm64')
        call('unit-contracts',[go,'test','-race','-count=1','-timeout=45s','-v','./internal/areas','./internal/areapublication'],timeout=180)
        env=cross_env
        call('build-integration',[go,'test','-tags','integration','-c','-o',str(runtime/'areas.test'),'./internal/areas'],timeout=120)
        call('build-publication',[go,'test','-tags','integration','-c','-o',str(runtime/'publication.test'),'./internal/areapublication'],timeout=120)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-db'),'./cmd/maps-db'],timeout=120)
        report['binary_sha256']={name:sha(runtime/name) for name in ['areas.test','publication.test','maps-db']}
        report['database_image_pin']=pins['postgis']
        started=True
        call('start-database',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        client_image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['client_image_pin']=client_image
        client_started=True
        _,code=call('native-integration',['docker','run','--name',client,'--label',label,'--mount','type=bind,src='+str(results)+',dst=/results','--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(runtime/'areas.test')+',dst=/areas.test,readonly','--mount','type=bind,src='+str(runtime/'maps-db')+',dst=/maps-db,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(ROOT/'tests/fixtures/areas')+',dst=/fixtures,readonly',client_image,'/bin/sh','-c','/areas.test -test.v -test.run ^TestNativeAreas$ -test.timeout 115s && /areas.test -test.v -test.run ^TestNativeAreaGeometry$ -test.timeout 115s && /areas.test -test.v -test.run ^TestNativeAreaRevisions$ -test.timeout 125s'],required=False,timeout=385)
        call('client-bounds-and-exit',['docker','inspect','--format','{{json .State}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}',client],required=False)
        if code:
            raise RuntimeError('Native integration failed; first attempt retained')
        expected=['PrivateSnapshotOwnerTypedValuesAndAtomicAudit','RetryCanonicalBodyConflictAndActorOperationScope','ConcurrentSameKeyOneSnapshotAndReceipt','CurrentActorReplayDenialsAndGrantLedger','ImmutableSnapshotsPrivateSQLIsolationAndPublicationGuard','DeferredHeadMissingOwnerWrongKindAndRollback']
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativeAreas/'+name+' (' not in output for name in expected):
            raise ValueError('Native integration returned without every required case passing')
        report['schema_regression_cases_passed']=expected
        geometry_cases=['CanonicalPartsHolesPrecisionAndIndependentMetrics','TopologyDiagnosticsNoRepairOrMutation','WholeCoverageHoleGapBoundaryIslandAndUnion','OrientationPolicyAndShapeIdentity','UsableInclusiveComplexityAndEarlyRefusal','NativeSQLTimeoutAndCoverageAdmissionBudgets','CoverageSnapshotSourceIdentityAndMissingContext','BoundedCapacityCancellationAndPoolRecovery','ReadOnlySQLAndNoPriorRevisionEffects']
        if any('--- PASS: TestNativeAreaGeometry/'+name+' (' not in output for name in geometry_cases):
            raise ValueError('Missing required geometry case')
        report['integration_cases_passed']=geometry_cases
        revision_cases=['CompressedIngressAndDirectServiceBeforeIdentitySQL','InertMetadataDoesNotFetchURLsOrChangeAccess','CanonicalSaveSnapshotMetricsAndAtomicEffects','LostReceiptReplayBodyConflictOperationAndActorScopes','MissingStaleETagAndExplicitTypedReplacement','ConcurrentDifferentEditsOneCommit','ArchiveRestoreHistoryAndCurrentDiscovery','CoversBoundaryHoleInteriorIslandAndAmbiguousMatches','CurrentGrantsControlHistoryExportAndReplay','ValidationFailureCancelledWriteAndRollback','SavedCoverageCorpusAtomicRejectionAndOrientation','RevocationSerializesBeforeAndAfterSaveAndReplay','ImmutableSQLHeadsOriginalDraftsAndRoleIsolation','OriginalDraftLifecycleNeverBecomesValidated','DurableRecoverySeedAndPoolRelease']
        if any('--- PASS: TestNativeAreaRevisions/'+name+' (' not in output for name in revision_cases):
            raise ValueError('Missing required saved revision case')
        report['revision_cases_passed']=revision_cases
        publication_client=client+'-publication'
        publication_argv=['docker','run','--name',publication_client,'--label',label,'--mount','type=bind,src='+str(results)+',dst=/results','--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(runtime/'publication.test')+',dst=/publication.test,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(ROOT/'tests/fixtures/areas')+',dst=/fixtures,readonly']
        if args.browser:publication_argv += ['--publish',f'127.0.0.1:{browser_port}:8080','--env','MAPS_PUBLICATION_HOLD=owned']
        publication_argv += [client_image,'/publication.test','-test.v','-test.run','^TestNativeAreaPublication$','-test.timeout','850s' if args.browser else '115s']
        try:
            if args.browser:
                with (run/'publication-native.stdout').open('w') as out,(run/'publication-native.stderr').open('w') as err:
                    process=subprocess.Popen(publication_argv,cwd=ROOT,env=env,stdout=out,stderr=err)
                    command=dict(name='publication-native',argv=publication_argv,exit_code=None);commands.append(command)
                    try:
                        ready=False
                        for _ in range(600):
                            try:
                                with urllib.request.urlopen(f'http://127.0.0.1:{browser_port}/fixture-status',timeout=.5) as response:ready=response.status==200
                                if ready:break
                            except OSError:pass
                            if process.poll() is not None:break
                            time.sleep(.1)
                        if not ready:raise RuntimeError('publication fixture did not become ready; native failure retained')
                        report['browser_reports']=[]
                        for index,hosting in enumerate(['/','/maps-service/']):
                            browser=['python3','scripts/mapexperience/probe.py','--area-url',f'http://127.0.0.1:{browser_port}','--area-publication','--base',hosting]
                            if args.archive_report:browser += ['--archive-report',str(args.archive_report)]
                            cross_env=env;env=dict(env,CGO_ENABLED='1',GOOS='darwin',GOARCH='arm64')
                            try:output,_=call('publication-browser-'+str(index),browser,timeout=390)
                            finally:env=cross_env
                            report['browser_reports'].append(json.loads(output)['evidence'])
                    finally:
                        (results/'browser.done').write_text('done')
                        try:process.wait(timeout=15)
                        except subprocess.TimeoutExpired:process.kill();process.wait()
                        command['exit_code']=process.returncode
                if process.returncode:raise RuntimeError('Publication native failed; evidence retained')
            else:call('publication-native',publication_argv,timeout=125)
        finally:
            owner,_=call('publication-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p08.run"}}',publication_client],required=False)
            if owner.strip()==rid:call('cleanup-owned-publication',['docker','rm','--force',publication_client])
        publication_cases=['DistinctCurrentPublisherMFAAndExactValidatedContent','ExplicitHTTPPublicationOnlyPublicRecordsAndPrivateHistory','PointLookupExactAnonymousBOwnerSets','OneConnectionCurrentChildWithdrawalAndParentSerialization','EditArchiveRestoreWithdrawAndNeverImplicitlyRepublish','CurrentApprovalReplayAndImmutableReviewSQL','DurablePublicationRecoverySeed']
        output=(run/'publication-native.stdout').read_text()
        if any('--- PASS: TestNativeAreaPublication/'+name+' (' not in output for name in publication_cases):raise ValueError('Missing required area publication case')
        report['publication_cases_passed']=publication_cases
        call('database-stop',base+['stop','database'])
        call('database-restart',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        recovery=client+'-recovery'
        # Label and identical caps/mounts; separate process after actual restart.
        argv=['docker','run','--name',recovery,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(runtime/'areas.test')+',dst=/areas.test,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly',client_image,'/areas.test','-test.v','-test.run','^TestNativeAreaRevisionRecovery$','-test.timeout','25s']
        _,recovery_code=call('native-restart-recovery',argv,required=False,timeout=35)
        owner,_=call('recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p08.run"}}',recovery],required=False)
        if owner.strip()==rid:
            call('cleanup-owned-recovery',['docker','rm','--force',recovery])
        else:raise ValueError('Recovery owner mismatch')
        if recovery_code:raise ValueError('Restart recovery failed')
        publication_recovery=[x.replace(recovery,recovery+'-publication').replace(str(runtime/'areas.test'),str(runtime/'publication.test')).replace('dst=/areas.test','dst=/publication.test').replace('/areas.test','/publication.test').replace('^TestNativeAreaRevisionRecovery$','^TestNativeAreaPublicationRecovery$') for x in argv]
        publication_recovery[publication_recovery.index(client_image):publication_recovery.index(client_image)]=['--mount','type=bind,src='+str(results)+',dst=/results']
        try:call('publication-restart-recovery',publication_recovery,timeout=35)
        finally:
            owner,_=call('publication-recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p08.run"}}',recovery+'-publication'],required=False)
            if owner.strip()==rid:call('cleanup-owned-publication-recovery',['docker','rm','--force',recovery+'-publication'])
        report['restart_recovery_passed']=True
        call('database-versions',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        report['original_sources_preserved']=originals=={p:sha(ROOT/p) for p in originals}
        if not report['original_sources_preserved']:
            raise ValueError('Original source hash changed')
        report['outcome']='passed_area_revisions'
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
        report['status']='passed' if not errors and report.get('outcome')=='passed_area_revisions' else 'failed'
        if report['status']=='passed':
            import shutil
            shutil.rmtree(runtime)
            report['successful_owned_runtime_removed']=True
        report['source_sha256']=originals
        report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and (p.parent==run or p.is_relative_to(results))}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(evidence=str(run.relative_to(ROOT)),outcome=report['outcome'],errors=errors),indent=2))
    return bool(errors)


if __name__=='__main__':
    raise SystemExit(main())

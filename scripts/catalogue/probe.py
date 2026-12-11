#!/usr/bin/env python3
"""P12-W04 unmounted catalogue/release/job domain with actual PostGIS and process restart."""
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
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--engine-plan',action='store_true',help='dispatch the existing tiny prepared native input through the catalogue worker')
    args=ap.parse_args()
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P12/catalogue-native'/rid
    runtime = ROOT/'.tools/P12/catalogue'/rid
    private = runtime/'private'
    run.mkdir(parents=True)
    private.mkdir(parents=True, mode=0o700)
    project = 'maps-catalogue-'+secrets.token_hex(5)
    label = 'mapsservice.p12.catalogue.run='+rid
    client = project+'-client'
    passwords = {name:secrets.token_hex(32) for name in ['operator','migrator','spatial','routing','martin','ingest']}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'),
               CGO_ENABLED='0', GOOS='linux', GOARCH='arm64', GOMAXPROCS='2', GOFLAGS='-mod=readonly -p=2')
    go = str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    commands, errors = [], []
    started = client_started = recovery_started = False
    recovery = client+'-recovery'
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, compose_project=project,
                  scope='Unmounted platform catalogue, immutable bundles, current fixed-principal publisher review, atomic release/revert, bounded job/cancellation/generation and rebinding review state. Actual capped native PostGIS, TLS read/preview handler and database/process restart. No rendered publisher UI, session integration, real source/India/admission, road verifier/worker orchestration, public asset deployment or production acceptance.',
                  production_ready=False)
    originals = {p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    inputs=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'cmd/maps-db/main.go',ROOT/'cmd/maps-db/main_test.go']
    inputs += [p for folder in ['internal/platform/database','internal/catalogue','internal/access'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.name!='.DS_Store']
    inputs += [p for folder in ['internal/enginejobs','internal/ingestion','internal/nativeosm','internal/searchindex'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in {'.go','.proto'}]
    inputs += [ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/catalogue/check-schema.mjs',ROOT/'contracts/schemas/layer-bundle.schema.json',ROOT/'contracts/openapi/catalogue-candidate-v1.json',ROOT/'apps/web/package.json',ROOT/'apps/web/package-lock.json']
    engine_args=[]
    if args.engine_plan:
        prior=ROOT/'evidence/P04/engine-job-runs/20261025T175325.843449Z/report.json'
        old=json.loads(prior.read_text())
        if old['status']!='passed':raise ValueError('unpassed native input prerequisite')
        old_root=ROOT/'.tools/P04/engine-jobs/20261025T175325.843449Z'
        release='00000000-0000-4000-8000-000000000461'
        prepared=old_root/'prepared'/release
        seal=old_root/'fresh'/release/'build.json'
        for name in ['fresh.stdout','fixture/policy.json']:
            if sha(prior.parent/name)!=old['artifacts_sha256'][name]:raise ValueError('retained native recipe drift')
        if sha(seal)!=json.loads((prior.parent/'fresh.stdout').read_text())['result']['build_manifest_sha256']:
            raise ValueError('retained build seal drift')
        pin=json.loads(seal.read_text())
        plan=run/'native'/'engine';plan.mkdir(parents=True)
        policy=json.loads((prior.parent/'fixture/policy.json').read_text())
        (plan/'plan.json').write_text(json.dumps(dict(policy=policy,release=release,prepared_sha256=pin['prepared_manifest_sha256'],source_sha256=pin['source_sha256']))+'\n')
        output=runtime/'engine-output';output.mkdir()
        inputs += [prior,seal,prior.parent/'fresh.stdout',prior.parent/'fixture/policy.json',*[p for p in prepared.rglob('*') if p.is_file()],plan/'plan.json']
        engine_args=['--env','MAPS_CATALOGUE_ENGINE_FIXTURE=owned-disposable','--tmpfs','/tmp:rw,size=32m','--hostname','maps-engine-worker','--add-host','maps-engine-worker:127.0.0.1','--mount','type=bind,src='+str(prepared)+',dst=/engine-prepared,readonly','--mount','type=bind,src='+str(plan)+',dst=/engine-proof,readonly','--mount','type=bind,src='+str(output)+',dst=/engine-output']
        report['native_engine_input_reuse']=dict(report=str(prior.relative_to(ROOT)),prepared_sha256=pin['prepared_manifest_sha256'],source_sha256=pin['source_sha256'],source_scope='Exact immutable tiny input only; new build and worker dispatch execute freshly')
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    inputs=sorted(set(inputs+project_inputs(ROOT,go,env,['./internal/catalogue','./cmd/maps-db'],report)))
    inputs_before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    for n in inputs_before:
        target=run/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/n).read_bytes())
    (run/'native').mkdir(exist_ok=True)
    install_cancellation()

    def call(name, argv, *, required=True, timeout=90):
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
        commands.append(dict(name=name,argv=argv,exit_code=code))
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
        compose['services']['database']['labels']={'mapsservice.p12.catalogue.run':rid}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p12.catalogue.run':rid}}}
        compose['volumes']['database']['labels']={'mapsservice.p12.catalogue.run':rid}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        cross_env=env
        env=dict(env,CGO_ENABLED='1',GOOS='darwin',GOARCH='arm64')
        call('unit-contracts',[go,'test','-race','-count=1','-v','./internal/catalogue'],timeout=60)
        env=cross_env
        call('build-integration',[go,'test','-tags','integration','-c','-o',str(runtime/'catalogue.test'),'./internal/catalogue'],timeout=120)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-db'),'./cmd/maps-db'],timeout=120)
        report['binary_sha256']={name:sha(runtime/name) for name in ['catalogue.test','maps-db']}
        report['database_image_pin']=pins['postgis']
        started=True
        call('start-database',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        client_image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['client_image_pin']=client_image
        client_started=True
        _,code=call('native-integration',['docker','run','--name',client,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true',*engine_args,'--env','MAPS_DATABASE_FIXTURE=owned-disposable','--env','MAPS_CATALOGUE_HTTP_EVIDENCE=/proof/http.jsonl','--mount','type=bind,src='+str(run/'native')+',dst=/proof','--mount','type=bind,src='+str(runtime/'catalogue.test')+',dst=/catalogue.test,readonly','--mount','type=bind,src='+str(runtime/'maps-db')+',dst=/maps-db,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly',client_image,'/bin/sh','-c','/catalogue.test -test.v -test.run ^TestNativeCatalogue$ -test.timeout 145s'],required=False,timeout=160)
        call('client-bounds-and-exit',['docker','inspect','--format','{{json .State}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}',client],required=False)
        if code:
            raise RuntimeError('Native integration failed; first attempt retained')
        expected=['PublicSafeInventoryAndPrivateIsolation', 'RightsQACompatibilityAndPrivateAdmissionRefused', 'DistinctCurrentPublisherAndImmutableAdmission', 'AtomicPublishRaceAuditAndDurableRetry', 'WholeBundleRevertAndRejectedActiveWithdrawal', 'JobCancelRestartFenceAndCheckpoint', 'JobAttemptAndReviewReferenceLimits', 'BoundedCompletionReplayAndRebindingQueue', 'RebindingVerifierFailsClosedAndPinsProof', 'OriginalActorRevocationExpiryAndCurrentPublisher', 'AtomicFailureCancellationAndPoolRelease', 'TLSHTTPVisibilityStrictPathsAndNoMutations', 'ImmutableSQLAndServiceRoleIsolation', 'JobQuotaAndCandidateSafePreservation', 'DurableSeedAndCurrentHashes']
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativeCatalogue/'+name+' (' not in output for name in expected):
            raise ValueError('Missing required catalogue native inventory')
        expected.append('DistributedWorkerClaimCancelRecoveryAndRecipePins')
        if '--- PASS: TestNativeCatalogue/DistributedWorkerClaimCancelRecoveryAndRecipePins (' not in output:
            raise ValueError('Missing distributed worker native inventory')
        report['integration_cases_passed']=expected
        if args.engine_plan:
            if '--- PASS: TestNativeCatalogue/ActualNativeEngineDispatchAndCompletedRetry (' not in output:
                raise ValueError('Missing actual native catalogue engine inventory')
            report['integration_cases_passed'].append('ActualNativeEngineDispatchAndCompletedRetry')
        schema=runtime/'schema';schema.mkdir()
        for n in ['package.json','package-lock.json']:shutil.copyfile(ROOT/'apps/web'/n,schema/n)
        call('schema-dependencies',['npm','--prefix',str(schema),'ci','--ignore-scripts','--no-audit','--no-fund','--cache',str(ROOT/'.tools/npm-cache')],timeout=120)
        call('schema',['node','scripts/catalogue/check-schema.mjs',str(run/'native/http.jsonl'),str(schema/'package.json')])
        report['tls_observations']=len((run/'native/http.jsonl').read_text().splitlines())
        report['runtime_directory']=str(runtime.relative_to(ROOT))
        call('database-stop',base+['stop','database'])
        call('database-restart',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        recovery_started=True
        # Label and identical caps/mounts; separate process after actual restart.
        argv=['docker','run','--name',recovery,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true',*engine_args,'--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(runtime/'catalogue.test')+',dst=/catalogue.test,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly',client_image,'/catalogue.test','-test.v','-test.run','^TestNativeCatalogueRecovery$','-test.timeout','25s']
        _,recovery_code=call('native-restart-recovery',argv,required=False,timeout=35)
        owner,_=call('recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p12.catalogue.run"}}',recovery],required=False)
        if owner.strip()==rid:
            call('cleanup-owned-recovery',['docker','rm','--force',recovery])
            recovery_started=False
        else:raise ValueError('Recovery owner mismatch')
        if recovery_code:raise ValueError('Restart recovery failed')
        report['restart_recovery_passed']=True
        call('database-versions',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        report['original_sources_preserved']=originals=={p:sha(ROOT/p) for p in originals}
        if not report['original_sources_preserved']:
            raise ValueError('Original source hash changed')
        after,_=call('preexisting-resources-after',['docker','ps','--all','--quiet','--no-trunc'])
        if not set(before.splitlines())<=set(after.splitlines()):raise ValueError('Pre-existing container disappeared; no preservation claim')
        report['preexisting_containers_preserved']=True
        report['outcome']='passed_catalogue_domain'
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
        report['outcome']='failed'
    finally:
        if recovery_started:
            owner,_=call('cancelled-recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p12.catalogue.run"}}',recovery],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-cancelled-owned-recovery',['docker','rm','--force',recovery],required=False)
                if code:errors.append('Owned recovery cleanup failed')
            else:errors.append('Recovery owner mismatch; retained')
        if client_started:
            owner,_=call('client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p12.catalogue.run"}}',client],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-owned-client',['docker','rm','--force',client],required=False)
                if code:errors.append('Owned client cleanup failed')
            else:errors.append('Client owner mismatch; retained')
        if started:
            call('database-logs',base+['logs','--no-color','--tail','100'],required=False)
            volume=project+'_database'
            owner,_=call('volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p12.catalogue.run"}}',volume],required=False)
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

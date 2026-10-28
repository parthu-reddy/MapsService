#!/usr/bin/env python3
"""P13-W01 unmounted compatible release-set domain with actual PostGIS and process restart."""
from pathlib import Path
import datetime
import hashlib
import json
import os
import secrets
import subprocess
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P13/releases-native'/rid
    runtime = ROOT/'.tools/P13/releases'/rid
    private = runtime/'private'
    run.mkdir(parents=True)
    private.mkdir(parents=True, mode=0o700)
    project = 'maps-releases-'+secrets.token_hex(5)
    label = 'mapsservice.p13.releases.run='+rid
    client = project+'-client'
    passwords = {name:secrets.token_hex(32) for name in ['operator','migrator','spatial','routing','martin','ingest']}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'),
               CGO_ENABLED='0', GOOS='linux', GOARCH='arm64', GOMAXPROCS='2', GOFLAGS='-mod=readonly -p=2')
    go = str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go')
    commands, errors = [], []
    started = client_started = recovery_started = False
    recovery = client+'-recovery'
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, compose_project=project,
                  scope='P13-W01 unmounted compatible release sets over 21 operator-registered synthetic component descriptors and checksum-constrained payload bytes, exact required dependency and source-skew gates, current distinct publisher review, atomic CAS publish/revert, rejection withdrawal, durable receipts/audit/outbox, backend interruption, role isolation and actual database/process restart. No native archive/graph/style decoding or source admission adapters, product identity/mounting, serving pool/client pinning, national data, full original scenarios or production acceptance.',
                  production_ready=False)
    originals = {p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    inputs=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'cmd/maps-db/main.go',ROOT/'cmd/maps-db/main_test.go']
    inputs += [p for folder in ['internal/platform/database','internal/releases','internal/access'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.name!='.DS_Store']
    inputs += [ROOT/'config/operator/release-retention.v1.json',ROOT/'scripts/dev/owned_process.py',ROOT/'contracts/schemas/release-set.schema.json',ROOT/'scripts/releases/check-schema.mjs',ROOT/'apps/web/package.json',ROOT/'apps/web/package-lock.json',ROOT/'Makefile']
    sys.path.insert(0,str(ROOT/'scripts/testing'))
    from go_closure import project_inputs
    inputs += project_inputs(ROOT,go,env,['./internal/releases','./cmd/maps-db'],report)
    inputs_before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    for n in inputs_before:
        target=run/'inputs'/(n+'.snapshot' if n.endswith('.go') else n)
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((ROOT/n).read_bytes())
    (run/'native').mkdir()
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
        compose['services']['database']['labels']={'mapsservice.p13.releases.run':rid}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p13.releases.run':rid}}}
        compose['volumes']['database']['labels']={'mapsservice.p13.releases.run':rid}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        cross_env=env
        env=dict(env,CGO_ENABLED='1',GOOS='darwin',GOARCH='arm64')
        call('unit-contracts',[go,'test','-race','-count=1','-v','./internal/releases'],timeout=60)
        env=cross_env
        call('build-integration',[go,'test','-tags','integration','-c','-o',str(runtime/'releases.test'),'./internal/releases'],timeout=120)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-db'),'./cmd/maps-db'],timeout=120)
        report['binary_sha256']={name:sha(runtime/name) for name in ['releases.test','maps-db']}
        report['database_image_pin']=pins['postgis']
        started=True
        call('start-database',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        client_image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['client_image_pin']=client_image
        client_started=True
        _,code=call('native-integration',['docker','run','--name',client,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--env','MAPS_RELEASE_MANIFEST_EVIDENCE=/proof/manifest.json','--mount','type=bind,src='+str(run/'native')+',dst=/proof','--mount','type=bind,src='+str(runtime/'releases.test')+',dst=/releases.test,readonly','--mount','type=bind,src='+str(runtime/'maps-db')+',dst=/maps-db,readonly','--mount','type=bind,src='+str(ROOT/'config/operator/release-retention.v1.json')+',dst=/retention-policy.json,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly',client_image,'/bin/sh','-c','/releases.test -test.v -test.run ^TestNativeReleases$ -test.timeout 145s'],required=False,timeout=160)
        call('client-bounds-and-exit',['docker','inspect','--format','{{json .State}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}',client],required=False)
        if code:
            raise RuntimeError('Native integration failed; first attempt retained')
        expected=['CompletePreparedSetAndInspectableContext','ExactPostalStyleGraphBindingsAndControls','MissingUnadmittedAndCorruptArtifactsRefused','ExplicitSourceSkewThresholds','CurrentDistinctPublisherMFAAndAdmission','ConcurrentPublishCASAndDurableRetry','ImmutableRequestSnapshotAcrossWholeSetSwitch','InterruptedPointerCommitLeavesKnownGood','CancellationAtomicAuditFailureAndPoolRecovery','RevertRejectAndReadmissionNeverRepublishes','RevokedExpiredAndAnonymousRetriesRefused','ArtifactRecheckAndSyntheticAdmissionFence','RollbackRetentionMinimumPriorAndSharedReferenceInventory','GeneratedPayloadGCDryRunCutoffAndReferenceFence','ImmutableSQLServiceRoleAndUserDataIsolation','QuotaAndPreconditionFailuresPreserveState','DurableSeedAndReceiptRecovery','GlobalCandidateAndEventQuotas']
        output=(run/'native-integration.stdout').read_text()
        if any('--- PASS: TestNativeReleases/'+name+' (' not in output for name in expected):
            raise ValueError('Missing required release native inventory')
        report['integration_cases_passed']=expected
        schema=runtime/'schema';schema.mkdir()
        for n in ['package.json','package-lock.json']:shutil.copyfile(ROOT/'apps/web'/n,schema/n)
        call('schema-dependencies',['npm','--prefix',str(schema),'ci','--ignore-scripts','--no-audit','--no-fund','--cache',str(ROOT/'.tools/npm-cache')],timeout=120)
        call('schema',['node','scripts/releases/check-schema.mjs',str(run/'native/manifest.json'),str(schema/'package.json')])
        report['runtime_directory']=str(runtime.relative_to(ROOT))
        call('database-stop',base+['stop','database'])
        call('database-restart',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        recovery_started=True
        # Label and identical caps/mounts; separate process after actual restart.
        argv=['docker','run','--name',recovery,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--mount','type=bind,src='+str(runtime/'releases.test')+',dst=/releases.test,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly',client_image,'/releases.test','-test.v','-test.run','^TestNativeReleasesRecovery$','-test.timeout','25s']
        _,recovery_code=call('native-restart-recovery',argv,required=False,timeout=35)
        owner,_=call('recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p13.releases.run"}}',recovery],required=False)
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
        report['outcome']='passed_releases_domain'
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
        report['outcome']='failed'
    finally:
        if recovery_started:
            owner,_=call('cancelled-recovery-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p13.releases.run"}}',recovery],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-cancelled-owned-recovery',['docker','rm','--force',recovery],required=False)
                if code:errors.append('Owned recovery cleanup failed')
            else:errors.append('Recovery owner mismatch; retained')
        if client_started:
            owner,_=call('client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p13.releases.run"}}',client],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-owned-client',['docker','rm','--force',client],required=False)
                if code:errors.append('Owned client cleanup failed')
            else:errors.append('Client owner mismatch; retained')
        if started:
            call('database-logs',base+['logs','--no-color','--tail','100'],required=False)
            volume=project+'_database'
            owner,_=call('volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p13.releases.run"}}',volume],required=False)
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

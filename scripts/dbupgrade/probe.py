#!/usr/bin/env python3
"""P13-W05 owned SQL compatibility rehearsal and actual domain rollback retention."""
from pathlib import Path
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
    rid = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run = ROOT/'evidence/P13/upgrade-native'/rid
    runtime = ROOT/'.tools/P13/upgrade'/rid
    private = runtime/'private'
    run.mkdir(parents=True)
    private.mkdir(parents=True, mode=0o700)
    project = 'maps-upgrade-'+secrets.token_hex(5)
    label = 'mapsservice.p13.upgrade.run='+rid
    client = project+'-client'
    passwords = {name:secrets.token_hex(32) for name in ['operator','migrator','spatial','routing','martin','ingest']}
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'),
               CGO_ENABLED='0', GOOS='linux', GOARCH='arm64', GOFLAGS='-mod=readonly')
    go = str(ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go')
    commands, errors = [], []
    started = False
    active_clients = set()
    recovery = client+'-recovery'
    report = dict(run_id=rid, started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  commands=commands, errors=errors, compose_project=project,
                  scope='P13-W05 test-only old/new SQL consumers exercise the actual forward migration runner in an owned schema rehearsal. Actual area/metadata/saved-route stores and full user-table hashes prove synthetic release rollback retention. No production schema, service startup gate or browser changes; full product/source/operator/device acceptance remains open.',
                  production_ready=False)
    originals = {p:sha(ROOT/p) for p in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    inputs=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'deploy/compose.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'cmd/maps-db/main.go',ROOT/'cmd/maps-db/main_test.go']
    inputs += [p for folder in ['internal','cmd'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.name!='.DS_Store']
    inputs += [ROOT/'scripts/dev/owned_process.py',ROOT/'Makefile']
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
        compose['services']['database']['labels']={'mapsservice.p13.upgrade.run':rid}
        compose['secrets']={'database_password':compose['secrets']['database_password']}
        compose['networks']={'data':{'internal':True,'labels':{'mapsservice.p13.upgrade.run':rid}}}
        compose['volumes']['database']['labels']={'mapsservice.p13.upgrade.run':rid}
        (run/'compose.json').write_text(json.dumps(compose,indent=2)+'\n')
        (runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+pins['postgis']+'\n')
        cross_env=env
        env=dict(env,CGO_ENABLED='1',GOOS='darwin',GOARCH='arm64')
        call('unit-contracts',[go,'test','-race','-count=1','-v','./internal/platform/database','./internal/releases'],timeout=60)
        env=cross_env
        call('build-integration',[go,'test','-tags','integration','-c','-o',str(runtime/'upgrade.test'),'./internal/platform/database'],timeout=120)
        call('build-domain',[go,'test','-tags','integration','-c','-o',str(runtime/'rollback.test'),'./internal/releases'],timeout=120)
        call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-db'),'./cmd/maps-db'],timeout=120)
        report['binary_sha256']={name:sha(runtime/name) for name in ['upgrade.test','rollback.test','maps-db']}
        report['database_image_pin']=pins['postgis']
        started=True
        call('start-database',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        client_image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
        report['client_image_pin']=client_image
        def binary(name, executable, method, timeout):
            active_clients.add(name)
            argv=['docker','run','--name',name,'--label',label,'--network',project+'_data','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--env','MAPS_USER_ROLLBACK_EVIDENCE=/proof/user-rollback.json','--mount','type=bind,src='+str(run/'native')+',dst=/proof','--mount','type=bind,src='+str(runtime/executable)+',dst=/test,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly',client_image,'/test','-test.v','-test.run','^'+method+'$','-test.timeout',str(timeout)+'s']
            _,code=call(method,argv,required=False,timeout=timeout+15)
            call(method+'-bounds',['docker','inspect','--format','{{json .State}} memory={{.HostConfig.Memory}} cpus={{.HostConfig.NanoCpus}} pids={{.HostConfig.PidsLimit}}',name],required=False)
            owner,_=call(method+'-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p13.upgrade.run"}}',name],required=False)
            if owner.strip()!=rid:raise ValueError('Owned test label mismatch')
            call(method+'-cleanup',['docker','rm','--force',name])
            active_clients.remove(name)
            if code:raise ValueError(method+' failed; first attempt retained')
        binary(client,'upgrade.test','TestNativeRollingUpgrade',110)
        expected=['IncompleteBackfillBlocksContractWithoutOldConsumer','ExpandLockBudgetAndAtomicAbort','OldNewOverlapRevisionACLAndFuturePayload','BackfillKillResumeAndConcurrentEditorLockBudget','ContractBlocksLiveOldAndUnsafeDowngrade','LeastPrivilegeAndDurableSeed']
        output=(run/'TestNativeRollingUpgrade.stdout').read_text()
        if any('--- PASS: TestNativeRollingUpgrade/'+name+' (' not in output for name in expected):raise ValueError('Missing required rolling inventory')
        binary(client+'-domain','rollback.test','TestNativeReleaseUserRollback',85)
        domain=json.loads((run/'native/user-rollback.json').read_text())
        if domain['status']!='passed' or len(domain['tables_sha256'])<50:raise ValueError('Incomplete actual domain preservation')
        report['integration_cases_passed']=expected+['ActualDomainReleaseRollbackAllUserTables']
        report['preserved_user_tables']=len(domain['tables_sha256'])
        report['runtime_directory']=str(runtime.relative_to(ROOT))
        call('database-stop',base+['stop','database'])
        call('database-restart',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
        binary(recovery,'upgrade.test','TestNativeRollingRecovery',25)
        binary(recovery+'-domain','rollback.test','TestNativeReleaseUserRecovery',25)
        report['domain_restart_recovery_passed']=True
        report['restart_recovery_passed']=True
        call('database-versions',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
        report['original_sources_preserved']=originals=={p:sha(ROOT/p) for p in originals}
        if not report['original_sources_preserved']:
            raise ValueError('Original source hash changed')
        after,_=call('preexisting-resources-after',['docker','ps','--all','--quiet','--no-trunc'])
        if not set(before.splitlines())<=set(after.splitlines()):raise ValueError('Pre-existing container disappeared; no preservation claim')
        report['preexisting_containers_preserved']=True
        report['outcome']='passed_database_upgrade_rehearsal'
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc))
        report['outcome']='failed'
    finally:
        for name in sorted(active_clients):
            owner,_=call('cancelled-client-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p13.upgrade.run"}}',name],required=False)
            if owner.strip()==rid:
                _,code=call('cleanup-cancelled-owned-client',['docker','rm','--force',name],required=False)
                if code:errors.append('Owned client cleanup failed')
            else:errors.append('Client owner mismatch; retained')
        if started:
            call('database-logs',base+['logs','--no-color','--tail','100'],required=False)
            volume=project+'_database'
            owner,_=call('volume-owner',['docker','volume','inspect','--format','{{index .Labels "mapsservice.p13.upgrade.run"}}',volume],required=False)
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

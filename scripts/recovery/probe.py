#!/usr/bin/env python3
"""Owned physical PostgreSQL encrypted-backup/PITR/fallback acceptance drill."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, secrets, shutil, subprocess, sys, time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/dev'),str(ROOT/'scripts/testing')]
from owned_process import run as owned_run, install_cancellation
from go_closure import project_inputs

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--reuse-prerequisites',type=Path);args=parser.parse_args()
    run=args.output.resolve();run.relative_to(ROOT);run.mkdir(parents=True,exist_ok=False)
    runtime=ROOT/'.tools/recovery'/run.name;runtime.mkdir(parents=True,mode=0o700,exist_ok=False)
    private=runtime/'private';private.mkdir(mode=0o700);work=runtime/'work';work.mkdir(mode=0o777);work.chmod(0o777)
    (work/'wal').mkdir(mode=0o777);(work/'wal').chmod(0o777)
    objects=run/'objects';objects.mkdir();proof=run/'native';proof.mkdir()
    project='maps-recovery-'+secrets.token_hex(5);network=project+'-data';volume=project+'-source';source=project+'-source'
    label='mapsservice.recovery.run';containers=[];network_created=False;volume_created=False
    passwords={n:secrets.token_hex(32) for n in ['operator','spatial','routing','martin','ingest']}
    for name,password in passwords.items():
        user='maps_bootstrap' if name=='operator' else 'fixture_'+name
        p=private/(name+'_dsn');p.write_text('postgres://'+user+':'+password+'@database:5432/maps?sslmode=disable\n');p.chmod(0o400)
    (private/'password').write_text(passwords['operator']);(private/'password').chmod(0o444)
    key=private/'backup-key';key.write_bytes(secrets.token_bytes(32));key.chmod(0o600)
    wrong=private/'wrong-key';wrong.write_bytes(secrets.token_bytes(32));wrong.chmod(0o600)
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly -p=1')
    go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go');image=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis'];commands=[]
    report=dict(status='running',started_at_utc=now(),commands=commands,errors=[],scope='Actual owned native PostgreSQL physical backup, authenticated encrypted object restore, PITR and corrupt/missing-WAL fallback on real Maps domain records. Protected serving remains unmounted; no Java, source, production or whole-unit recovery acceptance.',production_ready=False)
    def call(name,argv,timeout=90,expected=0):
        started=time.monotonic();row=dict(name=name,argv=list(map(str,argv)),operation='physical_recovery',stage=name,run_id=run.name,started_at_utc=now());commands.append(row)
        try:
            p=owned_run(row['argv'],cwd=ROOT,env=env,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as e:out=e.stdout or '';err=e.stderr or '';code=124
        if isinstance(out,bytes):out=out.decode(errors='replace')
        if isinstance(err,bytes):err=err.decode(errors='replace')
        for password in passwords.values():out=out.replace(password,'[REDACTED]');err=err.replace(password,'[REDACTED]')
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        row.update(exit_code=code,duration_seconds=time.monotonic()-started,finished_at_utc=now(),error_kind='none' if code==0 else 'expected_refusal' if expected is None else 'command_failed')
        if expected is not None and code!=expected:raise ValueError(name+'_failed')
        return out,code
    def db(name,sql,container=source):return call(name,['docker','exec',container,'psql','-X','-U','maps_bootstrap','-d','maps','-At','-v','ON_ERROR_STOP=1','-c',sql])[0].strip()
    def stop(name):
        call('stop-'+name,['docker','stop','--time','5',name])
        call('remove-'+name,['docker','rm',name])
    def helper(name,argv,expected=0):
        container=project+'-tool-'+str(len(containers));containers.append(container)
        return call(name,['docker','run','--rm','--name',container,'--label',label+'='+run.name,'--pull','never','--platform','linux/arm64','--network','none','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','96','--mount','type=bind,src='+str(work)+',dst=/work',image,*argv],expected=expected)
    def native(name,test,phase,checkpoint,expected_seed='seed.json'):
        container=project+'-native-'+str(len(containers));containers.append(container)
        out,_=call(name,['docker','run','--rm','--name',container,'--label',label+'='+run.name,'--pull','never','--platform','linux/arm64','--network',network,'--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--env','MAPS_USER_ROLLBACK_EVIDENCE=/proof/'+expected_seed,'--env','MAPS_BACKUP_CHECKPOINT=/proof/'+checkpoint,'--env','MAPS_BACKUP_PHASE='+phase,'--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(proof)+',dst=/proof','--mount','type=bind,src='+str(runtime/'recovery.test')+',dst=/recovery.test,readonly','--entrypoint','/recovery.test',image,'-test.v','-test.run',test,'-test.timeout','100s'],timeout=115)
        if '--- PASS:' not in out or '--- FAIL:' in out:raise ValueError('native_inventory_failed')
    def seal(path,context):
        target=objects/(context+'.sealed')
        call('seal-'+context,[runtime/'maps-backup-object','--input',path,'--output',target,'--key-file',key,'--context',context,'seal'])
        return dict(file=str(target.relative_to(run)),sha256=sha(target),context=context,plain_sha256=sha(path),plain_bytes=path.stat().st_size)
    def open_object(obj,target,name,keyfile=None,cipher=None,expected=None):
        return call(name,[runtime/'maps-backup-object','--input',cipher or run/obj['file'],'--output',target,'--key-file',keyfile or private/'recovered-key','--context',obj['context'],'--expected-sha256',obj['sha256'],'open'],expected=expected)
    def start_database(name,mount,recover=None):
        containers.append(name)
        argv=['docker','run','--detach','--name',name,'--label',label+'='+run.name,'--pull','never','--platform','linux/arm64','--network',network,'--network-alias','database','--memory','768m','--memory-swap','768m','--cpus','1','--pids-limit','256','--env','PGDATA=/var/lib/postgresql/data','--env','POSTGRES_DB=maps','--env','POSTGRES_USER=maps_bootstrap','--env','POSTGRES_PASSWORD_FILE=/secrets/password','--mount','type=bind,src='+str(private/'password')+',dst=/secrets/password,readonly','--mount',mount]
        if recover:argv+=['--mount','type=bind,src='+str(work/recover/'wal')+',dst=/archive,readonly']
        else:argv+=['--mount','type=bind,src='+str(work)+',dst=/work']
        argv += [image,'postgres','-c','max_connections=25','-c','shared_buffers=64MB','-c','log_parameter_max_length_on_error=0']
        if recover:argv += ['-c','archive_mode=off','-c','hot_standby=off','-c','restore_command=cp /archive/%f %p','-c','recovery_target_name=maps_'+recover.split('-')[0],'-c','recovery_target_action=promote']
        else:argv += ['-c','wal_level=replica','-c','archive_mode=on','-c','archive_command=test ! -f /work/wal/%f && cp %p /work/wal/%f']
        call('start-'+name,argv)
    def ready(name,timeout=35):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            # The image's temporary init server has only a Unix socket. Wait for
            # the actual TCP server used by the independent domain client.
            p=subprocess.run(['docker','exec',name,'pg_isready','-h','127.0.0.1','-U','maps_bootstrap','-d','maps'],capture_output=True)
            if p.returncode==0:return True
            state=subprocess.run(['docker','inspect','--format','{{.State.Running}}',name],capture_output=True,text=True)
            if state.stdout.strip()=='false':return False
            time.sleep(.2)
        return False
    install_cancellation()
    inputs=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/testing/go_closure.py',ROOT/'config/toolchain/stack-images.json',ROOT/'config/contracts/workloads.v1.json',ROOT/'go.mod',ROOT/'go.sum']
    inputs+=project_inputs(ROOT,go,env,['./internal/releases','./cmd/maps-backup-object'],report)
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    for p in inputs:
        out=run/'sources'/(str(p.relative_to(ROOT))+'.snapshot');out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
    try:
        if shutil.disk_usage(ROOT).free<4<<30:raise ValueError('insufficient_fixture_space')
        report['resources_before']=call('resources-before',['docker','ps','--all','--quiet','--no-trunc'])[0].splitlines()
        if not call('docker-endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])[0].strip().startswith('unix://'):raise ValueError('local_docker_required')
        report['postgres_image']=image
        if args.reuse_prerequisites:
            previous=args.reuse_prerequisites.resolve();previous.relative_to(ROOT);prior=json.loads(previous.read_text())
            for stage in ['object-unit','build-object','build-domain']:
                if not any(c.get('name')==stage and c.get('exit_code')==0 for c in prior['commands']):raise ValueError('unpassed_prerequisite')
            reused={n:h for n,h in prior['inputs_sha256'].items() if n!='scripts/recovery/probe.py'}
            for n,h in reused.items():
                if sha(ROOT/n)!=h:raise ValueError('reuse_source_drift')
            for n,h in prior['artifacts_sha256'].items():
                if sha(previous.parent/n)!=h:raise ValueError('reuse_artifact_drift')
            for name,digest in prior['binary_sha256'].items():
                binary=ROOT/'.tools/recovery'/previous.parent.name/name
                if sha(binary)!=digest:raise ValueError('reuse_binary_drift')
                shutil.copyfile(binary,runtime/name);(runtime/name).chmod(0o700)
            report['reused_prerequisites']=dict(report=str(previous.relative_to(ROOT)),sha256=sha(previous),stages=['object-unit','build-object','build-domain'],inputs_sha256=reused,scope='Exact current successful unit/build children only; database, key, roles, data, backup, restore and all fault cases execute fresh.')
        else:
            call('object-unit',[go,'test','-race','-count=1','./internal/backupobject','./cmd/maps-backup-object'],timeout=60)
            call('build-object',[go,'build','-trimpath','-buildvcs=false','-o',runtime/'maps-backup-object','./cmd/maps-backup-object'])
            cross={**env,'GOOS':'linux','GOARCH':'arm64','CGO_ENABLED':'0'};old=env;env=cross
            call('build-domain',[go,'test','-tags','integration','-c','-o',runtime/'recovery.test','./internal/releases'],timeout=120);env=old
        report['binary_sha256']={p.name:sha(p) for p in [runtime/'maps-backup-object',runtime/'recovery.test']}
        call('network',['docker','network','create','--internal','--label',label+'='+run.name,network]);network_created=True
        call('volume',['docker','volume','create','--label',label+'='+run.name,volume]);volume_created=True
        start_database(source,'type=volume,src='+volume+',dst=/var/lib/postgresql')
        if not ready(source):raise ValueError('source_not_ready')
        report['postgres_version']=db('postgres-version','SELECT version()')
        native('seed','^TestNativeBackupSeed$','A','checkpoint-A.json')
        call('basebackup',['docker','exec','--user','postgres',source,'pg_basebackup','-U','maps_bootstrap','-D','/work/base','--format=tar','--gzip','--wal-method=none','--checkpoint=fast','--manifest-checksums=SHA256','--no-password'],timeout=90)
        targets={}
        for phase in ['A','B','C']:
            if phase!='A':native('write-'+phase,'^TestNativeBackupAcknowledgedWrite$',phase,'checkpoint-'+phase+'.json')
            targets[phase]=db('point-'+phase,"SELECT lsn::text||'|'||pg_walfile_name(lsn) FROM (SELECT pg_create_restore_point('maps_"+phase+"') lsn) s").split('|')
            db('archive-'+phase,'SELECT pg_switch_wal()')
            end=time.monotonic()+15
            while not (work/'wal'/targets[phase][1]).is_file() and time.monotonic()<end:time.sleep(.1)
            if not (work/'wal'/targets[phase][1]).is_file():raise ValueError('archive_not_durable')
        report['restore_targets']=targets
        catalog={name:seal(work/'base'/name,name) for name in ['base.tar.gz','backup_manifest']}
        wal={p.name:seal(p,p.name) for p in sorted((work/'wal').iterdir()) if len(p.name)==24}
        report['object_catalog']=catalog;report['wal_objects']=wal
        (run/'backup-object-manifest.json').write_text(json.dumps(dict(base=catalog,wal=wal,targets=targets,scope='Owned synthetic physical backup; protected serving fenced'),indent=2)+'\n')
        # Actual local key recovery, with the source copy subsequently destroyed.
        recovered=private/'recovered-key';shutil.copyfile(key,recovered);recovered.chmod(0o600);key.unlink()
        for mode,keyfile in [('missing',private/'unavailable-key'),('wrong',wrong)]:
            _,code=open_object(catalog['base.tar.gz'],work/('refused-'+mode),'key-'+mode,keyfile=keyfile)
            if code==0:raise ValueError('key_refusal_missing')
        # Original primary is disposable and deliberately stopped at the incident.
        report['incident_at_utc']=now();stop(source)
        opened=work/'opened';opened.mkdir()
        for name,obj in {**catalog,**wal}.items():
            open_object(obj,opened/name,'open-'+name,expected=0)
            if sha(opened/name)!=obj['plain_sha256']:raise ValueError('opened_bytes_mismatch')
        checkpoints={phase:json.loads((proof/('checkpoint-'+phase+'.json')).read_text()) for phase in ['A','B','C']}
        rpo_limit=json.loads((ROOT/'config/contracts/workloads.v1.json').read_text())['additional_targets']['rpo_minutes']*60
        def restore(phase,suffix,missing=None):
            started=time.monotonic();at=now()
            attempt=phase+'-'+suffix;target=work/attempt;target.mkdir();(target/'wal').mkdir()
            for name in wal:
                if name!=missing:shutil.copyfile(opened/name,target/'wal'/name)
            helper('unpack-'+attempt,['sh','-c','mkdir /work/'+attempt+'/data && tar -xzf /work/opened/base.tar.gz -C /work/'+attempt+'/data && cp /work/opened/backup_manifest /work/'+attempt+'/data/backup_manifest && touch /work/'+attempt+'/data/recovery.signal && chmod 700 /work/'+attempt+'/data'])
            helper('verify-base-'+attempt,['pg_verifybackup','--no-parse-wal','/work/'+attempt+'/data'])
            name=project+'-'+attempt;start_database(name,'type=bind,src='+str(target)+',dst=/var/lib/postgresql',recover=attempt)
            is_ready=ready(name,20 if missing else 35)
            if missing:
                out,_=call('missing-wal-log',['docker','logs',name],expected=None)
                logs=out+(run/'missing-wal-log.stderr').read_text()
                if is_ready:raise ValueError('incomplete_restore_became_ready')
                if 'recovery ended before configured recovery target was reached' not in logs:raise ValueError('missing_wal_cause_unconfirmed')
                stop(name)
                return dict(status='refused',healthy=False,missing_wal=missing,started_at_utc=at,duration_seconds=time.monotonic()-started,protected_serving_fenced=True)
            if not is_ready:raise ValueError('restore_not_ready')
            seed=json.loads((proof/'seed.json').read_text());seed['tables_sha256']=checkpoints[phase]['tables_sha256'];(proof/('expected-'+attempt+'.json')).write_text(json.dumps(seed,indent=2)+'\n')
            native('verify-'+attempt,'^TestNative(BackupVerify|ReleaseUserRecovery)$',phase,'checkpoint-'+phase+'.json','expected-'+attempt+'.json')
            verified_at=now();data_restore_seconds=time.monotonic()-started
            log,_=call('restore-log-'+attempt,['docker','logs',name]);stop(name)
            recovered_at=dt.datetime.fromisoformat(checkpoints[phase]['ack_observed_at_utc']);latest=dt.datetime.fromisoformat(checkpoints['C']['ack_observed_at_utc'])
            incident=dt.datetime.fromisoformat(report['incident_at_utc'])
            loss=(incident-recovered_at).total_seconds()
            return dict(status='data_verified_protected_serving_fenced',healthy=True,protected_serving_fenced=True,phase=phase,table_count=len(checkpoints[phase]['tables_sha256']),recovered_checkpoint=checkpoints[phase]['ack_observed_at_utc'],latest_acknowledged=checkpoints['C']['ack_observed_at_utc'],lost_acknowledged_phases=[p for p in ['A','B','C'] if p>phase],acknowledged_checkpoint_lag_seconds=(latest-recovered_at).total_seconds(),measured_rpo_seconds=loss,rpo_boundary='incident_to_latest_recovered_ack_observed_timestamp; individual ack request start/end brackets are retained',adopted_local_rpo_limit_seconds=rpo_limit,rpo_pass=0<=loss<=rpo_limit,started_at_utc=at,verified_at_utc=verified_at,data_restore_attempt_seconds=data_restore_seconds,incident_to_data_verified_seconds=(dt.datetime.fromisoformat(verified_at)-incident).total_seconds(),rto_boundary='attempt includes staging/unpack/pg_verifybackup/start/WALreplay/full55tableanddomainverification; incident window additionally includes earlier failures and objectdecryption; no complete environment/identity recovery claim',production_rto_accepted=False)
        # Verify the older fallback before injecting faults into another view.
        report['older_verified_option']=restore('A','verified')
        report['pitr_restore']=restore('B','pitr')
        if not report['pitr_restore']['rpo_pass']:raise ValueError('adopted_local_rpo_failed')
        corrupt=work/'corrupt-base';raw=bytearray((run/catalog['base.tar.gz']['file']).read_bytes());raw[len(raw)//2]^=1;corrupt.write_bytes(raw)
        _,code=open_object(catalog['base.tar.gz'],work/'must-not-publish','corrupt-object',cipher=corrupt)
        if code==0 or (work/'must-not-publish').exists():raise ValueError('corrupt_object_published')
        report['corrupt_object']=dict(status='refused',healthy=False,actual_sha256=sha(corrupt),expected_sha256=catalog['base.tar.gz']['sha256'])
        report['missing_wal']=restore('B','missing',missing=targets['B'][1])
        report['fallback']=restore('A','fallback')
        if not report['fallback']['rpo_pass']:raise ValueError('fallback_local_rpo_failed')
        if sum(p.stat().st_size for p in work.rglob('*') if p.is_file())>2<<30:raise ValueError('fixture_disk_budget')
        report['status']='passed'
    except BaseException as e:report['status']='failed';report['errors'].append(type(e).__name__);report['error_kind']='interrupted' if isinstance(e,KeyboardInterrupt) else 'fixture_or_assertion_failed'
    finally:
        for name in reversed(containers):
            p=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',name],capture_output=True,text=True)
            if p.returncode==0 and p.stdout.strip()==run.name:
                # Native logs contain no user payload; redact all fixture credentials.
                out=subprocess.run(['docker','logs',name],capture_output=True,text=True)
                text=out.stdout+out.stderr
                for password in passwords.values():text=text.replace(password,'[REDACTED]')
                (run/('cleanup-'+name+'.log')).write_text(text)
                result=subprocess.run(['docker','rm','--force',name],capture_output=True)
                if result.returncode:report['status']='failed';report['errors'].append('owned_container_cleanup')
        for kind,name,created in [('volume',volume,volume_created),('network',network,network_created)]:
            if created:
                p=subprocess.run(['docker',kind,'inspect','--format','{{index .Labels "'+label+'"}}',name],capture_output=True,text=True)
                if p.returncode!=0 or p.stdout.strip()!=run.name:report['status']='failed';report['errors'].append('resource_owner_refused');continue
                if subprocess.run(['docker',kind,'rm',name],capture_output=True).returncode:report['status']='failed';report['errors'].append('resource_cleanup_failed')
        after=subprocess.run(['docker','ps','--all','--quiet','--no-trunc'],capture_output=True,text=True);report['resources_after']=after.stdout.splitlines()
        if after.returncode or not set(report.get('resources_before',[]))<=set(report['resources_after']):report['status']='failed';report['errors'].append('preexisting_resource_changed')
        for name,digest in report['inputs_sha256'].items():
            if sha(ROOT/name)!=digest:report['status']='failed';report['errors'].append('input_drift')
        report['runtime_cleaned']=False
        if report['status']=='passed':shutil.rmtree(runtime);report['runtime_cleaned']=True
        report['finished_at_utc']=now();report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and p.name!='report.json'}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],evidence=str(run.relative_to(ROOT)),errors=report['errors'])));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

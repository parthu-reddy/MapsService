#!/usr/bin/env python3
"""Kill an owned synchronous PostgreSQL primary during actual Maps writes."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, secrets, shutil, subprocess, sys, time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/dev'),str(ROOT/'scripts/testing')]
from owned_process import run as owned_run, install_cancellation
from go_closure import project_inputs

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    run=a.output.resolve();run.relative_to(ROOT/'evidence');run.mkdir(parents=True,exist_ok=False)
    runtime=ROOT/'.tools/recovery-failover'/run.name;runtime.mkdir(parents=True,mode=0o700,exist_ok=False)
    private=runtime/'private';private.mkdir(mode=0o700);work=runtime/'work';work.mkdir(mode=0o777);work.chmod(0o777)
    proof=run/'native';proof.mkdir()
    project='maps-failover-'+secrets.token_hex(5);network=project+'-data';primary=project+'-primary';standby=project+'-standby';volume=project+'-primary-data';label='mapsservice.failover.run'
    containers=[];children=[];commands=[];created_network=created_volume=False
    passwords={n:secrets.token_hex(32) for n in ['operator','spatial','routing','martin','ingest']}
    def dsns(host):
        for name,password in passwords.items():
            user='maps_bootstrap' if name=='operator' else 'fixture_'+name
            p=private/(name+'_dsn');pending=p.with_suffix('.pending');pending.write_text('postgres://'+user+':'+password+'@'+host+':5432/maps?sslmode=disable\n');pending.chmod(0o400);pending.replace(p)
    dsns('database');(private/'password').write_text(passwords['operator']);(private/'password').chmod(0o444)
    env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly -p=1')
    go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go');image=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis']
    report=dict(status='running',errors=[],started_at_utc=now(),commands=commands,policy=dict(synchronous_commit='remote_apply',synchronous_standby_names='FIRST 1 (maps_owned_standby)',acknowledged_loss_limit=0,application_deadline_seconds=5,automatic_retries=0,original_rpo_limit_seconds=900),production_ready=False,scope='Owned local primary/streaming standby and actual Maps area keyed writes; fixed current fixture principals, not Java identity, deployed HA or whole-environment recovery.')
    def redacted(s):
        for password in passwords.values():s=s.replace(password,'[REDACTED]')
        return s
    def call(stage,argv,timeout=90,expected=0):
        start=time.monotonic();row=dict(operation='database_failover',stage=stage,run_id=run.name,argv=[redacted(str(x)) for x in argv],started_at_utc=now());commands.append(row)
        try:p=owned_run(list(map(str,argv)),cwd=ROOT,env=env,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as e:out,err,code=e.stdout or '',e.stderr or '',124
        if isinstance(out,bytes):out=out.decode(errors='replace')
        if isinstance(err,bytes):err=err.decode(errors='replace')
        (run/(stage+'.stdout')).write_text(redacted(out));(run/(stage+'.stderr')).write_text(redacted(err))
        row.update(exit_code=code,duration_seconds=time.monotonic()-start,error_kind='none' if code==expected else 'command_failed')
        if code!=expected:raise ValueError(stage+'_failed')
        return out.strip()
    def db(stage,sql,node=primary):return call(stage,['docker','exec',node,'psql','-X','-U','maps_bootstrap','-d','maps','-At','-v','ON_ERROR_STOP=1','-c',sql])
    def await_db(stage,sql,expected,node=primary,seconds=20):
        start=time.monotonic();last=''
        while time.monotonic()-start<seconds:
            last=db(stage+'-poll-'+str(len(commands)),sql,node)
            if last==expected:
                report.setdefault('observed_barriers',[]).append(dict(stage=stage,result=last,at_utc=now(),duration_seconds=time.monotonic()-start));return
            time.sleep(.05)
        raise ValueError(stage+'_barrier_not_observed')
    def ready(node):
        for i in range(150):
            p=subprocess.run(['docker','exec',node,'pg_isready','-h','127.0.0.1','-U','maps_bootstrap','-d','maps'],capture_output=True)
            if p.returncode==0:return
            time.sleep(.2)
        raise ValueError('owned_database_not_ready')
    def native_args(name,test,phase=''):
        node=project+'-'+name;containers.append(node)
        return ['docker','run','--rm','--name',node,'--label',label+'='+run.name,'--pull','never','--platform','linux/arm64','--network',network,'--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','96','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--env','MAPS_DATABASE_FIXTURE=owned-disposable','--env','MAPS_USER_ROLLBACK_EVIDENCE=/proof/seed.json','--env','MAPS_BACKUP_CHECKPOINT=/proof/checkpoint-A.json','--env','MAPS_BACKUP_PHASE=A','--env','MAPS_FAILOVER_OUTPUT=/proof','--env','MAPS_FAILOVER_PHASE='+phase,'--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(proof)+',dst=/proof','--mount','type=bind,src='+str(runtime/'recovery.test')+',dst=/recovery.test,readonly','--entrypoint','/recovery.test',image,'-test.v','-test.run',test,'-test.timeout','90s']
    def start_native(name,phase):
        argv=native_args(name,'^TestNativeFailoverWrite$',phase);out=(run/(name+'.stdout')).open('w');err=(run/(name+'.stderr')).open('w');at=time.monotonic()
        p=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=out,stderr=err,start_new_session=True);children.append((p,out,err));row=dict(operation='database_failover',stage=name,run_id=run.name,argv=argv,started_at_utc=now());commands.append(row)
        return p,row,at
    def finish_native(part):
        p,row,at=part
        try:code=p.wait(timeout=20)
        except subprocess.TimeoutExpired:raise ValueError('owned_writer_not_reaped')
        row.update(exit_code=code,duration_seconds=time.monotonic()-at,error_kind='none' if code==0 else 'native_assertion_failed')
        if code:raise ValueError(row['stage']+'_failed')
    install_cancellation()
    inputs=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/testing/go_closure.py',ROOT/'config/toolchain/stack-images.json',ROOT/'config/contracts/workloads.v1.json',ROOT/'go.mod',ROOT/'go.sum']+project_inputs(ROOT,go,env,['./internal/releases'],report)
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    for p in inputs:
        target=run/'sources'/(str(p.relative_to(ROOT))+'.snapshot');target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,target)
    try:
        if shutil.disk_usage(ROOT).free<4<<30:raise ValueError('insufficient_owned_scratch')
        report['resources_before']=call('inventory-before',['docker','ps','--all','--quiet','--no-trunc']).splitlines()
        if not call('docker-endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']).startswith('unix://'):raise ValueError('local_docker_required')
        cross={**env,'GOOS':'linux','GOARCH':'arm64','CGO_ENABLED':'0'};old=env;env=cross
        call('build-native',[go,'test','-tags','integration','-c','-o',runtime/'recovery.test','./internal/releases'],timeout=120);env=old
        report['binary_sha256']=sha(runtime/'recovery.test');report['postgres_image']=image
        call('network-create',['docker','network','create','--internal','--label',label+'='+run.name,network]);created_network=True
        call('volume-create',['docker','volume','create','--label',label+'='+run.name,volume]);created_volume=True
        def start_db(node,mount,alias,extra):
            containers.append(node)
            call('start-'+alias,['docker','run','--detach','--name',node,'--label',label+'='+run.name,'--pull','never','--platform','linux/arm64','--network',network,'--network-alias',alias,'--memory','768m','--memory-swap','768m','--cpus','1','--pids-limit','256','--env','PGDATA=/var/lib/postgresql/data','--env','POSTGRES_DB=maps','--env','POSTGRES_USER=maps_bootstrap','--env','POSTGRES_PASSWORD_FILE=/secrets/password','--mount','type=bind,src='+str(private/'password')+',dst=/secrets/password,readonly','--mount',mount,'--mount','type=bind,src='+str(work)+',dst=/work',image,'postgres','-c','max_connections=25','-c','shared_buffers=64MB','-c','log_parameter_max_length_on_error=0',*extra])
            ready(node)
        start_db(primary,'type=volume,src='+volume+',dst=/var/lib/postgresql','database',['-c','wal_level=replica','-c','max_wal_senders=4','-c','max_replication_slots=2'])
        report['postgres_version']=db('postgres-version','SELECT version()')
        call('seed',native_args('seed','^TestNativeBackupSeed$'),timeout=115)
        # pg_basebackup -R stores only this owned primary credential in private
        # scratch. Never copy its recovery configuration into retained evidence.
        call('standby-basebackup',['docker','exec','--env','PGPASSWORD='+passwords['operator'],primary,'pg_basebackup','-h','127.0.0.1','-U','maps_bootstrap','-D','/work/standby','-R','-X','stream','--checkpoint=fast','--no-password'],timeout=90)
        # application_name is a fixed non-secret policy identity, not an actor.
        call('standby-connection',['docker','exec',primary,'sh','-c',"printf '\nprimary_conninfo = '\\''host="+primary+" user=maps_bootstrap password="+passwords['operator']+" application_name=maps_owned_standby'\\''\n' >> /work/standby/postgresql.auto.conf"])
        start_db(standby,'type=bind,src='+str(work/'standby')+',dst=/var/lib/postgresql/data','standby',['-c','hot_standby=on'])
        standby_ip=call('standby-ip',['docker','inspect','--format','{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}',standby])
        import ipaddress
        if ipaddress.ip_address(standby_ip).version!=4:raise ValueError('owned_standby_ipv4_required')
        call('allow-owned-standby',['docker','exec',primary,'sh','-c',"printf '\\nhost replication maps_bootstrap "+standby_ip+"/32 scram-sha-256\\n' >> /var/lib/postgresql/data/pg_hba.conf"])
        db('reload-replication-auth','SELECT pg_reload_conf()')
        db('require-one-standby',"ALTER SYSTEM SET synchronous_standby_names='FIRST 1 (maps_owned_standby)'")
        db('reload-primary','SELECT pg_reload_conf()')
        await_db('synchronous-ready',"SELECT count(*) FROM pg_stat_replication WHERE application_name='maps_owned_standby' AND state='streaming' AND sync_state='sync'",'1')
        call('acknowledged-write',native_args('ack','^TestNativeFailoverWrite$','ack'),timeout=25)
        db('pause-standby','SELECT pg_wal_replay_pause()',standby)
        committed=start_native('write-committed','committed')
        await_db('commit-wait',"SELECT count(*) FROM pg_stat_activity WHERE application_name='maps-failover-committed' AND wait_event='SyncRep'",'1',seconds=4)
        # These hashes come from the original primary after local commit, before
        # its loss. They independently include every earlier acknowledged row.
        call('observe-committed',native_args('observe','^TestNativeFailoverObserve$'),timeout=10)
        actor_hash=hashlib.sha256(json.dumps(['urn:release-fixture','upgrade-author'],separators=(',',':')).encode()).hexdigest()
        operation_key=hashlib.sha256(b'area:create:v1\x00failover-key-uncommitted').hexdigest()
        lock_key=actor_hash+hashlib.sha256(operation_key.encode()).hexdigest()
        locker_out=(run/'lock.stdout').open('w');locker_err=(run/'lock.stderr').open('w')
        locker=subprocess.Popen(['docker','exec',primary,'psql','-X','-U','maps_bootstrap','-d','maps','-v','ON_ERROR_STOP=1','-c',"SET application_name='maps-failover-lock'; BEGIN; SELECT pg_advisory_xact_lock(hashtextextended('"+lock_key+"',51204)); SELECT pg_sleep(20);"],stdout=locker_out,stderr=locker_err,start_new_session=True);children.append((locker,locker_out,locker_err))
        await_db('lock-held',"SELECT count(*) FROM pg_stat_activity WHERE application_name='maps-failover-lock' AND wait_event='PgSleep'",'1',seconds=2)
        uncommitted=start_native('write-uncommitted','uncommitted')
        await_db('uncommitted-wait',"SELECT count(*) FROM pg_stat_activity WHERE application_name='maps-failover-uncommitted' AND wait_event_type='Lock'",'1',seconds=2)
        # Confirm the primary's committed WAL reached the standby before killing
        # it; remote_apply intentionally has not acknowledged the waiting write.
        flush=db('flush-lsn','SELECT pg_current_wal_flush_lsn()::text')
        await_db('standby-flushed',"SELECT (pg_last_wal_receive_lsn()>='"+flush+"'::pg_lsn)::int",'1',standby,seconds=2)
        incident=time.monotonic();report['incident_at_utc']=now();report['incident_flush_lsn']=flush
        call('kill-primary',['docker','kill','--signal','KILL',primary],timeout=10)
        finish_native(committed);finish_native(uncommitted)
        for phase in ['committed','uncommitted']:
            result=json.loads((proof/(phase+'.json')).read_text())
            if result['acknowledged'] or result['error_kind']!='database_unavailable':raise ValueError('primary_failure_not_observed')
        db('promote',"SELECT pg_promote(true,10)",standby)
        await_db('promoted',"SELECT pg_is_in_recovery()::int",'0',standby,seconds=12)
        # Old primary remains SIGKILLed and cannot serve a fallback connection.
        if call('old-primary-state',['docker','inspect','--format','{{.State.Running}}',primary])!='false':raise ValueError('old_primary_not_fenced')
        db('promoted-no-old-standby',"ALTER SYSTEM SET synchronous_standby_names=''",standby);db('reload-promoted','SELECT pg_reload_conf()',standby)
        dsns('standby')
        call('retry-and-verify',native_args('verify','^TestNativeFailoverRetryAndVerify$'),timeout=90)
        report['verified_at_utc']=now();report['incident_to_verified_seconds']=time.monotonic()-incident
        report['acknowledged_loss']=0;report['verification']=json.loads((proof/'verification.json').read_text())
        report['acknowledged_write']=json.loads((proof/'ack.json').read_text())
        if report['verification']['pre_failure_committed_tables']<50:raise ValueError('incomplete_state_oracle')
        report['status']='passed'
    except BaseException as e:
        report['status']='failed';report['errors'].append(type(e).__name__+':'+str(e));report['error_kind']='cancelled' if isinstance(e,KeyboardInterrupt) else 'fixture_or_assertion_failed'
    finally:
        for node in reversed(containers):
            check=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',node],capture_output=True,text=True)
            if check.returncode==0 and check.stdout.strip()==run.name:
                logs=subprocess.run(['docker','logs','--tail','60',node],capture_output=True,text=True)
                (run/(node+'.log')).write_text(redacted(logs.stdout+logs.stderr))
                clean=subprocess.run(['docker','rm','--force',node],capture_output=True,text=True)
                report.setdefault('cleanup',[]).append(dict(kind='container',name=node,exit_code=clean.returncode))
                if clean.returncode:report['errors'].append('owned_container_cleanup_failed')
        for p,out,err in children:
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=5)
            out.close();err.close()
        for kind,name,created in [('volume',volume,created_volume),('network',network,created_network)]:
            if created:
                check=subprocess.run(['docker',kind,'inspect','--format','{{index .Labels "'+label+'"}}',name],capture_output=True,text=True)
                if check.returncode==0 and check.stdout.strip()==run.name:
                    clean=subprocess.run(['docker',kind,'rm',name],capture_output=True,text=True);report.setdefault('cleanup',[]).append(dict(kind=kind,name=name,exit_code=clean.returncode))
                    if clean.returncode:report['errors'].append('owned_'+kind+'_cleanup_failed')
                else:report['errors'].append('owned_'+kind+'_label_unavailable')
        after=subprocess.run(['docker','ps','--all','--quiet','--no-trunc'],capture_output=True,text=True);report['resources_after']=after.stdout.splitlines()
        if 'resources_before' in report and (after.returncode or sorted(report['resources_before'])!=sorted(report['resources_after'])):report['errors'].append('resource_inventory_changed')
        if any(sha(ROOT/n)!=h for n,h in report['inputs_sha256'].items()):report['errors'].append('input_drift')
        if report['errors']:report['status']='failed'
        if report['status']=='passed':shutil.rmtree(runtime);report['successful_owned_runtime_removed']=True
        report['finished_at_utc']=now();report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and p.name!='report.json'}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],evidence=str(run.relative_to(ROOT)),errors=report['errors'])));return report['status']!='passed'

if __name__=='__main__':raise SystemExit(main())

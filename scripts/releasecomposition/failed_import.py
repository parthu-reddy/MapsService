#!/usr/bin/env python3
"""XC-T007: one immutable bad candidate under real public postal/MVT reads.

Only the explicitly owned disposable composition container may be changed.
Uses the existing Go inactive jobs command; no application/service replacement.
"""
from pathlib import Path
import argparse, concurrent.futures, datetime as dt, hashlib, io, json, os, re, subprocess, sys, threading, time, urllib.parse, urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/dev'),str(ROOT/'scripts/implementation'),str(ROOT/'tools')]
from owned_process import install_cancellation,run as owned_run
from fixture_diagnostics import stage_event
from source_intake import ingest
CANDIDATE='00000000-0000-4000-8000-000000007007'
OWNER='xc-import'
WORKSPACE='/scratch-full/jobs'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def prepare(root):
    root.mkdir(parents=True,exist_ok=False)
    # Same source for disk, SQL geometry failure, all retries and cancellation.
    # Leading valid rows exercise real native transaction rollback on the last row.
    features=[dict(type='Feature',properties=dict(values=list(range(120)),ordinal=i),geometry=dict(type='Point',coordinates=[77.59+i/100000,12.97])) for i in range(900)]
    features.append(dict(type='Feature',properties=dict(postal_code='123456',case='invalid-bowtie'),geometry=dict(type='Polygon',coordinates=[[[77.59,12.97],[77.60,12.98],[77.60,12.97],[77.59,12.98],[77.59,12.97]]])))
    body=json.dumps(dict(type='FeatureCollection',features=features),separators=(',',':')).encode()
    assert len(body)<1048576 and len(features)==901
    manifest,path=ingest(root,dict(source_id='xc-import-invalid-boundaries',synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(body))
    (root/'candidate-manifest.json').write_bytes(path.read_bytes())
    (root/'oracle.json').write_text(json.dumps(dict(source_sha256=hashlib.sha256(body).hexdigest(),manifest_sha256=sha(path),features=901,valid_leading=900,invalid_last='native self-intersecting bowtie Polygon',same_candidate=CANDIDATE,synthetic=True),indent=2)+'\n')


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--origin',required=True);ap.add_argument('--base',required=True);ap.add_argument('--container',required=True);ap.add_argument('--owner-run',required=True);a=ap.parse_args()
    assert re.fullmatch(r'maps-release-composition-[0-9a-f]{10}-search',a.container)
    origin=urllib.parse.urlsplit(a.origin);assert origin.scheme=='http' and origin.hostname=='127.0.0.1' and not origin.username and not origin.query and not origin.fragment
    assert a.base in ['/api/v1/release/','/maps-service/api/v1/release/']
    rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P15/failed-import-runs'/rid;out.mkdir(parents=True)
    report=dict(status='failed',run_id=rid,operation='failed_import_live_reads',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],inputs_sha256={},artifacts_sha256={},production_ready=False,scope='Complete local original XC-T007 using operator-admitted synthetic A, normal compiled public postal/MVT and the actual same-identity inactive Go candidate B. No source/India/Java/deployed acceptance.')
    install_cancellation();clock=time.monotonic();stage='ownership';reader_stop=threading.Event();reader=None;barrier=None;executor=concurrent.futures.ThreadPoolExecutor(max_workers=2);owned_checked=False;rows=[];row_lock=threading.Lock();windows={};pid_file='/tmp/xc-import-worker.pid'
    def observe(p):
        p=Path(p).resolve();n=str(p.relative_to(ROOT));report['inputs_sha256'][n]=sha(p);q=out/'sources'/(n+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
    def call(name,argv,timeout=15,required=True):
        tick=time.monotonic();stage_event(out,rid,name,'started',operation='failed_import_live_reads')
        r=owned_run([str(x) for x in argv],cwd=ROOT,timeout=timeout,grace=3)
        (out/(name+'.stdout')).write_text(r.stdout);(out/(name+'.stderr')).write_text(r.stderr)
        report['commands'].append(dict(name=name,argv=[str(x) for x in argv],exit_code=r.returncode,elapsed_seconds=time.monotonic()-tick))
        stage_event(out,rid,name,'completed',operation='failed_import_live_reads',elapsed_seconds=time.monotonic()-tick,exit_code=r.returncode,error_kind='none' if r.returncode==0 else 'owned_command_failed')
        if required and r.returncode:raise ValueError('owned_command_failed:'+name)
        return r.stdout,r.returncode
    def cmd(name,args,**kw):return call(name,['docker','exec','--user','nominatim',a.container,*args],**kw)
    def py(name,code,root=False,**kw):return call(name,['docker','exec','--user','root' if root else 'nominatim',a.container,'python3','-c',code],**kw)
    def sql(name,query):return cmd(name,['psql','--no-psqlrc','-d','maps','-At','-v','ON_ERROR_STOP=1','-c',query])[0].strip()
    def fetch(path):
        parsed=urllib.parse.urlsplit(path)
        assert not parsed.scheme and path.startswith('/') and not parsed.netloc
        tick=time.monotonic()
        with urllib.request.urlopen(a.origin+path,timeout=3) as r:
            raw=r.read((2<<20)+1);assert len(raw)<=2<<20
            return raw,dict(status=r.status,release=r.headers.get('X-Maps-Release'),contract=r.headers.get('X-Maps-Contract'),request_id=r.headers.get('X-Request-ID'),elapsed_ms=(time.monotonic()-tick)*1000,bytes=len(raw),body_sha256=hashlib.sha256(raw).hexdigest())
    def get(path):return json.loads(fetch(path)[0])
    def runjob(name,extra=(),want=None,async_worker=False):
        args=['/maps-jobs','run','--workspace',WORKSPACE,'--owner',OWNER,'--release',CANDIDATE,'--root','/import-fixtures','--manifest','candidate-manifest.json','--dsn-file','/tmp/xc-import-private/dsn','--local-insecure','--timeout','6s',*extra]
        if async_worker:
            code='import os; open('+repr(pid_file)+',"w").write(str(os.getpid())); os.execv("/maps-jobs",'+repr(args)+')'
            raw,status=py(name,code,timeout=10,required=False)
        else:raw,status=cmd(name,args,timeout=10,required=False)
        reply=json.loads(raw);problem=reply.get('issue',{}).get('code')
        if (want is None and (status or problem)) or (want is not None and (status!=1 or problem!=want)):raise ValueError('unexpected_candidate_outcome:'+name)
        if reply.get('production_admitted') or reply['state'].get('status')=='succeeded':raise ValueError('bad_candidate_claimed_success')
        report.setdefault('candidate_attempts',[]).append(dict(name=name,exit_code=status,reply=reply));return reply
    def mark(name):
        nonlocal stage
        stage=name;windows[name]=time.monotonic()-clock
        stage_event(out,rid,name,'started',operation='failed_import_live_reads')
    def wait_sql(name,query,expected='1'):
        for i in range(25):
            if sql(name+'-'+str(i),query)==expected:return
            time.sleep(.05)
        raise ValueError('bounded_sql_barrier_not_observed:'+name)
    try:
        for p in [Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/implementation/fixture_diagnostics.py',ROOT/'tools/source_intake.py']:observe(p)
        raw,_=call('inspect-owner',['docker','inspect',a.container]);info=json.loads(raw)[0]
        if info['Config']['Labels'].get('mapsservice.release.composition.run')!=a.owner_run or info['HostConfig']['Tmpfs'].get('/scratch-full')!='rw,size=16m':raise ValueError('owned_fixture_or_scratch_mismatch')
        owned_checked=True;report['owner_run']=a.owner_run;report['fixture_resources']=info['HostConfig']
        source=next(Path(m['Source']) for m in info['Mounts'] if m['Destination']=='/import-fixtures');source.resolve().relative_to(ROOT)
        for p in source.rglob('*'):
            if p.is_file():observe(p)
        oracle=json.loads((source/'oracle.json').read_text());manifest=json.loads((source/'candidate-manifest.json').read_text())
        assert manifest['sha256']==oracle['source_sha256'] and sha(source/'candidate-manifest.json')==oracle['manifest_sha256'];report['candidate_oracle']=oracle
        # Peer mapping is scoped to this owned disposable PostgreSQL only. No
        # password is generated, logged or added to the public application role.
        sql('worker-role',"CREATE ROLE maps_import_worker LOGIN INHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS; GRANT maps_ingest TO maps_import_worker")
        py('worker-peer-map',"from pathlib import Path\np=Path('/etc/postgresql/16/main/pg_hba.conf');p.write_text('local maps maps_import_worker peer map=xc_import\\n'+p.read_text())\np=Path('/etc/postgresql/16/main/pg_ident.conf');p.write_text(p.read_text()+'\\nxc_import nominatim maps_import_worker\\n')",root=True)
        assert sql('reload-owned-auth','SELECT pg_reload_conf()')=='t'
        py('private-worker-config',"from pathlib import Path\np=Path('/tmp/xc-import-private');p.mkdir(mode=0o700);q=p/'dsn';q.write_text('postgres://maps_import_worker@localhost/maps?host=%2Fvar%2Frun%2Fpostgresql&sslmode=disable\\n');q.chmod(0o600)")
        rights=sql('worker-denied-serving-writes',"SELECT has_table_privilege('maps_import_worker','spatial.postal_boundaries','UPDATE'),has_table_privilege('maps_import_worker','spatial.postal_relationships','UPDATE'),has_table_privilege('maps_import_worker','platform.release_active','UPDATE')")
        if rights!='f|f|f':raise ValueError('worker_serving_write_privilege')
        report['worker_serving_write_privileges']=rights
        pin=get(a.base+'v1/context');before=get('/_fixture/user-state');assert len(before)==55
        report.update(active_release=pin['release'],user_tables_before=before)
        services={}
        for k,v in pin['services'].items():
            u=urllib.parse.urlsplit(v);assert not u.scheme or (u.scheme,u.netloc)==(origin.scheme,origin.netloc);services[k]=u.path
        boot=get(services['tiles']+'map.json');tj=urllib.parse.urlsplit(boot['tilejson']);assert(tj.scheme,tj.netloc)==(origin.scheme,origin.netloc)
        template=urllib.parse.urlsplit(get(tj.path)['tiles'][0]);assert(template.scheme,template.netloc)==(origin.scheme,origin.netloc)
        mvt_manifest=ROOT/'evidence/P13/tile-adapter-runs/20261025T004609.421120Z/fixtures/snapshot/manifest.json';observe(mvt_manifest);tile=json.loads(mvt_manifest.read_text())['tiles'][0]
        tilepath=template.path.replace('{z}',str(tile['z'])).replace('{x}',str(tile['x'])).replace('{y}',str(tile['y']))
        paths={'postal_detail':services['postal']+'123456','postal_geometry':services['postal']+'123456/geometry','postal_adjacency':services['postal']+'123456/neighbors?include_corners=true&limit=128','mvt':tilepath};baseline={}
        for k,path in paths.items():
            raw,response=fetch(path);assert response['status']==200 and response['release']==pin['release'] and response['contract']=='1'
            if k=='mvt':assert response['body_sha256']==tile['sha256']
            else:
                d=json.loads(raw);assert b'123456' in raw and b'synthetic' in raw
                if k=='postal_detail':assert d['postal_code']=='123456' and d['state']=='AVAILABLE' and d['dataset_complete'] is True
                if k=='postal_adjacency':
                    assert [(x['postal_code'],x['relation']) for x in d['neighbors']]==[('234567','EDGE_NEIGHBOUR'),('456789','POINT_CONTACT')] and d['total_count']==d['returned_count']==2 and d['next_cursor'] is None
                    assert 2200<d['neighbors'][0]['shared_border_m']<2250 and d['neighbors'][1]['shared_border_m']==0
                if k=='postal_geometry':
                    assert d['geometry']['type']=='MultiPolygon';xy=d['geometry']['coordinates'][0][0];assert len(xy)==5 and xy[0]==xy[-1] and {tuple(p) for p in xy}=={(77.59,12.965),(77.61,12.965),(77.61,12.985),(77.59,12.985)}
            (out/('baseline-'+k+'.bin')).write_bytes(raw);baseline[k]=response['body_sha256']
        report['baseline_answers']={k:dict(path=v,sha256=baseline[k]) for k,v in paths.items()}
        def reads():
            keys=list(paths);index=0;tick=time.monotonic()
            with (out/'responses.jsonl').open('w') as stream:
                while not reader_stop.is_set():
                    k=keys[index%len(keys)];row=dict(operation='public_import_isolation_read',stage=stage,run_id=rid,sequence=index,kind=k,scheduled_ms=index*50,cookie_present=False,authorization_present=False)
                    try:
                        raw,meta=fetch(paths[k]);row.update(meta);row['correct']=meta['status']==200 and meta['release']==pin['release'] and meta['contract']=='1' and meta['body_sha256']==baseline[k]
                        row['error_kind']='none' if row['correct'] else 'canonical_response_changed'
                    except Exception:row.update(correct=False,error_kind='public_transport_unavailable')
                    with row_lock:rows.append(row)
                    stream.write(json.dumps(row)+'\n');stream.flush();index+=1
                    reader_stop.wait(max(0,tick+index*.05-time.monotonic()))
        mark('read_baseline');reader=threading.Thread(target=reads,daemon=True);reader.start();time.sleep(1)
        cmd('init-candidate',['/maps-jobs','init','--workspace',WORKSPACE,'--owner',OWNER])
        mark('acquired');runjob('candidate-acquire',('--steps','1'))
        mark('scratch_exhaustion')
        raw,_=py('fill-owned-scratch',"import os,json\ns=os.statvfs('/scratch-full');available=s.f_bavail*s.f_frsize;leave=80*1024;remaining=available-leave\nwith open('/scratch-full/owned-fill','wb') as f:\n while remaining:\n  n=min(65536,remaining);f.write(bytes(n));remaining-=n\n f.flush();os.fsync(f.fileno())\ns=os.statvfs('/scratch-full');print(json.dumps(dict(available_before=available,free_after_fill=s.f_bavail*s.f_frsize,leave=leave)))")
        report['scratch_fill']=json.loads(raw);disk=runjob('candidate-enospc',want='SCRATCH_FULL');assert disk['state']['status']=='failed' and disk['state']['checkpoint']=='acquired'
        py('remove-owned-filler',"import os;os.unlink('/scratch-full/owned-fill')")
        mark('invalid_geometry');bad=runjob('candidate-invalid-geometry',want='INVALID_GEOMETRY');assert bad['state']['status']=='failed' and bad['state']['checkpoint']=='parsed'
        mark('explicit_retry');runjob('candidate-invalid-retry',want='INVALID_GEOMETRY')
        mark('cancel_sql')
        # A bounded read-only transaction holds only the inactive ingest table.
        # Release its exact tagged backend after the actual worker is cancelled.
        barrier_query="BEGIN; LOCK ingest.objects IN ACCESS EXCLUSIVE MODE; SELECT pg_sleep(10); ROLLBACK"
        barrier=executor.submit(call,'candidate-sql-barrier',['docker','exec','--user','nominatim','--env','PGAPPNAME=xc-import-barrier',a.container,'psql','--no-psqlrc','-d','maps','-At','-v','ON_ERROR_STOP=1','-c',barrier_query],15,False)
        wait_sql('barrier-held',"SELECT count(*) FROM pg_stat_activity WHERE datname='maps' AND application_name='xc-import-barrier' AND wait_event='PgSleep'")
        worker=executor.submit(runjob,'candidate-cancel',(), 'CANCELLED',True)
        wait_sql('worker-blocked',"SELECT count(*) FROM pg_stat_activity WHERE datname='maps' AND usename='maps_import_worker' AND application_name='maps-jobs' AND wait_event_type='Lock'")
        time.sleep(.3)  # Observe both public postal and MVT while the actual worker remains SQL-blocked.
        cancel_clock=time.monotonic()
        py('signal-exact-candidate',"import os,signal\npid=int(open("+repr(pid_file)+").read());argv=open('/proc/'+str(pid)+'/cmdline','rb').read().split(bytes([0]));assert argv[0]==b'/maps-jobs' and "+repr(CANDIDATE.encode())+" in argv;os.kill(pid,signal.SIGTERM)")
        cancelled=worker.result(timeout=4);assert cancelled['state']['status']=='cancelled' and time.monotonic()-cancel_clock<3
        report['cancel_elapsed_seconds']=time.monotonic()-cancel_clock
        assert sql('release-exact-barrier',"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname='maps' AND application_name='xc-import-barrier' AND wait_event='PgSleep'")=='t';barrier.result(timeout=3);barrier=None
        mark('bounded_retries')
        for n in range(6,9):last=runjob('candidate-retry-'+str(n),want='INVALID_GEOMETRY')
        quota=runjob('candidate-retry-quota',want='RETRY_QUOTA');assert quota['state']['attempts']==8 and quota['state']==last['state']
        mark('recovery');time.sleep(1)
        after=get('/_fixture/user-state');assert before==after and get(a.base+'v1/context')['release']==pin['release']
        assert sql('candidate-zero-staged-rows',"SELECT (SELECT count(*) FROM ingest.objects WHERE release_id='"+CANDIDATE+"')::text||'|'||(SELECT count(*) FROM ingest.features WHERE release_id='"+CANDIDATE+"')::text")=='0|0'
        assert sql('no-orphan-worker-sql',"SELECT count(*) FROM pg_stat_activity WHERE datname='maps' AND usename='maps_import_worker' AND application_name='maps-jobs'")=='0'
        report.update(user_tables_after=after,active_release_unchanged=True,candidate_rows=0,no_orphan_worker_sql=True)
        raw,_=py('retain-candidate-events',"from pathlib import Path\nimport json,hashlib\np=Path("+repr(WORKSPACE+'/candidates/'+CANDIDATE)+");print(json.dumps(dict(events=[json.loads(q.read_text()) for q in sorted(p.glob('event-*.json'))],files={q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in p.iterdir() if q.is_file()})))")
        events=json.loads(raw);report['candidate_history']=events;assert events['events'] and all(x['status']!='succeeded' for x in events['events']);assert all(x['source_sha256']==oracle['source_sha256'] and x['manifest_sha256']==oracle['manifest_sha256'] for x in events['events']);assert {x['job_id'] for x in events['events']}=={disk['state']['job_id']};assert any(x.get('reason')=='SCRATCH_FULL' for x in events['events']) and any(x.get('reason')=='INVALID_GEOMETRY' for x in events['events']) and any(x.get('reason')=='CANCELLED' for x in events['events'])
        reader_stop.set();reader.join(timeout=4);assert not reader.is_alive() and len(rows)>=40 and all(x['correct'] for x in rows)
        for st in ['scratch_exhaustion','invalid_geometry','explicit_retry','cancel_sql','bounded_retries','recovery']:
            if not any(x['stage']==st and x['correct'] for x in rows):raise ValueError('no_live_read_during_stage:'+st)
        report.update(response_count=len(rows),read_kinds={k:sum(x['kind']==k for x in rows) for k in paths},stage_counts={st:sum(x['stage']==st for x in rows) for st in windows},fresh_success_emitted=False,status='passed')
    except Exception as e:
        report['errors'].append(str(e) if isinstance(e,(AssertionError,ValueError)) else type(e).__name__)
        stage_event(out,rid,stage,'completed',operation='failed_import_live_reads',elapsed_seconds=time.monotonic()-clock,error_kind='original_import_isolation_unverified')
    finally:
        reader_stop.set()
        if reader:reader.join(timeout=4)
        if owned_checked:
            try:py('final-owned-filler-cleanup',"from pathlib import Path\np=Path('/scratch-full/owned-fill')\nif p.is_file(): p.unlink()",required=False)
            except Exception:report['errors'].append('owned_filler_cleanup_unavailable')
            try:
                # Docker's archive API omits this tmpfs on the current engine.
                # Read exact regular-file bytes inside the owned mount instead.
                raw,_=py('retain-owned-candidate-state',"from pathlib import Path\nimport json,base64\np=Path("+repr(WORKSPACE+'/candidates/'+CANDIDATE)+");files={}\nfor q in p.iterdir():\n assert q.is_file() and not q.is_symlink();files[q.name]=base64.b64encode(q.read_bytes()).decode()\nprint(json.dumps(files))")
                import base64
                native=out/'native';native.mkdir()
                for name,encoded in json.loads(raw).items():
                    if not re.fullmatch(r'(event-[0-9]{3}\.json|parsed\.json|job\.lock)',name):raise ValueError('unexpected_owned_candidate_file')
                    (native/name).write_bytes(base64.b64decode(encoded,validate=True))
            except Exception:report['errors'].append('owned_candidate_export_unavailable')
        executor.shutdown(wait=True,cancel_futures=True)
        if report['errors']:report['status']='failed'
        for n,h in report['inputs_sha256'].items():
            if sha(ROOT/n)!=h:report['errors'].append('input_drift:'+n);report['status']='failed'
        report.update(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),elapsed_seconds=time.monotonic()-clock)
        report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(dict(status=report['status'],report=str((out/'report.json').relative_to(ROOT)),errors=report['errors'])),flush=True)
    return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

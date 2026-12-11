#!/usr/bin/env python3
"""P13-T011: connected native candidate exhaustion during live public reads.

The declared five-rps tier is an owned local engineering workload. It provides
no India-sized, authenticated mixed-workload or production capacity rating.
"""
from pathlib import Path
import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import math
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/dev'), str(ROOT/'scripts/implementation'), str(ROOT/'scripts/testing')]
from owned_process import install_cancellation, run
from fixture_diagnostics import stage_event
from go_closure import project_inputs
from generator_io import LinuxGeneratorIO

PREREQUISITE = ROOT/'evidence/P04/engine-regional-runs/20261025T175349.390507Z/report.json'
RELEASE = '00000000-0000-4000-8000-000000000461'
POLICY = dict(rps=5, cycle=['route', 'map', 'map', 'map', 'map'], baseline_seconds=20,
              minimum_loaded_seconds=20, recovery_seconds=20, max_loaded_seconds=115,
              in_flight=8, request_timeout_seconds=2, max_dispatch_lag_ms=250,
              latency_p95_limit_ms=2000, interference_limit_ms=1000,
              builder_memory_bytes=768<<20, builder_cpus=1, builder_pids=128,
              builder_scratch_bytes=256<<20, exhausted_scratch_bytes=16<<20,
              attempts=1, automatic_retries=0)


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def percentile(values, quantile=.95):
    return sorted(values)[math.ceil(quantile*len(values))-1]


def main():
    install_cancellation()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--origin', required=True)
    parser.add_argument('--base', required=True)
    parser.add_argument('--serving-container', help='owned application/database container for measured cgroup and quota evidence')
    parser.add_argument('--rated-policy', type=Path, help='distinct prescribed public-load acceptance; no global production capacity claim')
    args = parser.parse_args()
    rated = args.rated_policy is not None
    nominal = None
    if rated:
        args.rated_policy = args.rated_policy.resolve()
        args.rated_policy.relative_to(ROOT/'evidence')
        nominal = json.loads(args.rated_policy.read_text())
        adopted = json.loads((ROOT/'config/operator/production-workload.v1.json').read_text())
        if (nominal['logical_tile_rps'] != adopted['workload']['logical_tile_rps'] or
            nominal['route_rps'] != adopted['workload']['dynamic_operation_rps']['routes'] or
            nominal['baseline_seconds'] != 1800 or nominal['max_p95_increase_fraction'] != .20 or
            nominal['absolute_p95_ms'] != {'map':25,'route':300} or nominal['absolute_p99_ms'] != {'map':75,'route':800} or
            nominal['loaded_minimum_seconds'] != 60 or nominal['recovery_seconds'] != 60 or
            nominal['maximum_in_flight'] != 512 or nominal['logical_actors'] != 25 or
            nominal['logical_tile_rps'] % nominal['route_rps'] or nominal['request_timeout_seconds'] != 2):
            raise ValueError('nominal_public_policy_mismatch')
        if nominal.get('cpu_placement')!={'serving':'0,1,2,3','graph_and_tiles':'4','candidate':'5','generator':'6'} or nominal.get('minimum_fixture_host_cpus')!=7:raise ValueError('nominal_cpu_placement_mismatch')
        POLICY.update(rps=nominal['logical_tile_rps']+nominal['route_rps'],
                      cycle=['route']+['map']*(nominal['logical_tile_rps']//nominal['route_rps']),
                      baseline_seconds=nominal['baseline_seconds'], minimum_loaded_seconds=60,
                      recovery_seconds=60, in_flight=nominal['maximum_in_flight'])
    origin = urllib.parse.urlsplit(args.origin)
    if origin.scheme != 'http' or origin.hostname != '127.0.0.1' or origin.path or not args.base.startswith('/') or not args.base.endswith('/'):
        raise ValueError('owned_origin_required')
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT/'evidence/P13/build-isolation-runs'/stamp
    runtime = ROOT/'.tools/P13/build-isolation'/stamp
    out.mkdir(parents=True); runtime.mkdir(parents=True)
    jobs = runtime/'jobs'; jobs.mkdir()
    proof = out/'native'; proof.mkdir()
    label = 'mapsservice.build-isolation.run'
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOMAXPROCS='2', GOFLAGS='-mod=readonly -p=2',
               GOPATH=str(ROOT/'.tools/go-path'), GOCACHE=str(ROOT/'.tools/go-cache'))
    report = dict(status='failed', run_id=stamp, started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  errors=[], commands=[], inputs_sha256={}, observations=[], policy=POLICY,
                  production_ready=False, capacity_scope='prescribed_adopted_public_load_isolation_only' if rated else 'local_public_engineering_tier_only', nominal_policy=nominal)
    owned = []
    generator_io = None
    live = None
    log = None
    response_lock = threading.Lock()

    def observe(path):
        path = path.resolve(); name = str(path.relative_to(ROOT)); digest = sha(path)
        report['inputs_sha256'][name] = digest
        dest = out/'sources'/(name+'.snapshot'); dest.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(path, dest)

    def call(stage, argv, timeout=90, expected=0, custom=None, required=True):
        clock = time.monotonic()
        stage_event(out, stamp, stage, 'started', operation='build_serving_isolation')
        result = run(list(map(str, argv)), cwd=ROOT, env=custom or env, timeout=timeout, grace=3)
        (out/(stage+'.stdout')).write_text(result.stdout); (out/(stage+'.stderr')).write_text(result.stderr)
        report['commands'].append(dict(stage=stage, argv=list(map(str,argv)), exit_code=result.returncode, elapsed_seconds=time.monotonic()-clock))
        stage_event(out, stamp, stage, 'completed', operation='build_serving_isolation', elapsed_seconds=time.monotonic()-clock,
                    exit_code=result.returncode, error_kind='none' if result.returncode==expected else 'command_failed')
        if required and result.returncode != expected:
            raise ValueError('owned_command_failed:'+stage)
        return result.stdout if required else (result.stdout, result.returncode)

    def fetch(path, body=None, headers=None):
        request = urllib.request.Request(args.origin+path, data=body, headers=headers or {})
        clock = time.monotonic()
        try:
            response = urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=2)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw = response.read((2<<20)+1)
            if len(raw)>2<<20: raise ValueError('serving_response_limit')
            return raw, dict(status=response.status, release=response.headers.get('X-Maps-Release'),
                             request_id=response.headers.get('X-Request-ID'), elapsed_ms=(time.monotonic()-clock)*1000, body_sha256=hashlib.sha256(raw).hexdigest())

    def get(path):
        raw, _ = fetch(path)
        return json.loads(raw)

    def normalize(raw):
        data = json.loads(raw)
        data.pop('save_selection', None)
        for route in data.get('routes', []): route.pop('computed_at_utc', None)
        return data

    def sample(stage, kind, offered, sequence):
        started = time.monotonic()
        row = dict(operation='build_serving_read', stage=stage, run_id=stamp, kind=kind, offered=offered, dispatched=started, dispatch_lag_ms=(started-offered)*1000)
        if rated: row['logical_actor'] = sequence % nominal['logical_actors']
        try:
            path = paths[kind]
            want = expected[kind]
            if rated and kind == 'map':
                tile = tile_corpus[sequence % len(tile_corpus)]
                path, want = tile['path'], tile['body']
                row['tile_xyz'] = tile['xyz']
            raw, result = fetch(path, route_body if kind=='route' else None,
                                {'Content-Type':'application/json'} if kind=='route' else {} if rated else {'Range':'bytes=0-16383'})
            row.update(result)
            if result['status'] != (200 if kind=='route' or rated else 206) or result['release'] != pin['release']:
                raise ValueError('active_response_status_or_release_changed')
            if (normalize(raw) if kind=='route' else raw) != want:
                raise ValueError('active_canonical_answer_changed')
            row['correct'] = True
        except Exception as error:
            row.update(correct=False, error_kind=str(error) if isinstance(error,ValueError) else type(error).__name__)
        row['completed'] = time.monotonic()
        row['elapsed_seconds'] = row['completed']-started
        row['offered_elapsed_ms'] = (row['completed']-offered)*1000
        row.setdefault('error_kind','none')
        # Persist each response before later stage/budget assertions can fail.
        with response_lock:
            with (out/'responses.jsonl').open('a') as stream:
                stream.write(json.dumps(row,sort_keys=True)+'\n')
        return row

    def serving_resource_snapshot(stage):
        if not rated: return
        name=args.serving_container
        if not name or not name.startswith('maps-release-composition-') or not name.endswith('-search'):
            raise ValueError('owned_serving_resource_required')
        info=json.loads(call(stage+'-serving-inspect',['docker','inspect',name]))[0]
        if info['Config']['Labels'].get('mapsservice.release.composition.run') is None or info['HostConfig']['NanoCpus']!=4_000_000_000 or info['HostConfig']['CpusetCpus']!='0,1,2,3':
            raise ValueError('serving_isolation_budget_mismatch')
        report['serving_container_id']=info['Id']
        raw=call(stage+'-serving-cgroup',['docker','exec',name,'/bin/sh','-c','cat /sys/fs/cgroup/cpu.stat; cat /sys/fs/cgroup/memory.current; cat /sys/fs/cgroup/memory.peak'])
        call(stage+'-serving-settings',['docker','exec','--user','nominatim',name,'psql','-d','maps','-At','-c',"SELECT name,setting,coalesce(unit,'') FROM pg_settings WHERE name IN ('wal_buffers','shared_buffers','fsync','full_page_writes','synchronous_commit','track_io_timing','track_wal_io_timing') ORDER BY name"])
        call(stage+'-serving-waits',['docker','exec','--user','nominatim',name,'psql','-d','maps','-At','-c',"SELECT backend_type,state,wait_event_type,wait_event,count(*) FROM pg_stat_activity WHERE datname='maps' GROUP BY 1,2,3,4 ORDER BY 1,2,3,4"])
        call(stage+'-serving-wal',['docker','exec','--user','nominatim',name,'psql','-d','maps','-At','-c',"SELECT wal_records,wal_fpi,wal_bytes,wal_buffers_full,wal_write,wal_sync,wal_write_time,wal_sync_time FROM pg_stat_wal"])
        call(stage+'-serving-writer',['docker','exec','--user','nominatim',name,'psql','-d','maps','-At','-c',"SELECT checkpoints_timed,checkpoints_req,checkpoint_write_time,checkpoint_sync_time,buffers_checkpoint,buffers_clean,buffers_backend,buffers_backend_fsync FROM pg_stat_bgwriter"])
        call(stage+'-serving-slru',['docker','exec','--user','nominatim',name,'psql','-d','maps','-At','-c',"SELECT name,blks_hit,blks_read,blks_written,flushes FROM pg_stat_slru ORDER BY name"])
        observer=get('/_fixture/traffic-observer');report.setdefault('fixture_traffic_observer',[]).append(dict(stage=stage,observations=observer))
        report.setdefault('serving_resources',[]).append(dict(stage=stage,host_config=info['HostConfig'],cgroup_observation=raw))

    def window(stage, seconds, candidate=None):
        if rated:
            config=dict(origin='http://127.0.0.1:8781',stage=stage,runId=stamp,seconds=seconds,rps=205,actors=25,maxInFlight=512,timeoutMs=2000,maxLagMs=250,stopOnFailure=True,cycle=POLICY['cycle'],tiles=report['logical_tile_corpus'],routePath=paths['route'],routeBody=json.loads(route_body),expectedRoute=expected['route'],release=pin['release'])
            config_file=out/(stage+'-load-config.json');config_file.write_text(json.dumps(config)+'\n')
            generator,generator_argv=generator_io.command(stage,config_file,args.serving_container)
            owned.append(generator)
            generator_io.start_monitor(generator)

            # Keep only bounded pending requests and numeric latency samples in
            # memory; raw rows stream to retained evidence instead of accumulating
            # hundreds of thousands of Python objects under the generator's GIL.
            # One separate owned admin observer captures only counts and fixed
            # wait-event names. No SQL text, arguments or private row data.
            observer_name='maps_isolation_observer_'+stamp.replace('.','_')+'_'+stage
            observer_sql="""DO $observe$ DECLARE sample json; BEGIN FOR tick IN 1..ITERATIONS LOOP
PERFORM pg_stat_clear_snapshot();
SELECT json_build_object('tick',tick,'utc',clock_timestamp(),'cpu_stat',pg_read_file('/sys/fs/cgroup/cpu.stat'),'cpu_pressure',pg_read_file('/sys/fs/cgroup/cpu.pressure'),'memory_current',pg_read_file('/sys/fs/cgroup/memory.current'),'waits',coalesce(json_agg(row_to_json(w)),'[]'::json)) INTO sample FROM (SELECT backend_type,state,wait_event_type,wait_event,count(*) AS count FROM pg_stat_activity WHERE datname='maps' AND pid<>pg_backend_pid() GROUP BY 1,2,3,4 ORDER BY 1,2,3,4) w;
RAISE NOTICE '%',sample;
PERFORM pg_sleep(0.1);
END LOOP; END $observe$;""".replace('ITERATIONS',str((seconds+10)*10))
            observer_stdout=(out/(stage+'-database-observer.stdout')).open('w')
            observer_stderr=(out/(stage+'-database-observer.stderr')).open('w')
            observer=subprocess.Popen(['docker','exec','--user','nominatim','--env','PGAPPNAME='+observer_name,args.serving_container,'psql','-X','-v','ON_ERROR_STOP=1','-d','maps','-c',observer_sql],cwd=ROOT,env=env,stdout=observer_stdout,stderr=observer_stderr,start_new_session=True)
            try:
                _,load_code=call(stage+'-load',generator_argv,timeout=seconds+15,required=False)
            finally:
                generator_io.stop_monitor()
                # Cancel only this exact unique observer transaction. No serving
                # backend is cancelled, and its own loop is independently bounded.
                call(stage+'-stop-database-observer',['docker','exec','--user','nominatim',args.serving_container,'psql','-X','-At','-v','ON_ERROR_STOP=1','-d','maps','-c',"SELECT pg_cancel_backend(pid) FROM pg_stat_activity WHERE application_name='"+observer_name+"' AND datname='maps' AND usename='nominatim'"])
                try:observer.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    observer.terminate()
                    try:observer.wait(timeout=3)
                    except subprocess.TimeoutExpired:observer.kill();observer.wait(timeout=3)
                observer_stdout.close();observer_stderr.close()
            observer_rows=[line.removeprefix('NOTICE:  ') for line in (out/(stage+'-database-observer.stderr')).read_text().splitlines() if line.startswith('NOTICE:  {')]
            if not observer_rows:raise ValueError('live_database_wait_observation_missing')
            report.setdefault('database_observer',[]).append(dict(stage=stage,samples=len(observer_rows),interval_seconds=.1,exit_code=observer.returncode,scope='Own bounded monitoring transaction cancelled after workload; no public session affected.'))
            generator_info=json.loads(call(stage+'-generator-inspect',['docker','inspect',generator]))[0]
            generator_cfg=generator_info['HostConfig']
            if generator_cfg['NanoCpus']!=1_000_000_000 or generator_cfg['CpusetCpus']!='6' or generator_cfg['Memory']!=256<<20 or generator_cfg['MemorySwap']!=256<<20 or generator_cfg['PidsLimit']!=64 or generator_info['Config']['Labels'].get(label)!=stamp or generator_cfg['NetworkMode'] not in ['container:'+args.serving_container,'container:'+report['serving_container_id']]:raise ValueError('linux_generator_resource_or_ownership_mismatch')
            report.setdefault('load_generator_resources',[]).append(dict(stage=stage,host_config=generator_cfg,image=generator_info['Image'],state=generator_info['State']))
            generator_io.export(stage)
            call(stage+'-generator-cleanup',['docker','rm',generator]);owned.remove(generator)
            measured=json.loads((out/(stage+'-load-result.json')).read_text());report['observations'].append(measured)
            (out/(stage+'.json')).write_text(json.dumps(measured,indent=2)+'\n')
            if load_code:
                serving_resource_snapshot('failed-'+stage)
            if load_code or measured['status']!='passed' or measured['completed']!=seconds*205 or measured['unsent'] or measured['failed']:raise ValueError('offered_workload_failed:'+stage)
            if candidate is not None and candidate.poll() is None:raise ValueError('candidate_not_complete_within_loaded_window')
            if any(measured['p95_ms'][k]>nominal['absolute_p95_ms'][k] or measured['p99_ms'][k]>nominal['absolute_p99_ms'][k] for k in paths):raise ValueError('adopted_absolute_latency_budget_failed:'+stage)
            return measured
        clock = time.monotonic(); pending = {}; rows = []; offered = 0; max_pending = 0; last_progress = clock
        with concurrent.futures.ThreadPoolExecutor(max_workers=POLICY['in_flight']) as executor:
            while True:
                elapsed = time.monotonic()-clock
                if elapsed>=seconds and (candidate is None or candidate.poll() is not None):
                    if rated and offered < math.ceil(seconds*POLICY['rps']): raise ValueError('offered_workload_incomplete')
                    break
                if elapsed >= (seconds+15 if rated and candidate is None else POLICY['max_loaded_seconds']): raise ValueError('candidate_deadline')
                if rated and time.monotonic()-last_progress >= 30:
                    (out/'progress.json').write_text(json.dumps(dict(operation='build_serving_isolation',stage=stage,run_id=stamp,elapsed_seconds=elapsed,offered=offered,completed=len(rows),pending=len(pending),error_kind='none'))+'\n')
                    last_progress=time.monotonic()
                for future in list(pending):
                    if future.done(): rows.append(future.result()); del pending[future]
                due = clock+offered/POLICY['rps']
                if time.monotonic()>=due:
                    if len(pending)>=POLICY['in_flight']:
                        serving_resource_snapshot('saturated-'+stage)
                        raise ValueError('serving_inflight_limit')
                    kind = POLICY['cycle'][offered%len(POLICY['cycle'])]
                    pending[executor.submit(sample, stage, kind, due, offered)] = kind; offered += 1; max_pending=max(max_pending,len(pending))
                else: time.sleep(min(.01, due-time.monotonic()))
            rows.extend(f.result() for f in pending)
        rows.sort(key=lambda r:r['offered'])
        result = dict(stage=stage, elapsed_seconds=time.monotonic()-clock, offered=offered, completed=len(rows),
                      unsent=0, max_in_flight=max_pending, rows=rows,
                      p95_ms={kind:percentile([r['offered_elapsed_ms'] if rated else r['elapsed_ms'] for r in rows if r['kind']==kind and r.get('correct')]) if any(r['kind']==kind and r.get('correct') for r in rows) else None for kind in paths})
        if rated:
            result['p99_ms']={kind:percentile([r['offered_elapsed_ms'] for r in rows if r['kind']==kind],.99) for kind in paths}
            result['logical_tiles']=sum(r['kind']=='map' for r in rows)
            result['native_routes']=sum(r['kind']=='route' for r in rows)
            result['raw_rows_file']='responses.jsonl'
            result.pop('rows')
        report['observations'].append(result)
        (out/(stage+'.json')).write_text(json.dumps(result,indent=2)+'\n')
        if len(rows)!=offered or any(not r.get('correct') or r['dispatch_lag_ms']>POLICY['max_dispatch_lag_ms'] for r in rows):
            raise ValueError('serving_correctness_or_dispatch_failed:'+stage)
        if rated:
            if any(result['p95_ms'][k]>nominal['absolute_p95_ms'][k] or result['p99_ms'][k]>nominal['absolute_p99_ms'][k] for k in paths): raise ValueError('adopted_absolute_latency_budget_failed:'+stage)
        elif any(p>POLICY['latency_p95_limit_ms'] for p in result['p95_ms'].values()): raise ValueError('serving_latency_budget_failed:'+stage)
        return result

    def worker(stage, exhausted=False):
        name='maps-build-isolation-'+secrets.token_hex(5); owned.append(name)
        argv=['docker','run','--name',name,'--label',label+'='+stamp,'--platform','linux/arm64','--pull','never','--network','none',
              '--read-only','--memory','768m','--memory-swap','768m','--cpus','1','--pids-limit','128','--cap-drop','ALL',
              '--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=8m']
        if rated:argv[2:2]=['--cpuset-cpus','5']
        for source,target in [(runtime/'maps-engine-build','/maps-engine-build'),(prepared,'/prepared'),(out/'policy.json','/policy.json')]:
            argv+=['--mount','type=bind,src='+str(source)+',dst='+target+',readonly']
        argv+=['--mount','type=bind,src='+str(proof)+',dst=/proof']
        if exhausted: argv+=['--tmpfs','/jobs:rw,size=16m']
        else: argv+=['--mount','type=bind,src='+str(jobs)+',dst=/jobs']
        command='''/maps-engine-build --prepared /prepared --output-root /jobs --release RELEASE --policy /policy.json > /proof/STAGE-first.json 2> /proof/STAGE-first.log
first=$?
df -B1 /jobs > /proof/STAGE-disk.txt
cat /sys/fs/cgroup/memory.peak > /proof/STAGE-memory.txt
cat /sys/fs/cgroup/cpu.stat > /proof/STAGE-cpu.txt
cat /sys/fs/cgroup/memory.events > /proof/STAGE-memory-events.txt
'''.replace('RELEASE',RELEASE).replace('STAGE',stage)
        if exhausted:
            command+='''tar -czf /proof/exhausted-attempt.tgz -C /jobs .
/maps-engine-build --prepared /prepared --output-root /jobs --release RELEASE --policy /policy.json --resume > /proof/exhausted-retry.json 2> /proof/exhausted-retry.log
retry=$?
printf '%s %s\\n' "$first" "$retry" > /proof/exhausted-exits.txt
exit "$first"
'''.replace('RELEASE',RELEASE)
        else: command+='exit "$first"\n'
        return name, argv+['--entrypoint','/bin/sh',image,'-c',command]

    try:
        if rated:
            observe(ROOT/'scripts/releasecomposition/generator_io.py')
            pinned_node=ROOT/'.tools/node-linux-v24.16.0/node'
            node_hash=sha(pinned_node)
            if nominal.get('load_generator',{}).get('binary_sha256')!=node_hash or node_hash!='3a988781edde7f1c76751f771cf402e0866fb4a81fbcd0852a2ce2f5bd2ccd37':raise ValueError('linux_generator_binary_pin_mismatch')
            report['inputs_sha256'][str(pinned_node.relative_to(ROOT))]=node_hash
            observe(ROOT/'evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/linux-generator-toolchain/receipt.json')
            report['load_generator']=nominal['load_generator']
            observe(args.rated_policy); observe(ROOT/'config/operator/production-workload.v1.json'); observe(ROOT/'config/contracts/workloads.v1.json'); observe(ROOT/'scripts/performance/mixed-public-load.mjs'); observe(ROOT/'scripts/performance/open-arrival.mjs')
        if int(call('memory',['docker','info','--format','{{.MemTotal}}']))<7<<30: raise ValueError('docker_memory_gate')
        before=set(call('before',['docker','ps','--all','--quiet','--no-trunc']).splitlines())
        if rated:
            generator_io=LinuxGeneratorIO(ROOT,out,label,stamp,env,call)
            generator_io.prepare()
        previous=json.loads(PREREQUISITE.read_text())
        if previous['status']!='passed' or previous['errors']: raise ValueError('prepared_prerequisite_failed')
        prepared=PREREQUISITE.parent/'prepared'
        for name,digest in previous['prepared_sha256'].items():
            source=prepared/Path(name).relative_to(RELEASE)
            if sha(source)!=digest: raise ValueError('prepared_prerequisite_changed')
            observe(source)
        observe(PREREQUISITE)
        policy=json.loads((PREREQUISITE.parent/'fixture/policy.json').read_text()); image=policy['engine_image']
        policy.update(attempts=POLICY['attempts'],timeout_seconds=100)
        (out/'policy.json').write_text(json.dumps(policy,sort_keys=True)+'\n')
        report['candidate_oracle']=json.loads((PREREQUISITE.parent/'fixture/oracle.json').read_text())
        observe(PREREQUISITE.parent/'fixture/oracle.json'); observe(PREREQUISITE.parent/'fixture/policy.json')
        go=ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
        for path in [Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/implementation/fixture_diagnostics.py',go,ROOT/'go.mod',ROOT/'go.sum',*project_inputs(ROOT,go,env,['./cmd/maps-engine-build'],report)]: observe(path)
        call('build',[go,'build','-trimpath','-buildvcs=false','-o',runtime/'maps-engine-build','./cmd/maps-engine-build'],custom=dict(env,GOOS='linux',GOARCH='arm64',CGO_ENABLED='0'))
        report['binary_sha256']=sha(runtime/'maps-engine-build')
        pin=get(args.base+'v1/context'); user_before=get('/_fixture/user-state')
        for kind,url in pin['services'].items():
            parsed=urllib.parse.urlsplit(url)
            if parsed.scheme and (parsed.scheme,parsed.netloc)!=(origin.scheme,origin.netloc): raise ValueError('service_origin_mismatch')
            pin['services'][kind]=parsed.path
        if len(user_before)!=55: raise ValueError('user_table_oracle_missing')
        cap=get(pin['services']['graph']+'capabilities')
        route_body=json.dumps(dict(profile='car',locations=[dict(lon=77.592,lat=12.97),dict(lon=77.608,lat=12.97)],graph_release=cap['graph_release'],coverage_snapshot=cap['coverage_snapshot'],profile_gate=cap['profile_gate'],exclude_ferries=False)).encode()
        bootstrap=get(pin['services']['tiles']+'map.json')
        tilejson=urllib.parse.urlsplit(bootstrap['tilejson'])
        if (tilejson.scheme,tilejson.netloc)!=(origin.scheme,origin.netloc): raise ValueError('map_origin_mismatch')
        paths=dict(route=pin['services']['graph']+'directions', map=tilejson.path.removesuffix('basemap.json')+'basemap.pmtiles')
        expected={}
        tile_corpus=[]
        for kind in paths:
            raw,_=fetch(paths[kind],route_body if kind=='route' else None,{'Content-Type':'application/json'} if kind=='route' else {'Range':'bytes=0-16383'})
            expected[kind]=normalize(raw) if kind=='route' else raw
            (out/('baseline-'+kind+('.json' if kind=='route' else '.bin'))).write_bytes(raw)
        # Independent source-coordinate oracle for the straight connected E/W path.
        coords=expected['route']['routes'][0]['legs'][0]['coordinates']
        if len(coords)<2 or abs(coords[0][0]-77.592)>.0001 or abs(coords[-1][0]-77.608)>.0001 or any(abs(p[1]-12.97)>.0001 for p in coords): raise ValueError('independent_route_geometry_failed')
        if not expected['map'].startswith(b'PMTiles'): raise ValueError('independent_archive_magic_failed')
        if rated:
            tile_manifest=ROOT/'evidence/P13/tile-adapter-runs/20261025T004609.421120Z/fixtures/snapshot/manifest.json'
            observe(tile_manifest)
            tj=get(tilejson.path)
            template=tj['tiles'][0]
            parsed=urllib.parse.urlsplit(template)
            if (parsed.scheme,parsed.netloc)!=(origin.scheme,origin.netloc): raise ValueError('mvt_origin_mismatch')
            for tile in json.loads(tile_manifest.read_text())['tiles']:
                path=parsed.path.replace('{z}',str(tile['z'])).replace('{x}',str(tile['x'])).replace('{y}',str(tile['y']))
                raw,response=fetch(path)
                if response['status']!=200 or hashlib.sha256(raw).hexdigest()!=tile['sha256']: raise ValueError('independent_mvt_corpus_failed')
                tile_corpus.append(dict(path=path,body=raw,xyz=[tile['z'],tile['x'],tile['y']],sha256=tile['sha256']))
            if len(tile_corpus)!=29: raise ValueError('mvt_corpus_incomplete')
            report['logical_tile_corpus']=[{k:v for k,v in t.items() if k!='body'} for t in tile_corpus]
            expected['map']=None
            report.update(active_release=pin['release'],user_tables_before=user_before,request_paths=paths)
            serving_resource_snapshot('before-readiness')
            window('readiness',30)
            serving_resource_snapshot('after-readiness')

        report.update(active_release=pin['release'],user_tables_before=user_before,request_paths=paths)
        baseline=window('baseline',POLICY['baseline_seconds'])
        serving_resource_snapshot('after-baseline')
        for stage,exhausted in [('healthy',False),('exhausted',True)]:
            name,argv=worker(stage,exhausted)
            log=(out/(stage+'-container.log')).open('w')
            tick=time.monotonic();live=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
            measured=window(stage,POLICY['minimum_loaded_seconds'],live)
            live.wait(timeout=3); log.close(); log=None
            report['commands'].append(dict(stage=stage,argv=argv,exit_code=live.returncode,elapsed_seconds=time.monotonic()-tick))
            serving_resource_snapshot('after-'+stage)
            if live.returncode!=(1 if exhausted else 0): raise ValueError('candidate_unexpected_exit:'+stage)
            config=json.loads(call(stage+'-inspect',['docker','inspect',name]))[0]
            if config['Config']['Labels'].get(label)!=stamp or config['HostConfig']['Memory']!=POLICY['builder_memory_bytes'] or config['HostConfig']['NanoCpus']!=1_000_000_000: raise ValueError('builder_isolation_not_applied')
            if rated and config['HostConfig']['CpusetCpus']!='5':raise ValueError('builder_cpu_placement_mismatch')
            report.setdefault('builder_resources',{})[stage]=dict(memory_peak_bytes=int((proof/(stage+'-memory.txt')).read_text()),host_config=config['HostConfig'],state=config['State'])
            if report['builder_resources'][stage]['memory_peak_bytes']>POLICY['builder_memory_bytes']: raise ValueError('memory_quota_exceeded')
            if rated:
                if any(measured['p95_ms'][k] > baseline['p95_ms'][k]*(1+nominal['max_p95_increase_fraction']) for k in paths): raise ValueError('adopted_relative_interference_budget_failed:'+stage)
            elif any(measured['p95_ms'][kind]-baseline['p95_ms'][kind]>POLICY['interference_limit_ms'] for kind in paths): raise ValueError('serving_interference_budget_failed')
        first=json.loads((proof/'exhausted-first.json').read_text()); retry=json.loads((proof/'exhausted-retry.json').read_text())
        retry_events=[json.loads(line) for line in (proof/'exhausted-retry.log').read_text().splitlines()]
        if any(e.get('stage')=='native_execution' for e in retry_events) or retry.get('code') not in ['ENGINE_CHECKPOINT_FAILED','ENGINE_RETRY_QUOTA','JOB_DISK_QUOTA','ENGINE_DISK_FULL']: raise ValueError('failed_retry_restarted_native_work')
        if first.get('status')!='rejected' or first.get('code') not in ['ENGINE_BUILD_FAILED','ENGINE_CHECKPOINT_FAILED','JOB_DISK_QUOTA','ENGINE_DISK_FULL'] or retry.get('status')!='rejected': raise ValueError('exhaustion_not_visibly_refused')
        if (proof/'exhausted-exits.txt').read_text().strip()!='1 1': raise ValueError('unbounded_retry_or_no_refusal')
        if not any(len(line.split())>=4 and line.split()[3]=='0' for line in (proof/'exhausted-disk.txt').read_text().splitlines()[1:]): raise ValueError('actual_scratch_exhaustion_not_observed')
        import tarfile
        with tarfile.open(proof/'exhausted-attempt.tgz') as archive:
            members=archive.getnames()
            if any(n.endswith('/build.json') for n in members): raise ValueError('failed_candidate_sealed')
        report['exhausted_first']=first; report['exhausted_retry']=retry
        report['candidate_success']=json.loads((proof/'healthy-first.json').read_text())
        if report['candidate_success'].get('result',{}).get('status')!='built': raise ValueError('healthy_candidate_not_built')
        recovery=window('recovery',POLICY['recovery_seconds'])
        serving_resource_snapshot('after-recovery')
        if get('/_fixture/user-state')!=user_before or get(args.base+'v1/context')['release']!=pin['release']: raise ValueError('active_user_or_release_state_changed')
        report.update(user_tables_after=user_before,active_release_unchanged=True,actual_scratch_exhaustion=True,candidate_never_activated=True,status='passed')
    except Exception as error:
        report['errors'].append(str(error) if isinstance(error,ValueError) else type(error).__name__)
    finally:
        if live and live.poll() is None:
            live.terminate()
            try: live.wait(timeout=5)
            except subprocess.TimeoutExpired: live.kill();live.wait(timeout=5)
        if log: log.close()
        for name in reversed(owned):
            result=run(['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',name],cwd=ROOT,timeout=10)
            if result.returncode==0 and result.stdout.strip()==stamp:
                try: call('cleanup-'+name,['docker','rm','--force',name])
                except Exception: report['errors'].append('owned_cleanup_failed')
        if generator_io is not None:
            try:
                report['generator_storage']=generator_io.close()
                if report['generator_storage']['status'] not in ['verified_exported_removed','not_created']:report['errors'].append('generator_unexported_volume_preserved')
            except Exception:
                report['generator_storage']=dict(status='cleanup_unverified',volume=generator_io.volume,exports=generator_io.exports)
                report['errors'].append('generator_storage_cleanup_unverified')
        if 'before' in locals():
            try:
                report['preexisting_preserved']=before<=set(call('after',['docker','ps','--all','--quiet','--no-trunc']).splitlines())
                if not report['preexisting_preserved']: report['errors'].append('preexisting_container_missing')
            except Exception: report['errors'].append('inventory_failed')
        if any(sha(ROOT/n)!=want for n,want in report['inputs_sha256'].items()): report['errors'].append('input_changed')
        if report['errors']: report['status']='failed'
        report['runtime_directory']=str(runtime.relative_to(ROOT))
        report['runtime_files_sha256']={str(p.relative_to(runtime)):sha(p) for p in runtime.rglob('*') if p.is_file()}
        if report['status']=='passed':
            target=runtime/'maps-engine-build'
            if target.is_symlink() or target.stat().st_nlink!=1 or sha(target)!=report['binary_sha256']: report['errors'].append('scratch_identity_changed');report['status']='failed'
            else:
                shutil.copyfile(jobs/RELEASE/'build.json',proof/'healthy-build.json')
                target.unlink()
                # Successful inactive candidate is disposable; retain manifest/hash inventory.
                shutil.rmtree(jobs)
                report['successful_owned_runtime_removed']=True
        report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat()
        report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'}
        # Source prerequisite report snapshots are artifacts too.
        for p in out.rglob('*.snapshot'): report['artifacts_sha256'][str(p.relative_to(out))]=sha(p)
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(dict(status=report['status'],report=str((out/'report.json').relative_to(ROOT)),errors=report['errors'])),flush=True)
    return report['status']!='passed'


if __name__=='__main__': raise SystemExit(main())

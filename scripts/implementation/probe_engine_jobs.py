#!/usr/bin/env python3
"""Bounded native Valhalla job recovery with owned, immutable evidence."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import secrets
import selectors
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/implementation'))
from fixture_diagnostics import stage_event

def sha(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--reuse-focused",type=Path)
    ap.add_argument('--workload', choices=['tiny', 'regional', 'tiles', 'tiles-large'], default='tiny')
    ap.add_argument('--grid-side', type=int, default=224);args=ap.parse_args()
    regional = args.workload == 'regional'
    tiles = args.workload in ['tiles','tiles-large']
    large_tiles = args.workload == 'tiles-large'
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = ROOT / ('evidence/P04/tile-job-runs' if tiles else 'evidence/P04/engine-regional-runs' if regional else 'evidence/P04/engine-job-runs') / rid
    runtime = ROOT / '.tools/P04/engine-jobs' / rid
    out.mkdir(parents=True); runtime.mkdir(parents=True)
    fixture = out / 'fixture'; fixture.mkdir()
    prepared = runtime / 'prepared'; prepared.mkdir()
    jobs = runtime / 'jobs'; jobs.mkdir()
    fresh = runtime / 'fresh'; fresh.mkdir()
    faults = runtime / 'faults'; faults.mkdir()
    metrics = out / 'metrics'; metrics.mkdir()
    go = str(ROOT / '.tools/go/go1.27.5-darwin-arm64/go/bin/go')
    env = dict(os.environ, GOTOOLCHAIN='local', GOTELEMETRY='off', GOFLAGS='-mod=readonly', GOPATH=str(ROOT / '.tools/go-path'), GOCACHE=str(ROOT / '.tools/go-cache'))
    image = json.loads((ROOT / 'config/technology/P02-candidates.json').read_text())['images']['planetiler' if tiles else 'valhalla']['platforms']['linux/arm64']
    release = '00000000-0000-4000-8000-000000000461'
    label = 'mapsservice.engine-jobs.run'
    containers = []
    paths = [Path(__file__), ROOT/'scripts/implementation/fixture_diagnostics.py', ROOT/'go.mod', ROOT/'go.sum', ROOT/'config/technology/P02-candidates.json', ROOT/'config/osm-regional-budget.json', ROOT/'experiments/P02/routing/fixtures/network.osm', ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock']
    paths += [p for d in ['internal/enginejobs','internal/ingestion','internal/nativeosm','internal/searchindex','cmd/maps-engine-build','cmd/maps-osm-stream'] for p in (ROOT/d).rglob('*') if p.is_file()]
    if regional: paths += [ROOT/'scripts/implementation/engine_job_fixtures.py']
    if tiles: paths += [ROOT/n for n in ['scripts/implementation/scale_job_fixtures.py','scripts/implementation/tile_job_fixtures.py','scripts/basemap/oracle.py','scripts/basemap/decode.mjs','pipelines/basemap/MapsProfile.java','pipelines/basemap/schema.v1.json','tests/fixtures/basemap/region.osm','tests/fixtures/basemap/oracle.json','experiments/P02/package-lock.json']]
    report = dict(status='running', errors=[], commands=[], cases_passed=[], engine_image=image, production_ready=False, inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths}, scope='Bounded inactive native Valhalla jobs from verified regional PBF preparation. Actual native-build process/container kill, retained attempts, resume and completed retry, exact graph comparison, tiny native route, corruption/identity/quota refusals and measured resources. Recovery restarts interrupted native builds in a fresh attempt; it does not resume Valhalla internal stages. No regional-size/national builds, source admission, publication, browser, India/operator/device/production or whole-unit acceptance.')
    report['workload'] = args.workload
    if tiles:
        report['scope']='Four-item inactive Planetiler job batch: fixed pinned recipe, real Java/cgroup kill and retained-attempt recovery, immutable retries/failures, and every decoded tile checked with the existing independent basemap oracle. Native output sealing is not cartographic/source/publication admission. No national/India/browser/operator/device/production/whole-unit acceptance.'
        report['resource_policy']=dict(memory_bytes=1536<<20,heap_bytes=768<<20,cpus=1,disk_accounting_bytes=128<<20,timeout_seconds=120,max_files=256,outer_scratch_reservation=False)
    if regional:
        report['scope'] = 'Four-item regional synthetic batch: measured connected-grid Valhalla build, actual native kill/recovery and exact graph integrity, deadline/quota refusal with immutable failed attempts and strict retry pins, and independent east/north/diagonal native routes. No actual regional/national capacity, source admission, publication, browser, India/operator/device/production or whole-unit acceptance. Partial Valhalla stages are rebuilt.'
        report['resource_policy'] = dict(memory_bytes=768<<20,cpus=1,disk_accounting_bytes=256<<20,timeout_seconds=120,max_files=1024,outer_scratch_reservation=False)
    for p in paths:
        q = out/'sources'/(str(p.relative_to(ROOT))+'.snapshot'); q.parent.mkdir(parents=True, exist_ok=True); q.write_bytes(p.read_bytes())
    def save():
        report['artifacts_sha256'] = {str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p != out/'report.json'}
        (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    def call(name, argv, expected=0, timeout=180, custom=None):
        start = time.monotonic(); stage_event(out,rid,name,'started',operation='engine_job_verification')
        try:
            p = subprocess.run(argv,cwd=ROOT,env=custom or env,capture_output=True,text=True,timeout=timeout)
            stdout,stderr,code = p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as e:
            stdout = e.stdout or b''; stderr = e.stderr or b''
            stdout = stdout.decode() if isinstance(stdout,bytes) else stdout
            stderr = stderr.decode() if isinstance(stderr,bytes) else stderr
            code = 124
        (out/(name+'.stdout')).write_text(stdout); (out/(name+'.stderr')).write_text(stderr)
        report['commands'].append(dict(name=name,argv=argv,exit_code=code,elapsed_seconds=time.monotonic()-start))
        stage_event(out,rid,name,'completed',operation='engine_job_verification',elapsed_seconds=time.monotonic()-start,exit_code=code,error_kind='none' if code==expected else 'command_failed');save()
        if code!=expected: raise ValueError(name+' unexpected exit; output retained')
        return stdout,stderr
    def container(name, memory=None, network='none'):
        memory=memory or ('1536m' if tiles else '768m')
        n='maps-engine-job-'+secrets.token_hex(5)+'-'+name;containers.append(n)
        return n,['docker','run','--name',n,'--label',label+'='+rid,'--platform','linux/arm64','--pull','never','--network',network,'--read-only','--memory',memory,'--memory-swap',memory,'--cpus','1','--pids-limit','128','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,exec,size=128m' if tiles else '/tmp:rw,size=8m','--hostname','maps-engine-worker','--add-host','maps-engine-worker:127.0.0.1']
    def worker(name, workspace=jobs, extra=(), policy='policy.json', diskfull=False):
        n,a=container(name)
        for src,dst in [(runtime/'maps-engine-build','/maps-engine-build'),(fixture,'/fixture'),(prepared/release,'/prepared')]:
            a+=['--mount','type=bind,src='+str(src)+',dst='+dst+',readonly']
        a+=['--mount','type=bind,src='+str(metrics)+',dst=/metrics']
        if tiles:
            a+=['--mount','type=bind,src='+str(fixture/'engine')+',dst=/engine,readonly','--env','JAVA_TOOL_OPTIONS=-agentlib:private-canary']
            extra=['--engine-root','/engine',*extra]
        a+=['--tmpfs','/jobs:rw,size=8k'] if diskfull else ['--mount','type=bind,src='+str(workspace)+',dst=/jobs']
        a+=['--entrypoint','/bin/sh',image,'/fixture/worker.sh',name,'--prepared','/prepared','--output-root','/jobs','--release',release,'--policy','/fixture/'+policy,*extra]
        return n,a
    started=time.monotonic()
    try:
        endpoint,_=call('local-context',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local owned Docker context required')
        before,_=call('preexisting-containers',['docker','ps','--all','--quiet','--no-trunc'])
        if not args.reuse_focused:
            call('unit-race',[go,'test','-race','-count=1','-timeout=45s','-json','./internal/enginejobs','./cmd/maps-engine-build','./internal/ingestion','./cmd/maps-osm-stream'])
            call('vet',[go,'vet','./internal/enginejobs','./cmd/maps-engine-build','./internal/ingestion','./cmd/maps-osm-stream'])
        native=dict(env,GOOS='linux',GOARCH='arm64',CGO_ENABLED='0')
        if not args.reuse_focused:
          for name in ['maps-engine-build','maps-osm-stream']:
            call('build-'+name,[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/name),'./cmd/'+name],custom=native)
        else:
            prior=args.reuse_focused.resolve();old=json.loads(prior.read_text())
            # Reuse only the compiled Go/toolchain closure. Regional fixture
            # sources are separately hashed and always execute in this run.
            expected={n:h for n,h in report['inputs_sha256'].items() if n not in [str(Path(__file__).relative_to(ROOT)), 'scripts/implementation/engine_job_fixtures.py', 'scripts/implementation/scale_job_fixtures.py']}
            if any(old['inputs_sha256'].get(n)!=h for n,h in expected.items()):raise ValueError('focused prerequisite source drift')
            names=['unit-race','vet','build-maps-engine-build','build-maps-osm-stream']
            for name in names:
                origin,source_report=prior,old
                visited=set()
                while True:
                    if origin in visited or len(visited)>=16:raise ValueError('cyclic focused prerequisite reuse')
                    visited.add(origin)
                    if any(source_report['inputs_sha256'].get(n)!=h for n,h in expected.items()):raise ValueError('focused command origin source drift')
                    row=next(c for c in source_report['commands'] if c['name']==name)
                    if 'exit_code' in row:break
                    if row.get('kind')!='reused_exact_current_compiled_inputs':raise ValueError('unknown focused prerequisite command')
                    ref=source_report['focused_reuse']
                    origin=(ROOT/row['report']).resolve()
                    origin.relative_to(ROOT)
                    if ref['report']!=row['report'] or sha(origin)!=ref['sha256']:raise ValueError('focused origin report drift')
                    source_report=json.loads(origin.read_text())
                if row['exit_code']!=0:raise ValueError('unpassed focused prerequisite')
                for suffix in ['.stdout','.stderr']:
                    source=origin.parent/(name+suffix)
                    if sha(source)!=source_report['artifacts_sha256'][name+suffix]:raise ValueError('prerequisite log drift')
                    shutil.copyfile(source,out/(name+suffix))
                report['commands'].append(dict(name=name,kind='reused_exact_current_compiled_inputs',report=str(prior.relative_to(ROOT))))
                report.setdefault('focused_command_origins',{})[name]=dict(report=str(origin.relative_to(ROOT)),sha256=sha(origin),elapsed_seconds=row['elapsed_seconds'])
            for name,h in old['binary_sha256'].items():
                source=ROOT/'.tools/P04/engine-jobs'/prior.parent.name/name
                if sha(source)!=h:raise ValueError('prerequisite binary drift')
                shutil.copyfile(source,runtime/name);(runtime/name).chmod(0o755)
            report['focused_reuse']=dict(report=str(prior.relative_to(ROOT)),sha256=sha(prior),verified_compiled_inputs_sha256=expected,scope='Only previously passed focused race/vet/build commands; earlier overall failure retained. Native runtime fixture runs anew.')
        report['binary_sha256']={n:sha(runtime/n) for n in ['maps-engine-build','maps-osm-stream']}
        converter='import osmium,sys;w=osmium.SimpleWriter(sys.argv[2]);[(w.add(x)) for x in osmium.FileProcessor(sys.argv[1])];w.close()'
        if regional:
            call('independent-pbf',[str(ROOT/'.tools/pyosmium/bin/python'),str(ROOT/'scripts/implementation/engine_job_fixtures.py'),'--output',str(fixture),'--side',str(args.grid_side)])
            report['workload_oracle'] = json.loads((fixture/'oracle.json').read_text())
        elif large_tiles:
            call('independent-pbf',[str(ROOT/'.tools/pyosmium/bin/python'),str(ROOT/'scripts/implementation/scale_job_fixtures.py'),'--output',str(fixture),'--kind','tiles'])
            report['workload_oracle']=json.loads((fixture/'oracle.json').read_text())
        else:
            call('independent-pbf',[str(ROOT/'.tools/pyosmium/bin/python'),'-c',converter,str(ROOT/('tests/fixtures/basemap/region.osm' if tiles else 'experiments/P02/routing/fixtures/network.osm')),str(fixture/'network.osm.pbf')])
        digest=sha(fixture/'network.osm.pbf');uri='data/originals/sha256/'+digest[:2]+'/'+digest+'/original';target=fixture/uri;target.parent.mkdir(parents=True);target.write_bytes((fixture/'network.osm.pbf').read_bytes());target.chmod(0o444)
        (fixture/'manifest.json').write_text(json.dumps(dict(schema_version=1,source_id='owned-native-job-network',record_kind='original',sha256=digest,bytes=target.stat().st_size,original_object_uri=uri,crs_declared='EPSG:4326',synthetic=True,acquisition_status='acquired',availability_gate='passed'))+'\n')
        shutil.copyfile(ROOT/'config/osm-regional-budget.json',fixture/'budget.json')
        n,a=container('prepare','256m')
        a+=['--mount','type=bind,src='+str(runtime/'maps-osm-stream')+',dst=/maps-osm-stream,readonly','--mount','type=bind,src='+str(fixture)+',dst=/fixture,readonly','--mount','type=bind,src='+str(prepared)+',dst=/prepared','--entrypoint','/maps-osm-stream',image,'--root','/fixture','--manifest','manifest.json','--budget','budget.json','--output-root','/prepared','--release',release]
        call('prepare',a)
        input_before={str(p.relative_to(prepared)):sha(p) for p in prepared.rglob('*') if p.is_file()}
        if tiles:
            engine=fixture/'engine';engine.mkdir()
            for filename in ['MapsProfile.java','schema.v1.json']:shutil.copyfile(ROOT/'pipelines/basemap'/filename,engine/filename)
            n,a=container('engine-pins','256m')
            raw,_=call('engine-pins',a+['--entrypoint','/bin/sh',image,'-c','sha256sum "$(command -v java)"'])
            java_sha=raw.split()[0]
            n,a=container('classpath','256m')
            raw,_=call('classpath',a+['--entrypoint','/bin/cat',image,'/app/jib-classpath-file'])
            (engine/'jib-classpath-file').write_text(raw)
            for filename in ['MapsProfile.java','schema.v1.json','jib-classpath-file']:
                badroot=fixture/'bad-resources'/filename;shutil.copytree(engine,badroot)
                path=badroot/filename;path.write_bytes(path.read_bytes()+b'changed')
            policy=dict(version='planetiler-regional-job-v1',engine_image=image,binaries_sha256={'java':java_sha},disk_bytes=128<<20,max_files=256,attempts=4,timeout_seconds=120,id_table_size=0,tile=dict(resources_sha256={p.name:sha(p) for p in engine.iterdir()},bounds=[77.58,12.96,77.62,13.0]))
            if large_tiles: policy['tile']['bounds']=report['workload_oracle']['bounds']
        else:
            n,a=container('engine-pins','256m')
            code="import shutil,pathlib,hashlib,json;print(json.dumps({n:hashlib.sha256(pathlib.Path(shutil.which(n)).read_bytes()).hexdigest() for n in ['valhalla_build_config','valhalla_build_tiles']}))"
            raw,_=call('engine-pins',a+['--entrypoint','python3',image,'-c',code])
            policy=dict(version='valhalla-regional-job-v1',engine_image=image,binaries_sha256=json.loads(raw),disk_bytes=128<<20,max_files=256,attempts=4,timeout_seconds=120,id_table_size=1000)
            if regional: policy.update(disk_bytes=256<<20,max_files=1024)
        (fixture/'policy.json').write_text(json.dumps(policy,sort_keys=True)+'\n')
        changed={**policy,'timeout_seconds':119};(fixture/'changed-policy.json').write_text(json.dumps(changed)+'\n')
        bad={**policy,'binaries_sha256':{**policy['binaries_sha256'],('java' if tiles else 'valhalla_build_tiles'):'0'*64}};(fixture/'bad-engine.json').write_text(json.dumps(bad)+'\n')
        (fixture/'worker.sh').write_text('''#!/bin/sh
metric="$1"
shift
/maps-engine-build "$@"
result=$?
cat /sys/fs/cgroup/memory.peak > "/metrics/$metric.peak"
cat /sys/fs/cgroup/cpu.stat > "/metrics/$metric.cpu"
cat /sys/fs/cgroup/memory.events > "/metrics/$metric.memory-events"
df -B1 /jobs > "/metrics/$metric.disk"
exit "$result"
''')
        # Stop a real native child after observing its process, not a wrapper
        # stage before exec. The container/cgroup kill includes all descendants.
        n,argv=worker('killed');clock=time.monotonic();p=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        lines=[];killed=False;selector=selectors.DefaultSelector();selector.register(p.stderr,selectors.EVENT_READ)
        try:
            deadline=time.monotonic()+45
            while time.monotonic()<deadline:
                if not selector.select(1):
                    if p.poll() is not None:break
                    continue
                line=p.stderr.readline()
                if not line:break
                lines.append(line)
                try:event=json.loads(line)
                except ValueError:continue
                if event.get('stage')!='native_execution':continue
                check="import pathlib,json;ps=[]\nfor p in pathlib.Path('/proc').iterdir():\n try:\n  a=(p/'cmdline').read_bytes().split(b'\\0');ps += [int(p.name)] if a and a[0].endswith(b'/valhalla_build_tiles') else []\n except (OSError,ValueError):pass\nprint(json.dumps(ps))"
                observe=['/bin/sh','-c','for f in /proc/[0-9]*/comm; do read name < "$f"; if [ "$name" = java ]; then cat "$f"; fi; done'] if tiles else ['python3','-c',check]
                observed,_=call('native-child-observed',['docker','exec',n,*observe])
                if not (observed.strip() if tiles else json.loads(observed)):raise ValueError('native child not observed before kill')
                owner,_=call('kill-owner',['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',n])
                if owner.strip()!=rid:raise ValueError('kill ownership mismatch')
                call('kill-native-cgroup',['docker','kill','--signal','KILL',n]);killed=True;break
            stdout,stderr=p.communicate(timeout=30)
        finally:
            selector.close()
            if p.poll() is None:
                subprocess.run(['docker','kill',n],capture_output=True,timeout=15);p.communicate(timeout=15)
        (out/'killed.stdout').write_text(stdout);(out/'killed.stderr').write_text(''.join(lines)+stderr)
        report['commands'].append(dict(name='killed',argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-clock,expected_kill=True));save()
        if not killed or p.returncode!=137 or (jobs/release/'build.json').exists():raise ValueError('native kill contract')
        partial={str(p.relative_to(jobs)):sha(p) for p in (jobs/release).rglob('*') if p.is_file()}
        report['cases_passed'].append('actual_native_child_and_cgroup_kill_with_inactive_checkpoint')
        _,argv=worker('resume-pause',extra=['--resume','--pause-after-build']);raw,_=call('resume-pause',argv)
        if json.loads(raw)['result']['status']!='paused' or (jobs/release/'build.json').exists():raise ValueError('pause did not retain inactive build')
        if any(sha(jobs/n)!=h for n,h in partial.items()):raise ValueError('partial attempt overwritten')
        checkpoint=json.loads((jobs/release/'event-004.json').read_text())['state']
        if checkpoint['phase']!='built' or checkpoint['attempt']!=2:raise ValueError('unexpected recovery checkpoint')
        report['cases_passed'].append('retained_partial_attempt_and_new_attempt_native_rebuild')
        sealed={str(p.relative_to(jobs)): (sha(p),p.stat().st_mtime_ns) for p in (jobs/release/'attempt-002').rglob('*') if p.is_file()}
        _,argv=worker('complete',extra=['--resume']);raw,_=call('complete',argv)
        if json.loads(raw)['result']['status']!='built' or json.loads(raw)['result']['production_admitted']:raise ValueError('completion failed')
        if any((sha(jobs/n), (jobs/n).stat().st_mtime_ns)!=v for n,v in sealed.items()):raise ValueError('completion replayed native build')
        complete={str(p.relative_to(jobs)): (sha(p),p.stat().st_mtime_ns) for p in (jobs/release).rglob('*') if p.is_file()}
        _,argv=worker('retry',extra=['--resume']);call('retry',argv)
        if any((sha(jobs/n),(jobs/n).stat().st_mtime_ns)!=v for n,v in complete.items()) or len(complete)!=sum(1 for p in (jobs/release).rglob('*') if p.is_file()):raise ValueError('completed retry changed accepted bytes/history')
        report['cases_passed'].append('durable_build_reuse_and_exact_completed_retry_no_clobber')
        expected_build=sha(jobs/release/'build.json')
        _,argv=worker('completed-inspection',extra=['--inspect-completed',expected_build]);inspected,_=call('completed-inspection',argv)
        inspect_result=json.loads(inspected)['result']
        if inspect_result['status']!='inspected' or inspect_result['build_manifest_sha256']!=expected_build or inspect_result['deletion_authorized'] or inspect_result['manifest']!=json.loads((jobs/release/'build.json').read_text()):raise ValueError('completed native inspection differs from independent sealed manifest')
        if any((sha(jobs/n),(jobs/n).stat().st_mtime_ns)!=v for n,v in complete.items()) or len(complete)!=sum(1 for p in (jobs/release).rglob('*') if p.is_file()):raise ValueError('completed inspection changed payload/history')
        _,argv=worker('inspection-wrong-manifest',extra=['--inspect-completed','0'*64]);bad_inspection,_=call('inspection-wrong-manifest',argv,expected=1)
        if json.loads(bad_inspection)['code']!='ENGINE_OUTPUT_CORRUPT':raise ValueError('inspection accepted wrong manifest')
        report['cases_passed'].append('exact_completed_native_manifest_policy_checkpoint_and_files_inspection_no_effect')

        for name,policy_name,want,extra in [('policy-drift','changed-policy.json','ENGINE_JOB_IDENTITY_CONFLICT',['--resume']),('engine-drift','bad-engine.json','ENGINE_IDENTITY_MISMATCH',['--resume']),('no-clobber','policy.json','JOB_OUTPUT_CONFLICT',[])]:
            _,argv=worker(name,policy=policy_name,extra=extra);raw,_=call(name,argv,expected=1)
            if json.loads(raw)['code']!=want:raise ValueError(name+' wrong refusal')
        report['cases_passed'].append('policy_binary_identity_and_existing_output_refusal')
        tile=jobs/release/'attempt-002/basemap.mbtiles' if tiles else next((jobs/release/'attempt-002/tiles').rglob('*.gph'));original=tile.read_bytes();tile.write_bytes(b'corrupt')
        _,argv=worker('corrupt',extra=['--resume']);raw,_=call('corrupt',argv,expected=1)
        if json.loads(raw)['code']!='ENGINE_OUTPUT_CORRUPT':raise ValueError('corrupt output accepted')
        tile.write_bytes(original);report['cases_passed'].append('completed_native_output_corruption_refusal')
        _,argv=worker('fresh',workspace=fresh);call('fresh',argv)
        if tiles:
            from tile_job_fixtures import verify
            if large_tiles:
                from scale_job_fixtures import verify_tiles
                def verify(root, archive, output, call, name): return verify_tiles(root,archive,output,call,name,report['workload_oracle'])
            recovered=verify(ROOT,jobs/release/'attempt-002/basemap.mbtiles',out,call,'resumed')
            clean=verify(ROOT,fresh/release/'attempt-001/basemap.mbtiles',out,call,'fresh')
            if sha(out/recovered['semantic'])!=sha(out/clean['semantic']):raise ValueError('fresh/resumed semantic tile difference')
            report['tile_oracle']=dict(resumed=recovered,fresh=clean,semantic_sha256=sha(out/clean['semantic']),archive_sha256=[sha(jobs/release/'attempt-002/basemap.mbtiles'),sha(fresh/release/'attempt-001/basemap.mbtiles')])
            report['cases_passed'].append('fresh_and_resumed_exact_decoded_tile_semantics')
        else:
            graph=lambda path:{str(p.relative_to(path)):sha(p) for p in (path/'tiles').rglob('*.gph')}
            if graph(jobs/release/'attempt-002')!=graph(fresh/release/'attempt-001'):raise ValueError('fresh/resumed native graph bytes differ')
            report['cases_passed'].append('fresh_and_resumed_exact_native_graph_bytes')
        if regional:
            report['graph_inventory'] = dict(files=len(graph(fresh/release/'attempt-001')),bytes=sum(p.stat().st_size for p in (fresh/release/'attempt-001/tiles').rglob('*.gph')))
            for name, changes, want in [('deadline', {'timeout_seconds': 1}, 'TIMEOUT'), ('disk-quota', {'disk_bytes': 8<<20}, 'JOB_DISK_QUOTA')]:
                workspace=faults/name;workspace.mkdir()
                (fixture/(name+'-policy.json')).write_text(json.dumps({**policy,**changes},sort_keys=True)+'\n')
                _,argv=worker(name,workspace=workspace,policy=name+'-policy.json')
                raw,logs=call(name,argv,expected=1)
                response=json.loads(raw);events=[json.loads(line) for line in logs.splitlines()]
                if response['code']!=want or not any(e.get('stage')=='native_execution' for e in events):raise ValueError(name+' did not isolate native failure boundary')
                if any(e.get('run_id')!=response['run_id'] or 'elapsed_seconds' not in e for e in events):raise ValueError(name+' diagnostic correlation')
                tree={str(p.relative_to(workspace)): (sha(p),p.stat().st_mtime_ns) for p in (workspace/release).rglob('*') if p.is_file()}
                history=sorted((workspace/release).glob('event-*.json'))
                last=json.loads(history[-1].read_text())['state']
                if (workspace/release/'build.json').exists() or last['status']!='failed' or last['code']!=want:raise ValueError(name+' failure checkpoint contract')
                # The clean build above proves the healthy environment. A failed
                # job cannot silently relax its immutable quota/deadline policy.
                _,argv=worker(name+'-relaxed-retry',workspace=workspace,extra=['--resume'])
                raw,_=call(name+'-relaxed-retry',argv,expected=1)
                if json.loads(raw)['code']!='ENGINE_JOB_IDENTITY_CONFLICT' or tree!={str(p.relative_to(workspace)): (sha(p),p.stat().st_mtime_ns) for p in (workspace/release).rglob('*') if p.is_file()}:raise ValueError(name+' relaxed retry mutated failed job')
                report['cases_passed'].append('native_'+name.replace('-','_')+'_refusal_retained_attempt_and_strict_retry')
                report.setdefault('native_faults',{})[name]=dict(code=want,last_stage=events[-1]['stage'],attempt=last['attempt'],retained_bytes=sum(p.stat().st_size for p in (workspace/release).rglob('*') if p.is_file()))
        # Actual engine runtime route in an isolated network namespace. No port
        # or user browser is involved; the independently authored distance oracle
        # is retained from the owning existing native fixture.
        if tiles:
            report['cases_passed'].append('existing_independent_seven_layer_identity_unicode_zoom_geometry_oracle')
            # Each resource's exact bytes are part of the immutable policy.
            for filename in ['MapsProfile.java','schema.v1.json','jib-classpath-file']:
                _,argv=worker('resource-'+filename,extra=['--resume','--engine-root','/fixture/bad-resources/'+filename]);raw,_=call('resource-'+filename,argv,expected=1)
                if json.loads(raw)['code']!='ENGINE_IDENTITY_MISMATCH':raise ValueError('resource identity not enforced')
            report['cases_passed'].append('profile_schema_classpath_identity_refusal')
            for name,changes,want in [('deadline',{'timeout_seconds':1},'TIMEOUT'),('disk-quota',{'disk_bytes':1<<20},'JOB_DISK_QUOTA')]:
                workspace=faults/name;workspace.mkdir()
                (fixture/(name+'-policy.json')).write_text(json.dumps({**policy,**changes})+'\n')
                _,argv=worker(name,workspace=workspace,policy=name+'-policy.json');raw,logs=call(name,argv,expected=1)
                response=json.loads(raw);events=[json.loads(line) for line in logs.splitlines()]
                if response['code']!=want or not any(e['stage']=='native_execution' for e in events):raise ValueError(name+' native boundary not reached')
                if any(e['run_id']!=response['run_id'] or 'elapsed_seconds' not in e or 'error_kind' not in e for e in events) or 'private-canary' in raw+logs:raise ValueError(name+' unsafe diagnostic')
                if (workspace/release/'build.json').exists():raise ValueError(name+' published failed output')
                history=sorted((workspace/release).glob('event-*.json'));last=json.loads(history[-1].read_text())['state']
                if last['status']!='failed' or last['code']!=want:raise ValueError(name+' missing failure checkpoint')
                tree={str(p.relative_to(workspace)):(sha(p),p.stat().st_mtime_ns) for p in (workspace/release).rglob('*') if p.is_file()}
                _,argv=worker(name+'-relaxed-retry',workspace=workspace,extra=['--resume']);raw,_=call(name+'-relaxed-retry',argv,expected=1)
                if json.loads(raw)['code']!='ENGINE_JOB_IDENTITY_CONFLICT' or tree!={str(p.relative_to(workspace)):(sha(p),p.stat().st_mtime_ns) for p in (workspace/release).rglob('*') if p.is_file()}:raise ValueError(name+' relaxed retry changed failed job')
                report.setdefault('native_faults',{})[name]=dict(code=want,retained_bytes=sum(p.stat().st_size for p in (workspace/release).rglob('*') if p.is_file()))
            report['cases_passed'].append('native_deadline_quota_retained_failure_and_strict_retry')
        else:
            n,a=container('route','512m')
            routes=report['workload_oracle']['routes'] if regional else [dict(name='tiny',start=[77.592,12.97],end=[77.608,12.97],expected_min=1732,expected_max=1738)]
            (fixture/'routes.json').write_text(json.dumps(routes)+'\n')
            a += ['--mount','type=bind,src='+str(fixture)+',dst=/fixture,readonly']
            code="""import subprocess,urllib.request,json,time
p=subprocess.Popen(['valhalla_service','/jobs/RELEASE/attempt-002/valhalla.json','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 for i in range(60):
  try: urllib.request.urlopen('http://127.0.0.1:8002/status',timeout=1).close();break
  except OSError:time.sleep(.1)
 else:raise RuntimeError('readiness')
 routes=json.load(open('/fixture/routes.json'));results=[]
 for route in routes:
  query=json.dumps({'locations':[{'lon':point[0],'lat':point[1]} for point in [route['start'],route['end']]],'costing':'auto'})
  request=urllib.request.Request('http://127.0.0.1:8002/route',data=query.encode(),headers={'Content-Type':'application/json'})
  body=json.load(urllib.request.urlopen(request,timeout=3));distance=body['trip']['summary']['length']*1000
  assert route['expected_min']<=distance<=route['expected_max'],(route['name'],distance)
  results.append(dict(route,metres=distance))
 print(json.dumps(results[0] if len(results)==1 else {'routes':results}))
finally:
 p.terminate()
 try:p.wait(timeout=1)
 except subprocess.TimeoutExpired:p.kill();p.wait(timeout=3)
""".replace('RELEASE',release)
            compile(code,'native-route-fixture','exec')
            raw,_=call('native-route',a+['--mount','type=bind,src='+str(jobs)+',dst=/jobs,readonly','--entrypoint','python3',image,'-c',code]);report['route_oracle']=json.loads(raw)
            report['cases_passed'].append('actual_native_route_with_independent_distance_oracle')
        _,argv=worker('disk-full',diskfull=True);raw,_=call('disk-full',argv,expected=1)
        report['disk_full_worker_code']=json.loads(raw)['code']
        # Verify the actual filesystem, rather than inferring a native child's
        # error from its generic nonzero exit. The stopped tmpfs no longer exists;
        # the wrapper captured actual free-byte counters before exit.
        disk=(metrics/'disk-full.disk').read_text();report['disk_full_observation']=disk
        if not any(line.split()[3]=='0' for line in disk.splitlines()[1:] if len(line.split())>=4):raise ValueError('tmpfs full not observed')
        report['cases_passed'].append('actual_tmpfs_exhaustion_retained_native_failure_and_no_completion')
        if any(sha(prepared/n)!=h for n,h in input_before.items()):raise ValueError('prepared source changed')
        report['cases_passed'].append('read_only_prepared_input_and_inert_manifest_preservation')
        for name,path in [('resumed',jobs/release),('fresh',fresh/release)]:shutil.copytree(path,out/'bundles'/name)
        if regional:
            shutil.copytree(faults,out/'bundles/faults')
            shutil.copytree(prepared/release,out/'prepared')
            report['prepared_sha256']=input_before
            report['batch_items_passed']=['regional_connected_build_resources','native_kill_recovery_integrity','native_deadline_disk_quota_strict_retry','independent_regional_routes']
        if tiles:
            shutil.copytree(faults,out/'bundles/faults');shutil.copytree(prepared/release,out/'prepared')
            report['batch_items_passed']=['pinned_native_tile_build','actual_native_kill_recovery','immutable_retry_faults_quotas','independent_decoded_archive']
        for p in metrics.glob('*.peak'):
            value=int(p.read_text())
            if value>(1536<<20 if tiles else 768<<20):raise ValueError('memory cap exceeded')
        report['memory_peak_bytes']={p.stem:int(p.read_text()) for p in metrics.glob('*.peak')}
        if any(sha(ROOT/n)!=h for n,h in report['inputs_sha256'].items()):raise ValueError('inputs changed during verification')
        after,_=call('preserved-containers',['docker','ps','--all','--quiet','--no-trunc'])
        if set(before.split())-set(after.split()):raise ValueError('pre-existing containers disappeared')
    except Exception as e:
        report['errors'].append(type(e).__name__+': '+str(e))
    finally:
        for n in reversed(containers):
            owner=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',n],capture_output=True,text=True,timeout=15)
            if owner.returncode==0 and owner.stdout.strip()==rid:call('cleanup-'+n,['docker','rm','--force',n])
        report.update(status='failed' if report['errors'] else 'passed',elapsed_seconds=time.monotonic()-started);save()
    print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])

if __name__=='__main__':raise SystemExit(main())

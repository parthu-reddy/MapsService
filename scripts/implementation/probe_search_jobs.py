#!/usr/bin/env python3
"""Durable native search jobs on separate owned PostgreSQL, tiny then larger."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,secrets,selectors,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from fixture_diagnostics import stage_event
IMAGE='mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--compiled',type=Path,required=True);ap.add_argument('--places',type=int,default=2);a=ap.parse_args()
 if not 2<=a.places<=20000:raise ValueError('bounded workload')
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P04/search-job-runs'/rid;runtime=ROOT/'.tools/P04/search-jobs'/rid
 out.mkdir(parents=True);runtime.mkdir(parents=True);fixture=out/'fixture';fixture.mkdir();prepared=runtime/'prepared';prepared.mkdir();metrics=out/'metrics';metrics.mkdir()
 roots={}
 for name in ['jobs','fresh','faults','native-jobs','native-fresh','native-faults']:
  roots[name]=runtime/name;roots[name].mkdir(mode=0o755)
 containers=[];volumes={};label='mapsservice.search-jobs.run';release='00000000-0000-4000-8000-000000000471';env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
 paths=[Path(__file__),ROOT/'scripts/implementation/probe_engine_jobs.py',ROOT/'scripts/implementation/scale_job_fixtures.py',ROOT/'scripts/implementation/fixture_diagnostics.py',ROOT/'scripts/searchindex/job-native.sh',ROOT/'scripts/searchindex/job-check.py',ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/osm-regional-budget.json']
 paths += [p for d in ['internal/enginejobs','internal/searchindex','internal/ingestion','internal/nativeosm','cmd/maps-engine-build','cmd/maps-osm-stream'] for p in (ROOT/d).rglob('*.go')]
 report=dict(status='running',errors=[],commands=[],cases_passed=[],places=a.places,engine_image=IMAGE,inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},production_ready=False,scope='Inactive bounded synthetic durable Nominatim jobs; actual native process/cgroup kill, new-attempt rebuild, immutable completion/retry, independent forward/reverse and fresh-cluster dump restore, separate PostgreSQL aggregate accounting and measured resources. No native internal-stage resume, actual source/India/national/publication/operator/device/production acceptance.')
 for p in paths:q=out/'sources'/(str(p.relative_to(ROOT))+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
 def save():
  report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p!=out/'report.json'};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 def call(name,argv,expected=0,timeout=330):
  clock=time.monotonic();stage_event(out,rid,name,'started',operation='search_job_verification')
  try:p=subprocess.run(list(map(str,argv)),cwd=ROOT,env=env,text=True,capture_output=True,timeout=timeout);stdout,stderr,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as e:stdout,stderr,code=e.stdout or b'',e.stderr or b'',124
  if isinstance(stdout,bytes):stdout=stdout.decode(errors='replace')
  if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
  (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr);report['commands'].append(dict(name=name,argv=list(map(str,argv)),exit_code=code,elapsed_seconds=time.monotonic()-clock));stage_event(out,rid,name,'completed',operation='search_job_verification',exit_code=code,elapsed_seconds=time.monotonic()-clock,error_kind='none' if code==expected else 'command_failed');save()
  if code!=expected:raise ValueError(name+' unexpected exit; see retained outputs')
  return stdout,stderr
 def container(name):
  n='maps-search-job-'+secrets.token_hex(5)+'-'+name;containers.append(n)
  return n,['docker','run','--name',n,'--label',label+'='+rid,'--platform','linux/arm64','--pull','never','--network','none','--memory','2g','--memory-swap','2g','--cpus','1','--pids-limit','256','--security-opt','no-new-privileges','--env','MAPS_SEARCH_FIXTURE=owned-disposable','--tmpfs','/tmp:rw,size=128m','--tmpfs','/var/run/postgresql:rw,size=1m']
 def volume(key):
  if key not in volumes:
   name='maps-search-db-'+secrets.token_hex(5)+'-'+key;call('volume-'+key,['docker','volume','create','--label',label+'='+rid,name]);volumes[key]=name
  return volumes[key]
 def worker(name,workspace='jobs',extra=(),policy='policy.json',fault=None):
  n,argv=container(name);job=roots[workspace] if not fault else roots['faults']/fault;db=volume(fault or workspace)
  if fault:job.mkdir(exist_ok=True)
  for src,dst,ro in [(runtime/'maps-engine-build','/maps-engine-build',True),(fixture,'/fixture',True),(prepared/release,'/prepared',True),(job,'/jobs',False),(metrics,'/metrics',False)]:argv+=['--mount','type=bind,src='+str(src)+',dst='+dst+(',readonly' if ro else '')]
  argv+=['--mount','type=volume,src='+db+',dst=/native']
  argv+=['--entrypoint','/bin/bash',IMAGE,'/fixture/worker.sh',name,'--prepared','/prepared','--output-root','/jobs','--native-root','/native','--engine-root','/fixture/engine','--release',release,'--policy','/fixture/'+policy,*extra]
  return n,argv,job,db
 started=time.monotonic()
 try:
  endpoint,_=call('local-context',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local owned context required')
  before,_=call('preexisting-containers',['docker','ps','--all','--quiet','--no-trunc'])
  origin=a.compiled.resolve();prior=json.loads(origin.read_text())
  if prior['status']!='passed':raise ValueError('unpassed compiled prerequisite')
  closure={n:h for n,h in report['inputs_sha256'].items() if n.startswith(('internal/','cmd/')) or n in ['go.mod','go.sum']}
  if any(prior['inputs_sha256'].get(n)!=h for n,h in closure.items()):raise ValueError('compiled source closure drift')
  for name,h in prior['binary_sha256'].items():
   source=ROOT/'.tools/P04/engine-jobs'/origin.parent.name/name
   if sha(source)!=h:raise ValueError('compiled binary drift')
   shutil.copyfile(source,runtime/name);(runtime/name).chmod(0o755)
  report['compiled_reuse']=dict(report=str(origin.relative_to(ROOT)),sha256=sha(origin),inputs_sha256=closure,binary_sha256=prior['binary_sha256'])
  call('independent-input',[ROOT/'.tools/pyosmium/bin/python',ROOT/'scripts/implementation/scale_job_fixtures.py','--output',fixture,'--kind','search','--places',a.places]);oracle=json.loads((fixture/'oracle.json').read_text());report['workload_oracle']=oracle
  digest=sha(fixture/'network.osm.pbf');uri='data/originals/sha256/'+digest[:2]+'/'+digest+'/original';target=fixture/uri;target.parent.mkdir(parents=True);shutil.copyfile(fixture/'network.osm.pbf',target)
  (fixture/'manifest.json').write_text(json.dumps(dict(schema_version=1,source_id='owned-search-job',record_kind='original',sha256=digest,bytes=target.stat().st_size,original_object_uri=uri,crs_declared='EPSG:4326',synthetic=True,acquisition_status='acquired',availability_gate='passed'))+'\n');shutil.copyfile(ROOT/'config/osm-regional-budget.json',fixture/'budget.json')
  n,argv=container('prepare');argv+=['--mount','type=bind,src='+str(runtime/'maps-osm-stream')+',dst=/maps-osm-stream,readonly','--mount','type=bind,src='+str(fixture)+',dst=/fixture,readonly','--mount','type=bind,src='+str(prepared)+',dst=/prepared','--entrypoint','/maps-osm-stream',IMAGE,'--root','/fixture','--manifest','manifest.json','--budget','budget.json','--output-root','/prepared','--release',release];call('prepare',argv)
  original_inputs={str(p.relative_to(prepared)):sha(p) for p in prepared.rglob('*') if p.is_file()}
  engine=fixture/'engine';engine.mkdir()
  for name in ['job-native.sh','job-check.py']:shutil.copyfile(ROOT/'scripts/searchindex'/name,engine/name)
  for filename in ['job-native.sh','job-check.py']:
   badroot=fixture/'bad-resources'/filename;shutil.copytree(engine,badroot);path=badroot/filename;path.write_bytes(path.read_bytes()+b'changed')
  n,argv=container('pins');raw,_=call('pins',argv+['--entrypoint','python3',IMAGE,'-c',"import shutil,pathlib,hashlib,json;print(json.dumps({n:hashlib.sha256(pathlib.Path(shutil.which(n)).read_bytes()).hexdigest() for n in ['bash','nominatim','pg_dump']}))"])
  policy=dict(version='nominatim-regional-job-v1',engine_image=IMAGE,binaries_sha256=json.loads(raw),disk_bytes=1<<30,max_files=4096,attempts=4,timeout_seconds=300,id_table_size=0,search=dict(runtime_files=16384,resources_sha256={p.name:sha(p) for p in engine.iterdir()},canaries=oracle['canaries']))
  (fixture/'policy.json').write_text(json.dumps(policy,sort_keys=True)+'\n');(fixture/'changed-policy.json').write_text(json.dumps({**policy,'timeout_seconds':299})+'\n');bad={**policy,'binaries_sha256':{**policy['binaries_sha256'],'nominatim':'0'*64}};(fixture/'bad-engine.json').write_text(json.dumps(bad)+'\n')
  (fixture/'worker.sh').write_text('''#!/bin/bash
metric="$1"; shift
/maps-engine-build "$@"
result=$?
cat /sys/fs/cgroup/memory.peak > "/metrics/$metric.peak"
cat /sys/fs/cgroup/cpu.stat > "/metrics/$metric.cpu"
cat /sys/fs/cgroup/memory.events > "/metrics/$metric.memory-events"
du -sb /native > "/metrics/$metric.database-bytes"
exit "$result"
''')
  n,argv,jobs,db=worker('killed');p=subprocess.Popen(argv,cwd=ROOT,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE);selector=selectors.DefaultSelector();selector.register(p.stderr,selectors.EVENT_READ);lines=[];killed=False
  try:
   deadline=time.monotonic()+90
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
    observe="import pathlib,json;ps=[]\nfor p in pathlib.Path('/proc').iterdir():\n try:\n  raw=(p/'cmdline').read_bytes();ps.append(int(p.name)) if b'job-native.sh\\x00import' in raw else None\n except (OSError,ValueError):pass\nprint(json.dumps(ps))"
    raw,_=call('native-child-observed',['docker','exec',n,'python3','-c',observe])
    if not json.loads(raw):raise ValueError('actual native recipe absent')
    # Observe PostgreSQL and actual Nominatim import before cgroup kill.
    check="import pathlib,time,json\nfor i in range(150):\n ps=[int(p.parent.name) for p in pathlib.Path('/proc').glob('[0-9]*/comm') if p.read_text().strip()=='postgres']\n imports=[]\n for f in pathlib.Path('/proc').glob('[0-9]*/cmdline'):\n  try:\n   raw=f.read_bytes();imports += [int(f.parent.name)] if b'nominatim\\x00import\\x00' in raw else []\n  except OSError:pass\n if ps and imports:print(json.dumps(dict(postgres=ps,native_import=imports)));break\n time.sleep(.1)\nelse:raise ValueError('native import not observed')"
    call('actual-postgres-observed',['docker','exec',n,'python3','-c',check],timeout=20)
    owner,_=call('kill-owner',['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',n])
    if owner.strip()!=rid:raise ValueError('kill ownership mismatch')
    call('kill-native-cgroup',['docker','kill','--signal','KILL',n]);killed=True;break
   stdout,stderr=p.communicate(timeout=30)
  finally:
   selector.close()
   if p.poll() is None:subprocess.run(['docker','kill',n],capture_output=True,timeout=15)
   stdout,stderr=p.communicate(timeout=15)
   (out/'killed.stdout').write_text(stdout);(out/'killed.stderr').write_text(''.join(lines)+stderr)
  (out/'killed.stdout').write_text(stdout);(out/'killed.stderr').write_text(''.join(lines)+stderr);report['commands'].append(dict(name='killed',argv=argv,exit_code=p.returncode,expected_kill=True));save()
  if not killed or p.returncode!=137 or (jobs/release/'build.json').exists():raise ValueError('native kill contract')
  partial={str(p.relative_to(jobs)):sha(p) for p in (jobs/release).rglob('*') if p.is_file()};report['cases_passed'].append('actual_postgres_native_cgroup_kill_inactive_attempt')
  _,argv,_,_=worker('resume',extra=['--resume']);raw,_=call('resume',argv)
  if json.loads(raw)['result']['attempt']!=2 or any(sha(jobs/n)!=h for n,h in partial.items()):raise ValueError('retained attempt recovery failed')
  report['cases_passed'].append('retained_failed_attempt_new_database_build')
  tree={str(p.relative_to(jobs)):(sha(p),p.stat().st_mtime_ns) for p in (jobs/release).rglob('*') if p.is_file()}
  _,argv,_,_=worker('retry',extra=['--resume']);call('retry',argv)
  if tree!={str(p.relative_to(jobs)):(sha(p),p.stat().st_mtime_ns) for p in (jobs/release).rglob('*') if p.is_file()}:raise ValueError('completed retry mutated output')
  for name,pol,want,extra in [('policy-drift','changed-policy.json','ENGINE_JOB_IDENTITY_CONFLICT',['--resume']),('engine-drift','bad-engine.json','ENGINE_IDENTITY_MISMATCH',['--resume']),('no-clobber','policy.json','JOB_OUTPUT_CONFLICT',[])]:
   _,argv,_,_=worker(name,policy=pol,extra=extra);raw,_=call(name,argv,expected=1)
   if json.loads(raw)['code']!=want:raise ValueError(name+' wrong refusal')
  report['cases_passed'].append('immutable_completed_retry_policy_binary_and_no_clobber')
  archive=jobs/release/'attempt-002/index.dump';backup=archive.read_bytes();archive.write_bytes(b'corrupt');_,argv,_,_=worker('corrupt',extra=['--resume']);raw,_=call('corrupt',argv,expected=1)
  if json.loads(raw)['code']!='ENGINE_OUTPUT_CORRUPT':raise ValueError('corrupt dump accepted')
  archive.write_bytes(backup);report['cases_passed'].append('snapshot_corruption_refused')
  _,argv,fresh,_=worker('fresh',workspace='fresh');call('fresh',argv)
  proofs=[json.loads(p.read_text()) for p in [jobs/release/'attempt-002/native-proof.json',fresh/release/'attempt-001/native-proof.json']]
  if any(p['canaries_passed']!=len(oracle['canaries']) or not p['read_only'] for p in proofs) or proofs[0]['database_system_id']==proofs[1]['database_system_id']:raise ValueError('fresh/native source canaries or database isolation')
  report['native_proofs']=proofs;report['cases_passed'].append('fresh_recovered_source_canaries_readonly_distinct_databases')
  # Restore the exact sealed bytes into another owned cluster, then run the
  # same native independent canaries and immutable source/job marker checks.
  restored=runtime/'restored';restored.mkdir();shutil.copyfile(jobs/release/'attempt-002/canaries.json',restored/'canaries.json');restore_db=volume('restore')
  n,argv=container('restore')
  for src,dst,ro in [(restored,'/output',False),(jobs/release/'attempt-002','/input',True),(engine,'/engine',True)]:argv+=['--mount','type=bind,src='+str(src)+',dst='+dst+(',readonly' if ro else '')]
  argv+=['--mount','type=volume,src='+restore_db+',dst=/native']
  raw,_=call('restore',argv+['--entrypoint','/bin/bash',IMAGE,'/engine/job-native.sh','restore','/output','/native/attempt-001','/input','/engine',proofs[0]['job_key'],digest]);restored_proof=json.loads((restored/'native-proof.json').read_text())
  if restored_proof['database_system_id'] in [p['database_system_id'] for p in proofs] or restored_proof['canaries_passed']!=len(oracle['canaries']):raise ValueError('restore identity/canary contract')
  report['restored_proof']=restored_proof;report['cases_passed'].append('sealed_dump_new_cluster_restore_exact_marker_canaries')
  for name,changes,want in [('deadline',{'timeout_seconds':1},'TIMEOUT'),('disk-quota',{'disk_bytes':8<<20},'JOB_DISK_QUOTA')]:
   (fixture/(name+'.json')).write_text(json.dumps({**policy,**changes})+'\n');_,argv,job,db=worker(name,policy=name+'.json',fault=name);raw,logs=call(name,argv,expected=1)
   response=json.loads(raw);events=[json.loads(line) for line in logs.splitlines()]
   if response['code']!=want or any(e['run_id']!=response['run_id'] or 'elapsed_seconds' not in e for e in events):raise ValueError(name+' safe correlated refusal')
   last=json.loads(sorted((job/release).glob('event-*.json'))[-1].read_text())['state']
   if last['status']!='failed' or last['code']!=want or (job/release/'build.json').exists():raise ValueError('failed snapshot admitted')
   _,argv,_,_=worker(name+'-relaxed-retry',fault=name,extra=['--resume']);raw,_=call(name+'-relaxed-retry',argv,expected=1)
   if json.loads(raw)['code']!='ENGINE_JOB_IDENTITY_CONFLICT':raise ValueError('failure policy relaxed')
  report['cases_passed'].append('native_deadline_aggregate_database_quota_and_strict_retry')
  for filename in ['job-native.sh','job-check.py']:
   _,argv,_,_=worker('resource-'+filename,extra=['--resume','--engine-root','/fixture/bad-resources/'+filename]);raw,_=call('resource-'+filename,argv,expected=1)
   if json.loads(raw)['code']!='ENGINE_IDENTITY_MISMATCH':raise ValueError('recipe drift accepted')
  report['cases_passed'].append('fixed_recipe_qa_resource_identity')
  if original_inputs!={str(p.relative_to(prepared)):sha(p) for p in prepared.rglob('*') if p.is_file()}:raise ValueError('prepared input mutated')
  report['cases_passed'].append('prepared_input_and_last_good_preservation')
  for name,path in [('resumed',jobs/release),('fresh',fresh/release),('faults',roots['faults']),('restored',restored)]:shutil.copytree(path,out/'bundles'/name)
  report['memory_peak_bytes']={p.stem:int(p.read_text()) for p in metrics.glob('*.peak')};report['snapshot_bytes']=[archive.stat().st_size,(fresh/release/'attempt-001/index.dump').stat().st_size]
  if max(report['memory_peak_bytes'].values())>2<<30:raise ValueError('memory cap exceeded')
  if any(sha(ROOT/n)!=h for n,h in report['inputs_sha256'].items()):raise ValueError('source changed during run')
  after,_=call('preserved-containers',['docker','ps','--all','--quiet','--no-trunc'])
  if set(before.split())-set(after.split()):raise ValueError('pre-existing containers disappeared')
 except Exception as e:report['errors'].append(type(e).__name__+': '+str(e))
 finally:
  archives=out/'native-archives';archives.mkdir()
  retained_volumes=set()
  for key,name in volumes.items():
   try:
    n,argv=container('retain-'+key)
    call('retain-'+key,argv+['--mount','type=volume,src='+name+',dst=/native,readonly','--mount','type=bind,src='+str(archives)+',dst=/retained','--entrypoint','/bin/bash',IMAGE,'-c','du -sb /native; tar -czf /retained/'+key+'.tgz -C /native .'],timeout=180)
    import tarfile
    with tarfile.open(archives/(key+'.tgz')) as archive:
     for member in archive.getmembers():
      if member.isfile() and member.name.endswith('.log') and member.size<=262144:
       target=out/'native-logs'/key/Path(member.name);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(archive.extractfile(member).read())
    retained_volumes.add(name)
   except Exception as e:report['errors'].append('native archive retained volume '+name+': '+type(e).__name__)
  for n in reversed(containers):
   p=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',n],text=True,capture_output=True,timeout=15)
   if p.returncode==0 and p.stdout.strip()==rid:call('cleanup-'+n,['docker','rm','--force',n])
  for name in retained_volumes:
   owner,_=call('volume-owner-'+name,['docker','volume','inspect','--format','{{index .Labels "'+label+'"}}',name])
   if owner.strip()!=rid:raise ValueError('native volume ownership mismatch')
   call('remove-volume-'+name,['docker','volume','rm',name])
  report.update(status='failed' if report['errors'] else 'passed',elapsed_seconds=time.monotonic()-started);save()
 print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())

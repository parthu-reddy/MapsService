#!/usr/bin/env python3
"""Original P11-T023: real candidate faults alongside last-good native search."""
from pathlib import Path
import tarfile
import argparse,datetime as dt,hashlib,json,os,secrets,shutil,subprocess,sys,threading,time,urllib.request,urllib.parse
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run,install_cancellation
IMAGE='mediagis/nominatim:5.3@sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 install_cancellation();ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--origin',required=True);ap.add_argument('--base',required=True);a=ap.parse_args()
 u=urllib.parse.urlsplit(a.origin)
 if u.scheme!='http' or u.hostname!='127.0.0.1' or u.path or not a.base.startswith('/') or not a.base.endswith('/'):raise ValueError('owned_origin_required')
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P11/active-index-recovery'/stamp;out.mkdir(parents=True)
 runtime=ROOT/'.tools/P11/active-index-recovery'/stamp;runtime.mkdir(parents=True);fixture=out/'fixture';fixture.mkdir();jobs=runtime/'jobs';jobs.mkdir();scratch=runtime/'scratch';scratch.mkdir();prepared=runtime/'prepared';prepared.mkdir();label='mapsservice.search-recovery.run'
 report=dict(status='failed',run_id=stamp,commands=[],errors=[],observations=[],production_ready=False,scope=__doc__,inputs_sha256={})
 owned=[];volumes=[];stop=threading.Event();watch=None;live=None
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
 def call(stage,argv,timeout=90,expected=0,custom=None):
  tick=time.monotonic();r=run(list(map(str,argv)),cwd=ROOT,env=custom or env,timeout=timeout,grace=3)
  (out/(stage+'.stdout')).write_text(r.stdout);(out/(stage+'.stderr')).write_text(r.stderr);report['commands'].append(dict(stage=stage,argv=list(map(str,argv)),exit_code=r.returncode,elapsed_seconds=time.monotonic()-tick))
  if r.returncode!=expected:raise ValueError('owned_command_failed:'+stage)
  return r.stdout
 def get(path):
  started=time.monotonic();opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));url=a.origin+path
  with opener.open(url,timeout=6) as res:
   raw=res.read((2<<20)+1)
   if res.status!=200 or len(raw)>2<<20:raise ValueError('serving_response_refused')
   return json.loads(raw),dict(status=res.status,body_sha256=hashlib.sha256(raw).hexdigest(),elapsed_seconds=time.monotonic()-started,request_id=res.headers.get('X-Request-ID'))
 def probe(stage):
  response,obs=get(searchpath)
  if response!=baseline:raise ValueError('active_search_or_provenance_changed')
  obs.update(stage=stage,release=pin['release']);report['observations'].append(obs)
 def watcher():
  while not stop.wait(.5):
   try:probe('candidate_live')
   except Exception:report['errors'].append('last_good_query_failed');return
 def worker(stage,resume=False,diskfull=False):
  name='maps-search-recovery-'+secrets.token_hex(5);owned.append(name)
  argv=['docker','run','--name',name,'--label',label+'='+stamp,'--platform','linux/arm64','--pull','never','--network','none','--memory','2g','--memory-swap','2g','--cpus','1','--pids-limit','256','--security-opt','no-new-privileges','--env','MAPS_SEARCH_FIXTURE=owned-disposable','--tmpfs','/tmp:rw,size=128m','--tmpfs','/var/run/postgresql:rw,size=1m']
  output=scratch if diskfull else jobs
  for src,dst,ro in [(runtime/'maps-engine-build','/maps-engine-build',True),(fixture,'/fixture',True),(prepared/release,'/prepared',True),(output,'/jobs',False)]:argv+=['--mount','type=bind,src='+str(src)+',dst='+dst+(',readonly' if ro else '')]
  if diskfull:argv+=['--tmpfs','/native:rw,size=16m,mode=777']
  else:argv+=['--mount','type=volume,src='+volume+',dst=/native']
  command='mkdir -p /native; /maps-engine-build "$@"; result=$?; '+('tar -czf /jobs/native-failure.tgz -C /native .; ' if diskfull else '')+'exit "$result"'
  argv+=['--entrypoint','/bin/bash',IMAGE,'-c',command,'owned-worker','--prepared','/prepared','--output-root','/jobs','--native-root','/native','--engine-root','/fixture/engine','--release',release,'--policy','/fixture/policy.json']
  if resume:argv+=['--resume']
  return name,argv
 release='00000000-0000-4000-8000-000000000475'
 try:
  memory=int(call('docker-memory',['docker','info','--format','{{.MemTotal}}']).strip())
  if memory<7<<30:raise ValueError('serving_plus_candidate_requires_measured_7GiB_docker')
  before=call('before',['docker','ps','--all','--quiet','--no-trunc']).splitlines()
  pin,_=get(a.base+'v1/context');searchpath=pin['services']['search']+'search?q=place%3AMeridian+Test+Cafe'
  baseline,_=get(searchpath)
  if not baseline.get('features'):raise ValueError('last_good_search_missing')
  user_before,_=get('/_fixture/user-state')
  if len(user_before)<50:raise ValueError('full_user_table_oracle_missing')
  report.update(active_release=pin['release'],search_provenance=baseline['release'],user_tables_sha256=user_before)
  go=ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go';native=dict(env,GOOS='linux',GOARCH='arm64',CGO_ENABLED='0')
  sys.path.insert(0,str(ROOT/'scripts/testing'));from go_closure import project_inputs
  paths=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/implementation/scale_job_fixtures.py',ROOT/'scripts/searchindex/job-native.sh',ROOT/'scripts/searchindex/job-check.py',ROOT/'config/osm-regional-budget.json']+project_inputs(ROOT,str(go),env,['./cmd/maps-engine-build','./cmd/maps-osm-stream'],report)
  for p in set(paths):
   report['inputs_sha256'][str(p.relative_to(ROOT))]=sha(p);q=out/'sources'/(str(p.relative_to(ROOT))+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
  for name in ['maps-engine-build','maps-osm-stream']:call('compile-'+name,[go,'build','-trimpath','-buildvcs=false','-o',runtime/name,'./cmd/'+name],custom=native)
  call('independent-fixture',[ROOT/'.tools/pyosmium/bin/python','scripts/implementation/scale_job_fixtures.py','--kind','search','--places','2','--output',fixture]);oracle=json.loads((fixture/'oracle.json').read_text())
  digest=sha(fixture/'network.osm.pbf');uri='data/originals/sha256/'+digest[:2]+'/'+digest+'/original';target=fixture/uri;target.parent.mkdir(parents=True);shutil.copyfile(fixture/'network.osm.pbf',target)
  (fixture/'manifest.json').write_text(json.dumps(dict(schema_version=1,source_id='owned-active-search-candidate',record_kind='original',sha256=digest,bytes=target.stat().st_size,original_object_uri=uri,crs_declared='EPSG:4326',synthetic=True,acquisition_status='acquired',availability_gate='passed')))
  shutil.copyfile(ROOT/'config/osm-regional-budget.json',fixture/'budget.json')
  prep='maps-search-prep-'+secrets.token_hex(5);owned.append(prep)
  common=['docker','run','--name',prep,'--label',label+'='+stamp,'--platform','linux/arm64','--pull','never','--network','none','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64']
  for p,target in [(runtime/'maps-osm-stream','/maps-osm-stream'),(fixture,'/fixture')]:common+=['--mount','type=bind,src='+str(p)+',dst='+target+',readonly']
  common+=['--mount','type=bind,src='+str(prepared)+',dst=/prepared','--entrypoint','/maps-osm-stream',IMAGE,'--root','/fixture','--manifest','manifest.json','--budget','budget.json','--output-root','/prepared','--release',release];call('prepare',common)
  prepared_hashes={str(p.relative_to(prepared)):sha(p) for p in prepared.rglob('*') if p.is_file()}
  engine=fixture/'engine';engine.mkdir()
  for filename in ['job-native.sh','job-check.py']:shutil.copyfile(ROOT/'scripts/searchindex'/filename,engine/filename)
  raw=call('binary-pins',['docker','run','--rm','--platform','linux/arm64','--pull','never','--network','none','--memory','128m','--entrypoint','python3',IMAGE,'-c',"import pathlib,shutil,hashlib,json;print(json.dumps({n:hashlib.sha256(pathlib.Path(shutil.which(n)).read_bytes()).hexdigest() for n in ['bash','nominatim','pg_dump']}))"])
  policy=dict(version='nominatim-regional-job-v1',engine_image=IMAGE,binaries_sha256=json.loads(raw),disk_bytes=1<<30,max_files=4096,attempts=4,timeout_seconds=180,id_table_size=0,search=dict(runtime_files=16384,resources_sha256={p.name:sha(p) for p in engine.iterdir()},canaries=oracle['canaries']))
  (fixture/'policy.json').write_text(json.dumps(policy,sort_keys=True))
  volume='maps-search-recovery-'+secrets.token_hex(5);volumes.append(volume);call('volume',['docker','volume','create','--label',label+'='+stamp,volume])
  watch=threading.Thread(target=watcher);watch.start();probe('before_faults')
  name,argv=worker('killed');live=subprocess.Popen(argv,cwd=ROOT,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
  check="from pathlib import Path;import time,json\nfor _ in range(300):\n rows=[]\n for p in Path('/proc').glob('[0-9]*/cmdline'):\n  try:\n   args=p.read_bytes().split(b'\\0')\n   if any(v.endswith(b'nominatim') for v in args[:2]) and b'import' in args:rows.append(int(p.parent.name))\n  except OSError:pass\n if rows:print(json.dumps({'native_import_observed':True}));break\n time.sleep(.05)\nelse:raise RuntimeError('native_import_not_observed')"
  for _ in range(100):
   r=run(['docker','inspect',name],cwd=ROOT,timeout=3)
   if r.returncode==0:break
   time.sleep(.02)
  call('native-import-observed',['docker','exec',name,'python3','-c',check],30)
  owner=call('kill-owner',['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',name]).strip()
  if owner!=stamp:raise ValueError('candidate_owner_mismatch')
  call('kill',['docker','kill','--signal','KILL',name]);stdout,stderr=live.communicate(timeout=15)
  (out/'killed.stdout').write_text(stdout);(out/'killed.stderr').write_text(stderr)
  if live.returncode!=137 or (jobs/release/'build.json').exists():raise ValueError('candidate_kill_not_observed')
  interrupted={str(p.relative_to(jobs)):sha(p) for p in jobs.rglob('*') if p.is_file()};probe('after_kill')
  name,argv=worker('resume',True);raw=call('resume',argv,180);result=json.loads(raw)['result']
  if result['attempt']!=2 or result['status']!='built' or any(sha(jobs/n)!=h for n,h in interrupted.items()):raise ValueError('fresh_attempt_resume_failed')
  proof=json.loads((jobs/release/'attempt-002/native-proof.json').read_text())
  if not proof['read_only'] or proof['canaries_passed']!=2:raise ValueError('fresh_native_QA_failed')
  probe('after_fresh_QA')
  name,argv=worker('enospc',diskfull=True);raw=call('actual-enospc',argv,60,expected=1)
  if (scratch/release/'build.json').exists():raise ValueError('scratch_failure_sealed')
  archive=scratch/'native-failure.tgz'
  if not archive.is_file() or archive.stat().st_size>32<<20:raise ValueError('failed_native_archive_missing_or_oversized')
  shutil.copyfile(archive,out/'enospc-native.tgz')
  with tarfile.open(archive) as archived:
   logs=[member for member in archived.getmembers() if member.isfile() and member.name.endswith('.log') and member.size<1<<20]
   if not any(b'No space left on device' in archived.extractfile(member).read() for member in logs):raise ValueError('actual_ENOSPC_not_observed')
  probe('after_enospc')
  if get('/_fixture/user-state')[0]!=user_before or get(a.base+'v1/context')[0]['release']!=pin['release']:raise ValueError('acknowledged_user_state_or_publication_changed')
  if not report['observations'] or report['errors']:raise ValueError('continuous_serving_failed')
  if prepared_hashes!={str(p.relative_to(prepared)):sha(p) for p in prepared.rglob('*') if p.is_file()}:raise ValueError('prepared_inputs_changed')
  report.update(status='passed',prepared_inputs_unchanged=True,actual_native_import_killed=True,checkpoint_new_attempt=2,failed_attempt_preserved=True,actual_scratch_enospc=True,new_candidate_QA=proof,candidate_never_activated=True)
 except Exception as error:
  report['errors'].append(str(error) if isinstance(error,ValueError) and str(error).replace('_','').replace(':','').replace('-','').isalnum() else type(error).__name__)
 finally:
  stop.set()
  if watch:watch.join(timeout=8)
  if live and live.poll() is None:
   live.terminate()
   try:live.communicate(timeout=5)
   except subprocess.TimeoutExpired:live.kill();live.communicate(timeout=5)
  # Preserve the interrupted first DB attempt before removing its volume.
  if volumes:
   archive=out/'failed-native.tgz'
   try:call('retain-interrupted-native',['docker','run','--rm','--platform','linux/arm64','--pull','never','--network','none','--memory','128m','--mount','type=volume,src='+volumes[0]+',dst=/native,readonly','--mount','type=bind,src='+str(out)+',dst=/evidence','--entrypoint','/bin/bash',IMAGE,'-c','tar -czf /evidence/failed-native.tgz -C /native attempt-001'],60)
   except Exception:report['errors'].append('interrupted_native_retention_failed')
  for name in reversed(owned):
   owner=run(['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',name],cwd=ROOT,timeout=10)
   if owner.returncode==0 and owner.stdout.strip()==stamp:call('cleanup-'+name,['docker','rm','--force',name])
  if not report['errors']:
   for volume in volumes:
    owner=call('volume-owner',['docker','volume','inspect','--format','{{index .Labels "'+label+'"}}',volume]).strip()
    if owner!=stamp:raise ValueError('volume_owner_mismatch')
    call('remove-volume',['docker','volume','rm',volume])
  if 'before' in locals():report['preexisting_preserved']=set(before)<=set(call('after',['docker','ps','--all','--quiet','--no-trunc']).splitlines())
  if report['errors'] or not report.get('preexisting_preserved'):report['status']='failed'
  report['runtime_directory']=str(runtime.relative_to(ROOT))
  report['inputs_unchanged']=all((ROOT/n).is_file() and sha(ROOT/n)==h for n,h in report['inputs_sha256'].items())
  if not report['inputs_unchanged']:report['status']='failed';report['errors'].append('inputs_changed')
  report['retained_files_sha256']={str(p.relative_to(runtime)):sha(p) for p in runtime.rglob('*') if p.is_file()}
  if report['status']=='passed':
   removed=[]
   for name in ['maps-engine-build','maps-osm-stream']:
    path=runtime/name;digest=report['retained_files_sha256'][name]
    if path.is_symlink() or path.stat().st_nlink!=1 or sha(path)!=digest:raise ValueError('scratch_identity_changed')
   for name in ['maps-engine-build','maps-osm-stream']:
    (runtime/name).unlink();removed.append(dict(path=str((runtime/name).relative_to(ROOT)),sha256=report['retained_files_sha256'].pop(name)))
   report['successful_scratch_cleanup']=dict(operation='search_recovery_fixture_cleanup',stage='verified_executables',run_id=stamp,error_kind='none',removed=removed)
  report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'}
  (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
  print(json.dumps(dict(status=report['status'],report=str((out/'report.json').relative_to(ROOT)),observations=len(report['observations']),errors=report['errors'])),flush=True)
 return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

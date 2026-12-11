#!/usr/bin/env python3
"""Regional inactive PostGIS staging with exact retained projection reuse."""
from pathlib import Path
import datetime as dt,hashlib,json,os,secrets,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from fixture_diagnostics import stage_event

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):h.update(b)
 return h.hexdigest()

def main():
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P04/osm-staging-runs'/rid;out.mkdir(parents=True)
 runtime=ROOT/'.tools/P04/osm-staging'/rid;private=runtime/'private';private.mkdir(parents=True,mode=0o700);fixture=out/'fixtures';fixture.mkdir()
 project='maps-osm-stage-'+secrets.token_hex(5);client=project+'-client';label='mapsservice.osm-stage.run';started=False;client_started=False
 passwords={n:secrets.token_hex(32) for n in ['operator','ingest']}
 go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOMAXPROCS='4')
 for k in list(env):
  if k.startswith(('MAPS_','COMPOSE_')):env.pop(k)
 paths=[Path(__file__),ROOT/'Makefile',ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/osm-staging-budget.json',ROOT/'config/toolchain/stack-images.json',ROOT/'deploy/compose.json',ROOT/'scripts/implementation/fixture_diagnostics.py',ROOT/'docs/development/OSM-STAGING.md']
 paths += [p for d in ['internal/osmstaging','internal/ingestion','internal/nativeosm','internal/platform/database','cmd/maps-osm-stage'] for p in (ROOT/d).rglob('*') if p.suffix in {'.go','.sql','.proto'}]
 report=dict(status='running',errors=[],commands=[],cases_passed=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},production_ready=False,scope='Regional inactive PostGIS staging, exact immutable projection reuse, atomic SQL chunks/checkpoints, actual process kill/resume, exact payload/geometry, quota rollback, cancellation/ownership/retry and least privilege. No source admission, national/engine build, publication, browser, operator/device or production acceptance.')
 for p in paths:
  q=out/'sources'/(str(p.relative_to(ROOT))+'.snapshot');q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(p.read_bytes())
 def save():
  report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p!=out/'report.json'};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 def call(name,argv,required=True,timeout=180,custom=None):
  clock=time.monotonic();stage_event(out,rid,name,'started',operation='osm_staging_verification')
  try:p=subprocess.run(argv,cwd=ROOT,env=custom or env,capture_output=True,text=True,timeout=timeout);stdout,stderr,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as e:stdout=e.stdout or b'';stderr=e.stderr or b'';stdout=stdout.decode() if isinstance(stdout,bytes) else stdout;stderr=stderr.decode() if isinstance(stderr,bytes) else stderr;code=124
  for password in passwords.values():stdout=stdout.replace(password,'[REDACTED]');stderr=stderr.replace(password,'[REDACTED]')
  (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr);elapsed=time.monotonic()-clock
  report['commands'].append(dict(name=name,argv=argv,exit_code=code,elapsed_seconds=elapsed));stage_event(out,rid,name,'completed',operation='osm_staging_verification',elapsed_seconds=elapsed,exit_code=code,error_kind='none' if code==0 else 'command_failed');save()
  if required and code:raise ValueError(name+' failed; retained output')
  return stdout,code
 base=['docker','compose','--project-name',project,'--file',str(out/'compose.json'),'--env-file',str(runtime/'compose.env')]
 clock=time.monotonic()
 try:
  endpoint,_=call('local-context',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('owned local Docker context required')
  prior=ROOT/'evidence/P04/pbf-stream-runs/20261025T114315.812848Z/report.json';doc=json.loads(prior.read_text())
  if doc['status']!='passed' or doc['errors']:raise ValueError('unpassed projection prerequisite')
  reuse={}
  # Reuse only immutable build artifacts and the source closure that built them.
  # This staging session adds new files; existing processing source must match.
  for n,h in doc['inputs_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('projection prerequisite input drift '+n)
   reuse[n]=h
  for n,h in doc['artifacts_sha256'].items():
   if n.startswith(('bundles/','projections/','fixtures/oracle.json')):
    p=prior.parent/n
    if sha(p)!=h:raise ValueError('projection prerequisite artifact drift '+n)
    report['inputs_sha256'][str(p.relative_to(ROOT))]=h
  report['inputs_sha256'][str(prior.relative_to(ROOT))]=sha(prior);report['projection_reuse']=dict(report=str(prior.relative_to(ROOT)),verified_source_inputs_sha256=reuse)
  (out/'projection-reuse.json').write_text(json.dumps(report['projection_reuse'],indent=2)+'\n')
  (fixture/'oracle.json').write_bytes((prior.parent/'fixtures/oracle.json').read_bytes())
  invalid=fixture/'invalid/00000000-0000-4000-8000-000000000441';shutil.copytree(prior.parent/'projections'/invalid.name,invalid)
  features=invalid/'features.ndjson';body=features.read_bytes();line,rest=body.split(b'\n',1);v=json.loads(line);v['geometry']['coordinates'][1]=100
  features.write_bytes(json.dumps(v,separators=(',',':')).encode()+b'\n'+rest)
  manifest=json.loads((invalid/'projection.json').read_text());manifest['artifacts']['features.ndjson']=dict(bytes=features.stat().st_size,sha256=sha(features));(invalid/'projection.json').write_text(json.dumps(manifest))
  metrics=out/'metrics';metrics.mkdir()
  (fixture/'worker.sh').write_text('/staging.test -test.v -test.run ^TestNativeRegionalStaging$ -test.timeout 250s\nresult=$?\ncat /sys/fs/cgroup/memory.peak > /metrics/native.peak\nexit \"$result\"\n')
  budget=json.loads((ROOT/'config/osm-staging-budget.json').read_text())
  for name,change in [('budget',{}),('row-quota',dict(rows=120001)),('storage-quota',dict(storage_bytes=1)),('changed-budget',dict(timeout_seconds=119))]:
   (fixture/(name+'.json')).write_text(json.dumps({**budget,**change},indent=2)+'\n')
  pins=json.loads((ROOT/'config/toolchain/stack-images.json').read_text());image=pins['postgis']
  (private/'database_password').write_text(passwords['operator']+'\n');(private/'database_password').chmod(0o444)
  for n,password in passwords.items():
   user='maps_bootstrap' if n=='operator' else 'fixture_ingest'
   (private/(n+'_dsn')).write_text('postgres://'+user+':'+password+'@database:5432/maps?sslmode=disable\n');(private/(n+'_dsn')).chmod(0o400)
  compose=json.loads((ROOT/'deploy/compose.json').read_text());compose['services']={'database':compose['services']['database']};compose['services']['database']['labels']={label:rid};compose['secrets']={'database_password':compose['secrets']['database_password']};compose['networks']={'data':dict(internal=True,labels={label:rid})};compose['volumes']['database']['labels']={label:rid}
  (out/'compose.json').write_text(json.dumps(compose,indent=2)+'\n');(runtime/'compose.env').write_text('MAPS_RUNTIME_DIR='+str(runtime)+'\nMAPS_POSTGIS_IMAGE='+image+'\n')
  call('unit-race',[go,'test','-race','-count=1','-json','./internal/osmstaging','./internal/ingestion','./cmd/maps-osm-stage','./internal/platform/database'])
  call('vet',[go,'vet','./internal/osmstaging','./internal/ingestion','./cmd/maps-osm-stage','./internal/platform/database'])
  native=dict(env,GOOS='linux',GOARCH='arm64',CGO_ENABLED='0')
  call('build-native',[go,'test','-tags','integration','-c','-o',str(runtime/'staging.test'),'./internal/osmstaging'],custom=native)
  call('build-cli',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-osm-stage'),'./cmd/maps-osm-stage'],custom=native)
  report['binary_sha256']={n:sha(runtime/n) for n in ['staging.test','maps-osm-stage']};started=True;call('start-db',base+['up','--detach','--wait','--wait-timeout','70'],timeout=100)
  argv=['docker','run','--name',client,'--label',label+'='+rid,'--platform','linux/arm64','--pull','never','--network',project+'_data','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=8m','-e','GOMEMLIMIT=192MiB','-e','MAPS_INGEST_FIXTURE=owned-disposable']
  for src,dst in [(runtime/'staging.test','/staging.test'),(runtime/'maps-osm-stage','/maps-osm-stage'),(private,'/secrets'),(fixture,'/fixture'),(prior.parent/'bundles','/prepared'),(prior.parent/'projections','/projection')]:argv+=['--mount','type=bind,src='+str(src)+',dst='+dst+',readonly']
  argv += ['--mount','type=bind,src='+str(metrics)+',dst=/metrics']
  client_started=True;output,_=call('native-integration',argv+['--entrypoint','/bin/sh',image,'/fixture/worker.sh'],timeout=265)
  report['worker_memory_peak_bytes']=int((metrics/'native.peak').read_text())
  if report['worker_memory_peak_bytes']>256<<20:raise ValueError('worker memory cap')
  cases=['InvalidGeometryAtomicRefusal','QuotaRollbackAndIncompleteIsolation','CrossProcessOwnershipAndCancellation','ActualProcessKillResumeAndFresh','CompletedRetryAndCommitAcknowledgement','ActualBengaluruAndLeastPrivilege']
  if any('--- PASS: TestNativeRegionalStaging/'+n+' (' not in output for n in cases):raise ValueError('incomplete native inventory')
  report['cases_passed']=cases
  call('native-memory',['docker','inspect','--format','{{json .State}}',client]);call('db-version',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c','SELECT version(); SELECT public.PostGIS_Full_Version();'])
  # Real database process restart, followed by exact row/checkpoint counts and a
  # new CLI retry, rather than an in-memory or same-connection recovery claim.
  hash_sql="SELECT release_id,md5(string_agg(raw_line,'' ORDER BY ordinal)),md5(string_agg(COALESCE(encode(public.ST_AsEWKB(canonical),'hex'),'null'),'' ORDER BY ordinal)) FROM ingest.osm_regional_features GROUP BY release_id ORDER BY release_id"
  hashes,_=call('pre-restart-hashes',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c',hash_sql])
  call('database-restart',base+['restart','database']);call('database-ready',base+['up','--detach','--wait','--wait-timeout','70'])
  check="SELECT count(*),sum(committed_features),bool_and(complete AND NOT production_admitted) FROM ingest.osm_regional_jobs; SELECT count(*) FROM ingest.osm_regional_completed;"
  output,_=call('restart-counts',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c',check])
  actual_features=sum(1 for _ in (prior.parent/'projections/00000000-0000-4000-8000-000000000443/features.ndjson').open());total=240004+actual_features
  if output.strip()!=f'3|{total}|t\n{total}':raise ValueError('restart lost rows or completed status')
  after,_=call('post-restart-hashes',base+['exec','--no-TTY','database','psql','-U','maps_bootstrap','-d','maps','-At','-c',hash_sql])
  if after!=hashes:raise ValueError('restart changed payload or canonical geometry')
  report['cases_passed'].append('actual_database_restart_exact_payload_geometry_and_checkpoint')
  if any(sha(ROOT/n)!=h for n,h in report['inputs_sha256'].items()):raise ValueError('input drift during run')
 except Exception as e:report['errors'].append(type(e).__name__+': '+str(e))
 finally:
  if client_started:
   owner,code=call('client-owner',['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',client],required=False)
   if code==0 and owner.strip()==rid:call('cleanup-client',['docker','rm','--force',client],required=False)
  if started:
   call('database-logs',base+['logs','--no-color','--tail','60'],required=False);owner,code=call('volume-owner',['docker','volume','inspect','--format','{{index .Labels "'+label+'"}}',project+'_database'],required=False)
   if code==0 and owner.strip()==rid:call('cleanup-stack',base+['down','--volumes'],required=False)
   else:report['errors'].append('volume ownership unverified')
  report.update(status='failed' if report['errors'] else 'passed',elapsed_seconds=time.monotonic()-clock);save()
 print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())

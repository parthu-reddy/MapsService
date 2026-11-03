#!/usr/bin/env python3
"""Bounded real PostGIS/Valhalla proof of inactive routing coverage."""
from pathlib import Path
import argparse,datetime as dt,hashlib,io,json,os,secrets,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
sys.path.insert(0,str(ROOT/'scripts/testing'))
from go_closure import project_inputs
sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest
from fixtures import make

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def retire_successful_builds(report,runtime):
 # Failed/changed builds remain diagnostic artifacts; successful executables
 # have no role in the immutable graph/corpus reuse key.
 if report.get('status')!='passed' or report.get('errors'):return
 names=['maps-graph','maps-graph-host','routing.test'];removed=[]
 for name in names:
  p=runtime/name
  if p.is_symlink() or not p.is_file() or p.stat().st_nlink!=1 or sha(p)!=report['binary_sha256'][name]:raise ValueError('successful_build_identity_changed')
 for name in names:
  (runtime/name).unlink();removed.append(dict(path=str((runtime/name).relative_to(ROOT)),sha256=report['binary_sha256'][name]))
 report['successful_scratch_cleanup']=dict(operation='profile_fixture_cleanup',stage='verified_executables',error_kind='none',removed=removed)

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--temporal',action='store_true',help='include tiny authored timezone/conditional boundary and public static-only contract');options=ap.parse_args()
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P09/profile-runs'/stamp;runtime=ROOT/'.tools/P09/profiles'/stamp
 run.mkdir(parents=True);runtime.mkdir(parents=True);results=run/'results';results.mkdir();private=runtime/'private';private.mkdir(mode=0o700)
 prefix='maps-profiles-'+secrets.token_hex(5);label='mapsservice.profiles.run='+stamp;network=prefix+'-net';owned=[]
 passwords={n:secrets.token_hex(32) for n in ['operator','spatial']}
 go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
 native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
 image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64'];dbimage=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis']
 paths=[ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/testing/go_closure.py',Path(__file__),ROOT/'scripts/routingprofiles/fixtures.py',ROOT/'scripts/routingprofiles/check-schema.mjs',ROOT/'contracts/openapi/routing-profile-candidate-v1.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'apps/web/package.json',ROOT/'apps/web/package-lock.json',ROOT/'tools/source_intake.py',ROOT/'tests/fixtures/osm/config.json',ROOT/'experiments/P02/routing/fixtures/network.osm']
 for folder in ['internal/routing','internal/routinggraph','internal/releasegraph','internal/releasepool','internal/releases','internal/ingestion','internal/platform/database','internal/platform/server','internal/platform/httpapi','cmd/maps-graph']:
  paths.extend(p for p in (ROOT/folder).rglob('*') if p.suffix in {'.go','.sql'})
 paths.extend((ROOT/'tests/fixtures/ingestion/postal').glob('*.json'))
 paths += [ROOT/'scripts/roadnative/enumerate.py',ROOT/'tools/native-road-inventory/main.cc',ROOT/'evidence/P10/native-sdk-build/20261026T113052.826930Z/report.json']
 if options.temporal:paths.append(ROOT/'scripts/routingprofiles/temporal.py')
 paths=sorted(set(paths+project_inputs(ROOT,go,env,['./internal/routing','./cmd/maps-graph'])))
 report=dict(status='in_progress',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],cases_passed=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},engine_image=image,database_image=dbimage,scope='Fresh owned inactive four-mode legality corpus, guarded native directed walks, actual P04/PostGIS product coverage and first-party HTTPS candidate API on self-authored OSM. It additionally exercises the unmounted P13 release-graph adapter against the same live graph/coverage/profile certificate. No actual-source, mounted product, browser or production acceptance.',production_ready=False)
 def call(name,argv,timeout=120,required=True,custom=None):
  start=dt.datetime.now(dt.timezone.utc).isoformat()
  try:
   if name=='native-https':
    stdout=run/'native.live.stdout';stderr=run/'native.live.stderr';completed=set()
    with stdout.open('w') as out_file,stderr.open('w') as err_file:
     process=subprocess.Popen(argv,cwd=ROOT,env=custom or env,text=True,stdout=out_file,stderr=err_file);limit=time.monotonic()+timeout
     while process.poll() is None and time.monotonic()<limit:
      for action in ['database-down','database-up']:
       if action not in completed and (results/(action+'.request')).exists():
        call('control-'+action,['docker','stop','--time','1',prefix+'-db'] if action.endswith('down') else ['docker','start',prefix+'-db'],timeout=20)
        if action.endswith('up'):
         call('control-database-ready',['docker','exec',prefix+'-db','sh','-c','for i in $(seq 1 40); do pg_isready -h 127.0.0.1 -U maps_bootstrap -d maps && exit 0; sleep 0.2; done; exit 1'],timeout=15)
        (results/(action+'.done')).write_text('completed');completed.add(action)
      time.sleep(.05)
     if process.poll() is None:process.kill();process.wait();raise subprocess.TimeoutExpired(argv,timeout)
     code=process.returncode
    out,err=stdout.read_text(),stderr.read_text();report['dependency_controls']=sorted(completed)
   else:
    p=owned_run(argv,cwd=ROOT,env=custom or env,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as e:out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out;err='bounded command timeout';code=124
  for pw in passwords.values():out=out.replace(pw,'[REDACTED]');err=err.replace(pw,'[REDACTED]')
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);report['commands'].append(dict(name=name,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  if code and required:raise ValueError(name+' failed; retained logs')
  return out,code
 def common(name,net='none',memory='512m',platform='linux/arm64'):
  owned.append(('container',name));return ['docker','run','--name',name,'--label',label,'--platform',platform,'--pull','never','--network',net,'--memory',memory,'--memory-swap',memory,'--cpus','1','--pids-limit','256','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=32m']
 install_cancellation()
 try:
  endpoint,_=call('docker-context',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local Unix Docker required')
  call('unit-race',[go,'test','-race','-count=1','-timeout=45s','-json','./internal/routing','./internal/routinggraph'])
  call('vet',[go,'vet','-tags','integration','./internal/routing'])
  call('host-graph',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-graph-host'),'./cmd/maps-graph'])
  call('native-graph',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-graph'),'./cmd/maps-graph'],custom=native)
  call('native-test',[go,'test','-tags','integration','-c','-o',str(runtime/'routing.test'),'./internal/routing'],custom=native)
  # Separate new acquisition and graph. Previous W01 snapshots are never edited.
  acquired=runtime/'acquired';acquired.mkdir();graph=runtime/'g4';graph.mkdir()
  preference_oracles=[]
  xml,corpus=make(preference_oracles)
  if options.temporal:
   from temporal import extend
   xml=extend(xml)
  (runtime/'preferences.json').write_text(json.dumps(preference_oracles,indent=2)+'\n');(runtime/'corpus.json').write_text(json.dumps(corpus,indent=2)+'\n')
  _,manifest_path=ingest(acquired,dict(source_id='synthetic-profile-legality',synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(xml))
  (acquired/'full-source-manifest.json').write_bytes(manifest_path.read_bytes())
  full=json.loads(manifest_path.read_text());minimal={k:full[k] for k in ['schema_version','source_id','record_kind','sha256','bytes','original_object_uri','crs_declared','synthetic','acquisition_status','availability_gate']}
  (acquired/'manifest.json').write_text(json.dumps(minimal)+'\n');(acquired/'osm-config.json').write_bytes((ROOT/'tests/fixtures/osm/config.json').read_bytes())
  profile=dict(version='auto-smoke-v1',locations=[dict(lon=77.592,lat=12.97),dict(lon=77.608,lat=12.97)],use_highways=.5,min_metres=1732,max_metres=1738)
  (acquired/'profile.json').write_text(json.dumps(profile,sort_keys=True)+'\n')
  call('prepare',[str(runtime/'maps-graph-host'),'prepare','--root',str(graph),'--acquired-root',str(acquired),'--manifest','manifest.json','--osm-config','osm-config.json','--profile','profile.json'])
  converter="import osmium,sys;w=osmium.SimpleWriter(sys.argv[2]);[(w.add(x)) for x in osmium.FileProcessor(sys.argv[1])];w.close()"
  call('convert',[str(ROOT/'.tools/pyosmium/bin/python'),'-c',converter,str(graph/'source.osm'),str(graph/'network.osm.pbf')])
  configdir=runtime/'config';configdir.mkdir()
  raw,_=call('config',common(prefix+'-config')+['--mount','type=bind,src='+str(configdir)+',dst=/data',image,'valhalla_build_config','--mjolnir-tile-dir','/data/tiles','--mjolnir-concurrency','1'])
  cfg=json.loads(raw);cfg['mjolnir'].update(tile_extract='',traffic_extract='',id_table_size=1000);cfg['service_limits']['status']['allow_verbose']=True
  # The tiny authored components intentionally lack the large connectivity
  # colour grid. Let actual pathfinding establish disconnection (native 442).
  cfg['loki']['use_connectivity']=False
  if options.temporal:
   zones=runtime/'zones';zones.mkdir()
   call('synthetic-timezone',common(prefix+'-timezone',memory='256m')+['--mount','type=bind,src='+str(zones)+',dst=/zones','--mount','type=bind,src='+str(ROOT/'scripts/routingprofiles/temporal.py')+',dst=/temporal.py,readonly',image,'python3','/temporal.py','/zones/timezones.sqlite'])
   cfg['mjolnir']['timezone']='/zones/timezones.sqlite'
  (graph/'valhalla.json').write_text(json.dumps(cfg,sort_keys=True,indent=2)+'\n')
  build="import subprocess,pathlib,json,sys;code=subprocess.call(['valhalla_build_tiles','-c','/data/valhalla.json','/data/network.osm.pbf']);print(json.dumps({'build_cgroup_peak_bytes':int(pathlib.Path('/sys/fs/cgroup/memory.peak').read_text()),'cap_bytes':805306368}));sys.exit(code)"
  call('build',common(prefix+'-build',memory='768m')+['--mount','type=bind,src='+str(graph)+',dst=/data',*(['--mount','type=bind,src='+str(zones)+',dst=/zones,readonly'] if options.temporal else []),image,'python3','-c',build],timeout=150)
  if options.temporal:
   shutil.copyfile(graph/'valhalla.json',runtime/'valhalla-build.json')
   cfg['mjolnir']['timezone']='';(graph/'valhalla.json').write_text(json.dumps(cfg,sort_keys=True,indent=2)+'\n')
  call('seal',[str(runtime/'maps-graph-host'),'seal','--root',str(graph)])
  call('verify',[str(runtime/'maps-graph-host'),'verify','--root',str(graph)])
  coverage=runtime/'coverage';coverage.mkdir()
  body=dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(region_id='owned-profile-product',country_iso='IN',purpose='product_supported'),geometry=dict(type='Polygon',coordinates=[[[77.58,12.94],[77.84,12.94],[77.84,13.13],[77.58,13.13],[77.58,12.94]]]))])
  for role in ['directory','boundaries','coverage']:
   data=(json.dumps(body)+'\n').encode() if role=='coverage' else (ROOT/'tests/fixtures/ingestion/postal'/(role+'.json')).read_bytes()
   _,mp=ingest(coverage,dict(source_id='synthetic-profile-'+role,synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(data));(coverage/(role+'-manifest.json')).write_bytes(mp.read_bytes())
  (private/'database_password').write_text(passwords['operator']+'\n');(private/'database_password').chmod(0o444)
  for name,user in [('operator','maps_bootstrap'),('spatial','fixture_spatial')]:
   (private/(name+'_dsn')).write_text('postgres://'+user+':'+passwords[name]+'@'+prefix+'-db:5432/maps?sslmode=disable\n');(private/(name+'_dsn')).chmod(0o400)
  call('network' ,['docker','network','create','--internal','--label',label,network]);owned.append(('network',network))
  # Dedicated labelled volume survives the owned stop/restart, then is removed.
  call('database-volume',['docker','volume','create','--label',label,prefix+'-data']);owned.append(('volume',prefix+'-data'))
  dbargs=common(prefix+'-db',network,'768m','linux/arm64');dbargs.remove('--cap-drop');dbargs.remove('ALL')
  enum_out,_=call('native-inventory',['python3','scripts/roadnative/enumerate.py','--graph',str(graph),'--tool-receipt','evidence/P10/native-sdk-build/20261026T113052.826930Z/report.json'],timeout=90)
  enum_report=ROOT/json.loads(enum_out.splitlines()[-1])['evidence']
  enum_data=json.loads(enum_report.read_text())
  if enum_data.get('status')!='passed' or enum_data.get('errors'):raise ValueError('native inventory missing')
  inventory=runtime/'inventory';inventory.mkdir()
  for n in ['inventory.json','seal.json']:shutil.copyfile(enum_report.parent/n,inventory/n)
  report['native_inventory_report']=str(enum_report.relative_to(ROOT))
  call('database',dbargs+['--detach','--mount','type=volume,src='+prefix+'-data,dst=/var/lib/postgresql','--tmpfs','/var/run/postgresql:rw,size=8m','--env','POSTGRES_DB=maps','--env','POSTGRES_USER=maps_bootstrap','--env','POSTGRES_PASSWORD_FILE=/run/secrets/database_password','--mount','type=bind,src='+str(private/'database_password')+',dst=/run/secrets/database_password,readonly',dbimage])
  call('serve',common(prefix+'-g4',network)+['--detach','--env','TZ=UTC','--mount','type=bind,src='+str(graph)+',dst=/data,readonly','--mount','type=bind,src='+str(runtime/'maps-graph')+',dst=/maps-graph,readonly',image,'/maps-graph','serve','--root','/data','--listen','0.0.0.0:8792'])
  wait="import urllib.request,time,socket,sys;\nfor i in range(60):\n try:\n  urllib.request.urlopen('http://'+sys.argv[1]+':8792/readyz',timeout=3).close();s=socket.create_connection((sys.argv[2],5432),timeout=2);s.close();break\n except OSError:time.sleep(.3)\nelse:raise RuntimeError('owned dependencies not ready')"
  call('wait',['docker','run','--rm','--network',network,'--memory','128m',image,'python3','-c',wait,prefix+'-g4',prefix+'-db'])
  if options.temporal:
   call('serve-temporal-other-zone',common(prefix+'-time',network)+['--detach','--env','TZ=Pacific/Honolulu','--mount','type=bind,src='+str(graph)+',dst=/data,readonly','--mount','type=bind,src='+str(runtime/'maps-graph')+',dst=/maps-graph,readonly',image,'/maps-graph','serve','--root','/data','--listen','0.0.0.0:8792'])
   call('wait-temporal-other-zone',['docker','run','--rm','--network',network,'--memory','128m',image,'python3','-c',wait,prefix+'-time',prefix+'-db'])
  args=common(prefix+'-test',network,'256m')+(['--env','MAPS_TEMPORAL_FIXTURE=owned-disposable'] if options.temporal else [])+['--env','MAPS_PROFILE_FIXTURE=owned-disposable','--env','MAPS_ROUTE_PREFIX='+prefix,'--mount','type=bind,src='+str(runtime)+',dst=/fixtures,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(results)+',dst=/results','--mount','type=bind,src='+str(runtime/'routing.test')+',dst=/routing.test,readonly',image,'/routing.test','-test.v','-test.run','^TestNativeProfileLegality$','-test.timeout','100s']
  raw,_=call('native-https',args,timeout=115)
  proof=json.loads((results/'legality.json').read_text())
  if not proof['passed'] or len(proof['observations'])<40:raise ValueError('native legality incomplete')
  native_log=(run/'native.live.stdout').read_text()
  if '--- PASS: TestNativeProfileLegality/P13ReleaseGraphAdapterBindsLiveCandidate' not in native_log:raise ValueError('native release graph adapter incomplete')
  report['cases_passed']=[row['case'] for row in proof['observations'] if row['passed']]
  report['profile_gate']=proof['profile_gate'];report['corpus_cases']=len(proof['observations'])
  if '--- PASS: TestNativeProfileLegality/StrongestPreferencesRespectNativeSourceLegality' not in native_log:raise ValueError('native hard-versus-soft policy incomplete')
  report['release_graph_adapter']=dict(result='passed',test='TestNativeProfileLegality/P13ReleaseGraphAdapterBindsLiveCandidate',scope='Actual Valhalla/PostGIS/profile-corpus candidate handler through the bounded graph adapter. It is not tile/search/browser/product composition.')
  if options.temporal:
   report['temporal']=json.loads((results/'temporal.json').read_text())
   if report['temporal']['status']!='passed':raise ValueError('temporal assertions incomplete')
  schema=runtime/'schema';schema.mkdir()
  for name in ['package.json','package-lock.json']:shutil.copyfile(ROOT/'apps/web'/name,schema/name)
  call('schema-locked-dependencies',['npm','--prefix',str(schema),'ci','--ignore-scripts','--no-audit','--no-fund','--cache',str(ROOT/'.tools/npm-cache')],timeout=120)
  call('schema',['node','scripts/routingprofiles/check-schema.mjs',str(results/'http.jsonl'),str(schema/'package.json')])
  report['https_observations']=len((results/'http.jsonl').read_text().splitlines())
  report['candidate_files_sha256']={str(p.relative_to(runtime)):sha(p) for p in [*graph.rglob('*'),runtime/'corpus.json',runtime/'preferences.json',*inventory.rglob('*'),*acquired.rglob('*'),*coverage.rglob('*'),schema/'package.json',schema/'package-lock.json'] if p.is_file()}
  if options.temporal:
   report['candidate_files_sha256'].update({str(p.relative_to(runtime)):sha(p) for p in [runtime/'valhalla-build.json',runtime/'zones/timezones.sqlite']})
  report['runtime_directory']=str(runtime.relative_to(ROOT));report['binary_sha256']={n:sha(runtime/n) for n in ['maps-graph','maps-graph-host','routing.test']};report['status']='passed'
 except Exception as e:report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
 finally:
  for kind,name in reversed(owned):
   fmt='{{index .Config.Labels "mapsservice.profiles.run"}}' if kind=='container' else '{{index .Labels "mapsservice.profiles.run"}}';owner,code=call('owner-'+name,['docker',kind,'inspect','--format',fmt,name],required=False)
   if code or owner.strip()!=stamp:report['errors'].append('cleanup owner mismatch '+name);continue
   if kind=='container':call('logs-'+name,['docker','logs','--tail','60',name],required=False);call('resources-'+name,['docker','stats','--no-stream','--format','{{json .}}',name],required=False)
   _,code=call('cleanup-'+name,['docker','rm','--force',name] if kind=='container' else ['docker',kind,'rm',name],required=False)
   if code:report['errors'].append('owned cleanup failed '+name)
  for folder in ['internal/routing','internal/routinggraph','internal/releasegraph','internal/releasepool','internal/releases']:
   current={str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob('*.go')}
   if current!={n for n in report['inputs_sha256'] if n.startswith(folder+'/') and n.endswith('.go')}:report['errors'].append('compiled input inventory changed '+folder)
  if report['inputs_sha256']!={str(p.relative_to(ROOT)):sha(p) for p in paths}:report['errors'].append('inputs changed during run')
  if report['errors']:report['status']='failed'
  if report['status']=='passed':
   try:retire_successful_builds(report,runtime)
   except ValueError:report['status']='failed';report['errors'].append('successful_build_identity_changed')
  report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

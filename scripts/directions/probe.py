#!/usr/bin/env python3
"""Bounded real PostGIS/Valhalla proof of inactive routing coverage."""
from pathlib import Path
import datetime as dt,hashlib,io,json,os,secrets,shutil,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest
sys.path.insert(0,str(ROOT/'scripts/testing'))
from go_closure import project_inputs


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 import argparse
 parser=argparse.ArgumentParser();parser.add_argument("--metadata-profile",action="store_true");parser.add_argument("--native-only",action="store_true");parser.add_argument('--saved-selection',action='store_true');parser.add_argument("--project",action="append");parser.add_argument("--grep");parser.add_argument("--reuse-graph",type=Path);parser.add_argument("--discovery-url");parser.add_argument('--archive-report',type=Path);a=parser.parse_args()
 if a.metadata_profile and (not a.native_only or a.saved_selection):parser.error('--metadata-profile requires --native-only and no saved recovery')
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P09/directions-runs'/stamp;runtime=ROOT/'.tools/P09/directions'/stamp
 run.mkdir(parents=True);runtime.mkdir(parents=True);results=run/'results';results.mkdir();private=runtime/'private';private.mkdir(mode=0o700)
 prefix='maps-directions-'+secrets.token_hex(5);label='mapsservice.directions.run='+stamp;network=prefix+'-net';owned=[]
 passwords={n:secrets.token_hex(32) for n in ['operator','spatial','routing']}
 go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
 native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
 image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64'];dbimage=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis']
 paths=[ROOT/'scripts/dev/owned_process.py',Path(__file__),ROOT/'scripts/directions/browser.py',ROOT/'scripts/directions/check-schema.mjs',ROOT/'contracts/openapi/routing-directions-candidate-v1.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'apps/web/package.json',ROOT/'apps/web/package-lock.json',ROOT/'tools/source_intake.py',ROOT/'tests/fixtures/osm/config.json',ROOT/'experiments/P02/routing/fixtures/network.osm']
 for folder in ['internal/routing','internal/routinggraph','internal/ingestion','internal/platform/database','internal/platform/server','internal/platform/httpapi','cmd/maps-graph','internal/savedroutes','internal/access','internal/metadata']:
  paths.extend(p for p in (ROOT/folder).rglob('*') if p.suffix in {'.go','.sql'})
 paths.extend((ROOT/'tests/fixtures/ingestion/postal').glob('*.json'))
 paths=sorted(set(paths+project_inputs(ROOT,go,env,['./internal/routing','./cmd/maps-graph'])))
 report=dict(status='in_progress',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],cases_passed=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},engine_image=image,database_image=dbimage,scope='Fresh owned inactive native legality/directions and applicable rendered root/subpath inventories on self-authored OSM and PostGIS coverage. Browser selection is recorded in child reports. No actual-source, active mounted product, physical-device or production acceptance.',production_ready=False)
 for source in paths:
  if source.suffix=='.go':
   snapshot=run/'inputs'/str(source.relative_to(ROOT));snapshot=snapshot.with_suffix('.go.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(source.read_bytes())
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
  # Reuse only a hash-verified immutable W04 graph/source/corpus and coverage.
  previous=json.loads((ROOT/'evidence/P09/P09-W04/manifest.json').read_text())
  native_report=ROOT/'evidence/P09/profile-runs/20261020T145246.047056Z/report.json'
  accepted=json.loads(native_report.read_text());old=ROOT/accepted['runtime_directory']
  for rel,h in accepted['candidate_files_sha256'].items():
   if sha(old/rel)!=h:raise ValueError('W04 candidate changed '+rel)
  report['reused_graph_evidence']=str(native_report.relative_to(ROOT));report['reused_graph_report_sha256']=sha(native_report)
  # Separate new acquisition and graph. Previous W01 snapshots are never edited.
  acquired=runtime/'acquired';acquired.mkdir();graph=runtime/'g4';graph.mkdir()
  import xml.etree.ElementTree as ET
  tree=ET.fromstring((old/'g4/source.osm').read_bytes())
  coords=[(77.60,13.11),(77.61,13.11),(77.62,13.12),(77.62,13.10),(77.63,13.11),(77.64,13.11)]
  for i,(lon,lat) in enumerate(coords,9001):ET.SubElement(tree,'node',id=str(i),version='1',lon=str(lon),lat=str(lat))
  for wid,nodes,name in [(9001,[9001,9002],'Approach'),(9002,[9002,9003,9005],'North choice'),(9003,[9002,9004,9005],'South choice'),(9004,[9005,9006],'Departure')]:
   el=ET.SubElement(tree,'way',id=str(wid),version='1')
   for n in nodes:ET.SubElement(el,'nd',ref=str(n))
   for k,v in dict(highway='residential',name=name,maxspeed='30',surface='asphalt').items():ET.SubElement(el,'tag',k=k,v=v)
  xml=ET.tostring(tree,encoding='utf-8',xml_declaration=True);corpus=json.loads((old/'corpus.json').read_text());(runtime/'corpus.json').write_text(json.dumps(corpus,indent=2)+'\n')
  _,manifest_path=ingest(acquired,dict(source_id='synthetic-directions-legality',synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(xml))
  (acquired/'full-source-manifest.json').write_bytes(manifest_path.read_bytes())
  full=json.loads(manifest_path.read_text());minimal={k:full[k] for k in ['schema_version','source_id','record_kind','sha256','bytes','original_object_uri','crs_declared','synthetic','acquisition_status','availability_gate']}
  (acquired/'manifest.json').write_text(json.dumps(minimal)+'\n');(acquired/'osm-config.json').write_bytes((ROOT/'tests/fixtures/osm/config.json').read_bytes())
  profile=dict(version='auto-smoke-v1',locations=[dict(lon=77.592,lat=12.97),dict(lon=77.608,lat=12.97)],use_highways=.5,min_metres=1732,max_metres=1738)
  (acquired/'profile.json').write_text(json.dumps(profile,sort_keys=True)+'\n')
  if a.reuse_graph:
   reused=a.reuse_graph.resolve();reused.relative_to(ROOT/'.tools/P09/directions')
   if reused.name!='g4' or any(p.is_symlink() for p in reused.rglob('*')):raise ValueError('owned sealed graph required')
   if sha(reused/'source.osm')!=hashlib.sha256(xml).hexdigest() or sha(reused/'profile.json')!=sha(acquired/'profile.json') or sha(reused/'osm-config.json')!=sha(acquired/'osm-config.json'):raise ValueError('reused fixture source/profile/config differs')
   call('verify-reused-graph',[str(runtime/'maps-graph-host'),'verify','--root',str(reused)])
   inventory={str(p.relative_to(ROOT)):sha(p) for p in reused.rglob('*') if p.is_file()}
   report['inputs_sha256'].update(inventory);paths.extend(ROOT/n for n in inventory)
   shutil.copytree(reused,graph,dirs_exist_ok=True)
   call('verify-owned-copy',[str(runtime/'maps-graph-host'),'verify','--root',str(graph)])
   report['fixture_graph_reuse']=dict(path=str(reused.relative_to(ROOT)),graph_release=json.loads((graph/'manifest.json').read_text())['graph_release'],scope='Only immutable source/config/profile/engine-bound graph bytes reused after current verification. Current native legality/directions/API/browser tests rerun; prior failed browser runs are not acceptance.')
  else:
   call('prepare',[str(runtime/'maps-graph-host'),'prepare','--root',str(graph),'--acquired-root',str(acquired),'--manifest','manifest.json','--osm-config','osm-config.json','--profile','profile.json'])
   converter="import osmium,sys;w=osmium.SimpleWriter(sys.argv[2]);[(w.add(x)) for x in osmium.FileProcessor(sys.argv[1])];w.close()"
   call('convert',[str(ROOT/'.tools/pyosmium/bin/python'),'-c',converter,str(graph/'source.osm'),str(graph/'network.osm.pbf')])
   configdir=runtime/'config';configdir.mkdir()
   raw,_=call('config',common(prefix+'-config')+['--mount','type=bind,src='+str(configdir)+',dst=/data',image,'valhalla_build_config','--mjolnir-tile-dir','/data/tiles','--mjolnir-concurrency','1'])
   cfg=json.loads(raw);cfg['mjolnir'].update(tile_extract='',traffic_extract='',id_table_size=1000);cfg['service_limits']['status']['allow_verbose']=True
   # The tiny authored components intentionally lack the large connectivity
   # colour grid. Let actual pathfinding establish disconnection (native 442).
   cfg['loki']['use_connectivity']=False
   (graph/'valhalla.json').write_text(json.dumps(cfg,sort_keys=True,indent=2)+'\n')
   build="import subprocess,pathlib,json,sys;code=subprocess.call(['valhalla_build_tiles','-c','/data/valhalla.json','/data/network.osm.pbf']);print(json.dumps({'build_cgroup_peak_bytes':int(pathlib.Path('/sys/fs/cgroup/memory.peak').read_text()),'cap_bytes':805306368}));sys.exit(code)"
   call('build',common(prefix+'-build',memory='768m')+['--mount','type=bind,src='+str(graph)+',dst=/data',image,'python3','-c',build],timeout=150)
   call('seal',[str(runtime/'maps-graph-host'),'seal','--root',str(graph)])
   call('verify',[str(runtime/'maps-graph-host'),'verify','--root',str(graph)])
  shutil.copytree(old/'coverage',runtime/'coverage')
  (private/'database_password').write_text(passwords['operator']+'\n');(private/'database_password').chmod(0o444)
  for name,user in [('operator','maps_bootstrap'),('spatial','fixture_spatial'),('routing','fixture_routing')]:
   (private/(name+'_dsn')).write_text('postgres://'+user+':'+passwords[name]+'@'+prefix+'-db:5432/maps?sslmode=disable\n');(private/(name+'_dsn')).chmod(0o400)
  call('network' ,['docker','network','create','--label',label,network]);owned.append(('network',network))
  # Dedicated labelled volume survives the owned stop/restart, then is removed.
  call('database-volume',['docker','volume','create','--label',label,prefix+'-data']);owned.append(('volume',prefix+'-data'))
  dbargs=common(prefix+'-db',network,'768m','linux/arm64');dbargs.remove('--cap-drop');dbargs.remove('ALL')
  call('database',dbargs+['--detach','--mount','type=volume,src='+prefix+'-data,dst=/var/lib/postgresql','--tmpfs','/var/run/postgresql:rw,size=8m','--env','POSTGRES_DB=maps','--env','POSTGRES_USER=maps_bootstrap','--env','POSTGRES_PASSWORD_FILE=/run/secrets/database_password','--mount','type=bind,src='+str(private/'database_password')+',dst=/run/secrets/database_password,readonly',dbimage])
  call('serve',common(prefix+'-g4',network)+['--detach','--mount','type=bind,src='+str(graph)+',dst=/data,readonly','--mount','type=bind,src='+str(runtime/'maps-graph')+',dst=/maps-graph,readonly',image,'/maps-graph','serve','--root','/data','--listen','0.0.0.0:8792'])
  wait="import urllib.request,time,socket,sys;\nfor i in range(60):\n try:\n  urllib.request.urlopen('http://'+sys.argv[1]+':8792/readyz',timeout=3).close();s=socket.create_connection((sys.argv[2],5432),timeout=2);s.close();break\n except OSError:time.sleep(.3)\nelse:raise RuntimeError('owned dependencies not ready')"
  call('wait',['docker','run','--rm','--network',network,'--memory','128m',image,'python3','-c',wait,prefix+'-g4',prefix+'-db'])
  import socket
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));fixture_port=sock.getsockname()[1]
  args=common(prefix+'-test',network,'384m')+['--publish','127.0.0.1:'+str(fixture_port)+':8793','--env','MAPS_DIRECTIONS_FIXTURE=owned-disposable','--env','MAPS_ROUTE_PREFIX='+prefix,'--env','MAPS_ROUTE_METADATA_PROFILE='+('owned' if a.metadata_profile else ''),'--mount','type=bind,src='+str(runtime)+',dst=/fixtures,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(results)+',dst=/results','--mount','type=bind,src='+str(runtime/'routing.test')+',dst=/routing.test,readonly',image,'/routing.test','-test.v','-test.run','^TestNativeDirections$','-test.timeout','3000s']
  log=(run/'native.stdout').open('w');err=(run/'native.stderr').open('w');process=subprocess.Popen(args,cwd=ROOT,env=env,stdout=log,stderr=err);report['commands'].append(dict(name='native-fixture',argv=args))
  try:
   controlled=set()
   for _ in range(1000):
    for action in ['engine-down','engine-up']:
     if action not in controlled and (results/(action+'.request')).exists():
      call('control-'+action,['docker','stop','--time','1',prefix+'-g4'] if action.endswith('down') else ['docker','start',prefix+'-g4'],timeout=20)
      if action.endswith('up'):
       ready="import urllib.request,time,sys;\nfor i in range(40):\n try:urllib.request.urlopen('http://'+sys.argv[1]+':8792/readyz',timeout=1).close();break\n except OSError:time.sleep(.2)\nelse:raise RuntimeError('owned engine did not recover')"
       call('control-engine-ready',['docker','run','--rm','--network',network,'--memory','128m',image,'python3','-c',ready,prefix+'-g4'],timeout=15)
      controlled.add(action);(results/(action+'.done')).write_text('completed')
    if (results/'ready.json').exists():break
    if process.poll() is not None:raise ValueError('native fixture failed; retained logs')
    time.sleep(.1)
   else:raise ValueError('native fixture readiness timeout')
   report['engine_controls']=sorted(controlled)
   if not a.metadata_profile and controlled!={'engine-down','engine-up'}:raise ValueError('incomplete native engine lifecycle control')
   if not a.native_only:
    for base in ['/','/maps-service/']:
     argv=[sys.executable,'scripts/directions/browser.py','--routing-url','http://127.0.0.1:'+str(fixture_port),'--base',base]
     if a.archive_report:argv+=['--archive-report',str(a.archive_report)]
     if a.saved_selection:argv+=['--saved-selection']
     if a.discovery_url:argv+=['--discovery-url',a.discovery_url]
     for project in a.project or []:argv+=['--project',project]
     if a.grep:argv+=['--grep',a.grep]
     text,_=call('browser-'+('root' if base=='/' else 'subpath'),argv,timeout=1200)
     report.setdefault('browser_reports',[]).append(json.loads(text)['evidence'])
     if a.discovery_url and not a.project and not a.grep:
      regression,_=call('directions-regression-'+('root' if base=='/' else 'subpath'),[sys.executable,'scripts/directions/browser.py','--routing-url','http://127.0.0.1:'+str(fixture_port),'--base',base],timeout=1200)
      report.setdefault('regression_browser_reports',[]).append(json.loads(regression)['evidence'])
  finally:
   (results/'done').write_text('completed')
   try:process.wait(timeout=10)
   except subprocess.TimeoutExpired:process.kill();process.wait()
   log.close();err.close()
  if process.returncode:raise ValueError('native fixture did not pass')
  if a.saved_selection:
   call('database-stop-for-saved-recovery',['docker','stop','--time','2',prefix+'-db'],timeout=20)
   call('database-start-for-saved-recovery',['docker','start',prefix+'-db'],timeout=20)
   call('database-saved-recovery-ready',['docker','exec',prefix+'-db','sh','-c','for i in $(seq 1 40); do pg_isready -h 127.0.0.1 -U maps_bootstrap -d maps && exit 0; sleep 0.2; done; exit 1'],timeout=20)
   recovery=common(prefix+'-saved-recovery',network,'256m')+['--env','MAPS_ROUTE_PREFIX='+prefix,'--mount','type=bind,src='+str(runtime)+',dst=/fixtures,readonly','--env','MAPS_DIRECTIONS_FIXTURE=owned-disposable','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(results)+',dst=/results,readonly','--mount','type=bind,src='+str(runtime/'routing.test')+',dst=/routing.test,readonly',image,'/routing.test','-test.v','-test.run','^TestNativeSavedSelectionRecovery$','-test.timeout','35s']
   call('saved-selection-restart-recovery',recovery,timeout=50)
   report['saved_selection_restart_passed']=True
  proof=json.loads((results/'legality.json').read_text());rows=json.loads((results/'directions.json').read_text())
  if not proof['passed'] or len(proof['observations'])!=90:raise ValueError('current profile gate failed')
  report['cases_passed']=['NativeAlternativesAndPathNarratives','OrderedRepeatedStopsAndEveryValidatedMode','DistinctFailuresAndShortRoutes','NativeTimeoutEngineStopAndRecovery','LiveNativeSelectionSaveHTTPAndNameOnlyEdit'];report['native_observations']=len(rows);report['profile_corpus_cases']=90
  if a.metadata_profile:
   profile=json.loads((results/'metadata-route-profile.json').read_text())
   if profile.get('status')!='passed' or profile.get('errors'):raise ValueError('metadata profile incomplete')
   report['metadata_profile']=profile;report['cases_passed']=['NativeRepeatedRouteDenseMetadataProfile'];report['scope']='Complete original local native repeated-route dense-metadata diagnostic only; exact Valhalla graph, PostGIS, SQL counts, incremental timing and signed HTTP pagination. No rated load, source admission, Java, deployed capacity or whole-unit acceptance.'
  report['candidate_files_sha256']={str(p.relative_to(runtime)):sha(p) for p in [*graph.rglob('*'),runtime/'corpus.json',*(runtime/'coverage').rglob('*')] if p.is_file()}
  schema=runtime/'schema';schema.mkdir()
  for n in ['package.json','package-lock.json']:shutil.copyfile(ROOT/'apps/web'/n,schema/n)
  call('schema-locked-dependencies',['npm','--prefix',str(schema),'ci','--ignore-scripts','--no-audit','--no-fund','--cache',str(ROOT/'.tools/npm-cache')],timeout=120)
  call('schema',['node','scripts/directions/check-schema.mjs',str(results/'directions.json'),str(schema/'package.json')]+(['--metadata-profile'] if a.metadata_profile else []))
  report['runtime_directory']=str(runtime.relative_to(ROOT));report['binary_sha256']={n:sha(runtime/n) for n in ['maps-graph','maps-graph-host','routing.test']};report['status']='passed'
 except Exception as e:report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
 finally:
  for kind,name in reversed(owned):
   fmt='{{index .Config.Labels "mapsservice.directions.run"}}' if kind=='container' else '{{index .Labels "mapsservice.directions.run"}}';owner,code=call('owner-'+name,['docker',kind,'inspect','--format',fmt,name],required=False)
   if code or owner.strip()!=stamp:report['errors'].append('cleanup owner mismatch '+name);continue
   if kind=='container':call('logs-'+name,['docker','logs','--tail','60',name],required=False);call('resources-'+name,['docker','stats','--no-stream','--format','{{json .}}',name],required=False)
   _,code=call('cleanup-'+name,['docker','rm','--force',name] if kind=='container' else ['docker',kind,'rm',name],required=False)
   if code:report['errors'].append('owned cleanup failed '+name)
  for folder in ['internal/routing','internal/routinggraph']:
   current={str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob('*.go')}
   if current!={n for n in report['inputs_sha256'] if n.startswith(folder+'/') and n.endswith('.go')}:report['errors'].append('compiled input inventory changed '+folder)
  if report['inputs_sha256']!={str(p.relative_to(ROOT)):sha(p) for p in paths}:report['errors'].append('inputs changed during run')
  if report['errors']:report['status']='failed'
  report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

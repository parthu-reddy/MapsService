#!/usr/bin/env python3
"""Bounded real PostGIS/Valhalla proof of inactive routing coverage."""
from pathlib import Path
import argparse,datetime as dt,hashlib,io,json,os,secrets,shutil,subprocess,sys,time,base64,signal,urllib.request,urllib.parse
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest
sys.path.insert(0,str(ROOT/'scripts/routingprofiles'))
from fixtures import make
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--public-canary',action='store_true',help='Measure actual existing regional map/postal/ordinary routes during match saturation/outage');options=parser.parse_args()
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P12/analysis-runs'/stamp;runtime=ROOT/'.tools/P12/analyses'/stamp
 run.mkdir(parents=True);runtime.mkdir(parents=True);results=run/'results';results.mkdir();private=runtime/'private';private.mkdir(mode=0o700)
 prefix='maps-analyses-'+secrets.token_hex(5);label='mapsservice.analyses.run='+stamp;network=prefix+'-net';owned=[]
 passwords={n:secrets.token_hex(32) for n in ['operator','spatial']}
 go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
 native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
 image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64'];dbimage=json.loads((ROOT/'config/toolchain/stack-images.json').read_text())['postgis']
 paths=[Path(__file__),ROOT/'scripts/routingprofiles/fixtures.py',ROOT/'scripts/routingprofiles/probe.py',ROOT/'scripts/analyses/check-schema.mjs',ROOT/'scripts/dev/owned_process.py',ROOT/'contracts/openapi/routing-analysis-candidate-v1.json',ROOT/'contracts/openapi/routing-directions-candidate-v1.json',ROOT/'config/toolchain/stack-images.json',ROOT/'config/technology/P02-candidates.json',ROOT/'go.mod',ROOT/'go.sum',ROOT/'apps/web/package.json',ROOT/'apps/web/package-lock.json',ROOT/'tools/source_intake.py',ROOT/'tests/fixtures/osm/config.json',ROOT/'experiments/P02/routing/fixtures/network.osm']
 for folder in ['internal/routing','internal/routinggraph','internal/routinganalysis','internal/ingestion','internal/platform/database','internal/platform/server','internal/platform/httpapi','cmd/maps-graph']:
  paths.extend(p for p in (ROOT/folder).rglob('*') if p.suffix in {'.go','.sql'})
 paths.extend((ROOT/'tests/fixtures/ingestion/postal').glob('*.json'))
 if options.public_canary:
  regional=json.load(open(ROOT/'.tools/regional/functional-map/state.json'));paths += [ROOT/'.tools/regional/bengaluru/v1/manifest.json',Path(regional['binary'])]
  paths += [p for folder in ['internal/regionalmap','internal/releasepool','internal/releasegraph','cmd/maps-release'] for p in (ROOT/folder).rglob('*') if p.suffix in {'.go','.sql'}]
 sys.path.insert(0,str(ROOT/'scripts/testing'))
 from go_closure import project_inputs
 closure={}
 paths+=project_inputs(ROOT,go,env,['./internal/routing','./cmd/maps-graph'],closure)
 report=dict(status='in_progress',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],cases_passed=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},engine_image=image,database_image=dbimage,scope='Owned isolated bounded analysis HTTP/native fixtures, pinned 90-case profile gate, every successful path/traversal coverage, five separate capped engine processes and explicit synthetic/absent DEM. No actual source/India/DEM admission, rendered analysis UI, product mount or production acceptance.',production_ready=False)
 report['commands']+=closure.get('commands',[])
 report['project_go_closure']=closure.get('project_go_closure',[])
 def public_canaries(phase):
  if not options.public_canary:return
  origin='http://127.0.0.1:8810';rows=[];budget=3000
  def fetch(label,path,body=None):
   parsed=urllib.parse.urlparse(path)
   if parsed.netloc and (parsed.scheme!='http' or parsed.netloc!='127.0.0.1:8810'):raise ValueError('public_canary_origin')
   url=path if parsed.netloc else origin+path;at=time.monotonic();raw=json.dumps(body).encode() if body is not None else None
   request=urllib.request.Request(url,data=raw,headers={'Content-Type':'application/json'})
   with urllib.request.urlopen(request,timeout=budget/1000) as response:
    data=response.read((2<<20)+1);status=response.status;headers=dict(response.headers)
   elapsed=(time.monotonic()-at)*1000
   if status!=200 or elapsed>budget or len(data)>2<<20 or not data:raise ValueError('public_canary_budget_or_response')
   target=results/(phase+'-'+label+'.response.bin');target.write_bytes(data);rows.append(dict(label=label,status=status,path=urllib.parse.urlparse(url).path,elapsed_ms=elapsed,budget_ms=budget,response_sha256=sha(target),headers=headers))
   return data
  pin=json.loads(fetch('context','/api/v1/release/v1/context'));services=pin['services'];metadata=json.loads(fetch('map',services['tiles']+'map.json'));tilejson=json.loads(fetch('tilejson',metadata['tilejson']))
  manifest=json.load(open(ROOT/'.tools/regional/bengaluru/v1/manifest.json'));tile=next(n for n in manifest['files_sha256'] if n.startswith('tiles/'));z,x,y=tile.split('/')[1:];y=y.split('.')[0]
  url=tilejson['tiles'][0].replace('{z}',z).replace('{x}',x).replace('{y}',y);fetch('tile',url)
  postal=json.loads(fetch('postal',services['postal']+'560001'));assert postal
  capabilities=json.loads(fetch('ordinary-capabilities',services['graph']+'capabilities'));query={'profile':'car','locations':[{'lon':77.5837775,'lat':12.9309193},{'lon':77.5857517,'lat':12.9235041}],'graph_release':capabilities['graph_release'],'coverage_snapshot':capabilities['coverage_snapshot'],'profile_gate':capabilities['profile_gate'],'exclude_ferries':False,'alternatives':False};directions=json.loads(fetch('ordinary-directions',services['graph']+'directions',query));assert directions['routes'] and directions['routes'][0]['distance_m']>0
  observation=dict(phase=phase,status='passed',release=pin['release'],observations=rows,budget_ms_per_operation=budget,scope='Existing regional public app concurrent with separate owned analysis workers on same host; bounded local isolation, no production capacity claim.')
  (results/(phase+'-public-isolation.json')).write_text(json.dumps(observation,indent=2)+'\n');report.setdefault('public_isolation',[]).append(observation)
 def call(name,argv,timeout=120,required=True,custom=None):
  start=dt.datetime.now(dt.timezone.utc).isoformat()
  try:
   if name=='native-https':
    stdout=run/'native.live.stdout';stderr=run/'native.live.stderr';completed=set()
    with stdout.open('w') as out_file,stderr.open('w') as err_file:
     process=subprocess.Popen(argv,cwd=ROOT,env=custom or env,text=True,stdout=out_file,stderr=err_file,start_new_session=True);limit=time.monotonic()+timeout
     try:
      while process.poll() is None and time.monotonic()<limit:
       for action in ['public-match-saturated','match-down','match-up']:
        if action not in completed and (results/(action+'.request')).exists():
         if action=='public-match-saturated':public_canaries(action)
         else:call('control-'+action,['docker','stop','--time','1',prefix+'-match'] if action.endswith('down') else ['docker','start',prefix+'-match'],timeout=20)
         if action=='match-down':public_canaries(action)
         if action.endswith('up'):
          call('control-worker-ready',['docker','exec',prefix+'-match','python3','-c',"import urllib.request,time;\nfor i in range(60):\n try:urllib.request.urlopen('http://127.0.0.1:8792/readyz',timeout=1).close();break\n except OSError:time.sleep(.2)\nelse:raise RuntimeError('worker not ready')"],timeout=20)
         (results/(action+'.done')).write_text('completed');completed.add(action)
       time.sleep(.05)
      if process.poll() is None:raise subprocess.TimeoutExpired(argv,timeout)
      code=process.returncode
     finally:
      if process.poll() is None:
       try:os.killpg(process.pid,signal.SIGTERM)
       except ProcessLookupError:pass
       try:process.wait(timeout=10)
       except subprocess.TimeoutExpired:
        try:os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        process.wait(timeout=5)
    out,err=stdout.read_text(),stderr.read_text();report['dependency_controls']=sorted(completed)
   else:
    p=owned_run(argv,cwd=ROOT,env=custom or env,timeout=timeout,grace=10);out,err,code=p.stdout,p.stderr,p.returncode
  except RuntimeError:
   out,err,code='','owned command cancelled',130
  except subprocess.TimeoutExpired as e:out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out;err='bounded command timeout';code=124
  for pw in passwords.values():out=out.replace(pw,'[REDACTED]');err=err.replace(pw,'[REDACTED]')
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);report['commands'].append(dict(name=name,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  print(json.dumps(dict(operation='analysis_verification',stage=name,run_id=stamp,exit_code=code,started_at_utc=start,finished_at_utc=report['commands'][-1]['finished_at_utc'])),flush=True)
  if code and required:raise ValueError(name+' failed; retained logs')
  return out,code
 def common(name,net='none',memory='512m',platform='linux/arm64'):
  owned.append(('container',name));return ['docker','run','--name',name,'--label',label,'--platform',platform,'--pull','never','--network',net,'--memory',memory,'--memory-swap',memory,'--cpus','1','--pids-limit','256','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=32m']
 install_cancellation()
 try:
  closure,_=call('go-input-closure',[go,'list','-tags','integration','-deps','-test','-json','./internal/routing'])
  decoder=json.JSONDecoder()
  while closure.strip():
   item,end=decoder.raw_decode(closure.lstrip());closure=closure.lstrip()[end:];directory=Path(item.get('Dir','/'))
   if directory.is_relative_to(ROOT) and item.get('Module',{}).get('Main'):
    for name in item.get('GoFiles',[])+item.get('TestGoFiles',[])+item.get('EmbedFiles',[]):
     path=directory/name
     if path.is_file() and path not in paths:paths.append(path);report['inputs_sha256'][str(path.relative_to(ROOT))]=sha(path)
  for source in paths:
   snapshot=run/'sources'/(str(source.relative_to(ROOT))+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(source.read_bytes())
  call('doctor',['make','doctor'],timeout=30)
  memory,_=call('docker-memory',['docker','info','--format','{{.MemTotal}}'])
  if int(memory)<3_000_000_000:raise ValueError('analysis fixture requires measured 3 GB Docker memory')
  endpoint,_=call('docker-context',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local Unix Docker required')
  call('unit-race',[go,'test','-race','-count=1','-timeout=45s','-json','./internal/routing','./internal/routinggraph','./internal/routinganalysis'])
  call('vet',[go,'vet','-tags','integration','./internal/routing'])
  call('host-graph',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-graph-host'),'./cmd/maps-graph'])
  call('native-graph',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-graph'),'./cmd/maps-graph'],custom=native)
  call('native-test',[go,'test','-tags','integration','-c','-o',str(runtime/'routing.test'),'./internal/routing'],custom=native)
  # Separate new acquisition and graph. Previous W01 snapshots are never edited.
  acquired=runtime/'acquired';acquired.mkdir();graph=runtime/'g4';graph.mkdir()
  xml,corpus=make();xml=xml.replace(b'<way id="100"',b'<way id="100"')
  import xml.etree.ElementTree as ET
  tree=ET.fromstring(xml)
  first=tree.find('way')
  ET.SubElement(first,'tag',k='tunnel',v='yes');xml=ET.tostring(tree,encoding='utf-8',xml_declaration=True)
  (runtime/'corpus.json').write_text(json.dumps(corpus,indent=2)+'\n')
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
  (graph/'valhalla.json').write_text(json.dumps(cfg,sort_keys=True,indent=2)+'\n')
  build="import subprocess,pathlib,json,sys;code=subprocess.call(['valhalla_build_tiles','-c','/data/valhalla.json','/data/network.osm.pbf']);print(json.dumps({'build_cgroup_peak_bytes':int(pathlib.Path('/sys/fs/cgroup/memory.peak').read_text()),'cap_bytes':805306368}));sys.exit(code)"
  call('build',common(prefix+'-build',memory='768m')+['--mount','type=bind,src='+str(graph)+',dst=/data',image,'python3','-c',build],timeout=150)
  call('seal',[str(runtime/'maps-graph-host'),'seal','--root',str(graph)])
  call('verify',[str(runtime/'maps-graph-host'),'verify','--root',str(graph)])
  coverage=runtime/'coverage';coverage.mkdir()
  body=dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(region_id='owned-profile-product',country_iso='IN',purpose='product_supported'),geometry=dict(type='Polygon',coordinates=[[[77.58,12.94],[77.84,12.94],[77.84,13.13],[77.58,13.13],[77.58,12.94]]]))])
  for role in ['directory','boundaries','coverage']:
   data=(json.dumps(body)+'\n').encode() if role=='coverage' else (ROOT/'tests/fixtures/ingestion/postal'/(role+'.json')).read_bytes()
   _,mp=ingest(coverage,dict(source_id='synthetic-profile-'+role,synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(data));(coverage/(role+'-manifest.json')).write_bytes(mp.read_bytes())
  gap=runtime/'coverage-gap';gap.mkdir()
  for role in ['directory','boundaries','coverage']:
   copy=json.loads(json.dumps(body))
   if role=='coverage':copy['features'][0]['geometry']['coordinates'].append([[77.652,12.9499],[77.652,12.9501],[77.653,12.9501],[77.653,12.9499],[77.652,12.9499]])
   data=(json.dumps(copy)+'\n').encode() if role=='coverage' else (ROOT/'tests/fixtures/ingestion/postal'/(role+'.json')).read_bytes()
   _,mp=ingest(gap,dict(source_id='synthetic-analysis-gap-'+role,synthetic=True,crs_declared='EPSG:4326'),io.BytesIO(data));(gap/(role+'-manifest.json')).write_bytes(mp.read_bytes())
  (private/'database_password').write_text(passwords['operator']+'\n');(private/'database_password').chmod(0o444)
  for name,user in [('operator','maps_bootstrap'),('spatial','fixture_spatial')]:
   (private/(name+'_dsn')).write_text('postgres://'+user+':'+passwords[name]+'@'+prefix+'-db:5432/maps?sslmode=disable\n');(private/(name+'_dsn')).chmod(0o400)
  owned.append(('network',network));call('network' ,['docker','network','create','--internal','--label',label,network])
  # Dedicated labelled volume survives the owned stop/restart, then is removed.
  owned.append(('volume',prefix+'-data'));call('database-volume',['docker','volume','create','--label',label,prefix+'-data'])
  dbargs=common(prefix+'-db',network,'768m','linux/arm64');dbargs.remove('--cap-drop');dbargs.remove('ALL')
  call('database',dbargs+['--detach','--mount','type=volume,src='+prefix+'-data,dst=/var/lib/postgresql','--tmpfs','/var/run/postgresql:rw,size=8m','--env','POSTGRES_DB=maps','--env','POSTGRES_USER=maps_bootstrap','--env','POSTGRES_PASSWORD_FILE=/run/secrets/database_password','--mount','type=bind,src='+str(private/'database_password')+',dst=/run/secrets/database_password,readonly',dbimage])
  graph_volume=prefix+'-graph-data'
  owned.append(('volume',graph_volume));call('graph-volume',['docker','volume','create','--label',label,graph_volume])
  copy_graph="import pathlib,shutil,hashlib,json;src=pathlib.Path('/input');dst=pathlib.Path('/data');expected={str(p.relative_to(src)):hashlib.sha256(p.read_bytes()).hexdigest() for p in src.rglob('*') if p.is_file()};shutil.copytree(src,dst,dirs_exist_ok=True);actual={str(p.relative_to(dst)):hashlib.sha256(p.read_bytes()).hexdigest() for p in dst.rglob('*') if p.is_file()};assert actual==expected;print(json.dumps(expected,sort_keys=True))"
  copied,_=call('exact-graph-volume-copy',common(prefix+'-copy',memory='128m')+['--mount','type=bind,src='+str(graph)+',dst=/input,readonly','--mount','type=volume,src='+graph_volume+',dst=/data',image,'python3','-c',copy_graph])
  report['graph_storage']={'kind':'shared_readonly_linux_volume','files_sha256':json.loads(copied),'source':'exact sealed authored graph; full per-native-response Verify unchanged'}
  for worker in ['g4','matrix','isochrones','match','optimise']:
   call('serve-'+worker,common(prefix+'-'+worker,network,memory='256m')+['--detach','--mount','type=volume,src='+graph_volume+',dst=/data,readonly','--mount','type=bind,src='+str(runtime/'maps-graph')+',dst=/maps-graph,readonly',image,'/maps-graph','serve','--root','/data','--listen','0.0.0.0:8792'])
  wait="import urllib.request,time,socket,sys;\nfor i in range(60):\n try:\n  urllib.request.urlopen('http://'+sys.argv[1]+':8792/readyz',timeout=3).close();s=socket.create_connection((sys.argv[2],5432),timeout=2);s.close();break\n except OSError:time.sleep(.3)\nelse:raise RuntimeError('owned dependencies not ready')"
  call('wait',['docker','run','--rm','--network',network,'--memory','128m',image,'python3','-c',wait,prefix+'-g4',prefix+'-db'])
  args=common(prefix+'-test',network,'256m')+['--mount','type=volume,src='+graph_volume+',dst=/native-graph,readonly','--env','MAPS_ANALYSIS_FIXTURE=owned-disposable','--env','MAPS_ROUTE_PREFIX='+prefix,'--mount','type=bind,src='+str(runtime)+',dst=/fixtures,readonly','--mount','type=bind,src='+str(private)+',dst=/secrets,readonly','--mount','type=bind,src='+str(results)+',dst=/results','--mount','type=bind,src='+str(runtime/'routing.test')+',dst=/routing.test,readonly',image,'/routing.test','-test.v','-test.run','^TestNativeBoundedAnalyses$','-test.timeout','300s']
  raw,_=call('native-https',args,timeout=315)
  # Materialise every exact raw request/response only after native timing. A
  # bounded eight-row Go journal retains all bytes without thousands of host
  # bind-mount file creations inside the measured matrix request.
  seen=set()
  for line in (results/'engine-capture.jsonl').read_text().splitlines():
   row=json.loads(line);n=row['sequence']
   if n in seen or row['worker'] not in ['g4','matrix','isochrones','match','optimise'] or row['path'] not in ['status','route','locate','trace_attributes','expansion','isochrone']:raise ValueError('invalid native capture identity')
   seen.add(n);stem=str(n).zfill(5)+'-'+row['worker']+'-'+row['path']
   suffix='protobuf' if row['media']=='application/x-protobuf' else 'json'
   for kind in ['request','response']:
    data=base64.b64decode(row[kind] or '',validate=True)
    if len(data)>2<<20:raise ValueError('native capture byte limit')
    (results/'engine'/(stem+'.'+kind+'.'+(suffix if kind=='request' else 'json'))).write_bytes(data)
  proof=json.loads((results/'analysis.json').read_text())
  if not proof['passed'] or len(proof['observations'])<12:raise ValueError('native legality incomplete')
  report['cases_passed']=[row['case'] for row in proof['observations'] if row['passed']]
  report['profile_gate']=proof['profile_gate'];report['corpus_cases']=proof['corpus_cases'];report['analysis_cases']=len(proof['observations'])
  schema=runtime/'schema';schema.mkdir()
  for name in ['package.json','package-lock.json']:shutil.copyfile(ROOT/'apps/web'/name,schema/name)
  call('schema-locked-dependencies',['npm','--prefix',str(schema),'ci','--ignore-scripts','--no-audit','--no-fund','--cache',str(ROOT/'.tools/npm-cache')],timeout=120)
  call('schema',['node','scripts/analyses/check-schema.mjs',str(results/'http.jsonl'),str(schema/'package.json')])
  report['https_observations']=len((results/'http.jsonl').read_text().splitlines())
  invalid_requests=[row for row in [json.loads(line) for line in (results/'http.jsonl').read_text().splitlines()] if row.get('request_was_valid_json') is False]
  if len(invalid_requests)!=2 or any(row['status']!=400 or row['response']['error']['code']!='MALFORMED_REQUEST' or not base64.b64decode(row['request_raw_base64']) for row in invalid_requests):raise ValueError('malformed request capture incomplete')
  report['malformed_json_requests_retained_exactly']=len(invalid_requests)
  report['candidate_files_sha256']={str(p.relative_to(runtime)):sha(p) for p in [*graph.rglob('*'),runtime/'corpus.json',*acquired.rglob('*'),*coverage.rglob('*'),*gap.rglob('*'),schema/'package.json',schema/'package-lock.json'] if p.is_file()}
  report['runtime_directory']=str(runtime.relative_to(ROOT));report['binary_sha256']={n:sha(runtime/n) for n in ['maps-graph','maps-graph-host','routing.test']};report['status']='passed'
 except Exception as e:report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
 finally:
  for kind,name in reversed(owned):
   fmt='{{index .Config.Labels "mapsservice.analyses.run"}}' if kind=='container' else '{{index .Labels "mapsservice.analyses.run"}}';owner,code=call('owner-'+name,['docker',kind,'inspect','--format',fmt,name],required=False)
   if code or owner.strip()!=stamp:report['errors'].append('cleanup owner mismatch '+name);continue
   if kind=='container':call('logs-'+name,['docker','logs','--tail','60',name],required=False);call('resources-'+name,['docker','stats','--no-stream','--format','{{json .}}',name],required=False)
   _,code=call('cleanup-'+name,['docker','rm','--force',name] if kind=='container' else ['docker',kind,'rm',name],required=False)
   if code:report['errors'].append('owned cleanup failed '+name)
  for folder in ['internal/routing','internal/routinggraph','internal/routinganalysis']:
   current={str(p.relative_to(ROOT)) for p in (ROOT/folder).rglob('*.go')}
   if current!={n for n in report['inputs_sha256'] if n.startswith(folder+'/') and n.endswith('.go')}:report['errors'].append('compiled input inventory changed '+folder)
  if report['inputs_sha256']!={str(p.relative_to(ROOT)):sha(p) for p in paths}:report['errors'].append('inputs changed during run')
  if report['errors']:report['status']='failed'
  if report['status']=='passed':
   retained=run/'fixture-inputs';retained.mkdir()
   for folder in [graph,acquired,coverage,gap]:
    for source in folder.rglob('*'):
     if source.is_file() and source.suffix in ['.json','.osm'] and source.stat().st_size<=2_000_000:
      target=retained/folder.name/source.relative_to(folder);target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
   shutil.rmtree(runtime)
   report['successful_owned_runtime_removed']=True
  report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

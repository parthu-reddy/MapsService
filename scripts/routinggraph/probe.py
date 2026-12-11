#!/usr/bin/env python3
"""Bounded inactive graph builds and supervised native candidate pools."""
from pathlib import Path
import datetime as dt,hashlib,json,os,secrets,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation,run as owned_run
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 install_cancellation()
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P09/graph-runs'/stamp;runtime=ROOT/'.tools/P09'/stamp
 run.mkdir(parents=True);runtime.mkdir(parents=True);results=run/'results';results.mkdir();prefix='maps-graph-'+secrets.token_hex(5);label='mapsservice.p09.run='+stamp;network=prefix+'-net';owned=[]
 go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
 image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
 paths=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/technology/P02-candidates.json',ROOT/'tests/fixtures/osm/config.json',ROOT/'experiments/P02/routing/fixtures/network.osm',ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock']
 for folder in ['internal/routinggraph','cmd/maps-graph','internal/ingestion']:
  paths.extend(p for p in (ROOT/folder).rglob('*.go'))
 report=dict(status='in_progress',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],cases_passed=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},engine_image=image,scope='Native arm64 Valhalla inactive graph candidates and Go supervisor; tiny self-authored complete XML only. No product routing adapter, source admission, legality corpus, India coverage or production acceptance.',production_ready=False)
 def call(name,argv,required=True,timeout=120,custom=None):
  start=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=owned_run(argv,cwd=ROOT,env=custom or env,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as e:out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out;err='bounded command timeout';code=124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);report['commands'].append(dict(name=name,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  if code and required:raise ValueError(name+' failed; retained logs')
  return out,code
 def common(name,folder,net='none',memory='768m'):
  owned.append(('container',name))
  return ['docker','run','--name',name,'--label',label,'--platform','linux/arm64','--pull','never','--network',net,'--memory',memory,'--memory-swap',memory,'--cpus','1','--pids-limit','256','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=32m','--mount','type=bind,src='+str(folder)+',dst=/data']
 def client(name,argv):
  return call(name,['docker','run','--rm','--label',label,'--network',network,'--memory','128m','--pids-limit','64','--read-only','--cap-drop','ALL',image,'python3','-c',*argv])
 fetch="import urllib.request,json,sys;u=sys.argv[1];\ntry:\n r=urllib.request.urlopen(u,timeout=3);raw=r.read(65537);print(json.dumps({'status':r.status,'body':json.loads(raw)}))\nexcept urllib.error.HTTPError as e:print(json.dumps({'status':e.code,'body':json.loads(e.read())}))"
 try:
  endpoint,_=call('docker-context',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local Unix Docker context required')
  call('unit-race',[go,'test','-race','-count=1','-timeout=45s','-json','./internal/routinggraph','./cmd/maps-graph'])
  call('vet',[go,'vet','./internal/routinggraph','./cmd/maps-graph'])
  call('host-binary',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-graph-host'),'./cmd/maps-graph'])
  native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
  call('native-binary',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-graph'),'./cmd/maps-graph'],custom=native)
  call('native-test',[go,'test','-tags','integration','-c','-o',str(runtime/'graph.test'),'./internal/routinggraph'],custom=native)
  report['binary_sha256']={n:sha(runtime/n) for n in ['maps-graph-host','maps-graph','graph.test']}
  # Independent geodesic metric oracle, not an engine-derived expected value.
  oracle="import json;from geographiclib.geodesic import Geodesic;print(json.dumps({str(lat):Geodesic.WGS84.Inverse(lat,77.592,lat,77.608)['s12'] for lat in [12.97,13.07]}))"
  raw,_=call('independent-geodesic',[str(ROOT/'.tools/topology-oracle/bin/python'),'-c',oracle]);distances=json.loads(raw)
  base=runtime/'acquired';base.mkdir();source=(ROOT/'experiments/P02/routing/fixtures/network.osm').read_bytes()
  manifests={}
  for name in ['g1','g1r','g1p','g2']:
   acquisition=base/name;acquisition.mkdir();folder=runtime/name;folder.mkdir()
   data=source if name!='g2' else source.replace(b'12.970',b'13.070').replace(b'12.980',b'13.080').replace(b'12.96',b'13.06').replace(b'12.99',b'13.09')
   digest=hashlib.sha256(data).hexdigest();uri='data/originals/sha256/'+digest[:2]+'/'+digest+'/original';target=acquisition/uri;target.parent.mkdir(parents=True);target.write_bytes(data);target.chmod(0o400)
   manifest=dict(schema_version=1,source_id='synthetic-routing',record_kind='original',sha256=digest,bytes=len(data),original_object_uri=uri,crs_declared='EPSG:4326',synthetic=True,acquisition_status='acquired',availability_gate='passed')
   (acquisition/'manifest.json').write_text(json.dumps(manifest)+'\n');(acquisition/'osm-config.json').write_bytes((ROOT/'tests/fixtures/osm/config.json').read_bytes())
   lat=13.07 if name=='g2' else 12.97;metres=distances[str(lat)]
   profile=dict(version='auto-smoke-v1',locations=[dict(lon=77.592,lat=lat),dict(lon=77.608,lat=lat)],use_highways=0.6 if name=='g1p' else 0.5,min_metres=metres-3,max_metres=metres+3)
   (acquisition/'profile.json').write_text(json.dumps(profile,sort_keys=True)+'\n')
   args=[str(runtime/'maps-graph-host'),'prepare','--root',str(folder),'--acquired-root',str(acquisition),'--manifest','manifest.json','--osm-config','osm-config.json','--profile','profile.json']
   call('prepare-'+name,args)
   _,code=call('prepare-conflict-'+name,args,required=False)
   if code!=1:raise ValueError('prepare overwrote snapshot')
   converter="import osmium,sys;w=osmium.SimpleWriter(sys.argv[2]);[(w.add(x)) for x in osmium.FileProcessor(sys.argv[1])];w.close()"
   call('convert-'+name,[str(ROOT/'.tools/pyosmium/bin/python'),'-c',converter,str(folder/'source.osm'),str(folder/'network.osm.pbf')])
   configdir=runtime/(name+'-config');configdir.mkdir()
   raw,_=call('config-'+name,common(prefix+'-config-'+name,configdir)+[image,'valhalla_build_config','--mjolnir-tile-dir','/data/tiles','--mjolnir-concurrency','1'])
   config=json.loads(raw);config['mjolnir'].update(tile_extract='',traffic_extract='',id_table_size=1000);config['service_limits']['status']['allow_verbose']=True;(folder/'valhalla.json').write_text(json.dumps(config,sort_keys=True,indent=2)+'\n')
   buildname=prefix+'-build-'+name
   builder="import subprocess,pathlib,json,sys;code=subprocess.call(['valhalla_build_tiles','-c','/data/valhalla.json','/data/network.osm.pbf']);print(json.dumps({'build_cgroup_peak_bytes':int(pathlib.Path('/sys/fs/cgroup/memory.peak').read_text()),'cap_bytes':805306368}));sys.exit(code)"
   call('build-'+name,common(buildname,folder)+[image,'python3','-c',builder],timeout=150)
   call('build-resources-'+name,['docker','inspect','--format','{{json .State}}',buildname])
   raw,_=call('seal-'+name,[str(runtime/'maps-graph-host'),'seal','--root',str(folder)]);manifests[name]=json.loads(raw)
   call('verify-'+name,[str(runtime/'maps-graph-host'),'verify','--root',str(folder)])
   _,code=call('seal-conflict-'+name,[str(runtime/'maps-graph-host'),'seal','--root',str(folder)],required=False)
   if code!=1:raise ValueError('seal overwrote candidate')
  report['manifests']=manifests
  report['repeat_build_bytes_equal']=manifests['g1']==manifests['g1r']
  call('network',['docker','network','create','--internal','--label',label,network]);owned.append(('network',network))
  for name in ['g1','g2']:
   args=common(prefix+'-'+name,runtime/name,network,'512m');idx=args.index('--mount');args[idx+1]+=',readonly'
   call('serve-'+name,args+['--detach','--mount','type=bind,src='+str(runtime/'maps-graph')+',dst=/maps-graph,readonly',image,'/maps-graph','serve','--root','/data','--listen','0.0.0.0:8792'])
  wait="import urllib.request,time,sys;\nfor name in sys.argv[1:]:\n for i in range(40):\n  try:urllib.request.urlopen('http://'+name+':8792/readyz',timeout=3).close();break\n  except OSError:time.sleep(.2)\n else:raise RuntimeError('candidate not ready '+name)"
  client('wait-candidates',[wait,prefix+'-g1',prefix+'-g2'])
  args=['docker','run','--rm','--label',label,'--network',network,'--platform','linux/arm64','--memory','128m','--pids-limit','64','--read-only','--cap-drop','ALL','--env','MAPS_GRAPH_FIXTURE=owned-disposable','--env','MAPS_GRAPH_PREFIX='+prefix,'--mount','type=bind,src='+str(runtime)+',dst=/fixtures,readonly','--mount','type=bind,src='+str(results)+',dst=/results','--mount','type=bind,src='+str(runtime/'graph.test')+',dst=/graph.test,readonly',image,'/graph.test','-test.v','-test.run','^TestNativeGraphCandidates$','-test.timeout','45s']
  raw,_=call('native-integration',args,timeout=60)
  cases=['FrozenSourceConfigEngineProfileAndNativeGraphInventories','ActualStatusAndKnownRouteOnBothCandidatePools','PinnedOldPoolSurvivesNewSelectionAndMismatchIsStale','RealEngineMismatchFailsWithoutChangingGoodPool','SupervisorLivenessAndReadinessNameActualCandidate']
  if any('--- PASS: TestNativeGraphCandidates/'+n+' (' not in raw for n in cases):raise ValueError('missing native cases')
  report['cases_passed']+=cases
  # Actual serving corruption is detected despite the engine's in-memory cache.
  tile=next((runtime/'g2/tiles').rglob('*.gph'));original=tile.read_bytes();tile.write_bytes(b'corrupt')
  raw,_=client('corrupt-candidate-ready',[fetch,'http://'+prefix+'-g2:8792/readyz']);observed=json.loads(raw)
  if observed['status']!=503 or observed['body'].get('code')!='GRAPH_UNAVAILABLE':raise ValueError('corrupt candidate declared ready')
  raw,_=client('last-good-during-corruption',[fetch,'http://'+prefix+'-g1:8792/readyz'])
  if json.loads(raw)['status']!=200:raise ValueError('bad candidate changed good pool')
  tile.write_bytes(original);call('restored-verify',[str(runtime/'maps-graph-host'),'verify','--root',str(runtime/'g2')]);report['cases_passed'].append('LiveCorruptionDenialAndLastGoodIsolation')
  call('stop-candidate',['docker','stop','--time','3',prefix+'-g2'])
  raw,_=client('last-good-during-outage',[fetch,'http://'+prefix+'-g1:8792/readyz'])
  if json.loads(raw)['status']!=200:raise ValueError('outage changed good pool')
  call('restart-candidate',['docker','start',prefix+'-g2']);client('wait-restarted',[wait,prefix+'-g2']);report['cases_passed'].append('SupervisorStopRestartAndIndependentGoodPool')
  empty=runtime/'empty';empty.mkdir();(empty/'valhalla.json').write_bytes((runtime/'g1/valhalla.json').read_bytes());(empty/'tiles').mkdir()
  raw,code=call('missing-graph-supervisor',common(prefix+'-empty-supervisor',empty)+['--mount','type=bind,src='+str(runtime/'maps-graph')+',dst=/maps-graph,readonly',image,'/maps-graph','serve','--root','/data'],required=False)
  if code!=1 or json.loads(raw).get('code')!='GRAPH_UNAVAILABLE':raise ValueError('graphless supervisor was not typed unavailable')
  args=common(prefix+'-graphless',empty,network,'256m');call('graphless-engine',args+['--detach',image,'valhalla_service','/data/valhalla.json','1'])
  livewait=wait.replace(':8792/readyz',':8002/status');client('wait-graphless',[livewait,prefix+'-graphless']);raw,_=client('graphless-status',[fetch,'http://'+prefix+'-graphless:8002/status'])
  # Non-verbose status is live even without tiles. A real route must fail.
  emptyroute="import urllib.request,urllib.error,json,sys;body=json.dumps({'locations':[{'lat':12.97,'lon':77.592},{'lat':12.97,'lon':77.608}],'costing':'auto'}).encode();\ntry:\n r=urllib.request.urlopen(urllib.request.Request(sys.argv[1],data=body,headers={'Content-Type':'application/json'}),timeout=3);print(json.dumps({'status':r.status,'body':json.loads(r.read())}))\nexcept urllib.error.HTTPError as e:print(json.dumps({'status':e.code,'body':json.loads(e.read())}))"
  raw,_=client('graphless-route',[emptyroute,'http://'+prefix+'-graphless:8002/route'])
  if json.loads(raw)['status']==200:raise ValueError('graphless native route succeeded')
  report['cases_passed'].append('LiveNativeProcessWithoutGraphCannotStartCandidatePool')
  # Repeat liveness/readiness after mounting the verified development graph,
  # while the independent last-good pool remains available throughout.
  args=common(prefix+'-mounted',runtime/'g1',network,'512m');idx=args.index('--mount');args[idx+1]+=',readonly'
  call('mount-verified-graph',args+['--detach','--mount','type=bind,src='+str(runtime/'maps-graph')+',dst=/maps-graph,readonly',image,'/maps-graph','serve','--root','/data','--listen','0.0.0.0:8792'])
  client('wait-mounted-candidate',[wait,prefix+'-mounted'])
  for path in ['healthz','readyz']:
   raw,_=client('mounted-'+path,[fetch,'http://'+prefix+'-mounted:8792/'+path]);observed=json.loads(raw)
   if observed['status']!=200:raise ValueError('mounted_graph_'+path+'_failed')
   if path=='readyz' and (observed['body']['graph_release']!=manifests['g1']['graph_release'] or observed['body']['profile_release']!='sha256:'+manifests['g1']['profile_sha256'] or observed['body']['canary_metres']<=0):raise ValueError('mounted_graph_provenance_or_route_mismatch')
  report['cases_passed'].append('GraphlessThenVerifiedMountNamesLoadedGraphProfileAndKnownRoute')
  report['candidate_files_sha256']={str(p.relative_to(runtime)):sha(p) for n in ['g1','g1r','g1p','g2'] for p in (runtime/n).rglob('*') if p.is_file()}
  report['runtime_directory']=str(runtime.relative_to(ROOT));report['status']='passed'
 except Exception as e:report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
 finally:
  for kind,name in reversed(owned):
   fmt='{{index .Config.Labels "mapsservice.p09.run"}}' if kind=='container' else '{{index .Labels "mapsservice.p09.run"}}'
   owner,code=call('owner-'+name,['docker',kind,'inspect','--format',fmt,name],required=False)
   if code or owner.strip()!=stamp:report['errors'].append('cleanup owner mismatch '+name);continue
   if kind=='container':call('logs-'+name,['docker','logs','--tail','80',name],required=False)
   _,code=call('cleanup-'+name,['docker','rm','--force',name] if kind=='container' else ['docker','network','rm',name],required=False)
   if code:report['errors'].append('owned cleanup failed '+name)
  if report['inputs_sha256']!={str(p.relative_to(ROOT)):sha(p) for p in paths}:report['errors'].append('inputs changed during run')
  if report['errors']:report['status']='failed'
  if report['status']=='passed':
   import shutil
   shutil.rmtree(runtime)
   report['successful_owned_runtime_removed']=True
  report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(evidence=str((run/'report.json').relative_to(ROOT)),status=report['status'],errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Build one tiny owned curved graph and exercise the native durable-road bridge."""
from pathlib import Path
import datetime as dt,hashlib,json,os,secrets,subprocess,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P10/native-road-runs'/rid;work=ROOT/'.tools/P10/native-roads'/rid
 out.mkdir(parents=True);work.mkdir(parents=True);results=out/'results';results.mkdir();owned=[];prefix='maps-native-roads-'+secrets.token_hex(5);label='mapsservice.roadnative.run='+rid;network=prefix+'-net'
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly -p=2',GOMAXPROCS='2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
 go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
 paths=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/technology/P02-candidates.json',ROOT/'tests/fixtures/osm/config.json',ROOT/'experiments/P02/routing/fixtures/network.osm',ROOT/'internal/nativevalhalla/proto-lock.json',ROOT/'internal/nativevalhalla/COPYING']
 paths += [p for f in ['internal','cmd/maps-graph'] for p in (ROOT/f).rglob('*') if p.suffix in {'.go','.sql'}]
 d=dict(status='running',run_id=rid,started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},engine_image=image,scope='Owned synthetic curved native catalogue, locked protobuf partial/reverse fractions and exact graph/profile bridge. No mounted product, browser selection, source/India/device/production acceptance.',production_ready=False)
 for n in d['inputs_sha256']:
  p=out/'inputs'/(n+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
 def call(name,argv,timeout=120,custom=None,required=True):
  try:p=owned_run(argv,cwd=ROOT,env=custom or env,timeout=timeout);stdout,stderr,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as e:stdout=e.stdout or '';stdout=stdout.decode() if isinstance(stdout,bytes) else stdout;stderr='bounded command timeout';code=124
  (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr);d['commands'].append(dict(name=name,argv=argv,exit_code=code))
  if code and required:raise RuntimeError(name+' failed; retained evidence')
  return stdout
 def container(name,memory='512m',net='none'):
  owned.append(('container',name));return ['docker','run','--name',name,'--label',label,'--platform','linux/arm64','--pull','never','--network',net,'--memory',memory,'--memory-swap',memory,'--cpus','1','--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=32m']
 install_cancellation()
 try:
  if not call('context',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']).strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('Require local Unix Docker')
  call('engine-pin',['docker','image','inspect','--format','{{.Id}}',image])
  call('unit',[go,'test','-race','-count=1','-timeout=60s','-json','./internal/roads','./internal/roadnative','./internal/routinggraph'])
  call('host-build',[go,'build','-trimpath','-buildvcs=false','-o',str(work/'maps-graph-host'),'./cmd/maps-graph'])
  native=dict(env,GOOS='linux',GOARCH='arm64',CGO_ENABLED='0')
  call('integration-build',[go,'test','-tags','integration','-c','-o',str(work/'roadnative.test'),'./internal/roadnative'],custom=native)
  acquired=work/'acquired';acquired.mkdir();graph=work/'g1';graph.mkdir()
  xml=ET.fromstring((ROOT/'experiments/P02/routing/fixtures/network.osm').read_bytes());xml.find('bounds').set('maxlon','77.65');xml.find('bounds').set('maxlat','13.01')
  for nid,lon,lat in [(9001,77.63,12.99),(9002,77.634,12.99),(9003,77.634,12.994),(9011,77.63,12.992),(9012,77.636,12.992),(9021,77.64,12.98),(9022,77.644,12.98),(9031,77.64,12.982),(9032,77.644,12.982),(9041,77.64,13.0),(9042,77.644,13.0),(9043,77.644,13.004),(9044,77.64,13.004),(9045,77.638,13.0)]:
   xml.insert(list(xml).index(xml.find('way')),ET.Element('node',id=str(nid),version='1',lon=str(lon),lat=str(lat)))
  for wid,nodes,level in [(9001,[9001,9002,9003],0),(9002,[9011,9012],1)]:
   way=ET.SubElement(xml,'way',id=str(wid),version='1')
   for n in nodes:ET.SubElement(way,'nd',ref=str(n))
   for k,v in [('highway','residential'),('name','Owned identical name'),('layer',str(level)),('maxspeed','30')]:ET.SubElement(way,'tag',k=k,v=v)
   if level:ET.SubElement(way,'tag',k='bridge',v='yes')
  for wid,nodes,oneway in [(9003,[9021,9022],'yes'),(9004,[9031,9032],'-1'),(9005,[9041,9042,9043,9044,9041],'yes'),(9006,[9045,9041],'no')]:
   way=ET.SubElement(xml,'way',id=str(wid),version='1')
   for n in nodes:ET.SubElement(way,'nd',ref=str(n))
   for k,v in [('highway','residential'),('name','Owned identical name'),('maxspeed','30'),('oneway',oneway)]:ET.SubElement(way,'tag',k=k,v=v)
  data=ET.tostring(xml,encoding='utf-8',xml_declaration=True);digest=hashlib.sha256(data).hexdigest();uri='data/originals/sha256/'+digest[:2]+'/'+digest+'/original';p=acquired/uri;p.parent.mkdir(parents=True);p.write_bytes(data)
  manifest=dict(schema_version=1,source_id='owned-curved-road',record_kind='original',sha256=digest,bytes=len(data),original_object_uri=uri,crs_declared='EPSG:4326',synthetic=True,acquisition_status='acquired',availability_gate='passed')
  (acquired/'manifest.json').write_text(json.dumps(manifest)+'\n');(acquired/'osm-config.json').write_bytes((ROOT/'tests/fixtures/osm/config.json').read_bytes())
  profile=dict(version='auto-smoke-v1',locations=[dict(lon=77.592,lat=12.97),dict(lon=77.608,lat=12.97)],use_highways=.5,min_metres=1732,max_metres=1738)
  (acquired/'profile.json').write_text(json.dumps(profile)+'\n')
  call('prepare',[str(work/'maps-graph-host'),'prepare','--root',str(graph),'--acquired-root',str(acquired),'--manifest','manifest.json','--osm-config','osm-config.json','--profile','profile.json'])
  converter="import osmium,sys;w=osmium.SimpleWriter(sys.argv[2]);[(w.add(x)) for x in osmium.FileProcessor(sys.argv[1])];w.close()"
  call('convert',[str(ROOT/'.tools/pyosmium/bin/python'),'-c',converter,str(graph/'source.osm'),str(graph/'network.osm.pbf')])
  cfgdir=work/'config';cfgdir.mkdir()
  raw=call('config',container(prefix+'-config')+['--mount','type=bind,src='+str(cfgdir)+',dst=/data',image,'valhalla_build_config','--mjolnir-tile-dir','/data/tiles','--mjolnir-concurrency','1'])
  cfg=json.loads(raw);cfg['mjolnir'].update(tile_extract='',traffic_extract='',id_table_size=1000);cfg['service_limits']['status']['allow_verbose']=True;cfg['loki']['use_connectivity']=False;(graph/'valhalla.json').write_text(json.dumps(cfg,sort_keys=True)+'\n')
  call('build-graph',container(prefix+'-build','768m')+['--mount','type=bind,src='+str(graph)+',dst=/data',image,'valhalla_build_tiles','-c','/data/valhalla.json','/data/network.osm.pbf'],timeout=150)
  call('seal',[str(work/'maps-graph-host'),'seal','--root',str(graph)])
  call('network',['docker','network','create','--internal','--label',label,network]);owned.append(('network',network))
  call('serve',container(prefix+'-engine',net=network)+['--detach','--mount','type=bind,src='+str(graph)+',dst=/data,readonly',image,'valhalla_service','/data/valhalla.json','1'])
  wait="import urllib.request,time;\nfor i in range(40):\n try:urllib.request.urlopen('http://"+prefix+"-engine:8002/status',timeout=1).close();break\n except OSError:time.sleep(.2)\nelse:raise RuntimeError('Engine not ready')"
  call('ready',container(prefix+'-ready','128m',network)+[image,'python3','-c',wait])
  call('native',container(prefix+'-test','256m',network)+['--env','MAPS_ROAD_NATIVE_FIXTURE=owned-disposable','--env','MAPS_ENGINE_URL=http://'+prefix+'-engine:8002','--mount','type=bind,src='+str(work)+',dst=/fixtures,readonly','--mount','type=bind,src='+str(results)+',dst=/results',image,'/fixtures/roadnative.test','-test.v','-test.run','^TestNativeRoadBridge$','-test.timeout','50s'],timeout=65)
  if not all((results/n).is_file() for n in ['paths.json','catalog.json','breadth.json','breadth-topology.json','crossing.json']):raise ValueError('Missing native bridge artifacts')
  d['runtime_directory']=str(work.relative_to(ROOT));d['candidate_files_sha256']={str(p.relative_to(work)):sha(p) for p in work.rglob('*') if p.is_file()}
  d['status']='passed'
 except Exception as e:d['errors'].append(type(e).__name__+': '+str(e));d['status']='failed'
 finally:
  for kind,name in reversed(owned):
   field='.Config.Labels' if kind=='container' else '.Labels'
   owner=call('owner-'+name,['docker',kind,'inspect','--format','{{index '+field+' "mapsservice.roadnative.run"}}',name],required=False)
   if owner.strip()!=rid:d['errors'].append('Cleanup owner mismatch '+name);continue
   if kind=='container':call('logs-'+name,['docker','logs','--tail','60',name],required=False)
   call('cleanup-'+name,['docker',kind,'rm','--force',name] if kind=='container' else ['docker',kind,'rm',name],required=False)
  if any(sha(ROOT/n)!=h for n,h in d['inputs_sha256'].items()):d['errors'].append('Input drift')
  if d['errors']:d['status']='failed'
  d.update(finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()})
  (out/'report.json').write_text(json.dumps(d,indent=2)+'\n')
 print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors']),indent=2));return bool(d['errors'])
if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Build a tiny owned graph; exercise the Go adapter against actual pinned engines."""
from pathlib import Path
import datetime,hashlib,json,os,secrets,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P02/routing-adapter'/rid;run.mkdir(parents=True);runtime=ROOT/'.tools/P02'/rid;runtime.mkdir(parents=True);module=ROOT/'experiments/P02/routing';pins=json.loads((ROOT/'config/technology/P02-candidates.json').read_text());image=pins['images']['valhalla']['platforms']['linux/arm64'];prefix='maps-routing-'+secrets.token_hex(5);network=prefix+'-net';label='mapsservice.p02.run='+rid;resources=[];commands=[];errors=[]
 go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'))
 report={'run_id':rid,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'commands':commands,'errors':errors,'scope':'Actual Go adapter against tiny self-authored pinned native-arm64 graphs. No app endpoint, real-source data rights, whole P02 or production acceptance.','image':image,'runtime_directory':str(runtime.relative_to(ROOT)),'production_ready':False}
 def call(name,args,cwd=ROOT,command_env=None,timeout=90,required=True):
  try:p=subprocess.run(args,cwd=cwd,env=command_env or env,capture_output=True,text=True,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as exc:out=exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or '';err='Timed out; subprocess terminated';code=124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append({'name':name,'argv':args,'cwd':str(cwd),'exit_code':code})
  if code and required:raise RuntimeError(name+' failed; retained logs')
  return out,code
 try:
  endpoint,_=call('docker-local',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://'):raise ValueError('Only local Unix Docker allowed')
  call('module-verify',[go,'mod','verify'],cwd=module);call('unit-race',[go,'test','-race','-count=1','-timeout=30s','-json','./...'],cwd=module,timeout=60);call('vet',[go,'vet','./...'],cwd=module)
  formatted,_=call('gofmt',[str(Path(go).parent/'gofmt'),'-l','client.go','client_test.go','cmd'],cwd=module)
  if formatted.strip():raise ValueError('Go formatting drift')
  call('build-integration-client',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'adapter-probe'),'./cmd/probe'],cwd=module,command_env=dict(env,GOOS='linux',GOARCH='arm64',CGO_ENABLED='0'))
  # Conversion is bounded to this self-authored four-node fixture.
  source=module/'fixtures/network.osm'
  if source.stat().st_size>100000:raise ValueError('Tiny fixture bound exceeded')
  converter="import osmium,sys;src,dst=sys.argv[1:];w=osmium.SimpleWriter(dst);[(w.add(x)) for x in osmium.FileProcessor(src)];w.close()"
  call('convert',[str(ROOT/'.tools/pyosmium/bin/python'),'-c',converter,str(source),str(runtime/'network.osm.pbf')])
  common=['docker','run','--rm','--network','none','--platform','linux/arm64','--memory','768m','--cpus','1','--pids-limit','256','--mount','type=bind,src='+str(runtime)+',dst=/data',image]
  raw,_=call('generate-config',common+['valhalla_build_config','--mjolnir-tile-dir','/data/tiles','--mjolnir-concurrency','1']);config=json.loads(raw);config['mjolnir']['tile_extract']='';config['mjolnir']['id_table_size']=1000;(runtime/'valhalla.json').write_text(json.dumps(config,indent=2)+'\n');(run/'valhalla-config.json').write_text(json.dumps(config,indent=2)+'\n')
  call('build-graph',common+['valhalla_build_tiles','-c','/data/valhalla.json','/data/network.osm.pbf'],timeout=120)
  hashes={str(p.relative_to(runtime)):sha(p) for p in (runtime/'tiles').rglob('*') if p.is_file()}
  if not hashes:raise ValueError('No actual graph built')
  graph='sha256:'+hashlib.sha256(json.dumps({'image':image,'input':sha(source),'config':sha(runtime/'valhalla.json'),'tiles':hashes},sort_keys=True).encode()).hexdigest();report['graph_release']=graph;report['graph_files_sha256']=hashes
  other=ROOT/'.tools/P02/20261019T055850.271657Z';old=json.loads((ROOT/'evidence/P02/fixture-probes/20261019T055850.271657Z/report.json').read_text())
  for name,value in old['graph_files_sha256'].items():
   if sha(other/name)!=value:raise ValueError('Ambiguous fixture graph changed')
  graph_b='sha256:'+hashlib.sha256(json.dumps({'image':image,'tiles':old['graph_files_sha256'],'config':sha(other/'valhalla.json')},sort_keys=True).encode()).hexdigest();report['ambiguous_graph_release']=graph_b;report['ambiguous_graph_source_report']='evidence/P02/fixture-probes/20261019T055850.271657Z/report.json'
  oracle_script="import json;from geographiclib.geodesic import Geodesic;print(json.dumps({'distance_m':Geodesic.WGS84.Inverse(12.970,77.592,12.970,77.608)['s12'],'engine_distance_tolerance_m':3,'oracle':'GeographicLib WGS84: straight self-authored low corridor; 3 m engine length/shape serialization budget, not geographic coverage accuracy'}))"
  raw,_=call('independent-oracle',[str(ROOT/'.tools/topology-oracle/bin/python'),'-c',oracle_script]);(run/'distance-oracle.json').write_text(raw)
  call('network',['docker','network','create','--internal','--label',label,network]);resources.append(('network',network))
  for suffix,data in [('main',runtime),('ambiguous',other)]:
   name=prefix+'-'+suffix;args=['docker','run','--detach','--name',name,'--label',label,'--network',network,'--platform','linux/arm64','--memory','512m','--cpus','1','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','128','--tmpfs','/tmp:rw,size=16777216','--mount','type=bind,src='+str(data)+',dst=/data,readonly',image,'valhalla_service','/data/valhalla.json','1'];call('start-'+suffix,args);resources.append(('container',name))
  wait="import urllib.request,sys,time;\nfor base in sys.argv[1:]:\n for i in range(40):\n  try:urllib.request.urlopen(base+'/status',timeout=1).close();break\n  except OSError:time.sleep(.2)\n else:raise RuntimeError('Engine not ready')"
  call('wait-engines',['docker','run','--rm','--network',network,'--memory','128m',image,'python3','-c',wait,'http://'+prefix+'-main:8002','http://'+prefix+'-ambiguous:8002'])
  proofdir=run/'native';proofdir.mkdir();runtime_env=runtime/'probe.env';runtime_env.write_text('MAPS_ENGINE_URL=http://'+prefix+'-main:8002\nMAPS_GRAPH_RELEASE='+graph+'\nMAPS_AMBIGUOUS_ENGINE_URL=http://'+prefix+'-ambiguous:8002\nMAPS_AMBIGUOUS_GRAPH_RELEASE='+graph_b+'\nMAPS_PROBE_OUTPUT=/proof\nMAPS_ORACLE_FILE=/oracle.json\n')
  raw,_=call('go-native-adapter',['docker','run','--rm','--label',label,'--network',network,'--platform','linux/arm64','--memory','128m','--cpus','.5','--read-only','--cap-drop','ALL','--env-file',str(runtime_env),'--mount','type=bind,src='+str(runtime/'adapter-probe')+',dst=/probe,readonly','--mount','type=bind,src='+str(proofdir)+',dst=/proof','--mount','type=bind,src='+str(run/'distance-oracle.json')+',dst=/oracle.json,readonly',image,'/probe'],timeout=120);report['actual']=json.loads(raw)
  if not report['actual']['passed']:raise ValueError('Native adapter assertions failed')
  report['outcome']='passed_go_adapter_native_routing_identity_and_ambiguity'
 except Exception as exc:errors.append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 finally:
  for kind,name in reversed(resources):
   fmt='{{index .Config.Labels "mapsservice.p02.run"}}' if kind=='container' else '{{index .Labels "mapsservice.p02.run"}}';actual,_=call('owner-'+name,['docker',kind,'inspect','--format',fmt,name],required=False)
   if actual.strip()!=rid:errors.append('Cleanup owner mismatch '+name);continue
   args=['docker','rm','--force','--volumes',name] if kind=='container' else ['docker','network','rm',name];_,code=call('cleanup-'+name,args,required=False)
   if code:errors.append('Owned fixture cleanup failed '+name)
  report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();inputs=[Path(__file__),ROOT/'config/technology/P02-candidates.json',ROOT/'experiments/P02/topology/requirements-oracle.lock']+[p for p in module.rglob('*') if p.is_file()];report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in inputs};report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':errors},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())

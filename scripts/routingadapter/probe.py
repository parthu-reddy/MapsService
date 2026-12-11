#!/usr/bin/env python3
"""Fresh bounded candidate routing HTTPS API against supervised pinned native graphs."""
from pathlib import Path
import datetime as dt,hashlib,json,os,secrets,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P09/adapter-runs'/stamp;runtime=ROOT/'.tools/P09/adapter'/stamp
 run.mkdir(parents=True);runtime.mkdir(parents=True);results=run/'results';results.mkdir();prefix='maps-route-'+secrets.token_hex(5);label='mapsservice.route.run='+stamp;network=prefix+'-net';owned=[]
 go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
 image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['valhalla']['platforms']['linux/arm64']
 paths=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',ROOT/'config/technology/P02-candidates.json',ROOT/'contracts/openapi/routing-candidate-v1.json',ROOT/'scripts/routingadapter/check-schema.mjs',ROOT/'apps/web/package-lock.json']
 for folder in ['internal/routinggraph','internal/routing','internal/platform/httpapi','internal/platform/server','cmd/maps-graph']:paths.extend((ROOT/folder).rglob('*.go'))
 report=dict(status='in_progress',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],cases_passed=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},engine_image=image,scope='Fresh native arm64 candidate HTTPS routing adapter on exact copied W01 synthetic graph artifacts. Product API stays unavailable; no coverage, legality corpus, identity, exact-edge/matching or production acceptance.',production_ready=False)
 def call(name,argv,timeout=90,required=True,custom=None):
  start=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=subprocess.run(argv,cwd=ROOT,env=custom or env,capture_output=True,text=True,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as e:out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out;err='bounded command timeout';code=124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);report['commands'].append(dict(name=name,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  if code and required:raise ValueError(name+' failed; retained logs')
  return out,code
 try:
  endpoint,_=call('docker-context',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://') or env.get('DOCKER_HOST') or env.get('DOCKER_CONTEXT'):raise ValueError('local Unix Docker required')
  old=ROOT/'evidence/P09/graph-runs/20261020T124650.910042Z/report.json';d=json.loads(old.read_text())
  if d['status']!='passed' or d['errors']:raise ValueError('W01 graph run failed')
  if any(sha(ROOT/n)!=h for n,h in d['inputs_sha256'].items()) or any(sha(old.parent/n)!=h for n,h in d['artifacts_sha256'].items()):raise ValueError('W01 input/artifact drift')
  source=ROOT/d['runtime_directory']
  for n,h in d['candidate_files_sha256'].items():
   if sha(source/n)!=h:raise ValueError('source graph drift '+n)
  for name in ['g1','g2']:shutil.copytree(source/name,runtime/name)
  report['reused_W01_native_artifacts']=dict(report=str(old.relative_to(ROOT)),sha256=sha(old),source=str(source.relative_to(ROOT)),copy_destination=str(runtime.relative_to(ROOT)),all_original_hashes_verified=True)
  call('unit-race',[go,'test','-race','-count=1','-timeout=45s','-json','./internal/routing','./internal/routinggraph'])
  call('vet',[go,'vet','-tags','integration','./internal/routing','./internal/routinggraph'])
  native=dict(env,CGO_ENABLED='0',GOOS='linux',GOARCH='arm64')
  call('native-binary',[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/'maps-graph'),'./cmd/maps-graph'],custom=native)
  call('native-test',[go,'test','-tags','integration','-c','-o',str(runtime/'routing.test'),'./internal/routing'],custom=native)
  oracle="import json;from geographiclib.geodesic import Geodesic;print(json.dumps({n:Geodesic.WGS84.Inverse(lat,77.592,lat,77.608)['s12'] for n,lat in [('g1',12.97),('g2',13.07)]}))"
  raw,_=call('geodesic-oracle',[str(ROOT/'.tools/topology-oracle/bin/python'),'-c',oracle]);(runtime/'oracle.json').write_text(raw);(run/'geodesic-oracle.json').write_text(raw)
  call('network',['docker','network','create','--internal','--label',label,network]);owned.append(('network',network))
  for name in ['g1','g2']:
   container=prefix+'-'+name;owned.append(('container',container))
   call('serve-'+name,['docker','run','--detach','--name',container,'--label',label,'--platform','linux/arm64','--pull','never','--network',network,'--memory','512m','--memory-swap','512m','--cpus','1','--pids-limit','256','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=32m','--mount','type=bind,src='+str(runtime/name)+',dst=/data,readonly','--mount','type=bind,src='+str(runtime/'maps-graph')+',dst=/maps-graph,readonly',image,'/maps-graph','serve','--root','/data','--listen','0.0.0.0:8792'])
  wait="import urllib.request,time,sys;\nfor name in sys.argv[1:]:\n for i in range(40):\n  try:urllib.request.urlopen('http://'+name+':8792/readyz',timeout=3).close();break\n  except OSError:time.sleep(.2)\n else:raise RuntimeError('candidate not ready '+name)"
  call('wait-candidates',['docker','run','--rm','--network',network,'--memory','128m',image,'python3','-c',wait,prefix+'-g1',prefix+'-g2'])
  args=['docker','run','--rm','--label',label,'--network',network,'--platform','linux/arm64','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','128','--read-only','--cap-drop','ALL','--env','MAPS_ROUTE_FIXTURE=owned-disposable','--env','MAPS_ROUTE_PREFIX='+prefix,'--mount','type=bind,src='+str(runtime)+',dst=/fixtures,readonly','--mount','type=bind,src='+str(results)+',dst=/results','--mount','type=bind,src='+str(runtime/'routing.test')+',dst=/routing.test,readonly',image,'/routing.test','-test.v','-test.run','^TestNativeCandidateRoutingAPI$','-test.timeout','60s']
  raw,_=call('native-https',args,timeout=75)
  cases=['NativeGraphAwareCapabilityDiscovery','ExactNamedCoordinatesPolyline6SIAndStaticETA','OrderedRepeatedWaypointsAndInclusiveLocationBounds','UnsupportedModesOptionsAndMalformedBounds','GraphPinningStaleContextAndDefaultProductIsolation','NetworkQuotaCannotBeBypassedWithForwardedIdentity','NativeProxyCancellationBusyOutageAndRecoveredCapacity']
  if any('--- PASS: TestNativeCandidateRoutingAPI/'+n+' (' not in raw for n in cases):raise ValueError('missing native inventory')
  report['cases_passed']=cases
  call('http-schema',['node','scripts/routingadapter/check-schema.mjs',str(results/'http.jsonl')])
  report['https_observations']=len((results/'http.jsonl').read_text().splitlines())
  report['candidate_files_sha256']={str(p.relative_to(runtime)):sha(p) for n in ['g1','g2'] for p in (runtime/n).rglob('*') if p.is_file()}
  report['runtime_directory']=str(runtime.relative_to(ROOT));report['binary_sha256']={n:sha(runtime/n) for n in ['maps-graph','routing.test']};report['status']='passed'
 except Exception as e:report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
 finally:
  for kind,name in reversed(owned):
   fmt='{{index .Config.Labels "mapsservice.route.run"}}' if kind=='container' else '{{index .Labels "mapsservice.route.run"}}';owner,code=call('owner-'+name,['docker',kind,'inspect','--format',fmt,name],required=False)
   if code or owner.strip()!=stamp:report['errors'].append('cleanup owner mismatch '+name);continue
   if kind=='container':call('logs-'+name,['docker','logs','--tail','60',name],required=False);call('resources-'+name,['docker','stats','--no-stream','--format','{{json .}}',name],required=False)
   _,code=call('cleanup-'+name,['docker','rm','--force',name] if kind=='container' else ['docker','network','rm',name],required=False)
   if code:report['errors'].append('owned cleanup failed '+name)
  if report['inputs_sha256']!={str(p.relative_to(ROOT)):sha(p) for p in paths}:report['errors'].append('input drift during run')
  if report['errors']:report['status']='failed'
  report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

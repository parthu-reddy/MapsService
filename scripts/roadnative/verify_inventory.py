#!/usr/bin/env python3
"""Verify complete SDK enumeration against the existing tiny native graph/path."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,secrets,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation,run

def sha(p):
 with p.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--inventory',type=Path,required=True);a=ap.parse_args();install_cancellation();rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P10/native-enumeration-checks'/rid;runtime=ROOT/'.tools/P10/native-enumeration'/rid;out.mkdir(parents=True);runtime.mkdir(parents=True);prefix='maps-road-inventory-'+secrets.token_hex(5);label='mapsservice.road_inventory.run';owned=[];at=time.monotonic()
 report=dict(status='running',commands=[],errors=[],production_ready=False,scope='Complete bounded SDK inventory and explicit grouping/path checks on the existing tiny self-authored graph; no source/national/production/legality admission.')
 go=ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go';env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOMAXPROCS='2')
 def save(): (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 def call(stage,argv,timeout=90,custom=None,required=True):
  print(json.dumps(dict(operation='road_inventory_verify',stage=stage,run_id=rid,event='started')),flush=True);clock=time.monotonic()
  p=run([str(x)for x in argv],cwd=ROOT,env=custom or env,timeout=timeout,grace=5);(out/(stage+'.stdout')).write_text(p.stdout);(out/(stage+'.stderr')).write_text(p.stderr);report['commands'].append(dict(stage=stage,argv=[str(x)for x in argv],exit_code=p.returncode,elapsed_seconds=time.monotonic()-clock));save()
  if p.returncode and required:raise ValueError(stage+'_failed')
  return p.stdout
 def container(name):
  owned.append(('container',name));return ['docker','run','--name',name,'--label',label+'='+rid,'--platform','linux/arm64','--pull','never','--read-only','--memory','256m','--memory-swap','256m','--cpus','1','--pids-limit','64','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=16m','--network',prefix+'-net']
 save()
 try:
  receipt=a.inventory.resolve();receipt.relative_to(ROOT);doc=json.loads(receipt.read_text())
  if doc.get('status')!='passed' or doc.get('errors'):raise ValueError('inventory_not_verified')
  for n,h in doc['inputs_sha256'].items():
   if sha(ROOT/n)!=h:raise ValueError('inventory_input_drift')
  for n,h in doc['artifacts_sha256'].items():
   if sha(receipt.parent/n)!=h:raise ValueError('inventory_artifact_drift')
  graph=ROOT/doc['graph_directory'];seal=json.loads((receipt.parent/'seal.json').read_text());image=seal['EngineImage']
  inputs={str(p.relative_to(ROOT)):sha(p) for folder in ['internal/routinggraph','internal/roadnative','internal/roads'] for p in (ROOT/folder).glob('*.go')}
  for p in [Path(__file__),ROOT/'scripts/roadnative/enumerate.py',ROOT/'scripts/dev/owned_process.py',receipt,ROOT/'go.mod',ROOT/'go.sum']:inputs[str(p.relative_to(ROOT))]=sha(p)
  report['inputs_sha256']=inputs
  for n in inputs:
   if n.endswith('.go') or n.startswith('scripts/'):
    snapshot=out/'sources'/(n+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes((ROOT/n).read_bytes())
  call('focused-race',[go,'test','-race','-count=1','-timeout=45s','./internal/routinggraph','./internal/roadnative','./internal/roads'])
  call('native-build',[go,'test','-tags','integration','-c','-o',runtime/'inventory.test','./internal/roadnative'],custom=dict(env,GOOS='linux',GOARCH='arm64',CGO_ENABLED='0'))
  report['binary_sha256']=sha(runtime/'inventory.test');report['runtime_directory']=str(runtime.relative_to(ROOT))
  if not call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']).strip().startswith('unix://'):raise ValueError('local_docker_required')
  network=prefix+'-net';call('network',['docker','network','create','--internal','--label',label+'='+rid,network]);owned.append(('network',network))
  call('engine',container(prefix+'-engine')+['--detach','--mount','type=bind,src='+str(graph)+',dst=/data,readonly',image,'valhalla_service','/data/valhalla.json','1'])
  probe="import urllib.request,time\nfor _ in range(40):\n try:urllib.request.urlopen('http://"+prefix+"-engine:8002/status',timeout=1).close();break\n except OSError:time.sleep(.2)\nelse:raise RuntimeError('not ready')"
  call('readiness',container(prefix+'-ready')+[image,'python3','-c',probe],20)
  text=call('native-contract',container(prefix+'-test')+['--env','MAPS_ROAD_NATIVE_FIXTURE=owned-disposable','--env','MAPS_ENGINE_URL=http://'+prefix+'-engine:8002','--mount','type=bind,src='+str(graph)+',dst=/fixtures/g1,readonly','--mount','type=bind,src='+str(receipt.parent)+',dst=/inventory,readonly','--mount','type=bind,src='+str(runtime/'inventory.test')+',dst=/inventory.test,readonly',image,'/inventory.test','-test.v','-test.run','^TestNativeCompleteRoadInventory$','-test.timeout','35s'],45)
  if '--- PASS: TestNativeCompleteRoadInventory' not in text or '--- SKIP:' in text:raise ValueError('incomplete_native_inventory')
  if any(sha(ROOT/n)!=h for n,h in inputs.items()):raise ValueError('source_drift')
  report['status']='passed'
 except BaseException as error:report['status']='failed';report['errors'].append(str(error) if isinstance(error,ValueError) else type(error).__name__)
 finally:
  for kind,name in reversed(owned):
   field='.Config.Labels' if kind=='container' else '.Labels'
   p=subprocess.run(['docker',kind,'inspect','--format','{{index '+field+' "'+label+'"}}',name],capture_output=True,text=True,timeout=10)
   if p.returncode or p.stdout.strip()!=rid:report['errors'].append('cleanup_owner_unknown');continue
   argv=['docker','rm','-f',name] if kind=='container' else ['docker','network','rm',name]
   p=subprocess.run(argv,capture_output=True,text=True,timeout=15)
   if p.returncode:report['errors'].append('owned_cleanup_failed')
  if report['errors']:report['status']='failed'
  report.update(elapsed_seconds=time.monotonic()-at,artifacts_sha256={str(p.relative_to(out)):sha(p)for p in out.rglob('*')if p.is_file() and p!=out/'report.json'});save()
 print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors'])),flush=True);return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

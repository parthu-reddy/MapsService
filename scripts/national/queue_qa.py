#!/usr/bin/env python3
"""Bounded real-engine observation of the first-party admission queue."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,secrets,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/national'),str(ROOT/'scripts/dev')]
import verify_routing as legacy
from reviewed_routes import cleanup_owned
from owned_process import run,install_cancellation

NATIVE=legacy.NATIVE.split('engine=subprocess.Popen',1)[0]+r'''
engine=subprocess.Popen(['valhalla_service','/qa/valhalla-status.json','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 for attempt in range(100):
  try:fetch('status');break
  except OSError:time.sleep(.1)
 else:raise RuntimeError('NATIVE_NOT_READY')
 status=fetch('status',{'verbose':True});print(json.dumps(dict(operation='native_readiness_diagnostic',version=status.get('version'),has_tiles=status.get('has_tiles'))),flush=True)
 request=json.load(open('/qa/queue-input.json'))['smoke'];body=fetch('route',{'locations':[dict(p,radius=50,search_cutoff=50)for p in request['locations']],'costing':'auto','costing_options':{'auto':{'use_highways':request['use_highways']}},'units':'kilometers'})
 trip=body['trip'];points=shape(trip['legs'][0]['shape']);errors=[max(abs(p[0]-q['lon']),abs(p[1]-q['lat']))for p,q in zip([points[0],points[-1]],request['locations'])];print(json.dumps(dict(operation='native_canary_diagnostic',metres=trip['summary']['length']*1000,duration_seconds=trip['summary']['time'],status=trip.get('status'),units=trip.get('units'),vertices=len(points),max_endpoint_delta_degrees=max(errors))),flush=True)
 result=subprocess.run(['/qa/queue-probe'],capture_output=True,text=True,timeout=35)
 print(result.stdout,flush=True)
 print(result.stderr,file=__import__('sys').stderr,flush=True)
 print(json.dumps(dict(operation='queue_probe_resources',memory_peak_bytes=int(open('/sys/fs/cgroup/memory.peak').read()),cpu_stat=open('/sys/fs/cgroup/cpu.stat').read(),returncode=result.returncode)),flush=True)
 if result.returncode:raise RuntimeError('QUEUE_PROBE_FAILED')
finally:
 engine.terminate()
 try:engine.wait(timeout=3)
 except subprocess.TimeoutExpired:engine.kill();engine.wait(timeout=3)
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['build','policy','input','probe','output']:p.add_argument('--'+key,type=Path,required=True)
 for key in ['build','policy','input','probe']:p.add_argument('--'+key+'-sha256',required=True)
 a=p.parse_args();install_cancellation();at=time.monotonic();rid=secrets.token_hex(8);out=a.output.absolute();legacy.require(out==out.resolve()and out.is_relative_to(ROOT/'evidence')and not out.exists(),'UNSAFE_OUTPUT');out.mkdir(parents=True)
 report=dict(status='failed',operation='routing_queue_native_qa',stage='preflight',run_id=rid,errors=[],production_ready=False);name='maps-routing-qa-'+rid;owned=False
 try:
  data=legacy.document(a.input.absolute(),65536,a.input_sha256);legacy.regular(a.probe.absolute());legacy.require(legacy.sha(a.probe)==a.probe_sha256,'PROBE_CHANGED');graph=legacy.verify_graph(a.build.absolute(),a.build_sha256,a.policy.absolute(),a.policy_sha256);legacy.require(data['graph']=='sha256:'+graph['graph_manifest_sha256']and data['build_sha256']==a.build_sha256,'GRAPH_MISMATCH')
  data['run_id']=rid;(out/'queue-input.json').write_text(json.dumps(data)+'\n');(out/'native.py').write_text(NATIVE)
  serving=json.loads((a.build/'valhalla.json').read_text());serving['service_limits']['status']['allow_verbose']=True;(out/'valhalla-status.json').write_text(json.dumps(serving,indent=2)+'\n');report['observability_override']='Only service_limits.status.allow_verbose=true, matching the existing application serving config; graph/costing/resource settings unchanged.'
  import shutil
  shutil.copyfile(a.probe,out/'queue-probe');(out/'queue-probe').chmod(0o555)
  argv=['docker','run','--name',name,'--label','mapsservice.routing.qa='+name,'--pull','never','--platform','linux/arm64','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--memory','512m','--memory-swap','512m','--cpus','1','--pids-limit','128','--tmpfs','/tmp:rw,size=32m','--env','GOMAXPROCS=2','--mount','type=bind,src='+str(a.build.absolute())+',dst=/output,readonly','--mount','type=bind,src='+str(out)+',dst=/qa,readonly','--entrypoint','python3',legacy.IMAGE,'/qa/native.py'];report['native_argv']=argv;owned=True;report['stage']='native_queue';result=run(argv,cwd=ROOT,timeout=60,grace=5)
  (out/'native.stdout').write_text(result.stdout);(out/'native.stderr').write_text(result.stderr);legacy.require(result.returncode==0,'NATIVE_PROBE_FAILED');events=[json.loads(line)for line in result.stdout.splitlines()if line.startswith('{')];rows=[e for e in events if e.get('operation')=='routing_admission_queue'];resources=[e for e in events if e.get('operation')=='queue_probe_resources'];legacy.require(len(rows)==len(resources)==1 and rows[0]['status']=='passed'and rows[0]['run_id']==rid and resources[0]['memory_peak_bytes']<=512<<20,'QUEUE_OBSERVATIONS_REQUIRED');report.update(status='passed',stage='complete',queue_observation=rows[0],resources=resources[0]);legacy.verify_graph(a.build.absolute(),a.build_sha256,a.policy.absolute(),a.policy_sha256)
  report['inputs_sha256']={str(p.absolute().relative_to(ROOT)):legacy.sha(p)for p in [Path(__file__),ROOT/'scripts/national/verify_routing.py',ROOT/'scripts/national/reviewed_routes.py',a.input,a.probe,a.policy,a.build/'build.json',*sorted((ROOT/'scripts/national/queueprobe').glob('*.go')),*sorted((ROOT/'internal/routinggraph').glob('*.go'))]}
 except Exception as e:report['errors'].append(str(e)if isinstance(e,legacy.Refusal)else'QUEUE_PROBE_UNAVAILABLE')
 finally:
  if owned:
   try:report['cleanup']=cleanup_owned(name)
   except legacy.Refusal:report['status']='failed';report['errors'].append('OWNED_CLEANUP_UNVERIFIED')
 report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat());report['artifacts_sha256']={p.name:legacy.sha(p)for p in out.iterdir()if p.is_file()};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in ['status','operation','stage','run_id','errors','elapsed_seconds']}));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

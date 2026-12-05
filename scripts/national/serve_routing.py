#!/usr/bin/env python3
"""Start the exact existing graph as an owned read-only local development service."""
from pathlib import Path
import argparse,datetime as dt,fcntl,hashlib,json,os,secrets,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run,install_cancellation
IMAGE='ghcr.io/valhalla/valhalla:3.9.3@sha256:d9b50084063960a51beafccaf1261842404547013e2307f13aa3ad8984dba2bf'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write_if_changed(path,raw):
 if not path.exists() or path.read_text()!=raw:path.write_text(raw)
def main():
 ap=argparse.ArgumentParser();ap.add_argument('action',choices=['start','stop','status']);a=ap.parse_args();install_cancellation();at=time.monotonic()
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P09/country-routing-lifecycle'/rid;out.mkdir(parents=True)
 runtime=ROOT/'.tools/national/india-routing/runtime';runtime.mkdir(parents=True,exist_ok=True);lock=(runtime/'lifecycle.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);statefile=runtime/'state.json';state=json.loads(statefile.read_text()) if statefile.is_file() else {};report={'status':'running','operation':'country_routing_lifecycle','run_id':rid,'commands':[],'production_ready':False}
 def call(stage,args,required=True):
  start=time.monotonic();r=run(args,cwd=ROOT,timeout=30,grace=5);i=len(report['commands']);(out/(str(i)+'.stdout')).write_text(r.stdout);(out/(str(i)+'.stderr')).write_text(r.stderr);report['commands'].append({'stage':stage,'argv':args,'exit_code':r.returncode,'elapsed_seconds':time.monotonic()-start})
  if required and r.returncode:raise ValueError('NATIVE_COMMAND_FAILED')
  return r
 def save():statefile.write_text(json.dumps(state,indent=2)+'\n')
 try:
  if not state:state.update(owner='maps-country-routing-'+secrets.token_hex(6));state['container']=state['owner'];save()
  name=state['container'];inspect=call('ownership',['docker','inspect','--format','{{index .Config.Labels "mapsservice.country.routing.owner"}}',name],False)
  if inspect.returncode==0 and inspect.stdout.strip()!=state['owner']:raise ValueError('OWNER_CHANGED')
  if a.action=='stop':
   if inspect.returncode==0:call('stop',['docker','stop','--time','8',name]);state['status']='stopped';save()
  elif a.action=='start':
   graph=ROOT/'.tools/national/india-routing/20261029T-stage-isolated-attempt';qa=ROOT/'evidence/P04/national-routing/20261029T003143.088100Z/approved-stage-isolated-attempt/route-qa-first/report.json';corpus=ROOT/'evidence/P04/national-routing/20261029T003143.088100Z/indexed-source-samples/native-id-filter-first/corpus.json';access=ROOT/'.tools/national/india-routing/source-access-v2/index.bin'
   if sha(graph/'build.json')!='ac0426623c8aefa8334dfd00ddf6fe60b41dce130931eb4c32307ad753e10039':raise ValueError('GRAPH_PIN_CHANGED')
   access_receipt=json.loads(access.with_suffix('.report.json').read_text())
   if access_receipt.get('status')!='passed' or sha(access)!=access_receipt['sha256']:raise ValueError('SOURCE_INDEX_CHANGED')
   serving=json.loads((graph/'valhalla.json').read_text());serving['service_limits']['status']['allow_verbose']=True;serving['thor']['clear_reserved_memory']=True
   for field in ['max_reserved_labels_count_astar','max_reserved_labels_count_bidir_astar','max_reserved_labels_count_dijkstras','max_reserved_labels_count_bidir_dijkstras']:serving['thor'][field]=100000
   serving_file=runtime/'valhalla-serving.json';write_if_changed(serving_file,json.dumps(serving,indent=2)+'\n')
   config={'serving_file':str(serving_file),'serving_sha256':sha(serving_file),'directory':str(graph),'build_sha256':sha(graph/'build.json'),'access_file':str(access),'access_sha256':sha(access),'qa_file':str(qa),'qa_sha256':sha(qa),'corpus_file':str(corpus),'corpus_sha256':sha(corpus),'engine_url':'http://127.0.0.1:8832'}
   write_if_changed(runtime/'config.json',json.dumps(config,indent=2)+'\n')
   if inspect.returncode==0:
    call('retain-previous-logs',['docker','logs','--tail','100',name],False);call('stop-previous',['docker','stop','--time','8',name]);call('remove-previous-owned',['docker','rm',name]);inspect=type('Missing',(),{'returncode':1})()
   if inspect.returncode:
    call('create',['docker','create','--name',name,'--label','mapsservice.country.routing.owner='+state['owner'],'--pull','never','--platform','linux/arm64','--memory','1536m','--memory-swap','1536m','--cpus','1','--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,size=64m','--log-driver','local','--log-opt','max-size=1m','--log-opt','max-file=1','--log-opt','compress=false','-p','127.0.0.1:8832:8002','--mount',f'type=bind,src={graph},dst=/output,readonly','--mount',f'type=bind,src={serving_file},dst=/runtime/valhalla.json,readonly','--entrypoint','valhalla_service',IMAGE,'/runtime/valhalla.json','1'])
   call('start',['docker','start',name]);state.update(status='starting',graph=str(graph),engine_url=config['engine_url'],config=str(runtime/'config.json'));save()
   end=time.monotonic()+30
   while time.monotonic()<end:
    try:
     with urllib.request.urlopen(urllib.request.Request(config['engine_url']+'/status',data=b'{"verbose":true}',headers={'Content-Type':'application/json'}),timeout=2) as response:
      doc=json.load(response)
      if doc.get('version')==IMAGE.split(':')[1].split('@')[0] and doc.get('has_tiles'):break
    except OSError:pass
    time.sleep(.2)
   else:raise ValueError('NATIVE_NOT_READY')
   state['status']='running';save()
  else:
   if inspect.returncode:raise ValueError('NOT_RUNNING')
   with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8832/status',data=b'{"verbose":true}',headers={'Content-Type':'application/json'}),timeout=3) as response:assert json.load(response)['has_tiles']
  report.update(status='passed',state=state)
 except BaseException as error:report.update(status='failed',cause=str(error) if isinstance(error,ValueError) else type(error).__name__)
 report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),inputs_sha256={'scripts/national/serve_routing.py':sha(Path(__file__))});(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'evidence':str((out/'report.json').relative_to(ROOT)),'cause':report.get('cause')}));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

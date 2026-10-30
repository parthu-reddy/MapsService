#!/usr/bin/env python3
"""Owned local real-data map lifecycle. Does not publish or admit a source."""
from pathlib import Path
import fcntl
import argparse,datetime as dt,hashlib,json,os,secrets,signal,socket,subprocess,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation,run as owned_run
GO=ROOT/'.tools/go/go1.27.2-darwin-arm64/go/bin/go'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['start','stop','restart','reload','status','remove']);ap.add_argument('--directory',type=Path,default=ROOT/'.tools/regional/functional-map');ap.add_argument('--bundle',type=Path,default=ROOT/'.tools/regional/bengaluru/v1');ap.add_argument('--port',type=int,default=8810);ap.add_argument('--base',choices=['/','/maps-service/'],default='/');ap.add_argument('--country-config',type=Path,help='Existing verified country preview config.json; display only, no country build');ap.add_argument('--country-routing-config',type=Path,help='Verified local country routing provider config, reusing an existing graph');ap.add_argument('--country-search-config',type=Path,help='Verified restored country search provider config; no import');ap.add_argument('--places-config',type=Path,help='Reviewed compact named-settlement index configuration');ap.add_argument('--postal-directory-config',type=Path,help='Selected original office-directory configuration');ap.add_argument('--postal-geometry-config',type=Path,help='Reviewed direct original PIN boundary range index');a=ap.parse_args();runtime=a.directory.resolve();runtime.mkdir(parents=True,exist_ok=True);lock=(runtime/'lifecycle.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);statepath=runtime/'state.json';state=json.load(open(statepath)) if statepath.exists() else {};rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');receipt=ROOT/'evidence/P13/regional-lifecycle'/rid;receipt.mkdir(parents=True);report=dict(status='running',action=a.action,commands=[],run_id=rid,production_ready=False)
 sources=[Path(__file__),ROOT/'go.mod',ROOT/'go.sum',*list((ROOT/'internal').rglob('*.go')),*list((ROOT/'cmd/maps-release').rglob('*.go')),*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()]]
 report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in sources}
 for p in sources:
  target=receipt/'sources'/(str(p.relative_to(ROOT))+'.snapshot');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOFLAGS='-mod=readonly',GOMAXPROCS='2',npm_config_cache=str(ROOT/'.tools/npm-cache'))
 def save():
  statepath.write_text(json.dumps(state,indent=2)+'\n');
  if (runtime/'application.log').exists():(receipt/'application.log').write_bytes((runtime/'application.log').read_bytes())
  (receipt/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 def call(stage,argv,timeout=90,required=True):
  at=time.monotonic();p=owned_run([str(x) for x in argv],cwd=ROOT,env=env,timeout=timeout,grace=5);i=len(report['commands']);(receipt/f'{i}.stdout').write_text(p.stdout);(receipt/f'{i}.stderr').write_text(p.stderr);report['commands'].append(dict(operation='regional_lifecycle',stage=stage,run_id=rid,argv=[str(x) for x in argv],exit_code=p.returncode,elapsed_seconds=time.monotonic()-at,error_kind='none' if p.returncode==0 else 'command_failed'));save()
  if required and p.returncode:raise ValueError(stage+'_failed')
  return p.stdout.strip(),p.returncode
 def owned(name):
  raw,code=call('resource-ownership',['docker','inspect','--format','{{index .Config.Labels "mapsservice.regional.owner"}}',name],required=False)
  return code==0 and raw==state.get('owner')
 def stop(application_only=False):
  pid=state.get('pid');binary=state.get('binary')
  if pid:
   raw,code=call('process-ownership',['ps','-p',str(pid),'-o','command='],required=False)
   if code==0 and raw==binary:
    os.killpg(pid,signal.SIGTERM)
    for _ in range(100):
     try:
      reaped,_=os.waitpid(pid,os.WNOHANG)
      if reaped:break
     except ChildProcessError:pass
     try:os.kill(pid,0)
     except ProcessLookupError:break
     time.sleep(.1)
    else:
     raw,code=call('process-kill-ownership',['ps','-p',str(pid),'-o','command='],required=False)
     if code==0 and raw==binary:os.killpg(pid,signal.SIGKILL)
   elif code==0 and '<defunct>' not in raw:raise ValueError('process_identity_changed')
   state.pop('pid',None);save()
  if application_only:return
  for name in state.get('containers',[]):
   if owned(name):call('stop-owned-native',['docker','stop','--time','8',name],required=False)
 def wait(url,seconds=90,process=None):
  at=time.monotonic()
  while time.monotonic()-at<seconds:
   if process is not None and process.poll() is not None:raise ValueError('application_startup_failed')
   try:
    with urllib.request.urlopen(url,timeout=3) as r:
     if r.status in [200,204]:return
   except OSError:pass
   time.sleep(.3)
  raise ValueError('readiness_deadline')
 install_cancellation()
 try:
  if a.action in ['stop','restart','remove','reload']:stop(application_only=a.action=='reload')
  if a.action=='status':
   if not state.get('pid'):raise ValueError('not_running')
   wait('http://127.0.0.1:'+str(a.port)+'/readyz',5)
  if a.action=='remove':
   for name in state.get('containers',[]):
    if owned(name):call('remove-owned-native',['docker','rm',name])
   for name in state.get('volumes',[]):
    raw,code=call('volume-ownership',['docker','volume','inspect','--format','{{index .Labels "mapsservice.regional.owner"}}',name],required=False)
    if code==0 and raw==state['owner']:call('remove-owned-volume',['docker','volume','rm',name])
   state.clear();save()
  if a.action in ['start','restart','reload']:
   bundle=a.bundle.resolve();manifest=json.load(open(bundle/'manifest.json'))
   if manifest['mode']!='regional_development':raise ValueError('regional_bundle_required')
   if state.get('pid'):
    wait(state['url'].rsplit(a.base,1)[0]+'/readyz',5);report['status']='already_running';save();print(json.dumps(dict(status=report['status'],url=state['url'],receipt=str(receipt))));return
   if not state.get('owner'):state.update(owner='maps-functional-'+secrets.token_hex(5),containers=[],volumes=[])
   if state.get('bundle') and state['bundle']!=str(bundle):raise ValueError('owned_bundle_changed')
   state.update(bundle=str(bundle),url=f'http://127.0.0.1:{a.port}'+a.base,base=a.base);save()
   for port in ([a.port] if a.action=='reload' else [a.port,a.port+1,a.port+2]):
    with socket.socket() as sock:
     sock.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);sock.bind(('127.0.0.1',port))
   # Native config is already sealed in the bundle. Runtime never edits it.
   search_name=state['owner']+'-search';graph_name=state['owner']+'-graph';volume=state['owner']+'-search-data';state['containers']=[search_name,graph_name];state['volumes']=[volume];save()
   imagepins=json.load(open(ROOT/'config/technology/P02-candidates.json'))['images'];searchimage=json.load(open(ROOT/'config/searchindex/candidate-v1.json'))['engine_image']
   _,code=call('existing-search',['docker','inspect',search_name],required=False)
   if code:
    call('create-volume',['docker','volume','create','--label','mapsservice.regional.owner='+state['owner'],volume])
    script=(ROOT/'scripts/searchindex/native.sh').read_text().replace('/candidate/source.osm','/candidate/source.osm.pbf').replace('127.0.0.1:8080','0.0.0.0:8080');(runtime/'native-search.sh').write_text(script)
    call('create-search',['docker','create','--name',search_name,'--label','mapsservice.regional.owner='+state['owner'],'--pull','never','--memory','2g','--memory-swap','2g','--cpus','1','--pids-limit','256','--tmpfs','/tmp:rw,size=128m','-p',f'127.0.0.1:{a.port+2}:8080','--env','MAPS_SEARCH_FIXTURE=owned-disposable','--mount',f'type=volume,src={volume},dst=/var/lib/postgresql','--mount',f'type=bind,src={bundle}/search,dst=/candidate,readonly','--mount',f'type=bind,src={runtime}/native-search.sh,dst=/native-search.sh,readonly','--entrypoint','/bin/bash',searchimage,'/native-search.sh','restore'])
   elif not owned(search_name):raise ValueError('search_ownership_changed')
   call('start-search',['docker','start',search_name]);wait(f'http://127.0.0.1:{a.port+2}/status?format=json',120)
   _,code=call('existing-graph',['docker','inspect',graph_name],required=False)
   if code:call('create-graph',['docker','create','--name',graph_name,'--label','mapsservice.regional.owner='+state['owner'],'--pull','never','--memory','512m','--memory-swap','512m','--cpus','1','--pids-limit','128','--read-only','--tmpfs','/tmp:rw,size=64m','-p',f'127.0.0.1:{a.port+1}:8002','--mount',f'type=bind,src={bundle}/graph,dst=/output,readonly','--entrypoint','valhalla_service',imagepins['valhalla']['platforms']['linux/arm64'],'/output/valhalla.json','1'])
   elif not owned(graph_name):raise ValueError('graph_ownership_changed')
   call('start-graph',['docker','start',graph_name]);wait(f'http://127.0.0.1:{a.port+1}/status',30)
   binary=runtime/'maps-release'
   # Preserve the previously served build before a source-only reload.
   for old in [binary,*[p for p in (runtime/'web').rglob('*') if p.is_file()]]:
    if old.is_file():
     target=receipt/'prior-runtime'/(str(old.relative_to(runtime))+'.snapshot');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(old.read_bytes())
   call('compile-app',[GO,'build','-o',binary,'./cmd/maps-release'],120)
   web=runtime/'web';web.mkdir(exist_ok=True);env['MAPS_PUBLIC_BASE']=a.base;call('build-web',['npm','--prefix','apps/web','run','build','--','--outDir',str(web)],120)
   config=dict(version=1,mode='regional_development',listen=f'127.0.0.1:{a.port}',public_url=state['url'],web_directory=str(web),regional=dict(directory=str(bundle),manifest_sha256=sha(bundle/'manifest.json'),graph_url=f'http://127.0.0.1:{a.port+1}',search_url=f'http://127.0.0.1:{a.port+2}'))
   country_file=a.country_config or (Path(state['country_config']) if state.get('country_config') else None)
   if country_file:
    country_file=country_file.resolve();country=json.loads(country_file.read_text())['preview'];country['public_url']=f'http://127.0.0.1:{a.port}/';config['country']=country;state['country_config']=str(country_file)
   country_routing_file=a.country_routing_config or (Path(state['country_routing_config']) if state.get('country_routing_config') else None)
   if country_routing_file:
    country_routing_file=country_routing_file.resolve();config['regional']['country_routing']=json.loads(country_routing_file.read_text());state['country_routing_config']=str(country_routing_file)
   country_search_file=a.country_search_config or (Path(state['country_search_config']) if state.get('country_search_config') else None)
   if country_search_file:
    country_search_file=country_search_file.resolve();config['regional']['country_search']=json.loads(country_search_file.read_text());state['country_search_config']=str(country_search_file)
   for option,key in [(a.places_config,'places'),(a.postal_directory_config,'postal_directory'),(a.postal_geometry_config,'postal_geometry')]:
    selected_file=option or (Path(state[key+'_config']) if state.get(key+'_config') else None)
    if selected_file:
     selected_file=selected_file.resolve();config['regional'][key]=json.loads(selected_file.read_text());state[key+'_config']=str(selected_file)
   (runtime/'config.json').write_text(json.dumps(config,indent=2)+'\n');env['MAPS_RELEASE_CONFIG']=str(runtime/'config.json');state['binary']=str(binary);save()
   with (runtime/'application.log').open('ab') as log:
    process=subprocess.Popen([str(binary)],cwd=ROOT,env=env,stdout=log,stderr=log,start_new_session=True)
   state['pid']=process.pid;save();wait(f'http://127.0.0.1:{a.port}/readyz',90,process);state['manifest_sha256']=config['regional']['manifest_sha256'];save()
  report['status']='passed';report['url']=state.get('url');save();print(json.dumps(dict(status='passed',url=state.get('url'),receipt=str(receipt))))
 except BaseException as error:
  report.update(status='failed',error_kind=type(error).__name__,cause=str(error) if isinstance(error,ValueError) else 'operation_interrupted');save()
  if a.action in ['start','restart','reload']:stop(application_only=a.action=='reload')
  raise
if __name__=='__main__':main()

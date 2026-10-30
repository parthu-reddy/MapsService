#!/usr/bin/env python3
"""Own an anonymous HTTPS map preview without changing the local map or board."""
from pathlib import Path
import argparse,datetime as dt,fcntl,hashlib,json,os,re,signal,socket,subprocess,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[2]
RUNTIME=ROOT/'.tools/regional/phone-preview'
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from work_dashboard import env,write,GO

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def now():return dt.datetime.now(dt.timezone.utc).isoformat()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('action',choices=['serve','status','stop']);a=ap.parse_args();RUNTIME.mkdir(parents=True,exist_ok=True);statepath=RUNTIME/'state.json';prior=json.loads(statepath.read_text()) if statepath.exists() else {}
 if a.action=='status':print(json.dumps(prior,indent=2));return
 if a.action=='stop':
  pid=prior.get('supervisor_pid');at=dt.datetime.fromisoformat(prior['heartbeat_at']) if prior.get('heartbeat_at') else None
  command=subprocess.run(['ps','-p',str(pid),'-o','command='],capture_output=True,text=True)
  if not pid or not at or (dt.datetime.now(dt.timezone.utc)-at).total_seconds()>15 or command.returncode or 'scripts/regional/phone_preview.py serve' not in command.stdout:raise ValueError('supervisor_ownership_unavailable')
  os.kill(pid,signal.SIGTERM);print(json.dumps({'status':'stop_requested','supervisor_pid':pid}));return
 lock=(RUNTIME/'supervisor.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 pin=json.loads((ROOT/'config/toolchain/cloudflared.json').read_text());binary=ROOT/'.tools/cloudflared'/pin['version']/'cloudflared'
 if sha(binary)!=pin['binary_sha256']:raise ValueError('cloudflared_hash_mismatch')
 app=RUNTIME/'maps-release'
 if not app.is_file():raise ValueError('build_preview_binary_first')
 local=json.loads((ROOT/'.tools/regional/functional-map/config.json').read_text());assert local['mode']=='regional_development' and local['listen']=='127.0.0.1:8810'
 if (RUNTIME/'web/index.html').is_file():local['web_directory']=str(RUNTIME/'web')
 with urllib.request.urlopen('http://127.0.0.1:8810/readyz',timeout=5) as response:assert response.status==204
 with socket.socket() as sock:sock.bind(('127.0.0.1',8840))
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P13/phone-preview'/rid;out.mkdir(parents=True);start=time.monotonic();children=[];handles=[];install_cancellation()
 state={'status':'starting','run_id':rid,'supervisor_pid':os.getpid(),'started_at':now(),'heartbeat_at':now(),'evidence':str(out.relative_to(ROOT)),'loopback_origin':'http://127.0.0.1:8840','local_map':'http://127.0.0.1:8810/','production_ready':False,'cloudflared_sha256':sha(binary),'application_sha256':sha(app)}
 def save():state['heartbeat_at']=now();write(statepath,state);write(out/'runtime.json',state)
 def event(stage,cause='none'):print(json.dumps({'operation':'phone_preview','stage':stage,'run_id':rid,'elapsed_seconds':round(time.monotonic()-start,3),'error_kind':cause}),flush=True)
 def launch(name,argv,extra=None):
  path=out/(name+'.log');log=path.open('w');handles.append(log);p=subprocess.Popen([str(x) for x in argv],cwd=ROOT,env=dict(env(),**(extra or {})),stdout=log,stderr=log,start_new_session=True);children.append(p);state[name+'_pid']=p.pid;save();return p,path
 try:
  save();event('tunnel_start');empty=RUNTIME/'empty.yml';empty.write_text('{}\n')
  tunnel,log=launch('tunnel',[binary,'tunnel','--config',empty,'--no-autoupdate','--url',state['loopback_origin'],'--protocol','http2','--metrics','127.0.0.1:18840'])
  public=None
  for _ in range(300):
   if tunnel.poll() is not None:raise ValueError('tunnel_process_exited')
   urls=re.findall(r'https://[a-z0-9]+(?:-[a-z0-9]+)*\.trycloudflare\.com',log.read_text())
   if urls:public=urls[0];break
   save();time.sleep(.2)
  if not public:raise ValueError('tunnel_url_deadline')
  state['url']=public+'/';config=dict(local,listen='127.0.0.1:8840',public_url=state['url']);config.pop('country',None);configpath=RUNTIME/'config.json';write(configpath,config)
  application,_=launch('application',[app],{'MAPS_RELEASE_CONFIG':str(configpath)});event('application_start')
  for _ in range(120):
   if application.poll() is not None:raise ValueError('application_process_exited')
   try:
    with urllib.request.urlopen(state['loopback_origin']+'/readyz',timeout=2) as response:
     if response.status==204:break
   except OSError:pass
   save();time.sleep(.25)
  else:raise ValueError('application_readiness_deadline')
  state['status']='running';save();event('ready');print(json.dumps({'url':state['url'],'evidence':str(out.relative_to(ROOT))}),flush=True)
  while True:
   if any(child.poll() is not None for child in children):raise ValueError('owned_child_exited')
   save();time.sleep(2)
 except BaseException as error:
  cancelled=isinstance(error,KeyboardInterrupt) or isinstance(error,RuntimeError) and str(error).startswith('Owned fixture cancelled')
  state['status']='stopped' if cancelled else 'failed';state['error_kind']='cancelled' if cancelled else str(error) if isinstance(error,ValueError) else type(error).__name__;event('shutdown',state['error_kind'])
  if not cancelled:raise
 finally:
  for p in reversed(children):
   try:os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   try:p.wait(timeout=8)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
  for log in handles:log.close()
  state['finished_at']=now();save();event('cleaned')
if __name__=='__main__':
 started=time.monotonic()
 try:main()
 except Exception as error:
  print(json.dumps({'operation':'phone_preview','stage':'preflight_or_supervision','run_id':str(os.getpid()),'elapsed_seconds':round(time.monotonic()-started,3),'error_kind':str(error) if isinstance(error,ValueError) else type(error).__name__}),file=sys.stderr);raise SystemExit(1)

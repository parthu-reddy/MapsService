#!/usr/bin/env python3
"""Start a uniquely owned local Compose fixture; prove network boundaries; clean it."""
from pathlib import Path
import base64,datetime,hashlib,json,os,secrets,subprocess
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P03/stack-network'/rid;run.mkdir(parents=True);runtime=ROOT/'.tools/P03/stack-probe';project='maps-p03-'+secrets.token_hex(5);env=dict(os.environ,BUILDX_CONFIG=str(ROOT/'.tools/buildx'));cmds=[];errors=[];started=False
 base=['docker','compose','--project-name',project,'--file',str(ROOT/'deploy/compose.json'),'--env-file',str(runtime/'compose.env')]
 report={'run_id':rid,'scope':'Owned local Compose network/liveness/private data fixture and nested-base HTTP transport. No production TLS, data-release readiness, full P03 or complete map acceptance.','compose_project':project,'commands':cmds,'errors':errors,'production_ready':False}
 def call(name,argv,required=True,timeout=120):
  try:p=subprocess.run(argv,cwd=ROOT,env=env,text=True,capture_output=True,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as exc:out=exc.stdout.decode() if isinstance(exc.stdout,bytes) else exc.stdout or '';err='Timed out';code=124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);cmds.append({'name':name,'argv':argv,'exit_code':code})
  if code and required:raise RuntimeError(name+' failed; retained logs')
  return out,code
 try:
  endpoint,_=call('endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://'):raise ValueError('Local Unix Docker required')
  call('compose-config',base+['config','--format','json']);started=True;call('compose-start',base+['up','--detach','--wait','--wait-timeout','75'],timeout=180)
  raw,_=call('compose-ps',base+['ps','--format','json']);rows=[json.loads(x) for x in raw.splitlines() if x.startswith('{')]
  if len(rows)!=6:raise ValueError('Expected six isolated foundation services')
  for service in ['database','cache']:
   cid,_=call(service+'-id',base+['ps','--quiet',service]);ports,_=call(service+'-ports',['docker','inspect','--format','{{json .NetworkSettings.Ports}}',cid.strip()]);p=json.loads(ports)
   if p and any(v for v in p.values()):raise ValueError('Private data port published')
  pins=json.loads((ROOT/'config/technology/P02-candidates.json').read_text());client=pins['images']['valhalla']['platforms']['linux/arm64']
  code='''import json,socket,urllib.request,urllib.error,re
base='http://gateway:8080/maps'
def fetch(path,headers=None):
 req=urllib.request.Request(base+path,headers=headers or {})
 try:
  with urllib.request.urlopen(req,timeout=8) as r:return r.status,dict(r.headers),r.read(1000000).decode()
 except urllib.error.HTTPError as e:return e.code,dict(e.headers),e.read(1000000).decode()
code,headers,page=fetch('/');assert code==200 and 'labouffe Maps' in page
js=re.search(r'src="([^"]+\\.js)"',page).group(1);url='http://gateway:8080'+js
with urllib.request.urlopen(url,timeout=8) as r:script=r.read(500000).decode();assert r.status==200
assert '/maps/' in script and 'api/v1/release/' in script
code,headers,body=fetch('/api/v1/capabilities',{'X-Forwarded-Host':'attacker.invalid','X-Forwarded-Proto':'https'});v=json.loads(body);assert code==200 and v['release'] is None and not any(f['available'] for f in v['features'].values()) and 'attacker.invalid' not in body
ready,_,body=fetch('/readyz');assert ready==503 and json.loads(body)['error']['code']=='NOT_READY'
postal,_,body=fetch('/api/v1/postal-codes/at-point?lon=77.59&lat=12.97');assert postal==503 and json.loads(body)['error']['code']=='DATA_RELEASE_UNAVAILABLE'
isolation={}
for name,port in [('database',5432),('cache',6379),('edge',8780),('spatial',8781),('routing',8782)]:
 try:s=socket.create_connection((name,port),timeout=2);s.close();isolation[name]=False
 except OSError:isolation[name]=True
assert all(isolation.values()),isolation
print(json.dumps({'passed':True,'nested_base':'/maps/','html_and_js_http':200,'capabilities_http':code,'ready_http':ready,'postal_http':postal,'untrusted_forwarded_host_reflected':False,'public_network_private_ports_unreachable':isolation,'scope':'HTTP/transport only; no rendered-browser proof'}))
'''
  clientpath=run/'client.py';clientpath.write_text(code);observed,_=call('public-network-client',['docker','run','--rm','--label','mapsservice.p03.run='+rid,'--network',project+'_ingress','--platform','linux/arm64','--memory','128m','--cpus','.5','--read-only','--cap-drop','ALL','--mount','type=bind,src='+str(clientpath)+',dst=/client.py,readonly',client,'python3','/client.py']);report['actual']=json.loads(observed)
  versions,_=call('cache-version',base+['exec','--no-TTY','cache','valkey-server','--version']);report['cache_version']=versions.strip();version,_=call('gateway-version',base+['exec','--no-TTY','gateway','caddy','version']);report['gateway_version']=version.strip();report['outcome']='passed_bounded_network_and_http_transport'
 except Exception as exc:errors.append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 finally:
  if started:
   call('service-logs',base+['logs','--no-color','--tail','60'],required=False)
   call('compose-down-owned-fixture',base+['down','--volumes','--remove-orphans'],required=False)
  report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'deploy/compose.json',ROOT/'deploy/Dockerfile.app',ROOT/'deploy/cache-health.sh',ROOT/'scripts/dev/prepare_stack.py',ROOT/'config/toolchain/stack-images.json']};report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':errors},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())

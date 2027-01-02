#!/usr/bin/env python3
"""The sign-in and sign-out of the Maps page with controlled HTTP responses; no authority/DB acceptance claim."""
import argparse,datetime,hashlib,json,os,re,secrets,select,signal,socket,subprocess,sys,tempfile,time,urllib.parse,urllib.request,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
sys.path.insert(0,str(ROOT/'scripts/testing'))
from browser_inventory import verify
def fingerprint(paths,root=ROOT):
 return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()}
def live_fixture_inputs(root=ROOT):
 paths=[root/'tests/fixtures/areas/repair-consent.json',
        *[root/'tests/fixtures/local-stack/postal'/(role+'.json') for role in ['directory','boundaries','coverage']],
        root/'.tools/local-identity/private/java-adapter.json',root/'.tools/local-identity/private/areas-config.json',
        root/'tests/fixtures/discovery/owned.osm',root/'.tools/local-identity/discovery/discovery.json',root/'.tools/local-identity/discovery/candidate/manifest.json',root/'tests/fixtures/local-stack/road-catalog-input.json',root/'.tools/local-identity/private/routing-config.json',root/'.tools/local-identity/routing-graph/manifest.json',root/'.tools/local-identity/routing-fixture/inputs/directions.json',root/'.tools/local-identity/routing-fixture/inputs/analysis-dem.json',root/'deploy/compose.local-analyses.json',*[root/'.tools/local-identity/private/terrain'/name for name in ['config.json','manifest.json','raster.f32']]]
 paths += [root/'examples/public-map-client'/name for name in ['index.html','main.ts','style.css','style.d.ts','tsconfig.json']]
 paths += [root/'tests/e2e/independent-vite.config.ts',root/'tests/fixtures/basemap/oracle.json',root/'tests/fixtures/local-stack/private-overlay-procedures.json',root/'.tools/local-identity/public-maps/snapshot/basemap.mbtiles',root/'.tools/local-identity/public-maps/snapshot/manifest.json']
 if any(not path.is_file() for path in paths):raise ValueError('Live Maps fixture/config input unavailable')
 return paths
def inputs_changed(before,root=ROOT):
 return any(not (root/name).is_file() or hashlib.sha256((root/name).read_bytes()).hexdigest()!=digest for name,digest in before.items())
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base',choices=['/','/maps-service/'],default='/');parser.add_argument('--project',action='append');parser.add_argument('--origin',help='Already configured, browser-trusted HTTPS preview origin');parser.add_argument('--live-stack',action='store_true',help='Real owned synthetic Docker identity/domain journey');parser.add_argument('--grep');parser.add_argument('--budget-seconds',type=int,default=240,help='Live browser global bound; raise only for a selection whose product timer needs it (max 1200)');args=parser.parse_args()
 assert 30<=args.budget_seconds<=1200,'budget out of range'
 if args.origin:
  origin=urllib.parse.urlsplit(args.origin)
  if origin.scheme!='https' or origin.username or origin.password or origin.path not in ('','/') or origin.query or origin.fragment:parser.error('origin must be a clean HTTPS origin')
  args.origin=args.origin.rstrip('/')
 images={};tunnel_tool={}
 if args.live_stack:
  project=os.environ.get('MAPS_LIVE_COMPOSE_PROJECT','maps-local-identity')
  if not re.fullmatch(r'maps-(?:local-identity|review-[a-z0-9]+)',project):parser.error('owned Maps Compose project required')
  local_review=project.startswith('maps-review-') and (args.origin=='https://maps-review.test' or re.fullmatch(r'https://localhost:\d+',args.origin or ''))
  if not local_review and (not args.origin or not re.fullmatch(r'https://[a-z0-9-]+\.trycloudflare\.com',args.origin)):parser.error('live stack requires its configured trusted HTTPS origin')
  private=ROOT/'.tools/local-identity/private'
  if json.loads((private/'java-adapter.json').read_text())['public_origin']!=args.origin or json.loads((private/'areas-config.json').read_text())['mode']!='synthetic':parser.error('owned synthetic fixture and exact origin required')
  services=['edge','gateway','identity','identity-app','identity-database','identity-cache','database','spatial','routing','proxy','public','assets','martin']
  services+=['analysis-'+name for name in ['matrix','isochrones','match','optimise']]
  proof=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "com.docker.compose.project"}} {{.Image}}',*[project+'-'+s+'-1' for s in services]],capture_output=True,text=True,timeout=15)
  lines=proof.stdout.splitlines()
  if proof.returncode or len(lines)!=len(services) or any(not re.fullmatch(project+r' sha256:[0-9a-f]{64}',v) for v in lines):parser.error('owned local Docker image inventory required')
  images={service:line.split()[1] for service,line in zip(services,lines)}
 install_cancellation()
 run=ROOT/'evidence/integration/java-identity/browser'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 children=[];commands=[];status='failed';passed_cells=0;errors=[]
 with tempfile.TemporaryDirectory(prefix='maps-browser-') as private:
  private=Path(private);pkg=ROOT/'tests/e2e'
  sources=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/testing/browser_inventory.py',pkg/'package.json',pkg/'package-lock.json',pkg/'playwright.config.ts',pkg/'maps-session.config.ts',pkg/'maps-live.config.ts',pkg/'recording.ts',pkg/'serve-session.mjs',pkg/'session-vite.config.ts',*list((pkg/'session-app').rglob('*')),*list((ROOT/'apps/web/src').rglob('*.ts')),*list((ROOT/'apps/web/src').rglob('*.tsx')),*list((pkg/('maps-live' if args.live_stack else 'maps-session')).glob('*.ts'))]
  if args.live_stack:sources+=live_fixture_inputs()
  before=fingerprint(sources);web=ROOT/'.tools/local-identity/web';before_web=fingerprint(web.rglob('*'),web) if args.live_stack else {}
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  env=dict(os.environ,MAPS_E2E_RUN_DIR=str(run),MAPS_SESSION_ORIGIN=args.origin or f'https://127.0.0.1:{port}',MAPS_SESSION_BASE=args.base,MAPS_LIVE_GLOBAL_TIMEOUT_MS=str(args.budget_seconds*1000),MAPS_SESSION_TRUSTED_HTTPS='1' if args.origin else '0',PLAYWRIGHT_BROWSERS_PATH=os.environ.get('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.tools/playwright-browsers')))
  if args.live_stack:env['MAPS_LIVE_TEST_PHONE']='9000'+str(secrets.randbelow(1000000)).zfill(6)
  def call(name,argv,cwd=ROOT,extra=None):
   result=owned_run(list(map(str,argv)),cwd=cwd,env=dict(env,**(extra or {})),timeout=args.budget_seconds+10)
   (run/(name+'.log')).write_text(result.stdout+result.stderr);commands.append(dict(name=name,exit_code=result.returncode))
   if result.returncode:raise RuntimeError(name+' failed; evidence retained')
   return result.stdout
  try:
   if not args.origin:
    call('web-build',['npm','exec','--','vite','build','--config',pkg/'session-vite.config.ts','--outDir',private/'web'],ROOT/'apps/web',{'MAPS_PUBLIC_BASE':args.base,'VITE_MAPS_AUTH_MODE':'java'})
    log=(run/'proxy.log').open('w');proxy=subprocess.Popen(['node',str(pkg/'serve-session.mjs'),str(private/'web'),str(private/'ready'),'none',args.base,str(port),'http-loopback','none'],stdout=log,stderr=log,start_new_session=True);children.append((proxy,log))
    deadline=time.monotonic()+8
    while not (private/'ready').exists():
     if proxy.poll() is not None or time.monotonic()>deadline:raise RuntimeError('owned proxy readiness failed')
     time.sleep(.05)
    binary=Path(os.environ.get('MAPS_CLOUDFLARED',str(ROOT/'.tools/cloudflared/2026.10.4/cloudflared')))
    if not binary.is_file():raise RuntimeError('Set MAPS_CLOUDFLARED to the pinned official cloudflared binary')
    version=subprocess.run([str(binary),'version'],capture_output=True,text=True,timeout=8)
    if version.returncode or not re.search(r'cloudflared version 2026\.10\.4\b',version.stdout):raise RuntimeError('Pinned cloudflared 2026.10.4 required')
    tunnel_tool={'version':'2026.10.4','sha256':hashlib.sha256(binary.read_bytes()).hexdigest()}
    tunnel=subprocess.Popen([str(binary),'tunnel','--no-autoupdate','--protocol','http2','--url',f'http://127.0.0.1:{port}'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True,bufsize=0);children.append((tunnel,None))
    deadline=time.monotonic()+120;buffer=b''
    while tunnel.poll() is None and time.monotonic()<deadline:
     readable,_,_=select.select([tunnel.stdout],[],[],1)
     if readable:
      chunk=os.read(tunnel.stdout.fileno(),8192)
      if not chunk:break
      buffer=(buffer+chunk)[-65536:];match=re.search(rb'https://[a-z0-9-]+\.trycloudflare\.com',buffer)
      if match and b'Registered tunnel connection' in buffer:
       env['MAPS_SESSION_ORIGIN']=match[0].decode();env['MAPS_SESSION_TRUSTED_HTTPS']='1';break
    else:raise RuntimeError('Owned ordinary Quick Tunnel did not become ready')
    if env['MAPS_SESSION_TRUSTED_HTTPS']!='1':raise RuntimeError('Owned ordinary Quick Tunnel stopped before readiness')
    commands.append(dict(name='owned-ordinary-quick-tunnel',registered=True,email_gate=False))
    # Registration precedes public DNS for a new Quick Tunnel name; browsers started earlier fail with
    # ERR_NAME_NOT_RESOLVED or a first-navigation timeout. Wait (bounded) until the origin serves the app.
    probe=env['MAPS_SESSION_ORIGIN']+args.base;started=time.monotonic();last='none';attempts=0
    while True:
     attempts+=1
     try:
      with urllib.request.urlopen(probe,timeout=5) as response:
       if response.status==200:break
       last='http_'+str(response.status)
     except urllib.error.HTTPError as error:last='http_'+str(error.code)
     except (urllib.error.URLError,OSError) as error:last=type(getattr(error,'reason',error)).__name__
     if time.monotonic()-started>90:
      commands.append(dict(name='quick-tunnel-origin-ready',ready=False,attempts=attempts,last_error_kind=last,elapsed_ms=round((time.monotonic()-started)*1000)))
      raise RuntimeError('Owned Quick Tunnel origin did not serve the app within 90 s')
     time.sleep(1)
    commands.append(dict(name='quick-tunnel-origin-ready',ready=True,attempts=attempts,last_error_kind=last,elapsed_ms=round((time.monotonic()-started)*1000)))
   call('browser-types',['node',pkg/'node_modules/typescript/bin/tsc','--project',pkg/'tsconfig.json'],pkg)
   argv=['node',pkg/'node_modules/@playwright/test/cli.js','test','--config','maps-live.config.ts' if args.live_stack else 'maps-session.config.ts']
   for project in args.project or []:argv+=['--project',project]
   if args.grep:argv+=['--grep',args.grep]
   planned=json.loads(call('browser-list',[*argv,'--list','--reporter=json'],pkg));(run/'planned-inventory.json').write_text(json.dumps(planned,indent=2)+'\n')
   call('browser',argv,pkg);passed_cells=verify(planned,json.loads((run/'playwright.json').read_text()));status='passed'
  finally:
   for child,log in reversed(children):
    if child.poll() is None:
     os.killpg(child.pid,signal.SIGTERM)
     try:child.wait(timeout=5)
     except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5)
    if log is not None:log.close()
    elif child.stdout is not None:child.stdout.close()
   if inputs_changed(before) or args.live_stack and inputs_changed(before_web,web):status='failed';errors.append('input_drift')
   scope='Rendered real Java/Redis/DB/gateway/Go private-area journey; local synthetic operator grant setup is separate; no production acceptance.' if args.live_stack else __doc__
   (run/'report.json').write_text(json.dumps(dict(status=status,passed_cells=passed_cells,errors=errors,base=args.base,commands=commands,scope=scope,origin=env['MAPS_SESSION_ORIGIN'],certificate_exception=bool(args.live_stack and re.fullmatch(r'https://localhost:\d+',args.origin)),owned_tunnel_stopped=not args.origin,tunnel_tool=tunnel_tool,selection=dict(projects=args.project,grep=args.grep,live_stack=args.live_stack),inputs_sha256=before,browser_package_version=json.loads((pkg/'node_modules/@playwright/test/package.json').read_text())['version'],browser_revisions=json.loads((pkg/'node_modules/playwright-core/browsers.json').read_text()),docker_images=images,served_web_sha256=before_web,production_ready=False),indent=2)+'\n')
 print(run/'report.json')
 if status!='passed':raise SystemExit(1)
if __name__=='__main__':main()

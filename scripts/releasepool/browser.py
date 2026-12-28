#!/usr/bin/env python3
"""Rendered standalone release-pinned MapLibre fixture with five pinned projects."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,re,shutil,socket,subprocess,sys,time,urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
PROJECTS=['chromium-desktop','firefox-desktop','webkit-desktop','chromium-android-emulated','webkit-ios-emulated']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--base',default='/',choices=['/','/maps-service/']);ap.add_argument('--project',choices=PROJECTS,action='append');ap.add_argument('--grep');ap.add_argument('--workspace',action='store_true');a=ap.parse_args()
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P13/pool-browser'/rid;out.mkdir(parents=True);runtime=ROOT/'.tools/P13/pool-browser'/rid;runtime.mkdir(parents=True);assets=runtime/'assets';assets.mkdir()
 report=dict(status='running',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],selection=dict(base=a.base,projects=a.project or PROJECTS,grep=a.grep,kind='selective' if a.project or a.grep else 'full_pool_inventory',workspace=a.workspace),scope='Rendered standalone TypeScript release-pinned MapLibre synthetic GeoJSON/style fixture, real Go coordinator, old/new sessions, uncached area, route/search fixture results, conditionals, expiry/reload and raw credential observations. Publisher controls and expiry clock are isolated test faults, not product identity/publication. No native MVT/glyph/Nominatim integration, physical-device or full original/production acceptance.',production_ready=False)
 env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOFLAGS='-mod=readonly -p=2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),npm_config_cache=str(ROOT/'.tools/npm-cache'),MAPS_E2E_RUN_DIR=str(out))
 files=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'apps/web/src/map/release.ts',ROOT/'apps/web/src/online.ts',ROOT/'apps/web/src/signals.ts',ROOT/'go.mod',ROOT/'go.sum',ROOT/'apps/web/package.json',ROOT/'apps/web/package-lock.json',ROOT/'tests/e2e/package.json',ROOT/'tests/e2e/package-lock.json',ROOT/'tests/e2e/playwright.config.ts',ROOT/'tests/e2e/releasepool.config.ts']+[p for folder in ['internal/releasepool','internal/releases','examples/release-pinned-client','tests/e2e/releasepool'] for p in (ROOT/folder).rglob('*') if p.is_file()]
 files += [ROOT/'tests/fixtures/workflows/replay.json',ROOT/'tests/fixtures/savedroutes/native-directions.json',ROOT/'apps/web/vite.config.ts',ROOT/'apps/web/tsconfig.json',ROOT/'apps/web/index.html',ROOT/'scripts/dev/maplibre-assets.mjs',ROOT/'tests/e2e/release-workspace.config.ts'] + [p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()]
 sys.path.insert(0,str(ROOT/'scripts/testing'))
 from go_closure import project_inputs
 files += [ROOT/'.tools/regional/bengaluru/v1/manifest.json']+[ROOT/'.tools/regional/bengaluru/v1/assets'/n for n in ['glyphs/0-255.pbf','sprites/poi.png','sprites/poi.json','sprites/poi@2x.png','sprites/poi@2x.json']]
 env['MAPS_POOL_NATIVE_ASSETS']=str(ROOT/'.tools/regional/bengaluru/v1/assets')
 files += project_inputs(ROOT,ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go',env,['./internal/releasepool'],report)
 inputs={str(p.relative_to(ROOT)):sha(p) for p in files};report['inputs_sha256']=inputs
 for n in inputs:
  p=out/'inputs'/(n+'.snapshot');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
 def call(name,argv,timeout=120):
  p=owned_run([str(x) for x in argv],cwd=ROOT,env=env,timeout=timeout);(out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);report['commands'].append(dict(name=name,argv=[str(x) for x in argv],exit_code=p.returncode))
  if p.returncode:raise ValueError(name+' failed')
  return p
 child=None;log=None;install_cancellation()
 try:
  go=ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go'
  call('go-version',[go,'version']);call('node-version',['node','--version']);call('npm-version',['npm','--version'])
  for name,value in [('go-version','go1.27.5'),('node-version','v24.16.0'),('npm-version','11.13.0')]:
   if value not in (out/(name+'.stdout')).read_text():raise ValueError('Pinned toolchain mismatch '+name)
  pkg=ROOT/'apps/web';e2e=ROOT/'tests/e2e'
  for folder in [pkg,e2e]:
   if not (folder/'node_modules').exists():call('install-'+folder.name,['npm','--prefix',folder,'ci','--ignore-scripts','--no-audit','--no-fund'])
  for package in ['typescript','maplibre-gl']:
   installed=json.loads((pkg/'node_modules'/package/'package.json').read_text());declared=json.loads((pkg/'package.json').read_text());version={**declared.get('dependencies',{}),**declared.get('devDependencies',{})}[package]
   if installed['version']!=version:raise ValueError('Pinned package mismatch '+package)
  if a.workspace:
   env.update(VITE_PUBLIC_RELEASE_BASE=a.base,MAPS_PUBLIC_BASE=a.base,MAPS_POOL_WORKSPACE='1',MAPS_POOL_REPLAY=str(ROOT/'tests/fixtures/workflows/replay.json'),MAPS_POOL_DIRECTIONS=str(ROOT/'tests/fixtures/savedroutes/native-directions.json'))
   report['scope']='Actual opt-in React workspace using one release client for map assets, rendered search/detail and route controls, style/retry and explicit reload. Real Go coordinator; synthetic GeoJSON/asset index and immutable native public search/directions replay. No new native service, product identity/default mounting, postal/private composition, source/India/device/production acceptance.'
   call('client-typecheck',['npm','--prefix',pkg,'run','typecheck'])
   call('client-build',['node',pkg/'node_modules/vite/bin/vite.js','build',pkg,'--config',pkg/'vite.config.ts','--outDir',assets])
  else:
   tsconfig=dict(compilerOptions=dict(target='ES2022',module='ES2022',moduleResolution='bundler',strict=True,skipLibCheck=True,lib=['ES2022','DOM'],rootDir=str(ROOT),outDir=str(assets),paths={'maplibre-gl':[str(pkg/'node_modules/maplibre-gl/dist/maplibre-gl.d.ts')]}),include=[str(ROOT/'examples/release-pinned-client/*.ts')])
   (runtime/'tsconfig.json').write_text(json.dumps(tsconfig,indent=2)+'\n');call('client-typecheck-build',['node',pkg/'node_modules/typescript/bin/tsc','--project',runtime/'tsconfig.json'])
   # The page's own bundler finds '../online'; a browser that loads the modules as they are needs the file's name.
   for p in assets.rglob('*.js'):p.write_text(re.sub(r"(from\s*|import\s*)(['\"])(\.{1,2}/[^'\"]*?)(?<!\.js)(?<!\.mjs)\2",r"\1\2\3.js\2",p.read_text()))
   shutil.copyfile(ROOT/'examples/release-pinned-client/index.html',assets/'index.html')
   for p in (assets/'examples/release-pinned-client').glob('*.js'):shutil.copyfile(p,assets/p.name)
   # Preserve the shared module's relative import path from /client.js.
   (assets/'client.js').write_text("export * from './apps/web/src/map/release.js';\n")
  call('build-fixture',[go,'test','-tags','integration','-c','-o',runtime/'pools.test','./internal/releasepool'])
  report['build_sha256']={str(p.relative_to(runtime)):sha(p) for p in [runtime/'pools.test',*[p for p in assets.rglob('*') if p.is_file()]]}
  with socket.socket() as listener:listener.bind(('127.0.0.1',0));port=listener.getsockname()[1]
  origin='http://127.0.0.1:'+str(port)
  env.update(MAPS_POOL_BROWSER_FIXTURE='owned-disposable',MAPS_POOL_BASE=a.base,MAPS_POOL_BROWSER_LISTEN='127.0.0.1:'+str(port),MAPS_POOL_BROWSER_ASSETS=str(assets),MAPS_POOL_MAPLIBRE=str(pkg/'node_modules/maplibre-gl/dist'),MAPS_POOL_REQUEST_LOG=str(out/'ingress.jsonl'),MAPS_POOL_BROWSER_ORIGIN=origin)
  log=(out/'fixture.log').open('w');child=subprocess.Popen([str(runtime/'pools.test'),'-test.v','-test.run','^TestBrowserReleaseFixture$','-test.timeout','600s'],cwd=ROOT,env=env,stdout=log,stderr=log,start_new_session=True)
  report['commands'].append(dict(name='owned-fixture',owned_pid=child.pid))
  for _ in range(100):
   if child.poll() is not None:raise ValueError('Fixture exited before ready')
   try:
    with urllib.request.urlopen(origin+a.base,timeout=.5) as response:
     if response.status==200:break
   except OSError:time.sleep(.05)
  else:raise ValueError('Fixture readiness timeout')
  cli=e2e/'node_modules/@playwright/test/cli.js';report['browser_revisions']=json.loads((e2e/'node_modules/playwright-core/browsers.json').read_text())
  call('pinned-browser-install',['node',cli,'install',*sorted({p.split('-')[0] for p in a.project})] if a.project else ['node',cli,'install','chromium','firefox','webkit'],timeout=240)
  argv=['node',cli,'test','--config',e2e/('release-workspace.config.ts' if a.workspace else 'releasepool.config.ts')]
  for project in a.project or []:argv+=['--project',project]
  if a.grep:argv+=['--grep',a.grep]
  call('browser',argv,timeout=650)
  stats=json.loads((out/'playwright.json').read_text())['stats'];report['stats']=stats
  expected=len(a.project or PROJECTS)*(1 if a.grep else 2)
  if stats['expected']!=expected or any(stats.get(k) for k in ['unexpected','skipped','flaky']):raise ValueError('Incomplete browser inventory')
  rows=[json.loads(s) for s in (out/'ingress.jsonl').read_text().splitlines()]
  public=[x for x in rows if '/v1/' in x['path'] or x['path'].endswith('/bootstrap')]
  if not public or any(x['cookie_present'] or x['authorization_present'] for x in public):raise ValueError('Runtime public credentials observed')
  if not any(x['cookie_present'] for x in rows if x['path'].endswith('.js')):raise ValueError('Normal-navigation canary not observed on client assets')
  report['raw_ingress_credential_check']=dict(public_requests=len(public),public_credentials=0,client_canary_seen=True)
  report['status']='passed'
 except Exception as e:report['errors'].append(type(e).__name__+': '+str(e));report['status']='failed'
 finally:
  if child:
   import signal
   if child.poll() is None:
    os.killpg(child.pid,signal.SIGTERM)
    try:child.wait(timeout=5)
    except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=3)
  if log:log.close()
  if any(sha(ROOT/n)!=h for n,h in inputs.items()):report['errors'].append('Input drift');report['status']='failed'
  report['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

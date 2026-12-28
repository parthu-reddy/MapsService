#!/usr/bin/env python3
"""Run pinned isolated browser E2E; retain first failures and owned cleanup."""
from pathlib import Path
import argparse,datetime,json,os,secrets,signal,subprocess,time,urllib.request,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/lib'))
from files import sha256 as sha
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--project',action='append',choices=['chromium-desktop','firefox-desktop','webkit-desktop','chromium-android-emulated','webkit-ios-emulated']);ap.add_argument('--grep',help='Selective run: Playwright title regex; never described as a fresh full suite');ap.add_argument('--suite',choices=['all','editor','map'],default='all');a=ap.parse_args()
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P02/e2e'/rid;run.mkdir(parents=True);runtime=ROOT/'.tools/e2e'/rid;runtime.mkdir(parents=True);pkg=ROOT/'tests/e2e';commands=[];errors=[];children=[];owned=[];label='mapsservice.e2e.run='+rid;prefix='maps-e2e-'+secrets.token_hex(5)
 env=dict(os.environ,PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'),npm_config_cache=str(ROOT/'.tools/npm-cache'),MAPS_E2E_RUN_DIR=str(run));inputs={};report={'run_id':rid,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'commands':commands,'errors':errors,'selection':{'suite':a.suite,'projects':a.project or 'all configured','grep':a.grep,'kind':'selective' if a.grep or a.project or a.suite!='all' else 'full_current_inventory'},'scope':'Actual isolated browser E2E against tiny owned fixtures and pinned native tile/font service. No physical mobile device, full India coverage, source rights or production acceptance.','production_ready':False}
 def call(name,argv,timeout=90,required=True,cwd=ROOT):
  started=datetime.datetime.now(datetime.timezone.utc).isoformat()
  with (run/(name+'.stdout')).open('w') as out,(run/(name+'.stderr')).open('w') as err:
   p=subprocess.Popen(argv,cwd=cwd,env=env,stdout=out,stderr=err,start_new_session=True)
   try:code=p.wait(timeout=timeout)
   except subprocess.TimeoutExpired:
    os.killpg(p.pid,signal.SIGTERM)
    try:p.wait(timeout=5)
    except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait(timeout=3)
    code=124
  commands.append({'name':name,'argv':[str(x) for x in argv],'cwd':str(cwd),'started_at_utc':started,'exit_code':code})
  if code and required:raise RuntimeError(name+' failed; see preserved stdout/stderr')
  return (run/(name+'.stdout')).read_text(),code
 def current_build(folder):
  for p in sorted((ROOT/'evidence/P02'/folder).glob('*/report.json'),reverse=True):
   d=json.loads(p.read_text())
   if d.get('errors') or not d['outcome'].startswith(('built_not_browser','passed_archive')):continue
   if all((ROOT/n).is_file() and sha(ROOT/n)==v for n,v in d['inputs_sha256'].items()):return p,d
  return None,None
 def static(name,directory,tile_origin=None):
  ready=runtime/(name+'-ready.json');log=(run/(name+'-server.log')).open('w');argv=['node',str(pkg/'serve-static.mjs'),str(directory),str(ready)]+([tile_origin] if tile_origin else [])
  child=subprocess.Popen(argv,cwd=ROOT,env=env,stdout=log,stderr=log,start_new_session=True);children.append((child,log));commands.append({'name':name+'-server','argv':argv,'owned_pid':child.pid})
  for _ in range(100):
   if ready.exists():
    origin=json.loads(ready.read_text())['origin']
    with urllib.request.urlopen(origin+('/style.json' if tile_origin else '/'),timeout=3) as response:(run/(name+'-served-'+('style.json' if tile_origin else 'index.html'))).write_bytes(response.read())
    return origin
   if child.poll() is not None:raise RuntimeError(name+' static fixture exited')
   time.sleep(.05)
  raise RuntimeError(name+' fixture readiness timed out')
 sourcefiles=[Path(__file__),ROOT/'AGENTS.md',ROOT/'docs/testing/AUTOMATION.md',*list((pkg/'specs').glob('*.ts')),*[pkg/n for n in ['package.json','package-lock.json','playwright.config.ts','serve-static.mjs']]]
 sourcefiles+=list((ROOT/'experiments/P02/editor-next').glob('*'))
 sourcefiles+=[ROOT/'experiments/P02'/n for n in ['ring-composition.ts','editor-style.ts','editor-vertices.ts','package-lock.json']]
 sourcefiles+=list((ROOT/'experiments/P02/actual-map').glob('*'))+[ROOT/'scripts/technology/prepare_actual_map_preview.py']
 inputs={str(p.relative_to(ROOT)):sha(p) for p in sourcefiles if p.is_file()}
 try:
  if not (pkg/'package-lock.json').is_file():raise ValueError('Missing dependency lock; do not resolve floating packages during acceptance')
  declared=json.loads((pkg/'package.json').read_text())['devDependencies']['@playwright/test']
  installed=pkg/'node_modules/@playwright/test/package.json'
  if not installed.exists() or json.loads(installed.read_text())['version']!=declared:call('locked-install',['npm','--prefix',str(pkg),'ci','--ignore-scripts','--no-audit','--no-fund'],timeout=120)
  engines=sorted({p.split('-')[0] for p in a.project}) if a.project else ['chromium','firefox','webkit']
  cli=pkg/'node_modules/@playwright/test/cli.js';call('browser-install',['node',str(cli),'install',*engines],timeout=240)
  report['browser_package_version']=declared;report['browser_revisions']=json.loads((pkg/'node_modules/playwright-core/browsers.json').read_text())
  if a.suite!='map':
   path,build=current_build('editor-document-builds')
   if not path:call('editor-build',['python3','scripts/technology/build_editor_document_preview.py']);path,build=current_build('editor-document-builds')
   if not path:raise ValueError('No current editor build')
   out=ROOT/'.tools/P02/editor-next-preview'
   if any(sha(out/n)!=v for n,v in build['assets_sha256'].items()):raise ValueError('Editor build asset bytes changed')
   env['MAPS_E2E_EDITOR_URL']=static('editor',out);report['editor_build']={'path':str(path.relative_to(ROOT)),'sha256':sha(path)}
  if a.suite!='editor':
   path,build=current_build('cartographic-preview')
   if not path:raise ValueError('Current tiny cartographic preparation is required; do not create or replace the operator preview automatically')
   fonts=ROOT/'experiments/P02/cartographic/fonts';reference=ROOT/'evidence/P02/fixture-probes/20261019T055850.271657Z/report.json';source=json.loads(reference.read_text());archive=ROOT/source['runtime_directory']/'fixture.mbtiles'
   if sha(archive)!=source['archive']['sha256']:raise ValueError('Recorded native archive hash changed')
   actual_ref=ROOT/'evidence/P01/actual-osm-probes/20261019T090525.437721Z/report.json';actual_source=json.loads(actual_ref.read_text());actual_archive=ROOT/actual_source['runtime_directory']/'fixture.mbtiles'
   if sha(actual_archive)!=actual_source['archive']['sha256']:raise ValueError('Recorded actual OSM archive changed')
   actual_preparation=sorted((ROOT/'evidence/P02/actual-map-preview').glob('*/report.json'))[-1];actual_build=json.loads(actual_preparation.read_text())
   if actual_build.get('errors') or actual_build['outcome']!='prepared_actual_sample_pending_rendered_browser':raise ValueError('Actual sample preview is not prepared')
   if any(sha(ROOT/n)!=v for n,v in actual_build['inputs_sha256'].items()):raise ValueError('Actual sample preview input stale')
   if any(sha(ROOT/'.tools/P02/actual-map-preview'/n)!=v for n,v in actual_build['preview_assets_sha256'].items()):raise ValueError('Actual preview assets changed')
   endpoint,_=call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
   if not endpoint.strip().startswith('unix://'):raise ValueError('Local development Docker required')
   network=prefix+'-ingress';container=prefix+'-martin';call('create-own-network',['docker','network','create','--label',label,network]);owned.append(('network',network))
   image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['martin']['platforms']['linux/arm64'];call('start-own-martin',['docker','run','--detach','--name',container,'--label',label,'--network',network,'--publish','127.0.0.1::3000','--platform','linux/arm64','--memory','384m','--cpus','1','--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=16777216','--mount','type=bind,src='+str(archive)+',dst=/data/fixture.mbtiles,readonly','--mount','type=bind,src='+str(actual_archive)+',dst=/data/bengaluru.mbtiles,readonly','--mount','type=bind,src='+str(fonts)+',dst=/fonts,readonly',image,'--workers','2','--cache-size','32','--font','/fonts','/data/fixture.mbtiles','/data/bengaluru.mbtiles']);owned.append(('container',container))
   raw,_=call('own-martin-port',['docker','port',container,'3000/tcp']);host,port=raw.strip().split(':')
   if host!='127.0.0.1':raise ValueError('Native fixture must publish on loopback only')
   tile_origin='http://127.0.0.1:'+port
   for _ in range(60):
    try:
     with urllib.request.urlopen(tile_origin+'/catalog',timeout=1) as response:
      if response.status==200:break
    except OSError:time.sleep(.1)
   else:raise RuntimeError('Own native tile fixture did not become ready')
   env['MAPS_E2E_TILE_URL']=tile_origin;env['MAPS_E2E_MAP_URL']=static('map',ROOT/'.tools/P02/cartography-preview',tile_origin);env['MAPS_E2E_ACTUAL_URL']=static('actual',ROOT/'.tools/P02/actual-map-preview',tile_origin);report['cartographic_preparation']={'path':str(path.relative_to(ROOT)),'sha256':sha(path),'archive_sha256':sha(archive),'native_image':image,'actual_source_report':str(actual_ref.relative_to(ROOT)),'actual_archive_sha256':sha(actual_archive),'actual_preparation_report':str(actual_preparation.relative_to(ROOT)),'actual_preparation_sha256':sha(actual_preparation)}
  report['fixture_origins']={k:v for k,v in env.items() if k.startswith('MAPS_E2E_') and k.endswith('_URL')}
  argv=['node',str(cli),'test']
  if a.suite!='all':argv.append(a.suite+'.spec.ts')
  for project in a.project or []:argv+=['--project',project]
  if a.grep:argv+=['--grep',a.grep]
  _,code=call('browser-tests',argv,timeout=930,required=False,cwd=pkg)
  results=json.loads((run/'playwright.json').read_text()) if (run/'playwright.json').is_file() else None
  if results is None:errors.append('No actual Playwright result was produced')
  else:
   report['stats']=results['stats']
   if results['stats'].get('expected',0)==0:errors.append('No browser tests passed; setup/empty selection cannot be green')
  if code:errors.append('Browser E2E exited '+str(code)+'; preserve first failures')
  for rel,digest in inputs.items():
   if sha(ROOT/rel)!=digest:errors.append('Input changed during E2E run: '+rel)
  report['outcome']='failed_browser_e2e' if errors else 'passed_selected_browser_e2e'
 except Exception as e:errors.append(type(e).__name__+': '+str(e));report['outcome']='failed_setup_or_execution'
 finally:
  for child,log in reversed(children):
   child.terminate()
   try:child.wait(timeout=8)
   except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=3)
   log.close()
  for kind,name in reversed(owned):
   selector='.Config.Labels' if kind=='container' else '.Labels';raw,_=call('owner-'+kind,['docker',kind,'inspect','--format','{{index '+selector+' "mapsservice.e2e.run"}}',name],required=False)
   if raw.strip()==rid:
    if kind=='container':call('native-service-logs',['docker','logs',name],required=False)
    _,code=call('cleanup-'+kind,['docker','rm','--force','--volumes',name] if kind=='container' else ['docker','network','rm',name],required=False)
    if code:errors.append('Owned '+kind+' cleanup failed')
   else:errors.append('Cleanup owner mismatch '+name)
  if errors and report.get('outcome','').startswith('passed'):report['outcome']='failed_cleanup_or_integrity'
  report['status']='passed' if not errors and report.get('outcome')=='passed_selected_browser_e2e' else 'failed'
  if report['status']=='passed':
   import shutil
   shutil.rmtree(runtime)
   report['successful_owned_runtime_removed']=True
  report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();report['inputs_sha256']=inputs;report['artifacts_sha256']={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'stats':report.get('stats'),'errors':errors},indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())

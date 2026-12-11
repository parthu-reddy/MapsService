#!/usr/bin/env python3
"""Verify the functional regional application with retained native/HTTP/browser proof."""
from pathlib import Path
import argparse,copy,datetime as dt,hashlib,json,os,subprocess,sys,time,urllib.request,urllib.error
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
sys.path.insert(0,str(ROOT/'scripts/testing'))
from browser_inventory import verify as verify_browser_inventory

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def browser_country_routing(config):
 regional=config.get('regional')
 return '1' if isinstance(regional,dict) and isinstance(regional.get('country_routing'),dict) and bool(regional['country_routing']) else '0'

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['http','browser-root','browser-subpath','models'],action='append');ap.add_argument('--grep',help='Explicit affected browser journey selection; discovery and execution must match');ap.add_argument('--project',choices=['chromium-desktop','firefox-desktop'],action='append');ap.add_argument('--runtime-config',type=Path,default=ROOT/'.tools/regional/functional-map/config.json',help='Existing isolated local app configuration for browser checks');ap.add_argument('--browser-port',type=int,default=8810);ap.add_argument('--application-binary',type=Path,default=ROOT/'.tools/regional/functional-map/maps-release');a=ap.parse_args();selected=a.stage or ['http','browser-root','browser-subpath','models'];rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P13/regional-functional'/rid;out.mkdir(parents=True);at=time.monotonic();sources=[p for folder in ['internal','cmd/maps-release','apps/web/src','scripts/regional','tests/e2e/regional'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in ['.go','.ts','.tsx','.py','.mjs','.css']]+[ROOT/'go.mod',ROOT/'go.sum',ROOT/'tests/e2e/regional.config.ts',ROOT/'tests/e2e/releasepool/workspace-fixture.ts',ROOT/'tests/e2e/package-lock.json',ROOT/'tests/e2e/playwright.config.ts',ROOT/'tests/map/directions.test.mjs'];sources+=[ROOT/'evidence/P04/actual-region-runs/20261025T184845.955377Z/oracle.json'];inputs={str(p.relative_to(ROOT)):sha(p) for p in sources};report=dict(status='running',run_id=rid,selection=selected,inputs_sha256=inputs,commands=[],cases_passed=[],errors=[],production_ready=False);env=dict(os.environ,GOTOOLCHAIN='local',GOTELEMETRY='off',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOFLAGS='-mod=readonly',GOMAXPROCS='2',PLAYWRIGHT_BROWSERS_PATH=str(ROOT/'.tools/playwright-browsers'))
 for p in sources:
  dest=out/'sources'/(str(p.relative_to(ROOT))+'.snapshot');dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(p.read_bytes())
 install_cancellation()
 def save():
  report['elapsed_seconds']=time.monotonic()-at;report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p!=out/'report.json'};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 def command(stage,argv,timeout=180,custom=None,required=True):
  started=time.monotonic();p=owned_run([str(x) for x in argv],cwd=ROOT,env=custom or env,timeout=timeout,grace=10);n=len(report['commands']);(out/f'{n}.stdout').write_text(p.stdout);(out/f'{n}.stderr').write_text(p.stderr);report['commands'].append(dict(operation='regional_verification',stage=stage,run_id=rid,argv=[str(x) for x in argv],exit_code=p.returncode,elapsed_seconds=time.monotonic()-started));save();print(json.dumps(dict(stage=stage,exit_code=p.returncode,report=str(out/'report.json'))),flush=True)
  if required and p.returncode:raise ValueError(stage+'_failed')
  return p
 def request(path,body=None,status=200):
  raw=body if isinstance(body,bytes) else json.dumps(body).encode() if body is not None else None;req=urllib.request.Request('http://127.0.0.1:8810'+path,data=raw,headers={'Content-Type':'application/json','Authorization':'must-not-forward','Cookie':'private=must-not-forward'})
  try:r=urllib.request.urlopen(req,timeout=25)
  except urllib.error.HTTPError as e:r=e
  with r:data=r.read((2<<20)+1);code=r.code;headers=dict(r.headers)
  n=len(list((out/'http').glob('*.json'))) if (out/'http').exists() else 0;(out/'http').mkdir(exist_ok=True);(out/'http'/f'{n}.json').write_text(json.dumps(dict(path=path,body=body.decode() if isinstance(body,bytes) else body,status=code,headers=headers,response=data.decode()),indent=2)+'\n')
  if code!=status:raise ValueError('http_status_'+str(code)+'_expected_'+str(status))
  return json.loads(data) if data else None
 def wait(url,seconds=30):
  end=time.monotonic()+seconds
  while time.monotonic()<end:
   try:
    with urllib.request.urlopen(url,timeout=3) as r:
     if r.status==204:return
   except OSError:pass
   time.sleep(.3)
  raise ValueError('application_readiness_timeout')
 def native(name,action):
  state=json.load(open(ROOT/'.tools/regional/functional-map/state.json'));resource=next(n for n in state['containers'] if n.endswith('-'+name));p=command('native-ownership',['docker','inspect','--format','{{index .Config.Labels "mapsservice.regional.owner"}}',resource]);
  if p.stdout.strip()!=state['owner']:raise ValueError('native_owner_changed')
  command(action+'-'+name,['docker',action,resource])
  if action=='stop':outages.add(name)
  else:outages.discard(name)
 extra=None;outages=set()
 try:
  if 'http' in selected and (a.browser_port!=8810 or a.runtime_config!=ROOT/'.tools/regional/functional-map/config.json'):raise ValueError('http_lifecycle_requires_owned_default_runtime')
  if not 1024<=a.browser_port<=65525:raise ValueError('invalid_browser_port')
  if 'http' in selected:
   command('current-application-start',['python3','scripts/regional/run.py','restart'],180)
   pin=request('/api/v1/release/v1/context');assert pin['synthetic'] is False;graph=pin['services']['graph'];search=pin['services']['search'];postal=pin['services']['postal'];c=request(graph+'capabilities');assert len([m for m in c['modes'] if m['available']])==4
   bundle=ROOT/'.tools/regional/bengaluru/v1';command('independent-tile-identities',['node','scripts/regional/verify_tiles.mjs',bundle,out/'tiles-proof.json']);manifest=json.load(open(bundle/'manifest.json'));report['bundle_sha256']=sha(bundle/'manifest.json');report['bundle_files_sha256']=manifest['files_sha256']
   for n,h in manifest['files_sha256'].items():
    if sha(bundle/n)!=h:raise ValueError('bundle_drift')
   q=dict(locations=manifest['smoke']['locations'],profile='car',graph_release=c['graph_release'],coverage_snapshot=c['coverage_snapshot'],profile_gate=c['profile_gate'],exclude_ferries=False,alternatives=False)
   for profile in ['car','truck','bicycle','pedestrian']:
    for canary in manifest['route_canaries']:
     v=copy.deepcopy(q);v.update(profile=profile,locations=canary['locations']);
     if profile=='truck':v['vehicle']=dict(height_m=2,width_m=2,length_m=5,weight_kg=2000)
     result=request(graph+'directions',v);route=result['routes'][0];assert len(result['routes'])==1 and result['alternatives_supported'] is False and canary['min_metres']<=route['distance_m']<=canary['max_metres'] and route['edge_walks'] and route['requested_locations']==canary['locations']
   report['cases_passed'].append('twelve_actual_source_mode_canaries_and_exact_native_walks')
   for name,id in [('Shanti Hospital','osm:node:303924572'),('Canara Bank','osm:node:307414664')]:
    p=request(search+'search?q='+urllib.parse.quote(name)+'&limit=10&lang=en');assert any(f['id']==id for f in p['features']);detail=request(search+'features/'+id+'?lang=en');assert len(detail['features'])==1 and detail['features'][0]['id']==id
   code=request(search+'search?q=pin:560001')['postal'];assert code['geometry_available'] and not code['dataset_complete'] and any(o['name']=='Bengaluru G.P.O.' for o in code['offices']);g=request(postal+'560001/geometry?release_id='+code['release']['release_id']);assert g['properties']['postal_code']=='560001';request(postal+'560001/neighbors?release_id='+code['release']['release_id'],status=422)
   report['cases_passed'].append('actual_search_details_selected_postal_and_incomplete_states')
   bad=copy.deepcopy(q);bad['locations'][1]['lon']=78;request(graph+'directions',bad,422);bad=copy.deepcopy(q);bad['locations'][1]=dict(bad['locations'][0]);request(graph+'directions',bad,400);request(graph+'directions',b'{"profile":"car","profile":"truck"}',400);request(search+'search?q=Canara&unexpected=1',status=400);request(search+'search?q=Canara&q=Bank',status=400);request(postal+'560001?unexpected=1',status=400);request(graph+'capabilities?unexpected=1',status=400)
   report['cases_passed'].append('coverage_duplicates_unknown_fields_and_query_rejection')
   for name in ['graph','search']:
    native(name,'stop');request('/readyz',status=503)
    if name=='graph':request(graph+'directions',q,503)
    else:
     request(search+'search?q=Shanti',status=503)
     request(search+'reverse?lon=77.596&lat=12.974&lang=en',status=503)
     request(graph+'directions',q)
    # These exact independent reads must remain available during either outage.
    mapdoc=request(pin['services']['tiles']+'map.json');request(urllib.parse.urlparse(mapdoc['tilejson']).path)
    request(postal+'560001')
    if name=='search':
     independent=request(search+'search?q=pin:560001');assert independent['postal']['postal_code']=='560001'
     independent=request(search+'search?q=lonlat:77.596,12.974');assert independent['kind']=='coordinate'
    native(name,'start');wait('http://127.0.0.1:8810/readyz');request(graph+'directions',q)
   report['cases_passed'].append('native_outage_recovery_without_rebuild')
   command('application-and-native-restart',['python3','scripts/regional/run.py','restart'],180);new=request('/api/v1/release/v1/context');assert new['release']==pin['release'] and new['services']==pin['services'];request(graph+'directions',q);request(search+'features/osm:node:303924572');report['cases_passed'].append('persistent_restart_and_same_explicit_pin')
  for stage,base,port in [('browser-root','/',a.browser_port),('browser-subpath','/maps-service/',a.browser_port+10)]:
   if stage not in selected:continue
   if base!='/':
    runtime=ROOT/'.tools/regional/subpath-verification'/rid;runtime.mkdir(parents=True);web=runtime/'web';buildenv=dict(env,MAPS_PUBLIC_BASE=base);command('build-subpath',['npm','--prefix','apps/web','run','build','--','--outDir',web],custom=buildenv)
    config=json.load(open(a.runtime_config));config.update(listen=f'127.0.0.1:{port}',public_url=f'http://127.0.0.1:{port}'+base,web_directory=str(web));
    if config.get('country'):config['country']['public_url']=f'http://127.0.0.1:{port}/'
    (runtime/'config.json').write_text(json.dumps(config,indent=2)+'\n');startenv=dict(env,MAPS_RELEASE_CONFIG=str(runtime/'config.json'));log=(out/'subpath-app.log').open('ab');extra=subprocess.Popen([str(a.application_binary)],cwd=ROOT,env=startenv,stdout=log,stderr=log,start_new_session=True);wait(f'http://127.0.0.1:{port}/readyz');log.close()
   browser=out/stage;browser.mkdir();browserenv=dict(env,MAPS_E2E_RUN_DIR=str(browser),MAPS_POOL_BROWSER_ORIGIN=f'http://127.0.0.1:{port}',MAPS_POOL_BASE=base+'api/v1/release/',MAPS_POOL_UI_BASE=base,MAPS_RELEASE_STARTUP='owned-disposable')
   runtime_config=a.runtime_config;runtime_hash=sha(runtime_config);runtime_document=json.loads(runtime_config.read_text());browserenv['MAPS_COUNTRY_ROUTING']=browser_country_routing(runtime_document);browserenv['MAPS_COMPACT_PLACES']='1' if isinstance(runtime_document.get('regional',{}).get('places'),dict) else '0';browserenv['MAPS_POSTAL_GEOMETRY']='1' if isinstance(runtime_document.get('regional',{}).get('postal_geometry'),dict) else '0';report.setdefault('browser_runtime_scope',{})[stage]={'country_routing':browserenv['MAPS_COUNTRY_ROUTING']=='1','runtime_config_sha256':runtime_hash}
   if sha(runtime_config)!=runtime_hash:raise ValueError('browser_runtime_config_changed')
   browser_selection=([*sum((['--project',p] for p in a.project or []),[]),*(['--grep',a.grep] if a.grep else [])]);report['browser_selection']={'grep':a.grep,'projects':a.project}
   discovery=command(stage+'-case-discovery',['node','tests/e2e/node_modules/@playwright/test/cli.js','test','--config','tests/e2e/regional.config.ts',*browser_selection,'--list','--reporter=json'],40,browserenv);planned=json.loads(discovery.stdout)
   (browser/'planned-cases.json').write_text(json.dumps(planned,indent=2)+'\n')
   command(stage,['node','tests/e2e/node_modules/@playwright/test/cli.js','test','--config','tests/e2e/regional.config.ts',*browser_selection],240,browserenv);observed=json.load(open(browser/'playwright.json'));count=verify_browser_inventory(planned,observed);report.setdefault('browser_case_counts',{})[stage]=count;report['cases_passed'].append(stage+'_chromium_firefox')
   if sha(runtime_config)!=runtime_hash:raise ValueError('browser_runtime_config_changed')
   if extra:extra.terminate();extra.wait(timeout=25);extra=None
  if 'models' in selected:
   command('models',['node','--test',*[str(p.relative_to(ROOT)) for p in (ROOT/'tests/map').glob('*.test.mjs')]],120);command('focused-race',[ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go','test','-race','-count=1','./internal/regionalmap','./internal/releasestartup','./internal/routinggraph'],120);report['cases_passed'].append('current_models_and_focused_race')
  if any(sha(ROOT/n)!=h for n,h in inputs.items()):raise ValueError('current_source_drift')
  report['status']='passed'
 except BaseException as error:report.update(status='failed');report['errors'].append(str(error) if isinstance(error,ValueError) else type(error).__name__)
 finally:
  for name in list(outages):
   try:native(name,'start')
   except Exception:report['errors'].append('native_recovery_failed:'+name);report['status']='failed'
  if extra:
   extra.terminate()
   try:extra.wait(timeout=25)
   except subprocess.TimeoutExpired:extra.kill();extra.wait(timeout=5)
  save()
 print(json.dumps(dict(status=report['status'],report=str(out/'report.json'),errors=report['errors'])),flush=True);return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

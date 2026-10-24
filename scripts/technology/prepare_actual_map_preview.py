#!/usr/bin/env python3
"""Expose only the already-built, tiny actual-source archive for local review."""
from pathlib import Path
import argparse,datetime,hashlib,json,secrets,shutil,socket,subprocess,time,urllib.request
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--reuse-native-report',type=Path,help='Rebuild static assets while retaining the explicitly recorded owned native service');args=ap.parse_args()
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P02/actual-map-preview'/rid;run.mkdir(parents=True);base=ROOT/'experiments/P02';out=ROOT/'.tools/P02/actual-map-preview';out.mkdir(parents=True,exist_ok=True);reference=ROOT/'evidence/P01/actual-osm-probes/20261019T090525.437721Z/report.json';d=json.loads(reference.read_text());archive=ROOT/d['runtime_directory']/'fixture.mbtiles';fonts=base/'cartographic/fonts';pins=ROOT/'config/technology/P02-candidates.json';name='maps-real-preview-'+secrets.token_hex(5);network=name+'-ingress';label='mapsservice.p02.run='+rid;owned=[];commands=[];errors=[]
 inputs=[Path(__file__),reference,pins,base/'package-lock.json',base/'tsconfig.json',*list((base/'actual-map').glob('*')),*[p for p in fonts.iterdir() if p.is_file()]];snapshot={str(p.relative_to(ROOT)):sha(p) for p in inputs};report={'run_id':rid,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'commands':commands,'errors':errors,'inputs_sha256':snapshot,'scope':'Local review of one previously acquired/built real Bengaluru OSM sample. No national import/build, production admission or political-data acquisition.','production_admitted':False,'production_ready':False}
 def call(key,argv,required=True):
  p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=45);(run/(key+'.stdout')).write_text(p.stdout);(run/(key+'.stderr')).write_text(p.stderr);commands.append({'name':key,'argv':argv,'exit_code':p.returncode})
  if required and p.returncode:raise RuntimeError(key+' failed; see retained logs')
  return p.stdout
 try:
  retained=None
  if args.reuse_native_report:
   previous=args.reuse_native_report.resolve()
   if not previous.is_relative_to(ROOT/'evidence/P02/actual-map-preview'):raise ValueError('Retained native report must belong to this preview')
   prior=json.loads(previous.read_text());retained=prior['active_resources']
   if prior.get('errors') or prior['archive_sha256']!=sha(archive) or retained['loopback_tile_font_port']!=8789:raise ValueError('Invalid retained native fixture')
   owner=retained['label'].split('=',1)[1]
   for kind in ['container','network']:
    selector='.Config.Labels' if kind=='container' else '.Labels'
    actual=call('retained-'+kind,['docker',kind,'inspect','--format','{{index '+selector+' "mapsservice.p02.run"}}',retained[kind]])
    if actual.strip()!=owner:raise ValueError('Retained preview owner mismatch')
   snapshot[str(previous.relative_to(ROOT))]=sha(previous)
   report['retained_native_report']=str(previous.relative_to(ROOT))
  else:
   with socket.socket() as s:s.bind(('127.0.0.1',8789))
  if sha(archive)!=d['archive']['sha256']:raise ValueError('Actual sample archive hash changed')
  if not call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']).strip().startswith('unix://'):raise ValueError('Local Docker required')
  call('compile',['npm','--prefix',str(base),'exec','--','tsc','-p',str(base/'actual-map/tsconfig.json')])
  for directory in ['vendor','fonts']:(out/directory).mkdir(exist_ok=True)
  for p in fonts.iterdir():
   if p.is_file():shutil.copyfile(p,out/'fonts'/p.name)
  for f in ['maplibre-gl.mjs','maplibre-gl-shared.mjs','maplibre-gl-worker.mjs','maplibre-gl.css']:shutil.copyfile(base/'node_modules/maplibre-gl/dist'/f,out/'vendor'/f)
  shutil.copyfile(base/'actual-map/index.html',out/'index.html')
  stack=['Noto Sans Regular','Noto Sans Kannada Regular','Noto Sans Devanagari Regular'];style={'version':8,'name':'Actual Bengaluru development sample','metadata':{'mapsservice_archive_id':'bengaluru'},'glyphs':'http://127.0.0.1:8789/font/{fontstack}/{range}','font-faces':{n:'http://127.0.0.1:8788/fonts/'+f for n,f in zip(stack,['NotoSans-Regular.ttf','NotoSansKannada-Regular.ttf','NotoSansDevanagari-Regular.ttf'])},'sources':{'fixture':{'type':'vector','tiles':['http://127.0.0.1:8789/bengaluru/{z}/{x}/{y}'],'minzoom':14,'maxzoom':14,'bounds':[77.59,12.97,77.595,12.975],'attribution':'© OpenStreetMap contributors; ODbL https://www.openstreetmap.org/copyright'}},'layers':[{'id':'background','type':'background','paint':{'background-color':'#f1f0e8'}},{'id':'water','type':'fill','source':'fixture','source-layer':'water','paint':{'fill-color':'#8bc6e4'}},{'id':'buildings','type':'fill','source':'fixture','source-layer':'buildings','paint':{'fill-color':'#cec4b2','fill-outline-color':'#9b8b75'}},{'id':'roads-casing','type':'line','source':'fixture','source-layer':'roads','paint':{'line-color':'#b3a58c','line-width':['interpolate',['linear'],['zoom'],14,2,18,12]}},{'id':'roads','type':'line','source':'fixture','source-layer':'roads','paint':{'line-color':['match',['get','class'],['primary','secondary','tertiary'],'#f6d591','#ffffff'],'line-width':['interpolate',['linear'],['zoom'],14,1,18,9]}},{'id':'road-labels','type':'symbol','source':'fixture','source-layer':'roads','layout':{'symbol-placement':'line','text-field':['get','name'],'text-font':stack,'text-size':13},'paint':{'text-color':'#37414a','text-halo-color':'#fff','text-halo-width':1.5}}]}
  (out/'style.json').write_text(json.dumps(style,indent=2)+'\n');call('validate-style',['node',str(base/'node_modules/@maplibre/maplibre-gl-style-spec/dist/gl-style-validate.mjs'),str(out/'style.json')])
  if not retained:
   call('network',['docker','network','create','--label',label,network]);owned.append(('network',network));image=json.loads(pins.read_text())['images']['martin']['platforms']['linux/arm64']
   call('native',['docker','run','--detach','--name',name,'--label',label,'--network',network,'--publish','127.0.0.1:8789:3000','--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=16777216','--mount','type=bind,src='+str(archive)+',dst=/data/bengaluru.mbtiles,readonly','--mount','type=bind,src='+str(fonts)+',dst=/fonts,readonly',image,'--workers','2','--cache-size','32','--font','/fonts','/data/bengaluru.mbtiles']);owned.append(('container',name))
  for _ in range(40):
   try:
    with urllib.request.urlopen('http://127.0.0.1:8789/bengaluru',timeout=1) as response:tilejson=json.load(response)
    break
   except OSError:time.sleep(.2)
  else:raise RuntimeError('Native actual sample did not become ready')
  report.update(outcome='prepared_actual_sample_pending_rendered_browser',source_report=str(reference.relative_to(ROOT)),source_sample_bbox=[77.59,12.97,77.595,12.975],archive_sha256=sha(archive),tilejson=tilejson,active_resources=retained or {'container':name,'network':network,'label':label,'loopback_tile_font_port':8789},preview_assets_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()},serve_command=['python3','-m','http.server','8788','--bind','127.0.0.1','--directory',str(out)])
 except Exception as e:errors.append(type(e).__name__+': '+str(e));report['outcome']='failed'
 finally:
  if errors:
   for kind,target in reversed(owned):
    sel='.Config.Labels' if kind=='container' else '.Labels';actual=call('owner-'+kind,['docker',kind,'inspect','--format','{{index '+sel+' "mapsservice.p02.run"}}',target],False)
    if actual.strip()==rid:call('cleanup-'+kind,['docker','rm','--force','--volumes',target] if kind=='container' else ['docker','network','rm',target],False)
  for rel,digest in snapshot.items():
   if sha(ROOT/rel)!=digest:errors.append('Input changed during preparation: '+rel)
  report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':errors}));return bool(errors)
if __name__=='__main__':raise SystemExit(main())

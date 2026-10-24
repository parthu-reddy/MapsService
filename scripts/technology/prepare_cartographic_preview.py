#!/usr/bin/env python3
"""Verify the real tiny archive, local font/glyph assets and prepare a browser proof."""
from pathlib import Path
import datetime,hashlib,json,secrets,shutil,socket,subprocess,time,urllib.error,urllib.parse,urllib.request
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P02/cartographic-preview'/rid;run.mkdir(parents=True);base=ROOT/'experiments/P02';out=ROOT/'.tools/P02/cartography-preview';out.mkdir(parents=True,exist_ok=True)
 reference=ROOT/'evidence/P02/fixture-probes/20261019T055850.271657Z/report.json';source=json.loads(reference.read_text());archive=ROOT/source['runtime_directory']/'fixture.mbtiles';pins=ROOT/'config/technology/P02-candidates.json';config=json.loads(pins.read_text());fonts=base/'cartographic/fonts';lock=json.loads((fonts/'font-lock.json').read_text());name='maps-carto-'+secrets.token_hex(5);network=name+'-net';label='mapsservice.p02.run='+rid;created=[];commands=[];errors=[];http=[]
 inputs=[Path(__file__),reference,pins,base/'package-lock.json',base/'decode-archive-tile.mjs',*list((base/'cartographic').glob('*')),*list(fonts.glob('*'))];inputs=[p for p in inputs if p.is_file()];snapshot={str(p.relative_to(ROOT)):sha(p) for p in inputs}
 report={'run_id':rid,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'errors':errors,'commands':commands,'http':http,'inputs_sha256':snapshot,'scope':'Actual tiny Planetiler archive/Martin/font-glyph serving and pinned style validation. Browser render/network/complex-script shaping remain unexecuted. No actual India coverage or production acceptance.','browser_acceptance':False,'production_ready':False}
 def call(key,argv,required=True):
  p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=40);(run/(key+'.stdout')).write_text(p.stdout);(run/(key+'.stderr')).write_text(p.stderr);commands.append({'name':key,'command':argv,'exit_code':p.returncode})
  if required and p.returncode:raise RuntimeError(key+' failed; see retained logs')
  return p.stdout
 def request(key,path,expected=200):
  url='http://127.0.0.1:8786'+path
  try:
   with urllib.request.urlopen(url,timeout=8) as r:status,data,headers=r.status,r.read(3_000_001),dict(r.headers)
  except urllib.error.HTTPError as e:status,data,headers=e.code,e.read(),dict(e.headers)
  if len(data)>3_000_000:raise ValueError('Tiny HTTP response limit exceeded')
  (run/(key+'.bin')).write_bytes(data);http.append({'name':key,'url':url,'status':status,'headers':headers,'bytes':len(data),'sha256':sha(run/(key+'.bin'))})
  if status!=expected:raise ValueError(key+' unexpected HTTP '+str(status))
  return data
 try:
  with socket.socket() as s:s.bind(('127.0.0.1',8786))
  if not call('local-docker',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}']).strip().startswith('unix://'):raise ValueError('Local Docker required')
  if sha(archive)!=source['archive']['sha256']:raise ValueError('Source archive no longer matches original native build')
  for rel,digest in source['inputs_sha256'].items():
   if sha(ROOT/rel)!=digest:raise ValueError('Archive build input stale: '+rel)
  for row in lock['files']:
   if sha(fonts/row['file'])!=row['sha256']:raise ValueError('Pinned font mismatch')
  for directory in ['vendor','fonts']:(out/directory).mkdir(exist_ok=True)
  for p in fonts.iterdir():
   if p.is_file():shutil.copyfile(p,out/'fonts'/p.name)
  for rel in ['maplibre-gl.mjs','maplibre-gl-shared.mjs','maplibre-gl-worker.mjs','maplibre-gl.css']:shutil.copyfile(base/'node_modules/maplibre-gl/dist'/rel,out/'vendor'/rel)
  for rel in ['index.html','browser.js']:shutil.copyfile(base/'cartographic'/rel,out/rel)
  # Docker Desktop does not forward the loopback publish on an internal-only
  # bridge here. This dedicated ingress bridge exposes only the named fixture
  # port on host loopback; it is not an egress-isolation or browser-audit proof.
  call('create-network',['docker','network','create','--label',label,network]);created.append(('network',network))
  report['network_scope']='Dedicated fixture ingress bridge; only host 127.0.0.1:8786 is published. Egress isolation is not claimed; actual browser asset audit remains required.'
  image=config['images']['martin']['platforms']['linux/arm64'];report['image']=image
  call('start-martin',['docker','run','--detach','--name',name,'--label',label,'--network',network,'--publish','127.0.0.1:8786:3000','--platform','linux/arm64','--memory','384m','--cpus','1','--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--tmpfs','/tmp:rw,size=16777216','--mount','type=bind,src='+str(archive)+',dst=/data/fixture.mbtiles,readonly','--mount','type=bind,src='+str(fonts)+',dst=/fonts,readonly',image,'--workers','2','--cache-size','32','--font','/fonts','/data/fixture.mbtiles']);created.append(('container',name))
  report['readiness_attempts']=[]
  for i in range(20):
   try:
    with urllib.request.urlopen('http://127.0.0.1:8786/catalog',timeout=1) as r:
     report['readiness_attempts'].append({'attempt':i,'status':r.status})
     if r.status==200:break
   except (OSError,urllib.error.URLError) as e:
    report['readiness_attempts'].append({'attempt':i,'error':str(e)});time.sleep(.25)
  else:raise RuntimeError('Local Martin did not become ready')
  catalog=json.loads(request('catalog','/catalog'));names=list(catalog['fonts']);report['catalog']=catalog
  stack=['Noto Sans Regular','Noto Sans Kannada Regular','Noto Sans Devanagari Regular']
  if not set(stack).issubset(names):raise ValueError('Exact expected font names absent: '+repr(names))
  tilejson=json.loads(request('tilejson','/fixture'));report['tilejson']=tilejson
  request('tile','/fixture/14/11723/7596');call('decode-archive',['node',str(base/'decode-archive-tile.mjs'),str(run/'tile.bin')])
  ranges=sorted({ord(c)//256*256 for c in 'Low Corridor High Corridor Disconnected Parallel Disconnected Flyover Fixture Lake Fixture Building ಪರೀಕ್ಷೆ / परीक्षण'});rows=[]
  for start in ranges:
   key='glyph-'+str(start);request(key,'/font/'+urllib.parse.quote(','.join(stack),safe=',')+'/'+str(start)+'-'+str(start+255));rows.append({'range':str(start)+'-'+str(start+255),'path':str(run/(key+'.bin'))})
  (run/'glyph-files.json').write_text(json.dumps(rows,indent=2)+'\n');call('decode-glyphs',['node',str(base/'cartographic/decode-glyphs.mjs'),str(run/'glyph-files.json')])
  request('unknown-font','/font/DefinitelyMissingFont/0-255',404)
  request('unknown-source','/no-such-source/14/11723/7596',404)
  style={'version':8,'name':'Self-authored tiny archive proof','glyphs':'http://127.0.0.1:8786/font/{fontstack}/{range}','font-faces':{name:'http://127.0.0.1:8787/fonts/'+file for name,file in zip(stack,['NotoSans-Regular.ttf','NotoSansKannada-Regular.ttf','NotoSansDevanagari-Regular.ttf'])},'sources':{'fixture':{'type':'vector','tiles':['http://127.0.0.1:8786/fixture/{z}/{x}/{y}'],'minzoom':14,'maxzoom':14,'bounds':[77.58,12.96,77.62,12.99],'attribution':'MapsService self-authored fixture; not a real map'}},'layers':[
   {'id':'background','type':'background','paint':{'background-color':'#f2f0e7'}},
   {'id':'water','type':'fill','source':'fixture','source-layer':'water','paint':{'fill-color':'#8ac9e8'}},
   {'id':'buildings','type':'fill','source':'fixture','source-layer':'buildings','paint':{'fill-color':'#c1b9a9','fill-outline-color':'#938675'}},
   {'id':'roads','type':'line','source':'fixture','source-layer':'roads','paint':{'line-color':'#c97835','line-width':4}},
   {'id':'road-labels','type':'symbol','source':'fixture','source-layer':'roads','layout':{'symbol-placement':'line','text-field':['get','name'],'text-font':stack,'text-size':13,'text-allow-overlap':True},'paint':{'text-color':'#34302b','text-halo-color':'#fff','text-halo-width':2}},
   {'id':'place-labels','type':'symbol','source':'fixture','source-layer':'labels','layout':{'text-field':['get','name'],'text-font':stack,'text-size':18,'text-allow-overlap':True},'paint':{'text-color':'#19394e','text-halo-color':'#fff','text-halo-width':2}}]}
  known={r['id'] for r in tilejson['vector_layers']}
  if any(l.get('source-layer') not in known for l in style['layers'] if 'source-layer'in l):raise ValueError('Style/archive schema mismatch')
  (out/'style.json').write_text(json.dumps(style,indent=2,ensure_ascii=False)+'\n');shutil.copyfile(out/'style.json',run/'style.json')
  call('validate-style',['node',str(base/'node_modules/@maplibre/maplibre-gl-style-spec/dist/gl-style-validate.mjs'),str(out/'style.json')])
  for rel,digest in snapshot.items():
   if sha(ROOT/rel)!=digest:raise ValueError('Input changed during run: '+rel)
  report['outcome']='passed_archive_style_and_font_http_pending_browser';report['archive_sha256']=sha(archive);report['preview_assets_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file()};report['active_resources']={'container':name,'network':network,'label':label,'loopback_tile_font_port':8786,'purpose':'Keep current local cartographic browser fixture available; preserve unrelated resources'};report['serve_command']=['python3','-m','http.server','8787','--bind','127.0.0.1','--directory',str(out)]
 except Exception as e:errors.append(type(e).__name__+': '+str(e));report['outcome']='failed'
 finally:
  if errors:
   for kind,target in reversed(created):
    key='cleanup-'+kind;actual=call('owner-'+kind,['docker',kind,'inspect','--format','{{index '+('.Config.Labels' if kind=='container' else '.Labels')+' "mapsservice.p02.run"}}',target],False)
    if actual.strip()==rid:
     if kind=='container':call('failed-logs',['docker','logs',target],False)
     call(key,['docker','rm','--force','--volumes',target] if kind=='container' else ['docker','network','rm',target],False)
    else:errors.append('Cleanup owner mismatch '+target)
  report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':errors}));return bool(errors)
if __name__=='__main__':raise SystemExit(main())

#!/usr/bin/env python3
"""Serve one uploaded archive read-only on a private network, inspect one tile."""
from pathlib import Path
import base64,datetime,gzip,hashlib,io,json,secrets,struct,subprocess
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P01/postal-archive'/rid;run.mkdir(parents=True)
 config=ROOT/'config/technology/P02-candidates.json';lock=json.loads(config.read_text());receipt=ROOT/'evidence/P01/resource-intake/20261019T085724.151791Z/report.json';row=next(r for r in json.loads(receipt.read_text())['files'] if r['name'].endswith('.pmtiles'));source=ROOT/row['copied_object_uri'];client=ROOT/'scripts/sources/postal-archive-client.py';decoder=ROOT/'scripts/sources/decode-actual-tile.mjs'
 report={'run_id':rid,'scope':'Private read-only serving of uploaded archive and one tile; no national import/build, canonical geometry, source admission or production deployment','inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),config,receipt,client,decoder]},'source_sha256':row['sha256'],'commands':[],'errors':[],'production_admitted':False};resources=[];prefix='maps-p01-archive-'+secrets.token_hex(4);network=prefix+'-net';server=prefix+'-tiles';label='mapsservice.p01.run='+rid
 def call(key,argv,required=True,timeout=60):
  try:p=subprocess.run(argv,text=True,capture_output=True,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','Timed out',124
  (run/(key+'.stdout')).write_text(out);(run/(key+'.stderr')).write_text(err);report['commands'].append({'name':key,'argv':argv,'exit_code':code})
  if code and required:raise RuntimeError(key+' failed; retained logs')
  return out,code
 try:
  if sha(source)!=row['sha256']:raise ValueError('Source hash mismatch')
  size=source.stat().st_size
  with source.open('rb') as f:
   h=f.read(127)
   if len(h)!=127 or h[:8]!=b'PMTiles\x03':raise ValueError('PMTiles v3 header required')
   sections={}
   for key,offset in [('root',8),('metadata',24),('leaf',40),('tile_data',56)]:
    start,n=struct.unpack_from('<QQ',h,offset)
    if start+n>size:raise ValueError('Archive section exceeds byte size')
    sections[key]={'offset':start,'bytes':n}
   meta=sections['metadata'];assert meta['bytes']<=100_000;f.seek(meta['offset']);raw=f.read(meta['bytes'])
  if h[97]==2:
   with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z:raw=z.read(100_001)
  elif h[97]!=1:raise ValueError('Unsupported metadata compression')
  if len(raw)>100_000:raise ValueError('Metadata decompression cap exceeded')
  report['header']={'version':h[7],'internal_compression':h[97],'tile_compression':h[98],'tile_type':h[99],'minzoom':h[100],'maxzoom':h[101],'sections':sections,'bounds':[x/1e7 for x in struct.unpack_from('<iiii',h,102)]};report['archive_metadata']=json.loads(raw)
  endpoint,_=call('endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
  if not endpoint.strip().startswith('unix://'):raise RuntimeError('Local Unix Docker required')
  call('network',['docker','network','create','--internal','--label',label,network]);resources.append(('network',network))
  call('server',['docker','run','--detach','--name',server,'--label',label,'--network',network,'--platform','linux/arm64','--memory','256m','--cpus','1','--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--mount','type=bind,src='+str(source)+',dst=/data/postal.pmtiles,readonly',lock['images']['martin']['platforms']['linux/arm64'],'/data/postal.pmtiles']);resources.append(('container',server))
  out,_=call('fetch',['docker','run','--rm','--label',label,'--network',network,'--platform','linux/arm64','--memory','128m','--cpus','0.5','--read-only','--cap-drop','ALL','--mount','type=bind,src='+str(client)+',dst=/probe.py,readonly',lock['images']['valhalla']['platforms']['linux/arm64'],'python3','/probe.py','http://'+server+':3000'])
  observed=json.loads(out);tile=base64.b64decode(observed['tile'].pop('base64'),validate=True);(run/'tile.mvt').write_bytes(tile);report['actual']=observed
  decoded,_=call('decode',['node',str(decoder),str(run/'tile.mvt'),'Datagov_Pincode_Boundaries']);report['decoded']=json.loads(decoded);report['outcome']='passed_bounded_archive_interoperability_not_admitted'
 except Exception as exc:report['errors'].append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 finally:
  for kind,name in reversed(resources):
   if kind=='container':
    call('logs',['docker','logs',name],required=False);actual,_=call('label',['docker','inspect','--format','{{index .Config.Labels "mapsservice.p01.run"}}',name],required=False)
    if actual.strip()==rid:call('remove',['docker','rm','--force','--volumes',name],required=False)
   else:
    actual,_=call('network-label',['docker','network','inspect','--format','{{index .Labels "mapsservice.p01.run"}}',name],required=False)
    if actual.strip()==rid:call('remove-network',['docker','network','rm',name],required=False)
  report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'errors':report['errors']},indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())

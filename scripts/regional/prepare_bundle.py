#!/usr/bin/env python3
"""Assemble a hash-pinned local application bundle; never admit/publish data."""
from pathlib import Path
import argparse,hashlib,json,shutil,sqlite3,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import install_cancellation,run as owned_run
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 install_cancellation()
 ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);at=time.monotonic();logs=out/'preparation-logs';logs.mkdir()
 def run(stage,args,timeout=180):
  p=owned_run([str(x) for x in args],cwd=ROOT,timeout=timeout,grace=5);(logs/(stage+'.stdout')).write_text(p.stdout);(logs/(stage+'.stderr')).write_text(p.stderr)
  if p.returncode:raise ValueError(stage+'_failed')
  return p.stdout.encode()
 source=ROOT/'.tools/regional/bengaluru/source-v1';prep=json.loads((source/'preparation.json').read_text());
 if prep['status']!='passed':raise ValueError('source_preparation_required')
 for n,h in prep['files_sha256'].items():
  if sha(source/n)!=h:raise ValueError('source_preparation_drift')
 shutil.copytree(source,out/'source');index=json.loads((out/'source/feature-index.json').read_text());pois=[]
 with (out/'source/features.ndjson').open('rb') as f:
  for id,row in index.items():
   f.seek(row[0]);raw=f.read(row[1]);row.append(hashlib.sha256(raw).hexdigest());v=json.loads(raw)
   if v['category'] and v['supported_coverage'] and v['geometry']['type']=='Point':pois.append(dict(id=id,category=v['category'],lon=v['geometry']['coordinates'][0],lat=v['geometry']['coordinates'][1]))
 (out/'source/feature-index.json').write_text(json.dumps(index,separators=(',',':'))+'\n');(out/'source/poi-index.json').write_text(json.dumps(pois,separators=(',',':'))+'\n')
 # ID tags are a display derivative tied to the unchanged original OSM IDs.
 profile=(ROOT/'experiments/P02/bengaluru-city/profile.yml').read_text();attrs='''          - { key: feature_ref, tag_value: 'maps:feature_ref' }\n          - { key: osm_type, tag_value: 'maps:osm_type' }\n          - { key: osm_id, tag_value: 'maps:osm_id' }\n''';profile=profile.replace('        attributes:\n','        attributes:\n'+attrs);(out/'display-profile.yml').write_text(profile)
 image=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']['planetiler']['platforms']['linux/arm64'];tilework=out/'native-tiles';tilework.mkdir();name='maps-functional-tiles-'+out.name
 argv=['docker','run','--name',name,'--label','mapsservice.regional.preparation='+out.name,'--network','none','--pull','never','--memory','2g','--memory-swap','2g','--cpus','1','--pids-limit','256','--tmpfs','/tmp:rw,exec,size=128m','--mount','type=bind,src='+str(out/'source/display.osm.pbf')+',dst=/input/city.osm.pbf,readonly','--mount','type=bind,src='+str(out/'display-profile.yml')+',dst=/profile.yml,readonly','--mount','type=bind,src='+str(tilework)+',dst=/output','--entrypoint','java',image,'-Xmx1200m','-cp','@/app/jib-classpath-file','com.onthegomap.planetiler.Main','generate-custom','--schema=/profile.yml','--output=/output/region.mbtiles','--tmpdir=/output/tmp','--bounds=77.55,12.92,77.66,13.04','--minzoom=8','--maxzoom=14','--threads=1','--download=false','--fetch-wikidata=false','--mmap-temp=false']
 try:run('tiles',argv,180)
 finally:
  state=subprocess.run(['docker','inspect',name],capture_output=True);(logs/'tiles-container.json').write_bytes(state.stdout)
  if state.returncode==0 and json.loads(state.stdout)[0]['Config']['Labels'].get('mapsservice.regional.preparation')==out.name:subprocess.run(['docker','rm','-f',name],capture_output=True)
 tiles=out/'tiles';tiles.mkdir();db=sqlite3.connect('file:'+str(tilework/'region.mbtiles')+'?mode=ro',uri=True);tilecount=0
 for z,x,tms,data in db.execute('SELECT zoom_level,tile_column,tile_row,tile_data FROM tiles'):
  p=tiles/str(z)/str(x)/(str((1<<z)-1-tms)+'.pbf');p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);tilecount+=1
 db.close()
 # Reuse the existing, exact native routing build, including its native config.
 parent=json.load(open(ROOT/'evidence/P04/actual-region-runs/20261025T184642.157225Z/report.json'))
 graph=out/'graph';graph.mkdir()
 for n,h in parent['runtime_artifacts_sha256'].items():
  if '/routing/' not in n:continue
  p=ROOT/n
  if sha(p)!=h:raise ValueError('retained_graph_drift')
  rel=n.split('/routing/',1)[1];dest=graph/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
 config=json.load(open(graph/'valhalla.json'));config.setdefault('service_limits',{}).setdefault('status',{})['allow_verbose']=True;(graph/'valhalla.json').write_text(json.dumps(config,indent=2)+'\n')
 current=json.load(open(ROOT/'evidence/P04/actual-region-runs/20261025T184845.955377Z/report.json'));search=out/'search';search.mkdir();snapshot=current['search']['snapshot'];dump=ROOT/snapshot['path']
 if sha(dump)!=snapshot['sha256']:raise ValueError('retained_search_drift')
 shutil.copyfile(dump,search/'index.dump');original=ROOT/current['source']['path'];shutil.copyfile(original,search/'source.osm.pbf')
 # Reuse the existing 17-file asset contract and local pinned font bytes.
 assets=ROOT/'.tools/P13/tile-adapter/20261025T004609.421120Z/assets';am=json.load(open(assets/'manifest.json'));dst=out/'assets';dst.mkdir()
 sys.path.insert(0,str(ROOT/'scripts/technology'));from bengaluru_city_style import style
 for n,v in am['files'].items():
  p=assets/n
  if sha(p)!=v['sha256']:raise ValueError('retained_asset_drift')
  d=dst/n;d.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,d)
 for theme in ['streets','dark']:
  st=style('{{ASSETS}}','{{ASSETS}}');st['sources']['city']={'type':'vector','url':'{{TILEJSON}}','promoteId':'feature_ref'};st['glyphs']='{{ASSETS}}/glyphs/{fontstack}/{range}.pbf';st['sprite']='{{ASSETS}}/sprites/poi';st['font-faces']={name:[{'url':'{{ASSETS}}/fonts/'+filename}] for name,filename in zip(['Noto Sans Regular','Noto Sans Kannada Regular','Noto Sans Devanagari Regular'],['NotoSans-Regular.ttf','NotoSansKannada-Regular.ttf','NotoSansDevanagari-Regular.ttf'])}
  # Normal controls target the stable layer IDs from the existing workspace.
  st['layers']=[l for l in st['layers'] if l['id'] not in ['local-roads','local-roads-casing']];road=next(l for l in st['layers'] if l['id']=='roads');road.pop('filter',None);road['minzoom']=12
  for l in st['layers']:
   if l['id']=='poi-labels':l['id']='pois'
   if theme=='dark' and l['type']=='background':l['paint']['background-color']='#17252b'
   if theme=='dark' and l['type']=='symbol':l['paint'].update({'text-color':'#eef5e8','text-halo-color':'#17252b'})
  (dst/'styles'/f'{theme}.json').write_text(json.dumps(st,ensure_ascii=False,separators=(',',':'))+'\n')
 (dst/'ATTRIBUTION.txt').write_text('© OpenStreetMap contributors · ODbL. Unadmitted local Bengaluru development region. Postal sources pending review.\n')
 # A new bounded regional selection is a distinct geography from the earlier
 # nine-boundary sample. Parse only the explicitly selected original once.
 selected=json.load(open(ROOT/'config/data-source-selection.json'));boundary=next(x for x in selected['sources'] if x['id']=='postal-boundary-kaggle-geojson')['files'][0];office=next(x for x in selected['sources'] if x['id']=='postal-office-directory')['files'][0]
 for f in [boundary,office]:
  if sha(ROOT/f['path'])!=f['sha256']:raise ValueError('postal_parent_drift')
 postal=out/'postal';postal.mkdir();features=[]
 def bounds(v):
  if isinstance(v[0],(int,float)):return [v[0],v[1],v[0],v[1]]
  bs=[bounds(x) for x in v];return [min(x[0] for x in bs),min(x[1] for x in bs),max(x[2] for x in bs),max(x[3] for x in bs)]
 for f in json.load(open(ROOT/boundary['path']))['features']:
  b=bounds(f['geometry']['coordinates'])
  if b[0]<=77.66 and b[2]>=77.55 and b[1]<=13.04 and b[3]>=12.92:features.append(f)
 sample=postal/'sample.geojson';sample.write_text(json.dumps(dict(type='FeatureCollection',features=features),separators=(',',':'))+'\n')
 go=ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go';binary=out/'postal-source';run('postal-compile',[go,'build','-o',binary,'./cmd/maps-postal-source']);raw=run('postal-adapter',[binary,'--directory',ROOT/office['path'],'--directory-sha256',office['sha256'],'--sample',sample,'--sample-sha256',sha(sample)]);(postal/'adapter.json').write_bytes(raw)
 oracle=json.load(open(ROOT/'evidence/P04/actual-region-runs/20261025T184845.955377Z/oracle.json'))
 canaries=[dict(version='auto-smoke-v1',locations=[dict(lon=p[0],lat=p[1]) for p in [r['start'],r['end']]],use_highways=1,min_metres=r['expected_min'],max_metres=r['expected_max']) for r in oracle['routes']]
 files={str(p.relative_to(out)):sha(p) for folder in ['source','graph','search','assets','postal','tiles'] for p in (out/folder).rglob('*') if p.is_file()}
 manifest=dict(version=1,mode='regional_development',source_sha256=prep['source_sha256'],bounds=prep['bounds'],files_sha256=files,smoke=canaries[0],route_canaries=canaries,poi_canaries=[f"osm:{p['osm_type']}:{p['osm_id']}" for p in oracle['canaries']],postal_parents_sha256={'boundaries':boundary['sha256'],'directory':office['sha256']})
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');run('independent-tile-identities',['node',ROOT/'scripts/regional/verify_tiles.mjs',out,logs/'tiles-proof.json']);archive_hash=sha(tilework/'region.mbtiles');(tilework/'region.mbtiles').unlink()
 if (tilework/'tmp').exists():shutil.rmtree(tilework/'tmp')
 (logs/'disposable-export-cleanup.json').write_text(json.dumps(dict(status='removed_verified_successful_disposable',archive_sha256=archive_hash,decoded_tiles=tilecount,retained_runtime='tiles/',failed_outputs_removed=False),indent=2)+'\n')
 report=dict(status='prepared',manifest_sha256=sha(out/'manifest.json'),output=str(out),tiles=tilecount,postal_boundaries=len(features),poi_nodes=len(pois),elapsed_seconds=time.monotonic()-at,production_admitted=False);(out/'preparation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()

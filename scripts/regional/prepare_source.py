#!/usr/bin/env python3
"""Derive immutable regional display IDs, canonical geometry and access tags.
Source engineering only; originals remain unchanged and no admission is granted.
"""
from pathlib import Path
import argparse,hashlib,json,time,osmium,importlib.metadata,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'dev'))
from owned_process import install_cancellation

def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def main():
 install_cancellation()
 ap=argparse.ArgumentParser();ap.add_argument('--source',type=Path,required=True);ap.add_argument('--sha256',required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args();at=time.monotonic()
 if importlib.metadata.version('osmium')!='4.3.2' or a.source.stat().st_size>64<<20 or sha(a.source)!=a.sha256 or a.output.exists():raise ValueError('source_or_output_identity')
 a.output.mkdir(parents=True);bounds=[77.55,12.92,77.66,13.04];index={};policies={};counts={};data=(a.output/'features.ndjson').open('wb');writer=osmium.SimpleWriter(str(a.output/'display.osm.pbf'));factory=osmium.geom.GeoJSONFactory()
 def geometry(g):
  def inside(v):
   if isinstance(v[0],(int,float)):return len(v)==2 and bounds[0]<=v[0]<=bounds[2] and bounds[1]<=v[1]<=bounds[3]
   return all(inside(x) for x in v)
  return inside(g['coordinates'])
 def feature(kind,id,tags,g):
  if not tags:return
  ident=f'osm:{kind}:{id}';valid=geometry(g);name=tags.get('name:en') or tags.get('name');category=next((k+':'+tags[k] for k in ['amenity','shop','tourism','leisure'] if k in tags),None)
  f=dict(id=ident,osm_type=kind,osm_id=str(id),name=name,label=dict(text=name or ident,language='en' if 'name:en' in tags else None,basis='source_tag' if name else 'source_reference'),category=category,names={k:v for k,v in tags.items() if k=='name' or k.startswith('name:')},address={k:v for k,v in tags.items() if k.startswith('addr:')},geometry=g if valid else None,geometry_status='available' if valid else 'outside_regional_bounds',supported_coverage=valid)
  raw=(json.dumps(f,ensure_ascii=False,separators=(',',':'))+'\n').encode()
  if len(raw)>1<<20:return
  index[ident]=[data.tell(),len(raw)];data.write(raw)
  if data.tell()>256<<20 or len(index)>500000:raise ValueError('feature_budget')
 def tagged(kind,o):
  tags=dict(o.tags)
  if tags:
   for k in ['maps:feature_ref','maps:osm_type','maps:osm_id']:
    if k in tags:raise ValueError('derived_tag_collision')
   tags.update({'maps:feature_ref':f'osm:{kind}:{o.id}','maps:osm_type':kind,'maps:osm_id':str(o.id)})
  return tags
 class Handler(osmium.SimpleHandler):
  def node(self,n):
   counts['nodes']=counts.get('nodes',0)+1;writer.add_node(osmium.osm.mutable.Node(n,tags=tagged('node',n)))
   if n.tags and n.location.valid():feature('node',n.id,dict(n.tags),dict(type='Point',coordinates=[n.location.lon,n.location.lat]))
  def way(self,w):
   counts['ways']=counts.get('ways',0)+1;writer.add_way(osmium.osm.mutable.Way(w,tags=tagged('way',w)))
   tags=dict(w.tags)
   policies[str(w.id)]={k:v for k,v in tags.items() if k in ['access','vehicle','motor_vehicle','motorcar','hgv','bicycle','foot'] or k.endswith(':conditional')}
   if not tags:return
   coords=[[n.lon,n.lat] for n in w.nodes]
   if len(coords)<2:return
   poly=len(coords)>=4 and coords[0]==coords[-1] and any(k in tags for k in ['building','landuse','natural','leisure','amenity','area']) and tags.get('area')!='no' and 'highway' not in tags
   feature('way',w.id,tags,dict(type='Polygon' if poly else 'LineString',coordinates=[coords] if poly else coords))
  def relation(self,r):
   counts['relations']=counts.get('relations',0)+1;writer.add_relation(osmium.osm.mutable.Relation(r,tags=tagged('relation',r)))
  def area(self,a):
   if a.from_way():return
   try:g=json.loads(factory.create_multipolygon(a))
   except (RuntimeError,osmium.InvalidLocationError):return
   feature('relation',a.orig_id(),dict(a.tags),g)
 try:Handler().apply_file(str(a.source),locations=True,idx='flex_mem')
 finally:writer.close();data.close()
 if sha(a.source)!=a.sha256:raise ValueError('source_drift')
 for name,value in [('feature-index.json',index),('source-access.json',policies)]:
  (a.output/name).write_text(json.dumps(value,separators=(',',':'))+'\n')
 report=dict(status='passed',source_sha256=a.sha256,bounds=bounds,counts=counts,features=len(index),ways=len(policies),elapsed_seconds=time.monotonic()-at,production_admitted=False,files_sha256={p.name:sha(p) for p in a.output.iterdir() if p.is_file()})
 (a.output/'preparation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
if __name__=='__main__':main()

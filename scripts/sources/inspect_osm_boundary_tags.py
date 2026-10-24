#!/usr/bin/env python3
"""Read relation tags from the smallest supplied regional file; no geometry import."""
from pathlib import Path
from collections import Counter
import datetime,hashlib,importlib.metadata,json,time
import osmium
ROOT=Path(__file__).resolve().parents[2]
class Inventory(osmium.SimpleHandler):
 def __init__(self):
  super().__init__();self.count=0;self.types=Counter();self.boundaries=Counter();self.levels=Counter();self.examples=[]
 def relation(self,r):
  self.count+=1;tags=dict(r.tags);self.types[tags.get('type','(missing)')]+=1
  if 'boundary' in tags:
   self.boundaries[tags['boundary']]+=1
   if tags['boundary']=='administrative':self.levels[tags.get('admin_level','(missing)')]+=1
   if len(self.examples)<16:self.examples.append({'osm_relation_id':r.id,'type':tags.get('type'),'boundary':tags['boundary'],'admin_level':tags.get('admin_level'),'name':tags.get('name'),'member_count':len(r.members),'geometry_completeness':'not_verified'})
def main():
 receipt=ROOT/'evidence/P01/osm-extract-receipt/20261019T094452.137794Z/report.json';row=min(json.loads(receipt.read_text())['files'],key=lambda x:x['bytes']);source=ROOT/row['copied_object_uri']
 run=ROOT/'evidence/P01/osm-boundary-tag-inspection'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);start=time.monotonic()
 report={'scope':'Read-only relation tag scan of one smallest regional source, not a national scan, geometry assembly, reference-completeness test, official political conformity or source admission','source':row['filename'],'source_sha256':row['sha256'],'bytes':row['bytes'],'selected_reason':'Smallest received regional file, under 120 MB read-only inspection budget','budget':{'max_input_bytes':120_000_000,'deadline_seconds':60,'max_retained_relation_examples':16},'production_admitted':False,'errors':[],'osmium_version':importlib.metadata.version('osmium'),'inputs_sha256':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),receipt]}}
 try:
  if row['bytes']>120_000_000 or source.stat().st_size!=row['bytes']:raise ValueError('Regional inspection budget/identity mismatch')
  digest=hashlib.sha256()
  with source.open('rb') as stream:
   while block:=stream.read(1024*1024):digest.update(block)
  if digest.hexdigest()!=row['sha256']:raise ValueError('Stored source hash differs')
  handler=Inventory();reader=osmium.io.Reader(osmium.io.File(str(source),'pbf'),osmium.osm.RELATION)
  try:osmium.apply(reader,handler)
  finally:reader.close()
  report.update(relation_count=handler.count,relation_type_counts=dict(handler.types),boundary_tag_counts=dict(handler.boundaries),administrative_level_counts=dict(handler.levels),examples=handler.examples,elapsed_seconds=round(time.monotonic()-start,3),outcome='tag_inventory_completed_geometry_not_verified')
 except Exception as exc:report['errors'].append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 (run/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':report['outcome'],'source':row['filename'],'relation_count':report.get('relation_count'),'administrative_level_counts':report.get('administrative_level_counts'),'elapsed_seconds':report.get('elapsed_seconds'),'errors':report['errors']},indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())

#!/usr/bin/env python3
"""Assemble one bounded source boundary with the existing osmium area engine."""
from pathlib import Path
import datetime,hashlib,json,time
import osmium
ROOT=Path(__file__).resolve().parents[2]
RELATION_ID=10041099 # Bhowraguri: selected from actual admin-level 6 source tags.
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1024*1024):h.update(b)
 return h.hexdigest()
def scan(source,kind,handler):
 reader=osmium.io.Reader(osmium.io.File(str(source),'pbf'),kind)
 try:osmium.apply(reader,handler)
 finally:reader.close()
def main():
 start=time.monotonic();receipt=ROOT/'evidence/P01/osm-extract-receipt/20261019T094452.137794Z/report.json';row=next(x for x in json.loads(receipt.read_text())['files'] if x['filename'].startswith('north-eastern-zone'));source=ROOT/row['copied_object_uri'];run=ROOT/'evidence/P01/regional-boundary-assembly'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 report={'scope':'One admin boundary from smallest uploaded region; existing osmium area assembly, no national import/build, geometry repair, political approval or source admission','source_sha256':row['sha256'],'relation_id':RELATION_ID,'budget':{'max_input_bytes':120_000_000,'max_retained_ways':64,'max_retained_nodes':25000,'max_derived_pbf_bytes':2_000_000,'max_geometry_json_bytes':2_000_000},'errors':[],'production_admitted':False,'inputs_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),receipt]}}
 try:
  if row['bytes']>120_000_000 or sha(source)!=row['sha256']:raise ValueError('Input budget/hash mismatch')
  selected=[]
  class R(osmium.SimpleHandler):
   def relation(self,r):
    if r.id==RELATION_ID:selected.append((osmium.osm.mutable.Relation(id=r.id,tags=dict(r.tags),members=[(m.type,m.ref,m.role) for m in r.members]),[(m.type,m.ref,m.role) for m in r.members]))
  scan(source,osmium.osm.RELATION,R())
  if len(selected)!=1:raise ValueError('Expected exactly one selected relation')
  relation,members=selected[0]
  if len(members)>64 or any(m[0]=='r' for m in members):raise ValueError('Unsupported nested/large relation outside tiny sample budget')
  wayids={m[1] for m in members if m[0]=='w'};nodeids={m[1] for m in members if m[0]=='n'};ways={};nodes={}
  class W(osmium.SimpleHandler):
   def way(self,w):
    if w.id in wayids:
     ways[w.id]=osmium.osm.mutable.Way(id=w.id,tags=dict(w.tags),nodes=[n.ref for n in w.nodes]);nodeids.update(n.ref for n in w.nodes)
     if len(nodeids)>25000:raise ValueError('Selected member node budget exceeded')
  scan(source,osmium.osm.WAY,W())
  if wayids-set(ways):raise ValueError('Missing relation member ways: '+str(sorted(wayids-set(ways))))
  class N(osmium.SimpleHandler):
   def node(self,n):
    if n.id in nodeids:nodes[n.id]=osmium.osm.mutable.Node(id=n.id,location=(n.location.lon,n.location.lat),tags=dict(n.tags))
  scan(source,osmium.osm.NODE,N())
  if nodeids-set(nodes):raise ValueError('Missing way/member nodes')
  report.update(relation_tags=dict(relation.tags),relation_members=len(members),ways=len(ways),nodes=len(nodes),missing_way_references=0,missing_node_references=0)
  def write(path,omit=None):
   with osmium.SimpleWriter(path) as writer:
    for _,node in sorted(nodes.items()):writer.add_node(node)
    for wid,way in sorted(ways.items()):
     if wid!=omit:writer.add_way(way)
    writer.add_relation(relation)
   if path.stat().st_size>2_000_000:raise ValueError('Derived PBF exceeds budget')
  positive=run/'selected-boundary.osm.pbf';write(positive);factory=osmium.geom.GeoJSONFactory()
  def assemble(path):
   result=[]
   for item in osmium.FileProcessor(path).with_areas():
    if item.is_area() and not item.from_way() and item.orig_id()==RELATION_ID:result.append(json.loads(factory.create_multipolygon(item)))
   return result
  geometries=assemble(positive)
  if len(geometries)!=1:raise ValueError('Selected boundary did not assemble into exactly one area')
  feature={'type':'Feature','properties':{'osm_relation_id':str(RELATION_ID),'name':dict(relation.tags).get('name'),'admin_level':dict(relation.tags).get('admin_level'),'source_sha256':row['sha256']},'geometry':geometries[0]}
  out=run/'assembled-boundary.geojson';out.write_text(json.dumps({'type':'FeatureCollection','features':[feature]},ensure_ascii=False)+'\n')
  if out.stat().st_size>2_000_000:raise ValueError('Geometry byte budget exceeded')
  broken=run/'missing-member.osm.pbf';write(broken,min(wayids));observed=[]
  try:observed=assemble(broken);negative={'missing_way_id':min(wayids),'assembled_selected_areas':len(observed),'outcome':'rejected_missing_member' if not observed else 'unexpected_area'}
  except Exception as exc:negative={'missing_way_id':min(wayids),'outcome':'rejected_missing_member','error_type':type(exc).__name__}
  if negative['outcome']!='rejected_missing_member':raise ValueError('Area engine accepted a boundary with an omitted member')
  coords=geometries[0]['coordinates'];report.update(outcome='passed_bounded_boundary_assembly_pending_postgis_quality',geometry_type=geometries[0]['type'],parts=len(coords),holes=sum(len(p)-1 for p in coords),coordinate_positions=sum(len(r) for p in coords for r in p),negative_control=negative,elapsed_seconds=round(time.monotonic()-start,3))
 except Exception as exc:report['errors'].append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
 report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file()};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),**{k:report.get(k) for k in ['outcome','ways','nodes','parts','holes','coordinate_positions','negative_control','errors']}},indent=2));return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())

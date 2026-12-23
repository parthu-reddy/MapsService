#!/usr/bin/env python3
"""Read-only source-backed route checks through the composed country workspace."""
from pathlib import Path
import argparse,copy,datetime as dt,hashlib,json,time,urllib.request,urllib.error,math,struct
ROOT=Path(__file__).resolve().parents[2]
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--origin',default='http://127.0.0.1:8810');ap.add_argument('--base',default='/');a=ap.parse_args();at=time.monotonic();rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P09/country-workspace-http'/rid;out.mkdir(parents=True);report={'status':'running','operation':'country_workspace_routes','run_id':rid,'observations':[],'production_ready':False}
 def request(path,body=None,expected=200):
  req=urllib.request.Request(a.origin+path,data=json.dumps(body).encode() if body is not None else None,headers={'Content-Type':'application/json','Authorization':'must-not-forward','Cookie':'private=must-not-forward'})
  try:response=urllib.request.urlopen(req,timeout=24)
  except urllib.error.HTTPError as error:response=error
  with response:raw=response.read(1<<20);status=response.status;headers=dict(response.headers)
  doc=json.loads(raw);i=len(report['observations']);(out/(str(i)+'.json')).write_text(json.dumps({'path':path,'body':body,'response':doc,'status':status,'headers':headers},indent=2)+'\n');report['observations'].append({'path':path,'status':status});assert status==expected,(path,status,doc);return doc
 try:
  pin=request(a.base+'api/v1/release/v1/context');graph=pin['services']['graph'];caps=request(graph+'capabilities');assert caps['scope']=='country_development' and caps['production_admitted'] is False and caps['alternatives_supported'] is False
  corpus=json.loads((ROOT/'evidence/P04/national-routing/20261029T003143.088100Z/indexed-source-samples/native-id-filter-first/corpus.json').read_text());report['samples']=[]
  for sample in corpus['cases']:
   profile='car' if sample['profile']=='auto' else sample['profile'];q={'locations':sample['locations'],'profile':profile,'graph_release':caps['graph_release'],'coverage_snapshot':caps['coverage_snapshot'],'profile_gate':caps['profile_gate'],'exclude_ferries':True,'alternatives':False}
   if profile=='truck':q['vehicle']={'height_m':2,'width_m':2,'length_m':5,'weight_kg':2000}
   data=request(graph+'directions',q);assert len(data['routes'])==1;route=data['routes'][0];assert sample['min_metres']<=route['distance_m']<=sample['max_metres'] and route['requested_locations']==q['locations'] and route['coverage_validated'] is True
   ways=[]
   for walk in route['edge_walks']:
    for edge in walk:
     if not ways or ways[-1]!=edge['osm_way_id']:ways.append(edge['osm_way_id'])
   assert ways==sample['expected_way_ids'];report['samples'].append({'id':sample['id'],'distance_m':route['distance_m'],'way_ids':ways,'graph_release':route['graph_release']})
  bad=copy.deepcopy(q);bad['locations'][1]['lon']=120;request(graph+'directions',bad,422)
  bad=copy.deepcopy(q);bad['graph_release']='sha256:'+'0'*64;request(graph+'directions',bad,409)
  bad=copy.deepcopy(q);bad['locations'][1]=copy.deepcopy(bad['locations'][0]);request(graph+'directions',bad,400)
  bad=copy.deepcopy(q);bad['alternatives']=True;bad['locations'].insert(1,{'lon':77.5857517,'lat':12.9235041});request(graph+'directions',bad,400)
  bad=copy.deepcopy(q);bad['departure_time']='2026-10-29T10:00:00+05:30';request(graph+'directions',bad,400)
  request(graph+'capabilities?bad=1',expected=400)
  delhi=next(case for case in corpus['cases'] if case['id']=='delhi_auto')['locations'][0]
  interstate={'locations':[delhi,{'lon':77.5857517,'lat':12.9235041}],'profile':'car','graph_release':caps['graph_release'],'coverage_snapshot':caps['coverage_snapshot'],'profile_gate':caps['profile_gate'],'exclude_ferries':True,'alternatives':False,'routing_scope':'country_development'}
  whole=request(graph+'directions',interstate)['routes'][0];assert 1800000<whole['distance_m']<3000000 and whole['requested_locations']==interstate['locations'];assert 1000<len(whole['legs'][0]['coordinates'])<=32000
  def metres(a,b):
   a,b=[v*math.pi/180 for v in a],[v*math.pi/180 for v in b];v=math.sin((b[1]-a[1])/2)**2+math.cos(a[1])*math.cos(b[1])*math.sin((b[0]-a[0])/2)**2;return 12742008.8*math.asin(math.sqrt(min(1,v)))
  geometry=sum(metres(a,b) for leg in whole['legs'] for a,b in zip(leg['coordinates'],leg['coordinates'][1:]));assert abs(geometry-whole['distance_m'])<geometry*.01
  index=ROOT/'.tools/national/india-routing/source-access-v2/index.bin';before=index.stat();ways={edge['osm_way_id'] for walk in whole['edge_walks'] for edge in walk}
  with index.open('rb') as source:
   header=source.read(72);assert header==b'MAPSA001'+corpus['source_sha256'].encode();count=(before.st_size-72)//12
   for identity in ways:
    target=int(identity);lo,hi=0,count
    while lo<hi:
     mid=(lo+hi)//2;source.seek(72+mid*12);way,flags=struct.unpack('>QI',source.read(12))
     if way<target:lo=mid+1
     else:hi=mid
    source.seek(72+lo*12);way,flags=struct.unpack('>QI',source.read(12));assert way==target and flags&3==0
  after=index.stat();assert (before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns)
  report['interstate']={'from':'Delhi public-source road','to':'Bengaluru public-source road','distance_m':whole['distance_m'],'independent_geometry_metres':geometry,'vertices':len(whole['legs'][0]['coordinates']),'edges':sum(len(w) for w in whole['edge_walks']),'independently_allowed_original_way_ids':len(ways)}
  search=request(pin['services']['search']+'search?q=Shanti%20Hospital&limit=10&lang=en');assert any(x['id']=='osm:node:303924572' for x in search['features'])
  report.update(status='passed',release=pin['release'],graph=caps['graph_release'],scope=caps['scope'],source_samples=16,negative_contracts=6,regional_search_preserved=True)
 except BaseException as error:report.update(status='failed',cause=str(error) if isinstance(error,AssertionError) else type(error).__name__)
 report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat());(out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'evidence':str((out/'report.json').relative_to(ROOT)),'cause':report.get('cause')}));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

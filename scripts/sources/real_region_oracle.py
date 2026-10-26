#!/usr/bin/env python3
"""Independent source IDs/coordinates and route lengths for one bounded region."""
import hashlib,json,math,sys
from pathlib import Path
import osmium

source,expected,output=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
if source.stat().st_size>16<<20 or hashlib.sha256(source.read_bytes()).hexdigest()!=expected or output.exists():raise ValueError('source/size/output gate')
def distance(a,b):
    x,y=map(math.radians,a);u,v=map(math.radians,b)
    return 6371008.8*2*math.asin(min(1,math.sqrt(math.sin((v-y)/2)**2+math.cos(y)*math.cos(v)*math.sin((u-x)/2)**2)))
canaries=[];routes=[];counts=dict(node=0,way=0,relation=0)
for item in osmium.FileProcessor(str(source)).with_locations():
    kind='node' if item.is_node() else 'way' if item.is_way() else 'relation'
    counts[kind]+=1
    name=item.tags.get('name:en') or item.tags.get('name')
    if item.is_node() and name and len(name)>10 and item.tags.get('amenity') in ['restaurant','cafe','hospital','school','bank'] and len(canaries)<3:
        canaries.append(dict(osm_type='node',osm_id=item.id,name=name,lon=item.location.lon,lat=item.location.lat))
    if item.is_way() and len(routes)<3 and 2<=len(item.nodes)<=100 and item.tags.get('highway') in ['residential','tertiary','secondary','primary'] and item.tags.get('access') not in ['private','no'] and item.tags.get('motor_vehicle') not in ['private','no']:
        points=[(n.location.lon,n.location.lat) for n in item.nodes]
        length=sum(distance(a,b) for a,b in zip(points,points[1:]));straight=distance(points[0],points[-1])
        if 150<length<1000 and straight>length*.95:
            routes.append(dict(way_id=item.id,name=name,start=points[0],end=points[-1],source_metres=length,expected_min=length*.8,expected_max=length*1.3+30))
if len(canaries)!=3 or len(routes)!=3:raise ValueError('independent source checkpoints missing')
output.write_text(json.dumps(dict(status='passed',source_sha256=expected,counts=counts,canaries=canaries,routes=routes,scope='Independent actual source samples; no completeness/legality certification.'),indent=2,ensure_ascii=False)+'\n')

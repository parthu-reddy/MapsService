#!/usr/bin/env python3
"""Extend W01 postal contracts with bounded release-pinned neighbour pages."""
from pathlib import Path
import copy,json
ROOT=Path(__file__).resolve().parents[2]
p=ROOT/'contracts/openapi/maps-v1.json';d=json.loads(p.read_text());s=d['components']['schemas']
ref=lambda n:{'$ref':'#/components/schemas/'+n}
paging={'total_count':{'type':'integer','minimum':0,'maximum':128},'returned_count':{'type':'integer','minimum':0,'maximum':128},'next_cursor':{'type':['string','null'],'maxLength':1024}}
n=s['PostalNeighbors'];n['properties'].update(paging)
for k in paging:
 if k not in n['required']:n['required'].append(k)
properties={k:copy.deepcopy(v) for k,v in n['properties'].items() if k!='neighbors'}
properties['type']={'const':'FeatureCollection'}
feature={'type':'object','additionalProperties':False,'required':['type','id','geometry','properties'],'properties':{'type':{'const':'Feature'},'id':{'type':'string'},'geometry':copy.deepcopy(s['PostalGeometry']['properties']['geometry']),'properties':{'type':'object','additionalProperties':False,'required':['country_iso','postal_code','relation','shared_border_m','boundary_release_id'],'properties':{'country_iso':{'const':'IN'},'postal_code':{'type':'string','pattern':'^[0-9]{6}$'},'relation':{'enum':['EDGE_NEIGHBOUR','POINT_CONTACT']},'shared_border_m':{'type':'number','minimum':0},'boundary_release_id':copy.deepcopy(s['PostalRelease']['properties']['boundary_release_id'])}}}}
properties['features']={'type':'array','maxItems':128,'items':feature}
s['PostalNeighborGeometry']={'type':'object','additionalProperties':False,'required':list(properties),'properties':properties}
op=d['paths']['/api/v1/countries/{country}/postal-codes/{code}/neighbors']['get']
op['parameters']=[p for p in op['parameters'] if p['name'] in ['country','code','release_id']]+[{'name':name,'in':'query','required':False,'schema':schema} for name,schema in [('include_corners',{'type':'boolean','default':False}),('include_geometry',{'type':'boolean','default':False}),('format',{'enum':['geojson']}),('limit',{'type':'integer','minimum':1,'maximum':128,'default':32}),('cursor',{'type':'string','maxLength':1024})]]
op['responses']['200']['content']['application/geo+json']={'schema':ref('PostalNeighborGeometry')}
for suffix in ['geometry','neighbors']:
 op=d['paths']['/api/v1/countries/{country}/postal-codes/{code}/'+suffix]['get']
 op['responses']['304']={'description':'Canonical representation matches If-None-Match; empty body'}
 op['parameters']=[p for p in op['parameters'] if p['name']!='If-None-Match']+[{'name':'If-None-Match','in':'header','required':False,'schema':{'type':'string'}}]
p.write_text(json.dumps(d,indent=2)+'\n')

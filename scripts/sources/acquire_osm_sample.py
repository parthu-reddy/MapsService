#!/usr/bin/env python3
"""Acquire a bounded actual road/building sample; never activate it."""
from pathlib import Path
import datetime,hashlib,io,json,sys,urllib.request,urllib.parse,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from source_intake import ingest,inspect_osm_xml
rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
run=ROOT/'evidence/P01/osm-acquisition'/rid;run.mkdir(parents=True)
query='''[out:xml][timeout:25][maxsize:50000000];
(node(12.970,77.590,12.975,77.595);way(12.970,77.590,12.975,77.595);relation["type"="restriction"](12.970,77.590,12.975,77.595););
(._;>>;);out body;
'''
(run/'query.overpassql').write_text(query)
errors=[]
def fetch(url,data=None,limit=5_000_000):
 request=urllib.request.Request(url,data=data,headers={'User-Agent':'MapsService-local-feasibility/1.0','Content-Type':'application/x-www-form-urlencoded'})
 with urllib.request.urlopen(request,timeout=40) as response:
  body=response.read(limit+1)
  if len(body)>limit:raise ValueError('Declared byte budget exceeded')
  return body,{'status':response.status,'content_type':response.headers.get('Content-Type'),'bytes':len(body),'sha256':hashlib.sha256(body).hexdigest()}
try:
 terms,terms_http=fetch('https://www.openstreetmap.org/copyright',limit=2_000_000)
 endpoint='https://overpass-api.de/api/interpreter'
 body,http=fetch(endpoint,urllib.parse.urlencode({'data':query}).encode())
 observed=inspect_osm_xml(body);tree=ET.fromstring(body)
 if not observed['reference_complete']:raise ValueError('Actual sample still has missing dependencies')
 stamp=tree.find('meta').attrib.get('osm_base') if tree.find('meta') is not None else None
 spec={'source_id':'osm-bengaluru-reference-complete-sample','publisher':'OpenStreetMap contributors','resource_id':'bounded-overpass-query-'+hashlib.sha256(query.encode()).hexdigest()[:16],
       'origin_url':endpoint,'resolved_download_url':endpoint,'published_at':None,'source_effective_at':stamp,'country_iso':'IN','crs_declared':'EPSG:4326; OSM XML longitude/latitude','data_roles':['roads','buildings','development_sample'],
       'intended_use':'development_probe_for_commercial_public_map','source_label':'community_osm','synthetic':False,'expected_sha256':http['sha256']}
 manifest,path=ingest(ROOT,spec,io.BytesIO(body),max_bytes=5_000_000,expected_bytes=len(body),terms=io.BytesIO(terms))
 report={'outcome':'acquired_reference_complete_not_admitted','at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'query_bbox':[77.590,12.970,77.595,12.975],'http':http,'copyright_http':terms_http,
         'manifest':str(path.relative_to(ROOT)),'original_object_uri':manifest['original_object_uri'],'inspection':observed,'osm_base_timestamp':stamp,'errors':errors,'production_admitted':False,
         'scope':'Tiny actual data sample; complete references inside the returned object set, not national/border/route-network completeness. Rights and authority reviews remain pending.'}
except Exception as exc:
 report={'outcome':'failed','errors':[type(exc).__name__+': '+str(exc)],'production_admitted':False}
report['inputs_sha256']={str(Path(__file__).relative_to(ROOT)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
report['artifacts_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in run.iterdir() if p.is_file()}
(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'outcome':report['outcome'],'errors':report.get('errors',[]),'evidence':str(run.relative_to(ROOT))},indent=2))

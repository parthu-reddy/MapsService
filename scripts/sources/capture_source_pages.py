#!/usr/bin/env python3
"""Capture public metadata separately from exact resource terms or approval."""
from pathlib import Path
import datetime,hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[2];run=ROOT/'evidence/P01/source-page-review'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
urls={'bharatlas':'https://bharatlas.com/view/datagov_pincodes','official_catalogue':'https://www.data.gov.in/catalog/all-india-pincode-boundary-geo-json','official_catalogue_state_portal':'https://sikkim.data.gov.in/catalog/all-india-pincode-boundary-geo-json','pmtiles_spec':'https://raw.githubusercontent.com/protomaps/PMTiles/main/spec/v3/spec.md','planetiler_profile_docs':'https://raw.githubusercontent.com/onthegomap/planetiler/main/planetiler-custommap/README.md'}
report={'scope':'Public metadata/developer documentation snapshots; not exact postal resource terms, authenticated original, approval or source admission','at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'results':[],'inputs_sha256':{str(Path(__file__).relative_to(ROOT)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}
for name,url in urls.items():
 row={'url':url,'name':name}
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'MapsService-local-feasibility/1.0'}),timeout=15) as response:
   body=response.read(2_000_001)
   if len(body)>2_000_000:raise ValueError('Metadata byte budget exceeded')
   path=run/(name+'.snapshot');path.write_bytes(body);row.update(http_status=response.status,bytes=len(body),sha256=hashlib.sha256(body).hexdigest(),snapshot=path.name,content_type=response.headers.get('Content-Type'),resolved_url=response.url)
   row['contains_no_result_found']=b'no result found' in body.lower()
 except Exception as exc:row['error']=type(exc).__name__+': '+str(exc)
 report['results'].append(row)
(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'results':[{k:v for k,v in r.items() if k in ('name','http_status','error','contains_no_result_found')} for r in report['results']]},indent=2))

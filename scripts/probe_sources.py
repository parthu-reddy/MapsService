#!/usr/bin/env python3
"""Ordinary bounded reads of named public source/metadata URLs; no login."""
from __future__ import annotations
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
from source_intake import safe_url

SOURCES=[
 ('official-postal-catalogue','https://www.data.gov.in/catalog/all-india-pincode-boundary-geo-json','metadata_only'),
 ('official-postal-announcement','https://www.pib.gov.in/PressReleasePage.aspx?PRID=2131707&lang=2&reg=3','metadata_only'),
 ('soi-outline-product-notice','https://www.surveyofindia.gov.in/documents/ibd-vectorformat.pdf','product_terms_only'),
 ('soi-portal-faq','https://onlinemaps.surveyofindia.gov.in/FAQs.aspx','metadata_only'),
 ('osm-licence','https://www.openstreetmap.org/copyright','product_terms_only'),
 ('osm-small-bengaluru-sample','https://api.openstreetmap.org/api/0.6/map?bbox=77.594,12.971,77.596,12.973','development_sample_only'),
]
ALLOWED={urlsplit(url).hostname for _,url,_ in SOURCES}|{'surveyofindia.gov.in','pib.gov.in','openstreetmap.org','www.data.gov.in','data.gov.in'}

class PublicRedirects(HTTPRedirectHandler):
    def redirect_request(self,request,fp,code,msg,headers,newurl):
        parsed=urlsplit(newurl)
        if parsed.scheme!='https' or parsed.hostname not in ALLOWED or parsed.username or parsed.password:
            raise URLError('redirect outside explicit HTTPS public-source allowlist')
        return super().redirect_request(request,fp,code,msg,headers,newurl)

def main():
    run_id=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    folder=ROOT/'evidence/P01/source-probes'/run_id;folder.mkdir(parents=True,exist_ok=False)
    opener=build_opener(PublicRedirects());records=[];maximum=2_000_000
    for source_id,url,role in SOURCES:
        record={'source_id':source_id,'safe_origin_url':safe_url(url),'role':role,
                'checked_at_utc':dt.datetime.now(dt.timezone.utc).isoformat(),
                'source_data_admitted':False,'source_effective_at':None,'credentials_supplied':False}
        try:
            request=Request(url,headers={'User-Agent':'MapsService-SourceFeasibility/0.1','Accept-Encoding':'identity'})
            try:response=opener.open(request,timeout=12)
            except HTTPError as response_error:response=response_error
            with response:
                body=response.read(maximum+1)
                record['http_status']=response.code
                record['safe_resolved_url']=safe_url(response.geturl())
                record['headers']={key:response.headers[key] for key in ['Content-Type','Content-Length','Last-Modified','ETag'] if key in response.headers}
                declared=response.headers.get('Content-Length')
                complete=len(body)<=maximum and (declared is None or len(body)==int(declared))
                record['body_complete']=complete
                body=body[:maximum]
                path=folder/(source_id+'.body');path.write_bytes(body)
                record.update(body_path=str(path.relative_to(ROOT)),body_sha256=hashlib.sha256(body).hexdigest(),bytes_saved=len(body))
                record['result']='public_response_obtained_not_admitted' if 200<=response.code<300 and complete else 'access_or_incomplete_response'
                if role=='development_sample_only':record['payload_kind']='OSM_XML_candidate' if body.lstrip().startswith(b'<?xml') or body.lstrip().startswith(b'<osm') else 'not_verified_OSM_XML'
        except (OSError,ValueError,URLError) as exc:
            record.update(result='blocked',error_class=type(exc).__name__)
        records.append(record)
        print(json.dumps({'source_id':source_id,'result':record['result'],'http_status':record.get('http_status'),'bytes_saved':record.get('bytes_saved',0)}),flush=True)
    report={'run_id':run_id,'scope':'Bounded public metadata/product notice reads and one small OSM development query. A portal page or notice is not an acquired postal/coverage dataset, licence approval or technical admission.',
            'requests':records,'production_source_admissions':0,'login_or_captcha_bypass':False}
    (folder/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'report':str((folder/'report.json').relative_to(ROOT)),'production_source_admissions':0}),flush=True)

if __name__=='__main__':main()

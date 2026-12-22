#!/usr/bin/env python3
"""Read-only source/PIN checks after the approved compact local switch."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,secrets,time,urllib.request,urllib.error,urllib.parse

ROOT=Path(__file__).resolve().parents[2]

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--continuation',type=Path,required=True);a=ap.parse_args()
    at=time.monotonic();rid=secrets.token_hex(8);base=a.continuation.resolve();base.relative_to(ROOT/'evidence/acceptance/maps93');out=base/('active-http-'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ'));out.mkdir()
    report={'status':'running','operation':'compact_active_source_qa','run_id':rid,'production_ready':False,'observations':[]}
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    stage='configured_source'
    def get(path,status=200):
        if time.monotonic()-at>60:raise ValueError('QA_DEADLINE')
        req=urllib.request.Request('http://127.0.0.1:8810'+path,headers={'Authorization':'must-not-forward','Cookie':'private=must-not-forward'})
        try:response=opener.open(req,timeout=5)
        except urllib.error.HTTPError as error:response=error
        with response:raw=response.read((1<<20)+1);code=response.status;headers=dict(response.headers)
        if len(raw)>1<<20 or code!=status:raise ValueError('HTTP_STATUS_OR_SIZE')
        value=json.loads(raw) if raw else None
        n=len(report['observations']);file=out/(str(n)+'.json');file.write_text(json.dumps({'path':path,'status':code,'headers':headers,'response':value},indent=2)+'\n');report['observations'].append({'path':path,'status':code,'artifact':file.name,'sha256':sha(file)})
        return value
    try:
        config_path=ROOT/'.tools/regional/functional-map/config.json';config=json.loads(config_path.read_text());config_hash=sha(config_path)
        places=json.loads((base/'places-config.json').read_text());directory=json.loads((base/'directory-config.json').read_text())
        if config['regional'].get('places')!=places or config['regional'].get('postal_directory')!=directory:raise ValueError('ACTIVE_CONFIGURATION_MISMATCH')
        files=[Path(places['directory'])/'manifest.json',Path(places['directory'])/'places.ndjson',Path(directory['path'])];hashes={str(p):sha(p) for p in files}
        corpus=json.loads((base/'compact-source-inventory/report.json').read_text())
        pin=get('/api/v1/release/v1/context');search=pin['services']['search'];postal=pin['services']['postal']
        options=get('/api/v1/release/bootstrap')['search_options']
        if options.get('search_kind')!='named_settlement_points' or options.get('postal_directory')!='selected_country_directory_development':raise ValueError('CAPABILITY_MISMATCH')
        stage='original_city_queries'
        for case in corpus['original_city_examples']:
            page=get(search+'search?'+urllib.parse.urlencode({'q':case['name'],'lang':'en','limit':50}));detail=get(search+'features/osm:node:'+case['osm_id']+'?lang=en')
            def match(f):return f.get('id')=='osm:node:'+case['osm_id'] and f.get('name')==case['name'] and f.get('geometry')=={'type':'Point','coordinates':[case['lon'],case['lat']]}
            if not any(match(f) for f in page['features']) or len(detail['features'])!=1 or not match(detail['features'][0]) or page['release']!=detail['release'] or page['release']['source_sha256']!=corpus['source_sha256'] or page['interpretation']['address_verified'] is not False:raise ValueError('SOURCE_IDENTITY_NAME_OR_POINT')
        stage='independent_directory_rows'
        expected=json.loads((base/'independent-pin-office-oracle.json').read_text())
        for code in ('110001','560001'):
            result=get(search+'search?q=pin:'+code)['postal'];rows=[r for r in expected if r['code']==code]
            if result['postal_code']!=code or result['dataset_complete'] or len(result['offices'])!=len(rows):raise ValueError('DIRECTORY_MEMBERSHIP_MISMATCH')
            for office,row in zip(result['offices'],rows):
                if office['source_office_id']!='directory-row-'+str(row['ordinal']).zfill(6) or office['name']!=row['name'] or office['status']!='unknown':raise ValueError('ORIGINAL_OFFICE_ROW_CHANGED')
            original_geometry=config['regional'].get('postal_geometry')
            available=bool(original_geometry) or code=='560001'
            if result['geometry_available']!=available or not any(s['role']=='directory' and s['sha256']==directory['sha256'] for s in result['release']['sources']):raise ValueError('DIRECTORY_BOUNDARY_ROLE_CONFUSED')
            boundary=get(postal+code+'/geometry?release_id='+result['release']['release_id'],200 if available else 422)
            if original_geometry:
                old_index=ROOT/'evidence/P01/postal-inspection/20261019T085855.244526Z/0-index.json'
                oracle=next(r for r in json.loads(old_index.read_text()) if r['pin']==code)
                geometry_sha=hashlib.sha256(json.dumps(boundary['geometry'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
                if geometry_sha!=oracle['geometry_sha256'] or boundary['properties']['boundary_release_id']!=result['release']['boundary_release_id']:raise ValueError('ORIGINAL_BOUNDARY_GEOMETRY_CHANGED')
            get(postal+code+'/neighbors?release_id='+result['release']['release_id'],422)
        stage='negative_and_regional_independence'
        get(search+'search?q=pin:000000',404);get(search+'search?q=Mumbai&role=admin',400);get(search+'search?q=Mumbai&q=New+Delhi',400)
        regional=get(search+'search?q=Canara+Bank+Jayanagar&limit=10&lang=en')
        if not any(f['id']=='osm:node:307414664' for f in regional['features']):raise ValueError('REGIONAL_SEARCH_REGRESSION')
        for p in files:
            if sha(p)!=hashes[str(p)]:raise ValueError('SOURCE_FILE_CHANGED')
        if sha(config_path)!=config_hash or get('/api/v1/release/v1/context')['release']!=pin['release']:raise ValueError('ACTIVE_PIN_CHANGED')
        report.update(status='passed',original_city_cases=len(corpus['original_city_examples']),independent_pin_codes=2,active_config_sha256=config_hash,source_artifacts_sha256=hashes,release=pin['release'])
    except BaseException as error:report.update(status='failed',stage=stage,error_kind=str(error) if isinstance(error,ValueError) else type(error).__name__)
    report.update(elapsed_seconds=time.monotonic()-at,inputs_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))});(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'status':report['status'],'report':str((out/'report.json').relative_to(ROOT)),'stage':report.get('stage'),'error_kind':report.get('error_kind')}));return report['status']!='passed'

if __name__=='__main__':raise SystemExit(main())

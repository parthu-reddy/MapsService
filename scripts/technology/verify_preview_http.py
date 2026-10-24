#!/usr/bin/env python3
"""Compare every served static fixture asset with a recorded build hash."""
from pathlib import Path
import argparse,datetime,hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('kind',choices=['editor','cartography']);a=ap.parse_args();kind=a.kind
 pattern='editor-document-builds' if kind=='editor' else 'cartographic-preview';reportpath=sorted((ROOT/'evidence/P02'/pattern).glob('*/report.json'))[-1];build=json.loads(reportpath.read_text())
 if build.get('errors') or not build['outcome'].startswith(('built_not_browser','passed_archive')):raise ValueError('Latest preparation did not pass')
 expected=build['assets_sha256'] if kind=='editor' else build['preview_assets_sha256'];origin='http://127.0.0.1:'+('8785' if kind=='editor' else '8787');run=ROOT/'evidence/P02/preview-http'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True);errors=[];rows=[]
 for rel,digest in build['inputs_sha256'].items():
  if sha(ROOT/rel)!=digest:errors.append('Preparation input stale: '+rel)
 for rel,digest in expected.items():
  try:
   with urllib.request.urlopen(origin+'/'+rel,timeout=4) as response:
    data=response.read(5_000_001);observed=hashlib.sha256(data).hexdigest();rows.append({'path':rel,'status':response.status,'bytes':len(data),'content_type':response.headers.get('Content-Type'),'sha256':observed})
    if len(data)>5_000_000 or observed!=digest:errors.append('Served bytes mismatch: '+rel)
  except OSError as e:errors.append(rel+': '+str(e))
 record={'kind':kind,'origin':origin,'outcome':'failed' if errors else 'passed_static_http_asset_integrity','errors':errors,'preparation_report':str(reportpath.relative_to(ROOT)),'preparation_report_sha256':sha(reportpath),'inputs_sha256':{str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},'assets':rows,'scope':'Actual HTTP byte/content-type observations only; no JavaScript execution, rendered UI, browser network or physical device acceptance.','browser_acceptance':False};(run/'report.json').write_text(json.dumps(record,indent=2)+'\n');print(json.dumps({'evidence':str(run.relative_to(ROOT)),'outcome':record['outcome'],'assets':len(rows),'errors':errors}));return bool(errors)
if __name__=='__main__':raise SystemExit(main())

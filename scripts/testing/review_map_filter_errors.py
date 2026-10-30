#!/usr/bin/env python3
"""Check retained hostile tile/metadata query errors without rerunning browsers."""
from pathlib import Path
import argparse,hashlib,json
from urllib.parse import urlsplit

ROOT=Path(__file__).resolve().parents[2]
QUERIES={'role=admin','highways=primary%27%3BDROP%20TABLE','state=unknown','pois=true'}

def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--report',type=Path,action='append',required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
    out=a.output.resolve();out.relative_to(ROOT/'evidence/acceptance/maps93')
    if out.exists():raise ValueError('OUTPUT_ALREADY_EXISTS')
    checks=[];errors=[];inputs={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))}
    for name in a.report:
        path=name.resolve();path.relative_to(ROOT/'evidence/P06/map-runs');doc=json.loads(path.read_text());groups={'tile':set(),'metadata':set()};rows=[]
        inputs[str(path.relative_to(ROOT))]=sha(path)
        for row in doc['http']:
            if not row['name'].startswith(('public-filter-denied-','public-api-filter-denied-')):continue
            body=path.parent/(row['name']+'.bin');raw=body.read_bytes();inputs[str(body.relative_to(ROOT))]=sha(body)
            parsed=urlsplit(row['path']);kind='metadata' if parsed.path.endswith('/schema.json') else 'tile'
            safe=row['status']==404 and raw==b'Not Found\n' and parsed.query in QUERIES and sha(body)==row['sha256']
            if parsed.query in groups[kind]:safe=False
            groups[kind].add(parsed.query)
            rows.append({'name':row['name'],'status':row['status'],'safe_fixed_error':safe,'response_sha256':sha(body),'path':row['path']})
        passed=doc['status']=='passed' and doc['stats']['expected']==20 and not any(doc['stats'][k] for k in ['skipped','unexpected','flaky']) and len(rows)==8 and all(r['safe_fixed_error'] for r in rows) and all(v==QUERIES for v in groups.values())
        if not passed:errors.append('HOSTILE_QUERY_OR_BROWSER_REVIEW_FAILED')
        checks.append({'report':str(path.relative_to(ROOT)),'report_sha256':sha(path),'passed':passed,'browser_cases':doc['stats']['expected'],'http_query_refusals':rows})
    report={'status':'passed' if not errors else 'failed','errors':errors,'scope':'Exact retained source-independent tile/metadata error bodies and selected browser cells; original actor/client prerequisites reviewed separately','checks':checks,'inputs_sha256':inputs,'production_ready':False}
    out.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({'status':report['status'],'report':str(out.relative_to(ROOT)),'browser_cases':sum(r['browser_cases'] for r in checks)}));return bool(errors)

if __name__=='__main__':raise SystemExit(main())

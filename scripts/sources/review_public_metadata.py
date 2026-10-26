#!/usr/bin/env python3
"""Capture bounded public primary-source metadata; never admit or fetch datasets."""
import datetime as dt
import hashlib
import json
import re
from pathlib import Path
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
URLS = {
    'osm-copyright': 'https://www.openstreetmap.org/copyright',
    'geofabrik-terms': 'https://www.geofabrik.de/data/download.html',
    'india-extract-index': 'https://download.geofabrik.de/asia/india.html',
    'india-exact-checksum': 'https://download.geofabrik.de/asia/india-261018.osm.pbf.md5',
    'godl': 'https://www.data.gov.in/Godl',
    'postal-boundary-catalogue': 'https://aikosh.indiaai.gov.in/home/datasets/details/delivery_post_office_pincode_boundary.html',
    'postal-boundary-resource': 'https://www.data.gov.in/resource/delivery-post-office-pincode-boundary',
    'postal-directory-catalogue': 'https://www.data.gov.in/resource/all-india-pincode-directory-till-last-month',
}

def main():
    stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out=ROOT/'evidence/P01/public-metadata-review'/stamp
    out.mkdir(parents=True)
    report=dict(status='completed',run_id=stamp,observations=[],production_admitted=False,
                scope='Metadata research only. HTTP success, catalogue claims and licence texts do not bind the uploaded postal versions or establish quality/admission.')
    for name,url in URLS.items():
        started=time.monotonic()
        row=dict(operation='source_metadata_review',stage=name,url=url,observed_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'MapsService source provenance research'}),timeout=20) as response:
                raw=response.read((2<<20)+1)
                if len(raw)>2<<20:raise ValueError('response_limit')
                original_sha256=hashlib.sha256(raw).hexdigest()
                raw,count=re.subn(rb'(?i)(api-key=)[^&"<>\s]+',rb'\1[PUBLIC_API_KEY_REDACTED]',raw)
                row.update(original_response_sha256=original_sha256,redacted_public_api_keys=count)
                (out/(name+'.snapshot')).write_bytes(raw)
                row.update(status=response.status,resolved_url=response.url,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),content_type=response.headers.get('Content-Type'),error_kind='none')
        except urllib.error.HTTPError as error:
            row.update(status=error.code,error_kind='http_refused')
        except Exception as error:
            row.update(status=None,error_kind='response_limit' if isinstance(error,ValueError) else 'transport_unavailable')
        row['elapsed_seconds']=round(time.monotonic()-started,3)
        report['observations'].append(row)
        print(json.dumps(row),flush=True)
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    report['inputs_sha256']={str(Path(__file__).relative_to(ROOT)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    report['artifacts_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.glob('*.snapshot')}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(report=str((out/'report.json').relative_to(ROOT)))))

if __name__=='__main__':main()

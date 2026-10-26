#!/usr/bin/env python3
"""Rehash retained acquired sources against a prior preservation receipt."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,time
ROOT=Path(__file__).resolve().parents[2]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--previous',type=Path,required=True);a=ap.parse_args();previous=a.previous.resolve();old=json.loads(previous.read_text());clock=time.monotonic();rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P04/osm-staging-source-preservation'/rid;out.mkdir(parents=True)
 if old['status']!='passed' or not old['files']:raise ValueError('unpassed previous preservation')
 inputs={str(previous.relative_to(ROOT)):sha(previous),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};files=[]
 for row in old['files']:
  p=ROOT/row['path'];h=sha(p);inputs[row['path']]=h;files.append(dict(path=row['path'],bytes=p.stat().st_size,sha256=h,expected_sha256=row['expected_sha256'],preserved=h==row['expected_sha256']))
 report=dict(status='passed' if all(r['preserved'] for r in files) else 'failed',errors=[],scope='Rehash original uploads/acquired sources. No source admission, ingestion/build or production acceptance.',elapsed_seconds=time.monotonic()-clock,files=files,inputs_sha256=inputs,artifacts_sha256={})
 (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),files=len(files)),indent=2));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

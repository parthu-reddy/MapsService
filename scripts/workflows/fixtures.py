#!/usr/bin/env python3
"""Verify public UI replay against immutable native-capture bytes; no API rerun claim."""
from pathlib import Path
import datetime as dt,hashlib,json
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fingerprint(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def check():
 path=ROOT/'tests/fixtures/workflows/replay.json';d=json.loads(path.read_text());bodies=set();inputs={str(path.relative_to(ROOT)):sha(path),str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))}
 for n,h in d['sources_sha256'].items():
  p=ROOT/n
  if sha(p)!=h:raise ValueError('Retained source drift '+n)
  inputs[n]=h;source=json.loads(p.read_text())
  for row in source.get('rows',source.get('responses',[])):
   if row.get('status',200)==200:bodies.add(fingerprint(row['body']))
 for key,row in d['responses'].items():
  if row['status']!=200:raise ValueError('Unreviewed replay status')
  if key=='/api/v1/search?q=123456':
   if set(row['body'])!={'kind','postal'} or row['body']['kind']!='pin' or fingerprint(row['body']['postal']) not in bodies:raise ValueError('Unreviewed PIN presentation envelope')
  elif fingerprint(row['body']) not in bodies:raise ValueError('Response lacks retained native bytes '+key)
 if d['responses']['/api/v1/countries/IN/postal-codes/123456/neighbors?include_corners=true']['body']['total_count']!=18:raise ValueError('Corner-contact oracle mismatch')
 run=ROOT/'evidence/P12/workflow-fixture-review'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 report=dict(status='passed',scope=d['scope'],inputs_sha256=inputs,response_projections=len(d['responses']),presentation_derivations=d['derivations'],artifacts_sha256={},production_ready=False)
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');return str((run/'report.json').relative_to(ROOT))
if __name__=='__main__':print(json.dumps(dict(status='passed',evidence=check()),indent=2))

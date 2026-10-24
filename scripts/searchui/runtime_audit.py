#!/usr/bin/env python3
"""Verify and retain the exact compiled/browser/graph artifacts of a run."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--native',type=Path,required=True);a=ap.parse_args()
 run=ROOT/'evidence/P11/ui-runtime-audit'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 queue=[a.native.resolve()];seen=set();artifacts={};inputs={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};errors=[]
 while queue:
  p=queue.pop(0)
  if p in seen:continue
  seen.add(p);d=json.loads(p.read_text())
  if d.get('status')!='passed':errors.append('report not passed '+str(p));continue
  artifacts[os.path.relpath(p,run)]=sha(p)
  for field,base in [('build_sha256',ROOT),('binary_sha256',ROOT/d.get('runtime_directory','')),('candidate_files_sha256',ROOT/d.get('runtime_directory','')),('binaries_sha256',ROOT/d.get('runtime_directory',''))]:
   for n,h in d.get(field,{}).items():
    q=base/n
    if sha(q)!=h:errors.append('artifact changed '+str(q))
    artifacts[os.path.relpath(q,run)]=h
  queue.extend(ROOT/n for n in [d.get('routing_report'),*d.get('browser_reports',[]),*d.get('regression_browser_reports',[])] if n)
 result=dict(status='failed' if errors else 'passed',errors=errors,inputs_sha256=inputs,artifacts_sha256=artifacts,reports=[str(p.relative_to(ROOT)) for p in sorted(seen)])
 (run/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':raise SystemExit(main())

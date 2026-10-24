#!/usr/bin/env python3
"""Verify retained failed/passing search fixture bytes without changing outcomes."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',type=Path,required=True);a=ap.parse_args()
 run=ROOT/'evidence/P11/ui-preservation'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 artifacts={};inputs={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};errors=[];observed=[]
 for folder in [ROOT/'evidence/P11/ui-runs',ROOT/'evidence/P11/search-browser',ROOT/'evidence/P09/directions-browser',ROOT/'evidence/P09/directions-runs']:
  for report in sorted(folder.glob('*/report.json')):
   if report.parent.name<a.baseline.name:continue
   d=json.loads(report.read_text());inputs[str(report.relative_to(ROOT))]=sha(report);observed.append(dict(path=str(report.relative_to(ROOT)),original_outcome=d.get('status',d.get('outcome'))))
   runtime=ROOT/d.get('runtime_directory','')
   groups=[(report.parent,d.get('artifacts_sha256',{})),(runtime,d.get('retained_files_sha256',{})),(runtime,d.get('binary_sha256',{})),(runtime,d.get('candidate_files_sha256',{})),(ROOT,d.get('build_sha256',{}))]
   for base,values in groups:
    for n,h in values.items():
     if Path(n).name=='.DS_Store':continue
     p=(base/n).resolve()
     if sha(p)!=h:errors.append('retained artifact changed '+str(p))
     artifacts[os.path.relpath(p,run)]=h
 result=dict(status='failed' if errors else 'passed',errors=errors,command=[sys.executable,*sys.argv],scope='Artifact-preservation audit only. Original failed and passing outcomes remain unchanged; historical input paths are not promoted to current source acceptance.',observed_runs=observed,inputs_sha256=inputs,artifacts_sha256=artifacts)
 (run/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

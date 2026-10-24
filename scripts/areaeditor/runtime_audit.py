#!/usr/bin/env python3
"""Verify retained native binaries and client builds without reading private DSNs."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,re,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--report',action='append',required=True,type=Path);ap.add_argument('--native-history',type=Path);a=ap.parse_args()
 run=ROOT/'evidence/P08/editor-runtime-audit'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 queue=[(p,False) for p in a.report]
 if a.native_history:
  for p in a.native_history.glob('*/report.json'):queue.append((p,True))
 visited=set();inputs={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))};artifacts={};checked={};errors=[]
 while queue:
  entry,historical=queue.pop(0);path=entry.resolve()
  if (path,historical) in visited:continue
  visited.add((path,historical));path.relative_to(ROOT);d=json.loads(path.read_text());inputs[str(path.relative_to(ROOT))]=sha(path)
  if not historical and (d.get('errors') or not(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_'))):errors.append('Required report did not pass '+str(path.relative_to(ROOT)))
  def check(p,h):
   p=p.resolve();p.relative_to(ROOT)
   if {'private','secrets'}&set(p.relative_to(ROOT).parts):raise ValueError('Private input is not a build artifact')
   if not re.fullmatch('[a-f0-9]{64}',str(h)) or not p.is_file() or sha(p)!=h:errors.append('Retained build artifact mismatch '+str(p.relative_to(ROOT)));return
   checked[str(p.relative_to(ROOT))]=h;artifacts[os.path.relpath(p,run)]=h
  binary=d.get('binary_sha256',{});binary=binary if isinstance(binary,dict) else {}
  for command in d.get('commands',[]):
   argv=command.get('argv',[])
   if '-o' in argv:
    name=Path(argv[argv.index('-o')+1]);h=binary.get(name.name)
    if h:check(name if name.is_absolute() else ROOT/name,h)
  builds=d.get('build_sha256',{})
  for n,h in (builds.items() if isinstance(builds,dict) else []):check(ROOT/n,h)
  if historical:continue
  nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
  for rel in [d.get('browser_report'),d.get('routing_report'),d.get('rendered_report'),*d.get('browser_reports',[]),*d.get('regression_browser_reports',[]),*nested.values()]:
   if rel:queue.append((ROOT/(rel if rel.endswith('/report.json') else rel+'/report.json'),False))
 if not checked:errors.append('No retained build artifacts checked')
 receipt=dict(checked_builds_sha256=checked,source_reports=[str(p.relative_to(ROOT)) for p in sorted({p for p,historical in visited})],scope='Retained build identity only; failed historical test outcomes remain failed. No private DSNs/keys were read and no source, device or production acceptance is added.')
 (run/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');artifacts['receipt.json']=sha(run/'receipt.json')
 report=dict(status='failed' if errors else 'passed',errors=errors,checked_build_files=len(checked),inputs_sha256=inputs,artifacts_sha256=artifacts,scope=receipt['scope'])
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),checked_build_files=len(checked),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

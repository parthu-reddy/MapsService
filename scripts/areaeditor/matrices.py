#!/usr/bin/env python3
"""Sequential full root/subpath editor inventories; preserve each original run."""
from pathlib import Path
import datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=ROOT/'evidence/P08/editor-matrices'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 inputs=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/areaeditor/probe.py',*[p for folder in ['apps/web/src','internal/areas','tests/e2e/areas'] for p in (ROOT/folder).rglob('*') if p.is_file()]]
 before={str(p.relative_to(ROOT)):sha(p) for p in inputs};reports={};commands=[];errors=[]
 install_cancellation()
 for name,base in [('root','/'),('subpath','/maps-service/')]:
  argv=['python3','scripts/areaeditor/probe.py','--base',base]
  try:p=owned_run(argv,cwd=ROOT,timeout=2300,grace=45);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','bounded matrix timeout',124
  except RuntimeError as exc:out,err,code='',str(exc),130
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code))
  try:reports[name]=json.loads(out)['evidence']+'/report.json'
  except (ValueError,KeyError):errors.append('missing '+name+' report')
  if code:errors.append(name+' failed; original attempt retained');break
  print(json.dumps(dict(completed=name,evidence=reports[name])),flush=True)
 if any(sha(ROOT/n)!=h for n,h in before.items()):errors.append('input drift')
 report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,reports=reports,inputs_sha256=before,artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors)),flush=True);return bool(errors)
if __name__=='__main__':sys.exit(main())

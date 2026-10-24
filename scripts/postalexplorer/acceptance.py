#!/usr/bin/env python3
"""Serial rendered acceptance: resource-preservation snapshots must not overlap fixtures."""
from pathlib import Path
import datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=ROOT/'evidence/P07/explorer-validation'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 paths=[Path(__file__),*[p for p in (ROOT/'apps/web/src').rglob('*') if p.is_file()],*list((ROOT/'internal/postal').glob('*.go'))]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in paths};commands=[];reports={};errors=[]
 stages=[('root',['scripts/postalexplorer/probe.py']),('subpath',['scripts/postalexplorer/probe.py','--base','/maps-service/']),('maproot',['scripts/mapexperience/probe.py']),('mapsubpath',['scripts/mapexperience/probe.py','--base','/maps-service/']),('foundation',['scripts/e2e/foundation.py'])]
 for name,args in stages:
  argv=[sys.executable,*args];at=dt.datetime.now(dt.timezone.utc).isoformat();print(json.dumps(dict(starting=name,command=argv)),flush=True)
  try:p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=1150);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as e:out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out;err='bounded stage timeout';code=124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,started_at_utc=at,exit_code=code,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  try:
   value=json.loads(out[out.find('{'):]);path=value['evidence'];reports[name]=path if path.endswith('/report.json') else path+'/report.json'
  except (ValueError,KeyError):errors.append('missing report '+name)
  if code:errors.append('stage failed '+name);break
  print(json.dumps(dict(completed=name,evidence=reports[name])),flush=True)
 if inputs!={str(p.relative_to(ROOT)):sha(p) for p in paths}:errors.append('inputs changed during serial validation')
 result=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,reports=reports,scope='Current serial full rendered explorer/root/subpath/map/foundation matrices; native regression reports remain separate.',inputs_sha256=inputs,artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors)),flush=True);return bool(errors)
if __name__=='__main__':sys.exit(main())

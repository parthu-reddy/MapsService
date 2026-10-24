#!/usr/bin/env python3
"""After the compatibility matrix, run workflow and affected regressions serially."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
sys.path.insert(0,str(ROOT/'scripts/workflows'))
from regress import success,current

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--after-matrix',type=Path,required=True);ap.add_argument('--resume',type=Path);a=ap.parse_args()
 prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 out=ROOT/'evidence/P12/compatibility-validation'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 report=dict(status='waiting',owned_pid=os.getpid(),started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),errors=[],commands=[],reports={},inputs_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},scope='Serial current workflow and affected regression composition after the client matrix. Every child keeps its native/replay/device/product limits.',production_ready=False)
 def write():
  report['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 def deep_current(path):
  if not current(path):return False
  d=json.loads(path.read_text())
  if 'browser_report' in d and not current(ROOT/d['browser_report']):return False
  return all(deep_current(ROOT/n) for n in d.get('reports',{}).values())
 install_cancellation();write();deadline=time.monotonic()+2400
 try:
  while True:
   dependency=json.loads(a.after_matrix.read_text())
   if success(dependency):break
   if dependency.get('status') in ['failed','cancelled'] or time.monotonic()>deadline:raise RuntimeError('Matrix did not pass; original attempt retained')
   time.sleep(1)
  if not deep_current(a.after_matrix):raise RuntimeError('Matrix inputs/artifacts are no longer current')
  report['reports']['matrix']=str(a.after_matrix);report['status']='running';write()
  jobs=[('workflows',['python3','scripts/workflows/matrix.py']),('regressions',['python3','scripts/workflows/regress.py'])]
  if 'workflows' in prior:jobs[0][1].extend(['--resume',prior['workflows']])
  if 'regressions' in prior:jobs[1][1].extend(['--resume',prior['regressions']])
  # Lifecycle already includes the complete current CI: do not run it twice.
  for name in ['saved-native','area-native','map-root','map-subpath','postal-root','postal-subpath','search-directions','editor-root','editor-subpath','saved-root','saved-subpath','metadata-root','metadata-subpath','foundation','lifecycle','packaging']:jobs[1][1].extend(['--job',name])
  for name,argv in jobs:
   result=owned_run(argv,cwd=ROOT,timeout=10800,grace=45);(out/(name+'.stdout')).write_text(result.stdout);(out/(name+'.stderr')).write_text(result.stderr);report['commands'].append(dict(name=name,argv=argv,exit_code=result.returncode))
   try:report['reports'][name]=json.loads(result.stdout[result.stdout.rfind('\n{')+1:] if '\n{' in result.stdout else result.stdout)['evidence']
   except (ValueError,KeyError):raise RuntimeError('Missing child report '+name)
   if result.returncode:raise RuntimeError(name+' failed; original attempt retained')
   write();print(json.dumps(dict(completed=name,report=report['reports'][name])),flush=True)
 except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as e:report['errors'].append(str(e))
 report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat());write();print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),reports=report['reports'],errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

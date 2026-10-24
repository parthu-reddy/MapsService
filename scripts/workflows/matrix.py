#!/usr/bin/env python3
"""Run both pinned-browser base-path workflow matrices; preserve selective reuse."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
from regress import current

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--resume',type=Path);a=ap.parse_args();prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P12/workflow-matrix'/rid;run.mkdir(parents=True);report=dict(status='running',owned_pid=os.getpid(),errors=[],commands=[],reports={},inputs_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},scope='Both current root/subpath five-project workflow inventories; native public responses retain their explicitly replayed scope.',production_ready=False)
 def write():
  report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='report.json'};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 install_cancellation();write()
 for name,base in [('root','/'),('subpath','/maps-service/')]:
  if name in prior:
   p=ROOT/prior[name]
   if current(p) and current(ROOT/json.loads(p.read_text())['browser_report']):report['reports'][name]=prior[name];report['commands'].append(dict(name=name,kind='reused_exact_current_native_and_browser_inputs_and_artifacts'));write();continue
  argv=['python3','scripts/workflows/probe.py','--base',base];at=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=owned_run(argv,cwd=ROOT,timeout=1800,grace=45);out,err,code=p.stdout,p.stderr,p.returncode
  except (RuntimeError,subprocess.TimeoutExpired) as e:out,err,code='',str(e),130
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);report['commands'].append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at))
  try:rel=json.loads(out)['evidence'];report['reports'][name]=rel+'/report.json'
  except (ValueError,KeyError):report['errors'].append('missing workflow report '+name)
  if code:report['errors'].append(name+' failed; first attempt retained');write();break
  write();print(json.dumps(dict(completed=name,evidence=report['reports'][name])),flush=True)
 report['status']='failed' if report['errors'] else 'passed';write();print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),reports=report['reports'],errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Both base paths and five pinned client projects, with immutable attempts."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
sys.path.insert(0,str(ROOT/'scripts/workflows'))
from regress import current
sys.path.insert(0,str(ROOT/'scripts/basemap'))
from archive_run import resolve

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def child_argv(base,archive):return ['python3','scripts/compatibility/probe.py','--base',base,'--archive-report',str(archive)]
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--resume',type=Path);ap.add_argument('--archive-report',type=Path,help='W01 build report; default is the newest current one');a=ap.parse_args()
 archive=resolve(a.archive_report)
 prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P12/compatibility-matrix'/stamp;out.mkdir(parents=True)
 report=dict(status='running',owned_pid=os.getpid(),started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],reports={},inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),archive]},scope='P12-W05 rendered compatibility slice; platform fault injection, retained public API transport replay and actual private fixture stores remain separate from full original/physical-device/source/authenticated/production acceptance.',production_ready=False)
 def write():
  report['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 install_cancellation();write()
 for name,base in [('root','/'),('subpath','/maps-service/')]:
  if name in prior:
   p=ROOT/prior[name]
   if current(p) and current(ROOT/json.loads(p.read_text())['browser_report']):report['reports'][name]=prior[name];report['commands'].append(dict(name=name,kind='reused_exact_current_inputs_and_artifacts'));write();continue
  argv=child_argv(base,archive)
  result=owned_run(argv,cwd=ROOT,timeout=1800,grace=45);(out/(name+'.stdout')).write_text(result.stdout);(out/(name+'.stderr')).write_text(result.stderr);report['commands'].append(dict(name=name,argv=argv,exit_code=result.returncode))
  try:report['reports'][name]=json.loads(result.stdout)['evidence']+'/report.json'
  except (ValueError,KeyError):report['errors'].append('Missing child '+name)
  if result.returncode:report['errors'].append(name+' failed; first failure retained');write();break
  write();print(json.dumps(dict(completed=name,evidence=report['reports'][name])),flush=True)
 report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat());write();print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

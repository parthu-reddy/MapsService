#!/usr/bin/env python3
"""Current P12-W01 shared browser/native gates, retaining attempts and exact reuse."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def success(d):return not d.get('errors') and (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_'))
def current(p):
 d=json.loads(p.read_text())
 return success(d) and all(sha(ROOT/n)==h for n,h in d.get('inputs_sha256',{}).items()) and all(sha(p.parent/n)==h for n,h in d.get('artifacts_sha256',{}).items())
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--resume',type=Path);ap.add_argument('--job',action='append');ap.add_argument('--after-report',type=Path);a=ap.parse_args()
 prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P12/workflow-regressions'/rid;run.mkdir(parents=True)
 jobs=[('ci',['python3','scripts/dev/ci.py']),('saved-native',['make','saved-routes-test']),('area-native',['python3','scripts/arearevisions/probe.py']),('map-root',['python3','scripts/mapexperience/probe.py']),('map-subpath',['python3','scripts/mapexperience/probe.py','--base','/maps-service/']),('postal-root',['python3','scripts/postalexplorer/probe.py']),('postal-subpath',['python3','scripts/postalexplorer/probe.py','--base','/maps-service/']),('search-directions',['python3','scripts/searchui/probe.py']),('editor-root',['python3','scripts/areaeditor/probe.py']),('editor-subpath',['python3','scripts/areaeditor/probe.py','--base','/maps-service/']),('saved-root',['python3','scripts/areasaved/probe.py']),('saved-subpath',['python3','scripts/areasaved/probe.py','--base','/maps-service/']),('metadata-root',['python3','scripts/implementation/probe_metadata_browser.py']),('metadata-subpath',['python3','scripts/implementation/probe_metadata_browser.py','--base','/maps-service/']),('foundation',['python3','scripts/e2e/foundation.py']),('lifecycle',['make','lifecycle-test']),('packaging',['python3','scripts/implementation/probe_repository_hygiene.py'])]
 if a.job:jobs=[(n,v) for n,v in jobs if n in a.job]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),*[p for f in ['internal','cmd','apps/web/src'] for p in (ROOT/f).rglob('*') if p.suffix in {'.go','.sql','.ts','.tsx','.css'}]]}
 report=dict(status='running',owned_pid=os.getpid(),started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],reports={},inputs_sha256=inputs,scope='Current selected integration regressions; each native/browser child retains its own source/data/identity/device limits.',production_ready=False)
 def write():
  report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='report.json'};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 install_cancellation();write()
 for name,argv in jobs:
  if name=='map-root' and a.after_report:
   deadline=time.monotonic()+1200;ready=False
   while time.monotonic()<deadline:
    try:dependency=json.loads(a.after_report.read_text())
    except (FileNotFoundError,json.JSONDecodeError):time.sleep(1);continue
    if success(dependency):ready=True;break
    if dependency.get('status') in ['failed','cancelled'] or dependency.get('outcome')=='failed':break
    time.sleep(1)
   if not ready:report['errors'].append('Workflow prerequisite did not pass; original report retained');write();break
  if name in prior and current(ROOT/prior[name]):report['reports'][name]=prior[name];report['commands'].append(dict(name=name,kind='reused_exact_current_inputs_and_artifacts',report=prior[name]));write();print(json.dumps(dict(reused=name,evidence=prior[name])),flush=True);continue
  at=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=owned_run(argv,cwd=ROOT,timeout=3600,grace=45);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','bounded regression timeout',124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);report['commands'].append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  try:
   value=json.loads(out[out.rfind('\n{')+1:] if '\n{' in out else out);rel=value['evidence'];report['reports'][name]=rel if rel.endswith('/report.json') else rel+'/report.json'
  except (ValueError,KeyError):report['errors'].append('missing child report '+name)
  if code:report['errors'].append(name+' failed; first attempt retained');write();break
  write();print(json.dumps(dict(completed=name,evidence=report['reports'].get(name))),flush=True)
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):report['errors'].append('source drift during regression interval')
 report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat());write();print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

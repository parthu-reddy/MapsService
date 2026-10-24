#!/usr/bin/env python3
"""Current P13-W04 affected native/CI/foundation gates, retaining attempts and exact reuse."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def success(d):return not d.get('errors') and (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_'))
def current(p):
 d=json.loads(p.read_text())
 return success(d) and all(sha(ROOT/n)==h for n,h in d.get('inputs_sha256',{}).items()) and all(sha(p.parent/n)==h for n,h in d.get('artifacts_sha256',{}).items())
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--resume',type=Path);ap.add_argument('--job',action='append');a=ap.parse_args()
 prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P13/rebinding-regressions'/rid;run.mkdir(parents=True)
 jobs=[('database',['make','database-test']),('releases',['make','releases-test']),('roads',['make','roads-test']),('saved',['make','saved-routes-test']),('typed',['make','typed-routing-controls-test']),('jobs',['make','ingestion-jobs-test']),('metadata',['make','metadata-test']),('catalogue',['make','catalogue-test']),('permissions',['make','permissions-test']),('controls',['make','controls-test']),('foundation',['python3','scripts/e2e/foundation.py']),('lifecycle',['make','lifecycle-test']),('packaging',['python3','scripts/implementation/probe_repository_hygiene.py'])]
 if a.job:jobs=[(n,v) for n,v in jobs if n in a.job]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),*[p for f in ['internal','cmd','apps/web/src'] for p in (ROOT/f).rglob('*') if p.suffix in {'.go','.sql','.ts','.tsx','.css'}]]}
 report=dict(status='running',owned_pid=os.getpid(),started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],reports={},inputs_sha256=inputs,scope='Current 24-migration database, release/road/saved/control native prerequisites, jobs/metadata/catalogue/permissions/controls, 70 foundation browser checks, CI/lifecycle and packaging. Existing product browser inputs remain unchanged; no new rendered queue/product identity or source/India/device/production acceptance',production_ready=False)
 def write():
  report['artifacts_sha256']={p.name:sha(p) for p in run.iterdir() if p.is_file() and p.name!='report.json'};(run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
 install_cancellation();write()
 for name,argv in jobs:
  if name in prior and current(ROOT/prior[name]):
   report['reports'][name]=prior[name];report['commands'].append(dict(name=name,kind='reused_exact_current_inputs_and_artifacts',report=prior[name]))
   if name=='lifecycle':report['reports']['ci']=json.loads((ROOT/prior[name]).read_text())['ci_evidence']
   write();print(json.dumps(dict(reused=name,evidence=prior[name])),flush=True);continue
  at=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=owned_run(argv,cwd=ROOT,timeout=3600,grace=45);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','bounded regression timeout',124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);report['commands'].append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  try:
   value=json.loads(out[out.rfind('\n{')+1:] if '\n{' in out else out);rel=value['evidence'];report['reports'][name]=rel if rel.endswith('/report.json') else rel+'/report.json'
  except (ValueError,KeyError):report['errors'].append('missing child report '+name)
  if code:report['errors'].append(name+' failed; first attempt retained');write();break
  if name=='lifecycle' and not code:
   lifecycle=json.loads((ROOT/report['reports'][name]).read_text());report['reports']['ci']=lifecycle['ci_evidence']
  write();print(json.dumps(dict(completed=name,evidence=report['reports'].get(name))),flush=True)
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):report['errors'].append('source drift during regression interval')
 report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat());write();print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=report['errors']),indent=2));return bool(report['errors'])
if __name__=='__main__':sys.exit(main())

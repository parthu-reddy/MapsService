#!/usr/bin/env python3
"""Scoped saved-selection regressions; exact reuse and one lifecycle-owned CI run."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from verify_metadata_editor import current as proof_current

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def binary_paths(path, report):
 roots={'database-runs':'.tools/P03/database','contract-runs':'.tools/P10/contracts','revision-runs':'.tools/P08/revisions','road-runs':'.tools/P10/roads','saved-route-runs':'.tools/P10/saved-routes'}
 name=path.parent.parent.name
 if report.get('binary_sha256') and name in roots:
  return {ROOT/roots[name]/report['run_id']/n:h for n,h in report['binary_sha256'].items()}
 return {}
def current(path):
 try:
  d=json.loads(path.read_text())
  return (d.get('passed') is True or d.get('status')=='passed' or str(d.get('outcome','')).startswith('passed_')) and not d.get('errors') and all(sha(ROOT/n)==h for n,h in d['inputs_sha256'].items()) and all(sha(path.parent/n)==h for n,h in d['artifacts_sha256'].items()) and all(sha(p)==h for p,h in binary_paths(path,d).items()) and proof_current(path)
 except (OSError,KeyError,ValueError,TypeError,AttributeError):return False

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--resume',type=Path);a=ap.parse_args()
 prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 out=ROOT/'evidence/P10/saved-selection-regressions'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 paths=[Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/implementation/verify_metadata_editor.py',ROOT/'go.mod',ROOT/'go.sum',*[p for folder in ['internal','cmd','apps/web/src'] for p in (ROOT/folder).rglob('*') if p.suffix in {'.go','.sql','.ts','.tsx','.css'}]]
 d=dict(status='running',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],reports={},errors=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},scope='Affected saved-route/native/restart, exact unchanged domain prerequisites, current lifecycle-owned CI/packaging and two selected existing workflow read/privacy tests per hosting base on Chromium. Prior full matrices retain historical scope.',production_ready=False)
 def write():
  d['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(d,indent=2)+'\n')
 install_cancellation();write()
 jobs=[('database',['make','database-test']),('permissions',['make','permissions-test']),('controls',['make','controls-test']),('metadata',['make','metadata-test']),('roads',['make','roads-test']),('areas',['python3','scripts/arearevisions/probe.py']),('saved-native',['make','saved-routes-test']),('workflow-root',['python3','scripts/implementation/probe_metadata_browser.py','--workflows','--project','chromium-desktop','--grep','private saved path|denied and late private']),('workflow-subpath',['python3','scripts/implementation/probe_metadata_browser.py','--workflows','--project','chromium-desktop','--grep','private saved path|denied and late private','--base','/maps-service/']),('lifecycle',['make','lifecycle-test']),('packaging',['python3','scripts/implementation/probe_repository_hygiene.py'])]
 for name,argv in jobs:
  if name in prior and current(ROOT/prior[name]):
   d['reports'][name]=prior[name];d['commands'].append(dict(name=name,kind='reused_exact_current_inputs_and_artifacts',report=prior[name]));write();print(json.dumps(dict(reused=name,report=prior[name])),flush=True)
  else:
   at=time.monotonic()
   try:p=owned_run(argv,cwd=ROOT,timeout=1800,grace=45);stdout,stderr,code=p.stdout,p.stderr,p.returncode
   except subprocess.TimeoutExpired:stdout,stderr,code='','bounded regression timeout',124
   (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr);d['commands'].append(dict(name=name,argv=argv,exit_code=code,elapsed_seconds=time.monotonic()-at))
   try:
    value=json.loads(stdout[stdout.find('{'):]);rel=value['evidence'];d['reports'][name]=rel if rel.endswith('/report.json') else rel+'/report.json'
   except (ValueError,KeyError):d['errors'].append('missing report '+name)
   if code:d['errors'].append(name+' failed; retained first attempt');write();break
   if not current(ROOT/d['reports'][name]):d['errors'].append('noncurrent child '+name);write();break
   write();print(json.dumps(dict(completed=name,report=d['reports'][name])),flush=True)
  if name=='lifecycle':
   row=json.loads((ROOT/d['reports'][name]).read_text());ci=row['ci_evidence']
   if not current(ROOT/ci):d['errors'].append('noncurrent lifecycle-owned CI');break
   d['reports']['ci']=ci;d['commands'].append(dict(name='ci',kind='reuse_exact_current_lifecycle_owned_CI',report=ci));write()
 if any(sha(ROOT/n)!=h for n,h in d['inputs_sha256'].items()):d['errors'].append('input drift')
 d['status']='failed' if d['errors'] else 'passed';d['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();write();print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors']),indent=2));return bool(d['errors'])
if __name__=='__main__':raise SystemExit(main())

#!/usr/bin/env python3
"""P10-W03 matrices and required affected regressions; exact-input selective resume."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,sys,subprocess
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def current(path,seen=None):
 seen=set() if seen is None else seen
 path=path.resolve()
 if path in seen:return True
 seen.add(path)
 try:
  d=json.loads(path.read_text())
  valid=(d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) and not d.get('errors') and all(sha(ROOT/n)==h for n,h in d['inputs_sha256'].items()) and all(sha(path.parent/n)==h for n,h in d['artifacts_sha256'].items() if Path(n).name!='.DS_Store')
  nested=d.get('reports',{});nested=nested if isinstance(nested,dict) else {}
  children=[d.get('browser_report'),d.get('routing_report'),d.get('rendered_report'),*d.get('browser_reports',[]),*d.get('regression_browser_reports',[]),*nested.values()]
  return valid and all(current(ROOT/(n if n.endswith('/report.json') else n+'/report.json'),seen) for n in children if n)
 except (OSError,KeyError,TypeError):return False

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--resume',type=Path);ap.add_argument('--reuse',action='append',type=Path,default=[]);a=ap.parse_args()
 prior={}
 for p in [*a.reuse,*([a.resume] if a.resume else [])]:prior.update(json.loads(p.read_text()).get('reports',{}))
 run=ROOT/'evidence/P10/editor-verification'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 jobs=[('metadata-native',['python3','scripts/implementation/probe_metadata_editor.py']),('metadata-root',['python3','scripts/implementation/probe_metadata_browser.py']),('metadata-subpath',['python3','scripts/implementation/probe_metadata_browser.py','--base','/maps-service/']),('roads',['make','roads-test']),('saved-root',['python3','scripts/areasaved/probe.py']),('saved-subpath',['python3','scripts/areasaved/probe.py','--base','/maps-service/']),('revisions',['python3','scripts/arearevisions/probe.py']),('editor-root',['python3','scripts/areaeditor/probe.py']),('editor-subpath',['python3','scripts/areaeditor/probe.py','--base','/maps-service/']),('map-root',['python3','scripts/mapexperience/probe.py']),('map-subpath',['python3','scripts/mapexperience/probe.py','--base','/maps-service/']),('postal-root',['python3','scripts/postalexplorer/probe.py']),('postal-subpath',['python3','scripts/postalexplorer/probe.py','--base','/maps-service/']),('foundation',['python3','scripts/e2e/foundation.py']),('search-directions',['python3','scripts/searchui/probe.py']),('database',['make','database-test']),('permissions',['make','permissions-test']),('controls',['make','controls-test']),('ci',['python3','scripts/dev/ci.py']),('lifecycle',['make','lifecycle-test']),('packaging',['python3','scripts/implementation/probe_repository_hygiene.py'])]
 paths=[Path(__file__),*[p for f in ['internal','cmd','apps/web/src','scripts/areasaved','tests/e2e/savedareas','tests/e2e/metadata','tests/metadata'] for p in (ROOT/f).rglob('*') if p.is_file() and p.name!='.DS_Store' and '__pycache__' not in p.parts]]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in paths};reports={};commands=[];errors=[]
 install_cancellation()
 for name,argv in jobs:
  if name in prior:
   p=ROOT/prior[name]
   if current(p):reports[name]=prior[name];commands.append(dict(name=name,kind='reused_exact_inputs_and_artifacts',report=prior[name]));print(json.dumps(dict(reused=name,evidence=prior[name])),flush=True);continue
  at=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=owned_run(argv,cwd=ROOT,timeout=3000,grace=45);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','bounded verification timeout',124
  except RuntimeError as exc:out,err,code='',str(exc),130
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  try:
   value=json.loads(out[out.find('{'):]);rel=value['evidence'];reports[name]=rel if rel.endswith('/report.json') else rel+'/report.json'
  except (ValueError,KeyError):errors.append('Missing report '+name)
  if code:errors.append(name+' failed; first failure retained');break
  print(json.dumps(dict(completed=name,evidence=reports.get(name))),flush=True)
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):errors.append('Input drift')
 report=dict(status='failed' if errors else 'passed',errors=errors,reports=reports,commands=commands,inputs_sha256=inputs,artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors)),flush=True);return bool(errors)
if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Sequential area editor regression gates with exact-current selective reuse."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--resume',type=Path);ap.add_argument('--ci',type=Path);a=ap.parse_args()
 prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 if a.ci:prior['ci']=str(a.ci.relative_to(ROOT)) if a.ci.is_absolute() else str(a.ci)
 run=ROOT/'evidence/P08/editor-regressions'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 jobs=[('geometry',['python3','scripts/areageometry/probe.py']),('database',['make','database-test']),('ci',['python3','scripts/dev/ci.py']),('lifecycle',['make','lifecycle-test']),('packaging',['python3','scripts/implementation/probe_repository_hygiene.py']),('map-root',['python3','scripts/mapexperience/probe.py']),('map-subpath',['python3','scripts/mapexperience/probe.py','--base','/maps-service/']),('postal-root',['python3','scripts/postalexplorer/probe.py']),('postal-subpath',['python3','scripts/postalexplorer/probe.py','--base','/maps-service/']),('foundation',['python3','scripts/e2e/foundation.py']),('search-directions',['python3','scripts/searchui/probe.py'])]
 paths=[Path(__file__),ROOT/'scripts/dev/owned_process.py',*[p for folder in ['internal','cmd','apps/web/src'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in {'.go','.sql','.ts','.tsx','.css'}]]
 inputs={str(p.relative_to(ROOT)):sha(p) for p in paths};reports={};commands=[];errors=[]
 install_cancellation()
 for name,argv in jobs:
  if name in prior:
   p=ROOT/prior[name];d=json.loads(p.read_text())
   if (d.get('status')=='passed' or d.get('passed') is True or str(d.get('outcome','')).startswith('passed_')) and not d.get('errors') and all(sha(ROOT/n)==h for n,h in d['inputs_sha256'].items()) and all(sha(p.parent/n)==h for n,h in d['artifacts_sha256'].items()):
    reports[name]=prior[name];commands.append(dict(name=name,kind='reused_exact_current_inputs_and_artifacts',report=prior[name]));print(json.dumps(dict(reused=name,evidence=prior[name])),flush=True);continue
  at=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=owned_run(argv,cwd=ROOT,timeout=3000,grace=45);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','bounded regression timeout',124
  except RuntimeError as exc:out,err,code='',str(exc),130
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  try:
   value=json.loads(out[out.find('{'):]);rel=value['evidence'];reports[name]=rel if rel.endswith('/report.json') else rel+'/report.json'
  except (ValueError,KeyError):errors.append('missing report '+name)
  if code:errors.append(name+' failed; first attempt retained');break
  print(json.dumps(dict(completed=name,evidence=reports.get(name))),flush=True)
 if any(sha(ROOT/n)!=h for n,h in inputs.items()):errors.append('compiled input drift')
 d=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,reports=reports,inputs_sha256=inputs,artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(dict(status=d['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

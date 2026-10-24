#!/usr/bin/env python3
"""Serial W05 native, browser and build regressions with retained failures."""
from pathlib import Path
import argparse,datetime,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--reuse',type=Path,help='Verify and reuse exact-current passing children of a retained collector');a=ap.parse_args();reused={}
 if a.reuse:
  priorpath=a.reuse.resolve();
  if not any(priorpath.is_relative_to(ROOT/folder) for folder in ['evidence/P05/session-regressions','evidence/P05/controls-regressions']):raise ValueError('unexpected reuse path')
  prior=json.loads(priorpath.read_text())
  for name,h in prior['artifacts_sha256'].items():
   if sha(priorpath.parent/name)!=h:raise ValueError('retained collector artifact drift')
  for name,rel in prior['reports'].items():
   if name=='ci':continue
   path=ROOT/rel;value=json.loads(path.read_text())
   if value.get('errors') or not(value.get('status')=='passed' or value.get('outcome') in ['passed_database_foundation','passed_foundation_browser_e2e']):continue
   if all(sha(ROOT/n)==h for n,h in value['inputs_sha256'].items()) and all(sha(path.parent/n)==h for n,h in value['artifacts_sha256'].items()):reused[name]=rel
 run=ROOT/'evidence/P05/session-regressions'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 sequence=[('database',['scripts/implementation/probe_database.py']),('identity',['scripts/implementation/probe_identity.py']),('permissions',['scripts/implementation/probe_permissions.py']),('delivery',['scripts/implementation/probe_delivery.py']),('controls',['scripts/implementation/probe_controls.py']),('ingestion',['scripts/implementation/probe_ingestion.py']),('postal',['scripts/implementation/probe_postal_import.py']),('quality',['scripts/implementation/probe_quality.py']),('osm',['scripts/implementation/probe_osm_inputs.py']),('jobs',['scripts/implementation/probe_jobs.py']),('browser-root',['scripts/e2e/session_recovery.py']),('browser-subpath',['scripts/e2e/session_recovery.py','--base','/maps-service/']),('identity-browser-root',['scripts/e2e/identity.py']),('identity-browser-subpath',['scripts/e2e/identity.py','--base','/maps-service/']),('foundation-browser',['scripts/e2e/foundation.py']),('lifecycle',['scripts/implementation/probe_lifecycle.py']),('hygiene',['scripts/implementation/probe_repository_hygiene.py'])]
 report=dict(started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),commands=[],reports={},errors=[],scope='Serial current W05 migration, authority, identity, delivery, data/job, root/subpath rendered login, lifecycle/CI and native packaging regressions. Current foundation rendering is tested; editor/source/engine results are reused only in unchanged scope. No source admission, physical devices or production acceptance.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'Makefile',*[ROOT/args[0] for _,args in sequence]]})
 for name,args in sequence:
  argv=[sys.executable,*args];started=datetime.datetime.now(datetime.timezone.utc).isoformat()
  try:
   if name in reused:
    out=json.dumps(dict(evidence=reused[name]));err='';code=0
   else:
    p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=900);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as e:out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out;err='Bounded regression deadline exceeded';code=124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);report['commands'].append(dict(name=name,argv=argv,exit_code=code,started_at_utc=started,finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat()))
  try:
   summary=json.loads(out);path=ROOT/summary['evidence'];path=path if path.name=='report.json' else path/'report.json';path.resolve().relative_to(ROOT/'evidence');value=json.loads(path.read_text());report['reports'][name]=str(path.relative_to(ROOT))
   if name=='lifecycle':report['reports']['ci']=value['ci_evidence']
  except (ValueError,KeyError,TypeError,OSError):report['errors'].append('report selection failed '+name)
  if name in reused:report['commands'][-1]['reused_from']=str(a.reuse);report['commands'][-1]['evidence_executed_in_prior_run']=True
  print(json.dumps(dict(regression=name,exit_code=code,report=report['reports'].get(name))),flush=True)
  if code:report['errors'].append(name+' failed; retained separately')
  if report['errors']:break
 if any(sha(ROOT/p)!=h for p,h in report['inputs_sha256'].items()):report['errors'].append('collector input drift')
 report.update(status='failed' if report['errors'] else 'passed',finished_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()});(run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(evidence=str((run/'report.json').relative_to(ROOT)),status=report['status'],errors=report['errors'])),flush=True);return bool(report['errors'])
if __name__=='__main__':raise SystemExit(main())

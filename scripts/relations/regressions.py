#!/usr/bin/env python3
"""Sequential affected regression inventories; preserve each first failure."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--resume',type=Path);ap.add_argument('--rerun',action='append',default=[]);a=ap.parse_args()
 prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 run=ROOT/'evidence/P07/relations-regressions'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 inputs=[Path(__file__),ROOT/'Makefile',ROOT/'deploy/Caddyfile.production.example',ROOT/'contracts/openapi/maps-v1.json',ROOT/'apps/web/src/api-schema.d.ts']
 inputs += [p for d in ['internal','cmd'] for p in (ROOT/d).rglob('*') if p.suffix in {'.go','.sql'}]
 hashes={str(p.relative_to(ROOT)):sha(p) for p in inputs};commands=[];errors=[];reports={}
 sequence=[('graph',[sys.executable,'scripts/postalgraph/probe.py']),('postal',['make','postal-api-test']),('cache',['make','postal-cache-test']),('database',['make','database-test']),('import',['make','postal-import-test']),('telemetry',['make','telemetry-test']),('lifecycle',['make','lifecycle-test']),('hygiene',[sys.executable,'scripts/implementation/probe_repository_hygiene.py']),('ci',[sys.executable,'scripts/dev/ci.py'])]
 for name,argv in sequence:
  if name in prior and name not in a.rerun:
   path=ROOT/prior[name];r=json.loads(path.read_text())
   success=r.get('passed') is True or r.get('status')=='passed' or r.get('outcome')=='passed_database_foundation'
   current=all(sha(ROOT/n)==h for n,h in r.get('inputs_sha256',{}).items()) and all(sha(path.parent/n)==h for n,h in r.get('artifacts_sha256',{}).items())
   if success and not r.get('errors') and current:
    reports[name]=prior[name];commands.append(dict(name=name,kind='reused_exact_current_inputs_and_artifacts',report=prior[name]));print(json.dumps(dict(reused=name,evidence=prior[name])),flush=True);continue
  at=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=subprocess.run(argv,cwd=ROOT,text=True,capture_output=True,timeout=600);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as e:out=e.stdout or '';out=out.decode() if isinstance(out,bytes) else out;err='bounded regression timeout';code=124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  # A runner may emit make's command line before its final JSON object.
  pos=out.find('{')
  try:
   value=json.loads(out[pos:]);path=value['evidence'];reports[name]=path if path.endswith('/report.json') else path+'/report.json'
  except (ValueError,KeyError):
   if code==0:errors.append('missing retained report '+name)
  if code:errors.append(name+' failed; retained first attempt');break
  print(json.dumps(dict(completed=name,evidence=reports.get(name))),flush=True)
 if hashes!={str(p.relative_to(ROOT)):sha(p) for p in inputs}:errors.append('inputs changed during regression run')
 result=dict(status='failed' if errors else 'passed',scope='Fresh sequential affected native/API/ingestion/database/telemetry/lifecycle/packaging and local CI inventories. No rendered browser, source rights, release activation or production acceptance.',commands=commands,errors=errors,reports=reports,inputs_sha256=hashes,artifacts_sha256={p.name:sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(status=result['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Fresh affected regressions plus explicit unchanged-input proof reuse."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def input_files():
 paths=[Path(__file__),ROOT/'scripts/dev/ci.py',ROOT/'scripts/implementation/probe_lifecycle.py',ROOT/'scripts/implementation/probe_repository_hygiene.py',ROOT/'contracts/openapi/routing-profile-candidate-v1.json',ROOT/'scripts/routingprofiles/check-schema.mjs']
 paths.extend(p for folder in ['cmd','internal','apps/web/src'] for p in (ROOT/folder).rglob('*') if p.is_file() and p.suffix in {'.go','.sql','.ts','.css'})
 return sorted(set(paths))
def compiled_inventory(d):
 current={str(p.relative_to(ROOT)) for folder in ['cmd','internal','apps/web/src'] for p in (ROOT/folder).rglob('*') if p.is_file() and (p.suffix in {'.go','.sql'} or folder=='apps/web/src')}
 recorded={n for n in d['inputs_sha256'] if n.startswith(('cmd/','internal/','apps/web/src/')) and (Path(n).suffix in {'.go','.sql'} or n.startswith('apps/web/src/'))}
 return current==recorded
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--resume',type=Path);a=ap.parse_args();prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 run=ROOT/'evidence/P09/profile-regressions'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 paths=input_files()
 inputs={str(p.relative_to(ROOT)):sha(p) for p in paths};errors=[];commands=[];reports={};reuse={}
 for name,argv in [('ci',[sys.executable,'scripts/dev/ci.py']),('lifecycle',['make','lifecycle-test']),('hygiene',[sys.executable,'scripts/implementation/probe_repository_hygiene.py'])]:
  if name in prior:
   path=ROOT/prior[name];d=json.loads(path.read_text());success=d.get('passed') is True or d.get('status')=='passed' or d.get('outcome')=='passed_lifecycle'
   if success and (name!='ci' or compiled_inventory(d)) and not d.get('errors') and all(sha(ROOT/n)==h for n,h in d['inputs_sha256'].items()) and all(sha(path.parent/n)==h for n,h in d['artifacts_sha256'].items()):
    reports[name]=prior[name];commands.append(dict(name=name,kind='reused_exact_current_input_artifact_inventory',report=prior[name]));print(json.dumps(dict(reused=name,evidence=prior[name])),flush=True);continue
  start=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=600);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','bounded regression timeout',124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=start,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat()))
  try:
   value=json.loads(out[out.find('{'):]);path=value['evidence'];reports[name]=path if path.endswith('/report.json') else path+'/report.json'
  except (ValueError,KeyError):errors.append('missing report '+name)
  if code:errors.append(name+' failed; retained first attempt');break
  print(json.dumps(dict(completed=name,evidence=reports.get(name))),flush=True)
 if not errors:
  state=json.loads((ROOT/'execution/STATE.json').read_text())
  # W04 adds profile candidate/certificate/legality files; every existing prerequisite source is unchanged. These are prior native/rendered scopes,
  # individually verified against current input and every retained artifact.
  for wid in ['P02-W04','P04-W04','P06-W04','P06-W06','P07-W01','P07-W02','P07-W03','P07-W04','P07-W06','P09-W01','P09-W02','P09-W03','P04-W02','P11-W01']:
   path=ROOT/state['work_packages'][wid]['evidence_path'];m=json.loads(path.read_text());findings=evidence_errors(ROOT,m,m['inputs_sha256'])
   if findings:errors.extend(wid+': '+e for e in findings)
   reuse[wid]=dict(path=str(path.relative_to(ROOT)),sha256=sha(path),scope=m['scope'],current_inputs_and_artifacts_verified=not findings)
 if inputs!={str(p.relative_to(ROOT)):sha(p) for p in input_files()}:errors.append('inputs changed during regression run, including added/removed files')
 report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,reports=reports,reused_prior_scopes=reuse,scope='Fresh local CI, lifecycle and packaging; unchanged prerequisite/native/rendered proof is reused only after exact current-input/artifact validation. No new rendered journey or historical native pass.',inputs_sha256=inputs,artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.iterdir() if p.is_file()})
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

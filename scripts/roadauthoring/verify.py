#!/usr/bin/env python3
"""Serial affected road-authoring gates with exact-current prerequisite reuse."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,subprocess,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
sys.path.insert(0,str(ROOT/'scripts/savedselection'))
from regress import current

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--matrix',required=True,type=Path);ap.add_argument('--resume',type=Path);ap.add_argument('--resume-verification',type=Path);a=ap.parse_args()
 out=ROOT/'evidence/P10/road-authoring-verification'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 source=Path(__file__);inputs={str(p.relative_to(ROOT)):sha(p) for p in [source,ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/savedselection/regress.py',ROOT/'scripts/implementation/verify_metadata_editor.py']}
 d=dict(status='waiting',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],reports={},errors=[],inputs_sha256=inputs,scope='Current affected road-authoring and area-editor browser matrices with serial scoped native/database/permission/control/CI/lifecycle/packaging and four workflow regressions. Fixed principals/tiny synthetic data; full original/identity/source/India/device/production remains open.',production_ready=False)
 def write():d['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(d,indent=2)+'\n')
 def run(name,argv):
  at=time.monotonic();p=owned_run(argv,cwd=ROOT,timeout=3600,grace=45);(out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);d['commands'].append(dict(name=name,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-at))
  if p.returncode:raise RuntimeError(name+' failed; first failure retained')
  text=p.stdout[p.stdout.rfind('\n{')+1:] if '\n{' in p.stdout else p.stdout
  value=json.loads(text);rel=value['evidence'];path=ROOT/(rel if rel.endswith('/report.json') else rel+'/report.json')
  if not current(path):raise RuntimeError('Noncurrent '+name)
  d['reports'][name]=str(path.relative_to(ROOT));write();print(json.dumps(dict(completed=name,report=d['reports'][name])),flush=True);return json.loads(path.read_text())
 install_cancellation();write()
 try:
  deadline=time.monotonic()+2600
  while True:
   matrix=json.loads(a.matrix.read_text())
   if matrix['status']=='passed':break
   if matrix['status']=='failed' or time.monotonic()>deadline:raise RuntimeError('Road matrix prerequisite did not pass')
   time.sleep(1)
  if not current(a.matrix):raise RuntimeError('Noncurrent road matrix')
  d['reports']['matrix']=str(a.matrix.resolve().relative_to(ROOT));d['status']='running';write()
  previous=json.loads(a.resume_verification.read_text()).get('reports',{}) if a.resume_verification else {}
  for name,base in [('area-root','/'),('area-subpath','/maps-service/')]:
   if name in previous and current(ROOT/previous[name]):
    d['reports'][name]=previous[name];d['commands'].append(dict(name=name,kind='reuse_exact_current_inputs_artifacts_and_children',report=previous[name]));write();print(json.dumps(dict(reused=name,report=previous[name])),flush=True)
   else:run(name,['python3','scripts/implementation/probe_metadata_browser.py','--base',base])
  prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
  prior['roads']=matrix['reports']['root']
  reuse=out/'reuse.json';reuse.write_text(json.dumps(dict(reports=prior),indent=2)+'\n')
  run('regressions',['python3','scripts/savedselection/regress.py','--resume',str(reuse)])
  if any(sha(ROOT/n)!=h for n,h in inputs.items()):raise RuntimeError('Verifier input drift')
 except Exception as e:d['errors'].append(type(e).__name__+': '+str(e))
 d['status']='failed' if d['errors'] else 'passed';d['finished_at_utc']=dt.datetime.now(dt.timezone.utc).isoformat();write();print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors']),indent=2));return bool(d['errors'])
if __name__=='__main__':sys.exit(main())

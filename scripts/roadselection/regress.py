#!/usr/bin/env python3
"""Serial shared workspace gates after road matrix/native regressions settle."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from verify_metadata_editor import current

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__)
 for n in ['after-matrix','native-regressions']:ap.add_argument('--'+n,type=Path,required=True)
 ap.add_argument('--resume',type=Path);a=ap.parse_args()
 out=ROOT/'evidence/P10/road-selection-regressions'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 d=dict(status='waiting',owned_pid=os.getpid(),reports={},commands=[],errors=[],inputs_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},scope='Current affected shared maps/browser gates. Fixed principals, platform faults, retained public calculation replay, source/India/device/product/production limits remain those of each child.',production_ready=False)
 def write():d['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(d,indent=2)+'\n')
 install_cancellation();write()
 prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 try:
  deadline=time.monotonic()+3600
  for name,p in [('road-matrix',a.after_matrix),('native-regressions',a.native_regressions)]:
   while True:
    try:dependency=json.loads(p.read_text())
    except (FileNotFoundError,json.JSONDecodeError):dependency={}
    if dependency.get('status')=='passed':break
    if dependency.get('status')=='failed' or time.monotonic()>deadline:raise RuntimeError(name+' prerequisite did not pass; original attempt retained')
    time.sleep(1)
   if not current(p):raise RuntimeError(name+' exact current proof failed')
   d['reports'][name]=str(p);write()
  # Earlier browser reports retain their full scope; only exact current children
  # may be reused. The fresh native set supplies already passed lifecycle/CI.
  old=ROOT/'evidence/P12/workflow-regressions/20261022T101742.742844Z/report.json'
  reuse=json.loads(old.read_text()).get('reports',{})
  if 'shared-regressions' in prior:reuse.update(json.loads((ROOT/prior['shared-regressions']).read_text()).get('reports',{}))
  native=json.loads(a.native_regressions.read_text())['reports'];reuse.update({k:v for k,v in native.items() if k in ['ci','lifecycle','packaging']})
  if 'areas' in native:reuse['area-native']=native['areas']
  (out/'reuse.json').write_text(json.dumps(dict(reports=reuse),indent=2)+'\n')
  jobs=[('compatibility',['python3','scripts/compatibility/matrix.py']),('workflows',['python3','scripts/workflows/matrix.py']),('shared-regressions',['python3','scripts/workflows/regress.py','--resume',str(out/'reuse.json')])]
  for name in ['saved-native','area-native','map-root','map-subpath','postal-root','postal-subpath','search-directions','editor-root','editor-subpath','saved-root','saved-subpath','metadata-root','metadata-subpath','foundation','lifecycle','packaging']:jobs[-1][1].extend(['--job',name])
  d['status']='running';write()
  for name,argv in jobs:
   if name in prior and current(ROOT/prior[name]):d['reports'][name]=prior[name];d['commands'].append(dict(name=name,kind='reused_exact_current_inputs_and_artifacts'));write();continue
   if name in prior and name!='shared-regressions':argv.extend(['--resume',prior[name]])
   result=owned_run(argv,cwd=ROOT,timeout=10800,grace=45);(out/(name+'.stdout')).write_text(result.stdout);(out/(name+'.stderr')).write_text(result.stderr);d['commands'].append(dict(name=name,argv=argv,exit_code=result.returncode))
   try:rel=json.loads(result.stdout[result.stdout.rfind('\n{')+1:] if '\n{' in result.stdout else result.stdout)['evidence'];d['reports'][name]=rel if rel.endswith('/report.json') else rel+'/report.json'
   except (ValueError,KeyError):raise RuntimeError('Missing child '+name)
   if result.returncode:raise RuntimeError(name+' failed; original attempt retained')
   write();print(json.dumps(dict(completed=name,evidence=d['reports'][name])),flush=True)
 except (OSError,ValueError,RuntimeError) as e:d['errors'].append(str(e))
 d['status']='failed' if d['errors'] else 'passed';write();print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors']),indent=2));return bool(d['errors'])
if __name__=='__main__':sys.exit(main())

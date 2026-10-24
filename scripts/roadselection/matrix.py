#!/usr/bin/env python3
"""Root/subpath road-selection journeys on five pinned browser projects."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run,install_cancellation
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from verify_metadata_editor import current

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--native-bridge',required=True,type=Path);ap.add_argument('--resume',type=Path);a=ap.parse_args()
 prior=json.loads(a.resume.read_text()).get('reports',{}) if a.resume else {}
 out=ROOT/'evidence/P10/road-selection-matrix'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
 d=dict(status='running',owned_pid=os.getpid(),commands=[],reports={},errors=[],inputs_sha256={str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},scope='Current rendered explicit road selection and actual routing-owned fixture persistence/restart, five pinned desktop/emulated-mobile projects and root/subpath. Fixed principals and retained tiny native catalogue; no identity/source/India/device/full-original/production acceptance.',production_ready=False)
 def write():d['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'};(out/'report.json').write_text(json.dumps(d,indent=2)+'\n')
 install_cancellation();write()
 for name,base in [('root','/'),('subpath','/maps-service/')]:
  if name in prior and current(ROOT/prior[name]):d['reports'][name]=prior[name];d['commands'].append(dict(name=name,kind='reused_exact_current_inputs_and_artifacts'));write();continue
  argv=['python3','scripts/implementation/probe_roads.py','--native-bridge',str(a.native_bridge),'--browser','--base',base]
  result=owned_run(argv,cwd=ROOT,timeout=1700,grace=45);(out/(name+'.stdout')).write_text(result.stdout);(out/(name+'.stderr')).write_text(result.stderr);d['commands'].append(dict(name=name,argv=argv,exit_code=result.returncode))
  try:d['reports'][name]=json.loads(result.stdout)['evidence']+'/report.json'
  except (ValueError,KeyError):d['errors'].append('Missing child '+name)
  if result.returncode:d['errors'].append(name+' failed; first failure retained');write();break
  parent=json.loads((ROOT/d['reports'][name]).read_text());child=json.loads((ROOT/parent['browser_report']).read_text())
  if child.get('stats',{}).get('expected')!=40 or any(child['stats'].get(k) for k in ['unexpected','skipped','flaky']) or not parent.get('restart_recovery_passed'):d['errors'].append('Missing full browser/restart gate '+name);write();break
  write();print(json.dumps(dict(completed=name,evidence=d['reports'][name])),flush=True)
 d['status']='failed' if d['errors'] else 'passed';write();print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors']),indent=2));return bool(d['errors'])
if __name__=='__main__':sys.exit(main())

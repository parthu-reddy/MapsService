#!/usr/bin/env python3
"""Interrupt the real owned editor fixture and verify its resources disappear."""
from pathlib import Path
import datetime as dt, hashlib, json, os, signal, subprocess, sys, time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 run=ROOT/'evidence/P08/editor-cancellation'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 native_before=set((ROOT/'evidence/P08/editor-runs').iterdir());browser_before=set((ROOT/'evidence/P08/editor-browser-runs').iterdir());errors=[];native=None;browser=None;child=None
 inputs={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/dev/owned_process.py',ROOT/'scripts/areaeditor/probe.py',ROOT/'scripts/mapexperience/probe.py']}
 def docker(*argv):return subprocess.run(['docker',*argv],cwd=ROOT,text=True,capture_output=True,check=True,timeout=15).stdout.splitlines()
 before=docker('ps','--all','--quiet','--no-trunc')
 try:
  with (run/'fixture.stdout').open('w') as out,(run/'fixture.stderr').open('w') as err:
   child=subprocess.Popen([sys.executable,'scripts/areaeditor/probe.py','--project','chromium-desktop','--grep','repeated studio'],cwd=ROOT,stdout=out,stderr=err,start_new_session=True)
   deadline=time.monotonic()+150
   while time.monotonic()<deadline:
    new_native=set((ROOT/'evidence/P08/editor-runs').iterdir())-native_before;new_browser=set((ROOT/'evidence/P08/editor-browser-runs').iterdir())-browser_before
    if len(new_native)==1:native=new_native.pop()
    if len(new_browser)==1:browser=new_browser.pop()
    if browser and (browser/'browser.stdout').is_file() and 'Running 1 test' in (browser/'browser.stdout').read_text():break
    if child.poll() is not None:raise ValueError('Fixture exited before cancellation barrier')
    time.sleep(.1)
   else:raise ValueError('Cancellation barrier expired')
   child.send_signal(signal.SIGTERM);child.wait(timeout=45)
  if child.returncode==0:raise ValueError('Cancelled fixture falsely passed')
  d=json.loads((native/'report.json').read_text())
  if d['outcome']!='failed' or not any('cancelled by signal' in e for e in d['errors']):raise ValueError('Cancellation outcome missing')
  remaining={}
  for label in ['mapsservice.p08.run='+native.name,'mapsservice.experience.run='+browser.name]:
   for kind,args in [('containers',['ps','--all','--quiet']),('networks',['network','ls','--quiet']),('volumes',['volume','ls','--quiet'])]:remaining[label+'/'+kind]=docker(*args,'--filter','label='+label)
  if any(remaining.values()):raise ValueError('Owned Docker resources remain')
  b=json.loads((browser/'report.json').read_text());pids=[c['owned_pid'] for c in b['commands'] if 'owned_pid' in c];live=[]
  for pid in pids:
   try:os.kill(pid,0);live.append(pid)
   except ProcessLookupError:pass
  if live:raise ValueError('Owned server process remains')
  if not set(before).issubset(docker('ps','--all','--quiet','--no-trunc')):raise ValueError('Pre-existing resource missing')
 except Exception as exc:errors.append(type(exc).__name__+': '+str(exc))
 finally:
  if child and child.poll() is None:
   child.send_signal(signal.SIGTERM)
   try:child.wait(timeout=45)
   except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5);errors.append('Forced parent termination; inspect retained owner labels')
 artifacts={p.name:sha(p) for p in run.iterdir() if p.is_file()}
 for p in [native/'report.json' if native else None,browser/'report.json' if browser else None]:
  if p and p.is_file():artifacts[os.path.relpath(p,run)]=sha(p)
 report=dict(status='failed' if errors else 'passed',errors=errors,inputs_sha256=inputs,artifacts_sha256=artifacts,scope='Real SIGTERM during owned Chromium/editor/PostGIS fixture. Expected failed child is not feature acceptance. All owned labelled containers/networks/volumes and four host servers removed; pre-existing containers preserved. SIGKILL/power failure cannot execute cleanup; retained labels/evidence allow safe recovery.',remaining=locals().get('remaining'),observed_owned_server_pids=locals().get('pids'),native_report=str(native.relative_to(ROOT)) if native else None,browser_report_artifact=str(browser.relative_to(ROOT)) if browser else None)
 (run/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

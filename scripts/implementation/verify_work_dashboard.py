#!/usr/bin/env python3
"""Verify additive work dashboard only; retain each attempt and owned cleanup."""
from pathlib import Path
import datetime as dt, hashlib, json, os, signal, socket, subprocess, sys, time, urllib.request
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from work_dashboard import build, env, GO, now, write
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P03/work-dashboard'/rid;out.mkdir(parents=True)
 inputs=[*list((ROOT/'internal/workdashboard').glob('*.go')),*list((ROOT/'cmd/maps-work-dashboard').glob('*.go')),*list((ROOT/'tools/work-dashboard/web').glob('*')),ROOT/'scripts/implementation/work_dashboard.py',Path(__file__),ROOT/'docs/development/WORK-DASHBOARD.md',ROOT/'tests/e2e/work-dashboard.config.ts',ROOT/'tests/e2e/work-dashboard/dashboard.spec.ts',ROOT/'tests/e2e/playwright.config.ts',ROOT/'tests/e2e/package-lock.json',ROOT/'apps/web/package-lock.json']
 inputs += [ROOT/'docs/implementation-plan/ready-35-review.v1.json', ROOT/'docs/implementation-plan/source-device-status.v1.json', ROOT/'docs/development/PHONE-TESTING.md']
 inputs += [ROOT/u['checklist_path'] for u in json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())['implementation_units']]
 report=dict(status='running',run_id=rid,scope='Read-only local developer dashboard projection and rendered UI. No map engines, source admission, original acceptance or production promotion.',inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},commands=[],errors=[],production_ready=False)
 for source in inputs:
  snapshot=out/'sources'/(str(source.relative_to(ROOT))+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_bytes(source.read_bytes())
 processes=[];logs=[];at=time.monotonic();install_cancellation()
 def call(name,argv,timeout=150,cwd=ROOT,extra=None):
  start=time.monotonic()
  try:p=owned_run([str(v) for v in argv],cwd=cwd,env=dict(env(),**(extra or {})),timeout=timeout,grace=5);stdout,stderr,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired as failure:stdout=failure.stdout or '';stderr=failure.stderr or '';code=124
  if isinstance(stdout,bytes):stdout=stdout.decode(errors='replace')
  if isinstance(stderr,bytes):stderr=stderr.decode(errors='replace')
  (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr)
  report['commands'].append(dict(name=name,argv=[str(v) for v in argv],exit_code=code,elapsed_seconds=round(time.monotonic()-start,3)));write(out/'report.json',report)
  if code:raise RuntimeError(name+'_failed')
 def launch(name,argv):
  log=(out/(name+'.log')).open('w');logs.append(log);p=subprocess.Popen([str(v) for v in argv],cwd=ROOT,env=env(),stdout=log,stderr=log,start_new_session=True);processes.append(p);report.setdefault('owned_pids',[]).append(dict(name=name,pid=p.pid));write(out/'report.json',report);return p
 try:
  call('focused-race',[GO,'test','-race','-count=1','-timeout=60s','-v','./internal/workdashboard','./cmd/maps-work-dashboard'],90)
  call('build',['python3','scripts/implementation/work_dashboard.py','build'],150)
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  origin='http://127.0.0.1:'+str(port)
  server=launch('server',[ROOT/'.tools/work-dashboard/maps-work-dashboard','--root',ROOT,'--port',str(port)])
  for _ in range(100):
   if server.poll() is not None:raise RuntimeError('server_startup_failed')
   try:
    with urllib.request.urlopen(origin+'/healthz',timeout=1) as response:
     if response.status==200:break
   except OSError:time.sleep(.05)
  else:raise RuntimeError('readiness_timeout')
  with urllib.request.urlopen(origin+'/api/snapshot',timeout=10) as response:
   raw=response.read();(out/'snapshot.json').write_bytes(raw);snapshot=json.loads(raw);report['source_inputs_sha256']=snapshot['inputs_sha256'];report['inventory_counts']=snapshot['counts']
  fixture=launch('fixture-job',['python3','scripts/implementation/work_dashboard.py','job','--session-id','dashboard-test-session','--title','Dashboard fixture job','--work','P13-W03','--','python3','-c','import time; time.sleep(180)'])
  call('browser',['node',ROOT/'tests/e2e/node_modules/@playwright/test/cli.js','test','--config',ROOT/'tests/e2e/work-dashboard.config.ts'],200,cwd=ROOT/'tests/e2e',extra={'MAPS_E2E_RUN_DIR':str(out/'browser'),'MAPS_WORK_DASHBOARD_ORIGIN':origin,'PLAYWRIGHT_BROWSERS_PATH':str(ROOT/'.tools/playwright-browsers')})
  call('contracts-check',['make','contracts-check'],120)
  call('repository-guard',['python3','scripts/dev/repository_guard.py'],120)
  report['status']='passed'
 except Exception as failure:report['status']='failed';report['errors'].append(str(failure) if isinstance(failure,RuntimeError) else type(failure).__name__)
 finally:
  for p in reversed(processes):
   try:os.killpg(p.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   except PermissionError:report['errors'].append('cleanup_permission_denied');report['status']='failed'
   try:p.wait(timeout=8)
   except subprocess.TimeoutExpired:
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    except PermissionError:report['errors'].append('cleanup_permission_denied');report['status']='failed'
    p.wait(timeout=3)
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   except PermissionError:report['errors'].append('cleanup_permission_denied');report['status']='failed'
  for log in logs:log.close()
  if any(sha(ROOT/name)!=digest for name,digest in report['inputs_sha256'].items()):report['status']='failed';report['errors'].append('source_drift')
  report['elapsed_seconds']=round(time.monotonic()-at,3);report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'};write(out/'report.json',report)
 print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors'],elapsed_seconds=report['elapsed_seconds']),indent=2));return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

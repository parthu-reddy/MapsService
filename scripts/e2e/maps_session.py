#!/usr/bin/env python3
"""Rendered Maps OTP/logout UI with controlled HTTP responses; no authority/DB acceptance claim."""
import argparse,datetime,json,os,signal,socket,subprocess,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--base',choices=['/','/maps-service/'],default='/');parser.add_argument('--project',action='append');args=parser.parse_args()
 run=ROOT/'evidence/integration/java-identity/browser'/datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run.mkdir(parents=True)
 children=[];commands=[];status='failed'
 with tempfile.TemporaryDirectory(prefix='maps-browser-') as private:
  private=Path(private);pkg=ROOT/'tests/e2e'
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  env=dict(os.environ,MAPS_E2E_RUN_DIR=str(run),MAPS_SESSION_ORIGIN=f'https://127.0.0.1:{port}',MAPS_SESSION_BASE=args.base,PLAYWRIGHT_BROWSERS_PATH=os.environ.get('PLAYWRIGHT_BROWSERS_PATH',str(ROOT/'.tools/playwright-browsers')))
  def call(name,argv,cwd=ROOT,extra=None):
   result=subprocess.run(list(map(str,argv)),cwd=cwd,env=dict(env,**(extra or {})),capture_output=True,text=True,timeout=250)
   (run/(name+'.log')).write_text(result.stdout+result.stderr);commands.append(dict(name=name,exit_code=result.returncode))
   if result.returncode:raise RuntimeError(name+' failed; evidence retained')
  try:
   call('web-build',['npm','exec','--','vite','build','--config',pkg/'session-vite.config.ts','--outDir',private/'web'],ROOT/'apps/web',{'MAPS_PUBLIC_BASE':args.base,'VITE_MAPS_AUTH_MODE':'java'})
   call('certificate',['openssl','req','-x509','-newkey','rsa:2048','-nodes','-keyout',private/'tls.key','-out',private/'tls.pem','-days','1','-subj','/CN=127.0.0.1','-addext','subjectAltName=IP:127.0.0.1'])
   log=(run/'proxy.log').open('w');proxy=subprocess.Popen(['node',str(pkg/'serve-session.mjs'),str(private/'web'),str(private/'ready'),'https://127.0.0.1:1',args.base,str(port),str(private/'tls.pem'),str(private/'tls.key')],stdout=log,stderr=log,start_new_session=True);children.append((proxy,log))
   deadline=time.monotonic()+8
   while not (private/'ready').exists():
    if proxy.poll() is not None or time.monotonic()>deadline:raise RuntimeError('owned proxy readiness failed')
    time.sleep(.05)
   argv=['node',pkg/'node_modules/@playwright/test/cli.js','test','--config','maps-session.config.ts']
   for project in args.project or []:argv+=['--project',project]
   call('browser',argv,pkg);status='passed'
  finally:
   for child,log in children:
    if child.poll() is None:
     os.killpg(child.pid,signal.SIGTERM)
     try:child.wait(timeout=5)
     except subprocess.TimeoutExpired:os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5)
    log.close()
   (run/'report.json').write_text(json.dumps(dict(status=status,base=args.base,commands=commands,scope=__doc__,production_ready=False),indent=2)+'\n')
 print(run/'report.json')
if __name__=='__main__':main()

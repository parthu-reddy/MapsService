#!/usr/bin/env python3
"""Current P12-W01 proof/state integrity and default private-route isolation."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,signal,socket,subprocess,sys,time,urllib.request,urllib.error
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'scripts/dev'))
from phase0_contracts import evidence_errors
from owned_process import run as owned_run,install_cancellation

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--baseline',type=Path,required=True);a=ap.parse_args();baseline=a.baseline.resolve()
 rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');run=ROOT/'evidence/P12/workflow-final-checks'/rid;run.mkdir(parents=True);runtime=ROOT/'.tools/P12/workflow-final'/rid;runtime.mkdir(parents=True)
 go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go');env={k:v for k,v in os.environ.items() if not k.startswith('MAPS_')};env.update(GOTOOLCHAIN='local',GOTELEMETRY='off',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly')
 commands=[];errors=[];observations=[];install_cancellation()
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());state['workflow_final_evidence']=cp['workflow_final_evidence']=str((run/'report.json').relative_to(ROOT));write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp);write(run/'report.json',dict(status='in_progress'))
 files=[Path(__file__),ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'PROGRESS.md',ROOT/'README.md',ROOT/'phased-plan/README.md',ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md',*list((ROOT/'phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys').glob('*.md'))]
 before={str(p.relative_to(ROOT)):sha(p) for p in files}
 def call(name,argv,timeout=600):
  at=dt.datetime.now(dt.timezone.utc).isoformat()
  try:p=owned_run(argv,cwd=ROOT,env=env,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:out,err,code='','bounded final-check timeout',124
  (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err);commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at));print(json.dumps(dict(check=name,exit_code=code)),flush=True)
  if code:errors.append(name+' failed')
  return out,code
 for service in ['edge','spatial','routing']:
  binary=runtime/service;_,code=call('build-'+service,[go,'build','-trimpath','-buildvcs=false','-o',str(binary),'./cmd/maps-'+service],90)
  if code:continue
  with socket.socket() as reserved:reserved.bind(('127.0.0.1',0));port=reserved.getsockname()[1]
  base='http://127.0.0.1:'+str(port)
  with (run/(service+'.stdout')).open('w') as stdout,(run/(service+'.stderr')).open('w') as stderr:
   process=subprocess.Popen([str(binary)],cwd=ROOT,env=dict(env,MAPS_LISTEN_ADDR='127.0.0.1:'+str(port)),stdout=stdout,stderr=stderr,start_new_session=True)
   try:
    for _ in range(60):
     try:
      with urllib.request.urlopen(base+'/healthz',timeout=1) as r:
       if r.status==200:break
     except OSError:time.sleep(.1)
    else:raise RuntimeError('health unavailable '+service)
    for suffix in ['', '/00000000-0000-4000-8000-000000000101']:
     for method in ['GET','POST','PATCH','DELETE']:
      path='/api/v1/saved-routes'+suffix;req=urllib.request.Request(base+path,data=b'{}' if method!='GET' else None,method=method,headers={'X-User-Role':'publisher','X-User-Subject':'ignored-fixture-header','Content-Type':'application/json'})
      try:r=urllib.request.urlopen(req,timeout=3)
      except urllib.error.HTTPError as e:r=e
      with r:body=json.loads(r.read(4096));status=r.status
      observations.append(dict(service=service,path=path,method=method,status=status,body=body))
      if status!=404 or body.get('error',{}).get('code')!='NOT_FOUND':errors.append('Default saved route exposed '+service+' '+path)
   finally:
    try:os.killpg(process.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:process.wait(timeout=12)
    except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait();errors.append('forced process cleanup')
 write(run/'http-observations.json',observations)
 if len(observations)!=24:errors.append('Incomplete default route inventory')
 for name,argv in [('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('fixtures',['python3','scripts/workflows/fixtures.py']),('models',['node','--test','tests/map/model.test.mjs','tests/map/workflows.test.mjs']),('syntax',['python3','-m','py_compile',*[str(p.relative_to(ROOT)) for p in (ROOT/'scripts/workflows').glob('*.py')]]),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]:call(name,argv)
 old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());b=json.loads((baseline/'receipt.json').read_text())
 preserved=dict(original_sources=all(sha(ROOT/n)==b['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),scenario_statuses=all(state['scenarios'][n]['status']==v['status'] for n,v in old['scenarios'].items()),active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'],no_early_lessons=not(ROOT/'phased-plan/06_IntegrationAndAcceptance/OG24_IntegratedUserJourneys/mistakes_and_improvements.md').exists(),next_work_not_started=state['work_packages'].get('P12-W03',{}).get('status','planned')==old['work_packages'].get('P12-W03',{}).get('status','planned'))
 if not all(preserved.values()):errors.append('Preservation failed')
 if state['work_packages']['P12-W01']['status']!='in_progress' or state['work_packages']['P12-W01']['maps_implementation']['status']!='verified' or cp['current_task_id']!='P12-W01':errors.append('Maps-only state mismatch')
 for wid in ['P12-W01','P10-W07','P10-W06','P10-W05','P10-W04','P10-W03','P10-W02','P10-W01','P08-W06','P08-W05','P08-W04','P08-W03','P11-W05','P09-W05','P07-W04']:
  row=state['work_packages'][wid];m=json.loads((ROOT/row['evidence_path']).read_text());issues=evidence_errors(ROOT,m,m['inputs_sha256']);errors.extend(wid+': '+x for x in issues)
 if any(sha(ROOT/n)!=h for n,h in before.items()):errors.append('Final-check input drift')
 report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,inputs_sha256=before,preserved=preserved,scope='Current proof/state/default-route isolation and planning integrity only; scoped runtime/native/rendered acceptance is retained in P12-W01. No identity/source/device/production acceptance.',artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and p.name!='report.json'},production_ready=False)
 write(run/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

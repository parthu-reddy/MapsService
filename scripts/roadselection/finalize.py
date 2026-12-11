#!/usr/bin/env python3
"""Final road-selector proof, default product isolation and planning integrity."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,socket,subprocess,sys,time,urllib.request,urllib.error
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import evidence_errors
CACHE={}
def sha(p):
 p=p.resolve();s=p.stat();k=(str(p),s.st_size,s.st_mtime_ns)
 if k not in CACHE:CACHE[k]=hashlib.sha256(p.read_bytes()).hexdigest()
 return CACHE[k]
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',type=Path,required=True);a=ap.parse_args();base=a.baseline.resolve()
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P10/road-selection-final-checks'/stamp;out.mkdir(parents=True);runtime=ROOT/'.tools/P10/road-selection-final'/stamp;runtime.mkdir(parents=True)
 d=dict(status='running',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],http=[],scope='Current road-selector engineering/proof/default product isolation and planning integrity; no full original, source/India, identity/device/operator or production admission.',production_ready=False);write(out/'report.json',d)
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());state['road_selection_final_evidence']=cp['road_selection_final_evidence']=str((out/'report.json').relative_to(ROOT));write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp)
 files=[ROOT/n for n in ['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json','AGENTS.md','PROGRESS.md','phased-plan/README.md','docs/development/COMMON-PITFALLS.md','docs/development/ROAD-SELECTION.md','docs/development/ROAD-BINDINGS.md']]
 files+=list((ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding').glob('*.md'))+list((ROOT/'scripts/roadselection').glob('*.py'))
 d['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in files}
 env=dict({k:v for k,v in os.environ.items() if not k.startswith('MAPS_')},GOTOOLCHAIN='local',GOTELEMETRY='off',GOMAXPROCS='2',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOFLAGS='-mod=readonly')
 def call(name,argv,timeout=600):
  try:p=subprocess.run(argv,cwd=ROOT,env=env,capture_output=True,text=True,timeout=timeout);stdout,stderr,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:stdout,stderr,code='','bounded final validation timeout',124
  (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr);d['commands'].append(dict(name=name,argv=argv,exit_code=code));print(json.dumps(dict(check=name,exit_code=code)),flush=True)
  if code:d['errors'].append(name+' failed; retained evidence')
  return code
 go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
 for binary in ['maps-routing','maps-edge']:
  code=call('build-'+binary,[go,'build','-trimpath','-buildvcs=false','-o',str(runtime/binary),'./cmd/'+binary],120)
  if code:continue
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  with (out/(binary+'.log')).open('w') as log:
   child=subprocess.Popen([str(runtime/binary)],cwd=ROOT,env={**env,'MAPS_LISTEN_ADDR':f'127.0.0.1:{port}'},stdout=log,stderr=log)
   try:
    ready=False
    for _ in range(100):
     try:
      with urllib.request.urlopen(f'http://127.0.0.1:{port}/healthz',timeout=.3) as response:ready=response.status==200
      if ready:break
     except OSError:time.sleep(.05)
    if not ready:raise ValueError(binary+' startup failed')
    for method,path,body in [('GET','catalog',None),('POST','sections',b'{}')]:
     req=urllib.request.Request(f'http://127.0.0.1:{port}/api/v1/roads/'+path,body,{'Content-Type':'application/json'},method=method)
     try:
      with urllib.request.urlopen(req,timeout=2) as response:status=response.status;raw=response.read()
     except urllib.error.HTTPError as response:status=response.code;raw=response.read()
     d['http'].append(dict(binary=binary,method=method,path='/api/v1/roads/'+path,status=status,body=json.loads(raw)))
     if status!=404:raise ValueError('Default road route unexpectedly mounted')
   except (OSError,ValueError) as e:d['errors'].append(str(e))
   finally:
    child.terminate()
    try:child.wait(timeout=5)
    except subprocess.TimeoutExpired:child.kill();child.wait()
 d['binary_sha256']={str(p.relative_to(ROOT)):sha(p) for p in runtime.iterdir() if p.is_file()}
 jobs=[('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('syntax',['python3','-m','py_compile',*[str(p.relative_to(ROOT)) for p in (ROOT/'scripts/roadselection').glob('*.py')],'scripts/implementation/probe_roads.py','scripts/mapexperience/probe.py']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]
 for name,argv in jobs:call(name,argv)
 baseline=json.loads((base/'report.json').read_text());old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
 d['preserved']=dict(original_sources=all(sha(ROOT/n)==baseline['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),scenario_outcomes=all(state['scenarios'][k]['status']==v['status'] for k,v in old['scenarios'].items()),active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'],uploads_and_supplement=all(sha(ROOT/n)==h for n,h in baseline['preserved_uploads_supplement'].items()),whole_unit_lessons_not_premature=not(ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG20_RoadSectionIdentityAndBinding/mistakes_and_improvements.md').exists())
 if not all(d['preserved'].values()):d['errors'].append('Preservation mismatch')
 count=0
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not row.get('evidence_path') or not(row.get('status') in ['passed','locally_verified','implementation_complete','staging_accepted'] or row.get('maps_implementation',{}).get('status')=='verified'):continue
   m=json.loads((ROOT/row['evidence_path']).read_text());d['errors'].extend(wid+': '+e for e in evidence_errors(ROOT,m,m['inputs_sha256']));count+=1
 d['canonical_proofs_verified']=count
 if cp['current_task_id']!='P10-W02' or state['work_packages']['P10-W02']['status']!='in_progress':d['errors'].append('Wrong checkpoint/full-package scope')
 if any(sha(ROOT/n)!=h for n,h in d['inputs_sha256'].items()):d['errors'].append('Final input drift')
 d.update(status='failed' if d['errors'] else 'passed',finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'});write(out/'report.json',d);print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors']),indent=2));return bool(d['errors'])
if __name__=='__main__':sys.exit(main())

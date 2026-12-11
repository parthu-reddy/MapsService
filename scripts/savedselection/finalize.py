#!/usr/bin/env python3
"""Final native-save proof, default product isolation and plan/preservation gates."""
from pathlib import Path
import argparse,datetime as dt,json,os,socket,subprocess,sys,time,urllib.request,urllib.error
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from review_maps_core import Files,audit_manifest,supported
FILES=Files(ROOT)
def sha(p):return FILES.sha(str(p.resolve().relative_to(ROOT)))
def write(p,d):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(d,indent=2)+'\n')
def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',required=True,type=Path);a=ap.parse_args();base=a.baseline.resolve()
 stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P10/saved-selection-final-checks'/stamp;out.mkdir(parents=True);runtime=ROOT/'.tools/P10/saved-selection-final'/stamp;runtime.mkdir(parents=True)
 state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());state['saved_selection_final_evidence']=cp['saved_selection_final_evidence']=str((out/'report.json').relative_to(ROOT));write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp)
 paths=[ROOT/n for n in ['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json','PROGRESS.md','phased-plan/README.md','AGENTS.md','docs/development/COMMON-PITFALLS.md','docs/development/SAVED-ROUTES.md','docs/development/SAVED-SELECTION.md']]
 paths+=list((ROOT/'scripts/savedselection').glob('*.py'))+list((ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations').glob('*.md'))
 d=dict(status='running',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},scope='Current scoped saved-selection proof integrity, actual default edge/spatial/routing HTTP refusal, plan/contracts/execution and preservation checks. No full original/authenticated/source/India/device/production acceptance.',production_ready=False);write(out/'report.json',d)
 go=str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go');env={k:v for k,v in os.environ.items() if not k.startswith('MAPS_')};env.update(GOTOOLCHAIN='local',GOTELEMETRY='off',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'),GOFLAGS='-mod=readonly');observations=[]
 def call(name,argv,timeout=600):
  at=time.monotonic()
  try:p=subprocess.run(argv,cwd=ROOT,env=env,text=True,capture_output=True,timeout=timeout);stdout,stderr,code=p.stdout,p.stderr,p.returncode
  except subprocess.TimeoutExpired:stdout,stderr,code='','bounded validation timeout',124
  (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr);d['commands'].append(dict(name=name,argv=argv,exit_code=code,elapsed_seconds=time.monotonic()-at))
  if code:d['errors'].append(name+' failed; retained evidence')
  print(json.dumps(dict(check=name,exit_code=code)),flush=True);return stdout,code
 for service in ['edge','spatial','routing']:
  binary=runtime/service;_,code=call('build-'+service,[go,'build','-trimpath','-buildvcs=false','-o',str(binary),'./cmd/maps-'+service],timeout=90)
  if code:continue
  d.setdefault('binary_sha256',{})[str(binary.relative_to(ROOT))]=sha(binary)
  with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
  baseurl='http://127.0.0.1:'+str(port)
  with (out/(service+'.stdout')).open('w') as stdout,(out/(service+'.stderr')).open('w') as stderr:
   process=subprocess.Popen([str(binary)],cwd=ROOT,env={**env,'MAPS_LISTEN_ADDR':'127.0.0.1:'+str(port)},stdout=stdout,stderr=stderr)
   try:
    for i in range(60):
     try:
      with urllib.request.urlopen(baseurl+'/healthz',timeout=1) as response:
       if response.status==200:break
     except OSError:time.sleep(.1)
    else:raise ValueError('default service health unavailable '+service)
    identifier='00000000-0000-4000-8000-000000000101'
    for path in ['/saved-routes','/saved-routes/'+identifier,'/saved-routes/'+identifier+'/name','/saved-routes/'+identifier+'/revisions','/saved-routes/'+identifier+'/path-revisions/1','/saved-routes/'+identifier+'/annotations','/saved-routes/'+identifier+'/annotations/'+identifier]:
     for method in ['GET','POST','PATCH','DELETE']:
      req=urllib.request.Request(baseurl+'/api/v1'+path,data=b'{}' if method!='GET' else None,method=method,headers={'Content-Type':'application/json','X-User-Role':'operator','X-User-Subject':'ignored-fixture-header'})
      try:response=urllib.request.urlopen(req,timeout=3)
      except urllib.error.HTTPError as exc:response=exc
      with response:body=json.loads(response.read(4096));status=response.status
      observations.append(dict(service=service,path='/api/v1'+path,method=method,status=status,body=body))
      if status!=404 or body.get('error',{}).get('code')!='NOT_FOUND':d['errors'].append('default saved-route exposure '+service+' '+method+' '+path)
   finally:
    process.terminate()
    try:process.wait(timeout=5)
    except subprocess.TimeoutExpired:process.kill();process.wait()
 (out/'default-http-refusals.json').write_text(json.dumps(observations,indent=2)+'\n');d['default_saved_route_http_refusals']=len(observations)
 for name,argv in [('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('syntax',['python3','-m','py_compile',*[str(p.relative_to(ROOT)) for p in (ROOT/'scripts/savedselection').glob('*.py')],'scripts/directions/probe.py','scripts/directions/browser.py','scripts/implementation/probe_saved_routes.py']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]:call(name,argv)
 original=json.loads((base/'report.json').read_text());old=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
 d['preserved']=dict(original_sources=all(sha(ROOT/n)==original['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),scenario_outcomes=all(state['scenarios'][k]['status']==v['status'] for k,v in old['scenarios'].items()),active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'],uploads_supplement=all(sha(ROOT/n)==h for n,h in original['preserved_uploads_supplement'].items()),whole_unit_lessons_not_premature=not(ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations/mistakes_and_improvements.md').exists())
 if not all(d['preserved'].values()):d['errors'].append('preservation mismatch')
 count=0
 for group in ['work_packages','scenarios']:
  for wid,row in state[group].items():
   if not supported(row) or not row.get('evidence_path'):continue
   m=json.loads((ROOT/row['evidence_path']).read_text());d['errors'].extend(wid+': '+e for e in audit_manifest(FILES,m));count+=1
 d['canonical_proofs_verified']=count
 if cp['current_task_id']!='P10-W04' or state['work_packages']['P10-W04']['status']!='in_progress':d['errors'].append('wrong checkpoint/package status')
 for kind,argv in [('containers',['docker','ps','--all','--filter','name=maps-savedroutes-','--format','{{.Names}}']),('volumes',['docker','volume','ls','--filter','name=maps-savedroutes-','--format','{{.Name}}']),('networks',['docker','network','ls','--filter','name=maps-savedroutes-','--format','{{.Name}}'])]:
  stdout,code=call('owned-'+kind,argv,timeout=30)
  if code or stdout.strip():d['errors'].append('owned saved fixture remains '+kind)
 if any(sha(ROOT/n)!=h for n,h in d['inputs_sha256'].items()):d['errors'].append('final input drift')
 if not d['errors']:
  owner=ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG21_SavedRoutesAndAnnotations'
  checklist=owner/'checklist.md';text=checklist.read_text();text=text.replace('- [ ] Finish resumed current lifecycle-owned CI/packaging, canonical scoped recording and final plan/contracts/execution/default-product refusal checks.','- [x] Finish resumed current lifecycle-owned CI/packaging, canonical scoped recording and final plan/contracts/execution/default-product refusal checks.');checklist.write_text(text)
  validation=owner/'validation.md';text=validation.read_text().replace('Final resumed CI/packaging, canonical\nrecording and bookkeeping guards are pending.','Current resumed CI/packaging, canonical\nrecording and final bookkeeping/default-product guards pass.');validation.write_text(text)
  implementation=owner/'implementation.md';implementation.write_text(implementation.read_text()+'\nFinal scoped checks pass: '+str((out/'report.json').relative_to(ROOT))+' records 84 actual default-service saved-route refusals, plan/contracts/execution, canonical proof and source/scenario/upload/resource preservation. Supporting live create/name/save/reload is verified; full OG21/original/product/source/device/production gates remain open.\n')
  progress=ROOT/'PROGRESS.md';text=progress.read_text().replace('Canonical recording and final bookkeeping/default-product checks are finishing.','The [canonical proof](evidence/P10/P10-W04/manifest.json) and [final scoped checks]('+str((out/'report.json').relative_to(ROOT))+') pass.');progress.write_text(text)
  index=ROOT/'phased-plan/README.md';text=index.read_text().replace('retain scope, first failures, exact reuse and pending final proof bookkeeping.','retain scope, first failures, exact reuse, the current canonical proof and final guards.');index.write_text(text)
  text=checklist.read_text().replace('Scoped canonical recording and final bookkeeping are being completed; full original scenarios remain open.','Scoped canonical recording and final bookkeeping pass; full original scenarios remain open.');checklist.write_text(text)
  d['final_document_updates']=[str(p.relative_to(ROOT)) for p in [checklist,validation,implementation,progress,index]]
  call('final-document-plan',['python3','phased-plan/tools/validate_plan.py','--write-report'])
  # Only the completed checkboxes/status and final receipt pointer change here.
  # App/runtime proofs and canonical scenario procedures remain unchanged.
  d['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
 d.update(status='failed' if d['errors'] else 'passed',finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'});write(out/'report.json',d);print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors']),indent=2));return bool(d['errors'])
if __name__=='__main__':raise SystemExit(main())

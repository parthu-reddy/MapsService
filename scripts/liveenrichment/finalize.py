#!/usr/bin/env python3
"""Final scoped proof, product-mount refusal, plan and preservation checks."""
from pathlib import Path
import argparse, datetime as dt, hashlib, json, os, socket, subprocess, sys, time
import urllib.error, urllib.request

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from review_maps_core import Files, audit_manifest, supported

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',required=True,type=Path);ap.add_argument('--reuse-checks',type=Path);a=ap.parse_args()
    out=ROOT/'evidence/P10/live-enrichment-final-checks'/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
    runtime=ROOT/'.tools/P10/live-enrichment-final'/out.name;runtime.mkdir(parents=True)
    state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    state['live_enrichment_final_evidence']=cp['live_enrichment_final_evidence']=str((out/'report.json').relative_to(ROOT))
    for n,v in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp)]: (ROOT/n).write_text(json.dumps(v,indent=2)+'\n')
    paths=[Path(__file__),ROOT/'scripts/liveenrichment/record.py',ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',ROOT/'docs/development/METADATA-ENRICHMENT.md',ROOT/'docs/development/COMMON-PITFALLS.md',*list((ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections').glob('*.md')),*[p for f in ['internal','cmd','apps/web/src'] for p in (ROOT/f).rglob('*') if p.is_file() and p.suffix in {'.go','.sql','.tsx','.ts','.css'}]]
    d=dict(status='running',started_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),commands=[],errors=[],inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},scope='Scoped explicit map-section and calculated/persisted native-path public-road metadata with separate current private-note inspection final proof, actual default mount refusals and documentation/source/resource preservation. No full original/authenticated/source/India/device/operator/production acceptance.',production_ready=False)
    env={k:v for k,v in os.environ.items() if not k.startswith('MAPS_')};env.update(GOTOOLCHAIN='local',GOTELEMETRY='off',GOFLAGS='-mod=readonly',GOPATH=str(ROOT/'.tools/go-path'),GOCACHE=str(ROOT/'.tools/go-cache'))
    go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go')
    def call(name,argv,timeout=300):
        at=time.monotonic()
        try: p=subprocess.run(argv,cwd=ROOT,env=env,text=True,capture_output=True,timeout=timeout);stdout,stderr,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired: stdout,stderr,code='','bounded final-check timeout',124
        (out/(name+'.stdout')).write_text(stdout);(out/(name+'.stderr')).write_text(stderr)
        d['commands'].append(dict(name=name,argv=argv,exit_code=code,elapsed_seconds=time.monotonic()-at))
        if code: d['errors'].append(name+' failed; retained evidence')
        print(json.dumps(dict(check=name,exit_code=code)),flush=True);return stdout,code
    observations=[]; prior=None
    if a.reuse_checks:
        prior=json.loads(a.reuse_checks.read_text())
        if prior['errors']!=['P10-W05: Digest mismatch: docs/development/COMMON-PITFALLS.md'] or any(c['exit_code'] for c in prior['commands']) or not all(prior['preserved'].values()):raise ValueError('Prior runtime gates not reusable')
        changed=[]
        for n,h in prior['inputs_sha256'].items():
            if sha(ROOT/n)!=h:
                if n.startswith(('internal/','cmd/','apps/web/src/')):raise ValueError('Runtime source changed '+n)
                if n not in {'scripts/liveenrichment/finalize.py','execution/STATE.json','execution/CHECKPOINT.json','docs/development/COMMON-PITFALLS.md','phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/implementation.md'}:raise ValueError('Unreviewed final input change '+n)
                changed.append(n)
        for n,h in prior['artifacts_sha256'].items():
            if sha(a.reuse_checks.parent/n)!=h:raise ValueError('Prior gate artifact drift '+n)
        for n,h in prior['binary_sha256'].items():
            if sha(ROOT/n)!=h:raise ValueError('Prior default binary drift '+n)
        observations=json.loads((a.reuse_checks.parent/'default-http-refusals.json').read_text())
        if len(observations)!=48 or any(x['status']!=404 for x in observations):raise ValueError('Incomplete default mount gate')
        d['reused_runtime_checks']=dict(report=str(a.reuse_checks),sha256=sha(a.reuse_checks),changed_documentation_only=changed,scope='Reuse only individually passing unchanged default-binary/HTTP and doctor gates. The failed parent remains failed; current canonical hashes and changed metadata gates rerun.')
        d['binary_sha256']=prior['binary_sha256']
    for service in ([] if prior else ['edge','spatial','routing']):
        binary=runtime/service
        _,code=call('build-'+service,[go,'build','-trimpath','-buildvcs=false','-o',str(binary),'./cmd/maps-'+service],90)
        if code:continue
        d.setdefault('binary_sha256',{})[str(binary.relative_to(ROOT))]=sha(binary)
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
        base='http://127.0.0.1:'+str(port)
        with (out/(service+'.stdout')).open('w') as stdout,(out/(service+'.stderr')).open('w') as stderr:
            process=subprocess.Popen([str(binary)],cwd=ROOT,env={**env,'MAPS_LISTEN_ADDR':'127.0.0.1:'+str(port)},stdout=stdout,stderr=stderr)
            try:
                for _ in range(60):
                    try:
                        with urllib.request.urlopen(base+'/healthz',timeout=1) as response:
                            if response.status==200:break
                    except OSError:time.sleep(.1)
                else:raise RuntimeError('service health unavailable '+service)
                for target in ['routes/'+('a'*64)+'/0','saved-routes/00000000-0000-4000-8000-000000000101/1','saved-route-roads/00000000-0000-4000-8000-000000000101/1','areas/00000000-0000-4000-8000-000000000101/1','road-sections/00000000-0000-4000-8000-000000000101/1']:
                    for method in ['GET','POST','PATCH','DELETE']:
                        path='/api/v1/inspection/'+target
                        request=urllib.request.Request(base+path,method=method,data=None if method=='GET' else b'{}',headers={'Content-Type':'application/json','X-User-Role':'publisher'})
                        try:response=urllib.request.urlopen(request,timeout=3)
                        except urllib.error.HTTPError as exc:response=exc
                        with response:body=json.loads(response.read(4096));status=response.status
                        observations.append(dict(service=service,path=path,method=method,status=status,body=body))
                        if status!=404 or body.get('error',{}).get('code')!='NOT_FOUND':d['errors'].append('default inspection exposed '+service+' '+path)
            finally:
                process.terminate()
                try:process.wait(timeout=5)
                except subprocess.TimeoutExpired:process.kill();process.wait()
    (out/'default-http-refusals.json').write_text(json.dumps(observations,indent=2)+'\n');d['default_inspection_refusals']=len(observations)
    for name,argv in [('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('syntax',['python3','-m','py_compile',*[str(p.relative_to(ROOT)) for p in (ROOT/'scripts/liveenrichment').glob('*.py')],'scripts/directions/probe.py','scripts/directions/browser.py']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]:
        if name=='doctor' and prior:continue
        call(name,argv)
    baseline=json.loads((a.baseline/'preservation.json').read_text())
    d['preserved']=dict(original_sources=all(sha(ROOT/n)==h for n,h in baseline['inputs_sha256'].items()),scenario_outcomes={k:v['status'] for k,v in state['scenarios'].items()}==baseline['scenario_statuses'],active_release=cp['active_release']==baseline['active_release'],active_resources=cp['active_resources']==baseline['active_resources'],uploads=all(sha(ROOT/n)==h for n,h in baseline['uploads_sha256'].items()),whole_unit_lessons_not_premature=not(ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/mistakes_and_improvements.md').exists())
    if not all(d['preserved'].values()):d['errors'].append('preservation mismatch')
    files=Files(ROOT);count=0
    for group in ['work_packages','scenarios']:
        for wid,row in state[group].items():
            if not supported(row) or not row.get('evidence_path'):continue
            manifest=json.loads((ROOT/row['evidence_path']).read_text());d['errors'].extend(wid+': '+e for e in audit_manifest(files,manifest));count+=1
    d['canonical_proofs_verified']=count
    if cp['current_task_id']!='P10-W05' or state['work_packages']['P10-W05']['status']!='in_progress':d['errors'].append('wrong checkpoint')
    if any(sha(ROOT/n)!=h for n,h in d['inputs_sha256'].items()):d['errors'].append('final input drift')
    if not d['errors']:
        owner=ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections'
        edits={owner/'checklist.md':('- [ ] Complete final integrity/product-mount checks.','- [x] Complete final integrity/product-mount checks.'),owner/'validation.md':('Final scoped recording is in progress.','Canonical scoped recording and final integrity/product-mount checks pass.'),owner/'implementation.md':('plan/contracts/default-product refusal checks are finishing.','plan/contracts/default-product refusal checks pass. Final proof: '+str((out/'report.json').relative_to(ROOT))+'.'),ROOT/'PROGRESS.md':('Final bookkeeping/default-product checks are finishing.','[Final scoped checks]('+str((out/'report.json').relative_to(ROOT))+') pass.')}
        d['document_completion_updates']={}
        for path,(old,new) in edits.items():
            text=path.read_text()
            if old not in text:raise ValueError('Missing completion marker '+str(path))
            snapshot=out/'prior-documents'/(str(path.relative_to(ROOT))+'.snapshot');snapshot.parent.mkdir(parents=True,exist_ok=True);snapshot.write_text(text)
            path.write_text(text.replace(old,new,1));d['document_completion_updates'][str(path.relative_to(ROOT))]=dict(before=sha(snapshot),after=sha(path),prior_snapshot=str(snapshot.relative_to(out)))
        for name,argv in [('completion-coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('completion-plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('completion-execution',['python3','tools/validate_execution.py','--write-report'])]:call(name,argv)
        d['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    d.update(status='failed' if d['errors'] else 'passed',finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),artifacts_sha256={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'})
    (out/'report.json').write_text(json.dumps(d,indent=2)+'\n');print(json.dumps(dict(status=d['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=d['errors']),indent=2));return bool(d['errors'])

if __name__=='__main__':raise SystemExit(main())

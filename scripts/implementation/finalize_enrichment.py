#!/usr/bin/env python3
"""Check enrichment proof integrity, default HTTP isolation and preserved state."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
sys.path.insert(0,str(ROOT/'tools'))
from owned_process import run as owned_run,install_cancellation
from phase0_contracts import evidence_errors

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline',required=True,type=Path)
    a=ap.parse_args();baseline=a.baseline.resolve()
    rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P10/enrichment-final-checks'/rid;run.mkdir(parents=True)
    runtime=ROOT/'.tools/P10/enrichment-final'/rid;runtime.mkdir(parents=True)
    commands,errors,observations=[],[],[]
    go=str(ROOT/'.tools/go/go1.27.3-darwin-arm64/go/bin/go')
    env={k:v for k,v in os.environ.items() if not k.startswith('MAPS_')}
    env.update(GOTOOLCHAIN='local',GOTELEMETRY='off',GOCACHE=str(ROOT/'.tools/go-cache'),GOPATH=str(ROOT/'.tools/go-path'),GOFLAGS='-mod=readonly')
    install_cancellation()
    def call(name,argv,timeout=180):
        at=dt.datetime.now(dt.timezone.utc).isoformat()
        try:
            p=owned_run(argv,cwd=ROOT,env=env,timeout=timeout);out,err,code=p.stdout,p.stderr,p.returncode
        except subprocess.TimeoutExpired as e:
            out=e.stdout or '';err='bounded final-check timeout';code=124
        (run/(name+'.stdout')).write_text(out);(run/(name+'.stderr')).write_text(err)
        commands.append(dict(name=name,argv=argv,exit_code=code,started_at_utc=at))
        if code:errors.append(name+' failed; output retained')
        return out,code
    state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    state['metadata_enrichment_final_evidence']=cp['metadata_enrichment_final_evidence']=str((run/'report.json').relative_to(ROOT))
    write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp)
    inputs=[Path(__file__),ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'docs/development/METADATA-ENRICHMENT.md',ROOT/'PROGRESS.md',ROOT/'README.md',ROOT/'phased-plan/README.md',ROOT/'docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md',*list((ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections').glob('*.md')),*[p for folder in ['internal','cmd'] for p in (ROOT/folder).rglob('*') if p.suffix in ['.go','.sql']]]
    before={str(p.relative_to(ROOT)):sha(p) for p in inputs}
    binaries={}
    try:
        for service in ['edge','spatial','routing']:
            binary=runtime/service
            _,code=call('build-'+service,[go,'build','-trimpath','-buildvcs=false','-o',str(binary),'./cmd/maps-'+service],timeout=90)
            if code:continue
            binaries[str(binary.relative_to(ROOT))]=sha(binary)
            with socket.socket() as reserved:
                reserved.bind(('127.0.0.1',0));port=reserved.getsockname()[1]
            base='http://127.0.0.1:'+str(port)
            with (run/(service+'.stdout')).open('w') as stdout,(run/(service+'.stderr')).open('w') as stderr:
                process=subprocess.Popen([str(binary)],cwd=ROOT,env=dict(env,MAPS_LISTEN_ADDR='127.0.0.1:'+str(port)),stdout=stdout,stderr=stderr,start_new_session=True)
                try:
                    for _ in range(50):
                        try:
                            with urllib.request.urlopen(base+'/healthz',timeout=1) as response:
                                if response.status==200:break
                        except OSError:time.sleep(.1)
                    else:raise RuntimeError(service+' health unavailable')
                    identifier='00000000-0000-4000-8000-000000000101'
                    paths=['/inspection','/inspection/areas/'+identifier+'/1','/inspection/routes/sha256:owned','/inspection/saved/'+identifier+'/1','/road-sections/'+identifier+'/metadata','/metadata-records/'+identifier+'/publish']
                    for path in paths:
                        for method in ['GET','POST','PATCH','DELETE']:
                            request=urllib.request.Request(base+'/api/v1'+path,data=b'{}' if method!='GET' else None,method=method,headers={'Content-Type':'application/json','X-User-Role':'operator','X-User-Subject':'owned-ignored-header'})
                            try:response=urllib.request.urlopen(request,timeout=3)
                            except urllib.error.HTTPError as error:response=error
                            with response:
                                body=json.loads(response.read(4096));status=response.status
                            observations.append(dict(service=service,path='/api/v1'+path,method=method,status=status,body=body))
                            if status!=404 or body.get('error',{}).get('code')!='NOT_FOUND':errors.append('inspection exposed: '+service+' '+method+' '+path)
                finally:
                    try:os.killpg(process.pid,signal.SIGTERM)
                    except ProcessLookupError:pass
                    try:process.wait(timeout=12)
                    except subprocess.TimeoutExpired:
                        os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=3);errors.append('forced cleanup '+service)
        write(run/'http-observations.json',observations)
        if len(observations)!=72:errors.append('incomplete unmounted inspection HTTP inventory')
        steps=[('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('syntax',['python3','-m','py_compile','scripts/implementation/probe_enrichment.py','scripts/implementation/regress_enrichment.py','scripts/implementation/verify_enrichment.py','scripts/implementation/record_enrichment.py','scripts/implementation/finalize_enrichment.py']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]
        for name,argv in steps:call(name,argv)
        formatted,code=call('gofmt',[str(Path(go).parent/'gofmt'),'-l',*[str(p) for f in ['internal/metadata','internal/roads','internal/savedroutes','internal/inspection'] for p in (ROOT/f).glob('*.go')]])
        if code or formatted.strip():errors.append('saved-route formatting drift')
        old=json.loads((baseline/'execution/STATE.json').read_text());oldcp=json.loads((baseline/'execution/CHECKPOINT.json').read_text());base=json.loads((baseline/'receipt.json').read_text())
        preserved=dict(original_sources=all(sha(ROOT/n)==base['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),original_scenario_statuses=all(state['scenarios'][n]['status']==v['status'] for n,v in old['scenarios'].items()),active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'],no_early_lessons=not(ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/mistakes_and_improvements.md').exists(),next_work_not_started=state['work_packages'].get('P10-W06',{}).get('status','planned')==old['work_packages'].get('P10-W06',{}).get('status','planned'))
        if not all(preserved.values()):errors.append('preservation check failed')
        if state['work_packages']['P10-W05']['status']!='in_progress' or state['work_packages']['P10-W05']['maps_implementation']['status']!='verified' or cp['current_task_id']!='P10-W05':errors.append('maps-only status mismatch')
        for wid in ['P10-W05','P10-W04','P10-W03','P10-W02','P10-W01','P08-W01','P08-W02','P08-W03','P08-W04','P08-W05','P08-W06','P11-W05','P09-W05']:
            proof=json.loads((ROOT/'evidence'/wid[:3]/wid/'manifest.json').read_text());errors.extend(wid+': '+e for e in evidence_errors(ROOT,proof,proof['inputs_sha256']))
        cleanup=[]
        for pattern in ['enrichment-native/*/report.json','road-runs/*/report.json','saved-route-runs/*/report.json','editor-browser-runs/*/report.json']:
            for path in (ROOT/'evidence/P10').glob(pattern):
                if path.parent.name<baseline.name:continue
                d=json.loads(path.read_text());project=d.get('compose_project')
                if not project:continue
                for kind,argv in [('containers',['docker','ps','--all','--filter','name='+project,'--format','{{.Names}}']),('volumes',['docker','volume','ls','--filter','label=com.docker.compose.project='+project,'--format','{{.Name}}']),('networks',['docker','network','ls','--filter','label=com.docker.compose.project='+project,'--format','{{.Name}}'])]:
                    out,code=call('cleanup-'+path.parent.name+'-'+kind,argv,timeout=30)
                    cleanup.append(dict(project=project,kind=kind,remaining=out.strip(),exit_code=code))
                    if code or out.strip():errors.append('owned cleanup unconfirmed '+project+' '+kind)
        write(run/'owned-cleanup.json',cleanup)
    except Exception as e:
        errors.append(type(e).__name__+': '+str(e));preserved={}
    if before!={str(p.relative_to(ROOT)):sha(p) for p in inputs}:errors.append('final-check inputs changed')
    report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,preserved=preserved,inspection_http_refusals=len(observations),binary_sha256=binaries,scope='Current enrichment maps/domain proof integrity, 72 actual default edge/spatial/routing HTTP refusals, plan/contracts/execution checks and owned resource/source/scenario preservation. No full authenticated/rendered/source/device/production acceptance.',inputs_sha256=before,artifacts_sha256={str(p.relative_to(run)):sha(p) for p in run.rglob('*') if p.is_file() and p.name!='.DS_Store'})
    write(run/'report.json',report)
    print(json.dumps(dict(status=report['status'],evidence=str((run/'report.json').relative_to(ROOT)),errors=errors),indent=2));return bool(errors)

if __name__=='__main__':sys.exit(main())

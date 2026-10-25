#!/usr/bin/env python3
"""Check native PostGIS rollout contracts, all canonical proofs and preservation."""
from pathlib import Path
import argparse,datetime as dt,json,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
sys.path.insert(0,str(ROOT/'scripts/dev'))
from review_maps_core import Files,audit_manifest,record_errors,supported
from owned_process import run as owned_run,install_cancellation
from fixture_diagnostics import stage_event

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--baseline',required=True,type=Path);args=parser.parse_args();base=args.baseline.resolve();before=json.loads((base/'baseline.json').read_text());rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out=ROOT/'evidence/P02/postgis-native-final-checks'/rid;out.mkdir(parents=True);files=Files(ROOT);errors=[];commands=[];proofs={};logging=[]
    def sha(p):return files.sha(str(p.resolve().relative_to(ROOT)))
    def write(path,d):path.write_text(json.dumps(d,indent=2)+'\n')
    def emit(stage,event,**fields):
        if sinks:=stage_event(out,rid,stage,event,**fields):logging.append(dict(stage=stage,event=event,sinks=sinks))
    state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text());state['native_postgis_final_evidence']=cp['native_postgis_final_evidence']=str((out/'report.json').relative_to(ROOT))
    for n,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp)]:write(ROOT/n,d)
    paths=[Path(__file__),ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',ROOT/'docs/development/NATIVE-POSTGIS.md',ROOT/'docs/development/DATABASE.md',ROOT/'docs/development/COMMON-PITFALLS.md',*list((ROOT/'phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock').glob('*.md')),*[ROOT/str(p.relative_to(base/'changes'))[:-9] for p in (base/'changes').rglob('*.snapshot')]]
    inputs={str(p.relative_to(ROOT)):sha(p) for p in paths};install_cancellation();write(out/'report.json',dict(status='running',errors=[],inputs_sha256=inputs))
    def call(name,argv):
        emit(name,'started');at=time.monotonic();p=owned_run(argv,cwd=ROOT,timeout=240,grace=30);(out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr);commands.append(dict(name=name,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-at));emit(name,'completed',exit_code=p.returncode,elapsed_seconds=time.monotonic()-at)
        if p.returncode:errors.append(name+' failed; output retained')
    preserved={}
    try:
        if state['native_postgis']['status']!='verified' or state['native_postgis']['platform']!='linux/arm64':raise ValueError('Native rollout is not recorded as verified')
        jobs=[('native-image',['python3','scripts/dev/native_postgis.py','--check-archive']),('technology-tools',['make','technology-tools-test']),('syntax',['python3','-m','py_compile','scripts/dev/native_postgis.py','scripts/technology/verify_native_postgis.py','scripts/technology/record_native_postgis.py','scripts/technology/finalize_native_postgis.py','scripts/technology/run_postgis_probe.py','scripts/implementation/probe_permissions.py','scripts/implementation/probe_controls.py','scripts/implementation/probe_delivery.py','scripts/implementation/probe_session_recovery.py','scripts/dev/prepare_stack.py']),('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]
        for name,argv in jobs:call(name,argv)
        emit('canonical-proof-integrity','started')
        for group in ['work_packages','scenarios']:
            for wid,row in state[group].items():
                if not supported(row):continue
                name=row['evidence_path'];m=json.loads((ROOT/name).read_text());issues=audit_manifest(files,m);issues.extend(record_errors(group,row,m))
                if m['id']!=wid:issues.append('Manifest ID mismatch')
                proofs[wid]=dict(path=name,sha256=files.sha(name),status='failed' if issues else 'passed');errors.extend(wid+': '+issue for issue in issues)
                if len(proofs)%25==0:emit('canonical-proof-integrity','progress',proofs_checked=len(proofs));print(json.dumps(dict(canonical_proofs_checked=len(proofs))),flush=True)
        emit('canonical-proof-integrity','completed',proofs_checked=len(proofs))
        oldstate=json.loads((base/'baseline/execution/STATE.json.snapshot').read_text());oldcp=json.loads((base/'baseline/execution/CHECKPOINT.json.snapshot').read_text());oldtracker=json.loads((base/'baseline/docs/implementation-plan/PLAN-TRACKER.json.snapshot').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        preserved=dict(scenario_statuses={n:v['status'] for n,v in state['scenarios'].items()}==before['scenario_statuses'],active_release=cp['active_release']==before['active_release'],active_resources=cp['active_resources']==before['active_resources'],work_statuses={n:v['status'] for n,v in state['work_packages'].items()}=={n:v['status'] for n,v in oldstate['work_packages'].items()},tracker_status_dependencies={w['id']:(w['status'],w['dependencies']) for w in tracker['work_packages']}=={w['id']:(w['status'],w['dependencies']) for w in oldtracker['work_packages']},maps_priority=state['execution_priority']==oldstate['execution_priority'],main_work=state['current_work_package_id']==oldstate['current_work_package_id'] and cp['current_task_id']==oldcp['current_task_id'],no_early_lessons=not(ROOT/'phased-plan/01_PlanningAndFeasibility/OG03_TechnologyProofAndVersionLock/mistakes_and_improvements.md').exists(),production_candidates_unchanged=files.sha('config/technology/P02-candidates.json')==json.loads((base/'proofs/evidence/P02/P02-W01/manifest.json').read_text())['inputs_sha256']['config/technology/P02-candidates.json'])
        if not all(preserved.values()):errors.append('Preservation failed: '+str([n for n,ok in preserved.items() if not ok]))
    except Exception as error:errors.append(type(error).__name__+': '+str(error))
    if any(files.sha(n)!=h for n,h in inputs.items()):errors.append('Final check input drift')
    if logging:errors.append('Diagnostic sink failure')
    report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,preserved=preserved,canonical_proofs=len(proofs),unique_file_hashes=len(files.cache),proofs=proofs,inputs_sha256=inputs,logging_failures=logging,scope='Read-only final native local PostGIS image/contract/plan/execution, every supported canonical proof closure and original state/source/resource preservation. No original scenario/production status promoted.',artifacts_sha256={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'})
    write(out/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),canonical_proofs=len(proofs),errors=errors),indent=2));return bool(errors)
if __name__=='__main__':sys.exit(main())

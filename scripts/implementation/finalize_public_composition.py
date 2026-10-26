#!/usr/bin/env python3
"""Independent final integrity, preserved source/state and existing required gates."""
from pathlib import Path
import argparse,datetime as dt,json,sys,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/testing'))
from audit_prerequisites import ObservedFiles
sys.path.insert(0,str(ROOT/'scripts/implementation'))
from review_maps_core import audit_manifest,record_errors,supported
from fixture_diagnostics import stage_event
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',required=True,type=Path);ap.add_argument('--record',required=True,type=Path);a=ap.parse_args()
    base=a.baseline.resolve();before=json.loads((base/'baseline.json').read_text());stamp=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out=ROOT/'evidence/P13/public-composition-final'/stamp;out.mkdir(parents=True);files=ObservedFiles(ROOT);errors=[];commands=[];proofs={};preserved={};at=time.monotonic()
    def rel(p):return str(p.resolve().relative_to(ROOT))
    def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
    def emit(stage,event,**kw):
        if stage_event(out,stamp,stage,event,operation='public_composition_final',**kw):errors.append('diagnostic_sink_failed')
    def call(stage,argv):
        emit(stage,'started');clock=time.monotonic();p=owned_run(argv,cwd=ROOT,timeout=240,grace=30)
        (out/(stage+'.stdout')).write_text(p.stdout);(out/(stage+'.stderr')).write_text(p.stderr)
        commands.append(dict(stage=stage,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-clock));emit(stage,'completed',exit_code=p.returncode,elapsed_seconds=time.monotonic()-clock)
        if p.returncode:errors.append(stage+'_failed')
    state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    key='public_postal_composition_final_evidence';state[key]=cp[key]=rel(out/'report.json')
    write(ROOT/'execution/STATE.json',state);write(ROOT/'execution/CHECKPOINT.json',cp)
    paths=[Path(__file__),ROOT/'scripts/implementation/record_public_composition.py',ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'PROGRESS.md',ROOT/'docs/development/COMMON-PITFALLS.md']
    inputs={rel(p):files.sha(rel(p)) for p in paths};write(out/'report.json',dict(status='running',errors=[],inputs_sha256=inputs))
    try:
        record=json.loads(a.record.read_text())
        if record['status']!='passed' or state['public_postal_composition']['status']!='verified':raise ValueError('current_recording_missing')
        for n,h in record['inputs_sha256'].items():
            if files.sha(n)!=h:raise ValueError('current_recorded_source_drift '+n)
        for n,h in record['recorded_artifacts_sha256'].items():
            if files.sha(n)!=h:raise ValueError('current_recorded_artifact_drift '+n)
        for stage,argv in [
            ('syntax',['python3','-m','py_compile',*[str(p.relative_to(ROOT)) for p in [ROOT/'scripts/implementation/record_public_composition.py',Path(__file__),ROOT/'scripts/implementation/probe_real_region.py',ROOT/'scripts/implementation/verify_real_region.py',ROOT/'scripts/sources/review_public_metadata.py',ROOT/'scripts/sources/real_region_oracle.py',ROOT/'scripts/technology/real_region_native.py']]]),
            ('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),
            ('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),
            ('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),
            ('execution',['python3','tools/validate_execution.py','--write-report']),
            ('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]:call(stage,argv)
        emit('canonical_closures','started')
        for group in ['work_packages','scenarios']:
            for wid,row in state[group].items():
                if not supported(row):continue
                m=json.loads((ROOT/row['evidence_path']).read_text());issues=audit_manifest(files,m)+record_errors(group,row,m)
                if m['id']!=wid:issues.append('manifest_id_mismatch')
                proofs[wid]=dict(path=row['evidence_path'],status='failed' if issues else 'passed');errors.extend(wid+': '+x for x in issues)
                if len(proofs)%25==0:emit('canonical_closures','progress',proofs_checked=len(proofs));print(json.dumps(dict(proofs_checked=len(proofs))),flush=True)
        oldstate=json.loads((base/'sources/execution/STATE.json.snapshot').read_text());oldcp=json.loads((base/'sources/execution/CHECKPOINT.json.snapshot').read_text());oldtracker=json.loads((base/'sources/docs/implementation-plan/PLAN-TRACKER.json.snapshot').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        preserved=dict(scenario_statuses={k:v['status'] for k,v in state['scenarios'].items()}=={k:v['status'] for k,v in oldstate['scenarios'].items()},work_statuses={k:v['status'] for k,v in state['work_packages'].items()}=={k:v['status'] for k,v in oldstate['work_packages'].items()},dependencies_and_tracker_statuses={w['id']:(w['status'],w['dependencies']) for w in tracker['work_packages']}=={w['id']:(w['status'],w['dependencies']) for w in oldtracker['work_packages']},active_release=cp['active_release']==oldcp['active_release'],active_resources=cp['active_resources']==oldcp['active_resources'],maps_priority=state['execution_priority']==oldstate['execution_priority'],production_ready=state['production_ready'] is False,canonical_count=len(proofs)==len(before['proofs_sha256']),original_proof_bytes=all(files.sha(rel(base/'proofs'/(n+'.snapshot')))==h for n,h in before['proofs_sha256'].items()),original_documents=all(files.sha(n)==before['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),no_early_unit_lessons=all(not(ROOT/n/'mistakes_and_improvements.md').exists() for n in ['phased-plan/03_DataAndReleaseEngineering/OG06_DataIngestionAndQuality','phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback']))
        for k,ok in preserved.items():
            if not ok:errors.append('preservation_failed:'+k)
        emit('canonical_closures','completed',proofs_checked=len(proofs))
    except Exception as error:errors.append(type(error).__name__+': '+str(error))
    if any(files.sha(n)!=h for n,h in inputs.items()):errors.append('final_input_drift')
    result=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,preserved=preserved,canonical_proofs=len(proofs),proofs=proofs,inputs_sha256=inputs,elapsed_seconds=time.monotonic()-at,scope='Final scoped public postal/source-detail, actual-region and source-research evidence integrity. Original acceptance, source/national/coastline/India/private/identity/operator/device/production/whole-unit gates stay open.',artifacts_sha256={str(p.relative_to(out)):files.sha(rel(p)) for p in out.rglob('*') if p.is_file() and p.name!='report.json'})
    write(out/'report.json',result);print(json.dumps(dict(status=result['status'],report=rel(out/'report.json'),canonical_proofs=len(proofs),errors=errors)),flush=True)
    return bool(errors)
if __name__=='__main__':raise SystemExit(main())

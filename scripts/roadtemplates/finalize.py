#!/usr/bin/env python3
"""Audit routing-template proof, plan integrity and preserved original scope."""
from pathlib import Path
import argparse, datetime as dt, json, sys, time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/implementation'))
sys.path.insert(0,str(ROOT/'scripts/dev'))
from review_maps_core import Files, audit_manifest, record_errors, supported
from owned_process import run as owned_run, install_cancellation
from fixture_diagnostics import stage_event

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--baseline',required=True,type=Path);mode=ap.add_mutually_exclusive_group();mode.add_argument('--http',action='store_true');mode.add_argument('--transfer',action='store_true');ap.add_argument('--curved-trace',action='store_true');a=ap.parse_args();field='road_curved_correction' if a.curved_trace else 'road_template_transfer' if a.transfer else 'road_template_http' if a.http else 'road_template_foundation'
    if a.curved_trace and not a.transfer: ap.error('--curved-trace requires --transfer')
    base=a.baseline.resolve(); before=json.loads((base/'report.json').read_text())
    out=ROOT/('evidence/P10/road-curved-correction-final-checks' if a.curved_trace else 'evidence/P10/road-template-transfer-final-checks' if a.transfer else 'evidence/P10/road-template-http-final-checks' if a.http else 'evidence/P10/road-template-final-checks')/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ');out.mkdir(parents=True)
    files=Files(ROOT);errors=[];commands=[];proofs={}
    def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
    state=json.loads((ROOT/'execution/STATE.json').read_text());cp=json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    state[field+'_final_evidence']=cp[field+'_final_evidence']=str((out/'report.json').relative_to(ROOT))
    for n,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp)]:write(ROOT/n,d)
    paths=[Path(__file__),ROOT/'execution/STATE.json',ROOT/'execution/CHECKPOINT.json',ROOT/'docs/implementation-plan/PLAN-TRACKER.json',ROOT/'PROGRESS.md',ROOT/'phased-plan/README.md',ROOT/'docs/development/COMMON-PITFALLS.md',ROOT/'docs/development/METADATA-EDITOR.md',ROOT/'docs/development/TELEMETRY.md',*list((ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates').rglob('*.md')),*list((ROOT/'scripts/roadtemplates').glob('*.py'))]
    if a.transfer:
        paths += list((ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections').rglob('*.md')) + [ROOT/'docs/development/METADATA-CORRECTIONS.md']
    inputs={str(p.relative_to(ROOT)):files.sha(str(p.relative_to(ROOT))) for p in paths}
    install_cancellation()
    def emit(stage,event,**values):
        if stage_event(out,out.name,stage,event,**values):errors.append('Diagnostic sink failure')
    def call(name,argv):
        emit(name,'started');at=time.monotonic();p=owned_run(argv,cwd=ROOT,timeout=240,grace=30)
        (out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr)
        commands.append(dict(name=name,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-at));emit(name,'completed',exit_code=p.returncode,elapsed_seconds=time.monotonic()-at)
        if p.returncode:errors.append(name+' failed; retained')
    preserved={}
    write(out/'report.json',dict(status='running',errors=[],inputs_sha256=inputs))
    try:
        if state[field]['status']!='verified':raise ValueError('Foundation not recorded')
        for name,argv in [('syntax',['python3','-m','py_compile','scripts/roadtemplates/verify.py','scripts/roadtemplates/record.py','scripts/roadtemplates/finalize.py']),('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),('execution',['python3','tools/validate_execution.py','--write-report']),('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor'])]:call(name,argv)
        emit('canonical-proof-integrity','started')
        for group in ['work_packages','scenarios']:
            for wid,row in state[group].items():
                if not supported(row):continue
                name=row['evidence_path'];m=json.loads((ROOT/name).read_text());issues=audit_manifest(files,m)+record_errors(group,row,m)
                if m['id']!=wid:issues.append('Manifest identity mismatch')
                proofs[wid]=dict(path=name,sha256=files.sha(name),status='failed' if issues else 'passed');errors.extend(wid+': '+issue for issue in issues)
                if len(proofs)%25==0:emit('canonical-proof-integrity','progress',proofs_checked=len(proofs))
        emit('canonical-proof-integrity','completed',proofs_checked=len(proofs))
        oldstate=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text());oldtracker=json.loads((base/'inputs/docs/implementation-plan/PLAN-TRACKER.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        preserved=dict(scenarios={n:v['status'] for n,v in state['scenarios'].items()}=={n:v['status'] for n,v in oldstate['scenarios'].items()},work_statuses={n:v['status'] for n,v in state['work_packages'].items()}=={n:v['status'] for n,v in oldstate['work_packages'].items()},dependencies={w['id']:(w['status'],w['dependencies']) for w in tracker['work_packages']}=={w['id']:(w['status'],w['dependencies']) for w in oldtracker['work_packages']},release=cp['active_release']==oldcp['active_release'],resources=cp['active_resources']==oldcp['active_resources'],maps_priority=state['execution_priority']==oldstate['execution_priority'],original_sources=all(files.sha(n)==before['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),uploads_supplement=all(files.sha(n)==h for n,h in before['preserved_uploads_supplement'].items()),no_early_lessons=not(ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG19_GenericMetadataAndTemplates/mistakes_and_improvements.md').exists())
        if not all(preserved.values()):errors.append('Preservation failed: '+str([n for n,v in preserved.items() if not v]))
    except Exception as e:errors.append(type(e).__name__+': '+str(e))
    if a.transfer and (ROOT/'phased-plan/05_MetadataAndSavedRoutes/OG22_MetadataEnrichmentAndCorrections/mistakes_and_improvements.md').exists():errors.append('Early OG22 lessons')
    if any(files.sha(n)!=h for n,h in inputs.items()):errors.append('Final input drift')
    report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,preserved=preserved,canonical_proofs=len(proofs),proofs=proofs,inputs_sha256=inputs,scope='Final scoped continuous curved binding correction proof/plan/execution/contract integrity and original preservation. No new engine-upgrade/product/authenticated/source/India/device/production acceptance.' if a.curved_trace else 'Final scoped template transfer/correction proof/plan/execution/contract integrity and original source/resource/scenario preservation. No new rendered transfer/product/source/India/device/production acceptance.' if a.transfer else 'Final scoped template HTTP/rendered proof/plan/execution/contract integrity and original source/resource/scenario preservation. Selected rendered proof only; full original/product/source/India/device/production acceptance remains open.' if a.http else 'Final scoped template-foundation proof/plan/execution/contract integrity and original source/resource/scenario preservation. No new rendered-template/full-original/product/source/India/device/production acceptance.',artifacts_sha256={p.name:files.sha(str(p.relative_to(ROOT))) for p in out.iterdir() if p.is_file() and p.name!='report.json'})
    write(out/'report.json',report);print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),canonical_proofs=len(proofs),errors=errors),indent=2));return bool(errors)

if __name__=='__main__':sys.exit(main())

#!/usr/bin/env python3
"""Check current release transport/readiness evidence, planning integrity and preservation."""
from pathlib import Path
import argparse
import datetime as dt
import json
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/implementation'))
sys.path.insert(0, str(ROOT/'scripts/dev'))
from review_maps_core import Files, audit_manifest, record_errors, supported
from owned_process import run as owned_run, install_cancellation
from fixture_diagnostics import stage_event


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--baseline', type=Path, required=True)
    ap.add_argument('--readiness', action='store_true')
    ap.add_argument('--workspace',action='store_true')
    ap.add_argument('--workspace-live',action='store_true')
    a = ap.parse_args(); base = a.baseline.resolve()
    baseline = json.loads((base/'report.json').read_text())
    key = 'release_workspace_live' if a.workspace_live else 'release_workspace' if a.workspace else 'release_readiness' if a.readiness else 'release_transport'
    out = ROOT/('evidence/P13/live-workspace-final-checks' if a.workspace_live else 'evidence/P13/workspace-final-checks' if a.workspace else 'evidence/P13/readiness-final-checks' if a.readiness else 'evidence/P13/transport-final-checks')/dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out.mkdir(parents=True)
    files = Files(ROOT); errors=[]; commands=[]; proofs={}; preserved={}
    def write(path, value): path.write_text(json.dumps(value,indent=2)+'\n')
    state = json.loads((ROOT/'execution/STATE.json').read_text())
    cp = json.loads((ROOT/'execution/CHECKPOINT.json').read_text())
    state[key+'_final_evidence'] = cp[key+'_final_evidence'] = str((out/'report.json').relative_to(ROOT))
    for n,d in [('execution/STATE.json',state),('execution/CHECKPOINT.json',cp)]: write(ROOT/n,d)
    names=['execution/STATE.json','execution/CHECKPOINT.json','docs/implementation-plan/PLAN-TRACKER.json','PROGRESS.md','phased-plan/README.md','docs/development/COMMON-PITFALLS.md','docs/development/RELEASE-POOLS.md','docs/development/RELEASE-TILE-ADAPTER.md','docs/development/TELEMETRY.md']
    names += [str(p.relative_to(ROOT)) for folder in ['scripts/releasetiles','phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback'] for p in (ROOT/folder).rglob('*') if p.suffix in ['.py','.md']]
    inputs={n:files.sha(n) for n in names}
    install_cancellation()
    def emit(stage,event,**fields):
        if stage_event(out,out.name,stage,event,**fields): errors.append('Diagnostic sink failure')
    def call(name,argv):
        emit(name,'started'); at=time.monotonic()
        p=owned_run(argv,cwd=ROOT,timeout=300,grace=30)
        (out/(name+'.stdout')).write_text(p.stdout);(out/(name+'.stderr')).write_text(p.stderr)
        commands.append(dict(name=name,argv=argv,exit_code=p.returncode,elapsed_seconds=time.monotonic()-at))
        emit(name,'completed',exit_code=p.returncode,elapsed_seconds=time.monotonic()-at)
        if p.returncode: errors.append(name+' failed; output retained')
    write(out/'report.json',dict(status='running',inputs_sha256=inputs,errors=[]))
    try:
        if state[key]['status'] != 'verified': raise ValueError('Release continuation unrecorded')
        for name,argv in [
            ('syntax',['python3','-m','py_compile',*[str(p.relative_to(ROOT)) for p in (ROOT/'scripts/releasetiles').glob('*.py')]]),
            ('coverage',['python3','phased-plan/tools/build_scenario_coverage.py']),
            ('plan',['python3','phased-plan/tools/validate_plan.py','--write-report']),
            ('contracts',['make','contracts-check']),('contract-tests',['make','contracts-test']),
            ('execution',['python3','tools/validate_execution.py','--write-report']),
            ('repository',['python3','scripts/dev/repository_guard.py']),('doctor',['make','doctor']),('whitespace',['git','diff','--check'])]: call(name,argv)
        emit('canonical-proof-integrity','started')
        for group in ['work_packages','scenarios']:
            for wid,row in state[group].items():
                if not supported(row): continue
                n=row['evidence_path'];m=json.loads((ROOT/n).read_text())
                issues=audit_manifest(files,m)+record_errors(group,row,m)
                if m['id'] != wid: issues.append('Manifest identity mismatch')
                proofs[wid]=dict(path=n,sha256=files.sha(n),status='failed' if issues else 'passed')
                errors.extend(wid+': '+issue for issue in issues)
                if len(proofs)%25 == 0: emit('canonical-proof-integrity','progress',proofs_checked=len(proofs))
        emit('canonical-proof-integrity','completed',proofs_checked=len(proofs))
        prior=json.loads((base/'inputs/execution/STATE.json').read_text());oldcp=json.loads((base/'inputs/execution/CHECKPOINT.json').read_text())
        oldtracker=json.loads((base/'inputs/docs/implementation-plan/PLAN-TRACKER.json').read_text());tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        preserved=dict(scenarios={n:v['status'] for n,v in state['scenarios'].items()}=={n:v['status'] for n,v in prior['scenarios'].items()},work_statuses={n:v['status'] for n,v in state['work_packages'].items()}=={n:v['status'] for n,v in prior['work_packages'].items()},dependencies={w['id']:(w['status'],w['dependencies']) for w in tracker['work_packages']}=={w['id']:(w['status'],w['dependencies']) for w in oldtracker['work_packages']},release=cp['active_release']==oldcp['active_release'],resources=cp['active_resources']==oldcp['active_resources'],maps_priority=state['execution_priority']==prior['execution_priority'],original_sources=all(files.sha(n)==baseline['inputs_sha256'][n] for n in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']),uploads_supplement=all(files.sha(n)==h for n,h in baseline['preserved_uploads_supplement'].items()),no_early_lessons=not(ROOT/'phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/mistakes_and_improvements.md').exists())
        if not all(preserved.values()): errors.append('Preservation failed: '+str([n for n,v in preserved.items() if not v]))
    except Exception as exc: errors.append(type(exc).__name__+': '+str(exc))
    if any(files.sha(n) != h for n,h in inputs.items()): errors.append('Final input drift')
    scope = ('Final bounded live native opt-in workspace proof' if a.workspace_live else 'Final bounded opt-in public workspace composition proof' if a.workspace else 'Final bounded public context-readiness proof' if a.readiness else 'Final bounded public tile release transport proof')+' and plan/execution/contracts/preservation integrity. Historical source continuations are not new executions. Product/source/India/operator/device/production acceptance remains open.'
    report=dict(status='failed' if errors else 'passed',errors=errors,commands=commands,preserved=preserved,canonical_proofs=len(proofs),proofs=proofs,inputs_sha256=inputs,scope=scope,artifacts_sha256={p.name:files.sha(str(p.relative_to(ROOT))) for p in out.iterdir() if p.is_file() and p.name!='report.json'})
    write(out/'report.json',report)
    print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),canonical_proofs=len(proofs),errors=errors)))
    return bool(errors)

if __name__=='__main__': sys.exit(main())

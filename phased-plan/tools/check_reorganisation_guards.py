#!/usr/bin/env python3
"""Exercise planning guards in disposable copies; never execute map features."""
from __future__ import annotations
from pathlib import Path
import datetime
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
T='docs/implementation-plan/PLAN-TRACKER.json'
S='research-report-supplemental-plan/SUPPLEMENTAL-PLAN.json'
O='phased-plan/OWNERSHIP.json'
C='docs/implementation-plan/SCENARIOS-DOMAINS.json'

def main():
    results=[]
    with tempfile.TemporaryDirectory(prefix='maps-plan-guard-check-') as directory:
        target=Path(directory)
        def copy_ignore(current,names):
            ignored={name for name in names if name in {'__pycache__','.DS_Store'}}
            if Path(current).name=='resources' and Path(current).parent.name=='HumanResponsibility':
                ignored.update(name for name in names if name!='.gitkeep')
            return ignored
        for name in ['phased-plan','research-report-supplemental-plan','docs','execution','evidence','data/manifests','scripts']:
            if not (ROOT/name).is_dir():continue
            shutil.copytree(ROOT/name,target/name,ignore=copy_ignore)
        for name in ['IMPLEMENTATION-PLAN.md','Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md','PROGRESS.md','README.md','AGENTS.md','.gitignore','experiments/P02/README.md','tests/e2e/README.md']:
            if (ROOT/name).is_file():
                (target/name).parent.mkdir(parents=True,exist_ok=True)
                shutil.copy2(ROOT/name,target/name)
        originals={name:(target/name).read_bytes() for name in [T,S,O,C]}
        def save(name,change):
            obj=json.loads(originals[name]);change(obj)
            (target/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
        def run(plan,expected=None):
            script='phased-plan/tools/validate_plan.py' if plan=='original' else 'research-report-supplemental-plan/tools/validate_supplement.py'
            p=subprocess.run([sys.executable,str(target/script)],cwd=target,text=True,capture_output=True)
            try:report=json.loads(p.stdout)
            except ValueError:raise RuntimeError('Guard crashed rather than reporting a check: '+p.stderr)
            failed=[r['check'] for r in report['failed']]
            if expected is None:passed=p.returncode==0 and report['passed'] is True
            else:passed=p.returncode!=0 and report['passed'] is False and expected in failed
            return passed,failed
        # Positive controls prove that failure is attributable to a mutation.
        for plan in ['original','supplemental']:
            passed,failed=run(plan);results.append({'fixture':plan+'_positive_control','expected':'accept unchanged planning copy','passed':passed,'failed_checks':failed})
        mutations=[
            ('original','missing_primary_work_owner',T,lambda j:j['implementation_units'][0]['primary_work_package_ids'].pop(),'every_work_package_owned_exactly_once'),
            ('original','duplicate_primary_case_owner',O,lambda j:j['scenario_assignments'].append(j['scenario_assignments'][0]),'all_scenarios_have_one_primary_implementation_owner'),
            ('original','altered_original_case_assertion',C,lambda j:j['cases'][0]['expected'].append('Deliberately changed independent assertion'),'all_543_original_scenario_bodies_preserved'),
            ('original','final_proof_precedes_tuning',T,lambda j:next(w for w in j['work_packages'] if w['id']=='P14-W03')['dependencies'].remove('P14-W04'),'final_capacity_proof_follows_tuning'),
            ('original','scope_unimplemented_but_marked_done',T,lambda j:next(u for u in j['implementation_units'] if u['status'] in {'planned','in_progress'}).update(status='complete'),'phase_completion_times_and_states_consistent'),
            ('supplemental','unconditional_shared_boundary_gate',S,lambda j:next(e for e in j['stage_dependencies'] if e['from']=='RS05:acceptance').update(condition='always'),'shared_boundary_dependency_explicitly_conditional'),
            ('supplemental','stage_dependency_cycle',S,lambda j:j['stage_dependencies'].append({'from':'RS02:acceptance','to':'RS01:design','condition':'always'}),'supplemental_stage_dependencies_acyclic_including_conditional_edge'),
            ('supplemental','optional_feature_blocks_required_production',S,lambda j:j['stage_dependencies'].append({'from':'RS11:acceptance','to':'RS02:acceptance','condition':'always'}),'six_production_additions_remain_separate_from_options'),
            ('supplemental','late_acceptance_as_start_predecessor',S,lambda j:j['phases'][0]['baseline_references'][-1].update(is_whole_phase_start_prerequisite=True),'seventy_typed_baseline_references_not_whole_phase_prerequisites'),
            ('supplemental','altered_supplemental_original_case',S,lambda j:j['phases'][0]['scenarios'][0]['expected'].append('Deliberately changed assertion'),'all_180_original_supplement_scenario_bodies_preserved'),
            ('supplemental','lost_supplemental_work_contract',S,lambda j:j['phases'][0]['work_packages'][0].update(acceptance='Deliberately omitted contract'),'all_75_supplemental_work_packages_preserved'),
            ('supplemental','premature_stage_acceptance',S,lambda j:j['phases'][0]['stage_status'].update(acceptance='accepted'),'stage_states_remain_planned'),
        ]
        for plan,name,source,mutation,expected in mutations:
            save(source,mutation)
            passed,failed=run(plan,expected)
            results.append({'fixture':name,'plan':plan,'expected_rejection_check':expected,'passed':passed,'failed_checks':failed})
            (target/source).write_bytes(originals[source])
        # Human-input layout and uploads: use a disposable copy, never real files.
        human=next((target/'phased-plan').glob('*/OG02*/HumanResponsibility'))
        checklist=human/'checklist.md';checklist_bytes=checklist.read_bytes()
        checklist.unlink();passed,failed=run('original','human_responsibility_folders_have_checklists')
        results.append({'fixture':'human_checklist_required','passed':passed,'failed_checks':failed})
        checklist.write_bytes(checklist_bytes)
        checklist.write_text('# Missing receipt items\n');passed,failed=run('original','human_responsibility_folders_have_checklists')
        results.append({'fixture':'human_checklist_requires_provided_missing_marks','passed':passed,'failed_checks':failed})
        checklist.write_bytes(checklist_bytes)
        state=target/'execution/STATE.json';state_bytes=state.read_bytes();state_value=json.loads(state_bytes)
        state_value['human_responsibilities'][0]['path']='phased-plan/legacy-human-responsibility.md'
        state.write_text(json.dumps(state_value));passed,failed=run('original','human_responsibility_execution_paths_current')
        results.append({'fixture':'stale_human_execution_path_rejected','passed':passed,'failed_checks':failed})
        state.write_bytes(state_bytes)
        legacy=human.parent/'human-responsibility.md';legacy.write_text('Old layout')
        passed,failed=run('original','all_105_feature_work_planning_files_exist')
        results.append({'fixture':'legacy_human_file_at_unit_root_rejected','passed':passed,'failed_checks':failed});legacy.unlink()
        upload=human/'resources'/'submitted-notes.md'
        upload.write_bytes(b'\xff```mermaid\nnot a planning diagram\n[external data](missing-file)')
        passed,failed=run('original')
        results.append({'fixture':'human_uploaded_markdown_is_not_parsed_as_plan','passed':passed,'failed_checks':failed})
        subprocess.run(['git','init','--quiet',str(target)],check=True,capture_output=True)
        ignored=subprocess.run(['git','-c','core.excludesFile=/dev/null','check-ignore','--no-index',str(upload.relative_to(target))],cwd=target,capture_output=True)
        visible=subprocess.run(['git','-c','core.excludesFile=/dev/null','check-ignore','--no-index',str(checklist.relative_to(target))],cwd=target,capture_output=True)
        results.append({'fixture':'human_uploads_ignored_receipt_checklist_reviewable','passed':ignored.returncode==0 and visible.returncode==1})
        upload.unlink()
        # Check regeneration cannot erase completed checkbox or lessons evidence.
        for plan,folder,builder in [('original','phased-plan','tools/build_unit_documents.py'),('supplemental','research-report-supplemental-plan','tools/build_documents.py')]:
            root=target/folder
            progress=next(root.rglob('checklist.md'))
            original=progress.read_bytes();progress.write_text(progress.read_text().replace('- [ ]','- [x]',1))
            before={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
            p=subprocess.run([sys.executable,str(root/builder)],cwd=target,text=True,capture_output=True)
            after={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file()}
            results.append({'fixture':plan+'_builder_preserves_checked_progress','expected':'refuse regeneration without altering files','passed':p.returncode!=0 and before==after and 'Refuse' in p.stderr})
            progress.write_bytes(original)
    report={'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Planning-tool positive controls and deliberate invalid fixtures in disposable local copies only. No application, infrastructure or production tests.','passed':all(r['passed'] for r in results),'fixture_count':len(results),'fixtures':results,'application_tests_executed':0}
    (ROOT/'docs/implementation-plan/REORGANISATION-GUARD-VALIDATION.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'passed':report['passed'],'planning_guard_fixtures':len(results),'failed':[r for r in results if not r['passed']],'application_tests_executed':0},indent=2))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())

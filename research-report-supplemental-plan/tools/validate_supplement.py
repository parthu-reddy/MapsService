#!/usr/bin/env python3
"""Check supplemental planning consistency and preservation; no product tests."""
from __future__ import annotations
import argparse
from collections import Counter
import datetime
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parent


def strict_json(path: Path):
    def object_pairs(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError(f'Duplicate key {key} in {path}')
            result[key]=value
        return result
    return json.loads(path.read_text(),object_pairs_hook=object_pairs)


def sha(value: bytes)->str:
    return hashlib.sha256(value).hexdigest()


def mermaid_blocks(text: str)->list[str]:
    return re.findall(r'```mermaid\n(.*?)\n```',text,re.S)


def main()->int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write-report',action='store_true')
    args=parser.parse_args()
    checks=[]
    def check(name,passed,detail=''):
        checks.append({'check':name,'passed':bool(passed),'detail':detail})
    model=strict_json(HERE/'SUPPLEMENTAL-PLAN.json')
    protected=strict_json(HERE/'BASELINE-SNAPSHOT.json')
    migration=strict_json(HERE/'REORGANISATION.json')
    baseline=strict_json(ROOT/'docs/implementation-plan/PLAN-TRACKER.json')
    baseline_work={w['id'] for w in baseline['work_packages']}
    phases=model['phases'];by_phase={p['id']:p for p in phases}
    work=[w for p in phases for w in p['work_packages']];by_work={w['id']:w for w in work}
    cases=[c for p in phases for c in p['scenarios']];by_case={c['id']:c for c in cases}
    source_hashes={name:record['sha256'] for name,record in protected['files'].items() if name in ['Self-Hosted Maps Server Prompt.md','maps-deep-research-report.md']}
    check('immutable_sources_unchanged_after_authorised_reorganisation',len(source_hashes)==2 and all((ROOT/name).is_file() and sha((ROOT/name).read_bytes())==digest for name,digest in source_hashes.items()) and migration['source_hashes']==source_hashes)
    check('historical_snapshot_retained_without_freezing_current_plan', len(protected['files'])==83 and migration['status']=='applied' and migration['historical_baseline_snapshot']=='BASELINE-SNAPSHOT.json' and sha((HERE/'BASELINE-SNAPSHOT.json').read_bytes())==migration['historical_baseline_snapshot_sha256'])
    basecases={c['id']:c for name in baseline['scenario_catalogues'] for c in strict_json(ROOT/'docs/implementation-plan'/name)['cases']}
    canonical_sha=lambda c:sha(json.dumps(c,sort_keys=True,ensure_ascii=False).encode())
    original_base=migration['original_baseline_scenario_sha256']
    check('all_543_original_baseline_scenario_bodies_preserved',len(original_base)==543 and all(cid in basecases and canonical_sha(basecases[cid])==digest for cid,digest in original_base.items()))
    check('all_180_original_supplement_scenario_bodies_preserved',len(model['original_scenario_sha256'])==180 and all(cid in by_case and canonical_sha(by_case[cid])==digest for cid,digest in model['original_scenario_sha256'].items()))
    check('all_75_supplemental_work_packages_preserved', len(model['original_work_package_sha256'])==75 and all(wid in by_work and canonical_sha(by_work[wid])==digest for wid,digest in model['original_work_package_sha256'].items()))
    check('separate_execution_trackers_and_no_review_root', not (ROOT/'plan-organisation-review').exists() and all(w.startswith('P') for w in baseline_work) and all(w['id'].startswith('RS') for w in work))
    check('correct_report_and_planning_authority',model['report_path']=='../maps-deep-research-report.md' and model['status']=='planned_implementation_not_started' and model['application_tests_executed']==0)
    check('unique_fifteen_phase_ids',len(phases)==len(by_phase)==15 and sorted(by_phase)==[f'RS{i:02d}' for i in range(1,16)])
    check('unique_seventy_five_work_ids',len(work)==len(by_work)==75)
    check('unique_one_hundred_ninety_five_planned_case_ids',len(cases)==len(by_case)==195 and all(c['status']=='planned' for c in cases))
    check('phase_states_and_priority_suffixes',all(p['status']=='planned' and p['implementation_completed_at_utc'] is None and p['directory'].endswith('_'+p['priority']) and p['priority'] in model['priority_definitions'] for p in phases))
    check('six_internal_categories_with_one_folder_per_feature',len({p['category'] for p in phases})==6 and all(Path(p['directory']).parts[0]==p['category'] and len(Path(p['directory']).parts)==2 for p in phases) and not list(HERE.glob('Phase*')))
    check('every_phase_has_one_feature_and_at_least_twelve_cases',all(len(p['work_packages'])==5 and len(p['scenarios'])>=12 and len(p['contracts'])>=5 and p['existing_coverage'] and p['missing_or_incomplete'] and p['required_when'] for p in phases))
    check('all_baseline_work_references_exist',all(wid in baseline_work for p in phases for wid in p['baseline_work_packages']))
    lines=len((ROOT/'maps-deep-research-report.md').read_text().splitlines())
    check('report_line_ranges_valid',all(1<=a<=b<=lines for p in phases for a,b in p['report_line_ranges']))
    stages=model['stage_definitions'];nodes={p['id']+':'+stage for p in phases for stage in stages}
    edges=model['stage_dependencies'];predicate='uses_simplified_shared_polygon_derivatives'
    check('forty_five_stage_nodes_and_valid_edges',len(nodes)==45 and len(edges)==43 and len({(e['from'],e['to'],e['condition']) for e in edges})==len(edges) and all(e['from'] in nodes and e['to'] in nodes and e['from']!=e['to'] and e['condition'] in {'always',predicate} for e in edges))
    predecessors={n:[] for n in nodes}
    for e in edges:
        if e['to'] in nodes and e['from'] in nodes:predecessors[e['to']].append(e['from'])
    visited=set();visiting=set();cycles=[]
    def visit(pid):
        if pid in visiting:cycles.append(pid);return
        if pid in visited:return
        visiting.add(pid)
        for dep in predecessors[pid]:visit(dep)
        visiting.remove(pid);visited.add(pid)
    for pid in nodes:visit(pid)
    check('supplemental_stage_dependencies_acyclic_including_conditional_edge',not cycles,cycles)
    references=[(p['id'],r) for p in phases for r in p['baseline_references']]
    check('seventy_typed_baseline_references_not_whole_phase_prerequisites',len(references)==70 and len({(pid,r['baseline_work_package_id']) for pid,r in references})==70 and all(r['baseline_work_package_id'] in baseline_work and r['relationship_type'] and r['is_whole_phase_start_prerequisite'] is False for pid,r in references) and all({r['baseline_work_package_id'] for r in p['baseline_references']}==set(p['baseline_work_packages']) for p in phases))
    check('shared_boundary_dependency_explicitly_conditional', [e for e in edges if e['condition']!='always']==[{'from':'RS05:acceptance','to':'RS15:acceptance','condition':predicate}] and model['conditional_dependency_policy']['decision_status']=='unassessed')
    check('stage_states_remain_planned',all(p['stage_status']=={stage:'planned' for stage in stages} for p in phases))
    production=set(model['required_production_profile_phases'])
    check('six_production_additions_remain_separate_from_options',production=={p['id'] for p in phases if p['priority'].startswith(('P0_','P1_'))} and len(production)==6 and all(e['from'].split(':')[0] in production for e in edges if e['to'].split(':')[0] in production))
    categories={'happy_path','negative','boundary','security','concurrency','recovery','data_quality','compatibility','performance'}
    errors=[]
    expected_case_fields={'id','phase_id','title','category','work_package_ids','preconditions','steps','expected','evidence','status'}
    for p in phases:
        pid=p['id'];own={w['id'] for w in p['work_packages']}
        if own!={f'{pid}-W{i:02d}' for i in range(1,6)}:errors.append(f'{pid}: work IDs')
        if {c['id'] for c in p['scenarios']}!={f'{pid}-T{i:03d}' for i in range(1,len(p['scenarios'])+1)}:errors.append(f'{pid}: case IDs')
        for c in p['scenarios']:
            if set(c)!=expected_case_fields or c['phase_id']!=pid or c['category'] not in categories or not c['title'] or not c['work_package_ids'] or not set(c['work_package_ids'])<=own:
                errors.append(f'{c.get("id")}: schema/owner/references')
            for field in ['preconditions','steps','expected','evidence']:
                if not isinstance(c[field],list) or not c[field] or any(not isinstance(v,str) or not v.strip() for v in c[field]):errors.append(f'{c["id"]}: {field}')
            if any(not e.startswith(f'evidence/{pid}/{c["id"]}/') or '..' in Path(e).parts for e in c['evidence']):errors.append(f'{c["id"]}: unsafe evidence path')
    check('case_schema_fields_bounds_and_references',not errors,errors)
    covered={wid for c in cases for wid in c['work_package_ids']}
    check('every_work_package_has_owned_scenarios',covered==set(by_work),sorted(set(by_work)-covered))
    phase_files=[];file_errors=[];parity_errors=[]
    for p in phases:
        for key in ['plan_path','checklist_path','validation_path']:
            path=HERE/p[key]
            if not path.is_file():file_errors.append(p[key])
            else:phase_files.append(path)
        directory=HERE/p['directory']
        if not directory.is_dir() or {f.name for f in directory.iterdir() if f.is_file()}!={'plan.md','checklist.md','validation.md'}:file_errors.append(p['directory']+': unexpected/missing phase files')
        if any(not (HERE/p[key]).is_file() for key in ['plan_path','checklist_path','validation_path']):continue
        plan=(HERE/p['plan_path']).read_text();validation=(HERE/p['validation_path']).read_text();checklist=(HERE/p['checklist_path']).read_text()
        for w in p['work_packages']:
            if f'| {w["id"]} | {w["deliverable"]} | {w["acceptance"]} |' not in plan or f'| {w["id"]} | {w["acceptance"]} | Not run |' not in validation or f'- [ ] **{w["id"]} — {w["deliverable"]}**' not in checklist:parity_errors.append(w['id'])
        for c in p['scenarios']:
            if validation.count(f'### {c["id"]} — {c["title"]}')!=1 or f'id="{c["id"].lower()}"' not in validation:parity_errors.append(c['id']+': heading/anchor')
            if f'- [ ] `{c["id"]}`' not in checklist:parity_errors.append(c['id']+': checklist')
            for field in ['preconditions','steps','expected','evidence']:
                if any(value not in validation for value in c[field]):parity_errors.append(c['id']+': detailed '+field)
        if re.search(r'\[[xX]\]',checklist) or '**Execution status:** not run.' not in validation:parity_errors.append(p['id']+': premature result')
        if mermaid_blocks(plan)!=[p['mermaid']]:parity_errors.append(p['id']+': chart')
        if len(re.findall(r'^## \d+\.',plan,re.M))!=20:parity_errors.append(p['id']+': template')
        if 'only after this entire phase is actually implemented' not in plan:parity_errors.append(p['id']+': lessons rule')
    check('forty_five_phase_planning_files_only',not file_errors and len(phase_files)==45,file_errors)
    check('phase_work_case_checklist_flow_and_twenty_part_parity',not parity_errors,parity_errors)
    check('no_premature_lessons_files',not list(HERE.rglob('mistakes_and_improvements.md')))
    central=(HERE/'FLOW-DIAGRAMS.md').read_text()
    check('central_diagrams_match_phase_models',mermaid_blocks(central)==[p['mermaid'] for p in phases])
    markdown=sorted(HERE.rglob('*.md'));broken=[];badanchors=[];fenceerrors=[]
    for path in markdown:
        text=path.read_text()
        if sum(line.startswith('```') for line in text.splitlines())%2:fenceerrors.append(str(path.relative_to(HERE)))
        for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)',text):
            target=target.strip('<>')
            if target.startswith(('http://','https://','mailto:')):continue
            local,_,anchor=unquote(target).partition('#')
            resolved=(path.parent/local) if local else path
            writing_this_report=args.write_report and resolved.resolve()==(HERE/'VALIDATION-REPORT.json').resolve()
            if not resolved.exists() and not writing_this_report:broken.append(f'{path.relative_to(HERE)}: {target}')
            elif anchor and re.fullmatch(r'rs\d{2}-t\d{3}',anchor) and f'id="{anchor}"' not in resolved.read_text():badanchors.append(target)
    check('local_markdown_links_exist',not broken,broken)
    check('scenario_anchors_exist',not badanchors,badanchors)
    check('markdown_fences_balanced',not fenceerrors,fenceerrors)
    check('no_unresolved_research_citation_tokens',all('cite' not in path.read_text() and 'filecite' not in path.read_text() for path in markdown))
    diagrams=strict_json(HERE/'DIAGRAM-VALIDATION.json')
    expected_catalog={f'FD-{p["id"]}':sha(p['mermaid'].encode()) for p in phases}
    expected_blocks={(str(path.relative_to(HERE)),i):sha(block.encode()) for path in markdown for i,block in enumerate(mermaid_blocks(path.read_text()),1)}
    reported_catalog={r['id']:r['sha256'] for r in diagrams['catalogue_diagrams']}
    reported_blocks={(r['path'],r['block']):r['sha256'] for r in diagrams['markdown_blocks']}
    check('diagram_syntax_report_matches_current_sources',diagrams['passed'] is True and diagrams['parser']=='mermaid' and reported_catalog==expected_catalog and len(diagrams['catalogue_diagrams'])==len(expected_catalog) and reported_blocks==expected_blocks and len(diagrams['markdown_blocks'])==len(expected_blocks) and all(r['syntax_valid'] is True for r in diagrams['catalogue_diagrams']+diagrams['markdown_blocks']))
    counts={'historical_baseline_snapshot_files':len(protected['files']),'category_folders':len({p['category'] for p in phases}),'supplemental_phases':len(phases),'production_profile_additions':len(production),'optional_extension_evaluation_research_phases':len(phases)-len(production),'work_packages':len(work),'planned_application_scenarios':len(cases),'phase_planning_files':len(phase_files),'distinct_flow_diagrams':len(expected_catalog),'mermaid_markdown_blocks':len(expected_blocks),'mistakes_files':len(list(HERE.rglob('mistakes_and_improvements.md'))),'application_tests_executed':0}
    report={'checked_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Supplemental planning consistency, diagram syntax-report freshness and protected-source preservation only; no application, infrastructure, legal or production test results.','passed':all(c['passed'] for c in checks),'checks':checks,'counts':counts,'scenario_category_counts':dict(sorted(Counter(c['category'] for c in cases).items())),'model_sha256':sha((HERE/'SUPPLEMENTAL-PLAN.json').read_bytes())}
    if args.write_report:(HERE/'VALIDATION-REPORT.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({'passed':report['passed'],'checks':len(checks),'failed':[c for c in checks if not c['passed']],'counts':counts},indent=2))
    return 0 if report['passed'] else 1


if __name__=='__main__':
    raise SystemExit(main())

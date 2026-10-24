#!/usr/bin/env python3
"""Render original-plan feature/work folders. Never run product tests."""
from __future__ import annotations
from pathlib import Path
import json
import os
import re

ROOT=Path(__file__).resolve().parents[2]
HERE=ROOT/'phased-plan'
DOCS=ROOT/'docs/implementation-plan'

def write(path,text):
    target=(ROOT/path).resolve()
    if not target.is_relative_to(HERE):raise ValueError('Original plan output escaped its own root')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(text.rstrip()+'\n')

def main():
    t=json.loads((DOCS/'PLAN-TRACKER.json').read_text())
    units=t['implementation_units'];ub={u['id']:u for u in units}
    phases={p['id']:p for p in t['phases']}
    work={w['id']:w for w in t['work_packages']}
    ownership=json.loads((HERE/'OWNERSHIP.json').read_text())
    assigned={a['scenario_id']:a for a in ownership['scenario_assignments']}
    cases=[c for name in t['scenario_catalogues'] for c in json.loads((DOCS/name).read_text())['cases']]
    if (t['status']!='planning_complete_implementation_not_started'
            or any(u['status']!='planned' or u['implementation_completed_at_utc'] for u in units)
            or any(w['status']!='planned' for w in work.values())
            or any(c['status']!='planned' for c in cases)):
        raise ValueError('Refuse to regenerate implementation progress')
    if list(HERE.rglob('mistakes_and_improvements.md')) or any(re.search(r'\[[xX]\]',p.read_text()) for p in HERE.rglob('checklist.md')):
        raise ValueError('Refuse to overwrite checked progress or lessons')
    catalogue=json.loads((DOCS/'FLOW-DIAGRAMS.json').read_text())
    catalogue['diagrams']=[d for d in catalogue['diagrams'] if not d['id'].startswith('FD-OG')]
    for u in units:
        path=ROOT/u['plan_path']
        link=lambda target:os.path.relpath(ROOT/target,path.parent)
        own=[work[wid] for wid in u['primary_work_package_ids']]
        owned_cases=[c for c in cases if assigned[c['id']]['primary_unit_id']==u['id']]
        support=[c for c in cases if u['id'] in assigned[c['id']]['supporting_unit_ids']]
        deps=sorted({dep for w in own for dep in w['dependencies'] if dep not in u['primary_work_package_ids']})
        dependent=sorted({w['id'] for w in work.values() if w['implementation_unit_id']!=u['id'] and set(w['dependencies'])&set(u['primary_work_package_ids'])})
        # This chart names the actual local packages and cross-unit inputs;
        # stable work dependencies remain the authoritative execution order.
        flow=['flowchart TD','    INPUT["Accepted prerequisite contracts and applicable fixtures"] --> READY{"Inputs, source rights and grants valid?"}', '    READY -->|No| BLOCK["Record affected gate blocked; continue independent work"]']
        ownids=set(u['primary_work_package_ids'])
        for w in own:
            node=w['id'].replace('-','_')
            flow.append(f'    {node}["{w["id"]}: {w["deliverable"].replace(chr(34),chr(39))}"]')
            local=[d for d in w['dependencies'] if d in ownids]
            if not local:flow.append(f'    READY -->|Yes| {node}')
            for d in local:flow.append(f'    {d.replace("-","_")} --> {node}')
        leaves=[w for w in own if not any(w['id'] in x['dependencies'] for x in own)]
        for w in leaves:flow.append(f'    {w["id"].replace("-","_")} --> CHECK["Run owned scenarios and participating regressions"]')
        flow+=['    CHECK --> PASS{"All applicable assertions have current evidence?"}','    PASS -->|No| REPAIR["Preserve failure and fix or record blocker"]','    REPAIR --> CHECK','    PASS -->|Yes| DONE["Close implementation unit and record observed lessons"]']
        mermaid='\n'.join(flow)
        catalogue['diagrams'].append({'id':'FD-'+u['id'],'title':u['name']+' ownership and acceptance','phase_ids':u['source_milestone_ids'],'mermaid':mermaid,'key_invariants':['One implementation owner per work package and scenario.','Acceptance uses actual current evidence; planning is not execution.','External rights, permissions and activation gates remain applicable.']})
        lines=[f'# {u["id"]} — {u["name"]}', '', f'**Type:** {u["organisation_kind"]}. **Scope:** {u["scope"]}. **Status:** planned; implementation not started. **Milestones:** {", ".join(u["source_milestone_ids"])}.', '', '## Outcome and ownership', '', 'This folder owns only the work packages in the table below. It is the canonical location for their implementation checklist, primary test procedures and eventual observed lessons. Other owners participate through the named contracts and scenario links; they do not create duplicate implementations.', '',u['boundary_note'] or 'Keep implementation within the existing architecture and shared contracts; folder separation does not require an additional deployable service.', '', '## Before starting or resuming', '', 'Read these three files, the shared specifications, the current tracker and actual lessons from completed prerequisite phases. Record current code/data/config/release versions, failed checks, active resources, external blockers and next safe action. Preserve existing data and releases; do not reset because of an action counter.', '', f'Read the [ownership/index contract]({link("phased-plan/README.md")}) and [machine-readable tracker]({link("docs/implementation-plan/PLAN-TRACKER.json")}). Folder order is organisational; the exact work-package graph determines execution order.', '', '## Detailed milestone guidance', '', 'The complete earlier design, acceptance guidance and test context remain available here. Those pages provide cross-feature context; this folder owns execution progress and the procedures below. Stable P IDs retain their milestone meaning.', '']
        lines += [f'- [{pid} — {phases[pid]["name"]}]({link(phases[pid]["plan_path"])})' for pid in u['source_milestone_ids']]
        lines+=['','## Ordered work and acceptance','','| Work ID | Deliverable and ordered work | Acceptance |','|---|---|---|']
        lines += [f'| {w["id"]} | {w["deliverable"]} | {w["acceptance"]} |' for w in own]
        lines+=['','## Exact dependencies','']
        lines += [f'- `{w["id"]}` depends on '+(', '.join('`'+d+'`' for d in w['dependencies']) or 'no earlier work package')+'.' for w in own]
        lines+=['','### Cross-folder prerequisites','']
        lines += [f'- `{wid}` — [{work[wid]["implementation_unit_id"]} / {work[wid]["deliverable"]}]({link(work[wid]["phase_plan_path"])})' for wid in deps] or ['- No cross-folder predecessor; external gates below still apply.']
        lines+=['','### Downstream consumers','']
        lines += [f'- `{wid}` — [{work[wid]["implementation_unit_id"]}]({link(work[wid]["phase_plan_path"])})' for wid in dependent] or ['- Milestone/final acceptance receives the completed evidence.']
        lines+=['','## External gates','']
        gates=sorted({g for w in own for g in w['external_gates']})
        lines += [f'- `{g}`: {t["external_gate_definitions"][g]}' for g in gates] or ['- Apply all relevant source, operator, identity and environment requirements in the shared specifications. No extra package-specific gate is asserted here.']
        lines+=['','Fixtures can support isolated engineering. They cannot establish real India data coverage, licence rights, deployment authority or production acceptance. Future extension folders remain outside core activation.','','## Flow diagram','','```mermaid',mermaid,'```','','## Validation and evidence','',f'This folder primarily owns **{len(owned_cases)}** scenario procedures in [validation.md](validation.md); **{len(support)}** other scenarios name it as a participating owner. Run every enumerated variant with independent fixtures/oracles, controlled clocks and barriers, real invocations and observed effects. The count is not the eventual number of test runs.', '', 'Use unit/property checks for pure logic, real dependency contract/integration tests for service behaviour, and browser, performance, recovery or security tests where the procedure requires them. L−1/L/L+1 and malformed, missing, denied, stale, concurrent, cancelled and failure cases are retained in the detailed procedures. A missing prerequisite produces a blocked result.', '', 'Record exact code/tool/data/config/workload/release identifiers, actor/context, command/actions, expected and actual results, UTC timestamps, raw artifact hashes and limitations. Preserve failed runs. Changed inputs invalidate affected proof; a document or planning validator cannot establish application acceptance.', '', '## Shared design and operations references','']
        for name,title in [('01-SOURCE-REVIEW.md','Source and requirements'),('02-ARCHITECTURE-AND-CONTRACTS.md','Architecture and API contracts'),('03-DATA-AND-GEOSPATIAL.md','Data and exact geographic rules'),('05-VERIFICATION-AND-OPERATIONS.md','Validation, observability, security and recovery'),('06-DECISIONS-RISKS-ESTIMATES.md','Decisions, milestones and original estimates'),('09-REQUESTED-FEATURE-CHECKLIST.md','Original requested features'),('11-TEST-STRATEGY-AND-FIXTURES.md','Independent test oracles and fixtures')]:
            lines.append(f'- [{title}]({link("docs/implementation-plan/"+name)})')
        lines+=['','## Recovery and closeout','','Follow the applicable milestone recovery and rollback guidance before deployment. Preserve immutable revisions, grants, compatible active releases and failed evidence. Record external limitations instead of inventing successful recovery.', '', 'Only after this implementation unit is actually implemented and its required validation is complete, create `mistakes_and_improvements.md` in this folder. Record observed mistakes/near misses, causes, impact, fixes, verification, prevention and evidence. If none occurred, state that honestly after completion. Do not pre-create speculative lessons. Milestone context pages do not get separate lessons files.']
        write(u['plan_path'],'\n'.join(lines))
        checklist=[f'# {u["id"]} — Implementation checklist','','**State:** planned; no application result is claimed.','','- [ ] Read the current folder, contracts, tracker and available completed-predecessor lessons.','- [ ] Resolve prerequisite contract, source/permission/environment gates and independent fixtures.','','## Work packages','']
        for w in own:checklist += [f'- [ ] **{w["id"]} — {w["deliverable"]}**',f'  - [ ] Acceptance: {w["acceptance"]}.','  - [ ] Retain actual invocation, versions, observed results and evidence.']
        checklist+=['','## Primary scenario execution','']
        checklist += [f'- [ ] `{c["id"]}` — {c["title"]}; execute all variants.' for c in owned_cases]
        checklist+=['','## Participating scenarios','', 'Coordinate the linked procedures in validation.md with their primary owners. Do not create a second test implementation or count one run twice.','','## Closeout','','- [ ] Review participating regressions, recovery and all applicable external gates.','- [ ] Preserve failures and record pass/fail/blocked truthfully.','- [ ] Update implementation progress and source milestone acceptance references.','- [ ] After actual whole-unit completion, record observed mistakes and improvements.']
        write(u['checklist_path'],'\n'.join(checklist))
        validation=[f'# {u["id"]} — Detailed validation','','**Execution status:** not run. All outcomes are expected future assertions.','','## Shared fixture and evidence requirements','','Use the shared fixture/oracle strategy and all explicit case preconditions. Freeze independent expected results and exact implementation/data/config/release/workload context. Execute every stated variant separately, including boundaries and adverse paths. Missing sources, capabilities or environments are blocked. Record actual effects and errors; a response status or screenshot alone is insufficient.','','## Work-package acceptance','','| Work ID | Required result | Execution |','|---|---|---|']
        validation += [f'| {w["id"]} | {w["acceptance"]} | Not run |' for w in own]
        validation+=['','## Primary scenario index','','| Case | Category | Participating work |','|---|---|---|']
        validation += [f'| [{c["id"]}](#{c["id"].lower()}) — {c["title"]} | {c["category"]} | {", ".join(c["work_package_ids"])} |' for c in owned_cases]
        validation+=['','## Reproducible procedures','']
        for c in owned_cases:
            validation += [f'<a id="{c["id"].lower()}"></a>',f'### {c["id"]} — {c["title"]}','','**Status:** planned / not run. '+f'**Category:** {c["category"]}. **Stable milestone:** {c["phase_id"]}. **Work:** {", ".join(c["work_package_ids"])}. **Coverage:** {", ".join(c["requirement_ids"]+c["requested_feature_ids"])}.','','**Preconditions**','']+[f'- {v}' for v in c['preconditions']]
            validation+=['','**Procedure**','']+[f'{i}. {v}' for i,v in enumerate(c['steps'],1)]
            validation+=['','**Observable pass assertions**','']+[f'- {v}' for v in c['expected']]
            validation+=['','**Planned evidence**','']+[f'- `{v}`' for v in c['evidence']]+['']
        validation+=['## Participating procedures owned elsewhere','']
        for c in support:
            owner=ub[assigned[c['id']]['primary_unit_id']]
            target=os.path.relpath(ROOT/owner['validation_path'],(ROOT/u['validation_path']).parent)+'#'+c['id'].lower()
            validation.append(f'- [{c["id"]} — {c["title"]}]({target}); primary owner `{owner["id"]}`. Coordinate inputs and evidence; execute once.')
        validation+=['','## Exit decision','','Every applicable primary assertion, participating contract and work-package gate needs current real evidence. Keep unrelated optional capabilities unactivated. Planning consistency and diagram syntax checks do not execute these scenarios or establish production readiness.']
        write(u['validation_path'],'\n'.join(validation))
    (DOCS/'FLOW-DIAGRAMS.json').write_text(json.dumps(catalogue,indent=2,ensure_ascii=False)+'\n')
    central=['# Intended flows and cross-component contracts','','**State:** planning only. 24 preserved milestone/global flows and 35 implementation-owner flows. Charts specify intended behaviour; syntax checking does not validate runtime or visual layout.','']
    for d in catalogue['diagrams']:
        central += [f'### {d["id"]} — {d["title"]}','','```mermaid',d['mermaid'],'```','']+[f'- {v}' for v in d['key_invariants']]+['']
    (DOCS/'10-FLOW-DIAGRAMS.md').write_text('\n'.join(central).rstrip()+'\n')
    print(json.dumps({'implementation_units_rendered':len(units),'unit_planning_files':len(units)*3,'primary_scenarios':len(cases),'catalogue_diagrams':len(catalogue['diagrams'])},indent=2))

if __name__=='__main__':main()

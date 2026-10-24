#!/usr/bin/env python3
"""Render only this supplemental planning package from its JSON source."""
from __future__ import annotations
from pathlib import Path
import json
import os
import re

HERE=Path(__file__).resolve().parents[1]
ROOT=HERE.parent


def write(path: str, text: str) -> None:
    target=(HERE/path).resolve()
    if not target.is_relative_to(HERE):
        raise ValueError('Refuse to write outside the supplemental folder')
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(text.rstrip()+'\n')


def main() -> None:
    model=json.loads((HERE/'SUPPLEMENTAL-PLAN.json').read_text())
    if (model['status']!='planned_implementation_not_started'
            or any(p['status']!='planned' or p['implementation_completed_at_utc'] is not None for p in model['phases'])
            or any(w['status']!='planned' for p in model['phases'] for w in p['work_packages'])
            or any(c['status']!='planned' for p in model['phases'] for c in p['scenarios'])
            or any(value!='planned' for p in model['phases'] for value in p['stage_status'].values())):
        raise ValueError('Refuse to regenerate over implementation progress; update active phase evidence in place')
    if list(HERE.rglob('mistakes_and_improvements.md')) or any(re.search(r'\[[xX]\]',f.read_text()) for f in HERE.rglob('checklist.md')):
        raise ValueError('Refuse to overwrite checked progress or completed-phase lessons')
    baseline=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
    baseline_work={w['id']:w for w in baseline['work_packages']}
    phases={p['id']:p for p in model['phases']}
    all_flows=[]
    metrics={
      'RS01':'Placement drift, unverified destinations, exception expiry and fenced activations.',
      'RS02':'Plan/apply failures, state-lock contention, drift, deployment health and recovery timings.',
      'RS03':'Verification failure classes, trust-policy revision, revoked identities and blocked promotions.',
      'RS04':'Collector lag/gaps, spool saturation, integrity failures, hold/expiry outcomes and retrieval duration.',
      'RS05':'Coverage validity, derivative error, shared-edge mismatches, build cost and seam-review failures.',
      'RS06':'Circle validation/coverage failures, derivation error, edit conflicts and geometry complexity.',
      'RS07':'Fix-quality rejection, match confidence, reroute frequency, cancellation and end-to-end reroute latency.',
      'RS08':'Per-corpus quality, index age, cancelled/stale queries, result latency and quota outcomes.',
      'RS09':'Method/size class, feasibility, objective, solver/matrix duration, cancellation and budget exhaustion.',
      'RS10':'Feed age, sequence lag/gaps, checkpoint retries, source/build compatibility and scratch usage.',
      'RS11':'Correctness/capability failures, graph build resources, query distributions and operating assumptions.',
      'RS12':'Oracle disagreement, seed, preprocessing/customisation/query timings and research resource bounds.',
      'RS13':'Codec revision, invalid-format/coverage class, vector pass rate and explicit activation state.',
      'RS14':'Mode-specific legality failures, unsupported options, profile revision and cold/warm latency.',
      'RS15':'Outside-detail findings, policy/coverage version, clipping precision, decode failures and build cost.',
    }
    recovery={
      'RS01':'Fence unverified/disallowed detailed-data paths, reconcile observed placement and existing security epoch, then reopen only admitted scopes.',
      'RS02':'Preserve protected state and acknowledged user data; reconcile partial applies and use a compatible app/release rollback rather than destructive reset.',
      'RS03':'Block untrusted execution; restore approved trust metadata or verified exact-digest offline bundles. Never recover by globally disabling verification.',
      'RS04':'Recover bounded spool/collector, verify event gaps and current holds/security policy before reopening log access. No fabricated complete timeline.',
      'RS05':'Retain canonical sources and prior derivative set. Revert only candidate display artefacts or use the measured full-geometry fallback.',
      'RS06':'Retain prior semantic revision and unsaved permitted draft; reject incomplete derivation rather than saving a false circle.',
      'RS07':'Pause guidance, stop tracking when requested, reject stale session generations and resume only with consent/current permitted context.',
      'RS08':'Disable the prefix capability or revert a compatible index while keeping core submit search usable.',
      'RS09':'Cancel bounded solving, retain original saved path and report explicit infeasibility/unavailability; never return an uncontrolled partial route as success.',
      'RS10':'Stop broken replication, preserve active release and adopt a verified full snapshot/checkpoint when continuity cannot be established.',
      'RS11':'Preserve raw failed measurements, reset only disposable experiment state and retain the production engine unchanged.',
      'RS12':'Preserve failing seed/oracle evidence and terminate isolated research workers; no production algorithm switch.',
      'RS13':'Disable only DIGIPIN capability and keep ordinary coordinates, six-digit PINs and map/search functions independent.',
      'RS14':'Revert or disable the affected profile/capability without silently substituting another vehicle mode.',
      'RS15':'Reject incompatible tile candidates and retain a permitted prior detailed release; no canonical-source alteration to hide display defects.',
    }
    for p in model['phases']:
        pid=p['id']; folder=p['directory']
        link=lambda target:os.path.relpath(target,(HERE/p['plan_path']).parent)
        references=[]
        for reference in p['baseline_references']:
            wid=reference['baseline_work_package_id'];base=baseline_work[wid]
            references.append(f'- `{wid}` — **{reference["relationship_type"]}**; [original owner {base["implementation_unit_id"]}]({link(ROOT/base["phase_plan_path"])}). {reference["note"]}')
        source=', '.join(f'{a}–{b}' if a!=b else str(a) for a,b in p['report_line_ranges'])
        incoming=[e for e in model['stage_dependencies'] if e['to'].split(':')[0]==pid]
        deps='; '.join(f'`{e["from"]}` → `{e["to"]}` ({e["condition"]})' for e in incoming)
        plan=[f'# Supplemental Phase {p["number"]} — {p["name"]}', '',
          f'**ID:** `{pid}`. **Priority:** `{p["priority"]}`. **Classification:** `{p["classification"]}`. **Status:** planned; implementation not started.', '',
          '## 1. Objective and outcome','',p['missing_or_incomplete'],'',
          '## 2. Scope and activation boundary','',p['required_when'],'',
          'This is an additional feature/contract plan. It does not rewrite or silently widen the preserved baseline. Optional features remain unactivated until their own evidence and scope gates pass.','',
          '## 3. Existing coverage and source evidence','',f'**Research report lines:** {source}. [Report]({link(ROOT/"maps-deep-research-report.md")}).', '',p['existing_coverage'],'',
          f'Read the [comparison audit]({link(HERE/"REPORT-COMPARISON.md")}) and [priority/index contract]({link(HERE/"README.md")}). Source recommendations are planning inputs, not deployment instructions.','',
          '## 4. Prerequisites and decision gates','',f'**Stage dependencies:** {deps}', '',f'Read the [stage/ownership contract]({link(HERE/"DEPENDENCIES-AND-OWNERSHIP.md")}). Design, implementation and acceptance are separate states. A late acceptance consumer is not a completed predecessor required to start local work.', '',*references,'',
          'The references identify integration work, not a claim that it is implemented. Resolve contracts early alongside those work packages; numeric folder order is not execution order. Deployment uses a separate combined gate in the supplement README. Conditional edges require an explicit applicability decision: unknown blocks acceptance; not applicable needs evidence, and does not mean the predecessor was implemented.','',
          '## 5. Decisions and normative implementation contracts','',
        ]
        plan += [f'{i}. {value}' for i,value in enumerate(p['contracts'],1)]
        plan += ['', '## 6. Components and ownership','',
          'Reuse the owning baseline services, workers and repository boundaries named above. Keep grants, source ledger, graph construction, release manifests and domain state with their original owners. Add the smallest focused module/adapter needed for this feature; no extra mandatory microservice or cloud product follows from creating this phase. The implementation owner must name the code/config/data migrations and interfaces before starting.','',
          '## 7. Ordered work packages','', '| ID | Deliverable | Acceptance |','|---|---|---|']
        plan += [f'| {w["id"]} | {w["deliverable"]} | {w["acceptance"]} |' for w in p['work_packages']]
        plan += ['', 'Work packages proceed in table order unless a recorded dependency allows parallel implementation; required feature acceptance is last. No checklist item is a completed implementation result.','',
          '## 8. Flow diagram','',f'**FD-{pid}.** The chart describes intended behaviour, including failure paths.', '', '```mermaid',p['mermaid'],'```','',
          '## 9. Completion checklist','', 'Use [checklist.md](checklist.md) for implementation and evidence progress. All items start unchecked.','',
          '## 10. Exact fixtures and test procedures','', f'Use the {len(p["scenarios"])} stable `{pid}-Tnnn` procedures in [validation.md](validation.md), including every stated variant. The JSON source is [SUPPLEMENTAL-PLAN.json]({link(HERE/"SUPPLEMENTAL-PLAN.json")}).','',
          '## 11. Test classes and independent oracles','',
          'Implement unit/property tests for pure logic and admission boundaries, contract/integration tests with actual dependencies, and browser/performance/recovery tests where the case requires them. Freeze independent input/output fixtures and failing seeds. Do not derive the expected answer using the production helper under test.','',
          '## 12. Performance and quality gates','',
          'Freeze concrete byte/count/time/resource limits and L−1/L/L+1 behaviour before acceptance. Report quoted numerical report targets separately from measured results. Correctness, access control and source/rights gates cannot be weakened to hit latency. A source or environment not supplied remains blocked.','',
          '## 13. Negative and concurrency obligations','',
          'Run the explicit malformed, unauthorised, stale, concurrent, cancellation and failure variants in validation.md. Use controlled clocks/barriers/crash points; preserve actual state/effects, not only HTTP status or a screenshot.','',
          '## 14. Observability','',metrics[pid], '',
          'Use bounded metric dimensions and redacted audit references. Do not put raw coordinates, user content, arbitrary field names or credentials in metric labels or routine logs.','',
          '## 15. Deployment, rollback and recovery','',recovery[pid], '',
          'Actual deployment requires a concrete reviewed target, credentials and authority. Local fixtures do not establish production or India-source acceptance.','',
          '## 16. Evidence and go/no-go decision','',
          f'Each run stores expected/actual status, command, code/tool/data/config/release IDs, actor/context, UTC time, raw artefact hashes and limitations under `evidence/{pid}/`. Mark pass/fail/blocked honestly and preserve failed runs. The phase passes only when all applicable work-package and scenario gates pass with real evidence.','',
          '## 17. Risks and unresolved inputs','',
          'The main unresolved risks are the stated capability/source/version assumptions, interaction with the existing permission/release contracts, and the adopted resource/quality budgets. Record the exact owner and affected gate for any missing prerequisite; continue independent work without fabricating a pass.','',
          '## 18. Effort and parallelism','',
          f'Rough work envelope: {p["effort_engineer_weeks"][0]}–{p["effort_engineer_weeks"][1]} engineer-weeks for this feature, including tests/review. This is an uncertain planning envelope, not a calendar promise. It overlaps existing work and must not be mechanically added to the unchanged baseline estimate. Optional phase envelopes are not committed first-release scope.','',
          'Parallel work may prepare isolated fixtures, contracts and UI/config modules after their interfaces are fixed. Activation still waits for all required dependencies and evidence.','',
          '## 19. Downstream entry and resume state','',
          'Before starting or resuming, read these three phase files, the supplement tracker/audit, owning baseline files and actual lessons from completed prerequisite phases. Record current work, failed checks, versions/releases, external blockers and next safe action. Preserve existing user data and active releases; never reset because of an action counter.','',
          '## 20. Actual completion and lessons lifecycle','',
          'Create `mistakes_and_improvements.md` only after this entire phase is actually implemented and its required validation completes. Record observed mistakes/near misses, causes, impact, fixes, verification, prevention and evidence. If none were observed, say so honestly at completion. Do not pre-create speculative mistakes files. Later phases read the actual completed-phase lessons.']
        write(p['plan_path'],'\n'.join(plan))
        checklist=[f'# {pid} — Implementation checklist','', '**State:** planned; every application check is not run.','',
          '- [ ] Read report comparison, this phase contract and owning baseline work.','- [ ] Read actual available completed-predecessor lessons; do not invent absent files.','- [ ] Freeze fixture oracles, limits, versions and the capability activation boundary.','', '## Work packages','']
        for w in p['work_packages']:
            checklist += [f'- [ ] **{w["id"]} — {w["deliverable"]}**',f'  - [ ] Acceptance: {w["acceptance"]}.', '  - [ ] Record actual implementation and evidence; preserve failures.']
        checklist += ['', '## Scenario execution','']
        checklist += [f'- [ ] `{c["id"]}` — {c["title"]}; execute all stated variants.' for c in p['scenarios']]
        checklist += ['', '## Closeout','', '- [ ] Re-run impacted baseline geographic/ACL/release regressions against actual code.','- [ ] Record pass/fail/blocked results and every external limitation.','- [ ] Decide feature activation with the applicable combined acceptance gate.','- [ ] Only after actual whole-phase completion, create its observed mistakes/lessons file and update progress.']
        write(p['checklist_path'],'\n'.join(checklist))
        validation=[f'# {pid} — Detailed validation plan','', '**Execution status:** not run. All cases specify expected future outcomes.','',
          '## Shared fixture and evidence contract','',
          'Use isolated authorised test environments. Every case requires an actual implementation/invocation, versioned fixture inputs and an independent expected oracle. A missing source, command, capability or environment is blocked, never a passing result. Execute all enumerated variants and limit/time boundaries separately.','',
          'Evidence manifests record exact code/tool/data/config/release IDs, command/actions, actor/context, expected/actual result, UTC timestamps, pass/fail/blocked, raw artefact hashes and limitations. Tests do not authorise external messages, cloud apply or production deployment.','',
          '## Work-package acceptance','', '| ID | Required result | Execution |','|---|---|---|']
        validation += [f'| {w["id"]} | {w["acceptance"]} | Not run |' for w in p['work_packages']]
        validation += ['', '## Scenario index','', '| Case | Category | Work packages |','|---|---|---|']
        validation += [f'| [{c["id"]}](#{c["id"].lower()}) — {c["title"]} | {c["category"]} | {", ".join(c["work_package_ids"])} |' for c in p['scenarios']]
        validation += ['', '## Reproducible procedures','']
        for c in p['scenarios']:
            validation += [f'<a id="{c["id"].lower()}"></a>',f'### {c["id"]} — {c["title"]}','', f'**Category:** {c["category"]}. **Work:** {", ".join(c["work_package_ids"])}. **Result:** planned / not run.','', '**Preconditions**','']
            validation += [f'- {v}' for v in c['preconditions']]
            validation += ['', '**Actions**',''] + [f'{i}. {v}' for i,v in enumerate(c['steps'],1)]
            validation += ['', '**Observable pass assertions**',''] + [f'- {v}' for v in c['expected']]
            validation += ['', '**Planned evidence**',''] + [f'- `{v}`' for v in c['evidence']] + ['']
        validation += ['## Exit decision','', 'All applicable assertions and work-package gates need real passing evidence. Optional features can remain explicitly unactivated. Do not call the platform or this feature production-ready because this document or the plan-validator report exists.']
        write(p['validation_path'],'\n'.join(validation))
        all_flows += [f'## FD-{pid} — {p["name"]}','',f'[Phase plan]({p["plan_path"]})','', '```mermaid',p['mermaid'],'```','']
    write('FLOW-DIAGRAMS.md','# Supplemental flow diagrams\n\n**State:** intended flows only; no runtime or layout claim.\n\n'+'\n'.join(all_flows))
    print(json.dumps({'phases_rendered':len(phases),'phase_files':len(phases)*3,'planned_scenarios':sum(len(p['scenarios']) for p in phases.values())},indent=2))


if __name__=='__main__':
    main()

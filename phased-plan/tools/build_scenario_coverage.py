#!/usr/bin/env python3
"""Build a traceability index of planned scenarios; never execute product tests."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "implementation-plan"


def main() -> None:
    tracker_path = DOCS / "PLAN-TRACKER.json"
    tracker = json.loads(tracker_path.read_text())
    inputs = [tracker_path] + [DOCS / name for name in tracker["scenario_catalogues"]]
    cases = [case for path in inputs[1:] for case in json.loads(path.read_text())["cases"]]
    phases = {phase["id"]: phase for phase in tracker["phases"]}
    units = {unit["id"]: unit for unit in tracker["implementation_units"]}
    ownership_path = ROOT / tracker["scenario_ownership_path"]
    inputs.append(ownership_path)
    ownership = json.loads(ownership_path.read_text())
    primary_owners = {row["scenario_id"]: row["primary_unit_id"] for row in ownership["scenario_assignments"]}
    execution_path = ROOT / tracker.get('execution_state_path', 'execution/STATE.json')
    execution = json.loads(execution_path.read_text()) if execution_path.is_file() else None
    if execution: inputs.append(execution_path)
    core_work = {work["id"] for work in tracker["work_packages"] if phases[work["phase_id"]]["scope"] == "core"}
    work_by = {work["id"]: work for work in tracker["work_packages"]}
    requirements = {row["id"]: row["description"] for row in tracker["requirements"]}
    requested = {row["id"]: row["feature"] for row in tracker["requested_feature_items"]}

    def mapped(field: str, identifiers: dict) -> dict:
        return {identifier: sorted(case["id"] for case in cases if identifier in case[field]) for identifier in identifiers}

    requirement_map = mapped("requirement_ids", requirements)
    feature_map = mapped("requested_feature_ids", requested)
    work_map = mapped("work_package_ids", work_by)
    functional_feature_map = {identifier: sorted(case["id"] for case in cases if identifier in case["requested_feature_ids"] and case["phase_id"] not in {"P00", "P15"}) for identifier in requested}
    owner_work_map = {identifier: sorted(case["id"] for case in cases if identifier in case["work_package_ids"] and case["phase_id"] == work["phase_id"] and not case["id"].startswith("XC-")) for identifier, work in work_by.items()}

    def closure(identifier: str, seen: set | None = None) -> set:
        seen = set() if seen is None else seen
        if identifier in seen:
            return seen
        seen.add(identifier)
        for dependency in work_by[identifier]["dependencies"]:
            closure(dependency, seen)
        return seen

    final_closure = closure("P15-W06")
    gaps = {
        "requirements_without_scenarios": [key for key, value in requirement_map.items() if not value],
        "requested_features_without_scenarios": [key for key, value in feature_map.items() if not value],
        "requested_features_without_non_audit_scenarios": [key for key, value in functional_feature_map.items() if not value],
        "work_packages_without_scenarios": [key for key, value in work_map.items() if not value],
        "work_packages_without_owner_phase_scenarios": [key for key, value in owner_work_map.items() if not value],
        "core_work_outside_final_acceptance_closure": sorted(core_work - final_closure),
    }
    counts_by_phase = {identifier: dict(sorted(Counter(case["category"] for case in cases if case["phase_id"] == identifier).items())) for identifier in phases}
    report = {
        "schema_version": 1,
        "document_revision": tracker["document_revision"],
        "scope": "Planned scenario linkage and dependency closure only. Not product-test execution, assertion sufficiency or production acceptance.",
        "all_scenarios_status": "planned",
        "status_semantics": "Scenario catalogues preserve stable procedure definitions; actual execution is recorded separately in the main execution state.",
        "execution_summary": {"passed_contract_scenarios": sum(row['status']=='passed' and row['scope']=='engineering_contract' for row in execution['scenarios'].values()) if execution else 0,
                              "application_service_tests_executed": execution['application_service_tests_executed'] if execution else 0,
                              "execution_state_path": str(execution_path.relative_to(ROOT)) if execution else None},
        "application_tests_executed": 0,
        "source_sha256": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in inputs},
        "counts": {"requirements": len(requirements), "requested_feature_items": len(requested), "work_packages": len(work_by), "core_work_packages": len(core_work), "phases": len(phases), "implementation_units": len(units), "planned_scenarios": len(cases), "core_scenarios": sum(case["applicability"] == "core" for case in cases), "future_scenarios": sum(case["applicability"] == "future_extension" for case in cases), "crosscutting_scenarios": sum(case["id"].startswith("XC-") for case in cases)},
        "scenario_primary_owners": primary_owners,
        "implementation_unit_scenarios": {uid: sorted(cid for cid, owner in primary_owners.items() if owner == uid) for uid in units},
        "category_counts": dict(sorted(Counter(case["category"] for case in cases).items())),
        "phase_category_counts": counts_by_phase,
        "requirement_scenarios": requirement_map,
        "requested_feature_scenarios": feature_map,
        "non_audit_requested_feature_scenarios": functional_feature_map,
        "work_package_scenarios": work_map,
        "owner_phase_work_package_scenarios": owner_work_map,
        "final_core_acceptance_closure": sorted(final_closure),
        "gaps": gaps,
        "no_linkage_gaps": not any(gaps.values()),
    }
    (DOCS / "SCENARIO-COVERAGE.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")

    by_case = {case["id"]: case for case in cases}

    def case_link(identifier: str) -> str:
        case = by_case[identifier]
        path = "../../" + units[primary_owners[identifier]]["validation_path"]
        return f"[{identifier}]({path}#{identifier.lower()})"

    def sample(identifiers: list[str], limit: int = 8) -> str:
        result = ", ".join(case_link(identifier) for identifier in identifiers[:limit]) or "**UNMAPPED**"
        if len(identifiers) > limit:
            result += f"; +{len(identifiers) - limit} in full JSON map"
        return result

    lines = [
        "# Planned test-scenario coverage and cross-service procedures",
        "",
        f"**Revision:** {tracker['document_revision']}, 19 October 2026. **Procedure definitions:** {len(cases)}. **Execution:** {report['execution_summary']['passed_contract_scenarios']} engineering-contract cases passed; {report['execution_summary']['application_service_tests_executed']} application service tests executed. Actual execution is recorded separately from the stable procedure catalogues.",
        "",
        "This generated index connects identified requirements, source requests and work packages to their detailed test procedures. A non-empty mapping establishes traceability; it does not prove that the assertions are sufficient or that the product passes. Read the individual phase validation files and the [fixture/oracle strategy](11-TEST-STRATEGY-AND-FIXTURES.md) before implementation.",
        "",
        "Regenerate with `python3 phased-plan/tools/build_scenario_coverage.py`. The [complete machine-readable coverage map](SCENARIO-COVERAGE.json) includes every linked case and input checksum. Tables abbreviate long lists after eight links; the JSON map is complete. Future country/imagery cases remain separate from core launch acceptance.",
        "",
        "## Coverage totals",
        "",
        "| Item | Planned count |",
        "|---|---|",
    ]
    lines += [f"| {key.replace('_', ' ')} | {value} |" for key, value in report["counts"].items()]
    lines += [f"| Passed engineering-contract cases | {report['execution_summary']['passed_contract_scenarios']} |", f"| Application service tests executed | {report['execution_summary']['application_service_tests_executed']} |", "", "## Scenarios by phase", "", "Cross-service XC scenarios belong to P15 for final integration execution and also reference their participating work packages. Each scenario with multiple stated variants requires a run per variant; the scenario count is not the eventual test-run count.", "", "| Phase | Scope | Cases | Category partitions | Detailed procedures |", "|---|---|---|---|---|"]
    for identifier, phase in phases.items():
        counts = counts_by_phase[identifier]
        links = ', '.join(f'[{uid}](../../{units[uid]["validation_path"]})' for uid in phase['implementation_unit_ids'])
        lines.append(f"| {identifier} / milestone {phase['display_phase']} | {phase['scope']} | {sum(counts.values())} | {', '.join(f'{name}: {count}' for name, count in counts.items())} | {links} |")
    lines += ["", "## Requirements R01–R37", "", "| Requirement | Description | Cases | Sample links |", "|---|---|---|---|"]
    lines += [f"| {identifier} | {description.replace('|', '/')} | {len(requirement_map[identifier])} | {sample(requirement_map[identifier])} |" for identifier, description in requirements.items()]
    lines += ["", "## Requested features U01–U52", "", "The non-audit column excludes P00 scope review and P15 final audit/integration cases. This prevents a generic completeness-audit case, tagged with every feature, from hiding the absence of feature-specific test coverage. Recommendations remain separately identified in the source checklist and hosting audit.", "", "| Request | Feature | All cases / non-audit cases | Non-audit sample links |", "|---|---|---|---|"]
    lines += [f"| {identifier} | {description.replace('|', '/')} | {len(feature_map[identifier])} / {len(functional_feature_map[identifier])} | {sample(functional_feature_map[identifier])} |" for identifier, description in requested.items()]
    lines += ["", "## Work packages and owner-phase coverage", "", "Every work package must have at least one case in its own phase, in addition to any cross-service cases. Final core P15-W06 dependency closure is checked independently: every core work package must be an ancestor or the final package itself. A case link never overrides a missing dependency or failed external gate.", "", "| Work package | Deliverable | All cases / owner-phase cases | Owner-phase sample links |", "|---|---|---|---|"]
    lines += [f"| {identifier} | {work['deliverable'].replace('|', '/')} | {len(work_map[identifier])} / {len(owner_work_map[identifier])} | {sample(owner_work_map[identifier])} |" for identifier, work in work_by.items()]
    lines += ["", "## Linkage gaps", "", "No known unmapped R/U/work-package or final core dependency-closure gaps remain in this snapshot." if not any(gaps.values()) else "**Gaps remain:** " + json.dumps(gaps), "", "This statement concerns the enumerated plan. It cannot certify unobserved real data, engine behaviour, legal/source rights, hardware capacity, external integrations or all possible future defects.", "", "## Cross-service scenario index", "", "These cases deliberately combine domains that unit tests can miss. Execute them against real participating services, with deterministic barriers/crash points rather than unreliable sleeps. All current outcomes below are expected assertions, not observed results.", "", "| Scenario | Category | Participating work packages |", "|---|---|---|"]
    cross = [case for case in cases if case["id"].startswith("XC-")]
    lines += [f"| [{case['id']}](#{case['id'].lower()}) — {case['title']} | {case['category']} | {', '.join(case['work_package_ids'])} |" for case in cross]
    lines += ["", "## Detailed cross-service procedures", ""]
    for case in cross:
        lines += [f"<a id=\"{case['id'].lower()}\"></a>", f"### {case['id']} — {case['title']}", "", f"**Status:** planned / not run. **Category:** {case['category']}. **Coverage:** {', '.join(case['requirement_ids'])}; {', '.join(case['requested_feature_ids'])}; {', '.join(case['work_package_ids'])}.", "", "**Preconditions**", ""]
        lines += [f"- {value}" for value in case["preconditions"]]
        lines += ["", "**Procedure**", ""] + [f"{i}. {value}" for i, value in enumerate(case["steps"], 1)]
        lines += ["", "**Observable pass assertions**", ""] + [f"- {value}" for value in case["expected"]]
        lines += ["", "**Planned evidence**", ""] + [f"- `{value}`" for value in case["evidence"]] + [""]
    (DOCS / "TEST-SCENARIO-COVERAGE.md").write_text("\n".join(lines).rstrip() + "\n")
    print(json.dumps({"counts": report["counts"], "gaps": gaps, "application_tests_executed": 0}, indent=2))


if __name__ == "__main__":
    main()

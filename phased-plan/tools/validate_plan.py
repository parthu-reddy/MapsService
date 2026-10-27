#!/usr/bin/env python3
"""Validate planning artefacts only; this does not test the maps application."""

from __future__ import annotations

import argparse
from collections import Counter
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "implementation-plan"
EXPECTED_INPUTS = {
    "Self-Hosted Maps Server Prompt.md": "ef72a08b1a05a71d391ed4e639a899b2c20db3de952c839b4a9488d13b90ca4b",
    "maps-deep-research-report.md": "d2f5871126b822207b99dfe619fd36a7ffa4165cc9307f3b0fc1f959cf15ce82",
}
EXPECTED_REQUIREMENTS = 37
EXPECTED_REQUESTED_ITEMS = 52
EXPECTED_PHASES = 18
EXPECTED_PACKAGES = 104
EXPECTED_CORE_PACKAGES = 96
EXPECTED_DIAGRAMS = 59
EXPECTED_UNITS = 35
SCENARIO_FILES = (
    "SCENARIOS-FOUNDATION.json", "SCENARIOS-DOMAINS.json", "SCENARIOS-CROSSCUTTING.json",
)


def strict_json(path: Path) -> object:
    """Reject ambiguous duplicate keys and non-JSON numeric constants."""
    def pairs(items: list[tuple[str, object]]) -> dict:
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    def invalid_constant(value: str) -> None:
        raise ValueError(f"Invalid JSON constant: {value}")

    return json.loads(path.read_text(), object_pairs_hook=pairs, parse_constant=invalid_constant)


def strings(value: object, *, empty: bool = False) -> bool:
    return (isinstance(value, list) and (empty or bool(value))
            and all(isinstance(item, str) and item.strip() for item in value)
            and len(value) == len(set(value)))


def mermaid_blocks(text: str) -> list[str]:
    return re.findall(r"```mermaid\n(.*?)\n```", text, re.S)


def planning_markdown(directory: Path) -> list[Path]:
    """Uploads are data, not planning documents; do not traverse/read them."""
    found=[]
    for current,dirs,files in os.walk(directory):
        if Path(current).name=='HumanResponsibility':
            dirs[:]=[name for name in dirs if name!='resources']
        found.extend(Path(current)/name for name in files if name.endswith('.md'))
    return found


def lesson_lifecycle_issue(phase: dict, exists: bool) -> str | None:
    completed = bool(phase.get("implementation_completed_at_utc")) or phase["status"] in {
        "implementation_complete", "complete", "locally_verified", "staging_accepted", "production_validated"}
    if exists and not completed:
        return "premature"
    if completed and not exists:
        return "missing_after_completion"
    return None


def primary_procedure_matches(case: dict, text: str, tracker: dict) -> bool:
    """Keep active procedures exact; recognise the authorised physical-only stub."""
    excluded = tracker.get("acceptance_scope_overrides", {}).get("excluded_scenarios", {})
    if case["id"] in excluded:
        return (case["id"] == "P14-T015"
                and f'### {case["id"]} — Separate final device testing' in text
                and "excluded from active plan and acceptance" in text
                and "no pass claimed" in text
                and "../../../docs/testing/PHYSICAL-DEVICE-FINAL-CHECKLIST.md" in text)
    return (text.count(f'### {case["id"]} — {case["title"]}') == 1
            and all(value in text for field in ["preconditions", "steps", "expected", "evidence"]
                    for value in case[field]))


def validate_scenarios(tracker: dict, phase_by: dict, package_by: dict,
                       requirements: set[str], requested: set[str], check) -> dict:
    required_fields = {
        "id", "phase_id", "title", "category", "requirement_ids", "requested_feature_ids",
        "work_package_ids", "preconditions", "steps", "expected", "evidence", "status", "applicability",
    }
    categories = {"boundary", "compatibility", "concurrency", "data_quality", "happy_path",
                  "negative", "performance", "recovery", "security"}
    statuses = {"planned", "not_run", "in_progress", "passed", "failed", "blocked", "excluded"}
    planning = tracker["status"] == "planning_complete_implementation_not_started"
    cases, schema_errors, ref_errors, status_errors, id_errors, evidence_errors = [], [], [], [], [], []
    check("scenario_catalogue_files_exact", {p.name for p in DOCS.glob("SCENARIOS*.json")} == set(SCENARIO_FILES))
    for filename in SCENARIO_FILES:
        try:
            document = strict_json(DOCS / filename)
        except (OSError, ValueError) as exc:
            schema_errors.append(f"{filename}: {exc}")
            continue
        if (not isinstance(document, dict) or set(document) != {"schema_version", "scope", "cases"}
                or type(document.get("schema_version")) is not int or document["schema_version"] != 1
                or not isinstance(document.get("scope"), str) or not document["scope"].strip()
                or not isinstance(document.get("cases"), list)):
            schema_errors.append(f"{filename}: invalid catalogue envelope")
            continue
        for index, case in enumerate(document["cases"], 1):
            label = f"{filename}:{index}"
            if not isinstance(case, dict):
                schema_errors.append(f"{label}: case must be an object")
                continue
            cid = case.get("id", label)
            scalar_fields = ["id", "phase_id", "title", "category", "status", "applicability"]
            if (set(case) != required_fields
                    or any(not isinstance(case.get(key), str) or not case[key].strip() for key in scalar_fields)
                    or any(not strings(case.get(key)) for key in ["requirement_ids", "work_package_ids", "preconditions", "steps", "expected", "evidence"])
                    or not strings(case.get("requested_feature_ids"), empty=True)
                    or case.get("category") not in categories):
                schema_errors.append(f"{cid}: invalid fields, types, empty values or duplicate list entries")
                continue
            cases.append(case)
            pid = case["phase_id"]
            match = re.fullmatch(r"(P\d{2}|XC)-T(\d{3})", cid)
            if (not match or int(match[2]) == 0 or pid not in phase_by
                    or (match[1] != "XC" and match[1] != pid)
                    or (match[1] == "XC" and (pid != "P15" or filename != "SCENARIOS-CROSSCUTTING.json"))
                    or (filename == "SCENARIOS-CROSSCUTTING.json" and match[1] != "XC")
                    or (filename == "SCENARIOS-FOUNDATION.json" and pid not in {f"P{i:02d}" for i in range(9)})
                    or (filename == "SCENARIOS-DOMAINS.json" and pid not in {f"P{i:02d}" for i in range(9, 18)})):
                id_errors.append(cid)
            if case["status"] not in statuses or (planning and case["status"] != "planned"):
                status_errors.append(cid)
            expected_scope = phase_by.get(pid, {}).get("scope")
            if case["applicability"] != expected_scope:
                ref_errors.append(f"{cid}: applicability differs from owning phase")
            for key, valid in [("requirement_ids", requirements), ("requested_feature_ids", requested), ("work_package_ids", set(package_by))]:
                ref_errors.extend(f"{cid}: unknown {key} {value}" for value in case[key] if value not in valid)
            if not any(package_by.get(wid, {}).get("phase_id") == pid for wid in case["work_package_ids"]):
                ref_errors.append(f"{cid}: no work package in its owning phase")
            for value in case["evidence"]:
                local = value.removeprefix("Planned: ")
                if not local.startswith("evidence/") or ".." in Path(local).parts or Path(local).is_absolute():
                    evidence_errors.append(f"{cid}: {value}")

    ids = [case["id"] for case in cases]
    check("scenario_schema_strict", not schema_errors, schema_errors)
    check("scenario_ids_unique_and_owner", bool(ids) and len(ids) == len(set(ids)) and not id_errors,
          {"count": len(ids), "invalid_ids": id_errors, "duplicates": sorted({cid for cid in ids if ids.count(cid) > 1})})
    phase_counts = {pid: sum(c["phase_id"] == pid and not c["id"].startswith("XC-") for c in cases) for pid in phase_by}
    check("each_phase_has_at_least_twelve_owned_scenarios", all(count >= 12 for count in phase_counts.values()), phase_counts)
    check("scenario_status_matches_planning_or_execution_stage", not status_errors, status_errors)
    check("scenario_references_and_applicability_valid", not ref_errors, ref_errors)
    check("scenario_evidence_targets_safe", not evidence_errors, evidence_errors)
    owner_covered = {wid for case in cases if not case["id"].startswith("XC-") for wid in case["work_package_ids"]
                     if package_by.get(wid, {}).get("phase_id") == case["phase_id"]}
    check("every_work_package_has_owner_phase_scenario", owner_covered == set(package_by), sorted(set(package_by) - owner_covered))
    non_audit_covered = {uid for case in cases if case["phase_id"] not in {"P00", "P15"}
                         and not case["id"].startswith("XC-") for uid in case["requested_feature_ids"]}
    check("every_requested_item_has_non_audit_scenario", non_audit_covered == requested, sorted(requested - non_audit_covered))
    req_covered = {rid for case in cases for rid in case["requirement_ids"]}
    check("every_requirement_has_scenario", req_covered == requirements, sorted(requirements - req_covered))
    units = {unit['id']: unit for unit in tracker['implementation_units']}
    ownership = strict_json(ROOT / tracker['scenario_ownership_path'])
    assignments = {row['scenario_id']: row for row in ownership['scenario_assignments']}
    check('all_scenarios_have_one_primary_implementation_owner', len(assignments) == len(ownership['scenario_assignments']) == len(cases)
          and set(assignments) == set(ids) and all(row['primary_unit_id'] in units and all(uid in units and uid != row['primary_unit_id'] for uid in row['supporting_unit_ids']) for row in assignments.values()))
    original_hashes = ownership['original_scenario_sha256']
    by_case = {case['id']: case for case in cases}
    check('all_543_original_scenario_bodies_preserved', len(original_hashes) == 543 and all(cid in by_case and hashlib.sha256(json.dumps(by_case[cid], sort_keys=True, ensure_ascii=False).encode()).hexdigest() == digest for cid, digest in original_hashes.items()))
    check('scenario_owner_hashes_current', all(cid in by_case and hashlib.sha256(json.dumps(by_case[cid], sort_keys=True, ensure_ascii=False).encode()).hexdigest() == row['scenario_sha256'] for cid, row in assignments.items()))
    check('scenario_participating_owners_match_work_contracts', all(
        {row['primary_unit_id'], *row['supporting_unit_ids']} == {package_by[wid]['implementation_unit_id'] for wid in by_case[cid]['work_package_ids']}
        and row['work_package_ids'] == by_case[cid]['work_package_ids'] for cid, row in assignments.items() if cid in by_case))
    missing_local, unknown_local = [], []
    for case in cases:
        if case['id'] not in assignments or assignments[case['id']]['primary_unit_id'] not in units:
            continue
        path = ROOT / units[assignments[case['id']]['primary_unit_id']]['validation_path']
        if not path.is_file() or not re.search(r"(?<![A-Z0-9-])" + re.escape(case["id"]) + r"(?![A-Z0-9-])", path.read_text()):
            missing_local.append(f"{case['id']}: {path.relative_to(ROOT)}")
        elif not primary_procedure_matches(case, path.read_text(), tracker):
            missing_local.append(f'{case["id"]}: full primary procedure does not match catalogue')
    check("scenario_ids_present_in_own_validation_or_crosscutting_index", not missing_local, missing_local)
    by_id = {case["id"]: case for case in cases}
    for uid, unit in units.items():
        path = ROOT / unit["validation_path"]
        if path.is_file():
            for cid in set(re.findall(r"\b(?:P\d{2}|XC)-T\d{3}\b", path.read_text())):
                if cid not in by_id or cid not in assignments or uid not in [assignments[cid]['primary_unit_id'], *assignments[cid]['supporting_unit_ids']]:
                    unknown_local.append(f"{path.relative_to(ROOT)}: {cid}")
    check("phase_validation_scenario_references_exist_and_match_owner", not unknown_local, unknown_local)
    counts = {"planned_scenarios": len(cases), "core_scenarios": sum(c["applicability"] == "core" for c in cases),
              "future_scenarios": sum(c["applicability"] == "future_extension" for c in cases),
              "crosscutting_scenarios": sum(c["id"].startswith("XC-") for c in cases)}
    validate_scenario_coverage_report(tracker, phase_by, package_by, requirements, requested, cases, counts, check)
    return counts


def validate_scenario_coverage_report(tracker: dict, phase_by: dict, package_by: dict,
                                      requirements: set[str], requested: set[str], cases: list[dict],
                                      counts: dict, check) -> None:
    """Recompute every report mapping; a recorded green flag is not its own oracle."""
    try:
        report = strict_json(DOCS / "SCENARIO-COVERAGE.json")
    except (OSError, ValueError) as exc:
        check("scenario_coverage_report_load", False, str(exc))
        return
    if not isinstance(report, dict):
        check("scenario_coverage_report_load", False, "Report must be an object")
        return
    planning = tracker["status"] == "planning_complete_implementation_not_started"
    check("scenario_coverage_report_stage_and_scope", report.get("schema_version") == 1
          and report.get("document_revision") == tracker["document_revision"]
          and isinstance(report.get("scope"), str) and bool(report["scope"].strip())
          and (not planning or (report.get("all_scenarios_status") == "planned"
                               and type(report.get("application_tests_executed")) is int
                               and report["application_tests_executed"] == 0)))
    source_files = ["PLAN-TRACKER.json", *SCENARIO_FILES]
    expected_hashes = {str((DOCS / name).relative_to(ROOT)): hashlib.sha256((DOCS / name).read_bytes()).hexdigest()
                       for name in source_files}
    ownership_path = ROOT / tracker['scenario_ownership_path']
    expected_hashes[str(ownership_path.relative_to(ROOT))] = hashlib.sha256(ownership_path.read_bytes()).hexdigest()
    execution_path=ROOT/tracker.get('execution_state_path','execution/STATE.json')
    if execution_path.is_file():
        expected_hashes[str(execution_path.relative_to(ROOT))]=hashlib.sha256(execution_path.read_bytes()).hexdigest()
        execution=strict_json(execution_path)
        expected_summary={'passed_contract_scenarios':sum(row['status']=='passed' and row['scope']=='engineering_contract' for row in execution['scenarios'].values()),
                          'application_service_tests_executed':execution['application_service_tests_executed'],
                          'execution_state_path':str(execution_path.relative_to(ROOT))}
        check('scenario_execution_summary_matches_actual_ledger', report.get('execution_summary')==expected_summary)
    check("scenario_coverage_report_source_hashes_current", report.get("source_sha256") == expected_hashes)
    core = {wid for wid, row in package_by.items() if phase_by.get(row["phase_id"], {}).get("scope") == "core"}
    expected_counts = {"requirements": len(requirements), "requested_feature_items": len(requested),
                       "work_packages": len(package_by), "core_work_packages": len(core),
                       "phases": len(phase_by), "implementation_units": len(tracker['implementation_units']), **counts}
    check("scenario_coverage_report_counts_match_current_sources", report.get("counts") == expected_counts)
    category_counts = dict(sorted(Counter(case["category"] for case in cases).items()))
    phase_category_counts = {pid: dict(sorted(Counter(case["category"] for case in cases if case["phase_id"] == pid).items()))
                             for pid in sorted(phase_by)}
    check("scenario_coverage_report_category_counts_match", report.get("category_counts") == category_counts
          and report.get("phase_category_counts") == phase_category_counts)

    def mapping(identifiers: set[str], field: str, predicate=lambda case, identifier: True) -> dict:
        return {identifier: sorted(case["id"] for case in cases if identifier in case[field] and predicate(case, identifier))
                for identifier in sorted(identifiers)}

    expected_maps = {
        "requirement_scenarios": mapping(requirements, "requirement_ids"),
        "requested_feature_scenarios": mapping(requested, "requested_feature_ids"),
        "non_audit_requested_feature_scenarios": mapping(requested, "requested_feature_ids",
             lambda case, _: case["phase_id"] not in {"P00", "P15"} and not case["id"].startswith("XC-")),
        "work_package_scenarios": mapping(set(package_by), "work_package_ids"),
        "owner_phase_work_package_scenarios": mapping(set(package_by), "work_package_ids",
             lambda case, wid: case["phase_id"] == package_by[wid]["phase_id"] and not case["id"].startswith("XC-")),
    }
    wrong_maps = [key for key, expected in expected_maps.items() if report.get(key) != expected]
    check("scenario_coverage_report_all_linkage_maps_match", not wrong_maps, wrong_maps)
    assignments = strict_json(ownership_path)['scenario_assignments']
    primary = {row['scenario_id']: row['primary_unit_id'] for row in assignments}
    grouped = {u['id']: sorted(cid for cid, owner in primary.items() if owner == u['id']) for u in tracker['implementation_units']}
    check('scenario_coverage_implementation_ownership_matches', report.get('scenario_primary_owners') == primary and report.get('implementation_unit_scenarios') == grouped)
    closure, pending = set(), ["P15-W06"]
    while pending:
        wid = pending.pop()
        if wid not in closure:
            closure.add(wid)
            pending.extend(package_by.get(wid, {}).get("dependencies", []))
    expected_gaps = {
        "requirements_without_scenarios": [rid for rid, matches in expected_maps["requirement_scenarios"].items() if not matches],
        "requested_features_without_scenarios": [uid for uid, matches in expected_maps["requested_feature_scenarios"].items() if not matches],
        "requested_features_without_non_audit_scenarios": [uid for uid, matches in expected_maps["non_audit_requested_feature_scenarios"].items() if not matches],
        "work_packages_without_scenarios": [wid for wid, matches in expected_maps["work_package_scenarios"].items() if not matches],
        "work_packages_without_owner_phase_scenarios": [wid for wid, matches in expected_maps["owner_phase_work_package_scenarios"].items() if not matches],
        "core_work_outside_final_acceptance_closure": sorted(core - closure),
    }
    no_gaps = not any(expected_gaps.values())
    check("scenario_coverage_report_closure_and_gap_flags_match", report.get("final_core_acceptance_closure") == sorted(closure)
          and report.get("gaps") == expected_gaps and report.get("no_linkage_gaps") is no_gaps)


def validate_diagrams(phase_by: dict, markdown: list[Path], check) -> dict:
    errors = []
    try:
        catalogue = strict_json(DOCS / "FLOW-DIAGRAMS.json")
        report = strict_json(DOCS / "DIAGRAM-VALIDATION.json")
    except (OSError, ValueError) as exc:
        check("diagram_catalogue_and_syntax_report_load", False, str(exc))
        return {"catalogue_diagrams": 0, "mermaid_markdown_blocks": 0}
    diagrams = catalogue.get("diagrams", []) if isinstance(catalogue, dict) else []
    valid_diagrams = []
    if (not isinstance(catalogue, dict) or set(catalogue) != {"schema_version", "scope", "diagrams"}
            or type(catalogue.get("schema_version")) is not int or catalogue["schema_version"] != 1
            or not isinstance(diagrams, list)):
        errors.append("Invalid catalogue envelope")
        diagrams = []
    for diagram in diagrams:
        if (not isinstance(diagram, dict) or set(diagram) != {"id", "title", "phase_ids", "mermaid", "key_invariants"}
                or any(not isinstance(diagram.get(key), str) or not diagram[key].strip() for key in ["id", "title", "mermaid"])
                or not re.fullmatch(r"FD-[A-Z0-9-]+", diagram.get("id", ""))
                or not strings(diagram.get("phase_ids")) or not strings(diagram.get("key_invariants"))
                or any(pid not in phase_by for pid in diagram.get("phase_ids", []))):
            errors.append(f"Invalid diagram schema: {diagram.get('id') if isinstance(diagram, dict) else diagram}")
        else:
            valid_diagrams.append(diagram)
    by_id = {diagram["id"]: diagram for diagram in valid_diagrams}
    check("diagram_catalogue_schema_ids_and_count", not errors and len(valid_diagrams) == len(by_id) == EXPECTED_DIAGRAMS, errors)
    central_path = DOCS / "10-FLOW-DIAGRAMS.md"
    central = central_path.read_text() if central_path.is_file() else ""
    sections = re.findall(r"^### (FD-[A-Z0-9-]+)[^\n]*\n(.*?)(?=^### |\Z)", central, re.M | re.S)
    central_map, central_errors = {}, []
    for identifier, section in sections:
        blocks = mermaid_blocks(section)
        if identifier in central_map or len(blocks) != 1:
            central_errors.append(identifier)
        else:
            central_map[identifier] = blocks[0]
    parity = set(central_map) == set(by_id) and all(central_map.get(did) == row["mermaid"] for did, row in by_id.items())
    check("central_diagrams_match_catalogue", parity and not central_errors and len(mermaid_blocks(central)) == len(by_id), central_errors)
    local_errors = []
    for pid, phase in phase_by.items():
        path = ROOT / phase["plan_path"]
        blocks = mermaid_blocks(path.read_text()) if path.is_file() else []
        row = by_id.get(f"FD-{pid}")
        if not row or row["phase_ids"] != [pid] or not blocks or blocks[0] != row["mermaid"]:
            local_errors.append(pid)
    check("phase_diagrams_match_catalogue", not local_errors, local_errors)

    sha = lambda source: hashlib.sha256(source.encode()).hexdigest()
    expected_catalogue = {did: sha(row["mermaid"]) for did, row in by_id.items()}
    expected_markdown = {(str(path.relative_to(ROOT)), index): sha(source)
                         for path in markdown for index, source in enumerate(mermaid_blocks(path.read_text()), 1)}
    report_valid = isinstance(report, dict) and report.get("passed") is True and report.get("parser") == "mermaid" and bool(report.get("parser_version"))
    report_errors = []
    for key, expected, identity in [
        ("catalogue_diagrams", expected_catalogue, lambda row: row.get("id")),
        ("markdown_blocks", expected_markdown, lambda row: (row.get("path"), row.get("block"))),
    ]:
        entries = report.get(key, []) if isinstance(report, dict) else []
        found = {}
        if not isinstance(entries, list):
            report_errors.append(f"{key}: not a list")
            continue
        for row in entries:
            if not isinstance(row, dict):
                report_errors.append(f"{key}: invalid entry")
                continue
            identifier = identity(row)
            valid_id = (isinstance(identifier, str) if key == "catalogue_diagrams" else
                        isinstance(identifier[0], str) and type(identifier[1]) is int and identifier[1] > 0)
            if not valid_id:
                report_errors.append(f"{key}: invalid identity {identifier}")
                continue
            if identifier in found or row.get("syntax_valid") is not True or row.get("sha256") != expected.get(identifier):
                report_errors.append(f"{key}: stale, duplicate or failed {identifier}")
            found[identifier] = row.get("sha256")
        if found != expected:
            report_errors.append(f"{key}: report identities/hashes do not match current source")
    check("diagram_syntax_report_current_hashes_and_pass_flags", report_valid and not report_errors, report_errors)
    return {"catalogue_diagrams": len(by_id), "mermaid_markdown_blocks": len(expected_markdown)}


def table_rows(text: str, pattern: str) -> dict[str, list[str]]:
    result = {}
    for line in text.splitlines():
        cells = [value.strip() for value in line.split("|")[1:-1]]
        if cells and re.fullmatch(pattern, cells[0]):
            if cells[0] in result:
                raise ValueError(f"Duplicate table identifier: {cells[0]}")
            result[cells[0]] = cells[1:]
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-report", action="store_true")
    args = parser.parse_args()
    tracker = strict_json(DOCS / "PLAN-TRACKER.json")
    checks = []

    def check(name: str, passed: bool, detail: object = "") -> None:
        checks.append({"check": name, "passed": bool(passed), "detail": detail})

    for name, expected in EXPECTED_INPUTS.items():
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        check(f"input_unchanged_{name}", actual == expected)

    requirements = tracker["requirements"]
    phases = tracker["phases"]
    units = tracker['implementation_units']
    unit_by = {unit['id']: unit for unit in units}
    packages = tracker["work_packages"]
    phase_by = {phase["id"]: phase for phase in phases}
    package_by = {package["id"]: package for package in packages}
    check("requirements_complete", sorted(row["id"] for row in requirements) == [f"R{i:02d}" for i in range(1, EXPECTED_REQUIREMENTS + 1)])
    check("phase_ids_and_display_numbers", len(phases) == len(phase_by) == EXPECTED_PHASES and sorted(phase_by) == [f"P{i:02d}" for i in range(EXPECTED_PHASES)] and [p["display_phase"] for p in phases] == list(range(1, EXPECTED_PHASES + 1)))
    check("work_package_count_and_uniqueness", len(packages) == len(package_by) == EXPECTED_PACKAGES)
    check('thirty_five_feature_or_work_owners', len(units) == len(unit_by) == EXPECTED_UNITS and all(u['organisation_kind'] in {'feature','work_type'} for u in units))
    primary_work = [wid for unit in units for wid in unit['primary_work_package_ids']]
    ownership = strict_json(ROOT / tracker['scenario_ownership_path'])
    check('every_work_package_owned_exactly_once', len(primary_work) == len(set(primary_work)) == len(packages) and set(primary_work) == set(package_by)
          and all(w['implementation_unit_id'] in unit_by and w['id'] in unit_by[w['implementation_unit_id']]['primary_work_package_ids'] and ownership['work_package_primary_owners'].get(w['id']) == w['implementation_unit_id'] and w['phase_plan_path'] == unit_by[w['implementation_unit_id']]['plan_path'] for w in packages))
    check('milestone_context_and_owner_mapping_complete', all((ROOT/p['plan_path']).is_file() and set(p['implementation_unit_ids']) == {u['id'] for u in units if p['id'] in u['source_milestone_ids']} for p in phases))
    planning_snapshot = tracker["status"] == "planning_complete_implementation_not_started"
    check("implementation_status_matches_tracker_stage", not planning_snapshot or (
        all(row["status"] == "planned" for row in phases + packages + units)
        and all(phase.get("implementation_completed_at_utc") is None for phase in phases + units)))

    overview = table_rows((DOCS / "04-DELIVERY-PHASES.md").read_text(), r"P\d{2}-W\d{2}")
    check("phase_overview_tracker_parity", set(overview) == set(package_by))
    check("tracker_deliverable_and_acceptance_parity", all(overview.get(w["id"]) == [w["deliverable"], w["acceptance"]] for w in packages))
    req_rows = table_rows((DOCS / "01-SOURCE-REVIEW.md").read_text(), r"R\d{2}")
    check("requirement_table_tracker_parity", all(req_rows.get(row["id"]) == [row["description"], row["source_priority"], row["phase_mapping"], row["acceptance_suite"]] for row in requirements))

    missing = [(w["id"], dep) for w in packages for dep in w["dependencies"] if dep not in package_by]
    check("dependency_references_exist", not missing, missing)
    visiting, visited, cycles = set(), set(), []

    def visit(identifier: str) -> None:
        if identifier in visiting:
            cycles.append(identifier)
            return
        if identifier in visited:
            return
        visiting.add(identifier)
        for dependency in package_by[identifier]["dependencies"]:
            if dependency in package_by:
                visit(dependency)
        visiting.remove(identifier)
        visited.add(identifier)

    for identifier in package_by:
        visit(identifier)
    check("dependency_graph_acyclic", not cycles, cycles)
    check('final_capacity_proof_follows_tuning', 'P14-W04' in package_by['P14-W03']['dependencies'] and all('final' in package_by[wid]['acceptance'] for wid in ['P14-W03','P14-W05','P14-W06']))
    unit_dependencies={uid:set() for uid in unit_by}
    for work in packages:
        for dep in work['dependencies']:
            if dep in package_by and package_by[dep]['implementation_unit_id'] != work['implementation_unit_id']:
                unit_dependencies[work['implementation_unit_id']].add(package_by[dep]['implementation_unit_id'])
    unit_seen=set();unit_visiting=set();unit_cycles=[]
    def visit_unit(uid):
        if uid in unit_visiting:unit_cycles.append(uid);return
        if uid in unit_seen:return
        unit_visiting.add(uid)
        for dep in unit_dependencies[uid]:visit_unit(dep)
        unit_visiting.remove(uid);unit_seen.add(uid)
    for uid in unit_by:visit_unit(uid)
    check('implementation_owner_handoffs_acyclic', not unit_cycles, unit_cycles)
    closure = set()
    pending = list(package_by.get("P15-W06", {}).get("dependencies", []))
    while pending:
        identifier = pending.pop()
        if identifier not in closure:
            closure.add(identifier)
            pending.extend(package_by.get(identifier, {}).get("dependencies", []))
    core_packages = {w["id"] for w in packages if phase_by.get(w["phase_id"], {}).get("scope") == "core"}
    check("core_and_future_work_package_counts", len(core_packages) == EXPECTED_CORE_PACKAGES and len(packages) - len(core_packages) == EXPECTED_PACKAGES - EXPECTED_CORE_PACKAGES)
    missing_launch = core_packages - {"P15-W06"} - closure
    check("launch_transitive_closure_includes_every_core_work_package", "P15-W06" in package_by and not missing_launch, sorted(missing_launch))
    future = {phase["id"] for phase in phases if phase["scope"] != "core"}
    hidden = [(w["id"], dep) for w in packages if w["phase_id"] not in future for dep in w["dependencies"] if dep[:3] in future]
    check("core_has_no_future_activation_dependency", not hidden, hidden)
    check("basic_search_is_core", phase_by["P11"]["scope"] == "core")
    check("required_routing_controls_preserved", all(identifier in package_by for identifier in ["P02-W08", "P10-W07", "P15-W07"]) and "R37" in req_rows)
    check("external_gate_references_exist", all(gate in tracker["external_gate_definitions"] for w in packages for gate in w["external_gates"]))
    check("requirement_phase_references_exist", all(pid in phase_by for req in requirements for pid in re.findall(r"P\d{2}", req["phase_mapping"])))
    check("work_package_requirement_references_exist", all(rid in req_rows for w in packages for rid in w["requirement_ids"]))

    requested = table_rows((DOCS / "09-REQUESTED-FEATURE-CHECKLIST.md").read_text(), r"U\d{2}")
    check("all_52_requested_items_present", sorted(requested) == [f"U{i:02d}" for i in range(1, EXPECTED_REQUESTED_ITEMS + 1)])
    bad_request_refs = [(uid, wid) for uid, row in requested.items() for wid in re.findall(r"P\d{2}-W\d{2}", row[2]) if wid not in package_by]
    check("requested_item_work_references_exist", not bad_request_refs, bad_request_refs)
    check("requested_items_have_acceptance", all(len(row) == 4 and row[2] and row[3] for row in requested.values()))
    requested_tracker = tracker.get("requested_feature_items", [])
    check("requested_feature_table_tracker_parity", len(requested_tracker) == EXPECTED_REQUESTED_ITEMS and all(
        requested.get(row["id"]) == [row["feature"], row["source"], row["work_mapping"], row["acceptance"]]
        for row in requested_tracker))

    missing_files, wrong_rows, wrong_checklists, wrong_validation, early_lessons, missing_lessons = [], [], [], [], [], []
    invalid_completion = []
    human_layout_errors = []
    lesson_files = []
    phase_markdown = []
    for phase in units:
        expected = set(phase['primary_work_package_ids'])
        directory = ROOT/phase['directory']
        required_files={'plan.md','checklist.md','validation.md'}
        allowed_files=required_files|{'implementation.md','mistakes_and_improvements.md'}
        found_files={p.name for p in directory.iterdir() if p.is_file() and p.name != '.DS_Store'} if directory.is_dir() else set()
        if not required_files <= found_files or not found_files <= allowed_files:
            missing_files.append(phase['directory']+': unexpected or missing unit files')
        human=directory/'HumanResponsibility'
        if human.exists():
            required_human=[human/'human-responsibility.md',human/'checklist.md']
            if (human.is_symlink() or not human.is_dir() or
                    any(not p.is_file() or p.is_symlink() for p in required_human) or
                    not (human/'resources').is_dir() or (human/'resources').is_symlink()):
                human_layout_errors.append(phase['id']+': require local instructions, checklist and resources directory')
            elif not re.search(r'^- \[[ xX]\] ',(human/'checklist.md').read_text(),re.M):
                human_layout_errors.append(phase['id']+': receipt checklist has no provided/missing items')
        for key in ["plan_path", "checklist_path", "validation_path"]:
            path = ROOT / phase[key]
            if not path.is_file():
                missing_files.append(phase[key])
            else:
                phase_markdown.append(path)
        plan = ROOT / phase["plan_path"]
        checklist = ROOT / phase["checklist_path"]
        validation = ROOT / phase["validation_path"]
        if plan.is_file():
            rows = table_rows(plan.read_text(), r"P\d{2}-W\d{2}")
            if set(rows) != expected or any(rows[wid] != overview.get(wid) for wid in rows):
                wrong_rows.append(phase["id"])
        if checklist.is_file():
            text = checklist.read_text()
            ids = set(re.findall(r"^- \[[ xX]\] \*\*(P\d{2}-W\d{2})", text, re.M))
            if ids != expected or (phase["status"] == "planned" and re.search(r"\[[xX]\]", text)):
                wrong_checklists.append(phase["id"])
        if validation.is_file():
            text = validation.read_text()
            rows = table_rows(text, r"P\d{2}-W\d{2}")
            if set(rows) != expected or (phase["status"] == "planned" and "Execution status:** not run" not in text):
                wrong_validation.append(phase["id"])
        lessons_path = ROOT / phase["mistakes_file_path"]
        completion_time = phase.get("implementation_completed_at_utc")
        completed_state = phase["status"] in {"implementation_complete", "complete", "locally_verified", "staging_accepted", "production_validated"}
        if completion_time:
            try:
                parsed = datetime.datetime.fromisoformat(completion_time.replace("Z", "+00:00"))
                if parsed.utcoffset() != datetime.timedelta(0) or phase["status"] == "planned":
                    invalid_completion.append(phase["id"])
            except (AttributeError, TypeError, ValueError):
                invalid_completion.append(phase["id"])
        elif completed_state:
            invalid_completion.append(phase["id"])
        exists = lessons_path.exists()
        if exists:
            lesson_files.append(lessons_path)
        issue = lesson_lifecycle_issue(phase, exists)
        if issue == "premature":
            early_lessons.append(phase["mistakes_file_path"])
        elif issue == "missing_after_completion":
            missing_lessons.append(phase["mistakes_file_path"])

    check("all_105_feature_work_planning_files_exist", not missing_files and len(phase_markdown) == 105, missing_files)
    check('human_responsibility_folders_have_checklists', not human_layout_errors, human_layout_errors)
    human_path_errors=[]
    state_path=ROOT/'execution/STATE.json'
    if state_path.is_file():
        for item in strict_json(state_path).get('human_responsibilities',[]):
            unit=unit_by.get(item.get('unit_id'))
            if not unit:
                human_path_errors.append('unknown human responsibility owner');continue
            human=Path(unit['directory'])/'HumanResponsibility'
            for key,name in [('path','human-responsibility.md'),('checklist_path','checklist.md'),('resources_directory','resources')]:
                if item.get(key)!=str(human/name) or not (ROOT/human/name).exists():
                    human_path_errors.append(unit['id']+': stale/missing '+key)
    check('human_responsibility_execution_paths_current',not human_path_errors,human_path_errors)
    check("per_phase_plan_matches_overview", not wrong_rows, wrong_rows)
    check("per_phase_checklists_match_recorded_progress", not wrong_checklists, wrong_checklists)
    check("per_phase_validation_matches_recorded_progress", not wrong_validation, wrong_validation)
    check("mistakes_files_follow_actual_completion_lifecycle", not early_lessons and not missing_lessons, {"premature": early_lessons, "missing_after_completion": missing_lessons})
    check("phase_completion_times_and_states_consistent", not invalid_completion, invalid_completion)
    check("later_phase_lesson_reading_rule_present", all("completed prerequisite phases" in (ROOT / phase["plan_path"]).read_text() for phase in units))
    diagrams = strict_json(DOCS/'FLOW-DIAGRAMS.json')['diagrams']
    diagram_by = {d['id']:d for d in diagrams}
    check('implementation_unit_flows_match_catalogue', all(mermaid_blocks((ROOT/u['plan_path']).read_text()) == [diagram_by.get('FD-'+u['id'],{}).get('mermaid')] for u in units))
    check('no_legacy_execution_directories_or_separate_review_root', not list((ROOT/'phased-plan').glob('Phase*')) and not (ROOT/'plan-organisation-review').exists())

    markdown = sorted(set([ROOT / 'IMPLEMENTATION-PLAN.md'] + planning_markdown(ROOT/'phased-plan') + planning_markdown(DOCS)))
    broken, bad_json, broken_scenario_anchors = [], [], []
    for path in markdown:
        text = path.read_text()
        for target in re.findall(r"\[[^\]]+\]\(([^)]+)\)", text):
            target = target.strip("<>")
            if target.startswith(("https://", "http://", "mailto:")):
                continue
            local, _, fragment = target.partition("#")
            local = unquote(local)
            resolved = path.parent / local if local else path
            if not resolved.exists():
                broken.append(f"{path.relative_to(ROOT)}: {target}")
            elif re.fullmatch(r"(?:p\d{2}|xc)-t\d{3}", fragment, re.I):
                explicit_id = r"<a\s+[^>]*id=[\"']" + re.escape(unquote(fragment)) + r"[\"']"
                if not resolved.is_file() or not re.search(explicit_id, resolved.read_text(), re.I):
                    broken_scenario_anchors.append(f"{path.relative_to(ROOT)}: {target}")
        for block in re.findall(r"```json\n(.*?)\n```", text, re.S):
            try:
                json.loads(block)
            except json.JSONDecodeError as exc:
                bad_json.append(f"{path.relative_to(ROOT)}: {exc}")
    check("local_markdown_links_resolve", not broken, broken)
    check("scenario_markdown_links_target_explicit_anchors", not broken_scenario_anchors, broken_scenario_anchors)
    check("illustrative_json_examples_parse", not bad_json, bad_json)
    check("markdown_fences_balanced", all(sum(line.startswith("```") for line in path.read_text().splitlines()) % 2 == 0 for path in markdown))
    check("no_unresolved_research_citation_tokens", all("cite" not in path.read_text() and "filecite" not in path.read_text() for path in markdown))
    scenario_counts = validate_scenarios(tracker, phase_by, package_by, set(req_rows), set(requested), check)
    diagram_counts = validate_diagrams(phase_by, markdown, check)

    estimates = {}
    for line in (DOCS / "06-DECISIONS-RISKS-ESTIMATES.md").read_text().splitlines():
        match = re.match(r"\| (P\d{2})(?: future)? \| (\d+)–(\d+) \|", line)
        if match:
            estimates[match[1]] = [int(match[2]), int(match[3])]
    total = [sum(estimates.get(p["id"], [0, 0])[i] for p in phases if p["scope"] == "core") for i in range(2)]
    check("estimate_table_tracker_parity", set(estimates) == set(phase_by) and all(estimates.get(p["id"]) == p["engineer_weeks_estimate"] for p in phases))
    check("core_estimate_arithmetic_and_prose", tracker["core_estimate_engineer_weeks"] == {"min": total[0], "max": total[1]} and f"**{total[0]}–{total[1]} engineer-weeks**" in (DOCS / "06-DECISIONS-RISKS-ESTIMATES.md").read_text())
    check("generic_metadata_and_user_structure_preserved", "Arbitrary descriptive custom fields" in tracker["confirmed_user_decisions"]["metadata"] and "mistakes_and_improvements.md" in tracker["confirmed_user_decisions"]["phase_structure"])

    report = {
        "checked_date": "2026-10-19",
        "checked_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "scope": "Planning structure, source/request traceability and consistency only. No application or production validation.",
        "document_revision": tracker["document_revision"],
        "passed": all(row["passed"] for row in checks),
        "checks": checks,
        "counts": {
            "requirements": len(requirements), "requested_feature_items": len(requested),
            "phases": len(phases), "implementation_units": len(units), "phase_planning_files": len(phase_markdown),
            "work_packages": len(packages), "core_work_packages": sum(w["phase_id"] not in future for w in packages),
            "mistakes_files_created": len(lesson_files), "markdown_documents": len(markdown),
            **scenario_counts, **diagram_counts,
        },
    }
    if args.write_report:
        (DOCS / "PLAN-VALIDATION.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({"passed": report["passed"], "checks": len(checks), "failed": [row for row in checks if not row["passed"]], "counts": report["counts"]}, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

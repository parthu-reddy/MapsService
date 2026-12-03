#!/usr/bin/env python3
"""Freeze the compressed-bodies delivery batch (P05-T028, XC-T011).

Copies the current ledger as the baseline, copies each target's original procedure verbatim, and maps every
original precondition, step and expected assertion to the production entry point, the planned test and the
independent expected outcome. Refuses to run if a target is already passed or its procedure/dependencies moved
against the 24 November plan that first mapped them.
"""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "execution/maps-priority/compressed-bodies"
LEDGER = ROOT / "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json"
PRIOR_PLAN = ROOT / "execution/maps-priority/20261124T085933Z-code-and-tests/PLAN.json"
GATEWAY = "ApiGateway 8fb087b (PR 6): MapsGatewayFilter gzip acceptance bounded on the decompressed size, edge-parity limits"
EDGE = "MapsService internal/platform/httpapi/controls.go: BoundBody/ReadBounded/ContentCodingSupported; internal/edge mounts"

MAPPING = {
    "P05-T028": {
        "preconditions:0": (f"{GATEWAY}; {EDGE}", "harness/bodies.py p05_t028 (make_actors: anonymous, viewer, editor A, editor B, MFA publisher, revoked, machine)",
                            "Seven actors against public, A-private and granted resources; the machine client's bearer token on a cookie route is refused 400 MIXED_CREDENTIAL_REFUSED."),
        "preconditions:1": (GATEWAY, "harness/bodies.py p05_t028: every actor x resource x {plain, gzip} x decompressed {L-1, L, L+1}, L=4096",
                            "126 cases; gzip bodies are small on the wire and exactly L-1/L/L+1 bytes decompressed."),
        "preconditions:2": ("scripts/dev/local_identity_stack.py via execution/maps-priority/compressed-bodies/harness/stack.py", "harness/stack.py up, then bodies.py",
                            "A concrete recorded command exists and the stack is built from committed Maps source and exact Java heads; nothing is marked blocked."),
        "steps:0": ("edge upload/body and identity events (docker logs), spatial table counts and digests", "harness/bodies.py p05_t028 instrumentation",
                    "Per request: answered by gateway or edge, whether the edge read a body, how many identity events, and SQL state deltas."),
        "expected:0": (f"{GATEWAY}; {EDGE}", "harness/bodies.py p05_t028 assertions",
                       "L-1/L proceed only for a signed-in owner (grant applied whole, trailing spaces kept, no truncation); L+1 plain and decompressed is 413 PAYLOAD_TOO_LARGE from the gateway with zero edge events and unchanged SQL; anonymous/revoked get 401 without a body read."),
    },
    "XC-T011": {
        "preconditions:0": (GATEWAY, "harness/bodies.py xc_t011 (gzip bombs of limit+1 and 100x limit decompressed bytes, wire a few KiB)",
                            "Bodies whose wire size is far below, and decompressed size above, the route limit."),
        "preconditions:1": ("scripts/dev/local_identity_stack.py via harness/stack.py; scripts/arearevisions/probe.py; scripts/implementation/probe_metadata_editor.py",
                            "harness/stack.py up; native probes", "Recorded commands for the ingress stack and the isolated direct service path; no mandatory prerequisite is unavailable."),
        "steps:0": (f"{GATEWAY}; {EDGE}", "harness/bodies.py xc_t011 (ingress, every body route in MapsRoutes) and the native suites (direct service path)",
                    "Every POST/PUT route the gateway classifies, through Caddy and the gateway; the Go edge handlers directly behind Controls on owned PostGIS."),
        "steps:1": ("edge/gateway logs, spatial table digests, container memory", "harness/bodies.py xc_t011 and native compressed-ingress report",
                    "Responses, per-table digests before/after, identity/SQL counters and retained heap/RSS are captured."),
        "expected:0": (f"{GATEWAY}; {EDGE}", "harness/bodies.py xc_t011 assertions; native TestNative* compressed subtests",
                       "Every exposed path answers 413 PAYLOAD_TOO_LARGE once decompressed bytes cross the route limit, before parsing, identity or SQL work."),
        "expected:1": ("spatial/routing/platform table digests; gateway and edge memory", "harness/bodies.py xc_t011 state and memory checks",
                       "No row, outbox or receipt changes and bounded gateway/edge memory after repeated expansions."),
    },
}


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def main():
    ledger_bytes = LEDGER.read_bytes()
    baseline = json.loads(ledger_bytes)
    shutil.copyfile(LEDGER, HERE / "BASELINE-LEDGER.json")
    rows = {row["scenario_id"]: row for row in baseline["rows"]}
    packages = {row["id"]: row for row in json.loads((ROOT / "docs/implementation-plan/PLAN-TRACKER.json").read_text())["work_packages"]}
    prior = {row["scenario_id"]: row for row in json.loads(PRIOR_PLAN.read_text())["targets"]}
    targets = []
    for identity, mapping in MAPPING.items():
        row = rows[identity]
        assert row["status"] != "passed", identity
        procedure = row["original_procedure"]
        assert {wid: packages[wid]["dependencies"] for wid in procedure["work_package_ids"]} == row["dependencies"], identity
        assert identity not in prior or prior[identity]["original_procedure"] == procedure, identity
        acceptance = {}
        for section in ("preconditions", "steps", "expected"):
            for index, criterion in enumerate(procedure[section]):
                key = f"{section}:{index}"
                entry_point, planned, outcome = mapping[key]
                acceptance[key] = {"criterion": criterion, "criterion_sha256": hashlib.sha256(criterion.encode()).hexdigest(), "classification": "runtime_owned_stack",
                                   "production_entry_point": entry_point, "planned_test": planned, "independent_expected_outcome": outcome,
                                   "existing_coverage": list(row.get("existing_test_keys") or []),
                                   "remaining_checks": ["Run on the owned combined stack and record the observations: " + criterion]}
        assert set(mapping) == set(acceptance), identity
        targets.append({
            "scenario_id": identity, "owner": row["owner"], "ledger_status": row["status"], "original_procedure": procedure,
            "original_procedure_sha256": canonical_hash(procedure),
            "original_procedure_file_sha256_note": "Canonical compact JSON SHA-256; the verbatim object is retained above.",
            "dependencies": row["dependencies"], "candidate_proofs": row.get("candidate_proofs") or [], "inherited_gap": row.get("inherited_gap"),
            "transitive_external_gates": row.get("transitive_external_gates") or [], "acceptance_mapping": acceptance,
            "checklist_path": row.get("checklist_path"), "validation_path": row.get("validation_path"), "full_scenario_passed": False,
            "remaining_work": ["User decision 3 December 2026 (Accept compressed): reinstate compressed request bodies at the gateway and the Go edge, bounded on the decompressed size, then run the complete original procedure on the owned stack."],
            "implementation_scope": ["ApiGateway MapsGatewayFilter (PR 6)", "internal/platform/httpapi/controls.go", "internal/areas/*_http.go", "internal/areapublication/http.go"],
            "supporting_reports": [],
        })
    previous_path = ROOT / "execution/CURRENT-BATCH.json"
    previous = json.loads(previous_path.read_text())
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    plan = {
        "schema_version": 1, "batch_id": "maps-compressed-bodies", "status": "in_progress",
        "ledger_path": "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json", "tracker_path": "docs/implementation-plan/PLAN-TRACKER.json",
        "baseline_ledger": {"path": "execution/maps-priority/compressed-bodies/BASELINE-LEDGER.json", "sha256": hashlib.sha256(ledger_bytes).hexdigest()},
        "baseline_counts": {key: baseline[key] for key in ("current_passed", "new_passed", "remaining")},
        "baseline_main": head,
        "previous_batch": {"plan": "execution/maps-priority/release-admin/PLAN.json", "checkpoint": "execution/maps-priority/release-admin/CHECKPOINT.json",
                           "active_plan_before_this_batch": "execution/CURRENT-BATCH.json", "active_batch_id": previous.get("batch_id"),
                           "active_plan_sha256": hashlib.sha256(previous_path.read_bytes()).hexdigest()},
        "verification": {"heavy_concurrency": 1, "shared_gates": "once_after_related_changes"},
        "review": "execution/maps-priority/compressed-bodies/DECISIONS.md",
        "dependency_disposition": {
            "local_original_procedures": "Both targets permit an owned test environment. The compressed-body product path was reinstated on the user's 3 December 2026 decision; that is implementation work, not a blocker. No source, data-rights, workload-budget or deployment admission is inferred.",
            "not_selected": "XC-T026 stays parked (user, 3 Dec: Keep parked). P15-T007 runs on the Oracle staging VM in another session. P14-T023 still lacks a passed rated run A.",
        },
        "targets": targets,
    }
    write_json(HERE / "PLAN.json", plan)
    write_json(ROOT / "execution/CURRENT-BATCH.json", plan)
    print(json.dumps({"targets": list(MAPPING), "baseline_sha256": plan["baseline_ledger"]["sha256"], "counts": plan["baseline_counts"], "head": head}, indent=2))


if __name__ == "__main__":
    main()

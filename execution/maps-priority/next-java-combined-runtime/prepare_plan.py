#!/usr/bin/env python3
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "execution/maps-priority/next-java-combined-runtime"
LEDGER = ROOT / "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json"
SOURCE_PLAN = ROOT / "execution/maps-priority/20261124T085933Z-code-and-tests/PLAN.json"
TARGET_IDS = [
    "P15-T003", "XC-T010", "XC-T013", "P15-T007", "P05-T028",
    "P05-T022", "P13-T025", "P13-T028", "P10-T023",
]
SCOPES = {
    "P15-T003": "Enumerate every mounted protected API, tile, search, history, export and job route; replay valid/forged JWT and cookie sessions, rotation overlap/stale keys and revoked users through Caddy, ApiGateway, IdentityService and Go edge with SQL/log oracles.",
    "XC-T010": "Run real Identity key rotation and an owned identity dependency outage while public synthetic map artifacts stay healthy; observe protected mutation refusals, public reads, persisted state, versions and service telemetry.",
    "XC-T013": "Exercise the deployed Caddy base path with hostile Host/forwarded headers across style, TileJSON, authentication redirects and a protected cookie mutation; independently verify state, generated origins, CORS and telemetry.",
    "P15-T007": "The unchanged original procedure requires staging ingress/network/service grants and deployed Martin public sources. Record staging-only network and database assertions separately from local synthetic checks.",
    "P05-T028": "Exercise the full actor/resource matrix with compressed and uncompressed L-1/L/L+1 bodies on protected mutation routes; attribute each refusal to Gateway or Go and count identity/parser/worker events.",
    "P05-T022": "Use one real connection pool and cache for anonymous, viewer, editors A/B, publisher, revoked and machine actors; alternate A-B-A and organisation-switch reads with independent SQL canaries and DB-context checks.",
    "P13-T025": "Mount and exercise real release-aware public/private operations, warm S1 caches, revoke during S2 activation and replay identical URLs/IDs/old cache keys through switch, pin and rollback with current-grant oracles.",
    "P13-T028": "Call real mounted admin job/release operations as anonymous/editor/publisher/admin actors; forge roles, headers and manifest paths and verify active-set immutability, trusted audit actors and rights/QA/source refusal.",
    "P10-T023": "Create separate private, draft and public records and execute direct/list/map/route/search/history/export reads and mutations for every named identity; verify record grants and non-disclosing denials with SQL oracles.",
}


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def main():
    ledger_bytes = LEDGER.read_bytes()
    baseline_path = HERE / "BASELINE-LEDGER.json"
    shutil.copyfile(LEDGER, baseline_path)
    baseline = json.loads(ledger_bytes)
    source = json.loads(SOURCE_PLAN.read_text())
    selected = {row["scenario_id"]: row for row in source["targets"] if row["scenario_id"] in TARGET_IDS}
    assert set(selected) == set(TARGET_IDS)
    targets = []
    for identity in TARGET_IDS:
        row = selected[identity]
        canonical = json.dumps(row["original_procedure"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        row["original_procedure_sha256"] = hashlib.sha256(canonical).hexdigest()
        for key, mapping in row["acceptance_mapping"].items():
            mapping["remaining_checks"] = [
                "Combined owned runtime acceptance remains required for " + row["original_procedure"][key.split(":")[0]][int(key.split(":")[1])]
            ]
        row["remaining_work"] = [SCOPES[identity]]
        row["implementation_scope"] = [
            "execution/maps-priority/next-java-combined-runtime/harness/",
            "tests/e2e/maps-live/p05-authorization.spec.ts (reuse shared actors and existing helpers where applicable)",
        ]
        if identity == "P15-T007":
            row["blocker"] = {
                "reason": "The original precondition explicitly requires ingress/network/service database grants and Martin public sources deployed to staging. This owned local synthetic composition is not staging and cannot satisfy or substitute for that environment precondition.",
                "affected_criteria": ["preconditions:0", "steps:0", "expected:0", "expected:1"],
                "evidence_path": "execution/maps-priority/next-java-combined-runtime/P15-T007-BLOCKER.md",
            }
        targets.append(row)
    previous_path = ROOT / "execution/CURRENT-BATCH.json"
    previous = json.loads(previous_path.read_text())
    plan = {
        "schema_version": 1,
        "batch_id": "maps-next-java-combined-runtime",
        "status": "in_progress",
        "ledger_path": "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json",
        "tracker_path": "docs/implementation-plan/PLAN-TRACKER.json",
        "baseline_ledger": {
            "path": "execution/maps-priority/next-java-combined-runtime/BASELINE-LEDGER.json",
            "sha256": hashlib.sha256(ledger_bytes).hexdigest(),
        },
        "baseline_counts": {key: baseline[key] for key in ("current_passed", "new_passed", "remaining")},
        "baseline_main": "48e989682b96666af0fbae63e921098652c7d329",
        "previous_batch": {
            "plan": "execution/maps-priority/p05-p03-nine/CURRENT-BATCH.json",
            "checkpoint": "execution/maps-priority/p05-p03-nine/CHECKPOINT.json",
            "active_plan_before_this_batch": "execution/CURRENT-BATCH.json",
            "active_batch_id": previous.get("batch_id"),
            "active_plan_sha256": hashlib.sha256(previous_path.read_bytes()).hexdigest(),
        },
        "verification": {
            "heavy_concurrency": 1,
            "shared_gates": "once_after_related_changes",
        },
        "review": "execution/maps-priority/next-java-combined-runtime/PREFLIGHT.md",
        "dependency_disposition": {
            "local_original_procedures": "The original procedures permit owned synthetic fixtures unless a criterion explicitly says otherwise. In-progress/planned parent packages and unrelated production/source gates do not by themselves block a locally executable negative/security procedure.",
            "XC-T010": "P15-W03 is the owning failure-drill package; its broader backup/capacity dependencies remain open, but this scenario's original key-rotation/identity-outage/public-read steps are locally executable and will not be waived.",
            "P13-T025_and_P13-T028": "P13-W06 and admitted-source/QA chain remain open. Missing private release mounting is implementation work, not a blocker. Only complete original local observations can pass these scenarios; no production/source admission is inferred.",
            "P15-T007": "The explicit staging precondition cannot be satisfied by a local composition and remains blocked unfinished.",
        },
        "targets": targets,
    }
    write_json(HERE / "PLAN.json", plan)
    write_json(ROOT / "execution/CURRENT-BATCH.json", plan)
    print(json.dumps({"targets": TARGET_IDS, "baseline_sha256": plan["baseline_ledger"]["sha256"], "counts": plan["baseline_counts"]}, indent=2))


if __name__ == "__main__":
    main()

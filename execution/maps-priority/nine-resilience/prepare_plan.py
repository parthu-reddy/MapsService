#!/usr/bin/env python3
"""Freeze the nine-resilience delivery batch.

Copies the current ledger as the baseline, copies each target's original procedure verbatim, and maps every
original precondition, step and expected assertion. Where the 24 November code-and-tests plan already mapped a
target, its mapping is reused after checking that the procedure and dependency edges have not moved.
"""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "execution/maps-priority/nine-resilience"
LEDGER = ROOT / "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json"
PRIOR_PLAN = ROOT / "execution/maps-priority/20261124T085933Z-code-and-tests/PLAN.json"
TRACKER = ROOT / "docs/implementation-plan/PLAN-TRACKER.json"

# Ordered by implementation dependency: the shared outbox consumer first, then the analysis/route admission,
# then the runtime drills that reuse those journeys, then the restore fence.
TARGETS = {
    "P08-T041": (
        "Implement the product outbox consumer for spatial.mutation_outbox (no product caller of access.Store.Dispatch "
        "exists). On the owned Java/Go stack, editors A/B and a separate publisher save canonical coverage with a "
        "hole/island; double-click save with one idempotency key, have the consumer deliver the same event twice, "
        "and assert one logical revision, one current overlay identity and independently recorded geometry/metric oracles.",
        ["internal/access/mutation.go (Dispatch)", "new consumer command/worker", "internal/areas/*"],
    ),
    "XC-T002": (
        "Reusing the P08-T041 consumer: publish a metadata record, prime route enrichment/search/export projections, "
        "delay outbox delivery, withdraw while reads run across two edge replicas, replay the delayed publication "
        "event, and assert no stale event resurrects published data, with persisted state, version context and "
        "worker/cache/engine telemetry captured.",
        ["consumer from P08-T041", "internal/metadata/*", "internal/catalogue/*"],
    ),
    "P09-T029": (
        "Mount editor route calculation behind the Java decision (only public routing is mounted) and exceed "
        "anonymous and editor route/concurrency quotas through the full Caddy/ApiGateway/edge path, including "
        "arbitrary-option bypass attempts; inspect logs, traces, metrics and errors for raw coordinates, tokens and "
        "private route metadata using unique sensitive canaries.",
        ["internal/edge/routing.go", "internal/routing/*", "internal/platform/httpapi/telemetry.go"],
    ),
    "P14-T019": (
        "Mount route/matrix/trace(match)/isochrone/export behind the Java decision with separate anonymous and "
        "scoped-client budgets, then alternate identities, options, path encodings, query ordering and connection "
        "reuse to try to exceed concurrency and work budgets; assert canonical 429/413/422 at the documented limits.",
        ["internal/edge/routing.go", "internal/routing/analysis.go", "internal/platform/httpapi/controls.go"],
    ),
    "P10-T043": (
        "Build and activate a second routing graph G2 that changes controlled edge IDs/geometry while a compatible "
        "G1 control exists; retry controlled routes and assert the compatibility gate recompiles/reviews against G2 "
        "or blocks publication, that bare G1 edge IDs are not reused and that required policy is not dropped.",
        ["internal/routingcontrols/*", "internal/graphupgrade/*", "cmd/maps-graph"],
    ),
    "P12-T030": (
        "On the owned persistent stack, complete save/publish/calculate journeys with Java actors, restart the edge "
        "API, PostGIS, cache and routing engine in turn, and repeat public/editor reads; assert acknowledged "
        "areas/metadata/saved paths/grants survive, overlays reconcile to the committed revision and readiness is "
        "honest during each dependency's startup.",
        ["harness only unless a defect is found"],
    ),
    "P15-T015": (
        "Run two edge replicas and two job workers behind Caddy with recorded readiness/drain deadlines; terminate a "
        "serving node during route/read/write/job operations; assert retried idempotent operations converge, "
        "acknowledged state is preserved, an unready replacement gets no traffic and in-flight failures are reported truthfully.",
        ["deploy composition (replicas)", "cmd/maps-edge drain", "cmd/maps-jobs"],
    ),
    "P15-T021": (
        "Record the per-hop deadline/retry/circuit-breaker policy for edge->PostGIS, edge->routing engine and "
        "edge->Java Identity, then partition and delay each link with Docker network controls while reads and "
        "idempotent writes run; assert bounded jittered retries, bounded queues/resources, and no successful empty "
        "answer, duplicate write or authorisation fallback.",
        ["internal/identity/java*.go", "internal/platform/*", "harness partition injection"],
    ),
    "P15-T012": (
        "Implement the recovery security fence and lost-revocation/withdrawal reconciliation it references, take a "
        "backup spanning a grant revocation, a published withdrawal and a graph-binding update, restore a point that "
        "predates a lost security update into an isolated owned stack, keep protected serving fenced until "
        "reconciled, then run public/editor map/route/history/export checks and inspect release context.",
        ["new recovery fence", "cmd/maps-db", "cmd/maps-backup-object"],
    ),
}


def canonical_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def mapping_for(row, prior):
    procedure = row["original_procedure"]
    result = {}
    for section in ("preconditions", "steps", "expected"):
        for index, criterion in enumerate(procedure[section]):
            key = f"{section}:{index}"
            previous = (prior or {}).get("acceptance_mapping", {}).get(key)
            if previous and previous.get("criterion") == criterion:
                entry = dict(previous)
            else:
                entry = {
                    "criterion": criterion,
                    "classification": "needs_runtime",
                    "production_entry_point": None,
                    "planned_test": None,
                    "independent_expected_outcome": None,
                    "existing_coverage": list(row.get("existing_test_keys") or []),
                }
            entry["criterion_sha256"] = hashlib.sha256(criterion.encode()).hexdigest()
            entry["remaining_checks"] = ["Owned combined Java/Go runtime acceptance remains required for: " + criterion]
            result[key] = entry
    return result


def main():
    ledger_bytes = LEDGER.read_bytes()
    baseline = json.loads(ledger_bytes)
    shutil.copyfile(LEDGER, HERE / "BASELINE-LEDGER.json")
    rows = {row["scenario_id"]: row for row in baseline["rows"]}
    packages = {row["id"]: row for row in json.loads(TRACKER.read_text())["work_packages"]}
    prior = {row["scenario_id"]: row for row in json.loads(PRIOR_PLAN.read_text())["targets"]}
    targets = []
    for identity, (scope, files) in TARGETS.items():
        row = rows[identity]
        assert row["status"] != "passed", identity
        procedure = row["original_procedure"]
        dependencies = {wid: packages[wid]["dependencies"] for wid in procedure["work_package_ids"]}
        assert dependencies == row["dependencies"], identity
        reused = prior.get(identity)
        if reused:
            assert reused["original_procedure"] == procedure and reused["dependencies"] == row["dependencies"], identity
        targets.append({
            "scenario_id": identity,
            "owner": row["owner"],
            "ledger_status": row["status"],
            "original_procedure": procedure,
            "original_procedure_sha256": canonical_hash(procedure),
            "original_procedure_file_sha256_note": "Canonical compact JSON SHA-256; the verbatim object is retained above.",
            "dependencies": row["dependencies"],
            "candidate_proofs": row.get("candidate_proofs") or [],
            "inherited_gap": row.get("inherited_gap"),
            "transitive_external_gates": row.get("transitive_external_gates") or [],
            "acceptance_mapping": mapping_for(row, reused),
            "checklist_path": row.get("checklist_path"),
            "validation_path": row.get("validation_path"),
            "full_scenario_passed": False,
            "remaining_work": [scope],
            "implementation_scope": files,
            "supporting_reports": [],
        })
    previous_path = ROOT / "execution/CURRENT-BATCH.json"
    previous = json.loads(previous_path.read_text())
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    plan = {
        "schema_version": 1,
        "batch_id": "maps-nine-resilience",
        "status": "in_progress",
        "ledger_path": "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json",
        "tracker_path": "docs/implementation-plan/PLAN-TRACKER.json",
        "baseline_ledger": {
            "path": "execution/maps-priority/nine-resilience/BASELINE-LEDGER.json",
            "sha256": hashlib.sha256(ledger_bytes).hexdigest(),
        },
        "baseline_counts": {key: baseline[key] for key in ("current_passed", "new_passed", "remaining")},
        "baseline_main": head,
        "previous_batch": {
            "plan": "execution/maps-priority/p15-t005-derivatives/PLAN.json",
            "checkpoint": "execution/maps-priority/p15-t005-derivatives/CHECKPOINT.json",
            "active_plan_before_this_batch": "execution/CURRENT-BATCH.json",
            "active_batch_id": previous.get("batch_id"),
            "active_plan_sha256": hashlib.sha256(previous_path.read_bytes()).hexdigest(),
        },
        "verification": {"heavy_concurrency": 1, "shared_gates": "once_after_related_changes"},
        "review": "execution/maps-priority/nine-resilience/PREFLIGHT.md",
        "dependency_disposition": {
            "local_original_procedures": "Each target permits an owned test environment. Missing product pieces (outbox consumer, Java-scoped analysis/editor routing mounts, replica drain, recovery fence) are implementation work, not blockers. No source, data-rights, workload-budget or deployment admission is inferred.",
            "not_selected": "P15-T031 and XC-T020 need an adopted RPO/RTO (none recorded; user decision). P15-T024 needs MC-01 D08. P14-T004..T007/T017/T018/T020/T021/T023 and P15-T011 need a rated tier/workload budget (G-PRODUCTION-WORKLOAD-BUDGET). P15-T030 needs full core closure. P15-T020 needs an external host. See PREFLIGHT.md.",
        },
        "targets": targets,
    }
    write_json(HERE / "PLAN.json", plan)
    write_json(ROOT / "execution/CURRENT-BATCH.json", plan)
    print(json.dumps({"targets": list(TARGETS), "baseline_sha256": plan["baseline_ledger"]["sha256"], "counts": plan["baseline_counts"], "head": head}, indent=2))


if __name__ == "__main__":
    main()

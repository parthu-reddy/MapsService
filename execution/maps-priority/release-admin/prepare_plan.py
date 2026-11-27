#!/usr/bin/env python3
"""Freeze the release-admin delivery batch.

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
HERE = ROOT / "execution/maps-priority/release-admin"
LEDGER = ROOT / "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json"
PRIOR_PLAN = ROOT / "execution/maps-priority/20261124T085933Z-code-and-tests/PLAN.json"
TRACKER = ROOT / "docs/implementation-plan/PLAN-TRACKER.json"

# Ordered by dependency: the release-admin mount first, then active-release serving, then the worker credential;
# P15-T002 is independent.
TARGETS = {
    "P13-T028": (
        "Mount the release-set (prepare/review/publish/revert) and layer-catalogue (create/import, QA jobs, review, "
        "switch/revert) operations behind the Java decision on the Go edge, with private ApiGateway routes. On one "
        "fresh owned stack, call every endpoint directly and through Caddy as anonymous, viewer, owner editor, second "
        "editor, MFA publisher, publisher without MFA and operator; forge role/header/path variants and manifests with "
        "path/url/unknown fields or unregistered/ineligible artifact hashes; assert only authorised current-revision "
        "operations move the active set and the audit names the trusted actor.",
        ["internal/edge/releases.go (new)", "internal/releases/*", "internal/catalogue/*", "ApiGateway MapsRoutes.java"],
    ),
    "P13-T025": (
        "Make the advertised public release follow platform.release_active, with release and authorisation revision in "
        "cache identity. Warm public and private (renderer) caches for S1, revoke a grant while S2 activates, switch, "
        "roll back, and request the same URLs/IDs with several actors and old cache keys; assert nothing stale, private "
        "or withdrawn is revived and current grants are rechecked before projection.",
        ["P13-T028 mount", "internal/publicmaps/*", "internal/mapassets/*", "cmd/maps-edge"],
    ),
    "P15-T024": (
        "User decision 27 Nov: no external scoped machine credentials. Add rotation/revocation for the internal export "
        "worker credential; from an independent second origin render style/TileJSON/XYZ/glyph/sprite/range assets "
        "(MIME/CORS/encoding/cache/206/304), exceed the public quota, and use revoked and rotated-out worker "
        "credentials against private/resource/machine routes with the unknown-credential answer (CP-049).",
        ["internal/delivery/jobs.go", "spatial.machine_credentials migration", "independent client fixture"],
    ),
    "P15-T002": (
        "User decision 27 Nov: rebuild and rescan. Rebuild the five images with mandatory critical/high findings on "
        "newer or minimal bases, rescan with the existing fail-closed gate, produce an immutable AMD64 digest set with a "
        "functional architecture check, and review licence/support and trust boundaries. Closes only if the findings "
        "are actually resolved; no waiver.",
        ["deploy images / Dockerfiles", "scripts supply-chain scan gate"],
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
        "batch_id": "maps-release-admin",
        "status": "in_progress",
        "ledger_path": "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json",
        "tracker_path": "docs/implementation-plan/PLAN-TRACKER.json",
        "baseline_ledger": {
            "path": "execution/maps-priority/release-admin/BASELINE-LEDGER.json",
            "sha256": hashlib.sha256(ledger_bytes).hexdigest(),
        },
        "baseline_counts": {key: baseline[key] for key in ("current_passed", "new_passed", "remaining")},
        "baseline_main": head,
        "previous_batch": {
            "plan": "execution/maps-priority/nine-resilience/PLAN.json",
            "checkpoint": "execution/maps-priority/nine-resilience/CHECKPOINT.json",
            "active_plan_before_this_batch": "execution/CURRENT-BATCH.json",
            "active_batch_id": previous.get("batch_id"),
            "active_plan_sha256": hashlib.sha256(previous_path.read_bytes()).hexdigest(),
        },
        "verification": {"heavy_concurrency": 1, "shared_gates": "once_after_related_changes"},
        "review": "execution/maps-priority/release-admin/PREFLIGHT.md",
        "dependency_disposition": {
            "local_original_procedures": "Each target permits an owned test environment. Missing product pieces (release/catalogue admin mount, active-release serving, worker credential rotation, image rebuilds) are implementation work, not blockers. No source, data-rights, workload-budget, staging or deployment admission is inferred.",
            "not_selected": "See PREFLIGHT.md: P15-T007/P12-T029 need real staging (user 27 Nov); P15-T008/P15-T023 need adoption of the drafted policies; P15-T031/XC-T020 need RPO/RTO; P15-T025 and language rows parked; P14 workload rows and P15-T011 need a workload budget; P15-T020 an external host; P15-T026 a human operator; P15-T001/P15-T030 final gates; P13-T011 deferred.",
        },
        "targets": targets,
    }
    write_json(HERE / "PLAN.json", plan)
    write_json(ROOT / "execution/CURRENT-BATCH.json", plan)
    print(json.dumps({"targets": list(TARGETS), "baseline_sha256": plan["baseline_ledger"]["sha256"], "counts": plan["baseline_counts"], "head": head}, indent=2))


if __name__ == "__main__":
    main()

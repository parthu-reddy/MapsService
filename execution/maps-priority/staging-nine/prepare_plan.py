#!/usr/bin/env python3
"""Freeze the staging-nine delivery batch (user, 11 December 2026: "Yes, set it up").

Nine original procedures that can run against the deployed Oracle staging stack at maps.labouffe.in:
P15-T007, P12-T029 and P15-T002 run without new user input; P15-T008 and P15-T023 wait on the user adopting
the drafted telemetry and moderation policies; P14-T004, P14-T005, P14-T006 and P14-T017 wait on H28-LOAD (the
temporary OCI rule for the operator Mac). Copies the current ledger as the baseline, copies each original procedure
verbatim, and maps every original precondition, step and expected assertion to its production entry point, planned
test and independent expected outcome. Refuses to run if a target is already passed or its dependencies moved.
"""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "execution/maps-priority/staging-nine"
LEDGER = ROOT / "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json"
STAGING = "Oracle staging (maps.labouffe.in, deploy/compose.production.json, scripts/deploy/stack.py)"
LOAD_WAIT = "Waits on H28-LOAD (OG28 HumanResponsibility): temporary OCI ingress rule for the operator Mac /32 on 443."
TELEMETRY_WAIT = "Waits on the user adopting docs/development/TELEMETRY-RETENTION-POLICY-DRAFT.md (3 Dec decision: runs only after adoption)."
MODERATION_WAIT = "Waits on the user adopting docs/development/PUBLICATION-MODERATION-POLICY-DRAFT.md (3 Dec decision: runs only after adoption)."
LOAD = "scripts/performance/open-arrival.mjs + mixed-public-load.mjs, config/operator/production-workload.v1.json, driven by harness/load.py"

# key -> (classification, production entry point, planned test, independent expected outcome, waits_on or None)
MAPPING = {
    "P15-T007": {
        "preconditions:0": ("staging_deployed", STAGING, "harness/boundary.py inventory: compose services, Caddy routes, DB roles/grants, Martin sources",
                            "The deployed staging stack has ingress, service DB grants and Martin public sources; their inventory is recorded from the VM.", None),
        "steps:0": ("staging_public_network", "Caddy + Cloudflare ingress; ApiGateway maps profile; Martin catalogue", "harness/boundary.py probe: direct TCP to every server port, /catalog and private source names, internal service paths, role/query bypass parameters, database role attempts",
                    "Every attempt from the public network is recorded with its answer.", None),
        "expected:0": ("staging_public_network", "Caddy route allowlist; PostGIS grants for the Martin read role", "harness/boundary.py assertions",
                       "Only documented public paths answer; the Martin public read role is refused SELECT on every private table.", None),
        "expected:1": ("staging_public_network", "ApiGateway route classification; edge ACL", "harness/boundary.py bypass assertions",
                       "Internal URLs, role query parameters and forged headers answer like an unknown resource or are refused; no private row is returned.", None),
    },
    "P12-T029": {
        "preconditions:0": ("staging_deployed", "Pinned Playwright browsers (tests/e2e), maps.labouffe.in, an independent second origin", "harness/browsers.py preflight: pinned browser builds, origin, staging release",
                            "Chromium, Firefox and WebKit builds are the pinned ones; the staging origin serves the current release.", None),
        "steps:0": ("staging_browser", "apps/web against staging", "Existing compatibility/workflow Playwright suites pointed at staging, all three engines",
                    "Public and editor workflows including downloads, private overlays, styles, copy link and conditional asset loading run in each engine.", None),
        "expected:0": ("staging_browser", "apps/web; edge ACL", "Per-engine matrix with identical data/ACL assertions",
                       "Each engine passes the same assertions, or the engine's gate stays open with its first failure retained.", None),
        "expected:1": ("scope_statement", "n/a", "Matrix scope field", "The record states that headless runs do not certify real-mobile GPU/performance.", None),
    },
    "P15-T002": {
        "preconditions:0": ("ci_and_staging", "config/toolchain/stack-images.json pins; publish-images workflow SBOMs; scripts/security/supply_chain.py", "harness/supply.py inventory of the pinned staging digests and their SBOMs",
                            "Every running staging image is a pinned digest with an SBOM; the exposed data-flow inventory exists.", None),
        "steps:0": ("ci_and_staging", "scripts/security/supply_chain.py and ci_scan.py", "Rescan the currently pinned images; licence/support review; trust-boundary review incl. Java IdentityService/ApiGateway dependencies",
                    "Findings, licences, support status and trust boundaries are recorded per image.", None),
        "expected:0": ("ci_and_staging", "supply-chain gate", "harness/supply.py gate", "No unresolved critical/high finding; closes only if actually resolved (3 Dec: never by waiver).", None),
        "expected:1": ("ci_and_staging", "stack.py image checks", "harness/supply.py digest/architecture check",
                       "Every running image is an immutable digest whose architecture is tested on the VM; no floating tag.", None),
    },
    "P14-T004": {
        "preconditions:0": ("staging_load", LOAD, "harness/load.py smoke mix 425 tiles / 50 postal / 20 routes / 5 writes per second for 60 s", "The declared mix is generated exactly.", LOAD_WAIT),
        "steps:0": ("staging_load", LOAD, "harness/load.py smoke against the origin", "Open-arrival 500 rps against staging with dropped iterations recorded.", LOAD_WAIT),
        "expected:0": ("staging_load", LOAD, "harness/load.py report", "Exact mix, achieved/attempted rate, errors and sampled data/ACL correctness are reported.", LOAD_WAIT),
        "expected:1": ("staging_load", LOAD, "harness/load.py report", "Zero-5xx condition assessed honestly; no soak/availability claim.", LOAD_WAIT),
    },
    "P14-T005": {
        "preconditions:0": ("staging_load", "config/operator/production-workload.v1.json; national release on staging", "harness/load.py rated preflight", "The rated tier, dynamic mix and India release are the adopted ones.", LOAD_WAIT),
        "steps:0": ("staging_load", LOAD, "harness/load.py rated: warmup then 30 minutes, distinct actors, broad geography", "The run is recorded end to end.", LOAD_WAIT),
        "expected:0": ("staging_load", LOAD, "harness/load.py per-endpoint report", "p50/p95/p99/max and 4xx/429/5xx/timeouts per endpoint against the adopted budgets.", LOAD_WAIT),
        "expected:1": ("staging_load", LOAD, "harness/load.py capacity statement", "Hardware/data limits block the capacity rating explicitly; no tiny-fixture substitute.", LOAD_WAIT),
    },
    "P14-T006": {
        "preconditions:0": ("staging_load", LOAD, "Baseline from the P14-T005 run; test-environment limits frozen", "Baseline and safe limits are recorded before stress.", LOAD_WAIT),
        "steps:0": ("staging_load", LOAD, "harness/load.py stress: step to saturation, hold, return to baseline", "The full ramp is recorded.", LOAD_WAIT),
        "expected:0": ("staging_load", "edge/gateway admission limits", "harness/load.py stress assertions", "Queues, in-flight and connections stay bounded; 429/backpressure is explicit.", LOAD_WAIT),
        "expected:1": ("staging_load", "edge/gateway admission limits", "harness/load.py recovery assertions", "Latency/resources return to baseline within budget; no acknowledged write lost, no private response mixed.", LOAD_WAIT),
    },
    "P14-T017": {
        "preconditions:0": ("staging_load", "edge/gateway cache and fallback limits", "harness/load.py cache preflight", "Fallback limits and refill strategy are frozen; the cache can be failed.", LOAD_WAIT),
        "steps:0": ("staging_load", LOAD, "harness/load.py stampede: drop cache, synchronised hotspot misses during rated traffic", "The drill is recorded.", LOAD_WAIT),
        "expected:0": ("staging_load", "edge admission", "harness/load.py stampede assertions", "Answers stay correct within capacity; excess is shed explicitly.", LOAD_WAIT),
        "expected:1": ("staging_load", "PostGIS connection limits; cache keys", "harness/load.py DB and cache assertions", "Connection/retry flood cannot collapse the DB; no stale private/public cache mixing.", LOAD_WAIT),
    },
    "P15-T008": {
        "preconditions:0": ("user_decision", "docs/development/TELEMETRY-RETENTION-POLICY-DRAFT.md", "Adoption recorded in INPUT-DECISIONS.md", "The policy is adopted by the user.", TELEMETRY_WAIT),
        "steps:0": ("staging_deployed", "edge/gateway/identity structured logs, metrics", "harness/telemetry.py: private routes/addresses/metadata and induced errors, then scan normal output and export",
                    "All normal telemetry for the exercised requests is captured.", TELEMETRY_WAIT),
        "expected:0": ("staging_deployed", "internal/platform telemetry redaction", "harness/telemetry.py redaction scan", "No token, raw private coordinate, address or arbitrary metadata in ordinary output.", TELEMETRY_WAIT),
        "expected:1": ("staging_deployed", "metrics labels; diagnostic retention", "harness/telemetry.py label and retention checks", "Bounded non-sensitive labels; retained diagnostics follow the adopted access/expiry policy.", TELEMETRY_WAIT),
    },
    "P15-T023": {
        "preconditions:0": ("user_decision", "docs/development/PUBLICATION-MODERATION-POLICY-DRAFT.md", "Adoption recorded in INPUT-DECISIONS.md", "The policy is adopted with separate editor and publisher roles.", MODERATION_WAIT),
        "steps:0": ("staging_deployed", "metadata publication/correction/withdrawal APIs", "harness/moderation.py: publish, correct, report, withdraw, retention/deletion, dispute",
                    "Each operation is exercised with the adopted roles.", MODERATION_WAIT),
        "expected:0": ("staging_deployed", "projections, history, audit, backups", "harness/moderation.py consistency checks", "The policy holds across current projections, history, audit and backups.", MODERATION_WAIT),
        "expected:1": ("staging_deployed", "metadata labels", "harness/moderation.py label checks", "Editor-entered records are never labelled official or verified; unresolved policy blocks publication.", MODERATION_WAIT),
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
    HERE.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(LEDGER, HERE / "BASELINE-LEDGER.json")
    rows = {row["scenario_id"]: row for row in baseline["rows"]}
    packages = {row["id"]: row for row in json.loads((ROOT / "docs/implementation-plan/PLAN-TRACKER.json").read_text())["work_packages"]}
    targets = []
    for identity, mapping in MAPPING.items():
        row = rows[identity]
        assert row["status"] != "passed", identity
        procedure = row["original_procedure"]
        assert {wid: packages[wid]["dependencies"] for wid in procedure["work_package_ids"]} == row["dependencies"], identity
        acceptance, waits = {}, set()
        for section in ("preconditions", "steps", "expected"):
            for index, criterion in enumerate(procedure[section]):
                key = f"{section}:{index}"
                kind, entry_point, planned, outcome, waits_on = mapping[key]
                if waits_on:
                    waits.add(waits_on)
                acceptance[key] = {"criterion": criterion, "criterion_sha256": hashlib.sha256(criterion.encode()).hexdigest(), "classification": kind,
                                   "production_entry_point": entry_point, "planned_test": planned, "independent_expected_outcome": outcome,
                                   "existing_coverage": list(row.get("existing_test_keys") or []),
                                   "waits_on": waits_on,
                                   "remaining_checks": ["Run against Oracle staging and record the observations: " + criterion]}
        assert set(mapping) == set(acceptance), identity
        targets.append({
            "scenario_id": identity, "owner": row["owner"], "ledger_status": row["status"], "original_procedure": procedure,
            "original_procedure_sha256": canonical_hash(procedure),
            "original_procedure_file_sha256_note": "Canonical compact JSON SHA-256; the verbatim object is retained above.",
            "dependencies": row["dependencies"], "candidate_proofs": row.get("candidate_proofs") or [], "inherited_gap": row.get("inherited_gap"),
            "transitive_external_gates": row.get("transitive_external_gates") or [], "acceptance_mapping": acceptance,
            "checklist_path": row.get("checklist_path"), "validation_path": row.get("validation_path"), "full_scenario_passed": False,
            "waits_on": sorted(waits),
            "remaining_work": sorted(waits) + ["Run the complete original procedure against Oracle staging and record a receipt that passes the ledger audit."],
            "implementation_scope": ["execution/maps-priority/staging-nine/harness/", "product fixes the runs expose"],
            "supporting_reports": [],
        })
    previous_path = ROOT / "execution/CURRENT-BATCH.json"
    previous = json.loads(previous_path.read_text())
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    plan = {
        "schema_version": 1, "batch_id": "maps-staging-nine", "status": "in_progress",
        "ledger_path": "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json", "tracker_path": "docs/implementation-plan/PLAN-TRACKER.json",
        "baseline_ledger": {"path": "execution/maps-priority/staging-nine/BASELINE-LEDGER.json", "sha256": hashlib.sha256(ledger_bytes).hexdigest()},
        "baseline_counts": {key: baseline[key] for key in ("current_passed", "new_passed", "remaining")},
        "baseline_main": head,
        "previous_batch": {"plan": "execution/maps-priority/compressed-bodies/PLAN.json", "checkpoint": "execution/maps-priority/compressed-bodies/CHECKPOINT.json",
                           "active_plan_before_this_batch": "execution/CURRENT-BATCH.json", "active_batch_id": previous.get("batch_id"),
                           "active_plan_sha256": hashlib.sha256(previous_path.read_bytes()).hexdigest()},
        "verification": {"heavy_concurrency": 1, "shared_gates": "once_after_related_changes"},
        "review": "execution/maps-priority/staging-nine/DECISIONS.md",
        "dependency_disposition": {
            "staging": "Oracle staging (Phases 1-12) is deployed with national search, postal and routing, which the 3 Dec 'keep open until real staging exists' decision for P15-T007 and P12-T029 waited on. No source, data-rights or production admission is inferred.",
            "user_inputs": [LOAD_WAIT, TELEMETRY_WAIT, MODERATION_WAIT],
            "untrusted_manifests": "Untracked evidence/P1x/*/manifest.json files dated 12 Nov 2026 claim 'passed' for open procedures (e.g. P15-T002 with command 'supply_chain.py --help'). They are not ledger receipts and are not reused as proof.",
            "not_selected": "P14-T007 (8-hour soak) is the next load target after this batch. P14-T018/T020/T021/T023 and P15-T011/T020/T025/T026/T030/T001 depend on P14-W06. P15-T020 also needs the deferred expiry alert. P11-T008/T009 and XC-T026 are parked; P15-T031 and XC-T020 'Not now'; P13-T011 waits for final validation.",
        },
        "targets": targets,
    }
    write_json(HERE / "PLAN.json", plan)
    write_json(ROOT / "execution/CURRENT-BATCH.json", plan)
    print(json.dumps({"targets": list(MAPPING), "baseline_sha256": plan["baseline_ledger"]["sha256"], "counts": plan["baseline_counts"], "head": head}, indent=2))


if __name__ == "__main__":
    main()

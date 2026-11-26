#!/usr/bin/env python3
"""Freeze the P15-T005 delivery batch: baseline ledger copy, original procedure and mapping."""
import hashlib
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "execution/maps-priority/p15-t005-derivatives"
LEDGER = ROOT / "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json"
SOURCE_PLAN = ROOT / "execution/maps-priority/20261124T085933Z-code-and-tests/PLAN.json"
TARGET_IDS = ["P15-T005"]
SCOPES = {
    "P15-T005": (
        "On the owned Caddy, Java IdentityService/ApiGateway, Go edge and PostGIS composition, build the "
        "actor x operation x visibility matrix over every mounted derivative of a private area, its metadata "
        "record, a saved route, export jobs and a withdrawn public note: direct, list, overlay/resource tile, "
        "search, export, history, inspection, route, rebinding (metadata subject and spatial relations) and jobs. "
        "Enumerate real and unknown IDs for anonymous, viewer, editors A/B, publisher, revoked, expired and "
        "machine actors, alternate organisation headers and change resource context by revoking a grant; assert "
        "each refusal equals the unknown-ID answer, no private attribute/geometry/count/job result/withdrawn "
        "note appears in any public or refused response, private responses are not cacheable and the public "
        "tile and projection bytes are unchanged."
    ),
}


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def main():
    ledger_bytes = LEDGER.read_bytes()
    baseline_path = HERE / "BASELINE-LEDGER.json"
    shutil.copyfile(LEDGER, baseline_path)
    baseline = json.loads(ledger_bytes)
    rows = {row["scenario_id"]: row for row in baseline["rows"]}
    source = json.loads(SOURCE_PLAN.read_text())
    selected = {row["scenario_id"]: row for row in source["targets"] if row["scenario_id"] in TARGET_IDS}
    assert set(selected) == set(TARGET_IDS)
    targets = []
    for identity in TARGET_IDS:
        row = selected[identity]
        # The 24 November plan copied the procedure verbatim; refuse if the ledger has moved since.
        assert row["original_procedure"] == rows[identity]["original_procedure"]
        assert row["dependencies"] == rows[identity]["dependencies"]
        canonical = json.dumps(row["original_procedure"], sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        row["original_procedure_sha256"] = hashlib.sha256(canonical).hexdigest()
        for key, mapping in row["acceptance_mapping"].items():
            section, index = key.split(":")
            mapping["remaining_checks"] = [
                "Combined owned runtime acceptance remains required for " + row["original_procedure"][section][int(index)]
            ]
        row["remaining_work"] = [SCOPES[identity]]
        row["implementation_scope"] = [
            "execution/maps-priority/p15-t005-derivatives/harness/",
            "execution/maps-priority/next-java-combined-runtime/harness/runtime.py (imported unchanged: Client, actors, SQL and credential helpers)",
        ]
        targets.append(row)
    previous_path = ROOT / "execution/CURRENT-BATCH.json"
    previous = json.loads(previous_path.read_text())
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    plan = {
        "schema_version": 1,
        "batch_id": "maps-p15-t005-derivatives",
        "status": "in_progress",
        "ledger_path": "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json",
        "tracker_path": "docs/implementation-plan/PLAN-TRACKER.json",
        "baseline_ledger": {
            "path": "execution/maps-priority/p15-t005-derivatives/BASELINE-LEDGER.json",
            "sha256": hashlib.sha256(ledger_bytes).hexdigest(),
        },
        "baseline_counts": {key: baseline[key] for key in ("current_passed", "new_passed", "remaining")},
        "baseline_main": head,
        "previous_batch": {
            "plan": "execution/maps-priority/next-java-combined-runtime/PLAN.json",
            "checkpoint": "execution/maps-priority/next-java-combined-runtime/CHECKPOINT.json",
            "active_plan_before_this_batch": "execution/CURRENT-BATCH.json",
            "active_batch_id": previous.get("batch_id"),
            "active_plan_sha256": hashlib.sha256(previous_path.read_bytes()).hexdigest(),
        },
        "verification": {"heavy_concurrency": 1, "shared_gates": "once_after_related_changes"},
        "review": "execution/maps-priority/p15-t005-derivatives/PREFLIGHT.md",
        "dependency_disposition": {
            "local_original_procedures": "P15-T005 permits owned synthetic fixtures; its parent packages P15-W01/P15-W04 being in progress or planned does not by itself block a locally executable security procedure. No data-rights or publication-retention admission is inferred.",
            "not_selected": "P15-T024 needs a rendering second-origin client and a machine-credential rotation interface the product does not offer (MC-01 D08 open); P08-T041 and XC-T002 need an outbox consumer that has no product caller (access.Store.Dispatch); P09-T029 needs editor route calculation, which the edge does not mount. See PREFLIGHT.md.",
        },
        "targets": targets,
    }
    write_json(HERE / "PLAN.json", plan)
    write_json(ROOT / "execution/CURRENT-BATCH.json", plan)
    print(json.dumps({"targets": TARGET_IDS, "baseline_sha256": plan["baseline_ledger"]["sha256"], "counts": plan["baseline_counts"]}, indent=2))


if __name__ == "__main__":
    main()

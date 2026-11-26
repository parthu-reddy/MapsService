#!/usr/bin/env python3
"""Record the P15-T005 evidence run: receipt, ledger row, plan and every shared projection.

Order (CP-048): run this only after every supporting report is final, then run
`acceptance_batch.py --finish` as the last command before commit.

1. Refuses unless the evidence run's report passed with production_ready=false, and copies it with
   the exact-image runtime record into final-<run>/.
2. Writes evidence/P15/scenarios/P15-T005/p15-t005-derivatives/{observations,manifest}.json.
3. Turns the ledger row to passed only if review_maps_core.audit_manifest accepts that receipt;
   counts are recomputed from the rows.
4. Updates the plan, execution/CURRENT-BATCH.json, STATE, CHECKPOINT, the OG29 validation status
   and checklist lines, REMAINING.json and this batch's CHECKPOINT.json. Running it again changes nothing.
The validation/JSON helpers are imported unchanged from the previous batch's sync_projections.py.
"""
import datetime as dt
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/implementation"))
sys.path.insert(0, str(ROOT / "execution/maps-priority/next-java-combined-runtime/harness"))
from review_maps_core import Files, audit_manifest  # noqa: E402
from sync_projections import dump, load, set_status  # noqa: E402

BATCH = "p15-t005-derivatives"
OUT = ROOT / "execution/maps-priority" / BATCH
LEDGER = ROOT / "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json"
PLAN = OUT / "PLAN.json"
STATE, CHECKPOINT = ROOT / "execution/STATE.json", ROOT / "execution/CHECKPOINT.json"
SID = "P15-T005"
RECEIPT = f"evidence/P15/scenarios/{SID}/{BATCH}/manifest.json"
CHECKLIST = ROOT / "phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/checklist.md"
INPUTS = [
    f"execution/maps-priority/{BATCH}/harness/derivatives.py",
    f"execution/maps-priority/{BATCH}/harness/stack.py",
    "execution/maps-priority/next-java-combined-runtime/harness/runtime.py",
    "internal/edge/areas.go",
    "internal/edge/routing.go",
    "internal/edge/handler.go",
    "internal/delivery/handler.go",
    "internal/delivery/jobs.go",
    "internal/delivery/grants.go",
    "internal/areas/overlay.go",
    "internal/metadata/http.go",
    "internal/metadata/enrichment.go",
    "internal/relations/private.go",
    "internal/savedroutes/write_http.go",
    "internal/access/access.go",
    "internal/identity/java_relay.go",
    "internal/identity/fixture_credential_test.go",
    "cmd/maps-edge/main.go",
]
LIMITATIONS = [
    "Owned synthetic inputs on one local Caddy, Java IdentityService, Java ApiGateway, Go edge and PostGIS composition; not production readiness, data-rights or publication-retention admission.",
    "One edge replica and no shared HTTP cache exist in this composition; the cache assertions are the response headers (every private 200 says no-store, nothing protected is public or has max-age) and the byte-identity of public reads, not a CDN or replica fleet.",
    "Maps has no tenant or organisation context in its source; the tenant variant sends two organisation header values on every ID-addressed request and asserts identical bodies.",
    "The expired credential comes from the owned-fixture tool internal/identity/fixture_credential_test.go; IdentityService does not issue it.",
    "The owned gateway raises MAPS_GATEWAY_SIGN_IN_CLIENT_RPH to 600 because every harness actor signs in from one proxy address; production keeps 30.",
    "The guard proofs (mutation-*.log) ran on the iteration stack, where the fixed publisher's per-phone OTP counter was cleared between runs (fixture-reset-1.txt); the evidence run used a fresh stack with no reset.",
]
DECISION = ("Original procedure passed on the owned Java/Go composition: 8 actors x every mounted derivative of a private area, "
            "its metadata record, a saved route, export jobs and a withdrawn public note (direct, list, resource and overlay tile, search, "
            "export, history, inspection, route, rebinding, jobs). Every refusal equals the unknown-ID answer under two organisation "
            "headers with no persisted change; unrelated actors' lists and searches are unchanged by another actor's private records; "
            "a revoked grant closes the viewer's derivatives and its own job result; public reads stay byte-identical.")


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def write_receipt():
    report = load(OUT / f"{SID}-runtime.json")
    assert report["scenario"] == SID and report["passed"] is True and report["production_ready"] is False
    runtime = load(OUT / "runtime.json")
    started = (OUT / "final-started.txt").read_text().strip()
    finished = (OUT / "final-finished.txt").read_text().strip()
    final = OUT / ("final-" + started.replace(":", "").replace("-", ""))
    final.mkdir(exist_ok=True)
    for name in (f"{SID}-runtime.json", "runtime.json", "runtime-final.log"):
        shutil.copyfile(OUT / name, final / name)
    base = Path("evidence/P15/scenarios") / SID / BATCH
    (ROOT / base).mkdir(parents=True, exist_ok=True)
    observations = base / "observations.json"
    shutil.copyfile(OUT / f"{SID}-runtime.json", ROOT / observations)
    manifest = {
        "schema_version": 1,
        "id": SID,
        "status": "passed",
        "scope": (f"Original procedure passed on the owned synthetic Caddy, Java IdentityService {runtime['java_heads']['IdentityService'][:7]}, "
                  f"Java ApiGateway {runtime['java_heads']['ApiGateway'][:7]}, Go edge and PostGIS composition built from Maps {runtime['maps_head'][:7]}."),
        "command": ["python3", f"execution/maps-priority/{BATCH}/harness/derivatives.py"],
        "started_at_utc": started.replace("Z", "+00:00"),
        "finished_at_utc": finished.replace("Z", "+00:00"),
        "inputs_sha256": {path: sha(path) for path in INPUTS},
        "artifacts": [{"path": str(p), "sha256": sha(p)} for p in (observations, *(f.relative_to(ROOT) for f in sorted(final.iterdir())))],
        "limitations": LIMITATIONS,
    }
    text = json.dumps(manifest, indent=2) + "\n"
    target = ROOT / base / "manifest.json"
    if not target.exists() or target.read_text() != text:
        target.write_text(text)
    return final


def main():
    final = write_receipt()
    files = Files(ROOT)
    manifest = load(ROOT / RECEIPT)
    errors = audit_manifest(files, manifest)
    assert not errors, errors
    ledger, plan = load(LEDGER), load(PLAN)
    row = next(r for r in ledger["rows"] if r["scenario_id"] == SID)
    if row["status"] != "passed":
        row.update(status="passed", decision=DECISION, verified_receipt=RECEIPT)
        passed = sum(r["status"] == "passed" for r in ledger["rows"])
        ledger.update(new_passed=passed, current_passed=ledger["baseline_passed"] + passed, remaining=ledger["delivery_target"] - passed,
                      updated_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
        dump(LEDGER, ledger)
    assert row["verified_receipt"] == RECEIPT
    target = plan["targets"][0]
    target["full_scenario_passed"] = True
    target["supporting_reports"] = [{"path": RECEIPT, "sha256": sha(RECEIPT)}]
    plan["status"] = "unfinished"  # --finish decides; the batch has no other target
    dump(PLAN, plan)
    shutil.copyfile(PLAN, ROOT / "execution/CURRENT-BATCH.json")
    state, checkpoint = load(STATE), load(CHECKPOINT)
    previous = state["scenarios"].get(SID)
    entry = {"status": "passed", "scope": manifest["scope"], "evidence_path": RECEIPT, "run_id": final.name.removeprefix("final-")}
    if previous and previous.get("evidence_path") != RECEIPT:
        entry["previous_state"] = previous
    state["scenarios"][SID] = entry
    depth = "../" * (len(Path(row["validation_path"]).parts) - 1)
    set_status(ROOT / row["validation_path"], SID, f"original acceptance passed on the owned Java/Go composition. [Evidence]({depth}{RECEIPT}).")
    text = CHECKLIST.read_text()
    line = "- [ ] `P15-T005` — Private resource path matrix includes every derivative; execute all variants."
    done = ("- [x] `P15-T005` — Private resource path matrix includes every derivative; execute all variants. **Passed 26 November 2026** on the owned "
            f"Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; [receipt](../../../{RECEIPT}), [decisions](../../../execution/maps-priority/{BATCH}/DECISIONS.md). `production_ready=false`.")
    if line in text:
        CHECKLIST.write_text(text.replace(line, done))
    assert done in CHECKLIST.read_text()
    counts = {k: ledger[k] for k in ("current_passed", "new_passed", "remaining")}
    projection = OUT / "REMAINING.json"
    dump(projection, {"counts": counts, "ledger": str(LEDGER.relative_to(ROOT)),
                      "remaining_procedures": [{"scenario_id": r["scenario_id"], "owner": r["owner"], "status": r["status"]} for r in ledger["rows"] if r["status"] != "passed"],
                      "production_ready": False})
    batch_checkpoint = OUT / "CHECKPOINT.json"
    dump(batch_checkpoint, {"status": "complete", "batch_id": BATCH, "counts": counts, "original_passes_added": 1, "closed_targets": [SID],
                            "remaining_targets": [], "finish": f"execution/maps-priority/{BATCH}/finish-1.json", "production_ready": False})
    next_action = (f"Batch {BATCH} closed P15-T005. The next ready original procedures need product work first: an outbox consumer "
                   "(P08-T041, XC-T002), editor route calculation on the edge (P09-T029) or a machine-credential lifecycle interface (P15-T024); "
                   "see execution/maps-priority/p15-t005-derivatives/PREFLIGHT.md. P15-T007 and P13-T025/T028 stay blocked.")
    pointer = {"status": "complete", "checkpoint": str(batch_checkpoint.relative_to(ROOT)), "counts": counts, "open": []}
    for record in (state, checkpoint):
        wanted = (str(projection.relative_to(ROOT)), next_action, pointer)
        if (record.get("current_maps_remaining_projection"), record.get("next_safe_action"), record.get("current_maps_p15_t005_derivatives")) != wanted:
            record["current_maps_remaining_projection"], record["next_safe_action"], record["current_maps_p15_t005_derivatives"] = wanted
            record["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    dump(STATE, state)
    dump(CHECKPOINT, checkpoint)
    print(json.dumps({"closed": [SID], "counts": counts, "receipt": RECEIPT, "final_run": str(final.relative_to(ROOT))}))


if __name__ == "__main__":
    main()

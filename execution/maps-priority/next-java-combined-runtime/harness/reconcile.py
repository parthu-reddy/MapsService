#!/usr/bin/env python3
"""Reconcile the canonical ledger and the batch plan with audited receipts.

Only a receipt that review_maps_core.audit_manifest accepts can turn a ledger row
to passed. Counts are recomputed from the rows, never edited by hand. The
plan is updated in place (prepare_plan.py is not rerun) and copied to
execution/CURRENT-BATCH.json.
"""
import datetime as dt
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/implementation"))
from review_maps_core import Files, audit_manifest  # noqa: E402

OUT = ROOT / "execution/maps-priority/next-java-combined-runtime"
LEDGER = ROOT / "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json"
PLAN = OUT / "PLAN.json"
BATCH = "next-java-combined-runtime"
PHASE = {"P05-T022": "P05", "P05-T028": "P05", "P10-T023": "P10", "P15-T003": "P15", "XC-T010": "P15", "XC-T013": "P15"}
DECISIONS = {
    "P05-T022": "Original procedure passed on the owned Java/Go composition: A→B→A and organisation-switch reads authorise per actor, organisation headers never change the representation, B's refusal equals absence, no pooled connection is left in a transaction and request code changes database settings only per transaction.",
    "P10-T023": "Original procedure passed on the owned Java/Go composition: 9 actors × private/draft/public records across direct/list/map/route/search/history/export reads and mutation; record-level grants (new area_metadata grant kind) gate access and edit; the published projection is anonymous and carries no private record values.",
    "P15-T003": "Original procedure passed on the owned Java/Go composition: issuer, audience, untrusted key, expiry and unknown kid each get 401 on every protected route mounted in this composition (69; the 2 conditional road-publication routes are absent here) with no persisted change; key rotation overlap admits old and new, revocation refuses the old key without anonymous fallback.",
    "XC-T010": "Original procedure passed on the owned Java/Go composition: during an IdentityService outage valid, expired and unknown-key mutations get 503 AUTHORITY_UNAVAILABLE with no persisted change while TileJSON, a vector tile, the style and capabilities stay byte-identical; rotation recovery admits the new key and refuses the revoked one.",
    "XC-T013": "Original procedure passed on the owned Java/Go composition: hostile Host/forwarded headers never reach URLs, origins or redirects; style and TileJSON stay byte-identical and point only at the trusted origin; attacker-origin and missing-CSRF cookie mutations are refused with no persisted change while the trusted origin succeeds.",
}
P05_T028_BLOCKER = {
    "reason": "ApiGateway MapsGatewayFilter refuses every request carrying Content-Encoding with 415 REQUEST_ENCODING_REFUSED before reading the body, so the original compressed L-1/L/L+1 cases never reach an expanded-size limit and the compressed L+1 case cannot return 413. The uncompressed cases meet the procedure. Whether public ingress should accept compressed request bodies (and then enforce the expanded limit) or the refusal is the intended contract is a product decision that is not recorded anywhere.",
    "affected_criteria": ["preconditions:1", "expected:0"],
    "evidence_path": "execution/maps-priority/next-java-combined-runtime/P05-T028-BLOCKER.md",
}


def main():
    files = Files(ROOT)
    ledger = json.loads(LEDGER.read_text())
    plan = json.loads(PLAN.read_text())
    targets = {t["scenario_id"]: t for t in plan["targets"]}
    closed = []
    for scenario, phase in PHASE.items():
        receipt = f"evidence/{phase}/scenarios/{scenario}/{BATCH}/manifest.json"
        if not (ROOT / receipt).is_file():
            continue
        manifest = json.loads((ROOT / receipt).read_text())
        errors = audit_manifest(files, manifest)
        assert not errors and manifest["id"] == scenario, (scenario, errors)
        row = next(r for r in ledger["rows"] if r["scenario_id"] == scenario)
        assert row["status"] != "passed", (scenario, "already passed")
        row.update(status="passed", decision=DECISIONS[scenario], verified_receipt=receipt)
        target = targets[scenario]
        target["full_scenario_passed"] = True
        target["supporting_reports"] = [{"path": receipt, "sha256": hashlib.sha256((ROOT / receipt).read_bytes()).hexdigest()}]
        closed.append(scenario)
    if "P05-T028" not in closed:
        targets["P05-T028"]["blocker"] = P05_T028_BLOCKER
        targets["P05-T028"]["full_scenario_passed"] = False
    passed = sum(r["status"] == "passed" for r in ledger["rows"])
    ledger["new_passed"] = passed
    ledger["current_passed"] = ledger["baseline_passed"] + passed
    ledger["remaining"] = ledger["delivery_target"] - passed
    ledger["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    LEDGER.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n")
    plan["status"] = "unfinished"
    PLAN.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n")
    shutil.copyfile(PLAN, ROOT / "execution/CURRENT-BATCH.json")
    print(json.dumps({"closed": closed, "current_passed": ledger["current_passed"], "new_passed": passed, "remaining": ledger["remaining"]}))


if __name__ == "__main__":
    main()

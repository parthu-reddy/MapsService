#!/usr/bin/env python3
"""Record the compressed-bodies batch: receipts, ledger rows, plan targets and every shared projection.

Order (CP-048): run only after every supporting report is final in compressed-bodies/final/, then run
`acceptance_batch.py --finish`.

  python3 record.py SID [SID ...]     (SIDs: P05-T028, XC-T011)

For each SID it refuses unless that SID's final report passed, copies the report and the exact-image runtime record into
final/, writes evidence/<phase>/scenarios/<SID>/compressed-bodies/{observations,manifest}.json, turns the ledger row to
passed only if review_maps_core.audit_manifest accepts that receipt, updates the plan target, the validation status line
and the checklist line, and rewrites the shared projections. Re-running changes nothing.
"""
import datetime as dt
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/implementation"))
sys.path.insert(0, str(ROOT / "execution/maps-priority/next-java-combined-runtime/harness"))
from review_maps_core import Files, audit_manifest  # noqa: E402
from sync_projections import dump, load, set_status  # noqa: E402

BATCH = "compressed-bodies"
OUT = ROOT / "execution/maps-priority" / BATCH
PLAN = OUT / "PLAN.json"
STATE, CHECKPOINT = ROOT / "execution/STATE.json", ROOT / "execution/CHECKPOINT.json"
FINAL = OUT / "final"
COMMON = [f"execution/maps-priority/{BATCH}/harness/stack.py", "execution/maps-priority/next-java-combined-runtime/harness/runtime.py",
          "internal/identity/java_relay.go", "cmd/maps-edge/main.go"]
NATIVE = ["scripts/arearevisions/probe.py", "scripts/implementation/probe_metadata_editor.py"]
# Direct service path (no gateway): passed native PostGIS runs of the two suites, run on 3 December 2026 against the same source.
NATIVE_RUNS = {"XC-T011": ["evidence/P08/revision-runs/20261203T081357.468581Z", "evidence/P10/editor-native-runs/20261203T081528.912050Z"]}
SCENARIOS = {
    "P05-T028": {
        "phase": "P05", "harness": "bodies.py",
        "inputs": [f"execution/maps-priority/{BATCH}/harness/bodies.py", "internal/platform/httpapi/controls.go", "internal/identity/java_relay.go",
                   "internal/edge/areas.go", "internal/edge/routing.go", "internal/identity/java_area_contract_test.go",
                   f"execution/maps-priority/{BATCH}/mutations.json"],
        "checklist": "phased-plan/02_PlatformAndSecurity/OG05_IdentityAndResourcePermissions/checklist.md",
                "limitations": [
            "Owned synthetic stack; the gateway raises MAPS_GATEWAY_SIGN_IN_CLIENT_RPH to 600 because every harness actor signs in from one proxy address; production keeps 30.",
            "The compressed variant uses gzip, the only coding the product accepts (user decision 3 December 2026); other codings are refused 415 and are not part of the procedure.",
            "Not production readiness, source, data-rights or deployed-staging acceptance.",
        ],
        "decision": ("Original procedure passed on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition after compressed request bodies were "
                     "reinstated (user decision 3 December 2026): seven actors x public/A-private/granted resources x plain and gzip x decompressed L-1/L/L+1. "
                     "L+1 plain or inflated is 413 PAYLOAD_TOO_LARGE from the gateway with zero edge events and unchanged SQL; L-1 and L proceed only for a "
                     "signed-in owner and apply whole (trailing spaces kept); anonymous and revoked callers get 401 without a body read."),
    },
    "XC-T011": {
        "phase": "P15", "harness": "bodies.py",
        "inputs": [f"execution/maps-priority/{BATCH}/harness/bodies.py", "internal/platform/httpapi/controls.go", "internal/areas/admission.go",
                   "internal/areas/editor.go", "internal/areas/saved_http.go", "internal/areas/repair_http.go", "internal/areas/replace_http.go",
                   "internal/areapublication/http.go", "internal/areas/compressed_native_integration_test.go",
                   "internal/metadata/lifecycle_native_integration_test.go", "internal/identity/edge_composition_test.go",
                   f"execution/maps-priority/{BATCH}/mutations.json"],
        "checklist": "phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/checklist.md",
        "limitations": [
            "Ingress was exercised through Caddy and ApiGateway on the owned stack for every body route of the edge inventory; the direct service path was exercised by the native PostGIS suites (area revisions and metadata editor), not by calling the edge container without the gateway.",
            "Owned synthetic stack; not production readiness, source, data-rights or deployed-staging acceptance.",
        ],
        "decision": ("Original procedure passed after compressed request bodies were reinstated (user decision 3 December 2026): through Caddy and the Java gateway "
                     "every body route answers 413 PAYLOAD_TOO_LARGE for small gzip bodies that expand past the route limit, with no edge event, no table change and "
                     "bounded gateway/edge memory; the Go edge handlers behind the shared controls do the same on owned PostGIS with zero identity calls and SQL acquires."),
    },
}


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def write_receipt(sid):
    spec = SCENARIOS[sid]
    report = load(FINAL / f"{sid}-runtime.json")
    assert report["scenario"] == sid and report["passed"] is True, sid
    # A SID run on its own stack keeps that stack's record as <SID>-stack.json; final/runtime.json stays the
    # earlier receipts' artifact.
    own = FINAL / f"{sid}-stack.json"
    runtime = load(own if own.exists() else FINAL / "runtime.json")
    started, finished = (FINAL / f"{sid}-started.txt").read_text().strip(), (FINAL / f"{sid}-finished.txt").read_text().strip()
    base = Path(f"evidence/{spec['phase']}/scenarios") / sid / BATCH
    (ROOT / base).mkdir(parents=True, exist_ok=True)
    observations = base / "observations.json"
    shutil.copyfile(FINAL / f"{sid}-runtime.json", ROOT / observations)
    artifacts = [observations, *(p.relative_to(ROOT) for p in sorted(FINAL.iterdir()) if p.name.startswith(sid if own.exists() else (sid, "runtime")))]
    for run in NATIVE_RUNS.get(sid, []):
        report = load(ROOT / run / "report.json")
        assert report["outcome"].startswith("passed") and report["errors"] == [], run
        artifacts += [Path(run) / "report.json", Path(run) / "native-integration.stdout"]
    manifest = {
        "schema_version": 1,
        "id": sid,
        "status": "passed",
        "scope": (f"Original procedure passed on the owned synthetic Caddy, Java IdentityService {runtime['java_heads']['IdentityService'][:7]}, "
                  f"Java ApiGateway {runtime['java_heads']['ApiGateway'][:7]}, Go edge and PostGIS composition built from Maps {runtime['maps_head'][:9]}."),
        "command": ["python3", f"execution/maps-priority/{BATCH}/harness/{spec['harness']}"],
        "started_at_utc": started,
        "finished_at_utc": finished,
        "inputs_sha256": {path: sha(path) for path in sorted(set(COMMON + spec["inputs"]))},
        "artifacts": [{"path": str(p), "sha256": sha(p)} for p in artifacts],
        "limitations": spec["limitations"],
    }
    text = json.dumps(manifest, indent=2) + "\n"
    target = ROOT / base / "manifest.json"
    if not target.exists() or target.read_text() != text:
        target.write_text(text)
    return str(base / "manifest.json")


def main():
    sids = sys.argv[1:]
    assert sids and all(s in SCENARIOS for s in sids), sids
    files = Files(ROOT)
    receipts = {}
    for sid in sids:
        receipts[sid] = write_receipt(sid)
        errors = audit_manifest(files, load(ROOT / receipts[sid]))
        assert not errors, (sid, errors)
    plan = load(PLAN)
    ledger = load(ROOT / plan["ledger_path"])
    for sid in sids:
        row = next(r for r in ledger["rows"] if r["scenario_id"] == sid)
        if row["status"] != "passed":
            row.update(status="passed", decision=SCENARIOS[sid]["decision"], verified_receipt=receipts[sid])
        assert row["verified_receipt"] == receipts[sid]
    passed = sum(r["status"] == "passed" for r in ledger["rows"])
    if ledger["new_passed"] != passed:
        ledger.update(new_passed=passed, current_passed=ledger["baseline_passed"] + passed, remaining=ledger["delivery_target"] - passed,
                      updated_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    dump(ROOT / plan["ledger_path"], ledger)
    for target in plan["targets"]:
        if target["scenario_id"] in sids:
            target["full_scenario_passed"] = True
            target["supporting_reports"] = [{"path": receipts[target["scenario_id"]], "sha256": sha(receipts[target["scenario_id"]])}]
    plan["status"] = "unfinished"  # --finish decides
    dump(PLAN, plan)
    shutil.copyfile(PLAN, ROOT / "execution/CURRENT-BATCH.json")
    state, checkpoint = load(STATE), load(CHECKPOINT)
    for sid in sids:
        manifest = load(ROOT / receipts[sid])
        previous = state["scenarios"].get(sid)
        entry = {"status": "passed", "scope": manifest["scope"], "evidence_path": receipts[sid], "run_id": (FINAL / f"{sid}-started.txt").read_text().strip()}
        if previous and previous.get("evidence_path") not in (None, receipts[sid]):
            entry["previous_state"] = previous
        elif previous and "previous_state" in previous:
            entry["previous_state"] = previous["previous_state"]
        state["scenarios"][sid] = entry
        row = next(r for r in ledger["rows"] if r["scenario_id"] == sid)
        depth = "../" * (len(Path(row["validation_path"]).parts) - 1)
        set_status(ROOT / row["validation_path"], sid, f"original acceptance passed on the owned Java/Go composition. [Evidence]({depth}{receipts[sid]}).")
        checklist = ROOT / SCENARIOS[sid]["checklist"]
        lines = checklist.read_text().split("\n")
        index = next(i for i, text in enumerate(lines) if text.startswith(f"- [ ] `{sid}`") or text.startswith(f"- [x] `{sid}`"))
        title = lines[index].split("**", 1)[0].replace("- [ ]", "- [x]", 1).rstrip()
        done = (f"{title} **Passed 3 December 2026** on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition after the user's "
                f"3 December decision reinstated compressed request bodies; [receipt](../../../{receipts[sid]}). `production_ready=false`.")
        if lines[index] != done:
            lines[index] = done
            checklist.write_text("\n".join(lines))
        assert done in checklist.read_text(), sid
    counts = {k: ledger[k] for k in ("current_passed", "new_passed", "remaining")}
    projection = OUT / "REMAINING.json"
    dump(projection, {"counts": counts, "ledger": plan["ledger_path"],
                      "remaining_procedures": [{"scenario_id": r["scenario_id"], "owner": r["owner"], "status": r["status"]} for r in ledger["rows"] if r["status"] != "passed"],
                      "production_ready": False})
    closed = [t["scenario_id"] for t in plan["targets"] if t["full_scenario_passed"]]
    remaining = [t["scenario_id"] for t in plan["targets"] if not t["full_scenario_passed"]]
    batch_checkpoint = OUT / "CHECKPOINT.json"
    dump(batch_checkpoint, {"status": "unfinished" if remaining else "complete", "batch_id": BATCH, "counts": counts, "closed_targets": closed,
                            "remaining_targets": remaining, "handoff": f"execution/maps-priority/{BATCH}/HANDOFF.md", "production_ready": False})
    next_action = (f"Batch {BATCH}: {', '.join(closed)} passed. Open: {', '.join(remaining) or 'none'} — see execution/maps-priority/{BATCH}/HANDOFF.md "
                   "for the exact next steps.")
    pointer = {"status": "unfinished" if remaining else "complete", "checkpoint": str(batch_checkpoint.relative_to(ROOT)), "counts": counts, "open": remaining}
    for record in (state, checkpoint):
        wanted = (str(projection.relative_to(ROOT)), next_action, pointer)
        if (record.get("current_maps_remaining_projection"), record.get("next_safe_action"), record.get("current_maps_release_admin")) != wanted:
            record["current_maps_remaining_projection"], record["next_safe_action"], record["current_maps_release_admin"] = wanted
            record["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    dump(STATE, state)
    dump(CHECKPOINT, checkpoint)
    print(json.dumps({"closed": sids, "counts": counts, "receipts": receipts}))


if __name__ == "__main__":
    main()

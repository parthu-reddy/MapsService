#!/usr/bin/env python3
"""Record the nine-resilience evidence run (harness/final.py): receipts, ledger rows, plan and shared projections.

Order (CP-048): run only after final.py finished; then `acceptance_batch.py --finish` last.
1. For each closed target, refuses unless its final report passed with production_ready=false, then writes
   evidence/<phase>/scenarios/<SID>/nine-resilience/{observations,manifest}.json over the final-<run>/ artifacts.
2. Turns a ledger row to passed only if review_maps_core.audit_manifest accepts its receipt; counts are recomputed.
3. Updates PLAN.json (copied to execution/CURRENT-BATCH.json), STATE, CHECKPOINT, each owning validation status and
   checklist line, REMAINING.json and this batch's CHECKPOINT.json. Running it again changes nothing.
Targets not closed here keep their remaining work; this recorder never marks them.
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

BATCH = "nine-resilience"
OUT = ROOT / "execution/maps-priority" / BATCH
H = f"execution/maps-priority/{BATCH}/harness/"
LEDGER = ROOT / "execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json"
PLAN = OUT / "PLAN.json"
STATE, CHECKPOINT = ROOT / "execution/STATE.json", ROOT / "execution/CHECKPOINT.json"
COMMON = [H + "stack.py", H + "final.py", "execution/maps-priority/p15-t005-derivatives/harness/stack.py",
          "execution/maps-priority/next-java-combined-runtime/harness/runtime.py", "execution/maps-priority/p15-t005-derivatives/harness/derivatives.py",
          "scripts/dev/local_identity_stack.py", "deploy/compose.production.json", "cmd/maps-edge/main.go", "cmd/maps-edge/readiness.go"]
COMMON_LIMITS = [
    "Owned synthetic inputs on one local Caddy, Java IdentityService, Java ApiGateway, two Go edge replicas, PostGIS, routing and four analysis engines on the synthetic routing fixture graph; not production readiness, data-rights or capacity admission.",
    "The owned gateway raises MAPS_GATEWAY_SIGN_IN_CLIENT_RPH to 600 because every harness actor signs in from one proxy address; production keeps 30.",
    "The evidence run (final-<run>/) used the same stack build as two preceding heavy.py iterations (logs/heavy-5.log, a first failure: one 502 UPSTREAM_UNAVAILABLE from SslHandshakeTimeoutException on the 500 ms gateway-to-edge mTLS handshake bound during 16 parallel isochrones at host load ~11.6; logs/heavy-6.log passed); every harness signs in fresh actors and budgets are per-minute windows, and runtime.json pins the images.",
    "Reactor-netty pools gateway connections to the first resolved edge address, so the second replica takes traffic after the first refuses connections (failover, not load balancing); the drills stop or kill the replica that is serving to make both replicas carry load.",
]
TARGETS = {
    "P14-T019": {
        "report": "P14-T019-runtime.json", "command": [H + "heavy.py"],
        "inputs": [H + "heavy.py", "internal/mapadmission/admission.go", "internal/mapadmission/memory.go", "internal/edge/heavy.go", "config/contracts/controls.v1.json"],
        "limits": ["Budgets are per fixed database minute window; each block is placed inside one window and asserted not to cross it.",
                   "The anonymous budget's cross-replica proof stops replica 1 mid-block (graceful drain) because the gateway would otherwise send every request to it."],
        "decision": ("Original procedure passed on the owned two-edge Java/Go stack: one shared route budget across both replicas held against alternating "
                     "calculate/directions, options, key order, forged X-Maps-Client, spoofed forwarded-for, connection reuse and nine path encodings (429 RATE_LIMITED "
                     "or a non-200 refusal); each analysis kept its own budget; scoped actors on the editor family and the scoped export budget across area export, "
                     "resource export and export jobs held at 60; the per-client network budget bound alternating identities at 600; declared oversize bodies got 413 "
                     "without consuming budget and an invalid optimise got 400/422."),
        "line": "- [ ] `P14-T019` — Per-endpoint heavy quotas cannot be bypassed; execute all variants.",
    },
    "P09-T029": {
        "report": "P09-T029-runtime.json", "command": [H + "heavy.py"],
        "inputs": [H + "heavy.py", "internal/mapadmission/admission.go", "internal/edge/heavy.go", "internal/platform/httpapi/telemetry.go", "docs/development/TELEMETRY.md", "config/contracts/controls.v1.json"],
        "limits": ["Traces: no tracing exporter is configured (gateway management.tracing.enabled=false; the Go services export none), so the trace check is the logged trace_id equal to the request id."],
        "decision": ("Original procedure passed on the owned two-edge Java/Go stack: anonymous and editor route quotas and analysis concurrency refused at the documented "
                     "boundaries (429 RATE_LIMITED, ROUTING_BUSY backpressure) without bypass through options; route, trace, token and saved-route canaries were absent "
                     "from every container log and from edge/routing metric labels."),
        "line": "- [ ] `P09-T029` — Routing quotas and sensitive location telemetry; execute all variants.",
    },
    "P08-T041": {
        "report": "P08-T041-runtime.json", "command": [H + "outbox.py"],
        "inputs": [H + "outbox.py", "internal/outbox/worker.go", "internal/access/mutation.go", "internal/areas/overlay.go", "internal/platform/database/sql/migrations/0007_audit_outbox_and_retries.sql"],
        "limits": ["The geometry/metric oracle is GeographicLib 2.1 (geodesic area/perimeter of each ring) from the retained wheel, independent of PostGIS.",
                   "Redelivery is forced by clearing delivered_at for the scenario's events; the planted stale watermark (outbox-plant-stale-watermark.log) proves the comparison oracle fails on a real defect."],
        "decision": ("Original procedure passed on the owned two-edge Java/Go stack: editors A/B and a separate publisher double-clicked save/replace/publish with one key "
                     "each (one logical revision each, a late replay equal); every event was redelivered by the outbox worker and persisted rows and watermarks stayed "
                     "byte-identical; the overlay showed one current identity at the committed revision to authorised actors and none to others; geometry metrics of "
                     "the hole/island fixtures matched an independent geodesic oracle."),
        "line": "- [ ] `P08-T041` — Duplicate save clicks and outbox retry do not duplicate overlays; execute all variants.",
    },
    "P15-T015": {
        "report": "P15-T015-runtime.json", "command": [H + "nodeloss.py"],
        "inputs": [H + "nodeloss.py", H + "outbox.py", "internal/platform/server/server.go", "internal/outbox/worker.go", "internal/edge/heavy.go"],
        "limits": ["The unready replacement is produced by starting the stopped replica with its identity network disconnected; Docker DNS still lists it, and its listener opens only after its first passing readiness check.",
                   "Each edge replica is both API and outbox worker; export jobs execute on the API path (POST /api/v1/resource-jobs/{id}/execute)."],
        "decision": ("Original procedure passed on the owned two-edge Java/Go stack: while route, read, idempotent write and export-job loops ran, the serving replica "
                     "was drained, restarted unready (no listener, no request served) and recovered, and the then-serving replica was SIGKILLed with a burst in "
                     "flight; every acknowledged write is exactly one stored revision, no logical write committed twice, every job converged, the outbox drained "
                     "with no dead letter, and each in-flight failure was a bounded attributed 502/503/504 or a lost connection (ApiGateway 338ab26 answers a lost "
                     "edge with 502 UPSTREAM_UNAVAILABLE)."),
        "line": "- [ ] `P15-T015` — Node loss drains work without losing acknowledged state; execute all variants.",
    },
    "P12-T030": {
        "report": "P12-T030-runtime.json", "command": [H + "restart.py"],
        "inputs": [H + "restart.py", H + "outbox.py", "internal/identity/java_readiness.go", "internal/identity/java_relay.go", "internal/areas/overlay.go", "internal/platform/server/server.go"],
        "limits": ["The identity Redis is configured without persistence (--save \"\" --appendonly no), so its restart ends sessions; the same subjects sign in again.",
                   "Public tiles stay available during the PostGIS outage because Martin serves the immutable public snapshot; that is the real public service, not a substitute."],
        "decision": ("Original procedure passed on the owned two-edge Java/Go stack: after area save/replace, grant, metadata publish, saved route, directions and "
                     "public reads, the API tier (both edges and the gateway), PostGIS, the identity cache and the five engines each restarted; outage answers were "
                     "attributed 502/503 or real answers from unaffected services, edges waited for readiness before listening, and every committed read, the overlay "
                     "at the committed revision and the persisted area state equalled the pre-restart baseline."),
        "line": "- [ ] `P12-T030` — Restart preserves full public and editor journeys; execute all variants.",
    },
}


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def final_run():
    started = (OUT / "final-started.txt").read_text().strip()
    finished = (OUT / "final-finished.txt").read_text().strip()
    final = OUT / ("final-" + started.replace(":", "").replace("-", ""))
    steps = load(final / "steps.json")
    assert all(s["exit"] == s["expected_exit"] for s in steps) and len(steps) == 5, steps
    return started, finished, final


def write_receipt(sid, spec, started, finished, final, runtime):
    report = load(final / spec["report"])
    assert report["scenario"] == sid and report["passed"] is True and report["production_ready"] is False
    phase = sid.split("-")[0]
    base = Path("evidence") / phase / "scenarios" / sid / BATCH
    (ROOT / base).mkdir(parents=True, exist_ok=True)
    observations = base / "observations.json"
    shutil.copyfile(final / spec["report"], ROOT / observations)
    logs = [final / s for s in ("steps.json", "runtime.json")] + sorted(final.glob("*.log"))
    if sid == "P08-T041":
        logs.append(final / "outbox-plant-stale-watermark.log")
    manifest = {
        "schema_version": 1, "id": sid, "status": "passed",
        "scope": (f"Original procedure passed on the owned synthetic Caddy, Java IdentityService {runtime['java_heads']['IdentityService'][:7]}, Java ApiGateway "
                  f"{runtime['java_heads']['ApiGateway'][:7]}, two Go edge replicas, PostGIS and routing/analysis composition built from Maps {runtime['maps_head'][:8]}."),
        "command": ["python3", *spec["command"]],
        "started_at_utc": started.replace("Z", "+00:00"), "finished_at_utc": finished.replace("Z", "+00:00"),
        "inputs_sha256": {path: sha(path) for path in sorted(set(COMMON + spec["inputs"]))},
        "artifacts": [{"path": str(p), "sha256": sha(p)} for p in (observations, final.relative_to(ROOT) / spec["report"], *sorted({l.relative_to(ROOT) for l in logs}))],
        "limitations": COMMON_LIMITS + spec["limits"],
    }
    text = json.dumps(manifest, indent=2) + "\n"
    target = ROOT / base / "manifest.json"
    if not target.exists() or target.read_text() != text:
        target.write_text(text)
    return str(base / "manifest.json")


def main():
    started, finished, final = final_run()
    runtime = load(final / "runtime.json")
    files = Files(ROOT)
    ledger, plan = load(LEDGER), load(PLAN)
    state, checkpoint = load(STATE), load(CHECKPOINT)
    closed = []
    for sid, spec in TARGETS.items():
        receipt = write_receipt(sid, spec, started, finished, final, runtime)
        manifest = load(ROOT / receipt)
        errors = audit_manifest(files, manifest)
        assert not errors, (sid, errors)
        row = next(r for r in ledger["rows"] if r["scenario_id"] == sid)
        if row["status"] != "passed":
            row.update(status="passed", decision=spec["decision"], verified_receipt=receipt)
        assert row["verified_receipt"] == receipt
        target = next(t for t in plan["targets"] if t["scenario_id"] == sid)
        target["full_scenario_passed"] = True
        target["supporting_reports"] = [{"path": receipt, "sha256": sha(receipt)}]
        previous = state["scenarios"].get(sid)
        entry = {"status": "passed", "scope": manifest["scope"], "evidence_path": receipt, "run_id": final.name.removeprefix("final-")}
        if previous and previous.get("evidence_path") != receipt:
            entry["previous_state"] = previous
        if state["scenarios"].get(sid, {}).get("evidence_path") != receipt:
            state["scenarios"][sid] = entry
        validation = ROOT / row["validation_path"]
        depth = "../" * (len(Path(row["validation_path"]).parts) - 1)
        set_status(validation, sid, f"original acceptance passed on the owned two-edge Java/Go composition. [Evidence]({depth}{receipt}).")
        checklist = ROOT / target["checklist_path"]
        text = checklist.read_text()
        done = (spec["line"].replace("- [ ]", "- [x]") + f" **Passed 26 November 2026** on the owned two-edge Caddy/Java Identity/Java Gateway/Go edge/PostGIS "
                f"composition; [receipt]({depth}{receipt}), [decisions]({depth}execution/maps-priority/{BATCH}/DECISIONS.md). `production_ready=false`.")
        if spec["line"] in text:
            checklist.write_text(text.replace(spec["line"], done))
        assert done in checklist.read_text(), sid
        closed.append(sid)
    passed = sum(r["status"] == "passed" for r in ledger["rows"])
    counts_now = dict(new_passed=passed, current_passed=ledger["baseline_passed"] + passed, remaining=ledger["delivery_target"] - passed)
    if any(ledger[k] != v for k, v in counts_now.items()):
        ledger.update(**counts_now, updated_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    dump(LEDGER, ledger)
    plan["status"] = "unfinished"  # --finish decides; four targets keep remaining work
    dump(PLAN, plan)
    shutil.copyfile(PLAN, ROOT / "execution/CURRENT-BATCH.json")
    counts = {k: ledger[k] for k in ("current_passed", "new_passed", "remaining")}
    open_targets = [t["scenario_id"] for t in plan["targets"] if not t["full_scenario_passed"]]
    projection = OUT / "REMAINING.json"
    dump(projection, {"counts": counts, "ledger": str(LEDGER.relative_to(ROOT)),
                      "remaining_procedures": [{"scenario_id": r["scenario_id"], "owner": r["owner"], "status": r["status"]} for r in ledger["rows"] if r["status"] != "passed"],
                      "production_ready": False})
    batch_checkpoint = OUT / "CHECKPOINT.json"
    dump(batch_checkpoint, {"status": "unfinished", "batch_id": BATCH, "counts": counts, "original_passes_added": len(closed), "closed_targets": closed,
                            "remaining_targets": [{"scenario_id": t["scenario_id"], "remaining_work": t["remaining_work"]} for t in plan["targets"] if not t["full_scenario_passed"]],
                            "finish": f"execution/maps-priority/{BATCH}/finish-1.json", "production_ready": False})
    next_action = (f"Batch {BATCH} closed {', '.join(closed)}. Remaining ready targets need product work first (see execution/maps-priority/{BATCH}/HANDOFF.md): "
                   "XC-T002 metadata withdrawal across route enrichment/search/export with delayed replay; P15-T021 a per-hop deadline/retry/circuit policy and "
                   "partition drill; P10-T043 a G2 graph upgrade drill; P15-T012 the recovery fence and restore drill.")
    pointer = {"status": "unfinished", "checkpoint": str(batch_checkpoint.relative_to(ROOT)), "counts": counts, "open": open_targets}
    for record in (state, checkpoint):
        wanted = (str(projection.relative_to(ROOT)), next_action, pointer)
        if (record.get("current_maps_remaining_projection"), record.get("next_safe_action"), record.get("current_maps_nine_resilience")) != wanted:
            record["current_maps_remaining_projection"], record["next_safe_action"], record["current_maps_nine_resilience"] = wanted
            record["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    dump(STATE, state)
    dump(CHECKPOINT, checkpoint)
    print(json.dumps({"closed": closed, "counts": counts, "open": open_targets, "final_run": str(final.relative_to(ROOT))}))


if __name__ == "__main__":
    main()

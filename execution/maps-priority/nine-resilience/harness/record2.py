#!/usr/bin/env python3
"""Record the second nine-resilience evidence run (harness/final2.py): XC-T002, P15-T021, P15-T012 and P10-T043.

Order (CP-048): run only after final2.py finished; then `acceptance_batch.py --finish` last.
1. For each target, refuses unless its final2 report passed with production_ready=false (P10-T043: the native
   two-graph probe report says passed_graph_upgrade_domain with ControlGraphCompatibility among its passed cases),
   then writes evidence/<phase>/scenarios/<SID>/nine-resilience/{observations,manifest}.json over final2-<run>/.
2. Turns a ledger row to passed only if review_maps_core.audit_manifest accepts its receipt; counts are recomputed.
3. Updates PLAN.json (copied to execution/CURRENT-BATCH.json), STATE, CHECKPOINT, each owning validation status and
   checklist line, REMAINING.json and this batch's CHECKPOINT.json. Running it again changes nothing.
The first run's receipts (record.py, final-20261126T132237Z/) are never touched.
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
COMMON = [H + "stack.py", H + "final2.py", "execution/maps-priority/p15-t005-derivatives/harness/stack.py",
          "execution/maps-priority/next-java-combined-runtime/harness/runtime.py", "scripts/dev/local_identity_stack.py",
          "deploy/compose.production.json", "cmd/maps-edge/main.go", "cmd/maps-edge/recovery.go", "cmd/maps-edge/readiness.go"]
STACK_LIMITS = [
    "Owned synthetic inputs on one local Caddy, Java IdentityService, Java ApiGateway, two Go edge replicas, PostGIS, routing and four analysis engines on the synthetic routing fixture graph; not production readiness, data-rights or capacity admission.",
    "The owned gateway raises MAPS_GATEWAY_SIGN_IN_CLIENT_RPH to 600 because every harness actor signs in from one proxy address; production keeps 30.",
    "Reactor-netty pools gateway connections to the first resolved edge address, so the second replica takes traffic after the first refuses connections (failover, not load balancing); the drills stop or drain the replica that is serving to make both replicas carry load.",
    "Exploratory passes of each drill on earlier builds are kept under logs/ (*-exploratory-*) with every first failure; they are not this receipt's evidence.",
]
TARGETS = {
    "XC-T002": {
        "report": "XC-T002-runtime.json", "command": [H + "withdrawal.py"], "stack": True,
        "inputs": [H + "withdrawal.py", H + "outbox.py", "internal/metadata/lifecycle.go", "internal/roads/metadata.go", "internal/delivery/jobs.go",
                   "internal/outbox/worker.go", "internal/access/mutation.go", "internal/edge/heavy.go"],
        "limits": ["Delivery delay is produced by holding a row lock on each note's invalidation watermark (the sink waits out its lock_timeout and the dispatcher defers the event), then moving those publication events an hour ahead; they are delayed, not lost.",
                   "Search and area export are primed and asserted, but neither carried a published note before the withdrawal: search returns road notes only as private drafts (internal/roads/search.go) and never returns area notes (the spatial summary is areas-only, internal/areas/delivery.go), and the area export showed neither note. A resurrection there is asserted absent, but the published-then-withdrawn transition is exercised on route enrichment and the public note read.",
                   "Withdraw producers mounted in the product are spatial metadata and road metadata; other kinds are not mounted and fail closed (replay_unsupported in the recovery reconciler)."],
        "decision": ("Original procedure passed on the owned two-edge Java/Go stack. With their publication events delayed, published road and area "
                     "notes were primed: anonymous and viewer route enrichment and the public area-note read carried them; owner/viewer resource and metadata "
                     "search and owner/viewer area export were primed and showed neither note (search returns road notes only as private drafts and area notes "
                     "not at all); a note export job is refused (NOT_FOUND, no job row). Both notes were withdrawn while 391 post-acknowledgement "
                     "reads were served by both replicas (attributed by request id); the older publication events were then replayed and delivered. No public "
                     "or viewer projection showed a withdrawn note after the acknowledgement or the replay, search and export stayed without them, owner lists "
                     "show them withdrawn, the watermark stayed at the withdrawal epoch, and every revision, event and reason stays in the owner's history "
                     "(viewer 404, anonymous 401) without leaking through public responses."),
        "line": "- [ ] `XC-T002` — Metadata withdrawal across route search and export; execute all variants.",
    },
    "P15-T021": {
        "report": "P15-T021-runtime.json", "command": [H + "partition.py"], "stack": True, "observations_glob": "partition-observations-*.json",
        "inputs": [H + "partition.py", "internal/platform/hop/hop.go", "internal/platform/hop/policies.go", "internal/platform/httpapi/diagnostic.go",
                   "internal/identity/java_client.go", "internal/routing/directions.go", "docs/development/HOP-POLICY.md"],
        "limits": ["Partition is docker network disconnect and delay is docker pause of the peer (accepts nothing, answers nothing); no packet-level latency injection.",
                   "No hop retry fired on the stack (hop_retries 0 over 231 routing-hop requests); the drill asserts only the retry bound from hop_retry log lines. That a retry is sent only for a never-sent replayable request, at most once, with a pause inside the jitter bounds, is asserted by the hop unit tests (TestRetryOnlyWhenNeverSentReplayableAndBounded) and their mutations, not by this drill."],
        "decision": ("Original procedure passed on the owned two-edge Java/Go stack: gateway->edge, edge->PostGIS, edge->routing and edge->Identity were each "
                     "partitioned and delayed and recovered while directions, capabilities, private reads, idempotent writes, sessions and an ungranted viewer ran. "
                     "No 200 was empty; every one of 183 failures was a bounded attributed 5xx (or 429 with Retry-After) within the 5 s bound (max 3.1 s); no "
                     "hop retry exceeded the bound (none fired); the routing and identity breakers opened, refused with Retry-After (9 open-breaker refusals) and "
                     "closed after recovery; PostGIS connections stayed within the pools; writes carried Idempotency-Keys and every acknowledged write is one "
                     "stored revision with none committed unacknowledged; the ungranted viewer never got the area and no broader authorisation was served."),
        "line": "- [ ] `P15-T021` — Network partition deadlines circuit breaker and bounded retries; execute all variants.",
    },
    "P15-T012": {
        "report": "P15-T012-runtime.json", "command": [H + "restore.py"], "stack": True,
        "inputs": [H + "restore.py", "cmd/maps-edge/recovery_paths.go", "internal/access/journal.go", "internal/securityjournal/journal.go",
                   "internal/securityrecovery/reconcile.go", "internal/recoveryfence/http.go", "internal/metadata/lifecycle.go", "internal/roads/metadata.go",
                   "internal/routingcontrols/store.go", "docs/development/RECOVERY-SECURITY-FENCE.md"],
        "limits": ["The restore point is a cold physical copy of the database volume (database stopped), not PITR; RPO/RTO targets and their measurement belong to P15-T031, which stays open.",
                   "The security journal is a separate local volume on the same host; its off-host durability is not part of this drill.",
                   "Administrator reapproval of a resource scope is not exercised; every scope opened only through journal reconciliation."],
        "decision": ("Original procedure passed on the owned two-edge Java/Go stack: a T0 cold backup predated an acknowledged grant revocation, two published "
                     "withdrawals with reasons, a draft binding edit and a new graph binding (section S2 with note N2). After restoring T0, edges without the journal "
                     "stayed fenced (503 RECOVERY_SECURITY_FENCED on every protected path, public assets served); with the journal each scope opened only after "
                     "replay. Then the pre-loss viewer session lost the area and export, both notes were withdrawn on every projection with the reason in history, "
                     "D was back at its T0 revision, S was matched to the served graph, S2/N2 were absent, a second reconciliation added no event, and the same "
                     "checks passed in normal mode."),
        "line": "- [ ] `P15-T012` — Restore rechecks ACL and graph metadata binding; execute all variants.",
    },
    "P10-T043": {
        "report": "P10-T043-graph-upgrade-report.json", "command": ["scripts/graphupgrade/probe.py", "--native-graphs"], "stack": False,
        "extra": ["P10-T043-policy-graph-compatibility.json"],
        "inputs": ["scripts/graphupgrade/probe.py", "internal/graphupgrade/engine_controls_native_integration_test.go", "internal/graphupgrade/engine_native_integration_test.go",
                   "internal/graphupgrade/native.go", "internal/graphupgrade/worker.go", "internal/routingcontrols/compiler.go", "internal/routingcontrols/store.go"],
        "limits": ["Two engine-built synthetic graphs G1/G2 in the probe's own owned native fixture, not the two-edge stack; not a production graph release.",
                   "Retains the probe report and its policy-graph compatibility artifact; the probe's evidence directory is listed in steps.json."],
        "decision": ("Original procedure passed in the native engine-built two-graph fixture: an approved G1 road_preference control compiled and routed on "
                     "G1, and G2 changes every controlled edge ID or geometry. The graph upgrade quarantined the control (accept refused, availability "
                     "target_reapproval_required); with the G1 approval still present the whole G2 compile failed CONTROL_GRAPH_INCOMPATIBLE (blocked, not "
                     "dropped), the G1 policy was stale on the G2 engine and a G2 rule on the G1 section revision was refused. The author could not approve the "
                     "target revision; after a publisher approved it, the G2 policy was recompiled from the G2 section resolution (no bare G1 ids reused) and "
                     "the controlled route ran on G2."),
        "line": "- [ ] `P10-T043` — Graph change invalidates incompatible controls; execute all variants.",
    },
}


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def final_run():
    started = (OUT / "final2-started.txt").read_text().strip()
    finished = (OUT / "final2-finished.txt").read_text().strip()
    final = OUT / ("final2-" + started.replace(":", "").replace("-", ""))
    steps = load(final / "steps.json")
    assert [s["step"] for s in steps] == ["withdrawal", "partition", "restore", "graphupgrade"], steps
    assert all(s["exit"] == s["expected_exit"] for s in steps), steps
    return started, finished, final


def check_report(sid, spec, final):
    report = load(final / spec["report"])
    if sid == "P10-T043":
        assert report["outcome"] == "passed_graph_upgrade_domain" and not report.get("errors"), report.get("outcome")
        assert "EngineBuiltCataloguesAndReviewedUpgrade/ControlGraphCompatibility" in report["integration_cases_passed"]
    else:
        assert report["scenario"] == sid and report["passed"] is True and report["production_ready"] is False, sid


def write_receipt(sid, spec, started, finished, final, runtime):
    check_report(sid, spec, final)
    phase = sid.split("-")[0]
    base = Path("evidence") / phase / "scenarios" / sid / BATCH
    (ROOT / base).mkdir(parents=True, exist_ok=True)
    observations = base / "observations.json"
    shutil.copyfile(final / spec["report"], ROOT / observations)
    step = {"XC-T002": "withdrawal", "P15-T021": "partition", "P15-T012": "restore", "P10-T043": "graphupgrade"}[sid]
    kept = [final / "steps.json", final / f"{step}.log", *(final / x for x in spec.get("extra", []))]
    if spec["stack"]:
        kept.append(final / "runtime.json")
    if spec.get("observations_glob"):
        observed = sorted(final.glob(spec["observations_glob"]))
        assert len(observed) == 1, ("partition observations", observed)
        kept.extend(observed)
    if spec["stack"]:
        scope = (f"Original procedure passed on the owned synthetic Caddy, Java IdentityService {runtime['java_heads']['IdentityService'][:7]}, Java ApiGateway "
                 f"{runtime['java_heads']['ApiGateway'][:7]}, two Go edge replicas, PostGIS and routing/analysis composition built from Maps {runtime['maps_head'][:8]}.")
        limits = STACK_LIMITS + spec["limits"]
        inputs = COMMON + spec["inputs"]
    else:
        scope = f"Original procedure passed in the native engine-built two-graph fixture (scripts/graphupgrade/probe.py --native-graphs) at Maps {runtime['maps_head'][:8]}."
        limits = spec["limits"]
        inputs = [H + "final2.py"] + spec["inputs"]
    manifest = {
        "schema_version": 1, "id": sid, "status": "passed", "scope": scope,
        "command": ["python3", *spec["command"]],
        "started_at_utc": started.replace("Z", "+00:00"), "finished_at_utc": finished.replace("Z", "+00:00"),
        "inputs_sha256": {path: sha(path) for path in sorted(set(inputs))},
        "artifacts": [{"path": str(p), "sha256": sha(p)} for p in (observations, final.relative_to(ROOT) / spec["report"], *sorted({k.relative_to(ROOT) for k in kept}))],
        "limitations": limits,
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
        entry = {"status": "passed", "scope": manifest["scope"], "evidence_path": receipt, "run_id": final.name.removeprefix("final2-")}
        if previous and previous.get("evidence_path") != receipt:
            entry["previous_state"] = previous
        if state["scenarios"].get(sid, {}).get("evidence_path") != receipt:
            state["scenarios"][sid] = entry
        validation = ROOT / row["validation_path"]
        depth = "../" * (len(Path(row["validation_path"]).parts) - 1)
        where = "the owned two-edge Java/Go composition" if spec["stack"] else "the native engine-built two-graph fixture"
        set_status(validation, sid, f"original acceptance passed on {where}. [Evidence]({depth}{receipt}).")
        checklist = ROOT / target["checklist_path"]
        text = checklist.read_text()
        done = (spec["line"].replace("- [ ]", "- [x]") + f" **Passed 27 November 2026** on {where}; [receipt]({depth}{receipt}), "
                f"[decisions]({depth}execution/maps-priority/{BATCH}/DECISIONS.md). `production_ready=false`.")
        if spec["line"] in text:
            checklist.write_text(text.replace(spec["line"], done))
        assert done in checklist.read_text(), sid
        closed.append(sid)
    passed = sum(r["status"] == "passed" for r in ledger["rows"])
    counts_now = dict(new_passed=passed, current_passed=ledger["baseline_passed"] + passed, remaining=ledger["delivery_target"] - passed)
    if any(ledger[k] != v for k, v in counts_now.items()):
        ledger.update(**counts_now, updated_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    dump(LEDGER, ledger)
    open_targets = [t["scenario_id"] for t in plan["targets"] if not t["full_scenario_passed"]]
    assert not open_targets, open_targets
    plan["status"] = "unfinished"  # --finish decides
    dump(PLAN, plan)
    shutil.copyfile(PLAN, ROOT / "execution/CURRENT-BATCH.json")
    counts = {k: ledger[k] for k in ("current_passed", "new_passed", "remaining")}
    projection = OUT / "REMAINING.json"
    dump(projection, {"counts": counts, "ledger": str(LEDGER.relative_to(ROOT)),
                      "remaining_procedures": [{"scenario_id": r["scenario_id"], "owner": r["owner"], "status": r["status"]} for r in ledger["rows"] if r["status"] != "passed"],
                      "production_ready": False})
    batch_checkpoint = OUT / "CHECKPOINT.json"
    all_closed = [t["scenario_id"] for t in plan["targets"]]
    dump(batch_checkpoint, {"status": "unfinished", "batch_id": BATCH, "counts": counts, "original_passes_added": len(all_closed), "closed_targets": all_closed,
                            "closed_in_final2": closed, "remaining_targets": [],
                            "finish": f"execution/maps-priority/{BATCH}/finish-2.json", "production_ready": False})
    next_action = (f"Batch {BATCH} closed all nine targets ({', '.join(all_closed)}); run acceptance_batch.py --finish, then choose the next "
                   "dependency-ready batch from REMAINING.json. P15-T031 and XC-T020 stay open until the user decides RPO/RTO targets.")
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

#!/usr/bin/env python3
"""Record this batch's evidence runs: receipts, ledger rows, plan targets and every shared projection.

Order (CP-048): run only after every supporting report is final, then run `acceptance_batch.py --finish`.

  python3 record.py SID [SID ...]     (SIDs: P13-T028, P13-T025, P15-T024)

For each SID:
- It refuses unless that SID's final report passed. It copies the report and
  the exact-image runtime record into final-<stamp>/ and writes
  evidence/<phase>/scenarios/<SID>/release-admin/{observations,manifest}.json.
- It turns the ledger row to passed only if review_maps_core.audit_manifest
  accepts that receipt; counts are recomputed from the rows.
- It updates that SID's plan target, the validation status line and the
  checklist line.

Then it rewrites execution/CURRENT-BATCH.json, STATE, CHECKPOINT,
REMAINING.json and this batch's CHECKPOINT.json. It touches only this
session's SIDs (never P15-T002), loads each shared file fresh before writing
it, and changes nothing when run again.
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

BATCH = "release-admin"
OUT = ROOT / "execution/maps-priority" / BATCH
PLAN = OUT / "PLAN.json"
STATE, CHECKPOINT = ROOT / "execution/STATE.json", ROOT / "execution/CHECKPOINT.json"
FINAL = OUT / "final"
COMMON = [f"execution/maps-priority/{BATCH}/harness/stack.py", "execution/maps-priority/next-java-combined-runtime/harness/runtime.py",
          "internal/identity/java_relay.go", "cmd/maps-edge/main.go"]
SCENARIOS = {
    "P13-T028": {
        "phase": "P13", "harness": "admin.py",
        "inputs": [f"execution/maps-priority/{BATCH}/harness/admin.py", "internal/edge/releases.go", "internal/releaseadmin/config.go",
                   "internal/releases/store.go", "internal/releases/authority.go", "internal/releases/manifest.go", "internal/catalogue/store.go",
                   "internal/catalogue/bundle.go", "internal/platform/httpapi/telemetry.go", "internal/identity/edge_release_admin_test.go",
                   "internal/identity/edge_composition_test.go", "internal/identity/edge_release_admin_mutations.json",
                   f"execution/maps-priority/{BATCH}/harness/gateway_mutations.json", f"execution/maps-priority/{BATCH}/mutations-edge-5/mutations.json",
                   f"execution/maps-priority/{BATCH}/mutations-gateway-1/mutations.json", "deploy/compose.production.json", "deploy/install-secrets.sh"],
        "checklist": "phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/checklist.md",
        "line": "- [ ] `P13-T028` — Unauthorised publish import or rollback cannot mutate active set; execute all variants.",
        "limitations": [
            "Owned synthetic release artifacts registered by the operator in platform.release_artifacts; the edge runs with synthetic_artifacts=true. Not production readiness, data-rights or publication-retention admission.",
            "Release-set activation moves the platform.release_active pointer; the served public map does not yet follow that pointer (P13-T025 is open).",
            "The owned gateway raises MAPS_GATEWAY_SIGN_IN_CLIENT_RPH to 600 because every harness actor signs in from one proxy address; production keeps 30.",
            "The MFA publisher is the owned fixture publisher of the p15-t005 stack (TOTP from the stack's control file); the OTP-only publisher is a Java-issued publisher session without MFA.",
        ],
        "decision": ("Original procedure passed on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition: anonymous, viewer, owner editor, "
                     "a second editor, operator, an OTP-only publisher and the MFA publisher call every release-set and layer-catalogue import, review, "
                     "activation and rollback endpoint, with forged identity headers, the closed /maps-service alias, path variants and hostile manifests "
                     "and bundles. After every refusal the active pointers, revisions and event/set/candidate counts are unchanged in SQL; only the "
                     "authorised current-revision operation moves a pointer and its audit row names the trusted Java subject; unknown and invisible "
                     "candidates answer alike."),
    },
    "P13-T025": {
        "phase": "P13", "harness": "cache.py",
        "inputs": [f"execution/maps-priority/{BATCH}/harness/cache.py", f"execution/maps-priority/{BATCH}/harness/cache_stack.py",
                   f"execution/maps-priority/{BATCH}/harness/cache_render.mjs", f"execution/maps-priority/{BATCH}/harness/admin.py",
                   "internal/delivery/handler.go", "internal/delivery/cache.go", "internal/delivery/cache_test.go", "internal/delivery/release_cache_mutations.json",
                   "internal/edge/handler.go", "internal/edge/releases.go", "internal/edge/capabilities_test.go", "internal/releases/store.go",
                   "internal/releases/public.go", "internal/releases/public_test.go", "internal/releaseadmin/config.go", "internal/publicmaps/hosting.go",
                   "internal/publicmaps/retained_test.go", "internal/mapassets/assets.go", "internal/mapassets/retained_test.go", "internal/access/access.go",
                   "contracts/openapi/maps-v1.json", "apps/web/src/api.ts", "tests/map/capabilities.test.mjs",
                   f"execution/maps-priority/{BATCH}/mutations-cache-1/mutations.json", "tests/e2e/package-lock.json", "apps/web/package-lock.json"],
        "checklist": "phased-plan/03_DataAndReleaseEngineering/OG07_UpdatesAndCompatibleRollback/checklist.md",
        "line": "- [ ] `P13-T025` — Cache namespace and revocation survive release switch; execute all variants.",
        "limitations": [
            "Owned synthetic release artifacts registered by the operator; the edge runs with synthetic_artifacts=true. S2 is S1's verified snapshot with a narrower TileJSON bound (its own immutable revision); Martin serves one tile set, so S1 and S2 share tile bytes. Not production readiness, data-rights or publication-retention admission.",
            "The public cache is the immutable URL namespace (release-named URLs, no-store capabilities); there is no shared private response cache. Private keys are ETag/X-Maps-Cache-Key on private, no-store responses and sealed page cursors.",
            "Private resources are private areas through the shared delivery handler; the withdrawn response is a published metadata record's public projection. Area publication is not mounted on the edge.",
            "One Chromium headless renderer (Playwright 1.64.1) with a context kept across steps; the local Caddy CA is a fixture TLS exception. Other engines and physical devices are not covered.",
        ],
        "decision": ("Original procedure passed on the owned Caddy/Java Identity/Java Gateway/Go edge/maps-public/maps-assets/PostGIS composition: "
                     "with S1 warm in a Chromium context and in private reads by owner, grantee, an ungranted viewer and anonymous, the grantee's grant "
                     "is revoked and a published record withdrawn while S2 activates. After the switch, a rollback, a release that reuses S1's public map "
                     "under another SHA and the withdrawal of the active release, capabilities advertise only the active release's immutable URLs; no "
                     "old private key gives 304, no old page cursor continues, the revoked grantee and the withdrawn record answer exactly like an unknown "
                     "ID, and old public URLs keep their exact bytes. Release SHA, pointer revision and the resource authorisation epoch are in every "
                     "private key; 22 mutants of these bindings were killed on their target assertions."),
    },
    "P15-T024": {
        "phase": "P15", "harness": "hosting.py",
        "inputs": [f"execution/maps-priority/{BATCH}/harness/hosting.py", f"execution/maps-priority/{BATCH}/harness/render.mjs",
                   "internal/machinecredentials/lifecycle.go", "cmd/maps-machine-credential/main.go", "internal/delivery/jobs.go",
                   "internal/delivery/handler.go", "internal/publicmaps/hosting.go", "internal/mapassets/assets.go",
                   f"execution/maps-priority/{BATCH}/harness/gateway_mutations.json", f"execution/maps-priority/{BATCH}/mutations-gateway-2/mutations.json",
                   "tests/e2e/package-lock.json", "apps/web/package-lock.json"],
        "checklist": "phased-plan/06_IntegrationAndAcceptance/OG29_SecurityAcceptance/checklist.md",
        "line": "- [ ] `P15-T024` — Independent client hosting and machine credential lifecycle; execute all variants.",
        "limitations": [
            "Owned synthetic public snapshot and asset bundle; the local Caddy CA is a fixture TLS exception (the browser ignores its certificate), not production TLS acceptance.",
            "Machine credentials are internal worker credentials only (INPUT-DECISIONS P15-T024: no external credential API). The CLI ran inside the owned database container with the operator DSN.",
            "The machine client and its per-minute quota were set in SQL by the harness (operator provisioning); the quota window was advanced in SQL instead of waiting a minute.",
            "One Chromium headless renderer (Playwright 1.64.1); other engines and physical devices are not covered by this receipt.",
        ],
        "decision": ("Original procedure passed on the owned Caddy/Java Gateway/maps-public/maps-assets/Go edge/PostGIS composition: from a second origin "
                     "with no cookies, style/TileJSON/XYZ/glyph/sprite/archive assets answer with exact MIME, one wildcard CORS origin, immutable cache, "
                     "304, gzip only when accepted, 206/416/If-Range and a route-scoped preflight, independent of a signed-in cookie; an independent "
                     "MapLibre page renders the style. The operator CLI rotates with a bounded overlap and revokes: the rotated-out and revoked worker "
                     "credentials answer exactly like an unknown one, no machine credential reaches a private or resource route, and both the machine "
                     "and the public per-client quotas refuse the excess and recover."),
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
        line = SCENARIOS[sid]["line"]
        done = (line.replace("- [ ]", "- [x]", 1) + f" **Passed 27 November 2026** on the owned Caddy/Java Identity/Java Gateway/Go edge/PostGIS composition; "
                f"[receipt](../../../{receipts[sid]}). `production_ready=false`.")
        text = checklist.read_text()
        if line in text:
            checklist.write_text(text.replace(line, done))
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

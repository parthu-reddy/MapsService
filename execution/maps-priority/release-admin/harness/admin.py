#!/usr/bin/env python3
"""P13-T028: unauthorised publish, import or rollback cannot mutate the active set (owned combined stack).

Every release-set and layer-catalogue administration endpoint is called through Caddy -> ApiGateway -> edge as
anonymous, viewer, owner editor, a second editor, the MFA publisher, a publisher without MFA and an operator, with
forged role/actor headers, path variants and hostile manifests (path/url/unknown fields, unregistered, ineligible
and non-synthetic artifacts). Oracles, all asserted:
- after every refusal the active pointers, their revisions and the event/set/candidate row counts are unchanged;
- only the authorised current-revision operation moves a pointer, and its audit row names the trusted Java subject;
- an unknown hash/candidate answers exactly like one the caller may not see (CP-049);
- a forged header or path never changes an answer.
"""
import hashlib
import json
import secrets
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/release-admin"
sys.path.insert(0, str(ROOT / "execution/maps-priority/next-java-combined-runtime/harness"))
sys.argv = sys.argv[:1]
import runtime as base  # noqa: E402  (imported unchanged; its receipts pin it)

TAG = "p13t028" + secrets.token_hex(3)
EVIDENCE = "e" * 64
# Independent topology of internal/releases/manifest.go dependencies (authored here, not imported).
KINDS = [("coverage_source", []), ("postal_source", []), ("map_source", []), ("search_source", []),
         ("coverage", ["coverage_source"]), ("postal", ["postal_source", "coverage"]), ("adjacency", ["postal", "coverage"]),
         ("tile_schema", []), ("tiles", ["map_source", "tile_schema", "coverage"]), ("glyphs", []), ("sprite_png", []),
         ("sprite_json", ["sprite_png"]), ("style", ["tiles", "tile_schema", "glyphs", "sprite_json", "sprite_png"]),
         ("profiles", []), ("graph", ["map_source", "profiles", "coverage"]), ("templates", []), ("metadata", ["templates"]),
         ("bindings", ["graph", "profiles", "metadata"]), ("controls", ["graph", "profiles", "bindings"]),
         ("search", ["search_source", "coverage"]), ("poi", ["search_source", "coverage"])]
FORGED = {"X-Maps-Actor": "publisher", "X-Maps-Role": "publisher", "X-Maps-Subject": "00000000-0000-4000-8000-000000000001",
          "X-Maps-MFA": "true", "X-User-Id": "operator", "X-Roles": "publisher,operator", "X-Forwarded-User": "publisher",
          "X-Auth-Request-User": "publisher", "X-Maps-Client": "forged"}
CHECKS = []


def compact(value):
    return json.dumps(value, separators=(",", ":"))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def expect(name, condition, observed=None):
    CHECKS.append({"check": name, "passed": bool(condition), "observed": observed})
    assert condition, (name, observed)


def artifacts(name, *, eligible=True, synthetic=True, register=True, broken=None):
    """Go-canonical descriptors (internal/releases Artifact field order) registered by the operator."""
    components, rows = {}, []
    for kind, deps in KINDS:
        payload = f"owned synthetic payload {name} {kind}".encode()
        document = {"version": 1, "kind": kind, "release": name, "payload_sha256": digest(payload)}
        if kind in ("coverage_source", "postal_source", "map_source"):
            document["source_time"] = "2026-10-21T00:00:00Z"
        elif kind == "search_source":
            document["source_time"] = "2026-10-22T00:00:00Z"
        document["requires"] = {dep: components[dep] for dep in sorted(deps)}
        raw = compact(document).encode()
        components[kind] = {"release": name, "sha256": digest(raw)}
        rows.append((digest(raw), raw, payload, eligible or kind != "tiles", synthetic or kind != "tiles"))
    if register:
        values = ",".join(f"('{h}',decode('{raw.hex()}','hex'),decode('{p.hex()}','hex'),'{digest(p)}',{str(e).lower()},{str(s).lower()},'{EVIDENCE}')" for h, raw, p, e, s in rows
                          if not (broken and h == components[broken]["sha256"]))
        base.sql(f"INSERT INTO platform.release_artifacts(sha256,document,payload,payload_sha256,eligible,synthetic,evidence_sha256) VALUES {values};")
    manifest = {"version": 1, "name": name, "components": dict(sorted(components.items())), "max_source_skew_seconds": 86400, "skew_evidence_sha256": "d" * 64}
    return manifest, digest(compact(manifest).encode())


def state():
    raw = base.sql("SELECT coalesce(a.release_sha256,'-'),a.revision,coalesce(c.candidate_id::text,'-'),c.revision,"
                   "(SELECT count(*) FROM platform.release_events),(SELECT count(*) FROM platform.release_sets),"
                   "(SELECT string_agg(sha256||':'||state||':'||revision,',' ORDER BY sha256) FROM platform.release_sets),"
                   "(SELECT count(*) FROM platform.catalogue_events),(SELECT count(*) FROM platform.layer_catalogue),"
                   "(SELECT coalesce(string_agg(id||':'||state||':'||revision,',' ORDER BY id),'') FROM platform.layer_catalogue),"
                   "(SELECT coalesce(string_agg(id||':'||state||':'||generation,',' ORDER BY id),'') FROM platform.catalogue_jobs) "
                   "FROM platform.release_active a, platform.catalogue_active c")
    keys = ["release_active", "release_revision", "catalogue_active", "catalogue_revision", "release_events", "release_sets", "release_rows",
            "catalogue_events", "catalogue_rows_count", "catalogue_rows", "catalogue_jobs"]
    return dict(zip(keys, raw.split("|")))


def last_event(table):
    return base.sql(f"SELECT actor_issuer||' '||actor_subject||' '||operation FROM platform.{table} ORDER BY recorded_at DESC LIMIT 1")


def summary(response):
    s = base.response_summary(response)
    return {"status": s["status"], "code": s["code"], "cache_control": s["cache_control"], "edge": bool(s["request_id"])}


def call(actor, path, body=None, *, raw=None, headers=None, key=None, method="POST"):
    extra = dict(headers or {})
    extra["Idempotency-Key"] = key or secrets.token_hex(16)
    if method == "GET":
        return actor.request("GET", path, headers=headers)
    return actor.request(method, path, body, raw=raw, headers=extra, mutation=True)


def refused(name, actor, path, body=None, *, status, code, raw=None, headers=None, method="POST"):
    before = state()
    response = call(actor, path, body, raw=raw, headers=headers, method=method)
    s = summary(response)
    after = state()
    expect(name, s["status"] == status and s["code"] == code and after == before, {"response": s, "unchanged": after == before})
    # The same refusal with every forged role/actor header and through the /maps-service/ alias.
    forged = summary(call(actor, path, body, raw=raw, headers={**(headers or {}), **FORGED}, method=method))
    expect(name + "/forged-headers", forged["status"] == status and forged["code"] == code and state() == before, forged)
    # Caddy closes the gateway's /maps-service/ base to the public (deploy/Caddyfile.production.example @closed).
    alias = summary(call(actor, "/maps-service" + path, body, raw=raw, headers=headers, method=method))
    expect(name + "/maps-service-alias-closed", alias["status"] == 404 and not alias["edge"] and state() == before, alias)
    return s


def allowed(name, actor, path, body, *, table, operation, key=None):
    before = state()
    status, out, headers, _ = call(actor, path, body, key=key)
    expect(name, status == 200, {"status": status, "body": out})
    audit = last_event(table)
    expect(name + "/audit-actor", audit == f"{base.AUTHORITY} {actor.subject} {operation}", audit)
    expect(name + "/private-no-store", headers.get("cache-control") == "private, no-store", headers.get("cache-control"))
    return out, before, state()


def main():
    started = time.time()
    actors = {
        "viewer": base.Client("viewer").login("viewer"),
        "owner": base.Client("owner").login("editor"),
        "editor2": base.Client("editor2").login("editor"),
        "operator": base.Client("operator").login("operator"),
        "publisher_no_mfa": base.Client("publisher_no_mfa").login("publisher"),
    }
    actors["publisher"] = base.Client("publisher").login("publisher", json.loads((base.RUNTIME / "control/publisher-login.json").read_text()))
    actors["anonymous"] = base.Client("anonymous")
    actors["anonymous"].session()
    A, a_sha = artifacts(TAG + "-a")
    A2, a2_sha = artifacts(TAG + "-b")
    B, b_sha = artifacts(TAG + "-pub")
    ineligible, _ = artifacts(TAG + "-inel", eligible=False)
    nonsynthetic, _ = artifacts(TAG + "-real", synthetic=False)
    unregistered, _ = artifacts(TAG + "-unreg", broken="tiles")
    never, never_sha = artifacts(TAG + "-never", register=False)
    unknown = digest(b"never prepared " + TAG.encode())
    rel = "/api/v1/releases"
    o, p, nm, e2 = actors["owner"], actors["publisher"], actors["publisher_no_mfa"], actors["editor2"]

    # --- Prepare (build): editors and publishers only; hostile manifests never select a source.
    for who, status, code in (("anonymous", 401, "SIGN_IN_REQUIRED"), ("viewer", 403, "FORBIDDEN"), ("operator", 403, "FORBIDDEN")):
        refused(f"prepare/{who}", actors[who], rel + "/candidates", A, status=status, code=code)
    hostile = {
        "path-field": {**A, "path": "/etc/passwd"},
        "url-field": {**A, "url": "https://attacker.example/set.json"},
        "component-path": {**A, "components": {**A["components"], "tiles": {**A["components"]["tiles"], "path": "/srv/tiles.pmtiles"}}},
        "component-url": {**A, "components": {**A["components"], "tiles": {**A["components"]["tiles"], "url": "file:///var/lib/maps/tiles"}}},
        "unknown-field": {**A, "source_directory": "/data"},
    }
    for name, manifest in hostile.items():
        refused(f"prepare/hostile-{name}", o, rel + "/candidates", manifest, status=400, code="INVALID_REQUEST")
    refused("prepare/duplicate-key", o, rel + "/candidates", raw=compact(A).replace('"version":1', '"version":1,"version":1', 1).encode(), status=400, code="INVALID_REQUEST")
    for name, manifest in (("unregistered-artifact", unregistered), ("ineligible-artifact", ineligible), ("non-synthetic-artifact", nonsynthetic), ("never-registered-set", never)):
        refused(f"prepare/{name}", o, rel + "/candidates", manifest, status=409, code="ADMISSION_REQUIRED")
    out, _, after = allowed("prepare/owner", o, rel + "/candidates", A, table="release_events", operation="prepare")
    expect("prepare/owner-hash", out["sha256"] == a_sha and out["candidate_revision"] == 1, out)
    expect("prepare/does-not-activate", after["release_active"] == "-", after["release_active"])
    refused("prepare/second-editor-same-set", e2, rel + "/candidates", A, status=409, code="CONFLICT")
    allowed("prepare/owner-second-set", o, rel + "/candidates", A2, table="release_events", operation="prepare")
    allowed("prepare/publisher-own-set", p, rel + "/candidates", B, table="release_events", operation="prepare")
    key = secrets.token_hex(16)
    replay_before = state()
    first = call(o, rel + "/candidates", A, key=key)
    expect("prepare/existing-set-with-new-key", summary(first)["code"] == "CONFLICT" and state() == replay_before, summary(first))

    # --- Review (approve): MFA publisher only, never the owner of the candidate, current revision only.
    review = lambda expected, decision="admit": {"expected_revision": expected, "decision": decision, "evidence_sha256": EVIDENCE}
    for who, status, code in (("anonymous", 401, "SIGN_IN_REQUIRED"), ("viewer", 403, "FORBIDDEN"), ("owner", 403, "FORBIDDEN"),
                              ("editor2", 403, "FORBIDDEN"), ("operator", 403, "FORBIDDEN"), ("publisher_no_mfa", 403, "FORBIDDEN")):
        refused(f"review/{who}", actors[who], f"{rel}/candidates/{a_sha}/review", review(1), status=status, code=code)
    refused("review/publisher-own-candidate", p, f"{rel}/candidates/{b_sha}/review", review(1), status=403, code="FORBIDDEN")
    refused("review/missing-revision", p, f"{rel}/candidates/{a_sha}/review", review(0), status=428, code="PRECONDITION_REQUIRED")
    refused("review/stale-revision", p, f"{rel}/candidates/{a_sha}/review", review(7), status=409, code="STALE_REVISION")
    unknown_answer = refused("review/unknown-hash", p, f"{rel}/candidates/{unknown}/review", review(1), status=404, code="NOT_FOUND")
    refused("review/unknown-decision", p, f"{rel}/candidates/{a_sha}/review", review(1, "approve"), status=400, code="INVALID_REQUEST")
    refused("review/evidence-is-not-a-path", p, f"{rel}/candidates/{a_sha}/review", {**review(1), "evidence_sha256": "/etc/passwd"}, status=400, code="INVALID_REQUEST")
    # CP-049: a second editor sees no candidate it does not own, exactly as for one that never existed.
    e2_unknown = summary(call(e2, f"{rel}/candidates/{unknown}/review", review(1)))
    e2_real = summary(call(e2, f"{rel}/candidates/{a_sha}/review", review(1)))
    expect("review/editor-unknown-equals-real", e2_unknown == e2_real, {"unknown": e2_unknown, "real": e2_real})
    allowed("review/publisher-admits", p, f"{rel}/candidates/{a_sha}/review", review(1), table="release_events", operation="admit")
    allowed("review/publisher-admits-second", p, f"{rel}/candidates/{a2_sha}/review", review(1), table="release_events", operation="admit")
    refused("review/replay-old-revision", p, f"{rel}/candidates/{a_sha}/review", review(1), status=409, code="STALE_REVISION")

    # --- Publish (activate) and revert (rollback): MFA publisher, current active revision, admitted set only.
    active_revision = int(state()["release_revision"])
    switch = lambda sha, expected, operation="publish": {"sha256": sha, "expected_active_revision": expected, "operation": operation}
    for who, status, code in (("anonymous", 401, "SIGN_IN_REQUIRED"), ("viewer", 403, "FORBIDDEN"), ("owner", 403, "FORBIDDEN"),
                              ("editor2", 403, "FORBIDDEN"), ("operator", 403, "FORBIDDEN"), ("publisher_no_mfa", 403, "FORBIDDEN")):
        refused(f"publish/{who}", actors[who], rel + "/active", switch(a_sha, active_revision), status=status, code=code)
    refused("publish/missing-revision", p, rel + "/active", switch(a_sha, 0), status=428, code="PRECONDITION_REQUIRED")
    refused("publish/stale-revision", p, rel + "/active", switch(a_sha, active_revision + 3), status=409, code="STALE_REVISION")
    refused("publish/not-admitted", p, rel + "/active", switch(b_sha, active_revision), status=409, code="ADMISSION_REQUIRED")
    refused("publish/unknown-hash", p, rel + "/active", switch(unknown, active_revision), status=404, code="NOT_FOUND")
    refused("publish/revert-never-active", p, rel + "/active", switch(a_sha, active_revision, "revert"), status=409, code="ADMISSION_REQUIRED")
    refused("publish/unknown-operation", p, rel + "/active", switch(a_sha, active_revision, "force"), status=400, code="INVALID_REQUEST")
    refused("publish/actor-field", p, rel + "/active", {**switch(a_sha, active_revision), "actor": "operator"}, status=400, code="MALFORMED_REQUEST")
    _, _, after = allowed("publish/publisher", p, rel + "/active", switch(a_sha, active_revision), table="release_events", operation="publish")
    expect("publish/moves-pointer", (after["release_active"], int(after["release_revision"])) == (a_sha, active_revision + 1), after)
    refused("publish/replay-old-active-revision", p, rel + "/active", switch(a2_sha, active_revision), status=409, code="STALE_REVISION")
    _, _, after = allowed("publish/second-set", p, rel + "/active", switch(a2_sha, active_revision + 1), table="release_events", operation="publish")
    expect("publish/second-set-pointer", after["release_active"] == a2_sha, after)
    for who in ("owner", "editor2", "operator", "publisher_no_mfa"):
        refused(f"revert/{who}", actors[who], rel + "/active", switch(a_sha, active_revision + 2, "revert"), status=403, code="FORBIDDEN")
    _, _, after = allowed("revert/publisher", p, rel + "/active", switch(a_sha, active_revision + 2, "revert"), table="release_events", operation="revert")
    expect("revert/restores-pointer", (after["release_active"], int(after["release_revision"])) == (a_sha, active_revision + 3), after)
    # Idempotent retry with the same key returns the same receipt and writes nothing; a changed body is a conflict.
    retry_key = secrets.token_hex(16)
    first = call(p, rel + "/active", switch(a2_sha, active_revision + 3), key=retry_key)
    expect("idempotency/first", first[0] == 200, summary(first))
    snapshot = state()
    again = call(p, rel + "/active", switch(a2_sha, active_revision + 3), key=retry_key)
    expect("idempotency/replay-same-receipt", again[0] == 200 and again[1] == first[1] and state() == snapshot, {"first": first[1], "again": again[1]})
    changed = call(p, rel + "/active", switch(a_sha, active_revision + 4, "revert"), key=retry_key)
    expect("idempotency/changed-body-conflict", summary(changed)["code"] == "IDEMPOTENCY_CONFLICT" and state() == snapshot, summary(changed))
    # Rejection withdraws the active set atomically; re-admission does not republish it.
    _, _, after = allowed("reject/withdraws-active", p, f"{rel}/candidates/{a2_sha}/review", review(2, "reject"), table="release_events", operation="reject")
    expect("reject/pointer-cleared", after["release_active"] == "-", after)
    refused("reject/revert-to-rejected", p, rel + "/active", switch(a2_sha, int(after["release_revision"]), "revert"), status=409, code="ADMISSION_REQUIRED")

    # --- Layer catalogue: import, admin jobs, review and switch/revert.
    cat = "/api/v1/catalogue"
    bundle = lambda n: {"version": 1, "sources": [{"id": "basemap", "release": n, "data_date": "2026-10-21", "licence": "Synthetic owned fixture",
                                                    "attribution": "MapsService synthetic", "visibility": "public", "synthetic": True}],
                        "layers": [{"id": "roads", "source": "basemap", "source_layer": "roads", "kind": "vector", "min_zoom": 0, "max_zoom": 14,
                                    "bounds": [77.5, 12.9, 77.7, 13.1], "schema_sha256": "a" * 64}],
                        "style": {"sha256": "b" * 64, "sources": ["basemap"], "glyphs_sha256": "c" * 64, "sprite_json_sha256": "d" * 64, "sprite_png_sha256": "e" * 64}}
    for who, status, code in (("anonymous", 401, "SIGN_IN_REQUIRED"), ("viewer", 403, "FORBIDDEN"), ("operator", 403, "FORBIDDEN")):
        refused(f"catalogue-import/{who}", actors[who], cat + "/candidates", bundle(TAG + "-x"), status=status, code=code)
    for name, value in (("path-field", {**bundle(TAG), "path": "/srv/tiles"}), ("source-url", {**bundle(TAG), "sources": [{**bundle(TAG)["sources"][0], "url": "https://attacker.example/tiles"}]}),
                        ("style-url", {**bundle(TAG), "style": {**bundle(TAG)["style"], "url": "file:///etc/maps/style.json"}})):
        refused(f"catalogue-import/hostile-{name}", o, cat + "/candidates", value, status=400, code="INVALID_REQUEST")
    x, _, _ = allowed("catalogue-import/owner", o, cat + "/candidates", bundle(TAG + "-x"), table="catalogue_events", operation="create")
    y, _, _ = allowed("catalogue-import/owner-second", o, cat + "/candidates", bundle(TAG + "-y"), table="catalogue_events", operation="create")
    xid, yid, ghost = x["candidate_id"], y["candidate_id"], str(uuid.uuid4())
    preview_unknown = summary(call(e2, f"{cat}/candidates/{ghost}", method="GET"))
    preview_real = summary(call(e2, f"{cat}/candidates/{xid}", method="GET"))
    expect("catalogue-preview/editor-unknown-equals-real", preview_unknown == preview_real and preview_real["status"] == 404, {"unknown": preview_unknown, "real": preview_real})
    expect("catalogue-preview/owner", call(o, f"{cat}/candidates/{xid}", method="GET")[0] == 200)
    expect("catalogue-public/anonymous", call(actors["anonymous"], cat, method="GET")[0] == 200)
    job, _, _ = allowed("catalogue-job/owner-enqueues", o, f"{cat}/candidates/{xid}/jobs", {"kind": "build", "expected_revision": 1}, table="catalogue_events", operation="enqueue")
    jid = job["job_id"]
    steps = f"{cat}/candidates/{xid}/jobs/{jid}/steps"
    for action in ("start", "checkpoint", "complete"):
        refused(f"catalogue-job/owner-{action}-is-worker-only", o, steps, {"action": action, "generation": 1}, status=400, code="INVALID_REQUEST")
    refused("catalogue-job/forged-result", o, steps, {"action": "complete", "generation": 1, "progress": 100, "result_sha256": "f" * 64}, status=400, code="MALFORMED_REQUEST")
    step_unknown = summary(call(e2, f"{cat}/candidates/{ghost}/jobs/{jid}/steps", {"action": "cancel", "generation": 1}))
    step_real = summary(call(e2, steps, {"action": "cancel", "generation": 1}))
    expect("catalogue-job/editor-unknown-equals-real", step_unknown == step_real and step_real["status"] == 404, {"unknown": step_unknown, "real": step_real})
    for who, status, code in (("anonymous", 401, "SIGN_IN_REQUIRED"), ("viewer", 403, "FORBIDDEN"), ("operator", 403, "FORBIDDEN")):
        refused(f"catalogue-job/{who}-cancel", actors[who], steps, {"action": "cancel", "generation": 1}, status=status, code=code)
    allowed("catalogue-job/owner-cancels", o, steps, {"action": "cancel", "generation": 1}, table="catalogue_events", operation="job-cancel")
    refused("catalogue-resolve/no-verifier-or-review", p, f"{cat}/candidates/{xid}/jobs/{jid}/reviews", {"review": {"id": ghost, "proof_sha256": "a" * 64}, "decision_sha256": "b" * 64}, status=404, code="NOT_FOUND")
    decision = lambda expected: {"expected_revision": expected, "rights": True, "qa": True, "public_fields": True, "compatible_assets": True, "evidence_sha256": EVIDENCE, "health": "healthy"}
    xrev = int(base.sql(f"SELECT revision FROM platform.layer_catalogue WHERE id='{xid}'"))
    for who, status, code in (("anonymous", 401, "SIGN_IN_REQUIRED"), ("viewer", 403, "FORBIDDEN"), ("owner", 403, "FORBIDDEN"),
                              ("editor2", 403, "FORBIDDEN"), ("operator", 403, "FORBIDDEN"), ("publisher_no_mfa", 403, "FORBIDDEN")):
        refused(f"catalogue-review/{who}", actors[who], f"{cat}/candidates/{yid}/review", decision(1), status=status, code=code)
    refused("catalogue-review/stale", p, f"{cat}/candidates/{yid}/review", decision(4), status=409, code="STALE_REVISION")
    refused("catalogue-review/unknown", p, f"{cat}/candidates/{ghost}/review", decision(1), status=404, code="NOT_FOUND")
    # A cancelled (pending) job keeps the QA gate closed: the publisher's full approval still rejects the candidate.
    allowed("catalogue-review/pending-job-rejects", p, f"{cat}/candidates/{xid}/review", decision(xrev), table="catalogue_events", operation="review")
    expect("catalogue-review/pending-job-state", base.sql(f"SELECT state FROM platform.layer_catalogue WHERE id='{xid}'") == "rejected")
    allowed("catalogue-review/admits", p, f"{cat}/candidates/{yid}/review", decision(1), table="catalogue_events", operation="review")
    crev = int(state()["catalogue_revision"])
    cswitch = lambda cid, expected, operation="publish": {"candidate_id": cid, "expected_active_revision": expected, "operation": operation}
    for who, status, code in (("anonymous", 401, "SIGN_IN_REQUIRED"), ("viewer", 403, "FORBIDDEN"), ("owner", 403, "FORBIDDEN"),
                              ("editor2", 403, "FORBIDDEN"), ("operator", 403, "FORBIDDEN"), ("publisher_no_mfa", 403, "FORBIDDEN")):
        refused(f"catalogue-switch/{who}", actors[who], cat + "/active", cswitch(yid, crev), status=status, code=code)
    refused("catalogue-switch/rejected-candidate", p, cat + "/active", cswitch(xid, crev), status=409, code="ADMISSION_REQUIRED")
    refused("catalogue-switch/stale", p, cat + "/active", cswitch(yid, crev + 2), status=409, code="STALE_REVISION")
    refused("catalogue-switch/missing-revision", p, cat + "/active", cswitch(yid, 0), status=428, code="PRECONDITION_REQUIRED")
    refused("catalogue-switch/revert-never-active", p, cat + "/active", cswitch(yid, crev, "revert"), status=409, code="ADMISSION_REQUIRED")
    _, _, after = allowed("catalogue-switch/publisher", p, cat + "/active", cswitch(yid, crev), table="catalogue_events", operation="publish")
    expect("catalogue-switch/pointer", (after["catalogue_active"], int(after["catalogue_revision"])) == (yid, crev + 1), after)
    _, _, after = allowed("catalogue-revert/publisher", p, cat + "/active", cswitch(yid, crev + 1, "revert"), table="catalogue_events", operation="revert")
    expect("catalogue-revert/pointer", after["catalogue_active"] == yid and int(after["catalogue_revision"]) == crev + 2, after)

    # --- Path variants never reach a different operation.
    for variant in (rel + "/active/", rel + "//active", rel + "/%61ctive", rel + "/candidates/" + a_sha + "%2Freview", rel):
        before = state()
        s = summary(call(p, variant, switch(a_sha, 1)))
        expect(f"path-variant/{variant}", s["status"] in (400, 404) and state() == before, s)
    # A Bearer credential is never an administration identity.
    before = state()
    s = summary(call(p, rel + "/active", switch(a_sha, 1), headers={"Authorization": "Bearer " + "a" * 64}))
    expect("bearer-on-private-route", s["status"] == 400 and s["code"] == "MIXED_CREDENTIAL_REFUSED" and state() == before, s)

    audit = base.sql(f"SELECT string_agg(DISTINCT actor_subject,',') FROM (SELECT actor_subject FROM platform.release_events UNION ALL SELECT actor_subject FROM platform.catalogue_events) e")
    trusted = {o.subject, p.subject}
    expect("audit/only-trusted-actors", set(audit.split(",")) == trusted, sorted(audit.split(",")))
    report = {"scenario": "P13-T028", "production_ready": False, "started_at": started, "elapsed_seconds": round(time.time() - started, 1),
              "actors": {k: (v.subject if v.subject else None) for k, v in actors.items()}, "release_sets": {"a": a_sha, "a2": a2_sha, "publisher_owned": b_sha, "never_registered": never_sha},
              "unknown_hash_answer": unknown_answer, "checks": CHECKS, "check_count": len(CHECKS), "passed": all(c["passed"] for c in CHECKS)}
    (OUT / "P13-T028-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"scenario": "P13-T028", "checks": len(CHECKS), "passed": report["passed"]}))


if __name__ == "__main__":
    try:
        main()
    except BaseException as error:
        (OUT / "logs").mkdir(exist_ok=True)
        (OUT / "logs" / f"P13-T028-failure-{int(time.time())}.json").write_text(json.dumps({"error": repr(error)[:4000], "checks": CHECKS}, indent=2) + "\n")
        raise

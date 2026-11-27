#!/usr/bin/env python3
"""P13-T025: cache namespace and revocation survive release switch (owned combined stack, cache_stack.py).

Everything goes through Caddy -> ApiGateway -> edge / maps-public / maps-assets. Two operator-registered synthetic
release sets S1 and S2 name their own immutable public map (tiles/style artifact payloads); S3 names S1's public map
under another release SHA (namespace collision). Steps and oracles, all asserted:
- Warm S1: the publisher activates S1; capabilities (anonymous and signed in, no-store) advertise S1's URLs; a warmed
  Chromium context renders S1's style; owner A, grantee B, an ungranted viewer C and anonymous read private area X
  (shared with B) and Y (A only) as document, tile and page. Every private answer is private/no-store with a cache key;
  B's key differs from A's; If-None-Match with one's own key gives 304; C and anonymous get the unknown-ID answer.
- A revokes B's grant and the publisher withdraws a published metadata record while S2 activates (threads released
  together). Then: capabilities advertise S2; the renderer, in the same warmed context, loads only S2's URLs and S2's
  TileJSON bound; every old key, cursor and URL is replayed by every actor.
- Rollback to S1 (a new pointer revision), then S3 (S1's map, a new release SHA), then rejection of the active S3
  (withdrawal: release null). After each: replay again.
Never revived: B's revoked access (404 equal to an unknown ID, with or without its old key, after switch and rollback),
the withdrawn record (unknown-ID answer), a pre-switch private key (no 304 from any old key after any switch, rollback
or collision), a pre-switch page cursor (refused), the withdrawn release (no longer advertised; revert refused). Old
immutable public URLs keep their exact bytes. SQL: grant row gone, revoke event recorded, pointer revisions as moved.
"""
import concurrent.futures
import hashlib
import json
import math
import secrets
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/release-admin"
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "execution/maps-priority/next-java-combined-runtime/harness"))
sys.argv = sys.argv[:1]
import runtime as base  # noqa: E402  (imported unchanged; its receipts pin it)
import admin  # noqa: E402  (imported unchanged for its release helpers; its receipts pin it)

TAG = "p13t025" + secrets.token_hex(3)
CHECKS = []
E2E = Path("/Users/parthureddy/Documents/MapsService.nosync/.tools/playwright-browsers")
REL = "/api/v1/releases"


def expect(name, condition, observed=None):
    CHECKS.append({"check": name, "passed": bool(condition), "observed": observed})
    assert condition, (name, observed)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def register(name, public):
    """admin.artifacts' Go-canonical descriptors, with the tiles/style payloads naming one public map
    (internal/releases/public.go). Registered by the operator in SQL; returns (manifest, release SHA)."""
    components, rows = {}, []
    for kind, deps in admin.KINDS:
        if kind == "tiles":
            payload = admin.compact({"version": 1, "public_revision": public["tiles"]}).encode()
        elif kind == "style":
            payload = admin.compact({"version": 1, "asset_revision": public["assets"]}).encode()
        else:
            payload = f"owned synthetic payload {name} {kind}".encode()
        document = {"version": 1, "kind": kind, "release": name, "payload_sha256": sha(payload)}
        if kind in ("coverage_source", "postal_source", "map_source"):
            document["source_time"] = "2026-10-21T00:00:00Z"
        elif kind == "search_source":
            document["source_time"] = "2026-10-22T00:00:00Z"
        document["requires"] = {dep: components[dep] for dep in sorted(deps)}
        raw = admin.compact(document).encode()
        components[kind] = {"release": name, "sha256": sha(raw)}
        rows.append((sha(raw), raw, payload))
    values = ",".join(f"('{h}',decode('{raw.hex()}','hex'),decode('{p.hex()}','hex'),'{sha(p)}',true,true,'{admin.EVIDENCE}')" for h, raw, p in rows)
    base.sql(f"INSERT INTO platform.release_artifacts(sha256,document,payload,payload_sha256,eligible,synthetic,evidence_sha256) VALUES {values};")
    manifest = {"version": 1, "name": name, "components": dict(sorted(components.items())), "max_source_skew_seconds": 86400, "skew_evidence_sha256": "d" * 64}
    return manifest, sha(admin.compact(manifest).encode())


def pointer():
    raw = base.sql("SELECT coalesce(release_sha256,'-'),revision FROM platform.release_active")
    value, revision = raw.split("|")
    return (None if value == "-" else value), int(revision)


def ok(response, name):
    expect(name, response[0] == 200, {"status": response[0], "body": response[1]})
    return response[1]


def switch(p, sha256, operation="publish"):
    _, revision = pointer()
    out = ok(admin.call(p, REL + "/active", {"sha256": sha256, "expected_active_revision": revision, "operation": operation}), f"{operation}/{sha256[:12]}")
    expect(f"{operation}/{sha256[:12]}/pointer", pointer() == (sha256, revision + 1), pointer())
    return revision + 1


def capabilities(actors, label, release, revision, public):
    """Every actor sees the same no-store answer naming the active release and its immutable URLs."""
    answers = {}
    for name in ("anonymous", "A", "B"):
        status, body, headers, _ = actors[name].request("GET", "/api/v1/capabilities")
        expect(f"{label}/capabilities/{name}/no-store", status == 200 and headers.get("cache-control") == "no-store", {"status": status, "cache": headers.get("cache-control")})
        answers[name] = body
    expect(f"{label}/capabilities/same-for-every-actor", answers["anonymous"] == answers["A"] == answers["B"], answers)
    body = answers["anonymous"]
    expect(f"{label}/capabilities/release", body["release"] == release and body["release_revision"] == revision, {k: body[k] for k in ("release", "release_revision")})
    if public is None:
        expect(f"{label}/capabilities/no-map", body["map"] is None and body["features"]["map"] == {"available": False, "reason": "DATA_RELEASE_UNAVAILABLE"}, body)
        return None
    want = {"tilejson": public["tilejson"], "styles": {n: f"{base.ORIGIN}/assets/{public['assets']}/styles/{n}.json" for n in ("streets", "dark")}}
    expect(f"{label}/capabilities/map-urls", body["map"] == want and body["features"]["map"] == {"available": True, "reason": "RELEASE_ACTIVE"}, body["map"])
    expect(f"{label}/capabilities/only-map-bound", all(not f["available"] for n, f in body["features"].items() if n != "map"), body["features"])
    return body["map"]


def public_paths(public):
    z, n = 14, 2 ** 14
    x = int((77.6 + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(12.98))) / math.pi) / 2 * n)
    root = f"/public/{public['tiles']}/"
    return {"tilejson": root + "basemap.json", "tile": root + f"tiles/{z}/{x}/{y}.mvt", "archive": root + "basemap.pmtiles",
            "style": f"/assets/{public['assets']}/styles/streets.json", "dark": f"/assets/{public['assets']}/styles/dark.json"}


def public_bytes(anonymous, public, label):
    out = {}
    for name, path in public_paths(public).items():
        status, _, headers, raw = anonymous.request("GET", path, headers={"Accept-Encoding": "identity"})
        expect(f"{label}/public/{name}", status == 200 and "immutable" in (headers.get("cache-control") or ""), {"path": path, "status": status, "cache": headers.get("cache-control")})
        out[name] = sha(raw)
    return out


def tile_path(area_id):
    z, n = 14, 2 ** 14
    x = int((77.603 + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(12.977))) / math.pi) / 2 * n)
    return f"/api/v1/resources/{area_id}/tiles/{z}/{x}/{y}.mvt"


def views(area_id):
    return {"document": f"/api/v1/resources/{area_id}", "tile": tile_path(area_id), "export": f"/api/v1/resources/{area_id}/export"}


def private(actor, path, key=None):
    headers = {"If-None-Match": f'"{key}"'} if key else None
    response = actor.request("GET", path, headers=headers)
    status, _, h, raw = response
    return {"status": status, "key": h.get("x-maps-cache-key"), "etag": h.get("etag"), "cache": h.get("cache-control"), "vary": h.get("vary"),
            "bytes": len(raw), "digest": base.normalized_digest(response), "code": base.response_summary(response)["code"]}


def unknown_answer(actor, view):
    ghost = str(uuid.uuid4())
    return private(actor, views(ghost)[view])


def same_refusal(a, b):
    return (a["status"], a["digest"], a["code"], a["key"], a["etag"]) == (b["status"], b["digest"], b["code"], b["key"], b["etag"])


def page(actor, cursor=None, limit=1):
    path = f"/api/v1/resources?limit={limit}" + (f"&cursor={cursor}" if cursor else "")
    status, body, headers, _ = actor.request("GET", path)
    return status, body, headers


def page_ids(actor):
    status, body, headers = page(actor, limit=50)
    expect(f"page/{actor.name}/private-no-store", status == 200 and headers.get("cache-control") == "private, no-store", {"status": status, "cache": headers.get("cache-control")})
    return {item["id"] for item in body["items"]}


def replay(label, actors, areas, warm, cursors, record, release_changed):
    """Replay every warm URL and key with every actor; nothing old may be revived."""
    A, B, C, anonymous = actors["A"], actors["B"], actors["C"], actors["anonymous"]
    current = {}
    for area_name, area in areas.items():
        for view, path in views(area["id"]).items():
            fresh = private(A, path)
            expect(f"{label}/A/{area_name}/{view}/fresh", fresh["status"] == 200 and fresh["cache"] == "private, no-store" and fresh["key"] and fresh["etag"] == f'"{fresh["key"]}"', fresh)
            current[(area_name, view)] = fresh["key"]
            # Every older key of A's (warm S1, and every earlier replay) is a full answer with the current key, never a 304.
            for when, key in warm[("A", area_name, view)]:
                old = private(A, path, key)
                expect(f"{label}/A/{area_name}/{view}/old-key-from-{when}-not-revived", (old["status"], old["key"]) == (200, fresh["key"]) and key != fresh["key"], {"old": key, "now": old})
            same = private(A, path, fresh["key"])
            expect(f"{label}/A/{area_name}/{view}/current-key-304", same["status"] == 304 and same["key"] == fresh["key"], same)
            warm[("A", area_name, view)].append((label, fresh["key"]))
    # B's grant was revoked: with or without B's warm keys, X answers exactly like an unknown ID.
    for view, path in views(areas["X"]["id"]).items():
        unknown = unknown_answer(B, view)
        for key in [None] + [k for _, k in warm[("B", "X", view)]]:
            got = private(B, path, key)
            expect(f"{label}/B/X/{view}/revoked{'-old-key' if key else ''}-equals-unknown", same_refusal(got, unknown) and got["status"] == 404, {"got": got, "unknown": unknown})
        for who in ("C", "anonymous"):
            got, ghost = private(actors[who], path), unknown_answer(actors[who], view)
            expect(f"{label}/{who}/X/{view}/equals-unknown", same_refusal(got, ghost) and got["status"] in (401, 404), {"got": got, "unknown": ghost})
    expect(f"{label}/B/page-excludes-revoked", areas["X"]["id"] not in page_ids(B), None)
    expect(f"{label}/A/page-lists-own", {areas["X"]["id"], areas["Y"]["id"]} <= page_ids(A), None)
    # Every page cursor sealed before this release change is refused; a fresh first page still works.
    for who, cursor in cursors:
        status, body, _ = page(actors[who], cursor)
        if release_changed:
            expect(f"{label}/{who}/old-cursor-refused", status == 400 and body.get("error", {}).get("code") == "MALFORMED_REQUEST", {"status": status, "body": body})
    # The withdrawn record stays withdrawn.
    got = anonymous.request("GET", f"/api/v1/metadata/public/{record['id']}")
    ghost = anonymous.request("GET", f"/api/v1/metadata/public/{uuid.uuid4()}")
    expect(f"{label}/withdrawn-record-equals-unknown", (got[0], base.normalized_digest(got)) == (ghost[0], base.normalized_digest(ghost)) and got[0] == 404, {"got": got[0], "unknown": ghost[0]})
    return current


def render(proc, name, style, public, first=False):
    proc.stdin.write(json.dumps({"name": name, "style": base.ORIGIN + style if style.startswith("/") else style}) + "\n")
    proc.stdin.flush()
    step = json.loads(proc.stdout.readline())
    expect(f"render/{name}/completed", "error" not in step and step.get("result", {}).get("features", 0) > 0 and not step["page_errors"], step.get("error") or step.get("page_errors"))
    stack = [r for r in step["requests"] if r["url"].startswith(base.ORIGIN)]
    revisions = {r["url"].split("/")[4] for r in stack if r["url"].split("/")[3] in ("public", "assets")}
    # A release's URLs never seen before must be fetched; a warmed context may answer earlier ones from its cache.
    wanted = {public["tiles"], public["assets"]}
    expect(f"render/{name}/only-active-release-urls", revisions <= wanted and (revisions == wanted or not first), sorted(revisions))
    expect(f"render/{name}/style-tilejson", step["result"]["tilejson"] == public["tilejson"], step["result"]["tilejson"])
    expect(f"render/{name}/every-stack-request-ok", all(r.get("status") in (200, 206) for r in stack) and all(r.get("cookie") is None for r in stack), [r for r in stack if r.get("status") not in (200, 206)])
    expect(f"render/{name}/no-foreign-origins", step["foreign"] == [] and step["console_errors"] == [], step["foreign"] + step["console_errors"])
    return {"name": name, "features": step["result"]["features"], "bounds": step["result"]["bounds"], "tilejson": step["result"]["tilejson"],
            "stack_requests": len(stack), "revisions_requested": sorted(revisions), "screenshot": f"execution/maps-priority/release-admin/logs/P13-T025-render-{name}.png"}


def main():
    started = time.time()
    revisions = json.loads((OUT / "cache-revisions.json").read_text())
    S1pub, S2pub = revisions["S1"], revisions["S2"]
    expect("setup/distinct-public-maps", S1pub["tiles"] != S2pub["tiles"] and S1pub["assets"] != S2pub["assets"], revisions)
    actors = {"A": base.Client("A").login("editor"), "B": base.Client("B").login("viewer"), "C": base.Client("C").login("viewer")}
    actors["publisher"] = base.Client("publisher").login("publisher", json.loads((base.RUNTIME / "control/publisher-login.json").read_text()))
    actors["anonymous"] = base.Client("anonymous")
    actors["anonymous"].session()
    A, B, p, anonymous = actors["A"], actors["B"], actors["publisher"], actors["anonymous"]

    # Retained immutable public URLs of both releases are served before any release is active.
    expect("setup/no-active-release", pointer()[0] is None, pointer())
    bytes_s1, bytes_s2 = public_bytes(anonymous, S1pub, "setup/S1"), public_bytes(anonymous, S2pub, "setup/S2")
    expect("setup/s2-tilejson-differs", bytes_s1["tilejson"] != bytes_s2["tilejson"] and bytes_s1["tile"] == bytes_s2["tile"], None)
    _, revision0 = pointer()
    capabilities(actors | {}, "setup", None, revision0, None)

    S1, s1 = register(TAG + "-s1", S1pub)
    S2, s2 = register(TAG + "-s2", S2pub)
    S3, s3 = register(TAG + "-s3", S1pub)  # S1's public map under another release SHA
    for label, manifest in (("s1", S1), ("s2", S2), ("s3", S3)):
        out = ok(admin.call(A, REL + "/candidates", manifest), f"prepare/{label}")
        ok(admin.call(p, f"{REL}/candidates/{out['sha256']}/review", {"expected_revision": 1, "decision": "admit", "evidence_sha256": admin.EVIDENCE}), f"admit/{label}")
    r1 = switch(p, s1)
    capabilities(actors, "warm-S1", s1, r1, S1pub)

    # --- Warm S1: renderer and private reads from several actors.
    work = base.RUNTIME / "render-cache"
    work.mkdir(mode=0o700, exist_ok=True)
    (work / "config.json").write_text(json.dumps({"origin": base.ORIGIN, "e2e": str(ROOT / "tests/e2e"), "maplibre": str(ROOT / "apps/web/node_modules/maplibre-gl/dist")}))
    proc = subprocess.Popen(["node", str(HERE / "cache_render.mjs"), str(work / "config.json"), str(OUT / "logs")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                            env={"PATH": "/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin", "PLAYWRIGHT_BROWSERS_PATH": str(E2E), "HOME": str(work)})
    renders = []
    try:
        ready = json.loads(proc.stdout.readline())
        expect("render/ready", ready.get("ready") is True and ready["client"].startswith("http://127.0.0.1:"), ready)
        renders.append(render(proc, "warm-S1", f"/assets/{S1pub['assets']}/styles/streets.json", S1pub, first=True))

        X = base.create_area(A, "P13-T025 shared area", "P13T025-X-" + secrets.token_hex(4))
        Y = base.create_area(A, "P13-T025 own area", "P13T025-Y-" + secrets.token_hex(4))
        base.create_area(A, "P13-T025 third area", "P13T025-Z-" + secrets.token_hex(4))
        base.grant(A, X, B.subject, ["read", "export"])
        areas = {"X": X, "Y": Y}
        warm = {}
        for area_name, area in areas.items():
            for view, path in views(area["id"]).items():
                a = private(A, path)
                expect(f"warm/A/{area_name}/{view}", a["status"] == 200 and a["cache"] == "private, no-store" and "Cookie" in (a["vary"] or "") and a["key"] and a["etag"] == f'"{a["key"]}"', a)
                expect(f"warm/A/{area_name}/{view}/own-key-304", private(A, path, a["key"])["status"] == 304, None)
                warm[("A", area_name, view)] = [("warm-S1", a["key"])]
        for view, path in views(X["id"]).items():
            b = private(B, path)
            expect(f"warm/B/X/{view}", b["status"] == 200 and b["cache"] == "private, no-store" and b["key"] and b["key"] != warm[("A", "X", view)][0][1], {"B": b, "A": warm[("A", "X", view)][0][1]})
            expect(f"warm/B/X/{view}/own-key-304", private(B, path, b["key"])["status"] == 304, None)
            cross = private(B, path, warm[("A", "X", view)][0][1])
            expect(f"warm/B/X/{view}/A-key-not-shared", cross["status"] == 200 and cross["key"] == b["key"], cross)
            warm[("B", "X", view)] = [("warm-S1", b["key"])]
            for who in ("C", "anonymous"):
                got, ghost = private(actors[who], path), unknown_answer(actors[who], view)
                expect(f"warm/{who}/X/{view}/equals-unknown", same_refusal(got, ghost) and got["status"] in (401, 404), {"got": got, "unknown": ghost})
        expect("warm/B/page-lists-shared", X["id"] in page_ids(B), None)
        cursors = []
        for who in ("A", "B"):
            status, body, _ = page(actors[who])
            expect(f"warm/{who}/page-cursor", status == 200 and len(body["items"]) == 1 and body.get("next_cursor"), {"status": status, "items": len(body.get("items", []))})
            cursors.append((who, body["next_cursor"]))
        # The same cursor continues while the release is unchanged.
        status, body, _ = page(A, cursors[0][1])
        expect("warm/A/cursor-continues-same-release", status == 200, {"status": status, "body": body})
        record = base.publish_metadata(p, base.create_metadata(p, base.create_area(p, "P13-T025 public subject", "P13T025-PUB"), "P13T025-RECORD-" + secrets.token_hex(4)))
        expect("warm/anonymous/published-record", anonymous.request("GET", f"/api/v1/metadata/public/{record['id']}")[0] == 200, None)

        # --- Grant revoked and record withdrawn while S2 activates.
        before = int(base.sql(f"SELECT epoch FROM spatial.resource_authorities WHERE id='{X['id']}'"))
        barrier = threading.Barrier(3)
        revision = int(base.sql(f"SELECT revision FROM spatial.resource_authorities WHERE id='{X['id']}'"))

        def revoke():
            barrier.wait()
            return A.mutation("POST", f"/api/v1/resource-grants/area/{X['id']}", {"action": "revoke", "subject": B.subject, "revision": revision})

        def activate():
            barrier.wait()
            return admin.call(p, REL + "/active", {"sha256": s2, "expected_active_revision": r1, "operation": "publish"})

        def withdraw():
            barrier.wait()
            return p.mutation("POST", f"/api/v1/metadata/records/{record['id']}/withdraw", {}, headers={"If-Match": record["etag"], "X-Change-Reason": "Owned synthetic withdrawal during release switch"})

        with concurrent.futures.ThreadPoolExecutor(3) as pool:
            futures = {name: pool.submit(fn) for name, fn in (("revoke", revoke), ("activate", activate), ("withdraw", withdraw))}
            results = {name: f.result() for name, f in futures.items()}
        for name, response in results.items():
            expect(f"switch/{name}", response[0] == 200, {"status": response[0], "body": response[1]})
        r2 = r1 + 1
        expect("switch/pointer-S2", pointer() == (s2, r2), pointer())
        expect("switch/grant-row-gone", base.sql(f"SELECT count(*) FROM spatial.resource_grants WHERE resource_id='{X['id']}' AND subject='{B.subject}'") == "0")
        expect("switch/epoch-advanced", int(base.sql(f"SELECT epoch FROM spatial.resource_authorities WHERE id='{X['id']}'")) > before)
        expect("switch/revoke-event", base.sql(f"SELECT count(*) FROM spatial.permission_events WHERE resource_id='{X['id']}' AND operation='revoke'") == "1")

        capabilities(actors, "after-S2", s2, r2, S2pub)
        renders.append(render(proc, "after-S2", f"/assets/{S2pub['assets']}/styles/streets.json", S2pub, first=True))
        expect("render/after-S2/S2-bound", renders[-1]["bounds"] != renders[0]["bounds"], [renders[0]["bounds"], renders[-1]["bounds"]])
        expect("after-S2/S1-urls-unchanged", public_bytes(anonymous, S1pub, "after-S2/S1") == bytes_s1, None)
        replay("after-S2", actors, areas, warm, cursors, record, True)
        cursors = [(who, page(actors[who])[1]["next_cursor"]) for who in ("A",)]

        # --- Rollback to S1: a new pointer revision; nothing from the warm S1 era comes back.
        r3 = switch(p, s1, "revert")
        capabilities(actors, "rollback-S1", s1, r3, S1pub)
        renders.append(render(proc, "rollback-S1", f"/assets/{S1pub['assets']}/styles/streets.json", S1pub))
        expect("render/rollback-S1/S1-bound", renders[-1]["bounds"] == renders[0]["bounds"], [renders[0]["bounds"], renders[-1]["bounds"]])
        expect("rollback-S1/S2-urls-unchanged", public_bytes(anonymous, S2pub, "rollback-S1/S2") == bytes_s2, None)
        replay("rollback-S1", actors, areas, warm, cursors, record, True)
        cursors = [(who, page(actors[who])[1]["next_cursor"]) for who in ("A",)]

        # --- Namespace collision: S3 names S1's public map under another release SHA.
        r4 = switch(p, s3)
        capabilities(actors, "collision-S3", s3, r4, S1pub)
        replay("collision-S3", actors, areas, warm, cursors, record, True)
        cursors = [(who, page(actors[who])[1]["next_cursor"]) for who in ("A",)]

        # --- Withdrawal of the active S3: nothing is advertised; reverting to it is refused.
        out = ok(admin.call(p, f"{REL}/candidates/{s3}/review", {"expected_revision": 2, "decision": "reject", "evidence_sha256": admin.EVIDENCE}), "withdraw/S3")
        r5 = r4 + 1
        expect("withdraw/S3/pointer-cleared", pointer() == (None, r5), pointer())
        capabilities(actors, "withdrawn-S3", None, r5, None)
        refused = admin.call(p, REL + "/active", {"sha256": s3, "expected_active_revision": r5, "operation": "revert"})
        expect("withdraw/S3/revert-refused", base.response_summary(refused)["code"] == "ADMISSION_REQUIRED" and pointer() == (None, r5), base.response_summary(refused))
        replay("withdrawn-S3", actors, areas, warm, cursors, record, True)
        r6 = switch(p, s1, "revert")
        capabilities(actors, "restored-S1", s1, r6, S1pub)
        renders.append(render(proc, "restored-S1", f"/assets/{S1pub['assets']}/styles/streets.json", S1pub))
    finally:
        try:
            proc.stdin.write(json.dumps({"quit": True}) + "\n")
            proc.stdin.flush()
            proc.wait(timeout=30)
        except Exception:
            proc.kill()
    events = base.sql(f"SELECT string_agg(operation||':'||left(release_sha256,12),',' ORDER BY recorded_at) FROM platform.release_events WHERE release_sha256 IN ('{s1}','{s2}','{s3}')")
    expect("audit/release-events", events.split(",")[-6:] == [f"publish:{s1[:12]}", f"publish:{s2[:12]}", f"revert:{s1[:12]}", f"publish:{s3[:12]}", f"reject:{s3[:12]}", f"revert:{s1[:12]}"], events)
    keys = sorted({k for v in warm.values() for _, k in v})
    expect("keys/never-reused-across-states", len(keys) == sum(len(v) for v in warm.values()), {"distinct": len(keys), "issued": sum(len(v) for v in warm.values())})
    report = {"scenario": "P13-T025", "production_ready": False, "started_at": started, "elapsed_seconds": round(time.time() - started, 1),
              "actors": {k: v.subject for k, v in actors.items()}, "releases": {"S1": s1, "S2": s2, "S3": s3}, "public_maps": revisions,
              "pointer_revisions": {"S1": r1, "S2": r2, "rollback": r3, "S3": r4, "withdrawn": r5, "restored": r6},
              "areas": {k: v["id"] for k, v in areas.items()}, "record": record["id"], "renders": renders, "keys_issued": len(keys),
              "checks": CHECKS, "check_count": len(CHECKS), "passed": all(c["passed"] for c in CHECKS)}
    (OUT / "P13-T025-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"scenario": "P13-T025", "checks": len(CHECKS), "passed": report["passed"]}))


if __name__ == "__main__":
    try:
        main()
    except BaseException as error:
        (OUT / "logs").mkdir(exist_ok=True)
        stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
        (OUT / "logs" / f"P13-T025-failure-{stamp}.json").write_text(json.dumps({"error": repr(error)[:4000], "checks": CHECKS}, indent=2) + "\n")
        raise

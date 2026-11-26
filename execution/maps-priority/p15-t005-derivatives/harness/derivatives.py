#!/usr/bin/env python3
"""P15-T005: private resource path matrix over every mounted derivative, on the owned combined stack.

Oracle for every refusal (CP-049): the answer for a real private ID equals, in status and normalized
body, the same actor's answer for an ID that never existed, and carries none of the private canaries.
"""
import hashlib
import json
import math
import re
import secrets
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/p15-t005-derivatives"
sys.path.insert(0, str(ROOT / "execution/maps-priority/next-java-combined-runtime/harness"))
sys.argv = sys.argv[:1]
import runtime as base  # noqa: E402  (imported unchanged; its receipts pin it)

TAG = "P15T005" + secrets.token_hex(4)
# A polygon no other fixture uses, so its tile and coordinates identify this record alone.
LON0, LAT0 = 77.6113, 12.9861
RING = [[LON0, LAT0], [LON0 + 0.0041, LAT0], [LON0 + 0.0041, LAT0 + 0.0037], [LON0, LAT0 + 0.0037], [LON0, LAT0]]
PRIVATE_POLYGON = {"type": "Polygon", "coordinates": [RING]}
COORDINATE_CANARIES = [f"{LON0 + 0.0041:.4f}", f"{LAT0 + 0.0037:.4f}"]
GRANTED_POLYGON = {"type": "Polygon", "coordinates": [[[77.640, 12.960], [77.644, 12.960], [77.644, 12.964], [77.640, 12.964], [77.640, 12.960]]]}
JOB_TABLES = ["delivery_jobs", "delivery_job_audit"]
ORGS = ("tenant-a", "tenant-b")
# Guard proof only: plant a defect (a stray read grant for B on A's private area) at one stage.
MUTATION = __import__("os").environ.get("P15_T005_MUTATION", "")


def inject(stage, actors, resource):
    if MUTATION == stage == "after-withdraw":
        # A raw publication flip is refused by the deferred spatial.guard_metadata_head trigger, so the
        # note is made public again through the product's own publish operation.
        base.publish_metadata(actors["publisher"], resource)
    elif MUTATION == stage:
        base.sql(f"INSERT INTO spatial.resource_grants(resource_id,issuer,subject,permissions) VALUES('{resource['id']}','{base.AUTHORITY}','{actors['B'].subject}',ARRAY['read'])")


def tile_of(lon, lat, z=14):
    n = 2 ** z
    return z, int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


Z, X, Y = tile_of(LON0 + 0.002, LAT0 + 0.0018)


def counts():
    value = base.counts()
    raw = base.sql("SELECT " + ",".join(f"(SELECT count(*) FROM spatial.{t})" for t in JOB_TABLES))
    value.update(zip(JOB_TABLES, (int(v) for v in raw.split("|"))))
    value["saved_routes"] = int(base.sql("SELECT count(*) FROM routing.resource_authorities"))
    return value


def normalized(response, ids=()):
    """Body hash with this response's request id and the probed IDs blanked (a refusal may echo the path)."""
    raw, rid = response[3], response[2].get("x-request-id")
    if rid:
        assert re.fullmatch(r"[0-9a-f]{32}", rid)
        raw = raw.replace(rid.encode(), b"REQUEST-ID")
    for value in ids:
        raw = raw.replace(value.encode(), b"PROBED-ID")
    # Cursors are sealed with a fresh nonce per response (two identical calls differ); pages are compared instead.
    raw = CURSOR.sub(rb'"\1":"CURSOR"', raw)
    # Inspection reports the instant it read at (inspection.Handler "effective_at"); it differs per request.
    raw = EFFECTIVE.sub(rb'"effective_at":"INSTANT"', raw)
    return hashlib.sha256(raw).hexdigest()


EFFECTIVE = re.compile(rb'"effective_at":"[0-9T:.Z-]{20,40}"')


CURSOR = re.compile(rb'"(next_cursor|cursor)":"[A-Za-z0-9_-]{16,4096}"')


def pages(actor, path, limit=6):
    """Every item of a cursor-paged answer; a cursor is followed until it yields nothing new."""
    items, cursor, seen = [], None, 0
    for _ in range(limit):
        response = actor.request("GET", path + (("&" if "?" in path else "?") + "cursor=" + cursor if cursor else ""))
        if response[0] != 200:
            return {"status": response[0], "sha256": normalized(response), "items": None, "pages": seen}
        seen += 1
        body = json.loads(response[3])
        page = body.get("items", body.get("results", body)) if isinstance(body, dict) else body
        items.append(page)
        cursor = body.get("next_cursor") if isinstance(body, dict) else None
        if not cursor or not page:
            break
    return {"status": 200, "items": items, "pages": seen}


def leaks(raw, canaries, probed=()):
    for value in probed:
        raw = raw.replace(value.encode(), b"")
    return [c for c in canaries if c.encode() in raw]


def summary(response):
    value = base.response_summary(response)
    value["vary"] = response[2].get("vary")
    return value


def area(actor, label, geometry, canary):
    status, body, headers, _ = actor.mutation("POST", "/api/v1/areas", {"name": label, "geometry": geometry, "attributes": {"canary": canary}})
    assert status == 200, (label, status, body)
    return {"id": body["id"], "revision": body["revision"], "etag": headers["etag"], "name": label, "canary": canary}


def replace_area(actor, record, geometry, canary):
    status, body, headers, _ = actor.mutation("PUT", "/api/v1/areas/" + record["id"], {"name": record["name"], "geometry": geometry, "attributes": {"canary": canary}}, headers={"If-Match": record["etag"]})
    assert status == 200, (status, body)
    record.update(revision=body["revision"], etag=headers["etag"], history_canary=canary)


def revoke(actor, resource, subject, kind="area"):
    revision = int(base.sql(f"SELECT revision FROM spatial.resource_authorities WHERE id='{resource['id']}'"))
    status, body, _, _ = actor.mutation("POST", f"/api/v1/resource-grants/{kind}/{resource['id']}", {"action": "revoke", "subject": subject, "revision": revision})
    assert status == 200, (status, body)


def withdraw(actor, record):
    status, body, headers, _ = actor.mutation("POST", f"/api/v1/metadata/records/{record['id']}/withdraw", {}, headers={"If-Match": record["etag"], "X-Change-Reason": "Owned synthetic withdrawal review"})
    assert status == 200, (status, body)
    record.update(revision=body["revision"], etag=headers["etag"])


def saved_route(actor, canary):
    status, capabilities, _, _ = actor.request("GET", "/api/v1/routes/capabilities")
    assert status == 200, ("capabilities", status)
    query = {"locations": [{"lon": 77.65, "lat": 12.95}, {"lon": 77.655, "lat": 12.95}], "profile": "car",
             "graph_release": capabilities["graph_release"], "coverage_snapshot": capabilities["coverage_snapshot"],
             "profile_gate": capabilities["profile_gate"], "exclude_ferries": False}
    if capabilities.get("scope") in ("regional_development", "country_development"):
        query["alternatives"] = False
    status, directions, _, _ = actor.request("POST", "/api/v1/routes/directions", query, headers={"Origin": base.ORIGIN})
    assert status == 200 and re.fullmatch(r"[0-9a-f]{64}", directions.get("save_selection", "")), ("directions", status)
    route = directions["routes"][0]
    selection = {"token": directions["save_selection"], "set_id": directions["id"], "direction_id": route["id"], "selected_alternative": 0, "computed_at_utc": route["computed_at_utc"]}
    status, body, _, _ = actor.mutation("POST", "/api/v1/saved-routes", {"name": canary, "selection": selection})
    assert status == 200, ("saved route", status, body)
    return {"id": body["resource_id"], "revision": body["revision"], "canary": canary}


def enqueue(actor, resource):
    status, body, _, _ = actor.request("POST", f"/api/v1/resources/{resource['id']}/export-jobs", raw=b"", mutation=True)
    assert status == 202, ("enqueue", status, body)
    return body["id"]


def execute(actor, job):
    status, body, _, _ = actor.request("POST", f"/api/v1/resource-jobs/{job}/execute", raw=b"", mutation=True)
    assert status == 200, ("execute", status, body)


def derivatives(fx):
    """Every mounted derivative of each private fixture: (name, method, path, body, owners, canary-bearing)."""
    pa, mr, sr, ga, aj, vj, w = fx["PA"], fx["MR"], fx["SR"], fx["GA"], fx["AJ"], fx["VJ"], fx["W"]
    rows = []

    def add(resource, name, path, owners, carries=True, method="GET", raw=None):
        rows.append({"resource": resource, "derivative": name, "method": method, "path": path, "raw": raw, "owners": owners, "carries_canary": carries})

    for key, rec, owners in (("PA", pa, {"A"}), ("GA", ga, {"A", "viewer"})):
        i = rec["id"]
        add(key, "direct/resource", f"/api/v1/resources/{i}", owners)
        add(key, "direct/area", f"/api/v1/areas/{i}", owners)
        add(key, "history/resource", f"/api/v1/resources/{i}/history", owners)
        add(key, "history/area", f"/api/v1/areas/{i}/history", owners)
        add(key, "export/resource", f"/api/v1/resources/{i}/export", owners)
        add(key, "export/area", f"/api/v1/areas/{i}/export", owners)
        add(key, "tile/resource", f"/api/v1/resources/{i}/tiles/{Z}/{X}/{Y}.mvt" if key == "PA" else f"/api/v1/resources/{i}/tiles/{tile_of(77.642, 12.962)[0]}/{tile_of(77.642, 12.962)[1]}/{tile_of(77.642, 12.962)[2]}.mvt", owners, carries=False)
        # Inspection serves the current revision only (metadata.EnrichPrivateArea); records bind revision 1.
        add(key, "inspection/area", f"/api/v1/inspection/areas/{i}/{rec['revision']}", owners, carries=False)
        add(key, "list/area-metadata", f"/api/v1/metadata/areas/{i}", owners, carries=key == "PA")
        add(key, "jobs/enqueue", f"/api/v1/resources/{i}/export-jobs", owners, carries=False, method="POST", raw=b"")
    add("MR", "direct/metadata", f"/api/v1/metadata/records/{mr['id']}", {"A"})
    add("MR", "history/metadata-revision", f"/api/v1/metadata/records/{mr['id']}/1", {"A"})
    add("MR", "history/metadata", f"/api/v1/metadata/records/{mr['id']}/history", {"A"}, carries=False)  # revisions only
    add("SR", "route/saved", f"/api/v1/saved-routes/{sr['id']}", {"A"})
    add("SR", "route/saved-revision", f"/api/v1/saved-routes/{sr['id']}/revisions/1", {"A"})
    add("SR", "route/inspection", f"/api/v1/inspection/saved-routes/{sr['id']}/1", {"A"}, carries=False)
    for key, job, owners in (("AJ", aj, {"A"}), ("VJ", vj, {"viewer"})):
        add(key, "jobs/status", f"/api/v1/resource-jobs/{job}", owners, carries=False)
        add(key, "jobs/download", f"/api/v1/resource-jobs/{job}/download", owners)
        add(key, "jobs/execute", f"/api/v1/resource-jobs/{job}/execute", owners, carries=False, method="POST", raw=b"")
    add("W", "public/withdrawn-note", f"/api/v1/metadata/public/{w['id']}", set())
    add("W", "direct/withdrawn-note", f"/api/v1/metadata/records/{w['id']}", {"publisher"})
    return rows


def unknown_path(row, real_id):
    return row["path"].replace(real_id, str(uuid.uuid4()))


def probe(actor, row, real_id, canaries, observations, owner):
    """Real ID under two organisation headers, plus an unknown ID; assert the oracle and record it."""
    def send(path, org):
        return actor.request(row["method"], path, raw=row["raw"], mutation=row["method"] != "GET", headers={"X-Organisation-ID": org, "X-Tenant-ID": org, "X-Organization-ID": org})
    before = counts()
    real = [send(row["path"], org) for org in ORGS]
    fake_path = unknown_path(row, real_id)
    fake_id = fake_path.split("/")[[p for p in row["path"].split("/")].index(real_id)]
    fake = send(fake_path, ORGS[0])
    after = counts()
    digests = [normalized(r, [real_id]) for r in real]
    assert digests[0] == digests[1], (actor.name, row["derivative"], row["resource"], "organisation header changed the representation")
    entry = {**summary(real[0]), "actor": actor.name, "resource": row["resource"], "derivative": row["derivative"], "method": row["method"],
             "authorised": owner, "organisation_invariant": True, "unknown": summary(fake)}
    if owner:
        assert real[0][0] == 200, (actor.name, row, summary(real[0]))
        assert "no-store" in (real[0][2].get("cache-control") or ""), (actor.name, row["derivative"], "private 200 is cacheable")
        if row["carries_canary"]:
            assert any(c.encode() in real[0][3] for c in canaries), (actor.name, row["derivative"], row["resource"], "authorised body lacks its record", real[0][3][:300])
        entry["unknown_status"] = fake[0]
    else:
        assert real[0][0] in (400, 401, 403, 404), (actor.name, row["derivative"], row["resource"], summary(real[0]))
        assert normalized(real[0], [real_id]) == normalized(fake, [fake_id]), (actor.name, row["derivative"], row["resource"], summary(real[0]), summary(fake), "refusal distinguishable from absence")
        found = leaks(real[0][3], canaries, [real_id])
        assert not found, (actor.name, row["derivative"], found)
        if row["method"] != "GET":
            assert {k: after[k] - before[k] for k in after} == {k: 0 for k in after}, (actor.name, row["derivative"], "refused mutation changed state")
        entry["equals_unknown_id"] = True
    cache = real[0][2].get("cache-control") or ""
    assert "public" not in cache and "max-age" not in cache, (actor.name, row["derivative"], cache)
    observations.append(entry)
    return real[0]


def snapshot(actor):
    """List and search answers that must not change when another actor's private records appear."""
    out = {}
    for name, path in (("resources", "/api/v1/resources"), ("jobs", "/api/v1/resource-jobs"), ("search", "/api/v1/search/resources?q=" + TAG)):
        out[name] = pages(actor, path)
    return out


def overlay(actor):
    response = actor.request("GET", f"/api/v1/areas/overlay/{Z}/{X}/{Y}")
    return {"status": response[0], "sha256": normalized(response), "raw": response[3]}


def main():
    started = time.time()
    actors = base.make_actors()
    base.credential_fixture(actors["expired"], "expired")
    anonymous = actors["anonymous"]
    public = base.public_reads()
    z, x, y = tile_of(LON0 + 0.002, LAT0 + 0.0018)
    public["tile_at_private_polygon"] = public["tile"].rsplit("/", 3)[0] + f"/{z}/{x}/{y}.mvt"
    public_before = base.read_digests(anonymous, public)
    assert {v["status"] for v in public_before.values()} == {200}, public_before
    # Other actors' own records exist first, so the before/after list snapshots compare like with like.
    ba = area(actors["B"], "P15 B own", base.POLYGON, TAG + "-B-OWN")
    mb = base.create_metadata(actors["B"], ba, TAG + "-B-RECORD")
    pub_area = area(actors["publisher"], "P15 publisher subject", GRANTED_POLYGON, TAG + "-PUB-AREA")
    w = base.publish_metadata(actors["publisher"], base.create_metadata(actors["publisher"], pub_area, TAG + "-WITHDRAWN-NOTE"))
    published = anonymous.request("GET", f"/api/v1/metadata/public/{w['id']}")
    assert published[0] == 200 and w["canary"].encode() in published[3], summary(published)
    withdraw(actors["publisher"], w)
    inject("after-withdraw", actors, w)
    withdrawn_twice = [anonymous.request("GET", f"/api/v1/metadata/public/{w['id']}") for _ in range(2)]
    unknown_note = str(uuid.uuid4())
    unknown_public = anonymous.request("GET", f"/api/v1/metadata/public/{unknown_note}")
    for response in withdrawn_twice:
        assert response[0] == 404 and normalized(response, [w["id"]]) == normalized(unknown_public, [unknown_note]), (summary(response), summary(unknown_public))
        assert not leaks(response[3], [w["canary"], pub_area["canary"]], [w["id"]])
    unrelated = ["B", "publisher", "revoked", "expired", "anonymous", "machine"]
    lists_before = {name: snapshot(actors[name]) for name in unrelated + ["viewer"]}
    overlays_before = {name: overlay(actor) for name, actor in actors.items()}
    # A's private fixtures.
    pa = area(actors["A"], TAG + " private area", PRIVATE_POLYGON, TAG + "-PRIVATE-ATTR")
    replace_area(actors["A"], pa, PRIVATE_POLYGON, TAG + "-PRIVATE-HISTORY")
    mr = base.create_metadata(actors["A"], {**pa}, TAG + "-PRIVATE-NOTE")
    ga = area(actors["A"], TAG + " granted area", GRANTED_POLYGON, TAG + "-GRANTED-ATTR")
    base.grant(actors["A"], ga, actors["viewer"].subject, ["read", "export"])
    sr = saved_route(actors["A"], TAG + "-SAVED-ROUTE")
    aj = enqueue(actors["A"], pa)
    execute(actors["A"], aj)
    vj = enqueue(actors["viewer"], ga)
    execute(actors["viewer"], vj)
    fx = {"PA": pa, "MR": mr, "SR": sr, "GA": ga, "AJ": aj, "VJ": vj, "W": w}
    ids = {"PA": pa["id"], "MR": mr["id"], "SR": sr["id"], "GA": ga["id"], "AJ": aj, "VJ": vj, "W": w["id"]}
    private_canaries = [pa["canary"], pa["history_canary"], mr["canary"], sr["canary"], ga["canary"], w["canary"], *COORDINATE_CANARIES, pa["id"], mr["id"], sr["id"], aj, ga["id"], vj, w["id"]]
    inject("before-lists", actors, pa)
    # Existence and counts: unrelated actors' lists and searches are byte-identical after A's records appear.
    lists_after = {name: snapshot(actors[name]) for name in unrelated}
    for name in unrelated:
        assert lists_after[name] == lists_before[name], (name, lists_before[name], lists_after[name], "list/search changed with another actor's private records")
    for name in ("search", "resources", "jobs"):
        response = actors["viewer"].request("GET", {"search": "/api/v1/search/resources?q=" + TAG, "resources": "/api/v1/resources", "jobs": "/api/v1/resource-jobs"}[name])
        assert not leaks(response[3], [pa["id"], mr["id"], sr["id"], aj, pa["canary"], mr["canary"], sr["canary"]]), ("viewer", name)
    owner_search = actors["A"].request("GET", "/api/v1/search/resources?q=" + TAG)
    assert owner_search[0] == 200 and pa["id"].encode() in owner_search[3], "owner search control does not list the private area"
    absent_term = TAG + "-ABSENT-" + secrets.token_hex(6)
    nothing = {name: actor.request("GET", "/api/v1/search/resources?q=" + absent_term) for name, actor in actors.items()}
    for name, actor in actors.items():
        if name == "A":
            continue
        for term in (pa["canary"], mr["canary"], sr["canary"], w["canary"]) + ((ga["canary"],) if name != "viewer" else ()):
            response = actor.request("GET", "/api/v1/search/resources?q=" + term)
            # The term may be echoed; with it blanked the answer must equal a search that matches nothing.
            assert normalized(response, [term]) == normalized(nothing[name], [absent_term]), (name, term, summary(response), "search answer reveals a match or count")
            assert not leaks(response[3], private_canaries, [term]), (name, term)
    inject("before-matrix", actors, pa)
    # Full derivative matrix.
    observations = []
    rows = derivatives(fx)
    for name, actor in actors.items():
        for row in rows:
            owner = name in row["owners"]
            if owner and row["method"] != "GET":
                continue  # the owner's own enqueue/execute ran above as the fixture control (202/200)
            # Refused: none of the private values may appear. Authorised: the body must carry one of them.
            probe(actor, row, ids[row["resource"]], private_canaries, observations, owner)
    # Rebinding: another actor's private area as a metadata subject or a relation candidate equals an unknown one.
    rebinding = []
    for name in ("B", "publisher", "viewer"):
        actor = actors[name]
        own = ba if name == "B" else pub_area if name == "publisher" else None
        cases = []

        def subject_create(target):
            return actor.mutation("POST", "/api/v1/metadata/records", {"schema_version": 1, "subject_kind": "custom_area", "subject_id": target, "subject_revision": "1", "attributes": {"title": TAG + "-REBIND"}})
        cases.append(("metadata/create-subject", subject_create))
        if name == "B":
            def subject_move(target):
                return actor.mutation("PUT", f"/api/v1/metadata/records/{mb['id']}", {**mb["value"], "subject_id": target}, headers={"If-Match": mb["etag"], "X-Change-Reason": "P15 rebinding"})
            cases.append(("metadata/move-subject", subject_move))
        if own:
            def relation(target):
                return actor.mutation("POST", "/api/v1/spatial/relations", {"crs": "EPSG:4326", "limit": 8, "private_selection": {"target": {"id": own["id"], "revision": 1}, "candidates": [{"id": target, "revision": 2 if target == pa["id"] else 1}]}})
            cases.append(("relations/candidate", relation))
        for case, call in cases:
            before = counts()
            real = call(pa["id"])
            fake_id = str(uuid.uuid4())
            fake = call(fake_id)
            assert {k: v - before[k] for k, v in counts().items()} == {k: 0 for k in before}, (name, case, "rebinding changed state")
            assert real[0] in (400, 401, 403, 404, 409, 412, 422) and normalized(real, [pa["id"]]) == normalized(fake, [fake_id]), (name, case, summary(real), summary(fake))
            assert not leaks(real[3], private_canaries, [pa["id"]]), (name, case)
            rebinding.append({"actor": name, "case": case, "real": summary(real), "unknown": summary(fake), "equals_unknown_id": True, "persisted_delta": "none"})
    control = actors["A"].mutation("POST", "/api/v1/spatial/relations", {"crs": "EPSG:4326", "limit": 8, "private_selection": {"target": {"id": pa["id"], "revision": 2}, "candidates": [{"id": ga["id"], "revision": 1}]}})
    assert control[0] == 200, ("owner relation control", summary(control))
    rebinding.append({"actor": "A", "case": "relations/owner-control", "real": summary(control)})
    # Machine worker: executes a queued job without receiving its result; the result stays with its initiator.
    machine_job = enqueue(actors["A"], pa)
    worker = actors["machine"].request("POST", f"/api/v1/machine/resource-jobs/{machine_job}/execute", raw=b"")
    worker_unknown = actors["machine"].request("POST", f"/api/v1/machine/resource-jobs/{uuid.uuid4()}/execute", raw=b"")
    assert worker[0] == 200 and not leaks(worker[3], private_canaries, [machine_job]), summary(worker)
    owner_download = actors["A"].request("GET", f"/api/v1/resource-jobs/{machine_job}/download")
    assert owner_download[0] == 200 and pa["history_canary"].encode() in owner_download[3], ("owner download of the machine-executed job", summary(owner_download))
    for name in ("B", "viewer", "publisher"):
        response = actors[name].request("GET", f"/api/v1/resource-jobs/{machine_job}/download")
        fake = actors[name].request("GET", f"/api/v1/resource-jobs/{(fid := str(uuid.uuid4()))}/download")
        assert normalized(response, [machine_job]) == normalized(fake, [fid]) and not leaks(response[3], private_canaries, [machine_job]), (name, "machine-executed job result")
    machine = {"execute": summary(worker), "execute_unknown": summary(worker_unknown), "owner_download": owner_download[0], "others_equal_unknown": True}
    # Resource context change: revoking the viewer's grant closes every derivative, including its own job result.
    revoke(actors["A"], ga, actors["viewer"].subject)
    after_revoke = []
    for row in rows:
        if row["resource"] in ("GA", "VJ") and row["method"] == "GET":
            probe(actors["viewer"], {**row, "owners": set()}, ids[row["resource"]], [ga["canary"]], after_revoke, False)
    inject("before-overlay", actors, pa)
    # Tiles: nobody but A sees the private polygon in the overlay; the public basemap is unchanged.
    overlays_after = {name: overlay(actor) for name, actor in actors.items()}
    overlay_rows = []
    for name in actors:
        same = overlays_after[name]["sha256"] == overlays_before[name]["sha256"]
        if name == "A":
            assert overlays_after[name]["status"] == 200 and not same and pa["id"].encode() in overlays_after[name]["raw"], "owner overlay control"
        else:
            assert same and not leaks(overlays_after[name]["raw"], private_canaries), (name, "overlay changed with another actor's private area")
        overlay_rows.append({"actor": name, "status": overlays_after[name]["status"], "unchanged": same})
    public_after = base.read_digests(anonymous, public)
    assert public_after == public_before, (public_before, public_after)
    for path in public.values():
        response = anonymous.request("GET", path)
        assert not leaks(response[3], private_canaries), (path, "public representation names a private value")
    report = {
        "scenario": "P15-T005", "production_ready": False, "tag": TAG,
        "actors": sorted(actors), "derivatives": sorted({r["derivative"] for r in rows}), "fixture_kinds": sorted(fx),
        "matrix": observations, "matrix_cells": len(observations),
        "rebinding": rebinding, "machine_worker": machine,
        "resource_context_change": {"grant_revoked": "viewer on GA", "rows": after_revoke},
        "existence": {"unrelated_actor_lists_and_searches_unchanged": sorted(unrelated), "search_for_private_terms_equals_no_match": True},
        "withdrawn_note": {"published_status": published[0], "withdrawn_statuses": [r[0] for r in withdrawn_twice], "cache_control": withdrawn_twice[0][2].get("cache-control")},
        "overlay": overlay_rows, "public_before": public_before, "public_after_unchanged": True,
        "tenant_context": "every ID-addressed request was sent with two X-Organisation-ID/X-Tenant-ID values; the bodies were byte-identical",
        "elapsed_s": round(time.time() - started, 1), "passed": True,
    }
    (OUT / "P15-T005-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"scenario": "P15-T005", "cells": len(observations), "rebinding": len(rebinding), "elapsed_s": report["elapsed_s"], "passed": True}))


if __name__ == "__main__":
    main()

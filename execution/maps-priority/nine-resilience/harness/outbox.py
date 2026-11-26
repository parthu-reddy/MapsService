#!/usr/bin/env python3
"""P08-T041 on the owned two-edge Java/Go stack: duplicate save clicks and outbox redelivery.

Actors: approved editors A and B, a separate publisher and a viewer (Java sign-in through the gateway). Fixture:
a versioned MultiPolygon area inside the canonical synthetic coverage, with a hole and an island, whose geodesic
area and perimeter are recomputed independently here with GeographicLib (WGS84), not by PostGIS.

Steps: double-click save (two concurrent POSTs with one Idempotency-Key, then a late replay), B double-clicks the
revision-2 save, the publisher double-clicks publish of the area's metadata note. Each outbox event is delivered by
the edge workers; every delivered event is then redelivered (fault injection: delivered_at cleared, which is exactly
what a worker crash after the sink and before the mark leaves) and must be a no-op. Oracles: one logical revision per
action, unchanged persisted rows and watermarks (byte-identical) after redelivery, worker telemetry for the
redelivery, and the overlay tile decoded here holding exactly one feature for the area at its committed revision.
"""
import concurrent.futures
import hashlib
import json
import math
import secrets
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/nine-resilience"
sys.path.insert(0, str(ROOT / "execution/maps-priority/next-java-combined-runtime/harness"))
sys.path.insert(0, str(ROOT / "execution/maps-priority/p15-t005-derivatives/harness"))
sys.path.insert(0, "/Users/parthureddy/Documents/MapsService.nosync/.tools/postal-math/wheels/geographiclib-2.1-py3-none-any.whl")
sys.argv = sys.argv[:1]
import runtime as base  # noqa: E402  (unchanged predecessor)
import derivatives as p15  # noqa: E402  (unchanged predecessor)
from geographiclib.geodesic import Geodesic  # noqa: E402

TAG = "P08T041-" + secrets.token_hex(4)
W, S = 77.6300, 12.9600
OUTER = [[W, S], [W + 0.012, S], [W + 0.012, S + 0.009], [W, S + 0.009], [W, S]]
HOLE1 = [[W + 0.003, S + 0.002], [W + 0.003, S + 0.005], [W + 0.006, S + 0.005], [W + 0.006, S + 0.002], [W + 0.003, S + 0.002]]
HOLE2 = [[W + 0.004, S + 0.003], [W + 0.004, S + 0.007], [W + 0.009, S + 0.007], [W + 0.009, S + 0.003], [W + 0.004, S + 0.003]]
ISLAND = [[W + 0.016, S + 0.001], [W + 0.019, S + 0.001], [W + 0.019, S + 0.004], [W + 0.016, S + 0.004], [W + 0.016, S + 0.001]]
G1 = {"type": "MultiPolygon", "coordinates": [[OUTER, HOLE1], [ISLAND]]}
G2 = {"type": "MultiPolygon", "coordinates": [[OUTER, HOLE2], [ISLAND]]}


def ring_metrics(ring):
    polygon = Geodesic.WGS84.Polygon()
    for lon, lat in ring[:-1]:
        polygon.AddPoint(lat, lon)
    _, perimeter, area = polygon.Compute(False, True)
    return abs(area), perimeter


def oracle(geometry):
    area = perimeter = 0.0
    for polygon in geometry["coordinates"]:
        for index, ring in enumerate(polygon):
            a, p = ring_metrics(ring)
            area += -a if index else a
            perimeter += p
    holes = sum(len(p) - 1 for p in geometry["coordinates"])
    return {"area_m2": area, "perimeter_m": perimeter, "parts": len(geometry["coordinates"]), "holes": holes}


def check_summary(summary, geometry):
    expected = oracle(geometry)
    relative = {k: abs(summary[k] - expected[k]) / expected[k] for k in ("area_m2", "perimeter_m")}
    assert summary["parts"] == expected["parts"] and summary["holes"] == expected["holes"], (summary, expected)
    assert all(v < 1e-5 for v in relative.values()), ("geometry metric oracle", relative, summary, expected)
    return {"product": {k: summary[k] for k in ("area_m2", "perimeter_m", "parts", "holes")}, "independent": expected, "relative_difference": relative}


def tile_for(lon, lat, z=14):
    n = 2 ** z
    return z, int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def overlay_features(actor, area_id):
    z, x, y = tile_for(W + 0.002, S + 0.001)
    status, _, headers, raw = actor.request("GET", f"/api/v1/areas/overlay/{z}/{x}/{y}")
    assert status == 200, ("overlay", status)
    assert headers.get("content-type") == "application/geo+json", headers.get("content-type")
    collection = json.loads(raw)
    assert collection["type"] == "FeatureCollection"
    found = [f for f in collection["features"] if area_id in json.dumps(f, default=str)]
    return found, headers.get("cache-control")


def rows(area_id):
    q = (f"SELECT json_build_object("
         f"'records',(SELECT count(*) FROM spatial.area_records WHERE id='{area_id}'),"
         f"'revisions',(SELECT json_agg(revision ORDER BY revision) FROM spatial.area_revisions WHERE area_id='{area_id}'),"
         f"'events',(SELECT json_agg(json_build_object('id',id,'op',operation,'rev',revision,'epoch',epoch) ORDER BY recorded_at) FROM spatial.permission_events WHERE resource_id='{area_id}'),"
         f"'receipts',(SELECT count(*) FROM spatial.mutation_receipts r JOIN spatial.permission_events e ON e.id=r.event_id WHERE e.resource_id='{area_id}'),"
         f"'outbox',(SELECT json_agg(json_build_object('id',event_id,'delivered',delivered_at IS NOT NULL,'dead',dead_lettered_at IS NOT NULL,'attempts',attempts) ORDER BY recorded_at) FROM spatial.mutation_outbox WHERE resource_id='{area_id}'),"
         f"'watermark',(SELECT row_to_json(w) FROM spatial.resource_invalidations w WHERE resource_id='{area_id}'))")
    return json.loads(base.sql(q))


def columns(table):
    return base.sql(f"SELECT string_agg(column_name,',' ORDER BY ordinal_position) FROM information_schema.columns WHERE table_schema='spatial' AND table_name='{table}'").split(",")


def wait_delivered(ids, limit=30):
    started = time.monotonic()
    quoted = ",".join(f"'{i}'" for i in ids)
    while time.monotonic() - started < limit:
        pending = int(base.sql(f"SELECT count(*) FROM spatial.mutation_outbox WHERE event_id IN ({quoted}) AND delivered_at IS NULL"))
        if pending == 0:
            return round(time.monotonic() - started, 2)
        time.sleep(0.25)
    raise AssertionError(("outbox not delivered", ids))


def double_click(actor, method, path, body, headers=None):
    """Two concurrent requests with one Idempotency-Key (the double click), then the same key replayed late."""
    key = secrets.token_hex(16)
    extra = {"Idempotency-Key": key, **(headers or {})}
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        first = list(pool.map(lambda _: actor.request(method, path, body, headers=extra, mutation=True), range(2)))
    late = actor.request(method, path, body, headers=extra, mutation=True)
    return key, first, late


def worker_deliveries(since):
    out = []
    for name in (base.PROJECT + "-edge-1", base.PROJECT + "-edge-2"):
        result = __import__("subprocess").run(["docker", "logs", "--since", since, name], capture_output=True, text=True, timeout=60)
        for line in (result.stdout + result.stderr).splitlines():
            # internal/outbox/worker.go logs through slog's default text handler.
            if "operation=outbox_dispatch" in line:
                fields = dict(__import__("re").findall(r"(\w+)=(\S+)", line))
                out.append({"edge": name.rsplit("-", 1)[1], "event": line.split()[3], "queue": fields.get("queue"), "stage": fields.get("stage"),
                            "delivered": int(fields.get("delivered", 0)), "failed": int(fields.get("failed", 0)),
                            "dead_lettered": int(fields.get("dead_lettered", 0)), "error_kind": fields.get("error_kind")})
    return out


def p08_t041():
    started = time.time()
    actors = {name: base.Client(name).login(role) for name, role in (("A", "editor"), ("B", "editor"), ("viewer", "viewer"))}
    publisher = base.Client("publisher").login("publisher", json.loads((base.RUNTIME / "control/publisher-login.json").read_text()))
    report = {"scenario": "P08-T041", "production_ready": False, "tag": TAG, "actors": ["A", "B", "publisher", "viewer"], "steps": []}

    # 1. A double-clicks the first save.
    key, first, late = double_click(actors["A"], "POST", "/api/v1/areas", {"name": TAG, "geometry": G1, "attributes": {"tag": TAG}})
    ok = [r for r in first + [late] if r[0] == 200]
    assert ok, [p15.summary(r) for r in first + [late]]
    ids = {r[1]["id"] for r in ok}
    assert len(ids) == 1 and {r[1]["revision"] for r in ok} == {1}, ("one logical revision", [p15.summary(r) for r in first + [late]])
    others = [r for r in first + [late] if r[0] != 200]
    assert all(r[0] == 409 for r in others), ("a concurrent duplicate may only wait or be told it is in progress", [p15.summary(r) for r in others])
    area_id = ids.pop()
    assert late[0] == 200 and late[1]["id"] == area_id and late[1]["revision"] == 1, p15.summary(late)
    summary1 = check_summary(late[1]["summary"], G1)
    state = rows(area_id)
    assert state["records"] == 1 and state["revisions"] == [1] and len(state["events"]) == 1 and state["receipts"] == 1, state
    report["steps"].append({"step": "A double-clicks create", "responses": [p15.summary(r) for r in first] + [p15.summary(late)], "revisions": state["revisions"], "geometry_oracle": summary1})

    # 2. A grants B edit; B double-clicks the revision-2 save with the revision-1 ETag.
    p15.base.grant(actors["A"], {"id": area_id}, actors["B"].subject, ["read", "edit"])
    etag = late[2]["etag"]
    key2, first2, late2 = double_click(actors["B"], "PUT", "/api/v1/areas/" + area_id, {"name": TAG, "geometry": G2, "attributes": {"tag": TAG, "rev": 2}}, {"If-Match": etag})
    ok2 = [r for r in first2 + [late2] if r[0] == 200]
    assert ok2 and {r[1]["revision"] for r in ok2} == {2}, [p15.summary(r) for r in first2 + [late2]]
    assert all(r[0] == 409 for r in first2 + [late2] if r[0] != 200), [p15.summary(r) for r in first2 + [late2]]
    assert late2[0] == 200 and late2[1]["revision"] == 2, p15.summary(late2)
    summary2 = check_summary(late2[1]["summary"], G2)
    state = rows(area_id)
    assert state["revisions"] == [1, 2], state
    report["steps"].append({"step": "B double-clicks the revision-2 save", "responses": [p15.summary(r) for r in first2] + [p15.summary(late2)], "revisions": state["revisions"], "geometry_oracle": summary2})

    # 3. The publisher double-clicks publish of a metadata note on its own area (a separate publication path).
    own = p15.base.create_area(publisher, TAG + " publisher subject", TAG + "-PUB")
    note = p15.base.create_metadata(publisher, own, TAG + "-NOTE")
    key3, first3, late3 = double_click(publisher, "POST", f"/api/v1/metadata/records/{note['id']}/publish", {}, {"If-Match": note["etag"], "X-Change-Reason": "P08-T041 double publish"})
    ok3 = [r for r in first3 + [late3] if r[0] == 200]
    assert ok3 and len({r[1]["revision"] for r in ok3}) == 1, [p15.summary(r) for r in first3 + [late3]]
    assert all(r[0] == 409 for r in first3 + [late3] if r[0] != 200), [p15.summary(r) for r in first3 + [late3]]
    note_state = rows(note["id"])
    report["steps"].append({"step": "publisher double-clicks publish", "responses": [p15.summary(r) for r in first3] + [p15.summary(late3)], "events": len(note_state["events"])})

    # 4. Worker delivery, then redelivery of every delivered event.
    events = [e["id"] for e in rows(area_id)["events"]] + [e["id"] for e in rows(note["id"])["events"]]
    delivered_after = wait_delivered(events)
    out_cols = [c for c in columns("mutation_outbox") if c not in ("attempts", "delivered_at", "next_attempt_at")]
    snapshot_sql = (f"SELECT json_build_object('areas',(SELECT json_agg(t ORDER BY revision) FROM spatial.area_revisions t WHERE area_id='{area_id}'),"
                    f"'records',(SELECT json_agg(t) FROM spatial.area_records t WHERE id IN ('{area_id}','{note['id']}')),"
                    f"'watermarks',(SELECT json_agg(t ORDER BY resource_id) FROM spatial.resource_invalidations t WHERE resource_id IN ('{area_id}','{note['id']}')),"
                    f"'events',(SELECT json_agg(t ORDER BY id) FROM spatial.permission_events t WHERE resource_id IN ('{area_id}','{note['id']}')),"
                    f"'outbox',(SELECT json_agg(json_build_object({','.join(repr(c) + ',' + c for c in out_cols)}) ORDER BY event_id) FROM spatial.mutation_outbox WHERE resource_id IN ('{area_id}','{note['id']}')))")
    if __import__("os").environ.get("P08_T041_PLANT") == "stale-watermark":
        # Guard proof only: a watermark one epoch behind lets redelivery move it, which the oracle must catch.
        base.sql(f"UPDATE spatial.resource_invalidations SET epoch=epoch-1 WHERE resource_id='{area_id}'")
    before = base.sql(snapshot_sql)
    overlay_before, cache = overlay_features(actors["A"], area_id)
    since = base.sql("SELECT to_char(clock_timestamp() AT TIME ZONE 'UTC','YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"')")
    quoted = ",".join(f"'{i}'" for i in events)
    base.sql(f"UPDATE spatial.mutation_outbox SET delivered_at=NULL WHERE event_id IN ({quoted})")
    redelivered_after = wait_delivered(events)
    time.sleep(1.5)
    after = base.sql(snapshot_sql)
    assert hashlib.sha256(before.encode()).hexdigest() == hashlib.sha256(after.encode()).hexdigest(), "redelivery changed persisted state"
    telemetry = [d for d in worker_deliveries(since) if d.get("delivered")]
    assert sum(d["delivered"] for d in telemetry if d["queue"] == "spatial") == len(events), ("each redelivered event dispatched exactly once by one worker", telemetry)
    final = rows(area_id)
    assert final["revisions"] == [1, 2] and final["records"] == 1 and all(o["delivered"] and not o["dead"] for o in final["outbox"]), final
    assert final["watermark"]["revision"] == 2 and final["watermark"]["epoch"] == max(e["epoch"] for e in final["events"]), final["watermark"]

    # 5. One current overlay identity, at the committed revision, for A and B; none for the viewer and publisher.
    overlays = {}
    for name, actor in (*actors.items(), ("publisher", publisher)):
        found, cc = overlay_features(actor, area_id)
        overlays[name] = {"features": len(found), "revisions": sorted({str((f.get("properties") or {}).get("revision")) for f in found}), "ids": sorted({str(f.get("id") or (f.get("properties") or {}).get("id")) for f in found}), "cache_control": cc}
    assert overlays["A"]["features"] == 1 and overlays["B"]["features"] == 1, overlays
    assert overlays["A"]["revisions"] == ["2"] and overlays["B"]["revisions"] == ["2"], overlays
    assert overlays["viewer"]["features"] == 0 and overlays["publisher"]["features"] == 0, overlays
    assert overlay_before == overlay_features(actors["A"], area_id)[0], "redelivery changed the overlay"
    report.update({
        "area_events": len(final["events"]), "note_events": len(note_state["events"]), "delivered_within_s": delivered_after, "redelivered_within_s": redelivered_after,
        "redelivery_telemetry": telemetry, "persisted_state_sha256": hashlib.sha256(after.encode()).hexdigest(), "persisted_unchanged_by_redelivery": True,
        "watermark": {k: final["watermark"][k] for k in ("epoch", "revision")}, "overlay": overlays, "overlay_cache_control": cache,
        "elapsed_s": round(time.time() - started, 1), "passed": True})
    (OUT / "P08-T041-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"scenario": "P08-T041", "passed": True, "elapsed_s": report["elapsed_s"]}))


if __name__ == "__main__":
    p08_t041()

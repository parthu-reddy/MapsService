#!/usr/bin/env python3
"""XC-T002 on the owned two-edge Java/Go stack: metadata withdrawal across route enrichment, search and export.

Extends outbox.py (P08-T041) with a delayed publication event. Fixture: the publisher owns a road section on the
fixture road and a private area; a road note R on the section and an area note N on the area are published.

1. Delay: before publishing, this harness holds a row lock on each note's delivered-invalidation watermark, so each
   edge worker's sink waits out its lock_timeout and the dispatcher records a failed attempt and defers the event
   (access.Store.Dispatch). The harness then pushes those publication events an hour ahead (next_attempt_at) and
   releases the locks: the publication events are delayed, not lost.
2. Prime every projection that carries the notes: public route inspection (route enrichment of an anonymous route
   selection over the section), the public area-note read, the owner's road and area note lists, owner and viewer
   search, the private area export and the export-job queue.
3. Withdraw both notes while anonymous and viewer readers run; the serving edge replica is drained mid-run so the
   other one serves, and after the replay the roles swap again, so withdrawn-state reads come from both replicas
   (attributed by each response's X-Request-ID in that edge's request_completed log).
4. Replay the delayed publication events (next_attempt_at now), after the withdrawal events were delivered.
Oracles: after the withdrawal was acknowledged no response from any projection, on either replica, carries a note
id or canary; the watermark stays at the withdrawal epoch after the older publication event is delivered; the
authority rows say private/draft; every revision, permission event and reason stays in the owner's history; no
history reason or revision count leaks through a public response; no 200 is empty; refusals are bounded 5xx.
"""
import json
import secrets
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/nine-resilience"
sys.path.insert(0, str(ROOT / "execution/maps-priority/nine-resilience/harness"))
sys.argv = sys.argv[:1]
import heavy  # noqa: E402  (this batch: raw(), hop(), code(), edge_request_ids(), wait_listening())
import outbox  # noqa: E402  (this batch: worker_deliveries())
import nodeloss  # noqa: E402  (this batch: serving())
base = heavy.base
PROJECT = base.PROJECT
E1, E2 = heavy.EDGES
ROAD = "71000000-0000-4000-8000-000000000001"
TAG = "XCT002-" + secrets.token_hex(4)
REASON = "XCT002-REASON-" + secrets.token_hex(4)


def q(text):
    return text.replace("'", "''")


class Lock:
    """One psql session holding FOR UPDATE on a watermark row until release()."""

    def __init__(self, schema, resource):
        self.proc = subprocess.Popen(["docker", "exec", "-i", PROJECT + "-database-1", "psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-U", "maps_bootstrap", "-d", "maps"],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.proc.stdin.write(f"BEGIN; SELECT 'held' FROM {schema}.resource_invalidations WHERE resource_id='{resource}' FOR UPDATE;\n")
        self.proc.stdin.flush()
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            line = self.proc.stdout.readline()
            if "held" in line:
                return
        raise AssertionError(("lock not held", schema, resource))

    def release(self):
        self.proc.stdin.write("COMMIT;\n")
        self.proc.stdin.close()
        assert self.proc.wait(timeout=20) == 0, self.proc.stderr.read()


def outbox_row(schema, event):
    return json.loads(base.sql(f"SELECT row_to_json(o) FROM (SELECT event_id,operation,revision,epoch,attempts,delivered_at IS NOT NULL AS delivered,dead_lettered_at IS NOT NULL AS dead,next_attempt_at>clock_timestamp()+interval '30 minutes' AS held FROM {schema}.mutation_outbox WHERE event_id='{event}') o"))


def wait(cond, limit=30, what=""):
    started = time.monotonic()
    while time.monotonic() - started < limit:
        if cond():
            return round(time.monotonic() - started, 2)
        time.sleep(0.25)
    raise AssertionError(("timed out", what))


def watermark(schema, resource):
    raw = base.sql(f"SELECT row_to_json(w) FROM (SELECT epoch,revision,event_id FROM {schema}.resource_invalidations WHERE resource_id='{resource}') w")
    return json.loads(raw) if raw else None


def persisted(schema, resource):
    table, key = ("metadata_revisions", "record_id") if schema == "routing" else ("metadata_record_revisions", "object_id")
    revisions = base.sql(f"SELECT json_agg(json_build_object('revision',revision,'lifecycle',lifecycle,'reason',reason,'sha',document_sha256) ORDER BY revision) FROM {schema}.{table} WHERE {key}='{resource}'")
    events = base.sql(f"SELECT json_agg(json_build_object('op',operation,'revision',revision,'epoch',epoch) ORDER BY epoch) FROM {schema}.permission_events WHERE resource_id='{resource}'")
    authority = base.sql(f"SELECT row_to_json(a) FROM (SELECT revision,epoch,visibility,publication FROM {schema}.resource_authorities WHERE id='{resource}') a")
    return {"revisions": json.loads(revisions), "events": json.loads(events), "authority": json.loads(authority)}


class Readers:
    def __init__(self, probes):
        self.probes, self.rows, self.stop, self.lock = probes, [], threading.Event(), threading.Lock()

    def loop(self, name, client, path):
        while not self.stop.is_set():
            t = time.time()
            try:
                status, _, headers, raw = client.request("GET", path)
            except OSError as exc:
                status, headers, raw = None, {}, type(exc).__name__.encode()
            with self.lock:
                self.rows.append({"probe": name, "t": t, "status": status, "request_id": headers.get("x-request-id"), "hop": heavy.hop((status, {}, headers, raw)) if status else "connection",
                                  "bytes": len(raw), "raw": raw})
            time.sleep(0.2)

    def start(self):
        self.threads = [threading.Thread(target=self.loop, args=p, daemon=True) for p in self.probes]
        for th in self.threads:
            th.start()

    def finish(self):
        self.stop.set()
        for th in self.threads:
            th.join(timeout=40)


def stop_edge(name):
    assert subprocess.run(["docker", "stop", "--time", "25", name], capture_output=True, timeout=60).returncode == 0, name


def start_edge(name):
    since = time.monotonic()
    assert subprocess.run(["docker", "start", name], capture_output=True, timeout=60).returncode == 0, name
    heavy.wait_listening(name, since)


def xc_t002():
    started = time.time()
    publisher = base.Client("publisher").login("publisher", json.loads((base.RUNTIME / "control/publisher-login.json").read_text()))
    viewer = base.Client("viewer").login("viewer")
    anonymous = base.Client("anonymous")
    anonymous.session()
    report = {"scenario": "XC-T002", "production_ready": False, "tag": TAG, "steps": []}
    # Fixture rows with no product grant route (as in the P10-T025 procedure): the fixture road's read/edit grant.
    base.sql(f"INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('{ROAD}','{base.AUTHORITY}','{publisher.subject}',ARRAY['read','edit']) ON CONFLICT (resource_id,issuer,subject) DO UPDATE SET permissions=EXCLUDED.permissions")

    # Subjects and draft notes.
    status, catalog, _, _ = publisher.request("GET", "/api/v1/roads/catalog/" + ROAD)
    assert status == 200 and len(catalog["edges"]) == 1, (status, catalog)
    edge = catalog["edges"][0]
    selection = {"graph_release": catalog["graph_release"], "profile_release": catalog["profile_release"], "catalog_sha256": catalog["catalog_sha256"],
                 "selection": {"road_id": ROAD, "scope": "interval", "direction": "selected", "method": "selected_edges", "confidence_permille": 1000,
                               "spans": [{"edge_id": edge["edge_id"], "from_ppm": 200000, "to_ppm": 800000}], "anchors": [[77.651, 12.95], [77.654, 12.95]]}}
    status, section, _, _ = publisher.mutation("POST", "/api/v1/roads/sections", selection)
    assert status == 200, (status, section)
    road_canary, area_canary = TAG + "-RNOTE", TAG + "-ANOTE"
    status, body, headers, _ = publisher.mutation("POST", "/api/v1/road-metadata/records", {"schema_version": 1, "subject_kind": "road_section", "subject_id": section["resource_id"],
                                                                                              "subject_revision": str(section["revision"]), "attributes": {"title": "XC-T002 road note", "note": road_canary}})
    assert status == 200, (status, body)
    road = {"schema": "routing", "id": body["resource_id"], "etag": headers["etag"], "canary": road_canary, "base": "/api/v1/road-metadata/records/"}
    area = base.create_area(publisher, TAG + " area", TAG + "-ATTR")
    base.grant(publisher, area, viewer.subject, ["read", "export"])
    note = base.create_metadata(publisher, area, area_canary)
    area_note = {"schema": "spatial", "id": note["id"], "etag": note["etag"], "canary": area_canary, "base": "/api/v1/metadata/records/"}
    notes = {"road": road, "area": area_note}
    for n in notes.values():
        first = persisted(n["schema"], n["id"])["events"][0]
        wait(lambda n=n: watermark(n["schema"], n["id"]) is not None, what="create event delivered")
        n["create_epoch"] = first["epoch"]

    # 1. Publish with delivery delayed.
    since = base.sql("SELECT to_char(clock_timestamp() AT TIME ZONE 'UTC','YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"')")
    locks = {k: Lock(n["schema"], n["id"]) for k, n in notes.items()}
    for n in notes.values():
        status, body, headers, _ = publisher.mutation("POST", n["base"] + n["id"] + "/publish", {}, headers={"If-Match": n["etag"], "X-Change-Reason": REASON + "-publish"})
        assert status == 200, (status, body)
        n.update(publish_event=body["event_id"], publish_epoch=body["epoch"], publish_revision=body["revision"], etag=headers["etag"])
    for n in notes.values():
        wait(lambda n=n: outbox_row(n["schema"], n["publish_event"])["attempts"] >= 1, limit=20, what="publication attempt under the held watermark")
        base.sql(f"UPDATE {n['schema']}.mutation_outbox SET next_attempt_at=clock_timestamp()+interval '1 hour' WHERE event_id='{n['publish_event']}' AND delivered_at IS NULL")
    for lock in locks.values():
        lock.release()
    delayed = {k: outbox_row(n["schema"], n["publish_event"]) for k, n in notes.items()}
    for k, row in delayed.items():
        assert row["attempts"] >= 1 and not row["delivered"] and not row["dead"] and row["held"], (k, row)
        assert watermark(notes[k]["schema"], notes[k]["id"])["epoch"] == notes[k]["create_epoch"], ("the publication must not have been delivered", k)
    deferral = [d for d in outbox.worker_deliveries(since)] + deferred_logs(since)
    report["steps"].append({"step": "publish with delivery delayed", "delayed_events": delayed, "worker_telemetry": deferral})

    # 2. Prime every projection.
    status, caps, _, _ = anonymous.request("GET", "/api/v1/routes/capabilities")
    assert status == 200
    route = {"locations": [{"lon": 77.65, "lat": 12.95}, {"lon": 77.655, "lat": 12.95}], "profile": "car", "graph_release": caps["graph_release"],
             "coverage_snapshot": caps["coverage_snapshot"], "profile_gate": caps["profile_gate"], "exclude_ferries": False}
    status, directions, _, _ = anonymous.request("POST", "/api/v1/routes/directions", route, mutation=True)
    assert status == 200 and directions.get("save_selection"), (status, heavy.code((status, directions, {}, b"")))
    inspection = f"/api/v1/inspection/public-routes/{directions['save_selection']}/0"
    public_area = f"/api/v1/metadata/public/{area_note['id']}"
    projections = {
        "route_enrichment_anonymous": (anonymous, inspection), "route_enrichment_viewer": (viewer, inspection),
        "public_area_note_anonymous": (anonymous, public_area), "public_area_note_viewer": (viewer, public_area),
        "search_viewer": (viewer, "/api/v1/search/resources?q=" + TAG), "search_viewer_metadata": (viewer, "/api/v1/search/resources?kind=metadata&q=" + TAG),
        "search_owner": (publisher, "/api/v1/search/resources?q=" + TAG), "search_owner_metadata": (publisher, "/api/v1/search/resources?kind=metadata&q=" + TAG),
        "owner_road_notes": (publisher, f"/api/v1/road-metadata/sections/{section['resource_id']}"), "owner_area_notes": (publisher, f"/api/v1/metadata/areas/{area['id']}"),
        "area_export_owner": (publisher, f"/api/v1/resources/{area['id']}/export"), "area_export_viewer": (viewer, f"/api/v1/resources/{area['id']}/export"),
    }
    primed = {name: read(client, path, notes) for name, (client, path) in projections.items()}
    assert primed["route_enrichment_anonymous"]["shows"] == ["road"] and primed["route_enrichment_viewer"]["shows"] == ["road"], primed
    assert primed["public_area_note_anonymous"]["shows"] == ["area"] and primed["public_area_note_viewer"]["shows"] == ["area"], primed
    # Search lists private drafts only; published notes are not search results for anyone.
    assert all(primed[k]["status"] == 200 and primed[k]["shows"] == [] for k in projections if k.startswith("search_")), primed
    assert all(primed[k]["status"] == 200 and primed[k]["shows"] == [] for k in ("area_export_owner", "area_export_viewer")), primed
    lifecycles = {"road": lifecycle(publisher, projections["owner_road_notes"][1], road["id"]), "area": lifecycle(publisher, projections["owner_area_notes"][1], area_note["id"])}
    assert lifecycles == {"road": "published", "area": "published"}, lifecycles
    jobs = {k: heavy.code(publisher.request("POST", f"/api/v1/resources/{n['id']}/export-jobs", raw=b"", headers={"Idempotency-Key": secrets.token_hex(16)}, mutation=True)) for k, n in notes.items()}
    job_rows = int(base.sql(f"SELECT count(*) FROM spatial.delivery_jobs WHERE resource_id IN ('{road['id']}','{area_note['id']}')"))
    assert jobs == {"road": "NOT_FOUND", "area": "NOT_FOUND"} and job_rows == 0, ("a note export job was queued that no execution can complete", jobs, job_rows)
    area_job = publisher.request("POST", f"/api/v1/resources/{area['id']}/export-jobs", raw=b"", mutation=True)
    assert area_job[0] == 202, heavy.code(area_job)
    report["steps"].append({"step": "prime projections", "projections": {k: strip(v) for k, v in primed.items()}, "owner_lifecycles": lifecycles,
                            "note_export_jobs": jobs, "graph_release": caps["graph_release"], "route_selection_bound": True})

    # 3. Withdraw while readers run on both replicas.
    readers = Readers([(name, client, path) for name, (client, path) in projections.items() if name.startswith(("route_enrichment", "public_area"))])
    readers.start()
    time.sleep(3)
    first, counts = nodeloss.serving()
    second = E2 if first == E1 else E1
    withdraw_sent = time.time()
    for n in notes.values():
        status, body, headers, _ = publisher.mutation("POST", n["base"] + n["id"] + "/withdraw", {}, headers={"If-Match": n["etag"], "X-Change-Reason": REASON + "-withdraw"})
        assert status == 200, (status, body)
        n.update(withdraw_event=body["event_id"], withdraw_epoch=body["epoch"], withdraw_revision=body["revision"])
        assert n["withdraw_epoch"] > n["publish_epoch"], n
    withdraw_acked = time.time()
    time.sleep(2)
    stop_edge(first)  # the other replica serves from here
    for n in notes.values():
        wait(lambda n=n: outbox_row(n["schema"], n["withdraw_event"])["delivered"], what="withdrawal delivered")
        assert watermark(n["schema"], n["id"])["epoch"] == n["withdraw_epoch"], n
    time.sleep(3)

    # 4. Replay the delayed publication events after the withdrawal.
    replay_since = base.sql("SELECT to_char(clock_timestamp() AT TIME ZONE 'UTC','YYYY-MM-DD\"T\"HH24:MI:SS\"Z\"')")
    for n in notes.values():
        base.sql(f"UPDATE {n['schema']}.mutation_outbox SET next_attempt_at=clock_timestamp() WHERE event_id='{n['publish_event']}'")
    replay = {}
    for k, n in notes.items():
        replay[k] = {"delivered_within_s": wait(lambda n=n: outbox_row(n["schema"], n["publish_event"])["delivered"], what="delayed publication delivered"),
                     "row": outbox_row(n["schema"], n["publish_event"]), "watermark": watermark(n["schema"], n["id"])}
        assert replay[k]["watermark"]["epoch"] == n["withdraw_epoch"] and replay[k]["watermark"]["event_id"] == n["withdraw_event"], ("the stale publication moved the watermark", k, replay[k])
    replay_telemetry = outbox.worker_deliveries(replay_since)
    time.sleep(3)
    start_edge(first)
    stop_edge(second)  # the restarted replica serves post-replay reads
    time.sleep(4)
    start_edge(second)
    time.sleep(2)
    readers.finish()

    # Oracles.
    after = {name: read(client, path, notes) for name, (client, path) in projections.items()}
    for name, value in after.items():
        assert value["shows"] == [] or name.startswith("owner_"), ("withdrawn data in a projection", name, strip(value))
        assert value["status"] in (200, 404), (name, value["status"])
    # Search lists live drafts only: a withdrawn record is a result for nobody, owner included.
    assert all(after[k]["status"] == 200 and after[k]["shows"] == [] for k in projections if k.startswith("search_")), {k: strip(v) for k, v in after.items()}
    assert after["route_enrichment_anonymous"]["status"] == 200 and after["public_area_note_anonymous"]["status"] == 404, after
    owner_lifecycles = {"road": lifecycle(publisher, projections["owner_road_notes"][1], road["id"]), "area": lifecycle(publisher, projections["owner_area_notes"][1], area_note["id"])}
    assert owner_lifecycles == {"road": "withdrawn", "area": "withdrawn"}, owner_lifecycles
    ids = edge_ids()
    rows = readers.rows
    late = [r for r in rows if r["t"] > withdraw_acked]
    early = [r for r in rows if r["t"] < withdraw_sent]
    leaked = [strip(r) for r in late if any(v.encode() in r["raw"] for n in notes.values() for v in (n["id"], n["canary"]))]
    assert not leaked, ("withdrawn data served after the withdrawal was acknowledged", leaked[:5])
    assert any(road_canary.encode() in r["raw"] for r in early) and any(area_canary.encode() in r["raw"] for r in early), "readers were not primed"
    empty = [strip(r) for r in rows if r["status"] == 200 and not r["raw"].strip()]
    assert not empty, ("empty success", empty[:5])
    unexpected = [strip(r) for r in rows if r["status"] not in (200, 404) and not (r["status"] in (502, 503, 504) and r["hop"] in ("gateway", "edge", "proxy"))]
    assert not unexpected, ("unbounded refusal", unexpected[:5])
    served = {name: sum(1 for r in late if r["request_id"] in ids[name] and r["status"] in (200, 404)) for name in (E1, E2)}
    assert all(served.values()), ("withdrawn-state reads must come from both replicas", served)
    # Audit retention and no audit leak.
    state = {k: persisted(n["schema"], n["id"]) for k, n in notes.items()}
    for k, s in state.items():
        n = notes[k]
        assert [e["op"] for e in s["events"]] == ["create", "publish", "withdraw"], (k, s["events"])
        assert [r["lifecycle"] for r in s["revisions"]] == ["draft", "published", "withdrawn"], (k, s["revisions"])
        assert [r["reason"] for r in s["revisions"]][1:] == [REASON + "-publish", REASON + "-withdraw"], (k, s["revisions"])
        assert s["authority"]["visibility"] == "private" and s["authority"]["publication"] == "draft" and s["authority"]["epoch"] == n["withdraw_epoch"], (k, s["authority"])
    history = {}
    for k, n in notes.items():
        path = n["base"] + n["id"] + "/history"
        owner = publisher.request("GET", path)
        assert owner[0] == 200 and REASON.encode() in owner[3], (k, owner[0])
        history[k] = {"owner": owner[0], "owner_revisions": len(owner[1].get("items", [])), "viewer": viewer.request("GET", path)[0], "anonymous": anonymous.request("GET", path)[0]}
        assert history[k]["viewer"] == 404 and history[k]["anonymous"] in (401, 404), history
    # Audit is the history: reasons, authorship and recorded times of earlier revisions. Public answers carry none.
    audit_leaks = [strip(r) for r in rows if REASON.encode() in r["raw"] or b'"recorded_at"' in r["raw"] or b'"reason"' in r["raw"] or b'"author' in r["raw"]]
    audit_leaks += [name for name, v in {**primed, **after}.items() if not name.startswith(("owner_", "search_owner")) and REASON.encode() in v["raw"]]
    assert not audit_leaks, ("audit data in a public response", audit_leaks[:5])
    report.update({
        "notes": {k: {key: n[key] for key in ("schema", "create_epoch", "publish_epoch", "publish_revision", "withdraw_epoch", "withdraw_revision")} for k, n in notes.items()},
        "withdraw_window_s": round(withdraw_acked - withdraw_sent, 3), "replay": replay, "replay_telemetry": replay_telemetry,
        "after": {k: strip(v) for k, v in after.items()}, "owner_lifecycles_after": owner_lifecycles, "persisted": state, "history": history,
        "reads": {"total": len(rows), "before_withdrawal": len(early), "after_acknowledgement": len(late), "served_after_ack_by_replica": served,
                  "statuses": sorted({(r["status"], r["hop"]) for r in rows}, key=str), "edges_drained": [first, second]},
        "elapsed_s": round(time.time() - started, 1), "passed": True})
    (OUT / "XC-T002-runtime.json").write_text(json.dumps(report, indent=2, default=list) + "\n")
    print(json.dumps({"scenario": "XC-T002", "passed": True, "elapsed_s": report["elapsed_s"], "served": served}))


def deferred_logs(since):
    out = []
    for name in (E1, E2):
        logs = subprocess.run(["docker", "logs", "--since", since, name], capture_output=True, text=True, timeout=60)
        for line in (logs.stdout + logs.stderr).splitlines():
            if "outbox_delivery_deferred" in line or "outbox_dispatch_unavailable" in line:
                out.append({"edge": name.rsplit("-", 1)[1], "line": " ".join(w for w in line.split() if w.split("=", 1)[0] in ("msg", "queue", "stage", "failed", "error_kind", "duration_seconds"))})
    return out


def edge_ids():
    return heavy.edge_request_ids()


def read(client, path, notes):
    status, body, headers, raw = client.request("GET", path)
    shows = [k for k, n in notes.items() if n["id"].encode() in raw or n["canary"].encode() in raw]
    return {"status": status, "shows": shows, "request_id": headers.get("x-request-id"), "cache_control": headers.get("cache-control"), "bytes": len(raw), "raw": raw}


def lifecycle(client, path, record):
    status, body, _, _ = client.request("GET", path)
    assert status == 200, (path, status)
    found = [i["lifecycle"] for i in body["items"] if i["id"] == record]
    assert len(found) == 1, (path, body)
    return found[0]


def strip(value):
    return {k: (round(v - 0, 3) if k == "t" else v) for k, v in value.items() if k != "raw"}


if __name__ == "__main__":
    xc_t002()

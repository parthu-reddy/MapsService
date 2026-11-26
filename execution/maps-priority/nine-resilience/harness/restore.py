#!/usr/bin/env python3
"""P15-T012 on the owned two-edge Java/Go stack: a restore that predates lost security updates stays fenced until
the independent security journal is reconciled, then the public/editor map, route, history and export checks run.

T0: the owner creates an area X with a viewer grant (read, export), a published area note N, a published road note R
on a reviewed road section S and a draft road note D bound to S. A cold physical backup of the database volume is
taken (the database container is stopped, so the copy is consistent).
T1 (acknowledged, then lost): the owner revokes the viewer's grant, the publisher withdraws N and R with a reason, and
the owner edits D (a new revision of its section binding), and the owner creates a graph-binding update: a new
section S2 on the served graph with a note N2 bound to it (record subject bindings are immutable, so the mounted
surface changes bindings by creating them). Every revoke and withdrawal acknowledgement is preceded by
an edge security-journal append (internal/access/journal.go) on the separate security_journal volume.
Loss: both edges stop, the database volume is replaced with the T0 copy.
Variant B: the journal files are moved off the volume and the edges start with MAPS_RECOVERY_MODE=fenced. No scope
may open: every protected path answers 503 RECOVERY_SECURITY_FENCED, public map assets and capability documents
still answer.
Variant A: the journal is put back and the edges are recreated fenced. Each scope opens only after the reconciler
replays the journal through the owning domains (cmd/maps-edge/recovery.go). Then: the stale grant is gone for the
pre-loss viewer session, N and R are withdrawn on every projection, the history keeps the replayed reason, D is back at
its T0 revision and bound to the graph the active release serves, S2 and N2 are absent (404, and S's note listing
does not name them: a non-reducing loss is not resurrected), a second reconciliation adds no event, and the
same checks pass after the edges return to normal mode.
"""
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/nine-resilience"
sys.path.insert(0, str(ROOT / "execution/maps-priority/nine-resilience/harness"))
sys.argv = sys.argv[:1]
import heavy  # noqa: E402
import importlib.util  # noqa: E402

# heavy's imports already hold another harness's module under the name "stack"; load this batch's explicitly.
_spec = importlib.util.spec_from_file_location("nine_resilience_stack", Path(__file__).resolve().parent / "stack.py")
stack = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(stack)
base = heavy.base
PROJECT = base.PROJECT
E1, E2 = heavy.EDGES
ROAD = "71000000-0000-4000-8000-000000000001"
TAG = "P15T012-" + secrets.token_hex(4)
REASON = "P15T012-REASON-" + secrets.token_hex(4)
DATABASE = PROJECT + "-database-1"
DB_VOLUME = PROJECT + "_database"
JOURNAL_VOLUME = PROJECT + "_security_journal"
PRIVATE = base.RUNTIME / "restore-drill"
FENCED = "RECOVERY_SECURITY_FENCED"


def docker(*args, timeout=180, check=True):
    result = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)
    if check:
        assert result.returncode == 0, (args[:3], result.stderr[-1500:])
    return result


def image():
    return docker("inspect", "--format", "{{.Image}}", DATABASE).stdout.strip()


def volume_tar(volume, mount, target, *, restore=False):
    """Copy a volume to/from a tar in PRIVATE with owners kept, using the database image as the tool."""
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    script = f"rm -rf {mount}/* {mount}/.[!.]* 2>/dev/null; tar -C {mount} --numeric-owner -xpf /backup/{target}" if restore else f"tar -C {mount} --numeric-owner -cpf /backup/{target} ."
    docker("run", "--rm", "--network", "none", "--user", "0:0", "--entrypoint", "sh", "-v", f"{volume}:{mount}", "-v", f"{PRIVATE}:/backup", image(), "-c", script, timeout=300)
    return hashlib.sha256((PRIVATE / target).read_bytes()).hexdigest()


def compose(*args, env=None, timeout=240):
    result = subprocess.run([*stack.lis.compose_command(), *args], capture_output=True, text=True, timeout=timeout, env={**os.environ, **(env or {})})
    assert result.returncode == 0, (args, result.stderr[-2000:])


def recreate_edges(mode):
    compose("up", "--no-deps", "--force-recreate", "--detach", "--wait", "--wait-timeout", "120", "edge", env={"MAPS_RECOVERY_MODE": mode})
    for name in (E1, E2):
        value = docker("inspect", "--format", "{{range .Config.Env}}{{println .}}{{end}}", name).stdout
        assert ("MAPS_RECOVERY_MODE=" + mode) in value.splitlines(), (name, mode)


def logs(name, since):
    result = docker("logs", "--since", since, name, check=False)
    return result.stdout + result.stderr


def retained(by_edge, label):
    """Keep every recovery/journal log line in this run's output before any oracle reads it."""
    for name, text in by_edge.items():
        for line in text.splitlines():
            if "recovery_" in line or "journal" in line:
                print(f"[{label}] {name}: {line}", file=sys.stderr)


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def wait(cond, limit=60, what=""):
    deadline = time.monotonic() + limit
    while time.monotonic() < deadline:
        value = cond()
        if value:
            return value
        time.sleep(0.5)
    raise AssertionError("timed out: " + what)


def q(path, client, *, method="GET", value=None, raw=None, headers=None):
    status, body, h, data = client.request(method, path, value, raw=raw, headers=headers, mutation=method != "GET")
    return {"status": status, "code": heavy.code((status, body, h, data)), "body": body, "raw": data, "headers": h}


def leaks(response, canaries):
    text = response["raw"].decode("utf-8", "replace") if isinstance(response["raw"], bytes) else json.dumps(response["body"])
    return [c for c in canaries if c in text]


def main():
    started = time.time()
    report = {"scenario": "P15-T012", "production_ready": False, "tag": TAG, "steps": []}
    publisher = base.Client("publisher").login("publisher", json.loads((base.RUNTIME / "control/publisher-login.json").read_text()))
    viewer = base.Client("viewer").login("viewer")
    anonymous = base.Client("anonymous")
    anonymous.session()
    owner = publisher  # the publisher owns every fixture resource and is the only publish authority
    base.sql(f"INSERT INTO routing.resource_grants(resource_id,issuer,subject,permissions) VALUES('{ROAD}','{base.AUTHORITY}','{owner.subject}',ARRAY['read','edit']) ON CONFLICT (resource_id,issuer,subject) DO UPDATE SET permissions=EXCLUDED.permissions")

    # T0 fixture.
    status, caps, _, _ = anonymous.request("GET", "/api/v1/routes/capabilities")
    assert status == 200 and caps.get("graph_release"), (status, caps)
    status, catalog, _, _ = owner.request("GET", "/api/v1/roads/catalog/" + ROAD)
    assert status == 200 and len(catalog["edges"]) == 1, (status, catalog)
    edge = catalog["edges"][0]
    selection = {"graph_release": catalog["graph_release"], "profile_release": catalog["profile_release"], "catalog_sha256": catalog["catalog_sha256"],
                 "selection": {"road_id": ROAD, "scope": "interval", "direction": "selected", "method": "selected_edges", "confidence_permille": 1000,
                               "spans": [{"edge_id": edge["edge_id"], "from_ppm": 200000, "to_ppm": 800000}], "anchors": [[77.651, 12.95], [77.654, 12.95]]}}
    status, section, _, _ = owner.mutation("POST", "/api/v1/roads/sections", selection)
    assert status == 200, (status, section)
    canaries = {"area": TAG + "-AREA", "area_note": TAG + "-ANOTE", "road_note": TAG + "-RNOTE", "draft": TAG + "-DRAFT", "draft_t1": TAG + "-DRAFT-T1", "lost_binding": TAG + "-LOST-BINDING"}

    def road_note(text, bound=None):
        bound = bound or section
        value = {"schema_version": 1, "subject_kind": "road_section", "subject_id": bound["resource_id"], "subject_revision": str(bound["revision"]), "attributes": {"title": "P15-T012 road note", "note": text}}
        status, body, headers, _ = owner.mutation("POST", "/api/v1/road-metadata/records", value)
        assert status == 200, (status, body)
        return {"id": body["resource_id"], "etag": headers["etag"], "value": value}
    area = base.create_area(owner, TAG + " area", canaries["area"])
    base.grant(owner, area, viewer.subject, ["read", "export"])
    note = base.create_metadata(owner, area, canaries["area_note"])
    road, draft = road_note(canaries["road_note"]), road_note(canaries["draft"])
    for path, rec in ((f"/api/v1/metadata/records/{note['id']}/publish", note), (f"/api/v1/road-metadata/records/{road['id']}/publish", road)):
        status, body, headers, _ = owner.mutation("POST", path, {}, headers={"If-Match": rec["etag"], "X-Change-Reason": REASON + "-publish"})
        assert status == 200, (status, body)
        rec["etag"] = headers["etag"]
    status, directions, _, _ = anonymous.request("POST", "/api/v1/routes/directions", {"locations": [{"lon": 77.65, "lat": 12.95}, {"lon": 77.655, "lat": 12.95}], "profile": "car",
                                                 "graph_release": caps["graph_release"], "coverage_snapshot": caps["coverage_snapshot"], "profile_gate": caps["profile_gate"], "exclude_ferries": False}, mutation=True)
    assert status == 200 and directions.get("save_selection"), (status, directions)
    inspection = f"/api/v1/inspection/public-routes/{directions['save_selection']}/0"
    public = base.public_reads()
    protected = {
        "viewer_area": (viewer, f"/api/v1/areas/{area['id']}"), "viewer_export": (viewer, f"/api/v1/resources/{area['id']}/export"),
        "owner_area": (owner, f"/api/v1/areas/{area['id']}"), "owner_export": (owner, f"/api/v1/resources/{area['id']}/export"),
        "public_area_note": (anonymous, f"/api/v1/metadata/public/{note['id']}"), "owner_note_history": (owner, f"/api/v1/metadata/records/{note['id']}/history"),
        "route_enrichment": (anonymous, inspection), "owner_road_notes": (owner, f"/api/v1/road-metadata/sections/{section['resource_id']}"),
        "owner_draft": (owner, f"/api/v1/road-metadata/records/{draft['id']}"), "viewer_search": (viewer, "/api/v1/search/resources?q=" + TAG),
        "owner_search": (owner, "/api/v1/search/resources?q=" + TAG), "owner_section": (owner, f"/api/v1/roads/sections/{section['resource_id']}"),
    }

    def matrix():
        return {name: q(path, client) for name, (client, path) in protected.items()}
    t0 = matrix()
    assert t0["viewer_area"]["status"] == 200 and t0["viewer_export"]["status"] == 200, "T0 grant must authorize the viewer"
    assert leaks(t0["public_area_note"], [canaries["area_note"]]) and leaks(t0["route_enrichment"], [canaries["road_note"]]), "T0 publications must be visible"
    report["steps"].append({"step": "T0 fixture", "area": area["id"], "area_note": note["id"], "road_note": road["id"], "draft": draft["id"], "section": section["resource_id"],
                            "graph_release": caps["graph_release"], "statuses": {k: v["status"] for k, v in t0.items()}})

    # Cold physical backup at T0: drain outbox first, so the restore point is a settled state.
    wait(lambda: int(base.sql("SELECT (SELECT count(*) FROM spatial.mutation_outbox WHERE delivered_at IS NULL)+(SELECT count(*) FROM routing.mutation_outbox WHERE delivered_at IS NULL)")) == 0, what="T0 outbox drained")
    t0_events = {s: int(base.sql(f"SELECT count(*) FROM {s}.permission_events")) for s in ("spatial", "routing")}
    t0_newest = base.sql("SELECT greatest((SELECT max(recorded_at) FROM spatial.permission_events),(SELECT max(recorded_at) FROM routing.permission_events))")
    docker("stop", "--time", "30", DATABASE)
    backup_sha = volume_tar(DB_VOLUME, "/var/lib/postgresql", "t0-database.tar")
    docker("start", DATABASE)
    wait(lambda: docker("inspect", "--format", "{{.State.Health.Status}}", DATABASE).stdout.strip() == "healthy", limit=90, what="database healthy after backup")
    wait(lambda: q("/api/v1/areas/" + area["id"], owner)["status"] == 200, limit=60, what="edges reconnected after backup")
    report["steps"].append({"step": "T0 cold physical backup", "database_volume_tar_sha256": backup_sha, "permission_events": t0_events, "newest_event": t0_newest})

    # T1: acknowledged security-reducing changes and a binding edit.
    acks = {}
    status, body, _, _ = owner.mutation("POST", f"/api/v1/resource-grants/area/{area['id']}", {"action": "revoke", "subject": viewer.subject, "revision": int(base.sql(f"SELECT revision FROM spatial.resource_authorities WHERE id='{area['id']}'"))})
    assert status == 200, (status, body)
    acks["revoke"] = body
    for name, path, rec in (("withdraw_area_note", f"/api/v1/metadata/records/{note['id']}/withdraw", note), ("withdraw_road_note", f"/api/v1/road-metadata/records/{road['id']}/withdraw", road)):
        status, body, headers, _ = owner.mutation("POST", path, {}, headers={"If-Match": rec["etag"], "X-Change-Reason": REASON + "-withdraw"})
        assert status == 200, (name, status, body)
        acks[name] = body
    edited = dict(draft["value"], attributes={"title": "P15-T012 road note", "note": canaries["draft_t1"]})
    status, body, _, _ = owner.mutation("PUT", f"/api/v1/road-metadata/records/{draft['id']}", edited, headers={"If-Match": draft["etag"], "X-Change-Reason": REASON + "-edit"})
    assert status == 200, (status, body)
    acks["edit_draft_binding"] = body
    # A graph-binding update in the lost window: a new section bound to the served graph and a note bound to it.
    # (The mounted surface creates bindings; a record's subject binding is immutable after creation.)
    status, lost_section, _, _ = owner.mutation("POST", "/api/v1/roads/sections", selection)
    assert status == 200, (status, lost_section)
    lost_note = road_note(canaries["lost_binding"], lost_section)
    lost_paths = {"lost_section": f"/api/v1/roads/sections/{lost_section['resource_id']}", "lost_note": f"/api/v1/road-metadata/records/{lost_note['id']}"}
    assert all(q(path, owner)["status"] == 200 for path in lost_paths.values()), "T1 binding update not readable"
    t1 = matrix()
    assert t1["viewer_area"]["status"] == 404 and t1["viewer_export"]["status"] == 404, "T1 revocation not effective"
    wait(lambda: not leaks(q(protected["public_area_note"][1], anonymous), [canaries["area_note"]]) and not leaks(q(inspection, anonymous), [canaries["road_note"]]), what="T1 withdrawals delivered")
    journal = docker("run", "--rm", "--network", "none", "--user", "0:0", "--entrypoint", "sh", "-v", f"{JOURNAL_VOLUME}:/j:ro", image(), "-c", "cat /j/*.jsonl").stdout
    journaled = [json.loads(line) for line in journal.splitlines() if line.strip()]
    mutations = [line["entry"] for line in journaled if line["kind"] == "mutation"]
    journaled_events = {m["Receipt"]["event_id"] for m in mutations}
    for name in ("revoke", "withdraw_area_note", "withdraw_road_note"):
        assert acks[name]["event_id"] in journaled_events, ("acknowledged change missing from the journal", name)
    assert acks["edit_draft_binding"]["event_id"] not in journaled_events, "a non-reducing edit was journaled"
    report["steps"].append({"step": "T1 lost graph-binding update", "section": lost_section["resource_id"], "graph_release": json.loads(q(lost_paths["lost_section"], owner)["body"]["document_json"])["graph_release"], "note": lost_note["id"]})
    report["steps"].append({"step": "T1 acknowledged changes", "acknowledged": {k: {"event_id": v["event_id"], "epoch": v["epoch"], "revision": v["revision"]} for k, v in acks.items()},
                            "journal_lines": len(journaled), "journal_mutations": len(mutations), "journal_files": len({line["instance"] for line in journaled})})

    # Loss and restore of T0.
    for name in (E1, E2):
        docker("stop", "--time", "25", name)
    docker("stop", "--time", "30", DATABASE)
    restored_sha = volume_tar(DB_VOLUME, "/var/lib/postgresql", "t0-database.tar", restore=True)
    assert restored_sha == backup_sha
    docker("start", DATABASE)
    wait(lambda: docker("inspect", "--format", "{{.State.Health.Status}}", DATABASE).stdout.strip() == "healthy", limit=90, what="restored database healthy")
    restored = {
        "stale_grant": base.sql(f"SELECT count(*) FROM spatial.resource_grants WHERE resource_id='{area['id']}' AND subject='{viewer.subject}'"),
        "area_note": base.sql(f"SELECT publication FROM spatial.resource_authorities WHERE id='{note['id']}'"),
        "road_note": base.sql(f"SELECT publication FROM routing.resource_authorities WHERE id='{road['id']}'"),
        "draft_revision": base.sql(f"SELECT current_revision FROM routing.metadata_records WHERE id='{draft['id']}'"),
        "events": {s: int(base.sql(f"SELECT count(*) FROM {s}.permission_events")) for s in ("spatial", "routing")},
        "lost_events_present": int(base.sql("SELECT count(*) FROM spatial.permission_events WHERE id IN ('%s','%s')" % (acks["revoke"]["event_id"], acks["withdraw_area_note"]["event_id"]))),
    }
    assert restored["stale_grant"] == "1" and restored["area_note"] == "published" and restored["road_note"] == "published" and restored["lost_events_present"] == 0, ("the restore must predate the lost updates", restored)
    assert restored["events"] == t0_events, restored
    report["steps"].append({"step": "restore T0 (lost security updates)", "restored": restored})

    def fenced_matrix():
        out = {}
        for name, (client, path) in protected.items():
            r = q(path, client)
            out[name] = {"status": r["status"], "code": r["code"], "leaks": leaks(r, list(canaries.values()) + [area["id"]]), "etag": "etag" in {k.lower() for k in r["headers"]}}
        for name, path in public.items():
            out["public_" + name] = {"status": q(path, anonymous)["status"]}
        out["session_viewer"] = {"status": q("/api/v1/maps-session/session", viewer)["status"]}
        out["directions"] = {"status": q("/api/v1/routes/directions", anonymous, method="POST", value={"locations": [{"lon": 77.65, "lat": 12.95}, {"lon": 77.655, "lat": 12.95}], "profile": "car",
                             "graph_release": caps["graph_release"], "coverage_snapshot": caps["coverage_snapshot"], "profile_gate": caps["profile_gate"], "exclude_ferries": False})["status"]}
        return out

    def assert_fenced(m):
        for name in protected:
            assert m[name]["status"] == 503 and m[name]["code"] == FENCED and not m[name]["leaks"] and not m[name]["etag"], (name, m[name])
        assert m["directions"]["status"] == 503, m["directions"]
        for name in public:
            assert m["public_" + name]["status"] == 200, (name, m["public_" + name])
        assert m["session_viewer"]["status"] == 200, m["session_viewer"]

    # Variant B: journal unavailable.
    aside = volume_tar(JOURNAL_VOLUME, "/j", "journal.tar")
    docker("run", "--rm", "--network", "none", "--user", "0:0", "--entrypoint", "sh", "-v", f"{JOURNAL_VOLUME}:/j", image(), "-c", "rm -f /j/*.jsonl")
    since_b = utc()
    fence_b = time.monotonic()
    recreate_edges("fenced")
    time.sleep(15)  # three reconciliation retries
    b = fenced_matrix()
    assert_fenced(b)
    b_logs = {n: logs(n, since_b) for n in (E1, E2)}
    retained(b_logs, "variant B")
    for n, text in b_logs.items():
        assert "recovery_scope_opened" not in text, (n, "a scope opened without history")
        assert re.search(r'recovery_reconcile_failed.*error_kind=journal_coverage|"error_kind":"journal_coverage"', text), (n, "the missing history is not the logged cause")
    report["steps"].append({"step": "variant B: journal unavailable", "journal_tar_sha256": aside, "fenced_for_s": round(time.monotonic() - fence_b, 1), "matrix": b,
                            "failure_kinds": sorted(set(re.findall(r'error_kind[=":]+([a-z_]+)', "".join(b_logs.values()))))})

    # Variant A: journal restored; reconcile.
    for name in (E1, E2):
        docker("stop", "--time", "25", name)
    docker("run", "--rm", "--network", "none", "--user", "0:0", "--entrypoint", "sh", "-v", f"{JOURNAL_VOLUME}:/j", "-v", f"{PRIVATE}:/backup", image(), "-c", "tar -C /j --numeric-owner -xpf /backup/journal.tar")
    since_a = utc()
    recreate_edges("fenced")
    early = fenced_matrix()  # before reconciliation completes or right after: never a stale protected answer
    for name in protected:
        assert early[name]["status"] in (503, 200, 404) and not (early[name]["status"] == 200 and name in ("viewer_area", "viewer_export")), (name, early[name])
    a_started = time.monotonic()
    wait(lambda: all(logs(n, since_a).count("recovery_scope_opened") == 4 for n in (E1, E2)), limit=90, what="every scope reconciled on both edges")
    reconcile_s = round(time.monotonic() - a_started, 1)
    a_logs = {n: logs(n, since_a) for n in (E1, E2)}
    retained(a_logs, "variant A")

    def reconciled_checks():
        m = matrix()
        assert m["viewer_area"]["status"] == 404 and m["viewer_export"]["status"] == 404, ("stale grant served", m["viewer_area"]["status"], m["viewer_export"]["status"])
        assert m["owner_area"]["status"] == 200 and m["owner_export"]["status"] == 200, "owner lost current access"
        assert m["public_area_note"]["status"] == 404 and not leaks(m["public_area_note"], [canaries["area_note"]]), m["public_area_note"]["status"]
        assert m["route_enrichment"]["status"] == 200 and not leaks(m["route_enrichment"], [canaries["road_note"]]), "withdrawn road note on route enrichment"
        assert m["owner_note_history"]["status"] == 200 and leaks(m["owner_note_history"], [REASON + "-withdraw"]), "the replayed withdrawal lost its reason"
        assert not leaks(m["viewer_search"], list(canaries.values())), "viewer search shows revoked or withdrawn data"
        draft_body = m["owner_draft"]["body"]
        assert m["owner_draft"]["status"] == 200 and leaks(m["owner_draft"], [canaries["draft"]]) and not leaks(m["owner_draft"], [canaries["draft_t1"]]), "the lost binding edit"
        binding = json.loads(m["owner_section"]["body"]["document_json"]) if m["owner_section"]["status"] == 200 else {}
        assert binding.get("graph_release") == caps["graph_release"] and binding.get("state") == "matched", ("binding graph", binding.get("graph_release"), binding.get("state"))
        # The lost binding update is not resurrected, and no surviving binding names it.
        for name, path in lost_paths.items():
            assert q(path, owner)["status"] == 404, (name, "a lost binding update came back")
        assert not leaks(m["owner_road_notes"], [canaries["lost_binding"], lost_section["resource_id"]]), "the section lists a lost binding"
        lifecycles = re.findall(r'"lifecycle":"([a-z]+)"', m["owner_road_notes"]["raw"].decode())
        assert "withdrawn" in lifecycles, lifecycles
        return m, draft_body
    a, draft_body = reconciled_checks()
    events = {s: int(base.sql(f"SELECT count(*) FROM {s}.permission_events")) for s in ("spatial", "routing")}
    replay = {
        "revoke_events": int(base.sql(f"SELECT count(*) FROM spatial.permission_events WHERE resource_id='{area['id']}' AND operation='revoke'")),
        "area_note_withdrawals": int(base.sql(f"SELECT count(*) FROM spatial.permission_events WHERE resource_id='{note['id']}' AND operation='withdraw'")),
        "road_note_withdrawals": int(base.sql(f"SELECT count(*) FROM routing.permission_events WHERE resource_id='{road['id']}' AND operation='withdraw'")),
        "watermarks_current": base.sql(f"SELECT bool_and(i.epoch=a.epoch) FROM spatial.resource_authorities a JOIN spatial.resource_invalidations i ON i.resource_id=a.id WHERE a.id IN ('{area['id']}','{note['id']}')"),
    }
    assert replay["revoke_events"] == 1 and replay["area_note_withdrawals"] == 1 and replay["road_note_withdrawals"] == 1 and replay["watermarks_current"] == "t", replay
    report["steps"].append({"step": "variant A: reconciled", "reconcile_after_start_s": reconcile_s, "early_matrix": {k: v["status"] for k, v in early.items()},
                            "matrix": {k: v["status"] for k, v in a.items()}, "replay": replay, "events": events,
                            "reconciled_logs": [l for n in (E1, E2) for l in a_logs[n].splitlines() if "recovery_reconciled" in l or "recovery_scope_opened" in l]})

    # Idempotence: reconcile again on fresh fenced processes; nothing changes.
    for name in (E1, E2):
        docker("stop", "--time", "25", name)
    since_r = utc()
    recreate_edges("fenced")
    wait(lambda: all(logs(n, since_r).count("recovery_scope_opened") == 4 for n in (E1, E2)), limit=90, what="second reconciliation")
    again = {s: int(base.sql(f"SELECT count(*) FROM {s}.permission_events")) for s in ("spatial", "routing")}
    assert again == events, ("a repeated reconciliation changed state", events, again)
    second = [l for n in (E1, E2) for l in logs(n, since_r).splitlines() if "recovery_reconciled" in l]
    assert second and all(re.search(r'replayed_lost[=":]+0\b', l) for l in second), second

    # Normal mode: the same checks.
    recreate_edges("")
    normal, _ = reconciled_checks()
    status, journey, _, _ = owner.request("POST", "/api/v1/routes/directions", {"locations": [{"lon": 77.65, "lat": 12.95}, {"lon": 77.655, "lat": 12.95}], "profile": "car",
                                            "graph_release": caps["graph_release"], "coverage_snapshot": caps["coverage_snapshot"], "profile_gate": caps["profile_gate"], "exclude_ferries": False}, mutation=True)
    assert status == 200 and journey.get("routes"), status
    report["steps"].append({"step": "repeat reconciliation and normal mode", "events_after_repeat": again, "second_reconciliation_logs": second,
                            "normal_matrix": {k: v["status"] for k, v in normal.items()}, "owner_directions": status,
                            "public_reads": {k: q(p, anonymous)["status"] for k, p in public.items()}})
    report["elapsed_s"] = round(time.time() - started, 1)
    report["outcome"] = "passed"
    report["passed"] = True
    (OUT / "P15-T012-runtime.json").write_text(json.dumps(report, indent=2, default=str) + "\n")
    shutil.rmtree(PRIVATE, ignore_errors=True)  # disposable backups of synthetic fixture data
    print(json.dumps({"outcome": "passed", "elapsed_s": report["elapsed_s"]}))


if __name__ == "__main__":
    try:
        main()
    except BaseException:
        # Leave the stack serving normally; the failed run's backups stay in PRIVATE for diagnosis.
        try:
            recreate_edges("")
        except BaseException as cleanup:
            print("edge normal-mode recreate failed:", type(cleanup).__name__, file=sys.stderr)
        raise

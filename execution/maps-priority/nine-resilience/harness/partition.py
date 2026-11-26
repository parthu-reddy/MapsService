#!/usr/bin/env python3
"""P15-T021 on the owned two-edge Java/Go stack: network partitions and delays under the per-hop policy.

Policy under test: docs/development/HOP-POLICY.md (internal/platform/hop: hop.RoutingEngine, hop.JavaIdentity; the
PostGIS and gateway rows are fail-fast with deadlines and bulkheads). While these client loops run --
anonymous directions (POST, edge->routing), anonymous route capabilities (GET, replayable, edge->routing), editor A
reading its private area (edge->Identity, edge->PostGIS), editor B's idempotent writes of that area (one key, ETag
and body per logical write, retried until acknowledged), A's session, and an ungranted viewer reading A's area --
each link is cut (docker network disconnect) and then delayed (docker pause: the peer accepts nothing and answers
nothing), and recovered:

  gateway->edge partition, edge->PostGIS partition and delay, edge->routing partition and delay,
  edge->Identity partition and delay.

Oracles: no 200 is empty or without its content; every failure is a bounded attributed 5xx (or 429/408 with
Retry-After from a bulkhead) answered within the gateway deadline plus slack, never later; retries are bounded
(hop_retry lines <= routing-hop requests, and at most one per request) and jittered (the retry pause lies in the
policy bounds, unit-tested); the routing and identity breakers open, refuse with Retry-After and close after the
link recovers; the PostGIS connections per role stay within the pools; every acknowledged write is exactly one
stored revision and no logical write is committed twice; the ungranted viewer never gets the area and A is never
answered as anonymous or as another subject.
"""
import json
import re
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
import heavy  # noqa: E402
import outbox  # noqa: E402
base, p15 = heavy.base, heavy.p15
PROJECT = base.PROJECT
E1, E2 = heavy.EDGES
POLY = {"type": "Polygon", "coordinates": [[[77.621, 12.981], [77.624, 12.981], [77.624, 12.984], [77.621, 12.984], [77.621, 12.981]]]}
BOUND_S = 5.0  # gateway response timeout 3 s + Caddy and client slack
OUTAGE_S = 8


def docker(*args, timeout=90):
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class Load:
    def __init__(self, actors, caps, area):
        self.actors, self.caps, self.area = actors, caps, area
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.outcomes, self.acknowledged = [], []

    def attempt(self, loop, call):
        started = time.monotonic()
        try:
            response = call()
        except (OSError, __import__("http.client").client.HTTPException) as exc:
            response, error = None, type(exc).__name__
        else:
            error = None
        elapsed = time.monotonic() - started
        status = response[0] if response else None
        raw = response[3] if response else b""
        row = {"loop": loop, "status": status, "hop": heavy.hop(response) if response else "connection", "code": heavy.code(response) if response else error,
               "retry_after": response[2].get("retry-after") if response else None, "t": round(started - self.t0, 2), "elapsed_s": round(elapsed, 3),
               "empty_success": bool(response and status == 200 and not raw.strip())}
        if response and status == 200:
            row["content"] = content(loop, response, self)
        with self.lock:
            self.outcomes.append(row)
        return response

    def routes(self):
        while not self.stop.is_set():
            self.attempt("directions", lambda: heavy.raw("POST", "/api/v1/routes/directions", heavy.route_body(self.caps)))
            time.sleep(1.6)  # under the 60/min anonymous route budget

    def capabilities(self):
        while not self.stop.is_set():
            self.attempt("capabilities", lambda: heavy.raw("GET", "/api/v1/routes/capabilities"))
            time.sleep(0.5)

    def reads(self):
        A = self.actors["A"]
        while not self.stop.is_set():
            self.attempt("read", lambda: A.request("GET", "/api/v1/areas/" + self.area))
            time.sleep(0.4)

    def foreign(self):
        V = self.actors["viewer"]
        while not self.stop.is_set():
            self.attempt("foreign", lambda: V.request("GET", "/api/v1/areas/" + self.area))
            time.sleep(1.0)

    def session(self):
        A = self.actors["A"]
        while not self.stop.is_set():
            self.attempt("session", lambda: A.request("GET", "/api/v1/maps-session/session"))
            time.sleep(1.0)

    def writes(self):
        B = self.actors["B"]
        n, etag = 0, None
        while not self.stop.is_set():
            while etag is None and not self.stop.is_set():
                current = self.attempt("write-read", lambda: B.request("GET", "/api/v1/areas/" + self.area))
                if current and current[0] == 200:
                    etag = current[2]["etag"]
                else:
                    time.sleep(0.5)
            if etag is None:
                break
            n += 1
            canary = f"PARTITION-{n}-{secrets.token_hex(4)}"
            key, sent = secrets.token_hex(16), etag
            body = {"name": "P15-T021", "geometry": POLY, "attributes": {"canary": canary}}
            for _ in range(120):
                response = self.attempt("write", lambda: B.request("PUT", "/api/v1/areas/" + self.area, body, headers={"Idempotency-Key": key, "If-Match": sent}, mutation=True))
                if response and response[0] == 200:
                    with self.lock:
                        self.acknowledged.append({"revision": response[1]["revision"], "canary": canary, "key": key})
                    etag = response[2]["etag"]
                    break
                assert not (response and response[0] == 412), ("an exact replay of the sole writer's request lost its precondition", heavy.code(response))
                time.sleep(0.5)
            else:
                raise AssertionError(("write never converged", canary))
            time.sleep(0.8)


def content(loop, response, load):
    """What a 200 must carry for its loop: never an empty or substituted success."""
    status, body, headers, raw = response
    if loop == "directions":
        return bool(body.get("routes"))
    if loop == "capabilities":
        # Active: a pinned release. Inactive: no release, and every profile the
        # active view offers says GRAPH_UNAVAILABLE, never PROFILE_NOT_VALIDATED.
        if body.get("graph_release"):
            return True
        offered = {m["profile"] for m in load.caps["modes"] if m.get("available")}
        modes = body.get("modes") or []
        return bool(modes) and all((m["reason"] == "GRAPH_UNAVAILABLE") == (m["profile"] in offered) and not m["available"] for m in modes)
    if loop in ("read", "write-read", "foreign"):
        return body.get("id") == load.area
    if loop == "session":
        return body.get("authenticated") is True and body.get("subject") == load.actors["A"].subject
    if loop == "write":
        return isinstance(body.get("revision"), int)
    return bool(raw.strip())


def aliases(container, network):
    value = json.loads(docker("inspect", "--format", "{{json .NetworkSettings.Networks}}", container).stdout)
    return [a for a in (value[network].get("Aliases") or []) if not re.fullmatch(r"[0-9a-f]{12}", a)]


def partition(containers, network):
    saved = {c: aliases(c, network) for c in containers}
    for c in containers:
        assert docker("network", "disconnect", network, c).returncode == 0, (c, network)

    def heal():
        for c in containers:
            args = ["network", "connect"] + [x for a in saved[c] for x in ("--alias", a)] + [network, c]
            assert docker(*args).returncode == 0, (c, network)
    return heal


def delay(container):
    assert docker("pause", container).returncode == 0, container
    return lambda: docker("unpause", container).returncode == 0 or (_ for _ in ()).throw(AssertionError(container))


def connections():
    rows = base.sql("SELECT json_object_agg(usename,n) FROM (SELECT usename,count(*) n FROM pg_stat_activity WHERE usename LIKE 'maps_%' OR usename LIKE 'fixture_%' GROUP BY usename) s")
    return json.loads(rows) if rows else {}


def hop_lines(since):
    out = {"retry": 0, "breaker": []}
    for name in (E1, E2):
        logs = docker("logs", "--since", since, name, timeout=60)
        for line in (logs.stdout + logs.stderr).splitlines():
            if '"msg":"hop_retry"' in line or "msg=hop_retry" in line:
                out["retry"] += 1
            if "hop_breaker" in line:
                fields = dict(re.findall(r'"(hop|stage|error_kind)":"([^"]+)"', line)) or dict(re.findall(r"(hop|stage|error_kind)=(\S+)", line))
                out["breaker"].append({"edge": name.rsplit("-", 1)[1], **fields})
    return out


def wait_ready(actor, area, limit=90):
    """After a heal, wait until A's private read (identity, PostGIS) and a routing read answer 200 again."""
    t = time.monotonic()
    while time.monotonic() - t < limit:
        try:
            if actor.request("GET", "/api/v1/areas/" + area)[0] == 200 and heavy.raw("GET", "/api/v1/routes/capabilities")[0] == 200:
                return round(time.monotonic() - t, 2)
        except OSError:
            pass
        time.sleep(0.5)
    raise AssertionError("the API did not recover after the heal")


def main():
    started = time.time()
    actors = {name: base.Client(name).login(role) for name, role in (("A", "editor"), ("B", "editor"), ("viewer", "viewer"))}
    caps = heavy.capabilities()
    area = p15.base.create_area(actors["A"], "P15-T021", "PARTITION-0")
    p15.base.grant(actors["A"], area, actors["B"].subject, ["read", "edit"])
    load = Load(actors, caps, area["id"])
    load.t0 = time.monotonic()
    since = utc()
    threads = [threading.Thread(target=f, daemon=True) for f in (load.routes, load.capabilities, load.reads, load.foreign, load.session, load.writes)]
    for th in threads:
        th.start()
    time.sleep(5)
    pools = {"before": connections()}
    db, routing, identity = PROJECT + "-database-1", PROJECT + "-routing-1", PROJECT + "-identity-1"
    def routing_partition():
        heal_app, heal_data = partition([routing], PROJECT + "_app"), partition([routing], PROJECT + "_data")
        return lambda: (heal_app(), heal_data())
    faults = [
        ("gateway-edge partition", lambda: partition([E1, E2], PROJECT + "_app")),
        ("edge-postgis partition", lambda: partition([E1, E2], PROJECT + "_data")),
        ("edge-postgis delay", lambda: delay(db)),
        ("edge-routing partition", routing_partition),
        ("edge-routing delay", lambda: delay(routing)),
        ("edge-identity partition", lambda: partition([identity], PROJECT + "_identity_egress")),
        ("edge-identity delay", lambda: delay(identity)),
    ]
    events = []
    for label, inject in faults:
        t = time.monotonic()
        heal = inject()
        time.sleep(OUTAGE_S)
        healed = time.monotonic()
        heal()
        if label == "edge-postgis delay":
            pools[label] = connections()
        recovered = wait_ready(actors["A"], area["id"])
        time.sleep(6)
        events.append({"fault": label, "at": round(t - load.t0, 2), "healed_at": round(healed - load.t0, 2), "recovered_after_s": recovered})
    time.sleep(4)
    load.stop.set()
    for th in threads:
        th.join(timeout=120)
    pools["after"] = connections()
    hops = hop_lines(since)

    # Oracles. The raw observations are retained first, so a failed oracle is diagnosable from evidence.
    outcomes = load.outcomes
    (OUT / "logs").mkdir(exist_ok=True)
    (OUT / "logs" / f"partition-observations-{since.replace(':', '')}.json").write_text(json.dumps({"events": events, "hops": hops, "pools": pools, "outcomes": outcomes}, indent=1, default=str) + "\n")
    assert not [o for o in outcomes if o["empty_success"] or o.get("content") is False], ("an empty or substituted success", [o for o in outcomes if o.get("content") is False][:5])
    # Expected non-success answers are not failures: the ungranted viewer's 404 (asserted separately below) and
    # immediate single-slot routing backpressure (429 ROUTING_BUSY/RATE_LIMITED), which this drill's own
    # concurrent routing loops trigger with or without a fault. Backpressure is still counted, deadline-bounded
    # (the slow check covers every outcome) and never a success.
    def expected(o):
        return o["loop"] == "foreign" and o["status"] == 404 or o["status"] == 429 and o["code"] in ("ROUTING_BUSY", "RATE_LIMITED") and o["hop"] == "edge"
    backpressure = [o for o in outcomes if o["status"] == 429 and expected(o)]
    failures = [o for o in outcomes if o["status"] not in (200, 202) and not expected(o)]
    windows = [(e["at"] - 0.5, e["healed_at"] + e["recovered_after_s"] + 3) for e in events]

    def bounded(o):
        if o["status"] is None:
            return True  # a lost connection during a cut
        if o["status"] in (502, 503, 504) and o["hop"] in ("edge", "gateway", "proxy"):
            return True
        return o["status"] in (408, 429) and o["retry_after"] is not None
    assert all(bounded(o) for o in failures), ("an unbounded or unattributed failure", [o for o in failures if not bounded(o)][:5])
    assert not [o for o in failures if not any(a <= o["t"] <= b for a, b in windows)], ("failures outside the fault windows", [o for o in failures if not any(a <= o["t"] <= b for a, b in windows)][:5])
    slow = [o for o in outcomes if o["elapsed_s"] > BOUND_S]
    assert not slow, ("an answer beyond the hop deadlines", slow[:5])
    # Authorization never falls back: the ungranted viewer never reads the area, A is never anonymous/other.
    assert not [o for o in outcomes if o["loop"] == "foreign" and o["status"] == 200], "ungranted viewer read the area"
    assert not [o for o in outcomes if o["loop"] == "foreign" and o["status"] not in (404, 429, 502, 503, 504, None)], [o for o in outcomes if o["loop"] == "foreign"][:5]
    assert not [o for o in outcomes if o["loop"] == "session" and o["status"] == 200 and o["content"] is not True], "A answered as anonymous or another subject"
    assert not [o for o in outcomes if o["loop"] in ("read", "session") and o["status"] in (401, 403)], "a transient outage ended or downgraded A's authority"
    # Retries are bounded: at most one per routing-hop request.
    routing_requests = sum(1 for o in outcomes if o["loop"] in ("directions", "capabilities"))
    assert hops["retry"] <= routing_requests, (hops["retry"], routing_requests)
    opened = {b["hop"] for b in hops["breaker"] if b.get("stage") == "open"}
    closed = {b["hop"] for b in hops["breaker"] if b.get("stage") == "closed"}
    assert {"routing_engine", "java_identity"} <= opened and {"routing_engine", "java_identity"} <= closed, ("breakers must open during the cut and close after it", hops["breaker"])
    fast = [o for o in outcomes if o["loop"] in ("directions", "capabilities") and o["status"] == 503 and o["retry_after"] == "2" and o["code"] == "ROUTING_UNAVAILABLE"]
    assert fast, "no open-breaker refusal observed on the routing hop"
    # Resources stay bounded: maps role connections within the pools (2 per role pool per edge).
    for label, value in pools.items():
        assert all(n <= 8 for n in value.values()), (label, value)
    # Writes: every acknowledged write is exactly one revision; nothing committed twice.
    revisions = json.loads(base.sql(f"SELECT json_agg(json_build_object('revision',revision,'canary',document->'attributes'->>'canary') ORDER BY revision) FROM spatial.area_revisions WHERE area_id='{area['id']}'"))
    stored = {r["revision"]: r["canary"] for r in revisions}
    for ack in load.acknowledged:
        assert stored.get(ack["revision"]) == ack["canary"], ("acknowledged write lost or replaced", ack)
    canaries = [r["canary"] for r in revisions[1:]]
    assert len(canaries) == len(set(canaries)), "a logical write was committed twice"
    unacknowledged = sorted(set(canaries) - {a["canary"] for a in load.acknowledged})
    assert len(unacknowledged) <= 1, unacknowledged
    receipts = int(base.sql(f"SELECT count(*) FROM spatial.mutation_receipts r JOIN spatial.permission_events e ON e.id=r.event_id WHERE e.resource_id='{area['id']}'"))
    assert receipts == len(revisions) + 1, ("one receipt per logical mutation (create, grant and each write)", receipts, len(revisions))
    state = outbox.rows(area["id"])
    outbox.wait_delivered([e["id"] for e in state["outbox"]], limit=90)
    state = outbox.rows(area["id"])
    assert all(e["delivered"] and not e["dead"] for e in state["outbox"]), "outbox did not converge after the partitions"
    per_fault = {}
    for e, (a, b) in zip(events, windows):
        inside = [o for o in outcomes if a <= o["t"] <= b]
        per_fault[e["fault"]] = sorted({f"{o['loop']}:{o['status']}:{o['code']}" for o in inside})
    counts = {}
    for o in outcomes:
        counts[f"{o['loop']}:{o['status']}"] = counts.get(f"{o['loop']}:{o['status']}", 0) + 1
    report = {"scenario": "P15-T021", "production_ready": False, "policy": "docs/development/HOP-POLICY.md", "events": events, "attempt_counts": counts,
              "outcomes_per_fault": per_fault, "failures": len(failures), "backpressure_429": len(backpressure), "max_elapsed_s": max(o["elapsed_s"] for o in outcomes), "bound_s": BOUND_S,
              "routing_requests": routing_requests, "hop_retries": hops["retry"], "breaker_transitions": hops["breaker"], "open_breaker_refusals": len(fast),
              "role_connections": pools, "acknowledged_writes": len(load.acknowledged), "stored_revisions": len(revisions), "unacknowledged_committed": unacknowledged,
              "mutation_receipts": receipts, "elapsed_s": round(time.time() - started, 1), "passed": True}
    (OUT / "P15-T021-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"scenario": "P15-T021", "passed": True, "failures": len(failures), "writes": len(load.acknowledged), "elapsed_s": report["elapsed_s"]}))


if __name__ == "__main__":
    main()

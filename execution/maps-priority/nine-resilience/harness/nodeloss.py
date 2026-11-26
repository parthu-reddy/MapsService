#!/usr/bin/env python3
"""P15-T015 on the owned two-edge Java/Go stack: node loss during route, read, write and job operations.

Topology: ApiGateway -> `edge` (two replicas, each also an outbox worker). Recorded deadlines (read in source):
- server.run: MAPS_DRAIN_WAIT default 2 s propagation, then http.Server.Shutdown bounded at 10 s; the edge's
  listener timeouts are ReadHeader 2 s, Read 3 s, Write 4 s. Compose stop_grace_period 25 s.
- readiness.New(checks, interval 1 s, timeout 1 s, maxAge 3 s); server.listenWhenReady opens the listener only after
  the first passing check (poll 100 ms).
- gateway: connect-timeout 300 ms, response-timeout 3 s; reactor-netty tries the next resolved address on a refused
  connect (TransportConnector.doConnect).

Drill, while four client loops run (anonymous directions, A's area reads, A's idempotent area writes, A's export jobs):
1. graceful stop of edge-1 (SIGTERM drain); 2. start edge-1 with its identity network disconnected, so it is unready:
it must not listen and must log no request while every request is served by edge-2; 3. reconnect: it listens;
4. SIGKILL edge-2 (abrupt loss) and start it again. Clients retry failures (writes with the same Idempotency-Key).
Oracles: every acknowledged write is exactly one revision with its own document; no write is duplicated; every
failure is a bounded 5xx (or a connection error) attributed to its hop, never a 200 without content; jobs converge.
"""
import hashlib
import json
import secrets
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/nine-resilience"
sys.path.insert(0, str(ROOT / "execution/maps-priority/nine-resilience/harness"))
sys.argv = sys.argv[:1]
import heavy  # noqa: E402  (this batch: raw(), hop(), code(), route_body())
import outbox  # noqa: E402  (this batch: rows(), wait_delivered())
base, p15 = heavy.base, heavy.p15
PROJECT = base.PROJECT
E1, E2 = heavy.EDGES
POLY = {"type": "Polygon", "coordinates": [[[77.611, 12.981], [77.614, 12.981], [77.614, 12.984], [77.611, 12.984], [77.611, 12.981]]]}


def docker(*args, timeout=90):
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)


class Load:
    def __init__(self, actors, caps, area, record):
        self.actors, self.caps, self.area, self.record = actors, caps, area, record
        self.stop = threading.Event()
        self.lock = threading.Lock()
        self.outcomes = []        # every attempt: (loop, status, hop, code, t)
        self.acknowledged = []    # writes acknowledged to the client: (revision, canary)
        self.jobs = []

    def note(self, loop, response, started):
        status = response[0] if response else None
        row = {"loop": loop, "status": status, "hop": heavy.hop(response) if response else "connection", "code": heavy.code(response) if response else None,
               "t": round(started - self.t0, 2), "empty_success": bool(response and status == 200 and not response[3].strip())}
        with self.lock:
            self.outcomes.append(row)
        return row

    def attempt(self, loop, call):
        started = time.monotonic()
        try:
            response = call()
        except (OSError, http_errors()):
            self.note(loop, None, started)
            return None
        self.note(loop, response, started)
        return response

    def routes(self):
        while not self.stop.is_set():
            self.attempt("route", lambda: heavy.raw("POST", "/api/v1/routes/directions", heavy.route_body(self.caps)))
            time.sleep(1.6)  # 37/min: under the 60/min anonymous route budget, so a 429 here is a finding

    def reads(self):
        A = self.actors["A"]
        while not self.stop.is_set():
            self.attempt("read", lambda: A.request("GET", "/api/v1/areas/" + self.area))
            time.sleep(0.3)

    def writes(self):
        """Only B writes this area, so one logical write keeps its key, ETag and body for every retry: an exact
        replay returns the stored answer when an earlier attempt committed but its response was lost."""
        B = self.actors["B"]
        n = 0
        etag = None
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
            canary = f"NODELOSS-{n}-{secrets.token_hex(4)}"
            key = secrets.token_hex(16)
            body = {"name": "P15-T015", "geometry": POLY, "attributes": {"canary": canary}}
            sent = etag
            for _ in range(60):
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

    def exports(self):
        A = self.actors["A"]
        while not self.stop.is_set():
            enqueue = self.attempt("job-enqueue", lambda: A.request("POST", f"/api/v1/resources/{self.area}/export-jobs", raw=b"", mutation=True))
            if enqueue and enqueue[0] == 202:
                job = enqueue[1]["id"]
                for _ in range(40):
                    run = self.attempt("job-execute", lambda: A.request("POST", f"/api/v1/resource-jobs/{job}/execute", raw=b"", mutation=True))
                    if run and run[0] == 200 and run[1].get("state") == "complete":
                        break
                    time.sleep(0.5)
                with self.lock:
                    self.jobs.append(job)
            time.sleep(2.0)


def http_errors():
    import http.client
    return http.client.HTTPException


def request_ids(name, since):
    logs = docker("logs", "--since", since, name, timeout=60)
    return [line for line in (logs.stdout + logs.stderr).splitlines() if '"msg":"request_completed"' in line]


def served(name, since, until):
    """request_completed lines the edge logged between two host unix times (docker logs --since/--until)."""
    logs = docker("logs", "--since", f"{since:.3f}", "--until", f"{until:.3f}", name, timeout=60)
    return sum(1 for line in (logs.stdout + logs.stderr).splitlines() if '"msg":"request_completed"' in line)


def serving(window=3.0):
    now = time.time()
    counts = {name: served(name, now - window, now) for name in (E1, E2)}
    target = max(counts, key=counts.get)
    assert counts[target] > 0, ("no edge served the load", counts)
    return target, counts


def burst(load, n=6):
    """Concurrent directions released together, so requests are in flight when a node is lost."""
    gate = threading.Barrier(n + 1)

    def one():
        gate.wait()
        load.attempt("burst", lambda: heavy.raw("POST", "/api/v1/routes/directions", heavy.route_body(load.caps)))
    threads = [threading.Thread(target=one, daemon=True) for _ in range(n)]
    for t in threads:
        t.start()
    gate.wait()
    return threads


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def main():
    started = time.time()
    actors = {name: base.Client(name).login(role) for name, role in (("A", "editor"), ("B", "editor"))}
    caps = heavy.capabilities()
    area = p15.base.create_area(actors["A"], "P15-T015", "NODELOSS-0")
    p15.base.grant(actors["A"], area, actors["B"].subject, ["read", "edit"])
    for name in (E1, E2):
        assert docker("inspect", "--format", "{{.State.Running}}", name).stdout.strip() == "true", name
    load = Load(actors, caps, area["id"], area)
    load.t0 = time.monotonic()
    threads = [threading.Thread(target=f, daemon=True) for f in (load.routes, load.reads, load.writes, load.exports)]
    for t in threads:
        t.start()
    events = []
    phases = []

    def phase(label, since):
        until = time.time()
        phases.append({"phase": label, "served": {n.removeprefix(PROJECT + "-"): served(n, since, until) for n in (E1, E2)}, "seconds": round(until - since, 1)})
        return until

    mark = time.time()
    time.sleep(6)
    # 1. Graceful stop of the replica that is serving (the gateway pools to one resolved address).
    first, before = serving()
    other = E2 if first == E1 else E1
    mark = phase("before graceful stop", mark)
    t = time.monotonic()
    docker("stop", "--time", "25", first)
    events.append({"event": "graceful stop", "node": first, "served_in_prior_3s": before, "at": round(t - load.t0, 2), "took_s": round(time.monotonic() - t, 2)})
    time.sleep(4)
    # 2. Unready replacement: start it without its identity network.
    net = PROJECT + "_identity_egress"
    assert docker("network", "disconnect", net, first).returncode == 0
    mark = phase("after graceful stop", mark)
    since = utc()
    t = time.monotonic()
    assert docker("start", first).returncode == 0
    time.sleep(10)
    logs = docker("logs", "--since", since, first)
    unready_logs = logs.stderr + logs.stdout
    served_while_unready = request_ids(first, since)
    assert "service waiting for readiness" in unready_logs and "service listening" not in unready_logs, "replacement listened while unready"
    assert served_while_unready == [], ("unready replacement received traffic", len(served_while_unready))
    mark = phase("replacement unready", mark)
    assert phases[-1]["served"][first.removeprefix(PROJECT + "-")] == 0 and phases[-1]["served"][other.removeprefix(PROJECT + "-")] > 0, phases[-1]
    events.append({"event": "unready replacement", "node": first, "at": round(t - load.t0, 2), "observed_s": 10, "requests_served": 0, "listening": False})
    # 3. Recover its dependency: it must start listening.
    assert docker("network", "connect", net, first).returncode == 0
    heavy.wait_listening(first, time.monotonic(), 60)
    events.append({"event": "replacement ready", "node": first, "at": round(time.monotonic() - load.t0, 2)})
    time.sleep(6)
    # 4. Abrupt loss (SIGKILL: no drain) of whichever replica now serves, with a burst in flight.
    victim, before = serving()
    mark = phase("before abrupt kill", mark)
    inflight = burst(load)
    time.sleep(0.05)
    t = time.monotonic()
    docker("kill", "--signal", "KILL", victim)
    events.append({"event": "abrupt kill", "node": victim, "served_in_prior_3s": before, "burst_in_flight": len(inflight), "at": round(t - load.t0, 2)})
    for th in inflight:
        th.join(timeout=30)
    time.sleep(6)
    mark = phase("after abrupt kill", mark)
    assert phases[-1]["served"][(E2 if victim == E1 else E1).removeprefix(PROJECT + "-")] > 0, ("survivor did not take the load", phases[-1])
    t = time.monotonic()
    docker("start", victim)
    heavy.wait_listening(victim, t, 60)
    events.append({"event": "replacement ready", "node": victim, "at": round(time.monotonic() - load.t0, 2), "listening_after_s": round(time.monotonic() - t, 2)})
    time.sleep(6)
    phase("after replacement", mark)
    load.stop.set()
    for th in threads:
        th.join(timeout=60)

    # Oracles.
    outcomes = load.outcomes
    assert not [o for o in outcomes if o["empty_success"]], "a success without content"
    # The burst exceeds the routing worker's ordinary slots on purpose (releasegraph adapter ordinary.acquire):
    # its honest refusal is 429 ROUTING_BUSY from the edge path, counted apart from node-loss failures.
    capacity = [o for o in outcomes if o["loop"] == "burst" and o["status"] == 429 and o["code"] == "ROUTING_BUSY" and o["hop"] == "edge"]
    failures = [o for o in outcomes if o["status"] not in (200, 202) and o not in capacity]
    for o in failures:
        assert o["status"] is None or (o["status"] in (502, 503, 504) and o["hop"] in ("edge", "gateway")), ("failure must be an attributed bounded dependency status or a lost connection", o)
    assert not [o for o in outcomes if o["status"] == 429 and o["loop"] != "burst"], "paced load exceeded its budget"
    # A failure is bounded in time: none outside the drill windows (a few seconds after each event).
    windows = [(e["at"] - 0.5, e["at"] + 12) for e in events if e["event"] in ("graceful stop", "abrupt kill")]
    stray = [o for o in failures if not any(a <= o["t"] <= b for a, b in windows)]
    assert not stray, ("failures outside the node-loss windows", stray[:5])
    # Every acknowledged write is exactly one revision whose document is that write; nothing else was written.
    revisions = json.loads(base.sql(f"SELECT json_agg(json_build_object('revision',revision,'canary',document->'attributes'->>'canary') ORDER BY revision) FROM spatial.area_revisions WHERE area_id='{area['id']}'"))
    stored = {r["revision"]: r["canary"] for r in revisions}
    assert stored[1] == "NODELOSS-0"
    for ack in load.acknowledged:
        assert stored.get(ack["revision"]) == ack["canary"], ("acknowledged write lost or replaced", ack)
    canaries = [r["canary"] for r in revisions[1:]]
    assert len(canaries) == len(set(canaries)), "a logical write was committed twice"
    unacknowledged = sorted(set(canaries) - {a["canary"] for a in load.acknowledged})
    assert len(unacknowledged) <= 1, ("at most the write in flight when the loop stopped may lack an acknowledgement", unacknowledged)
    assert len([o for o in outcomes if o["loop"] == "burst"]) == 6, "a burst request has no recorded outcome"
    assert len(load.acknowledged) >= 5 and len(load.jobs) >= 3, (len(load.acknowledged), len(load.jobs))
    jobs = json.loads(base.sql("SELECT json_agg(json_build_object('id',id,'state',state)) FROM spatial.delivery_jobs WHERE id IN (" + ",".join(f"'{j}'" for j in load.jobs) + ")"))
    converged = [j for j in jobs if j["state"] == "complete"]
    assert len(jobs) == len(load.jobs), "an acknowledged job disappeared"
    assert len(converged) == len(jobs), ("every acknowledged job converged after retry", jobs)
    # Both replicas are also outbox workers: every event of the drill is delivered by a survivor, none dead-lettered,
    # and the resource's invalidation watermark reaches the last committed revision.
    state = outbox.rows(area["id"])
    events_all = [e["id"] for e in state["outbox"]]
    delivered_in = outbox.wait_delivered(events_all, limit=60)
    state = outbox.rows(area["id"])
    assert all(e["delivered"] and not e["dead"] for e in state["outbox"]), ("outbox did not converge", [e for e in state["outbox"] if not e["delivered"] or e["dead"]][:3])
    assert state["watermark"] and int(state["watermark"]["revision"]) == revisions[-1]["revision"], ("watermark behind the last committed revision", state["watermark"], revisions[-1]["revision"])
    worker = {"events": len(events_all), "delivered_after_load_s": delivered_in, "dead_lettered": 0, "max_attempts": max(e["attempts"] for e in state["outbox"]),
              "watermark_revision": int(state["watermark"]["revision"])}
    per_edge = {name: len(request_ids(name, "30m")) for name in (E1, E2)}
    counts = {}
    for o in outcomes:
        key = f"{o['loop']}:{o['status']}"
        counts[key] = counts.get(key, 0) + 1
    report = {"scenario": "P15-T015", "production_ready": False, "events": events, "attempt_counts": counts,
              "failures": failures, "acknowledged_writes": len(load.acknowledged), "stored_revisions": len(revisions),
              "unacknowledged_committed": unacknowledged, "jobs": {"enqueued": len(load.jobs), "states": sorted({j["state"] for j in jobs}), "converged": len(converged)},
              "requests_logged_per_edge": per_edge, "served_per_phase": phases, "outbox_worker": worker,
              "burst": [o for o in outcomes if o["loop"] == "burst"], "burst_capacity_refusals": len(capacity),
              "deadlines": {"drain_wait_s": 2, "shutdown_bound_s": 10, "stop_grace_period_s": 25, "readiness_interval_s": 1, "readiness_timeout_s": 1,
                            "readiness_max_age_s": 3, "listener_ready_poll_ms": 100, "gateway_connect_timeout_ms": 300, "gateway_response_timeout_s": 3},
              "elapsed_s": round(time.time() - started, 1), "passed": True}
    (OUT / "P15-T015-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"scenario": "P15-T015", "passed": True, "failures": len(failures), "writes": len(load.acknowledged), "elapsed_s": report["elapsed_s"]}))


if __name__ == "__main__":
    main()

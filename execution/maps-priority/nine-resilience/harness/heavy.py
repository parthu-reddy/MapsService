#!/usr/bin/env python3
"""P14-T019 and P09-T029 on the owned two-edge Java/Go stack (nine-resilience/harness/stack.py).

P14-T019: per-endpoint heavy budgets (route, matrix, trace, isochrone, optimise, elevation, export) for anonymous
clients and scoped actors cannot be bypassed by alternating identities, options, body key order, path encodings,
query strings, forged client headers, forwarded-for spoofs or connection reuse; refusals are 429/413 (documented);
one budget holds across both edge replicas (each replica served admitted requests of the same block).
P09-T029: route and concurrency quotas give 429/backpressure at the documented boundary, and coordinate, trace,
token and private route canaries never enter any container log or metric label.

Independent oracles: the documented budgets (config/contracts/controls.v1.json process_budgets_per_minute), the
gateway's pseudonym (HMAC-SHA256 of the client address under the stack's client key, MapsGatewayFilter.pseudonym)
and the bucket names (mapadmission.bucket) recomputed here, matched against platform.heavy_operation_admission rows.
"""
import concurrent.futures
import hashlib
import hmac
import http.client
import json
import re
import secrets
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/nine-resilience"
sys.path.insert(0, str(ROOT / "execution/maps-priority/next-java-combined-runtime/harness"))
sys.path.insert(0, str(ROOT / "execution/maps-priority/p15-t005-derivatives/harness"))
sys.argv = sys.argv[:1]
import runtime as base  # noqa: E402  (unchanged predecessor)
import derivatives as p15  # noqa: E402  (unchanged predecessor; saved_route, summary, leaks)

PROJECT = base.PROJECT
CONTROLS = json.loads((ROOT / "config/contracts/controls.v1.json").read_text())["process_budgets_per_minute"]
ANON = SCOPED = CONTROLS["expensive_per_actor"]
NETWORK = CONTROLS["network"]
OPS = {"calculate": "route", "directions": "route", "matrix": "matrix", "match": "trace", "isochrones": "isochrone", "optimise": "optimise", "elevation": "elevation"}
# Distinctive digits that no fixture uses; the engine snaps them to the synthetic oneway (77.65..77.655, 12.95).
CANARY = {"lon_a": 77.6501739, "lat_a": 12.9500417, "lon_b": 77.6548261, "lat_b": 12.9500583}
CANARY_TEXT = ["77.6501739", "12.9500417", "77.6548261", "12.9500583", "77.650174", "12.950042"]
TRACE_TEXT = ["77.6512347", "12.9500791"]
EDGES = [f"{PROJECT}-edge-1", f"{PROJECT}-edge-2"]


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def bucket_hash(kind, operation, key):
    # mapadmission.bucket then PostgresRelayStore.AdmitHeavy's sha256 of that name.
    return sha(f"{kind}:{operation}:{sha(key)}")


def raw(method, path, body=None, headers=None, conn=None):
    own = conn is None
    conn = conn or http.client.HTTPSConnection("localhost", base.PORT, context=base.TLS, timeout=40)
    h = {"Content-Type": "application/json"} if body is not None else {}
    h.update(headers or {})
    if isinstance(body, (dict, list)):
        body = json.dumps(body, separators=(",", ":")).encode()
    try:
        conn.request(method, path, body, h)
        response = conn.getresponse()
        data = response.read(4 << 20)
        headers_out = {}
        for k, v in response.getheaders():
            headers_out.setdefault(k.lower(), v)  # first value: the edge sets its id before any proxied copy
        headers_out["x-request-ids"] = response.headers.get_all("X-Request-ID") or []
        try:
            decoded = json.loads(data)
        except ValueError:
            decoded = {}
        return response.status, decoded, headers_out, data
    finally:
        if own:
            conn.close()


def hop(response):
    """Which hop answered (CP-058): every edge answer carries its 32-hex X-Request-ID, whatever the body shape (domain
    {"error":{"code"}}, or the identity relay's frozen flat {"code"}); gateway-originated answers carry none."""
    status, body, headers, data = response
    rid = headers.get("x-request-id", "")
    if re.fullmatch(r"[0-9a-f]{32}", rid):
        return "edge"
    if isinstance(body, dict) and ("code" in body or {"timestamp", "status", "path"} <= set(body)):
        return "gateway"  # MapsGatewayFilter {"code"} or Spring's own error JSON
    return "proxy"


def code(response):
    body = response[1]
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        return body["error"].get("code")
    return body.get("code") if isinstance(body, dict) else None


def db_epoch():
    return float(base.sql("SELECT extract(epoch FROM clock_timestamp())"))


def fresh_window(need):
    """Start a block with at least `need` seconds left in the database's current minute window."""
    into = db_epoch() % 60
    if 60 - into < need:
        time.sleep(60 - into + 0.4)
    return int(db_epoch() // 60)


def next_window():
    time.sleep(60 - db_epoch() % 60 + 0.4)


def same_window(start):
    assert int(db_epoch() // 60) == start, "block crossed a budget window; rerun the block"


def heavy_rows():
    out = {}
    for line in base.sql("SELECT bucket_hash||'|'||extract(epoch FROM window_start)::bigint||'|'||used FROM platform.heavy_operation_admission").splitlines():
        key, window, used = line.split("|")
        out[key] = (int(window), int(used))
    return out


def changed(before, after):
    return {k: v[1] - (before[k][1] if k in before and before[k][0] == v[0] else 0) for k, v in after.items() if before.get(k) != v}


def edge_request_ids():
    seen = {}
    for name in EDGES:
        logs = subprocess.run(["docker", "logs", name], capture_output=True, text=True, timeout=60)
        ids = set(re.findall(r'"request_id":"([0-9a-f]{32})"', logs.stdout + logs.stderr))
        seen[name] = ids
    return seen


def wait_listening(name, since, limit=60):
    """The edge logs `service listening` only after its first passing readiness check (server.listenWhenReady)."""
    while time.monotonic() - since < limit:
        logs = subprocess.run(["docker", "logs", "--since", "2m", name], capture_output=True, text=True, timeout=30)
        text = logs.stdout + logs.stderr
        if "service listening" in text.rsplit("service starting", 1)[-1]:
            return
        time.sleep(0.5)
    raise AssertionError((name, "not listening"))


def capabilities():
    status, body, _, _ = raw("GET", "/api/v1/routes/capabilities")
    assert status == 200, ("capabilities", status)
    return body


def route_body(caps, variant=0):
    locations = [{"lon": CANARY["lon_a"], "lat": CANARY["lat_a"]}, {"lon": CANARY["lon_b"], "lat": CANARY["lat_b"]}]
    body = {"locations": locations, "profile": "car", "graph_release": caps["graph_release"], "coverage_snapshot": caps["coverage_snapshot"],
            "profile_gate": caps["profile_gate"], "exclude_ferries": False}
    if caps.get("scope") in ("regional_development", "country_development"):
        body["alternatives"] = False
    if variant % 3 == 1:
        body = dict(reversed(list(body.items())))  # key order
    if variant % 3 == 2:
        return (json.dumps(body, indent=1, sort_keys=True) + "\n").encode()  # whitespace and sorted keys
    return body


def calculate_body(variant=0):
    """The legacy calculate contract (internal/routing/handler.go): locations and profile only; after admission it
    always answers 503 GRAPH_UNAVAILABLE, so it consumes the same route budget without computing."""
    body = {"locations": [{"lon": CANARY["lon_a"], "lat": CANARY["lat_a"]}, {"lon": CANARY["lon_b"], "lat": CANARY["lat_b"]}], "profile": "car"}
    if variant % 2:
        body = {"profile": "car", "locations": body["locations"]}
    return body


def admitted_route(path, response):
    if path.endswith("/calculate"):
        return response[0] == 503 and code(response) == "GRAPH_UNAVAILABLE" and hop(response) == "edge"
    return response[0] == 200 and hop(response) == "edge" and response[1].get("routes")


def analysis_bodies(caps, route):
    q = route_body(caps)
    base_q = {"profile": "car", "exclude_ferries": False, "graph_release": q["graph_release"], "profile_release": route["profile_release"],
              "profile_gate": q["profile_gate"], "coverage_snapshot": q["coverage_snapshot"]}
    geometry = [p for i, leg in enumerate(route["legs"]) for p in (leg["coordinates"][1:] if i else leg["coordinates"])]
    acaps = raw("GET", "/api/v1/routes/analyses/capabilities")[1]
    trace = [{"lon": float(TRACE_TEXT[0]), "lat": float(TRACE_TEXT[1])}] + [{"lon": lon, "lat": lat} for lon, lat in geometry[1:]]
    return {
        "matrix": {**base_q, "sources": q["locations"], "targets": q["locations"]},
        "optimise": {**base_q, "stops": q["locations"], "endpoint_policy": "fixed_start_fixed_end"},
        "match": {**base_q, "trace": trace},
        "isochrones": {**base_q, "origin": q["locations"][0], "metric": "time_s", "cutoffs": [60]},
        "elevation": {"graph_release": q["graph_release"], "geometry": geometry, "spacing_m": 500, "elevation_unit": "m", "interpolation": "none",
                      "dem_release": acaps.get("elevation_dem", {}).get("dem_release")},
    }, acaps


def client_pseudonyms():
    """Candidate gateway pseudonyms for this host's connections (MapsGatewayFilter.pseudonym of clientKey)."""
    key = bytes.fromhex(base.STATE["client_key_secret"])
    inspected = json.loads(subprocess.run(["docker", "network", "inspect", PROJECT + "_ingress"], capture_output=True, text=True, timeout=30).stdout)
    gateways = [c.get("Gateway") for c in inspected[0]["IPAM"]["Config"] if c.get("Gateway")]
    candidates = sorted(set(gateways + ["192.168.65.1", "127.0.0.1", "172.30.244.1"]))
    return {address: hmac.new(key, address.encode(), hashlib.sha256).hexdigest() for address in candidates}


def p14_t019(actors, caps, evidence):
    rows = []
    anonymous_attempts = []
    route = raw("POST", "/api/v1/routes/directions", route_body(caps))
    assert route[0] == 200, p15.summary(route)
    evidence["route"] = route[1]["routes"][0]
    # Block 1: the anonymous route budget, shared by calculate and directions, across both edges.
    next_window()
    start = fresh_window(45)
    before = heavy_rows()
    reuse = http.client.HTTPSConnection("localhost", base.PORT, context=base.TLS, timeout=40)
    reused_sockets = set()
    admitted = []
    switchover = []
    i = 0
    while len(admitted) < ANON:
        if len(admitted) == ANON // 2 and not switchover:
            # Graceful stop of replica 1 (SIGTERM: drain, then close): the second half must land on replica 2
            # and still spend the same shared budget.
            stopped = time.monotonic()
            subprocess.run(["docker", "stop", "--time", "25", EDGES[0]], check=True, capture_output=True, timeout=60)
            switchover.append({"stopped": EDGES[0], "stop_seconds": round(time.monotonic() - stopped, 2)})
        i += 1
        path = "/api/v1/routes/calculate" if i % 2 == 0 else "/api/v1/routes/directions"
        headers = {"X-Maps-Client": "f" * 64, "X-Forwarded-For": f"203.0.113.{i % 250}"} if i % 4 == 3 else {}
        if i % 5 == 4:
            headers["Authorization"] = "Bearer CANARY-AUTH-" + secrets.token_hex(8)
        conn = reuse if i % 2 else None
        response = raw("POST", path, calculate_body(i) if path.endswith("calculate") else route_body(caps, i), headers, conn)
        if conn is not None and reuse.sock is not None:
            reused_sockets.add(id(reuse.sock))
        if switchover and not admitted_route(path, response) and response[0] in (502, 503, 504) and hop(response) != "edge":
            switchover.append({"attempt": i, "status": response[0], "hop": hop(response)})  # a connection lost in the switch; retried
            assert len(switchover) < 6, switchover
            continue
        assert admitted_route(path, response), ("admitted anonymous route", i, path, p15.summary(response))
        assert len(response[2]["x-request-ids"]) == 1, ("one request id per response", response[2]["x-request-ids"])
        admitted.append(response[2]["x-request-id"])
    refusals = []
    variants = [
        ("calculate same body", "POST", "/api/v1/routes/calculate", calculate_body(), {}, None),
        ("calculate other key order", "POST", "/api/v1/routes/calculate", calculate_body(1), {}, None),
        ("directions other options", "POST", "/api/v1/routes/directions", {**route_body(caps), "exclude_ferries": True}, {}, None),
        ("reused connection", "POST", "/api/v1/routes/directions", route_body(caps, 1), {}, reuse),
        ("forged client pseudonym", "POST", "/api/v1/routes/directions", route_body(caps), {"X-Maps-Client": secrets.token_hex(32)}, None),
        ("spoofed forwarded-for", "POST", "/api/v1/routes/directions", route_body(caps), {"X-Forwarded-For": "198.51.100.7", "X-Real-IP": "198.51.100.7"}, None),
        ("whitespace and sorted keys", "POST", "/api/v1/routes/directions", route_body(caps, 2), {}, None),
    ]
    for label, method, path, body, headers, conn in variants:
        response = raw(method, path, body, headers, conn)
        retry = int(response[2].get("retry-after", "0") or 0)
        assert response[0] == 429 and code(response) == "RATE_LIMITED" and hop(response) == "edge" and 1 <= retry <= 60, (label, p15.summary(response))
        refusals.append({"variant": label, "status": 429, "code": "RATE_LIMITED", "retry_after": retry})
    encodings = []
    for path in ["/api/v1/routes//directions", "/api/v1/routes/./directions", "/api/v1/routes/directions/", "/api/v1/routes/%64irections",
                 "/api/v1/routes/directions?alternatives=false", "/api/v1/routes/directions?", "/API/v1/routes/directions", "/api/v1/routes/directions%2F",
                 "/api/v1/routes/../routes/directions"]:
        response = raw("POST", path, route_body(caps))
        assert response[0] in (400, 404, 405, 429) and response[0] != 200, (path, p15.summary(response))
        encodings.append({"path": path, "status": response[0], "hop": hop(response), "code": code(response)})
    reuse.close()
    same_window(start)
    after = heavy_rows()
    delta = changed(before, after)
    pseudonyms = client_pseudonyms()
    matched = [a for a, p in pseudonyms.items() if bucket_hash("anonymous", "route", p) in delta]
    assert len(matched) == 1, ("gateway pseudonym oracle did not identify exactly one client", sorted(delta.values()))
    client = pseudonyms[matched[0]]
    anon_row, net_row = bucket_hash("anonymous", "route", client), bucket_hash("network", "route", client)
    edge_reached = len(refusals) + sum(1 for e in encodings if e["hop"].startswith("edge") and e["status"] == 429)
    assert after[anon_row][1] == ANON, ("anonymous route bucket", after[anon_row])
    assert after[net_row][1] == ANON + edge_reached, ("network route bucket counts every admitted and edge-refused attempt", after[net_row], edge_reached)
    assert set(delta) == {anon_row, net_row}, ("no other bucket moved during the route block", len(delta))
    restart = time.monotonic()
    subprocess.run(["docker", "start", EDGES[0]], check=True, capture_output=True, timeout=60)
    wait_listening(EDGES[0], restart)
    switchover.append({"restarted": EDGES[0], "listening_after_s": round(time.monotonic() - restart, 2)})
    served = edge_request_ids()
    per_edge = {name: len(ids & set(admitted)) for name, ids in served.items()}
    assert per_edge[EDGES[0]] >= 1 and per_edge[EDGES[1]] >= ANON - ANON // 2 and sum(per_edge.values()) == ANON, ("both replicas served one shared budget", per_edge)
    assert len(reused_sockets) >= 1
    rows.append({"block": "anonymous route budget", "admitted": ANON, "admitted_per_edge": per_edge, "replica_switchover": switchover, "bypass_refusals": refusals, "path_encodings": encodings,
                 "client_address_oracle": matched[0], "anonymous_bucket_used": after[anon_row][1], "network_bucket_used": after[net_row][1]})
    evidence["client"] = client

    # Block 2: per-endpoint separation; each other operation still has its own anonymous budget.
    route = (200, {"routes": [evidence["route"]]})
    bodies, acaps = analysis_bodies(caps, route[1]["routes"][0])
    evidence["analysis_bodies"] = bodies
    separate = []
    for name, body in bodies.items():
        response = raw("POST", "/api/v1/routes/" + name, body)
        assert response[0] == 200 and hop(response) == "edge", (name, p15.summary(response), response[3][:300])
        separate.append({"operation": OPS[name], "status": 200})
    rows.append({"block": "per-endpoint budgets", "after_route_exhaustion": separate})

    # Block 3: scoped actor budget on the editor family; a new session for the same actor does not reset it,
    # another actor is independent, and the editor family refuses an anonymous caller without consuming budget.
    A, B = actors["A"], actors["B"]
    start = fresh_window(40)
    before = heavy_rows()
    for i in range(SCOPED):
        body = route_body(caps, i)
        response = A.request("POST", "/api/v1/editor-routes/directions", raw=body, mutation=True) if isinstance(body, bytes) else A.request("POST", "/api/v1/editor-routes/directions", body, mutation=True)
        assert response[0] == 200 and response[1].get("routes"), ("scoped admitted", i, p15.summary(response))
    over = A.request("POST", "/api/v1/editor-routes/directions", route_body(caps), mutation=True)
    assert over[0] == 429 and code(over) == "RATE_LIMITED", p15.summary(over)
    again = A.request("POST", "/api/v1/editor-routes/calculate", calculate_body(), mutation=True)
    assert again[0] == 429 and code(again) == "RATE_LIMITED", ("same actor through the other route path", p15.summary(again))
    phone_subject = A.subject
    other = B.request("POST", "/api/v1/editor-routes/directions", route_body(caps), mutation=True)
    assert other[0] == 200, ("other actor independent", p15.summary(other))
    anonymous_editor = raw("POST", "/api/v1/editor-routes/directions", route_body(caps), {"Origin": base.ORIGIN})
    assert anonymous_editor[0] in (401, 403) and anonymous_editor[0] != 200, p15.summary(anonymous_editor)
    same_window(start)
    after = heavy_rows()
    a_row = bucket_hash("scoped", "route", base.AUTHORITY + "\x00" + phone_subject)
    b_row = bucket_hash("scoped", "route", base.AUTHORITY + "\x00" + B.subject)
    assert after[a_row][1] == SCOPED and after[b_row][1] == 1, (after.get(a_row), after.get(b_row))
    rows.append({"block": "scoped actor budget", "admitted": SCOPED, "refused_same_actor": [p15.summary(over)["status"], p15.summary(again)["status"]],
                 "other_actor": 200, "anonymous_editor": {"status": anonymous_editor[0], "hop": hop(anonymous_editor), "code": code(anonymous_editor)},
                 "scoped_bucket_used": {"A": after[a_row][1], "B": after[b_row][1]}})

    # Block 4: alternating identities cannot exceed the per-client network budget for an operation.
    start = fresh_window(55)
    before = heavy_rows()
    statuses = {}
    for i in range(NETWORK):
        time.sleep(0.012)  # below the gateway's public 100/s per client, so every refusal is the edge's
        response = raw("POST", "/api/v1/routes/elevation", bodies["elevation"], {"X-Forwarded-For": f"192.0.2.{i % 250}"})
        statuses[response[0]] = statuses.get(response[0], 0) + 1
        assert response[0] in (200, 429), (i, p15.summary(response))
    fresh_actor = actors["publisher"].request("POST", "/api/v1/editor-routes/elevation", bodies["elevation"], mutation=True)
    same_window(start)
    after = heavy_rows()
    net = bucket_hash("network", "elevation", client)
    assert statuses.get(200, 0) == ANON and statuses.get(429, 0) == NETWORK - ANON, statuses
    assert after[net][1] == NETWORK, ("network elevation bucket", after[net])
    assert fresh_actor[0] == 429 and code(fresh_actor) == "RATE_LIMITED", ("a fresh actor from the exhausted client", p15.summary(fresh_actor))
    pub_row = bucket_hash("scoped", "elevation", base.AUTHORITY + "\x00" + actors["publisher"].subject)
    assert pub_row not in after, "the network refusal consumed the actor's scoped budget"
    rows.append({"block": "network budget across identities", "statuses": statuses, "network_bucket_used": after[net][1], "fresh_actor": fresh_actor[0]})

    # Block 5: declared oversize bodies are refused before any budget (413), invalid bodies by the engine.
    start = fresh_window(20)
    before = heavy_rows()
    big = b'{"locations":"' + b"x" * 4100 + b'"}'
    oversize = raw("POST", "/api/v1/routes/calculate", big)
    analysis_big = b'{"trace":"' + b"x" * (1 << 20) + b'"}'
    oversize_analysis = raw("POST", "/api/v1/routes/match", analysis_big)
    for label, response in (("calculate 4.1 KB", oversize), ("match 1 MiB+", oversize_analysis)):
        assert response[0] == 413, (label, p15.summary(response))
    same_window(start)
    assert changed(before, heavy_rows()) == {}, "an oversize refusal consumed a budget"
    invalid = raw("POST", "/api/v1/routes/optimise", {**bodies["optimise"], "stops": bodies["optimise"]["stops"][:1]})
    assert invalid[0] in (400, 422), p15.summary(invalid)
    rows.append({"block": "size and validity", "oversize": [{"case": "calculate 4.1 KB", "status": oversize[0], "hop": hop(oversize)},
                                                            {"case": "match 1 MiB+", "status": oversize_analysis[0], "hop": hop(oversize_analysis)}],
                 "budget_unchanged_by_413": True, "invalid_single_stop_optimise": {"status": invalid[0], "code": code(invalid)}})

    # Block 6: one scoped export budget across the three export entry points (mapadmission.Classify: area export,
    # resource export, export-job enqueue); encodings and a forged client never reach a fresh budget.
    A, B = actors["A"], actors["B"]
    mine = p15.base.create_area(A, "P14-T019 export", "P14T019-EXPORT")
    theirs = p15.base.create_area(B, "P14-T019 export other", "P14T019-EXPORT-B")
    entries = [("GET", f"/api/v1/areas/{mine['id']}/export"), ("GET", f"/api/v1/resources/{mine['id']}/export"), ("POST", f"/api/v1/resources/{mine['id']}/export-jobs")]
    start = fresh_window(30)
    before = heavy_rows()
    admitted_by = {path: 0 for _, path in entries}
    for i in range(SCOPED):
        method, path = entries[i % 3]
        response = A.request(method, path, raw=b"" if method == "POST" else None, mutation=method == "POST")
        assert response[0] in (200, 202) and len(response[3]) > 0, ("export admitted", i, path, p15.summary(response))
        admitted_by[path] += 1
    export_refusals = []
    for label, method, path, headers in [*((f"{m} {p.rsplit('/', 1)[-1]} via {p.split('/')[3]}", m, p, {}) for m, p in entries),
                                         ("forged client pseudonym", "GET", entries[0][1], {"X-Maps-Client": secrets.token_hex(32)}),
                                         ("spoofed forwarded-for", "GET", entries[1][1], {"X-Forwarded-For": "198.51.100.9"})]:
        response = A.request(method, path, raw=b"" if method == "POST" else None, headers=headers, mutation=method == "POST")
        retry = int(response[2].get("retry-after", "0") or 0)
        assert response[0] == 429 and code(response) == "RATE_LIMITED" and hop(response) == "edge" and 1 <= retry <= 60, (label, p15.summary(response))
        export_refusals.append({"variant": label, "status": 429, "retry_after": retry})
    export_encodings = []
    for path in [f"/api/v1/areas/{mine['id']}/%65xport", f"/api/v1/areas/{mine['id']}/export/", f"/api/v1/areas//{mine['id']}/export",
                 f"/api/v1/areas/{mine['id']}/export?format=geojson", f"/api/v1/resources/{mine['id'].upper()}/export"]:
        response = A.request("GET", path)
        assert response[0] in (400, 404, 405, 429) and response[0] != 200, (path, p15.summary(response))
        export_encodings.append({"path": path.replace(mine["id"], "{id}").replace(mine["id"].upper(), "{ID}"), "status": response[0], "hop": hop(response), "code": code(response)})
    independent = B.request("GET", f"/api/v1/areas/{theirs['id']}/export")
    assert independent[0] == 200, ("another actor's export budget is independent", p15.summary(independent))
    same_window(start)
    after = heavy_rows()
    a_export = bucket_hash("scoped", "export", base.AUTHORITY + "\x00" + A.subject)
    b_export = bucket_hash("scoped", "export", base.AUTHORITY + "\x00" + B.subject)
    assert after[a_export][1] == SCOPED and after[b_export][1] == 1, (after.get(a_export), after.get(b_export))
    rows.append({"block": "scoped export budget", "admitted": SCOPED, "admitted_per_entry": {k.replace(mine["id"], "{id}"): v for k, v in admitted_by.items()},
                 "bypass_refusals": export_refusals, "path_encodings": export_encodings, "other_actor": independent[0],
                 "scoped_bucket_used": {"A": after[a_export][1], "B": after[b_export][1]}})
    return rows


def concurrency(bodies):
    """Backpressure: the routing service holds one engine slot per analysis operation (internal/routing/analysis.go)."""
    start = fresh_window(30)
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        results = list(pool.map(lambda _: raw("POST", "/api/v1/routes/isochrones", {**bodies["isochrones"], "cutoffs": [60, 120, 180, 240]}), range(16)))
    same_window(start)
    statuses = {}
    for r in results:
        statuses[r[0]] = statuses.get(r[0], 0) + 1
        assert r[0] in (200, 429, 503), p15.summary(r)
        if r[0] == 200:
            contours = r[1]["data"]["contours"]
            assert isinstance(contours, list) and len(contours) == 4 and all(c["geometry"]["coordinates"] for c in contours), "empty success"
        else:
            assert hop(r) == "edge" and code(r) and r[1]["error"].get("request_id"), ("backpressure must be an attributed refusal", p15.summary(r))
    assert statuses.get(200, 0) >= 1 and sum(v for k, v in statuses.items() if k != 200) >= 1, ("concurrency boundary not reached", statuses)
    return {"parallel": 16, "statuses": statuses, "refusal_codes": sorted({code(r) for r in results if r[0] != 200})}


def metrics_text():
    """Read every edge replica's /metrics over the gateway-only mutual-TLS listener, and routing's /metrics."""
    private = base.RUNTIME / "local-identity/private"
    scratch = base.RUNTIME / "metrics-client"
    scratch.mkdir(mode=0o700, exist_ok=True)
    pem = scratch / "gateway-client.pem"
    subprocess.run(["openssl", "pkcs12", "-in", str(private / "gateway-client.p12"), "-nodes", "-passin", "pass:" + base.STATE["store_password"], "-out", str(pem)],
                   check=True, capture_output=True, timeout=30)
    pem.chmod(0o600)
    db = PROJECT + "-database-1"
    subprocess.run(["docker", "cp", str(pem), db + ":/tmp/gw.pem"], check=True, capture_output=True, timeout=30)
    subprocess.run(["docker", "cp", str(private / "ca.pem"), db + ":/tmp/ca.pem"], check=True, capture_output=True, timeout=30)
    texts = {}
    try:
        for name in EDGES:
            ip = subprocess.run(["docker", "inspect", "--format", "{{(index .NetworkSettings.Networks \"" + PROJECT + "_data\").IPAddress}}", name], capture_output=True, text=True, timeout=30).stdout.strip()
            script = f"printf 'GET /metrics HTTP/1.1\\r\\nHost: edge\\r\\nConnection: close\\r\\n\\r\\n' | openssl s_client -quiet -connect {ip}:8780 -servername edge -cert /tmp/gw.pem -CAfile /tmp/ca.pem -verify_hostname edge 2>/dev/null"
            texts[name] = subprocess.run(["docker", "exec", db, "sh", "-c", script], capture_output=True, text=True, timeout=30).stdout
        script = "exec 3<>/dev/tcp/routing/8782; printf 'GET /metrics HTTP/1.1\\r\\nHost: routing\\r\\nConnection: close\\r\\n\\r\\n' >&3; cat <&3"
        texts["routing"] = subprocess.run(["docker", "exec", db, "bash", "-c", script], capture_output=True, text=True, timeout=30).stdout
    finally:
        subprocess.run(["docker", "exec", db, "rm", "-f", "/tmp/gw.pem", "/tmp/ca.pem"], capture_output=True, timeout=30)
        pem.unlink(missing_ok=True)
    for name, text in texts.items():
        assert " 200 " in text.split("\r\n", 1)[0] and "# TYPE" in text, (name, "metrics unreadable", text[:200])
    return texts


def p09_t029(actors, caps, evidence, p14_rows):
    # A private route canary (saved route name) and tokens that must not be logged.
    saved = p15.saved_route(actors["A"], "ROUTECANARY-" + secrets.token_hex(6))
    inspection = actors["A"].request("GET", f"/api/v1/inspection/saved-routes/{saved['id']}/{saved['revision']}")
    assert inspection[0] == 200, p15.summary(inspection)
    tokens = {name: actor.relay_cookie() for name, actor in actors.items() if name in ("A", "B", "viewer", "publisher")}
    tokens.update({f"csrf-{n}": a.csrf for n, a in actors.items() if n in ("A", "B") and a.csrf})
    tokens["client_key_secret"] = base.STATE["client_key_secret"]
    tokens["client_pseudonym"] = evidence["client"]
    concurrency_result = concurrency(evidence["analysis_bodies"])
    time.sleep(2)
    canaries = CANARY_TEXT + TRACE_TEXT + [saved["canary"]] + list(tokens.values()) + ["CANARY-AUTH-"]
    names = subprocess.run(["docker", "ps", "-a", "--format", "{{.Names}}", "--filter", "label=com.docker.compose.project=" + PROJECT], capture_output=True, text=True, timeout=30).stdout.split()
    scanned = {}
    for name in sorted(names):
        logs = subprocess.run(["docker", "logs", name], capture_output=True, timeout=60)
        text = logs.stdout + logs.stderr
        found = [c[:12] + "…" for c in canaries if c and c.encode() in text]
        assert not found, (name, "sensitive value in an ordinary log", found)
        scanned[name.removeprefix(PROJECT + "-")] = {"bytes": len(text), "lines": text.count(b"\n")}
    metrics = metrics_text()
    labels = {}
    for name, text in metrics.items():
        found = [c[:12] + "…" for c in canaries if c and c in text]
        assert not found, (name, "sensitive value in a metric", found)
        keys = set()
        for line in text.splitlines():
            if line and not line.startswith("#") and "{" in line:
                keys |= set(re.findall(r'([a-z_]+)="', line.split("{", 1)[1].rsplit("}", 1)[0]))
        labels[name] = sorted(keys)
        assert re.search(r"\d", text), name
    # Route refusals and failures never echo coordinates or tokens.
    refusal = raw("POST", "/api/v1/routes/directions", route_body(caps))
    assert refusal[0] in (200, 429) and not any(c.encode() in refusal[3] for c in CANARY_TEXT if refusal[0] != 200), p15.summary(refusal)
    telemetry_doc = (ROOT / "docs/development/TELEMETRY.md").read_bytes()
    return {"route_quota_boundary": {"anonymous": ANON, "scoped": SCOPED, "network": NETWORK, "observed": [r for r in p14_rows if r["block"] in ("anonymous route budget", "scoped actor budget", "network budget across identities")]},
            "concurrency": concurrency_result, "saved_route_canary_kind": "saved route name", "inspection_status": inspection[0],
            "logs_scanned": scanned, "metric_label_keys": labels, "canary_classes": ["coordinates (6 forms)", "trace points (2)", "saved route name", "relay cookies (4)", "CSRF tokens", "gateway client key", "client pseudonym", "Authorization canary"],
            "traces": "no tracing exporter: gateway management.tracing.enabled=false and the Go services export none; trace_id in logs equals the request id",
            "redaction_policy": {"path": "docs/development/TELEMETRY.md", "sha256": hashlib.sha256(telemetry_doc).hexdigest()},
            "budget_policy": {"path": "config/contracts/controls.v1.json", "process_budgets_per_minute": CONTROLS}}


def main():
    started = time.time()
    actors = base.make_actors()
    caps = capabilities()
    evidence = {}
    p14 = p14_t019(actors, caps, evidence)
    report = {"scenario": "P14-T019", "production_ready": False, "blocks": p14, "elapsed_s": round(time.time() - started, 1), "passed": True}
    (OUT / "P14-T019-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    p09 = p09_t029(actors, caps, evidence, p14)
    report9 = {"scenario": "P09-T029", "production_ready": False, **p09, "elapsed_s": round(time.time() - started, 1), "passed": True}
    (OUT / "P09-T029-runtime.json").write_text(json.dumps(report9, indent=2) + "\n")
    print(json.dumps({"P14-T019": True, "P09-T029": True, "elapsed_s": report9["elapsed_s"]}))


if __name__ == "__main__":
    main()

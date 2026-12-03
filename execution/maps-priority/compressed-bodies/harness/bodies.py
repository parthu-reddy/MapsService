#!/usr/bin/env python3
"""P05-T028 and XC-T011 on the owned combined stack (Caddy -> Java ApiGateway -> Go edge -> PostGIS).

P05-T028: anonymous, viewer, editor A, editor B, MFA publisher, revoked user and machine client x public / A-private /
granted resources x plain and gzip bodies x decompressed L-1, L, L+1 (L = 4096) against the resource-grant mutation, with
edge identity/upload events and SQL state as the instrumentation.

XC-T011: every body route of the edge's own inventory (internal/identity/edge_composition_test.go bodyRoutes, plus the
session, route-analysis and editor-route routes) receives small gzip bodies that expand past the route limit, through Caddy
and the gateway as a signed-in actor; per-table SQL digests, edge identity/upload events and container memory are compared.
The direct service path is covered by the native PostGIS suites (see the batch record).
"""
import functools
import gzip
import json
import re
import secrets
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/compressed-bodies"
sys.path.insert(0, str(ROOT / "execution/maps-priority/next-java-combined-runtime/harness"))
SELECTED = sys.argv[1:] or ["P05-T028", "XC-T011"]
sys.argv = sys.argv[:1]
import runtime as base  # noqa: E402  (imported unchanged; its receipts pin it)

LIMIT = 4096
UUID = "11111111-1111-4111-8111-111111111111"
HASH = "a" * 64
CONSTANTS = {"areas.RequestBytes": 10_000_000, "metadata.RecordBytes": 65_536, "relations.ByteLimit": 1 << 20, "httpapi.ObjectBytes": 4096,
             "httpapi.EmptyBodyBytes": 0, "savedroutes.AnnotationBytes": 400_000, "httpapi.RoadObjectBytes": 65_536,
             "releases.MaxManifestBytes": 32_768, "catalogue.MaxBundleBytes": 32_768}
CHECKS = []


def expect(name, condition, observed=None):
    CHECKS.append({"check": name, "passed": bool(condition), "observed": observed})
    assert condition, (name, observed)


@functools.lru_cache(maxsize=64)
def gz(size, fill=b" "):
    """A gzip body of exactly `size` decompressed bytes."""
    return gzip.compress(fill * size, compresslevel=9, mtime=0)


def edge_events():
    """Request-driven edge events (identity, upload, domain); the outbox reconciler's own five-second events are background work."""
    return sum(e.get("operation") != "reconcile" for e in base.service_logs("edge"))


def settled_edge_events():
    """Edge events once they stop growing: the previous request's relay confirmation and renewals finish asynchronously."""
    last = edge_events()
    for _ in range(20):
        time.sleep(0.25)
        now = edge_events()
        if now == last:
            return now
        last = now
    return last


def table_digests():
    """One md5 per table of the Maps schemas (rows ordered by their text), so any persisted change is visible."""
    tables = base.sql("SELECT table_schema||'.'||table_name FROM information_schema.tables WHERE table_schema IN ('spatial','routing','platform') AND table_type='BASE TABLE' ORDER BY 1").split()
    query = " UNION ALL ".join(f"SELECT '{t}', md5(coalesce(string_agg(x::text, '|' ORDER BY x::text), '')) FROM {t} x" for t in tables)
    return dict(row.split("|") for row in base.sql(query).splitlines())


def container_memory(service):
    out = subprocess.run(["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", f"{base.PROJECT}-{service}-1"], capture_output=True, text=True, timeout=60).stdout
    value, unit = re.match(r"([0-9.]+)\s*([KMG]i?B)", out.strip()).groups()
    return float(value) * {"KiB": 1 << 10, "MiB": 1 << 20, "GiB": 1 << 30, "KB": 1000, "MB": 10**6, "GB": 10**9}[unit]


def p05_t028(actors):
    private = base.create_area(actors["A"], "P05-T028 private", "BODY-PRIVATE-" + secrets.token_hex(6))
    shared = base.create_area(actors["A"], "P05-T028 granted", "BODY-GRANTED-" + secrets.token_hex(6))
    base.grant(actors["A"], shared, actors["viewer"].subject, ["read"])
    public = base.create_metadata(actors["publisher"], base.create_area(actors["publisher"], "P05-T028 public subject", "BODY-PUBLIC-SUBJECT"), "BODY-PUBLIC")
    public = base.publish_metadata(actors["publisher"], public)
    resources = {"public": public["id"], "A-private": private["id"], "granted": shared["id"]}
    signed_in = ("A", "B", "viewer", "publisher")
    rows = []
    before, digests_before = base.counts(), table_digests()
    for actor_name, actor in actors.items():
        if actor_name == "expired":
            continue
        for resource_name, resource_id in resources.items():
            for encoding in ("none", "gzip"):
                for size in (LIMIT - 1, LIMIT, LIMIT + 1):
                    revision = int(base.sql(f"SELECT revision FROM spatial.resource_authorities WHERE id='{resource_id}'"))
                    # Alternate grant/revoke so every admitted owner request is a real state change.
                    action = "grant" if not base.sql(f"SELECT 1 FROM spatial.resource_grants WHERE resource_id='{resource_id}' AND subject='{actors['B'].subject}'") else "revoke"
                    document = {"action": action, "subject": actors["B"].subject, "revision": revision, "permissions": ["read"] if action == "grant" else []}
                    raw = json.dumps(document, separators=(",", ":")).encode()
                    assert len(raw) <= size
                    raw += b" " * (size - len(raw))
                    headers, wire = {}, raw
                    if encoding == "gzip":
                        wire = gzip.compress(raw, compresslevel=9, mtime=0)
                        headers["Content-Encoding"] = "gzip"
                        assert len(wire) < size // 4, "the wire body must be far smaller than the decompressed limit"
                    events_before = settled_edge_events()
                    state_before = base.counts() if size > LIMIT or actor_name == "machine" else None
                    response = actor.mutation("POST", f"/api/v1/resource-grants/area/{resource_id}", raw=wire, headers=headers)
                    summary = base.response_summary(response)
                    events = base.events_for(summary["request_id"])
                    summary.update(actor=actor_name, resource=resource_name, encoding=encoding, decompressed_bytes=size, wire_bytes=len(wire),
                                   answered_by="edge" if summary["request_id"] else "gateway",
                                   body_read=any(e.get("operation") == "upload" and e.get("stage") == "body" for e in events),
                                   identity_events=sum(e.get("operation") in ("resolve", "validate", "renew") for e in events),
                                   edge_events_delta=settled_edge_events() - events_before)
                    assert not 200 <= summary["status"] < 300 or actor_name == "A" and resource_name != "public", summary
                    if actor_name == "machine":
                        assert summary["answered_by"] == "gateway" and (summary["status"], summary["code"]) == (400, "MIXED_CREDENTIAL_REFUSED"), summary
                        assert summary["edge_events_delta"] == 0 and base.counts() == state_before, summary
                    elif size > LIMIT:
                        # Plain (declared length) and gzip (inflated) overflow are both refused by the gateway, before the edge.
                        assert (summary["status"], summary["code"]) == (413, "PAYLOAD_TOO_LARGE"), summary
                        assert summary["answered_by"] == "gateway" and not summary["body_read"] and summary["identity_events"] == 0, summary
                        assert summary["edge_events_delta"] == 0 and base.counts() == state_before, summary
                    else:
                        assert summary["status"] != 413 and summary["code"] != "PAYLOAD_TOO_LARGE", summary
                        if actor_name in signed_in:
                            assert summary["body_read"] and summary["identity_events"] >= 1, summary
                        else:
                            assert (summary["status"], summary["code"]) == (401, "SIGN_IN_REQUIRED") and not summary["body_read"], summary
                    if actor_name == "A" and resource_name != "public" and size <= LIMIT:
                        # An exact-limit body padded with trailing spaces is applied whole, plain or compressed: no truncation.
                        assert summary["status"] == 200, summary
                    rows.append(summary)
    after, digests_after = base.counts(), table_digests()
    assert len(rows) == 126, len(rows)
    applied = sum(200 <= row["status"] < 300 for row in rows)
    assert applied == 8 and after["permission_events"] - before["permission_events"] == applied, (applied, base.delta(before, after))
    assert sum(1 for k in digests_after if digests_after[k] != digests_before.get(k)) >= 1  # the applied grants changed rows
    gzip_rows = [r for r in rows if r["encoding"] == "gzip"]
    report = {"scenario": "P05-T028", "production_ready": False, "limit": LIMIT, "gateway_limit": LIMIT, "cases": rows, "persisted_delta": base.delta(before, after),
              "applied_changes": applied, "uncompressed_expected_met": True, "compressed_expected_met": True,
              "compressed_observed": sorted({(r["status"], r["code"]) for r in gzip_rows}),
              "max_wire_bytes_of_a_limit_plus_one_body": max(r["wire_bytes"] for r in gzip_rows if r["decompressed_bytes"] == LIMIT + 1),
              "checks": CHECKS, "passed": True}
    (OUT / "P05-T028-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def inventory():
    """Concrete (method, path, limit, family) for every body route: the edge's bodyRoutes table plus the routes mounted elsewhere."""
    source = (ROOT / "internal/identity/edge_composition_test.go").read_text()
    block = source[source.index("var bodyRoutes = []bodyRoute{"):source.index("// Private read-only representations")]
    routes = []
    for pattern, constant in re.findall(r'\{"([^"]+)", ([A-Za-z.]+)\}', block):
        limit = CONSTANTS[constant]
        if " " not in pattern:  # the area handlers mount by prefix
            continue
        method, path = pattern.split(" ", 1)
        path = path.replace("{kind}", "area").replace("{sha}", HASH).replace("{id}", UUID).replace("{note}", UUID).replace("{job}", UUID)
        routes.append((method, path, limit, "edge-table"))
    for method, path in [("POST", "/api/v1/areas"), ("PUT", f"/api/v1/areas/{UUID}"), ("POST", f"/api/v1/areas/{UUID}/archive"),
                         ("POST", f"/api/v1/areas/{UUID}/restore"), ("POST", f"/api/v1/areas/{UUID}/repair"), ("POST", "/api/v1/areas/repair"),
                         ("POST", "/api/v1/area-editor/import"), ("POST", "/api/v1/area-editor/validate"), ("POST", "/api/v1/area-editor/repair")]:
        routes.append((method, path, 10_000_000, "areas"))
    for operation in ("calculate", "directions"):
        routes += [("POST", f"/api/v1/routes/{operation}", 4096, "public-route"), ("POST", f"/api/v1/editor-routes/{operation}", 4096, "editor-route")]
    for operation in ("matrix", "match", "isochrones", "optimise", "elevation"):
        routes += [("POST", f"/api/v1/routes/{operation}", 1 << 20, "public-route"), ("POST", f"/api/v1/editor-routes/{operation}", 1 << 20, "editor-route")]
    for operation in ("otp", "login", "refresh", "activity", "logout", "logout-proof"):
        routes.append(("POST", f"/api/v1/maps-session/{operation}", 4096, "session"))
    # The edge's table must be complete: every pattern in it is a concrete route above.
    assert len(routes) >= 60, len(routes)
    return routes


def xc_t011(actors):
    routes = inventory()
    actor = actors["A"]
    anonymous = actors["anonymous"]
    before_digests, before_events = table_digests(), settled_edge_events()
    memory = {service: [container_memory(service)] for service in ("gateway", "edge")}
    rows = []
    for round_number in range(3):
        for method, path, limit, family in routes:
            client = anonymous if family == "public-route" else actor
            for label, size in (("limit+1", limit + 1), ("expands-20x", min(limit * 20 + 1, 100 << 20))):
                wire = gz(size)
                assert len(wire) < 130_000 and (limit == 0 or len(wire) < limit // 2 + 64 or limit < 4096), (path, len(wire), limit)
                headers = {"Content-Encoding": "gzip"}
                events_before = settled_edge_events()
                started = time.monotonic()
                if family == "session":
                    response = client.request(method, path, raw=wire, headers=headers, mutation=True)
                else:
                    response = client.mutation(method, path, raw=wire, headers=headers)
                summary = base.response_summary(response)
                summary.update(method=method, path=path, family=family, limit=limit, case=label, decompressed_bytes=size, wire_bytes=len(wire), round=round_number,
                               elapsed_ms=round((time.monotonic() - started) * 1000), edge_events_delta=settled_edge_events() - events_before,
                               answered_by="edge" if summary["request_id"] else "gateway")
                expect(f"{method} {path} {label}", (summary["status"], summary["code"]) == (413, "PAYLOAD_TOO_LARGE") and summary["answered_by"] == "gateway" and summary["edge_events_delta"] == 0,
                       {k: summary[k] for k in ("status", "code", "answered_by", "edge_events_delta")})
                rows.append(summary)
        if round_number == 0:
            for service in memory:
                memory[service].append(container_memory(service))
    for service in memory:
        memory[service].append(container_memory(service))
    after_digests, after_events = table_digests(), settled_edge_events()
    expect("no table changed", after_digests == before_digests, [k for k in after_digests if after_digests[k] != before_digests.get(k)])
    expect("the edge was never reached", after_events == before_events, after_events - before_events)
    bound = 96 << 20
    for service, (start, warm, final) in memory.items():
        expect(f"{service} memory after repeated expansions is bounded", final <= warm + bound, {"start": start, "warm": warm, "final": final, "bound_bytes": bound})
    # The same routes accept a body that decompresses to exactly the limit: nothing but the limit is refused.
    accepted = []
    for method, path, limit, family in routes:
        if limit == 0 or limit > (1 << 20) or family == "session":
            continue  # session commands are not replayed with junk: a logout body could end the actor's session
        client = anonymous if family == "public-route" else actor
        wire = gz(limit)
        headers = {"Content-Encoding": "gzip"}
        response = client.request(method, path, raw=wire, headers=headers, mutation=True) if family == "session" else client.mutation(method, path, raw=wire, headers=headers)
        summary = base.response_summary(response)
        expect(f"{method} {path} at limit is not refused as oversize", summary["code"] != "PAYLOAD_TOO_LARGE", {k: summary[k] for k in ("status", "code")})
        accepted.append({"method": method, "path": path, "limit": limit, "status": summary["status"], "code": summary["code"]})
    report = {"scenario": "XC-T011", "production_ready": False, "routes": len(routes), "observations": len(rows), "families": sorted({r["family"] for r in rows}),
              "memory_bytes": memory, "at_limit_observations": accepted, "cases": rows, "checks": CHECKS, "passed": True}
    (OUT / "XC-T011-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    results, actors = {}, None
    try:
        actors = base.make_actors()
        for scenario in SELECTED:
            print("START", scenario, flush=True)
            (OUT / f"{scenario}-started.txt").write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + "\n")
            CHECKS.clear()
            results[scenario] = {"P05-T028": p05_t028, "XC-T011": xc_t011}[scenario](actors)
            (OUT / f"{scenario}-finished.txt").write_text(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()) + "\n")
            print("PASS", scenario, flush=True)
    except BaseException as error:
        stamp = started.replace(":", "").replace("-", "")
        failure = {"scenario": next((n for n in SELECTED if n not in results), "setup"), "type": type(error).__name__, "detail": str(error)[:2000], "started_at": started, "partial_results": list(results)}
        (OUT / f"runtime-failure-{stamp}.json").write_text(json.dumps(failure, indent=2) + "\n")
        raise
    finally:
        for client in (actors or {}).values():
            if client.cookies and client.name not in ("revoked", "expired"):
                try:
                    client.logout()
                except Exception:
                    pass


if __name__ == "__main__":
    main()

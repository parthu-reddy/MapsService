#!/usr/bin/env python3
"""P15-T024: independent client hosting and machine credential lifecycle (owned combined stack).

Through Caddy -> ApiGateway -> maps-public/maps-assets/edge. Oracles, all asserted:
- Hosting: from a second origin with no cookies or credentials, style, TileJSON, an XYZ tile, a glyph range, both
  sprites and the PMTiles archive answer with their exact MIME type, exactly one "Access-Control-Allow-Origin: *",
  no credential grant, immutable caching, an ETag that gives 304, gzip only when accepted (and decoding to the
  identity bytes), 206 for an archive byte range (bytes equal the snapshot file), 416 for an unsatisfiable range and
  a route-scoped preflight. A signed-in cookie changes no byte. A MapLibre page served from its own origin renders
  the style with every map request answered 200 and no cookie or credential sent.
- Machine credentials (internal worker only; INPUT-DECISIONS P15-T024 "No, internal only"): the operator CLI
  `maps-machine-credential` rotates with a bounded overlap and revokes. The older credential works until the overlap
  ends, then answers exactly like an unknown credential; a revoked credential does so on the very next request. No
  machine credential, valid or not, reaches a private or resource route. The client's per-minute quota and the
  public per-client quota both refuse the excess and recover.
"""
import concurrent.futures
import gzip
import hashlib
import http.client
import json
import secrets
import shutil
import subprocess
import sys
import time
import urllib.parse
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/release-admin"
sys.path.insert(0, str(ROOT / "execution/maps-priority/next-java-combined-runtime/harness"))
sys.argv = sys.argv[:1]
import runtime as base  # noqa: E402  (imported unchanged; its receipts pin it)

SECOND_ORIGIN = "https://independent-client.test"
DB = base.PROJECT + "-database-1"
LOCAL = base.RUNTIME / "local-identity"
CHECKS = []
GO = Path("/Users/parthureddy/Documents/MapsService.nosync/.tools/go/go1.27.3-darwin-arm64/go/bin/go")  # the stack harness GOROOT
E2E = Path("/Users/parthureddy/Documents/MapsService.nosync/.tools/playwright-browsers")


def expect(name, condition, observed=None):
    CHECKS.append({"check": name, "passed": bool(condition), "observed": observed})
    assert condition, (name, observed)


def raw_request(method, path, headers=None, body=None):
    conn = http.client.HTTPSConnection("localhost", base.PORT, context=base.TLS, timeout=30)
    try:
        conn.request(method, path, body, headers or {})
        response = conn.getresponse()
        data = response.read(64 << 20)
        return response.status, {k.lower(): v for k, v in response.getheaders()}, data, response.headers.get_all("Access-Control-Allow-Origin") or []
    finally:
        conn.close()


def urls():
    reads = base.public_reads()
    style = json.loads(raw_request("GET", reads["style"])[2])
    asset_root = reads["style"].removesuffix("styles/streets.json")
    font = style["layers"] and next(l["layout"]["text-font"] for l in style["layers"] if "text-font" in l.get("layout", {}))
    # Percent-encoded as a browser sends it; the gateway and maps-assets match the decoded path.
    glyph = style["glyphs"].removeprefix(base.ORIGIN).replace("{fontstack}", urllib.parse.quote(",".join(font), safe=",")).replace("{range}", "0-255")
    sprite = style["sprite"].removeprefix(base.ORIGIN) if isinstance(style["sprite"], str) else style["sprite"][0]["url"].removeprefix(base.ORIGIN)
    archive = reads["tilejson"].removesuffix("basemap.json") + "basemap.pmtiles"
    return {"style": (reads["style"], "application/json"), "tilejson": (reads["tilejson"], "application/json"),
            "tile": (reads["tile"], "application/vnd.mapbox-vector-tile"), "glyph": (glyph, "application/x-protobuf"),
            "sprite_json": (sprite + ".json", "application/json"), "sprite_png": (sprite + ".png", "image/png"),
            "sprite_2x_png": (sprite + "@2x.png", "image/png"), "archive": (archive, "application/vnd.pmtiles")}, asset_root


def hosting(signed_in):
    paths, _ = urls()
    report = {}
    cookie = "; ".join(f"{k}={v}" for k, v in signed_in.cookies.items())
    for name, (path, mime) in paths.items():
        status, headers, body, allow = raw_request("GET", path, {"Origin": SECOND_ORIGIN})
        expect(f"hosting/{name}/200", status == 200, status)
        expect(f"hosting/{name}/mime", headers.get("content-type") == mime, headers.get("content-type"))
        expect(f"hosting/{name}/one-wildcard-origin", allow == ["*"], allow)
        expect(f"hosting/{name}/no-credential-grant", "access-control-allow-credentials" not in headers)
        expect(f"hosting/{name}/immutable", headers.get("cache-control") == "public, max-age=31536000, immutable, no-transform", headers.get("cache-control"))
        expect(f"hosting/{name}/no-cookie-set", "set-cookie" not in headers)
        etag = headers.get("etag")
        expect(f"hosting/{name}/etag", bool(etag), etag)
        s304, h304, b304, a304 = raw_request("GET", path, {"Origin": SECOND_ORIGIN, "If-None-Match": etag})
        expect(f"hosting/{name}/304", s304 == 304 and b304 == b"" and h304.get("etag") == etag and a304 == ["*"], (s304, len(b304), a304))
        # No app-internal state: a signed-in session cookie changes no byte and no header that matters.
        s2, h2, b2, a2 = raw_request("GET", path, {"Origin": SECOND_ORIGIN, "Cookie": cookie})
        expect(f"hosting/{name}/cookie-independent", (s2, hashlib.sha256(b2).hexdigest(), h2.get("etag"), a2) == (200, hashlib.sha256(body).hexdigest(), etag, ["*"]), s2)
        report[name] = {"path": path, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "etag": etag, "content_type": mime,
                        "content_encoding": headers.get("content-encoding"), "vary": headers.get("vary")}
    # Encoding: gzip only when accepted; it decodes to the identity bytes.
    tile = paths["tile"][0]
    plain = raw_request("GET", tile, {"Origin": SECOND_ORIGIN})
    zipped = raw_request("GET", tile, {"Origin": SECOND_ORIGIN, "Accept-Encoding": "gzip"})
    refused = raw_request("GET", tile, {"Origin": SECOND_ORIGIN, "Accept-Encoding": "gzip;q=0, identity"})
    expect("encoding/identity-without-accept", "content-encoding" not in plain[1] and plain[1].get("vary") == "Accept-Encoding", plain[1].get("content-encoding"))
    expect("encoding/gzip-when-accepted", zipped[1].get("content-encoding") == "gzip" and gzip.decompress(zipped[2]) == plain[2] and zipped[3] == ["*"], zipped[1].get("content-encoding"))
    expect("encoding/gzip-q0-refused", "content-encoding" not in refused[1] and refused[2] == plain[2])
    expect("encoding/etag-per-representation", zipped[1].get("etag") != plain[1].get("etag"), (zipped[1].get("etag"), plain[1].get("etag")))
    # Range: 206 bytes equal the snapshot file; unsatisfiable gives 416.
    archive = paths["archive"][0]
    local = (LOCAL / "public-maps/snapshot/basemap.pmtiles").read_bytes()
    s, h, b, a = raw_request("GET", archive, {"Origin": SECOND_ORIGIN, "Range": "bytes=0-126"})
    expect("range/206", s == 206 and b == local[:127] and h.get("content-range") == f"bytes 0-126/{len(local)}" and a == ["*"], (s, h.get("content-range")))
    expect("range/pmtiles-magic", b[:7] == b"PMTiles", b[:7].hex())
    # internal/publicmaps/hosting.go adopts one range only: multipart ranges answer 416.
    s, h, b, a = raw_request("GET", archive, {"Origin": SECOND_ORIGIN, "Range": f"bytes=100-199,{len(local) - 10}-"})
    expect("range/multipart-416", s == 416 and h.get("content-range") == f"bytes */{len(local)}" and a == ["*"], (s, h.get("content-range")))
    s, h, b, a = raw_request("GET", archive, {"Origin": SECOND_ORIGIN, "Range": "bytes=-64"})
    expect("range/suffix-206", s == 206 and b == local[-64:] and h.get("content-range") == f"bytes {len(local) - 64}-{len(local) - 1}/{len(local)}", (s, h.get("content-range")))
    s, h, b, a = raw_request("GET", archive, {"Origin": SECOND_ORIGIN, "Range": f"bytes={len(local) + 10}-"})
    expect("range/416", s == 416 and h.get("content-range") == f"bytes */{len(local)}", (s, h.get("content-range")))
    s, h, b, a = raw_request("GET", archive, {"Origin": SECOND_ORIGIN, "Range": "bytes=0-15", "If-Range": report["archive"]["etag"]})
    expect("range/if-range-match", s == 206 and b == local[:16], s)
    s, h, b, a = raw_request("GET", archive, {"Origin": SECOND_ORIGIN, "Range": "bytes=0-15", "If-Range": '"stale"'})
    expect("range/if-range-stale-full", s == 200 and b == local, s)
    # Preflight: route-scoped methods and the three allowed request headers only.
    # maps-public allows Range/If-None-Match/If-Range; maps-assets (styles, glyphs, sprites) only If-None-Match.
    for name, requested in (("archive", "range, if-none-match, if-range"), ("tile", "if-none-match"), ("style", "if-none-match"), ("glyph", "if-none-match")):
        s, h, b, a = raw_request("OPTIONS", paths[name][0], {"Origin": SECOND_ORIGIN, "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": requested})
        expect(f"preflight/{name}", s == 204 and a == ["*"] and h.get("access-control-allow-methods") == "GET,HEAD", (s, a, h.get("access-control-allow-methods")))
    s, h, b, a = raw_request("OPTIONS", paths["style"][0], {"Origin": SECOND_ORIGIN, "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "range"})
    expect("preflight/assets-range-refused", s == 403, s)
    s, h, b, a = raw_request("OPTIONS", archive, {"Origin": SECOND_ORIGIN, "Access-Control-Request-Method": "GET", "Access-Control-Request-Headers": "authorization"})
    expect("preflight/authorization-header-refused", s == 403, s)
    s, h, b, a = raw_request("OPTIONS", archive, {"Origin": SECOND_ORIGIN, "Access-Control-Request-Method": "POST"})
    expect("preflight/post-refused", s in (403, 405), s)
    # The private API stays first-party: a second origin gets no CORS grant there.
    s, h, b, a = raw_request("GET", "/api/v1/maps-session/session", {"Origin": SECOND_ORIGIN, "Cookie": cookie})
    expect("private/no-cors-grant-for-second-origin", a == [] and s in (401, 403), (s, a))
    return report


def render():
    paths, _ = urls()
    work = base.RUNTIME / "render"
    work.mkdir(mode=0o700, exist_ok=True)
    config = {"origin": base.ORIGIN, "style": base.ORIGIN + paths["style"][0], "e2e": str(ROOT / "tests/e2e"), "maplibre": str(ROOT / "apps/web/node_modules/maplibre-gl/dist")}
    (work / "config.json").write_text(json.dumps(config))
    out, shot = OUT / "logs/P15-T024-render.json", OUT / "logs/P15-T024-render.png"
    proc = subprocess.run(["node", str(Path(__file__).with_name("render.mjs")), str(work / "config.json"), str(out), str(shot)],
                          env={"PATH": "/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin", "PLAYWRIGHT_BROWSERS_PATH": str(E2E), "HOME": str(work)}, capture_output=True, text=True, timeout=120)
    result = json.loads(out.read_text())
    expect("render/completed", proc.returncode == 0 and "error" not in result, result.get("error") or proc.stderr[-500:])
    expect("render/second-origin", result["client"] != base.ORIGIN and result["client"].startswith("http://127.0.0.1:"), result["client"])
    expect("render/features", result["result"]["features"] > 0, result["result"])
    stack = [r for r in result["requests"] if r["url"].startswith(base.ORIGIN)]
    for part in ("/basemap.json", "/tiles/", "/glyphs/", "/sprites/poi", "/styles/streets.json"):
        expect(f"render/requested{part}", any(part in r["url"] and r.get("status") == 200 for r in stack), part)
    expect("render/every-stack-request-ok", all(r.get("status") in (200, 206) and r.get("allow_origin") == "*" for r in stack), [r for r in stack if r.get("status") not in (200, 206)])
    expect("render/no-credentials-sent", all(r.get("cookie") is None and r.get("authorization") is None for r in stack))
    expect("render/no-api-calls", not any("/api/" in r["url"] for r in stack))
    expect("render/no-unexpected-origins", result["unexpected"] == [] and result["page_errors"] == [], result["unexpected"] + result["page_errors"])
    expect("render/no-console-errors", [c for c in result["console"] if c["type"] == "error"] == [], result["console"])
    return {"client": result["client"], "browser": result["browser"], "result": result["result"], "stack_requests": len(stack), "receipt": str(out.relative_to(ROOT)), "screenshot": str(shot.relative_to(ROOT))}


# ---- machine credentials ------------------------------------------------------------------------------------------

def cli_binary():
    target = base.RUNTIME / "maps-machine-credential"
    env = {"PATH": "/usr/bin:/bin", "HOME": str(base.RUNTIME), "GOTOOLCHAIN": "local", "GOTELEMETRY": "off", "CGO_ENABLED": "0", "GOOS": "linux", "GOARCH": "arm64",
           "GOCACHE": str(GO.parents[4] / "go-cache"), "GOPATH": str(GO.parents[4] / "go-path"), "GOFLAGS": "-mod=readonly"}
    subprocess.run([str(GO), "build", "-trimpath", "-o", str(target), "./cmd/maps-machine-credential"], cwd=ROOT, env=env, check=True, capture_output=True, timeout=300)
    base.command(["cp", str(target), DB + ":/tmp/maps-machine-credential"])
    dsn = LOCAL / "private/operator-dsn"
    base.command(["cp", str(dsn), DB + ":/tmp/operator-dsn"])
    base.command(["exec", "-u", "0", DB, "sh", "-c", "chown root:root /tmp/maps-machine-credential /tmp/operator-dsn && chmod 0700 /tmp/maps-machine-credential && chmod 0600 /tmp/operator-dsn"])
    return hashlib.sha256(target.read_bytes()).hexdigest()


def cli(*args):
    result = subprocess.run(["docker", "exec", "-u", "0", DB, "/tmp/maps-machine-credential", *args, "--database-file", "/tmp/operator-dsn"], capture_output=True, text=True, timeout=60)
    events = [json.loads(line) for line in result.stderr.splitlines() if line.startswith("{")]
    return result.returncode, (json.loads(result.stdout) if result.returncode == 0 else None), events


def rotate(client, lifetime, overlap):
    out = "/tmp/token-" + secrets.token_hex(6)
    code, report, events = cli("rotate", "--client", client, "--lifetime", lifetime, "--overlap", overlap, "--token-out", out)
    expect(f"cli/rotate/{lifetime}/{overlap}", code == 0, events)
    token = base.command(["exec", "-u", "0", DB, "sh", "-c", f"cat {out} && rm -f {out}"]).strip()
    expect("cli/token-shape", len(token) == 64 and hashlib.sha256(token.encode()).hexdigest() == report["token_sha256"])
    expect("cli/no-token-in-logs", all(token not in json.dumps(e) for e in events) and token not in json.dumps(report))
    return token, report


def machine(token, job=None):
    s, b, h, raw = machine_raw(token, job)
    body = {k: v for k, v in (b.get("error") or {}).items() if k != "request_id"} if isinstance(b, dict) else {}
    return {"status": s, "body": body, "cache": h.get("cache-control"), "www": h.get("www-authenticate")}


def machine_raw(token, job=None):
    client = base.Client("machine-" + secrets.token_hex(2))
    client.authorization = "Bearer " + token
    return client.request("POST", f"/api/v1/machine/resource-jobs/{job or uuid.uuid4()}/execute", raw=b"")


def scoped(token, signed_in_resource):
    """A machine credential, valid or not, never reaches a private or resource route."""
    client = base.Client("scoped")
    client.authorization = "Bearer " + token
    out = []
    for method, path in (("GET", "/api/v1/areas"), ("GET", "/api/v1/resources/" + signed_in_resource), ("GET", "/api/v1/resource-jobs/" + str(uuid.uuid4())),
                         ("GET", "/api/v1/maps-session/session"), ("POST", "/api/v1/releases/active"), ("GET", "/api/v1/catalogue/candidates")):
        s, b, h, raw = client.request(method, path, raw=b"{}" if method == "POST" else None)
        out.append((method, path.split("/")[3], s, (b.get("error") or {}).get("code") if isinstance(b, dict) else None))
    return out


def credentials(owner):
    report = {"binary_sha256": cli_binary()}
    client_id = str(uuid.uuid4())
    base.sql(f"INSERT INTO spatial.machine_clients(id,requests_per_minute) VALUES('{client_id}',300);")
    area = base.create_area(owner, "p15t024-area", "p15t024-canary-" + secrets.token_hex(4))
    resource = area["id"]
    unknown = secrets.token_hex(32)
    baseline = machine(unknown)
    expect("machine/unknown-refused", baseline["status"] == 401, baseline)
    # Bounds are refused before any database change.
    rows = base.sql("SELECT count(*) FROM spatial.machine_credentials")
    for bad in (("1h", "16m"), ("25h", "5m"), ("30s", "0s"), ("10m", "10m")):
        code, _, events = cli("rotate", "--client", client_id, "--lifetime", bad[0], "--overlap", bad[1], "--token-out", "/tmp/never-" + secrets.token_hex(4))
        expect(f"cli/bounds-refused/{bad[0]}/{bad[1]}", code == 1 and any(e.get("error_kind") == "input_invalid" for e in events), events)
    code, _, events = cli("rotate", "--client", str(uuid.uuid4()), "--lifetime", "1h", "--overlap", "1m", "--token-out", "/tmp/never-" + secrets.token_hex(4))
    expect("cli/unknown-client-refused", code == 1, events)
    expect("cli/refusals-wrote-nothing", base.sql("SELECT count(*) FROM spatial.machine_credentials") == rows)
    first, r1 = rotate(client_id, "1h", "1m")
    accepted = machine(first)
    expect("machine/first-accepted", accepted["status"] == 404, accepted)  # credential accepted; the job does not exist
    second, r2 = rotate(client_id, "1h", "20s")
    expect("cli/rotated-out-count", r2["rotated_out"] == 1, r2)
    expires = base.sql(f"SELECT expires_at<=now()+interval '21 seconds' FROM spatial.machine_credentials WHERE token_sha256='{r1['token_sha256']}'")
    expect("sql/first-expiry-bounded-by-overlap", expires == "t", expires)
    expect("machine/overlap-old-accepted", machine(first)["status"] == 404)
    expect("machine/overlap-new-accepted", machine(second)["status"] == 404)
    ends = time.time() + 21.5
    for token, label in ((unknown, "unknown"), (first, "rotated-out-during-overlap"), (second, "new")):
        report.setdefault("scoped", {})[label] = scoped(token, resource)
    time.sleep(max(0, ends - time.time()))
    rotated_out = machine(first)
    expect("machine/rotated-out-equals-unknown", rotated_out == baseline, (rotated_out, baseline))
    expect("machine/new-after-overlap-accepted", machine(second)["status"] == 404)
    code, revoked, events = cli("revoke", "--token-sha256", r2["token_sha256"])
    expect("cli/revoke", code == 0 and revoked == {"token_sha256": r2["token_sha256"], "revoked": True}, events)
    expect("machine/revoked-next-request-equals-unknown", machine(second) == baseline)
    expect("sql/revoked-row", base.sql(f"SELECT revoked FROM spatial.machine_credentials WHERE token_sha256='{r2['token_sha256']}'") == "t")
    # Revoke is idempotent for a known credential; an unknown digest is refused without any change.
    snapshot = base.sql("SELECT string_agg(token_sha256||':'||revoked||':'||expires_at,',' ORDER BY token_sha256) FROM spatial.machine_credentials")
    code, again, events = cli("revoke", "--token-sha256", r2["token_sha256"])
    expect("cli/revoke-again-idempotent", code == 0 and again == revoked and base.sql("SELECT string_agg(token_sha256||':'||revoked||':'||expires_at,',' ORDER BY token_sha256) FROM spatial.machine_credentials") == snapshot, events)
    code, _, events = cli("revoke", "--token-sha256", hashlib.sha256(unknown.encode()).hexdigest())
    expect("cli/revoke-unknown-refused", code == 1 and any(e.get("error_kind") == "credential_not_found" for e in events), events)
    code, _, events = cli("revoke", "--token-sha256", "not-a-digest")
    expect("cli/revoke-malformed-refused", code == 1 and base.sql("SELECT string_agg(token_sha256||':'||revoked||':'||expires_at,',' ORDER BY token_sha256) FROM spatial.machine_credentials") == snapshot, events)
    for token, label in ((first, "rotated-out"), (second, "revoked")):
        report["scoped"][label] = scoped(token, resource)
    third, r3 = rotate(client_id, "1h", "0s")
    expect("machine/rotation-after-revocation-accepted", machine(third)["status"] == 404)
    report["scoped"]["current"] = scoped(third, resource)
    shapes = {label: [(m, route, s, c) for m, route, s, c in rows] for label, rows in report["scoped"].items()}
    expect("scoped/no-machine-credential-reaches-private-or-resource", all(s in (400, 401) for rows in shapes.values() for _, _, s, _ in rows), shapes)
    expect("scoped/valid-equals-unknown-on-every-private-route", all(shapes[label] == shapes["unknown"] for label in shapes), shapes)
    # Per-client quota: the excess is refused, other credentials stay refused, and the window recovers.
    base.sql(f"UPDATE spatial.machine_clients SET requests_per_minute=3,used=0,window_start=now() WHERE id='{client_id}';")
    answers = [machine(third)["status"] for _ in range(4)]
    expect("quota/machine-excess-refused", answers == [404, 404, 404, 429], answers)
    limited = machine(third)
    expect("quota/machine-code", limited["status"] == 429 and limited["body"].get("code") == "RATE_LIMITED", limited)
    expect("quota/revoked-still-unknown-while-limited", machine(second) == baseline and machine(first) == baseline)
    base.sql(f"UPDATE spatial.machine_clients SET window_start=now()-interval '61 seconds' WHERE id='{client_id}';")
    expect("quota/machine-window-recovers", machine(third)["status"] == 404)
    report.update(client_id=client_id, rotations=[{k: v for k, v in r.items()} for r in (r1, r2, r3)], baseline=baseline)
    return report


def public_quota():
    """The gateway's public per-client budget refuses the excess, answers it shareably and recovers."""
    paths, _ = urls()
    tile = paths["tile"][0]
    time.sleep(1.2)

    def one(_):
        return raw_request("GET", tile, {"Origin": SECOND_ORIGIN})
    with concurrent.futures.ThreadPoolExecutor(48) as pool:
        started = time.monotonic()
        results = list(pool.map(one, range(240)))
        elapsed = time.monotonic() - started
    statuses = [r[0] for r in results]
    limited = [r for r in results if r[0] == 429]
    expect("quota/public-excess-refused", limited, {"elapsed_seconds": round(elapsed, 3), "counts": {s: statuses.count(s) for s in set(statuses)}})
    body = json.loads(limited[0][2])
    # The gateway's refusal envelope is {"code": ...} (MapsGatewayFilter.fail), not the edge's {"error": {...}}.
    expect("quota/public-code", body == {"code": "ADMISSION_EXCEEDED"} and limited[0][1].get("retry-after", "").isdigit(), (body, limited[0][1].get("retry-after")))
    expect("quota/public-refusal-shareable", limited[0][3] == ["*"], limited[0][3])
    expect("quota/public-only-200-or-429", set(statuses) <= {200, 429}, sorted(set(statuses)))
    time.sleep(int(limited[0][1]["retry-after"]) + 0.2)
    expect("quota/public-recovers", raw_request("GET", tile, {"Origin": SECOND_ORIGIN})[0] == 200)
    return {"requests": len(results), "elapsed_seconds": round(elapsed, 3), "counts": {str(s): statuses.count(s) for s in sorted(set(statuses))}}


def main():
    started = time.time()
    report = {"scenario": "P15-T024", "origin": base.ORIGIN, "second_origin": SECOND_ORIGIN, "runtime": json.loads((OUT / "runtime.json").read_text())}
    try:
        owner = base.Client("owner").login("editor")
        report["hosting"] = hosting(owner)
        report["render"] = render()
        report["credentials"] = credentials(owner)
        report["public_quota"] = public_quota()
        report.update(passed=True)
    except BaseException as error:
        report.update(passed=False, failure=repr(error)[:4000])
        (OUT / "logs").mkdir(exist_ok=True)
        failure = OUT / f"logs/P15-T024-failure-{time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())}.json"
        failure.write_text(json.dumps({**report, "checks": CHECKS}, indent=2) + "\n")
        raise
    finally:
        report["elapsed_seconds"] = round(time.time() - started, 1)
    report["checks"] = CHECKS
    (OUT / "P15-T024-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"scenario": "P15-T024", "checks": len(CHECKS), "passed": True}))


if __name__ == "__main__":
    main()

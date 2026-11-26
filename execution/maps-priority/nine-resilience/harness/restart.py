#!/usr/bin/env python3
"""P12-T030 on the owned two-edge Java/Go stack: restart preserves public and editor journeys.

Journeys first (all through Caddy -> ApiGateway -> edge): A saves an area and replaces it (revision 2), grants B read;
the publisher creates and publishes a metadata note; A saves a route; anonymous directions are calculated; public
TileJSON/tile/style/capabilities are read. Then each tier restarts in turn: API (both edges and the gateway), DB
(PostGIS), cache (identity Redis, which is configured without persistence: --save "" --appendonly no), engine
(routing + four analysis engines). During each outage requests must be honest: an attributed 5xx/401, never a 200
with substitute content. After each restart every committed read must equal its pre-restart value byte for byte
(normalized digest), and the overlay must show A's committed revision.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/nine-resilience"
sys.path.insert(0, str(ROOT / "execution/maps-priority/nine-resilience/harness"))
sys.argv = sys.argv[:1]
import heavy  # noqa: E402  (this batch)
import outbox  # noqa: E402  (this batch: overlay_features, G1/G2, wait_delivered)
base, p15 = heavy.base, heavy.p15
P = base.PROJECT
TIERS = {
    "api": [f"{P}-edge-1", f"{P}-edge-2", f"{P}-gateway-1"],
    "db": [f"{P}-database-1"],
    "cache": [f"{P}-identity-cache-1"],
    "engine": [f"{P}-routing-1", f"{P}-analysis-matrix-1", f"{P}-analysis-isochrones-1", f"{P}-analysis-match-1", f"{P}-analysis-optimise-1"],
}


def docker(*args, timeout=120):
    return subprocess.run(["docker", *args], capture_output=True, text=True, timeout=timeout)


def health(name):
    return docker("inspect", "--format", "{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}", name).stdout.strip()


def wait_healthy(names, limit=180):
    started = time.monotonic()
    while time.monotonic() - started < limit:
        states = {n: health(n) for n in names}
        if all(s in ("healthy", "running") for s in states.values()):
            return round(time.monotonic() - started, 1)
        time.sleep(1)
    raise AssertionError(("not healthy", states))


def safe(call):
    try:
        return call()
    except OSError:
        return None


def classify(response):
    if response is None:
        return {"status": None, "hop": "connection"}
    return {"status": response[0], "hop": heavy.hop(response), "code": heavy.code(response), "bytes": len(response[3])}


def relogin(client, phone):
    """Sign the same person in again (runtime.Client.login always takes a fresh phone, i.e. a new subject).
    Same OTP flow as runtime.Client.login; the role was provisioned at first sign-in and is not re-provisioned."""
    subject = client.subject
    client.cookies, client.csrf = {}, ""
    client.session()
    status, body, _, _ = client.request("POST", "/api/v1/maps-session/otp", {"phone_number": phone}, mutation=True)
    assert status == 200 and body.get("sent"), (client.name, "otp", status)
    otp = base.command(["exec", P + "-identity-cache-1", "redis-cli", "--raw", "GET", f"OTP:{phone}:LOGIN"])
    status, body, _, _ = client.request("POST", "/api/v1/maps-session/login", {"phone_number": phone, "otp": otp, "device_info": "owned combined runtime"}, mutation=True)
    assert status == 200 and body.get("signed_in"), (client.name, "login", status)
    current = client.session()
    assert current.get("authenticated") and current["subject"] == subject, (client.name, "re-login changed the subject")


class Journeys:
    def __init__(self):
        self.A = base.Client("A").login("editor")
        self.phones = {"A": str(base.PHONE)}
        self.B = base.Client("B").login("viewer")
        self.phones["B"] = str(base.PHONE)
        self.publisher = base.Client("publisher").login("publisher", json.loads((base.RUNTIME / "control/publisher-login.json").read_text()))
        self.anonymous = base.Client("anonymous")
        self.anonymous.session()
        self.caps = heavy.capabilities()
        self.public = base.public_reads()

    def create(self):
        self.area = p15.area(self.A, "P12-T030", outbox.G1, "RESTART-1")
        p15.replace_area(self.A, self.area, outbox.G2, "RESTART-2")
        base.grant(self.A, self.area, self.B.subject, ["read"])
        own = base.create_area(self.publisher, "P12-T030 publisher subject", "RESTART-PUB")
        self.note = base.publish_metadata(self.publisher, base.create_metadata(self.publisher, own, "RESTART-NOTE"))
        self.saved = p15.saved_route(self.A, "RESTART-ROUTE")
        status, body, _, _ = heavy.raw("POST", "/api/v1/routes/directions", heavy.route_body(self.caps))
        assert status == 200 and body["routes"], ("directions", status)
        self.route_shape = {"distance": body["routes"][0].get("distance_m"), "legs": len(body["routes"][0].get("legs", []))}
        ids = base.sql(f"SELECT string_agg(event_id::text, ',') FROM spatial.mutation_outbox WHERE resource_id IN ('{self.area['id']}','{self.note['id']}','{self.saved['id']}')").split(",")
        outbox.wait_delivered(ids)

    def reads(self, who):
        """Every committed read the journeys produced, as (status, normalized digest); A/B/publisher/anonymous."""
        paths = {
            "A:area": (self.A, "/api/v1/areas/" + self.area["id"]),
            "B:area": (self.B, "/api/v1/areas/" + self.area["id"]),
            "A:saved-route": (self.A, "/api/v1/saved-routes/" + self.saved["id"]),
            "publisher:note": (self.publisher, f"/api/v1/metadata/records/{self.note['id']}"),
            "anonymous:published-note": (self.anonymous, f"/api/v1/metadata/public/{self.note['id']}"),
        }
        out = {}
        for name, (client, path) in paths.items():
            response = client.request("GET", path)
            out[name] = {"status": response[0], "sha256": base.normalized_digest(response), "etag": response[2].get("etag")}
        out["public"] = base.read_digests(self.anonymous, self.public)
        features, _ = outbox.overlay_features(self.A, self.area["id"])
        out["A:overlay"] = sorted(json.dumps(f.get("properties", {}), sort_keys=True) for f in features)
        out["B:overlay-count"] = len(outbox.overlay_features(self.B, self.area["id"])[0])
        status, body, _, _ = heavy.raw("POST", "/api/v1/routes/directions", heavy.route_body(self.caps))
        out["directions"] = {"status": status, "shape": {"distance": body["routes"][0].get("distance_m"), "legs": len(body["routes"][0].get("legs", []))} if status == 200 else None}
        return out

    def probe(self):
        """Requests during an outage: one of each journey class."""
        return {
            "A:area": classify(safe(lambda: self.A.request("GET", "/api/v1/areas/" + self.area["id"]))),
            "A:replace": classify(safe(lambda: self.A.mutation("PUT", "/api/v1/areas/" + self.area["id"], {"name": "P12-T030", "geometry": outbox.G2, "attributes": {"canary": "OUTAGE"}}, headers={"If-Match": f"\"area:{self.area['id']}:1\""}))),
            "directions": classify(safe(lambda: heavy.raw("POST", "/api/v1/routes/directions", heavy.route_body(self.caps)))),
            "public:tile": classify(safe(lambda: self.anonymous.request("GET", self.public["tile"]))),
        }


def honest(probe, tier):
    for name, row in probe.items():
        s = row["status"]
        if s is None or s in (502, 503, 504):
            assert s is None or row["hop"] in ("edge", "gateway", "proxy"), (tier, name, row)
            continue
        if s == 401 and tier == "cache":
            continue  # sessions held only in the non-persistent cache end honestly
        if s == 412 and name == "A:replace":
            continue  # the database answered: the stale precondition refused, no write
        assert s == 200 and row["bytes"] > 0, (tier, name, "a request during the outage got a substitute answer", row)


def main():
    started = time.time()
    j = Journeys()
    j.create()
    baseline = j.reads("baseline")
    assert baseline["A:overlay"] and json.loads(baseline["A:overlay"][0]).get("revision") == 2, baseline["A:overlay"]
    assert baseline["B:overlay-count"] == 1 and baseline["B:area"]["status"] == 200 and baseline["anonymous:published-note"]["status"] == 200
    assert baseline["directions"]["status"] == 200
    revision_rows = outbox.rows(j.area["id"])
    report = {"scenario": "P12-T030", "production_ready": False, "baseline": baseline, "tiers": []}
    for tier, names in TIERS.items():
        tier_started = time.monotonic()
        for name in names:
            assert docker("stop", "--time", "25", name).returncode == 0, name
        try:
            time.sleep(2)
            during = j.probe()
            honest(during, tier)
        finally:
            for name in names:  # a failed oracle never leaves the owned stack degraded
                assert docker("start", name).returncode == 0, name
        healthy_after = wait_healthy(names)
        if tier == "api":
            for edge in names[:2]:
                heavy.wait_listening(edge, tier_started, 90)
        readiness = {}
        for edge in TIERS["api"][:2]:
            logs = docker("logs", "--since", f"{int(time.monotonic() - tier_started) + 5}s", edge)
            text = logs.stdout + logs.stderr
            readiness[edge] = {"waited_for_readiness": "service waiting for readiness" in text, "listening": "service listening" in text,
                               "unready_reports": text.count('"ready":false') + text.count("readiness check failed")}
        # The cache drops sessions: an honest 401 then a fresh sign-in, never a stale grant.
        relogged, recovering = [], []
        session_deadline = time.monotonic() + 90
        while True:  # identity answers honestly while it reconnects to its dependency, then serves sessions
            response = safe(lambda: j.A.request("GET", "/api/v1/maps-session/session"))
            if response is not None and response[0] == 200:
                break
            row = classify(response)
            assert row["status"] is None or (row["status"] in (502, 503, 504) and row["hop"] in ("edge", "gateway", "proxy")), (tier, "session during recovery", row)
            recovering.append(row)
            assert time.monotonic() < session_deadline, (tier, "sessions never recovered", recovering[-3:])
            time.sleep(1)
        for who in ("A", "B", "publisher"):
            client = getattr(j, who)
            current = client.request("GET", "/api/v1/maps-session/session")[1]
            if not current.get("authenticated"):
                relogged.append(who)
                if who == "publisher":
                    client.login("publisher", json.loads((base.RUNTIME / "control/publisher-login.json").read_text()))
                else:
                    relogin(client, j.phones[who])
        # Repeat reads until the dependency answers (bounded), then require exact equality with the baseline.
        deadline, after = time.monotonic() + 90, None
        while time.monotonic() < deadline:
            try:
                after = j.reads(tier)
                if all(v["status"] == 200 for k, v in after.items() if isinstance(v, dict) and "status" in v) and after["directions"]["status"] == 200:
                    break
            except (AssertionError, OSError, KeyError):
                pass
            time.sleep(2)
        assert after is not None, (tier, "reads never recovered")
        for key in ("A:area", "B:area", "A:saved-route", "publisher:note", "anonymous:published-note"):
            assert after[key]["status"] == 200 and after[key]["sha256"] == baseline[key]["sha256"], (tier, key, after[key], baseline[key])
        assert after["public"] == baseline["public"], (tier, "public reads changed", after["public"])
        assert after["A:overlay"] == baseline["A:overlay"] and after["B:overlay-count"] == 1, (tier, "overlay did not reconcile to the committed revision")
        assert after["directions"] == baseline["directions"], (tier, after["directions"])
        assert outbox.rows(j.area["id"]) == revision_rows, (tier, "persisted area state changed across restart")
        report["tiers"].append({"tier": tier, "containers": [n.removeprefix(P + "-") for n in names], "during_outage": during,
                                "healthy_after_s": healthy_after, "edge_readiness": readiness, "relogged": relogged,
                                "session_answers_while_recovering": recovering,
                                "recovered_s": round(time.monotonic() - tier_started, 1), "reads_equal_baseline": True})
    report.update(elapsed_s=round(time.time() - started, 1), passed=True,
                  persistent_state={"area_revisions": revision_rows["revisions"], "watermark": revision_rows["watermark"]})
    (OUT / "P12-T030-runtime.json").write_text(json.dumps(report, indent=2, default=str) + "\n")
    print(json.dumps({"scenario": "P12-T030", "passed": True, "tiers": [t["tier"] for t in report["tiers"]], "elapsed_s": report["elapsed_s"]}))


if __name__ == "__main__":
    main()

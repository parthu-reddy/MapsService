#!/usr/bin/env python3
"""Original security/representation procedures on the owned combined Java/Go stack."""
import gzip
import hashlib
import http.client
import json
import math
import os
import re
import secrets
import ssl
import subprocess
import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "execution/maps-priority/next-java-combined-runtime"
RUNTIME = ROOT / ".tools/next-java-combined-runtime"
STATE = json.loads((RUNTIME / "local-identity/state.json").read_text())
PROJECT = "maps-review-javacombined"
PORT = STATE["port"]
ORIGIN = f"https://localhost:{PORT}"
CA = RUNTIME / "caddy-root.pem"
TLS = ssl.create_default_context(cafile=str(CA))
AUTHORITY = "https://identity.local/maps"
LIMIT = 4096
PHONE = 9100000000 + secrets.randbelow(80_000_000)  # fresh numbers per run: Java rate-limits OTP per phone
LAST_REQUEST = 0.0
ROTATION_USED = False
POLYGON = {"type": "Polygon", "coordinates": [[[77.6, 12.974], [77.606, 12.974], [77.606, 12.98], [77.6, 12.98], [77.6, 12.974]]]}
TABLES = ["area_records", "area_revisions", "permission_events", "mutation_outbox", "mutation_receipts", "resource_authorities", "resource_grants"]
# Scenarios sharing make_actors() run back to back: a relay idles out after 5 minutes
# (identity java_relay.go), and the rotation scenarios take about that long.
SELECTED = sys.argv[1:] or ["P05-T022", "P05-T028", "P10-T023", "XC-T013", "P15-T003", "XC-T010"]


def command(args, *, input=None, timeout=60):
    result = subprocess.run(["docker", *args], input=input, capture_output=True, text=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError("owned fixture command refused")
    return result.stdout.strip()


def sql(query):
    return command(["exec", "-i", PROJECT + "-database-1", "psql", "-X", "-At", "-v", "ON_ERROR_STOP=1", "-U", "maps_bootstrap", "-d", "maps"], input=query)


def counts():
    raw = sql("SELECT " + ",".join(f"(SELECT count(*) FROM spatial.{table})" for table in TABLES))
    values = [int(v) for v in raw.split("|")]
    return dict(zip(TABLES, values))


def delta(before, after):
    return {key: after[key] - before[key] for key in TABLES}


def service_logs(service):
    result = subprocess.run(["docker", "logs", PROJECT + "-" + service + "-1"], capture_output=True, text=True, timeout=30)
    rows = []
    for line in (result.stdout + result.stderr).splitlines():
        try:
            value = json.loads(line)
        except ValueError:
            match = re.search(r"maps_credential operation=verify stage=([a-z_]+) cause=rejected correlation=([0-9a-f]{32}|none)", line)
            if match:
                rows.append({"event": "maps_credential", "stage": match.group(1), "correlation": match.group(2)})
        else:
            if value.get("event") == "maps_identity":
                rows.append({key: value.get(key) for key in ("event", "operation", "stage", "cause", "request_id", "elapsed_ms")})
    return rows


def response_summary(response):
    status, body, headers, raw = response
    code = body.get("code") if isinstance(body, dict) else None
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        code = body["error"].get("code", code)
    return {"status": status, "code": code, "request_id": headers.get("x-request-id"), "bytes": len(raw), "cache_control": headers.get("cache-control")}


class Client:
    def __init__(self, name):
        self.name = name
        self.cookies = {}
        self.csrf = ""
        self.subject = None
        self.authorization = None

    def request(self, method, path, value=None, *, raw=None, headers=None, mutation=False):
        global LAST_REQUEST
        wait = LAST_REQUEST + 0.045 - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        LAST_REQUEST = max(time.monotonic(), LAST_REQUEST + 0.045)
        h = {"Origin": ORIGIN, "X-CSRF-Token": self.csrf} if mutation else {}
        # Caller headers win, so a hostile-Origin case really sends the hostile Origin.
        h.update(headers or {})
        if self.cookies:
            h["Cookie"] = "; ".join(f"{key}={value}" for key, value in self.cookies.items())
        if self.authorization:
            h["Authorization"] = self.authorization
        data = raw
        if value is not None:
            data = json.dumps(value, separators=(",", ":")).encode()
            h["Content-Type"] = "application/json"
        if raw is not None:
            h.setdefault("Content-Type", "application/json")
        conn = http.client.HTTPSConnection("localhost", PORT, context=TLS, timeout=30)
        try:
            conn.request(method, path, data, h)
            response = conn.getresponse()
            body = response.read(2 << 20)
            response_headers = {key.lower(): value for key, value in response.getheaders()}
            for key, value in response.getheaders():
                if key.lower() == "set-cookie":
                    name, cookie = value.split(";", 1)[0].split("=", 1)
                    if cookie:
                        self.cookies[name] = cookie
                    else:
                        self.cookies.pop(name, None)
            try:
                decoded = json.loads(body)
            except ValueError:
                decoded = {}
            return response.status, decoded, response_headers, body
        finally:
            conn.close()

    def session(self):
        status, body, _, _ = self.request("GET", "/api/v1/maps-session/session")
        assert status == 200
        self.csrf = body.get("csrf", "")
        return body

    def login(self, role="viewer", credentials=None):
        global PHONE
        PHONE += 1
        phone = credentials["phone"] if credentials else str(PHONE)
        self.session()
        replace = None
        for _attempt in range(2):
            status, body, _, _ = self.request("POST", "/api/v1/maps-session/otp", {"phone_number": phone}, mutation=True)
            assert status == 200 and body.get("sent"), (self.name, "otp", status)
            otp = command(["exec", PROJECT + "-identity-cache-1", "redis-cli", "--raw", "GET", f"OTP:{phone}:LOGIN"])
            assert re.fullmatch(r"[0-9]{6}", otp)
            login = {"phone_number": phone, "otp": otp, "device_info": "owned combined runtime"}
            if credentials:
                login["publisher_password"] = credentials["password"]
            if replace:
                login["replace_session_id"] = replace
            status, body, _, _ = self.request("POST", "/api/v1/maps-session/login", login, mutation=True)
            otp = ""
            # The fixed publisher account keeps sessions across runs; use the product's own replacement flow.
            if status == 409 and body.get("code") == "SESSION_LIMIT" and credentials and not replace:
                replace = body["sessions"][0]["id"]
                continue
            break
        assert status == 200 and body.get("signed_in"), (self.name, "login", status)
        current = self.session()
        assert current.get("authenticated") and re.fullmatch(r"[0-9a-f-]{36}", current.get("subject", ""))
        self.subject = current["subject"]
        self.signed_in_at = time.monotonic()
        if credentials:
            assert self.subject == credentials["subject"]
        provision(self.subject, role)
        return self

    def relay_cookie(self):
        matches = [value for key, value in self.cookies.items() if key.startswith("__Host-maps-") and not key.startswith("__Host-maps-login-")]
        assert len(matches) == 1 and re.fullmatch(r"[A-Za-z0-9_-]{20,128}", matches[0])
        return matches[0]

    def logout(self):
        if self.session().get("authenticated"):
            status, _, _, _ = self.request("POST", "/api/v1/maps-session/logout", raw=b"", mutation=True)
            assert status == 200

    def mutation(self, method, path, value=None, *, raw=None, headers=None):
        extra = {"Idempotency-Key": secrets.token_hex(16)}
        extra.update(headers or {})
        return self.request(method, path, value, raw=raw, headers=extra, mutation=True)


def provision(subject, role):
    assert re.fullmatch(r"[0-9a-f-]{36}", subject)
    for schema in ("spatial", "routing"):
        sql(f"INSERT INTO {schema}.actor_authorities(issuer,subject,role,approved) VALUES('{AUTHORITY}','{subject}','{role}',true) ON CONFLICT (issuer,subject) DO UPDATE SET role='{role}',approved=true,active=true,epoch={schema}.actor_authorities.epoch+1;")


def create_area(actor, label, canary):
    status, body, headers, _ = actor.mutation("POST", "/api/v1/areas", {"name": label, "geometry": POLYGON, "attributes": {"canary": canary}})
    assert status == 200, (label, status, body)
    return {"id": body["id"], "revision": body["revision"], "etag": headers["etag"], "name": label, "canary": canary}


def grant(actor, resource, subject, permissions, revision=None, kind="area"):
    revision = revision or int(sql(f"SELECT revision FROM spatial.resource_authorities WHERE id='{resource['id']}'"))
    status, body, _, _ = actor.mutation("POST", f"/api/v1/resource-grants/{kind}/{resource['id']}", {"action": "grant", "subject": subject, "revision": revision, "permissions": permissions})
    assert status == 200, (status, body)
    return body


def create_metadata(actor, area, canary):
    value = {"schema_version": 1, "subject_kind": "custom_area", "subject_id": area["id"], "subject_revision": "1", "attributes": {"title": canary}}
    status, body, headers, _ = actor.mutation("POST", "/api/v1/metadata/records", value)
    assert status == 200, (status, body)
    return {"id": body["resource_id"], "revision": body["revision"], "etag": headers["etag"], "area": area, "canary": canary, "value": value}


def publish_metadata(actor, record):
    status, body, headers, _ = actor.mutation("POST", f"/api/v1/metadata/records/{record['id']}/publish", {}, headers={"If-Match": record["etag"], "X-Change-Reason": "Owned synthetic publication review"})
    assert status == 200, (status, body)
    record.update(revision=body["revision"], etag=headers["etag"])
    return record


def make_actors():
    actors = {name: Client(name).login(role) for name, role in (("A", "editor"), ("B", "editor"), ("viewer", "viewer"), ("publisher", "publisher"), ("revoked", "viewer"), ("expired", "viewer"))}
    publisher_credentials = json.loads((RUNTIME / "control/publisher-login.json").read_text())
    actors["publisher"] = Client("publisher").login("publisher", publisher_credentials)
    actors["anonymous"] = Client("anonymous")
    actors["anonymous"].session()
    revoked_cookie = actors["revoked"].relay_cookie()
    actors["revoked"].logout()
    actors["revoked"].cookies = {"__Host-maps-" + hashlib.sha256(b"/").hexdigest()[:8]: revoked_cookie}
    client_id = str(uuid.uuid4())
    token = secrets.token_hex(32)
    sql(f"INSERT INTO spatial.machine_clients(id,requests_per_minute) VALUES('{client_id}',300); INSERT INTO spatial.machine_credentials(token_sha256,client_id,scope,expires_at) VALUES('{hashlib.sha256(token.encode()).hexdigest()}','{client_id}','jobs:execute',now()+interval '1 hour');")
    actors["machine"] = Client("machine")
    actors["machine"].authorization = "Bearer " + token
    return actors


def assert_redacted(raw, record):
    secrets_to_hide = [record["id"], record["canary"], record["area"]["id"], record["area"]["canary"]]
    assert not any(value.encode() in raw for value in secrets_to_hide), "private existence/content disclosed"


def events_for(request_id):
    """Edge identity/upload events for one request, matched by its X-Request-ID."""
    if not request_id:
        return []
    return [e for e in service_logs("edge") if e.get("request_id") == request_id]


def body_matrix(actors):
    private = create_area(actors["A"], "P05-T028 private", "BODY-PRIVATE-" + secrets.token_hex(6))
    shared = create_area(actors["A"], "P05-T028 granted", "BODY-GRANTED-" + secrets.token_hex(6))
    grant(actors["A"], shared, actors["viewer"].subject, ["read"])
    public = create_metadata(actors["publisher"], create_area(actors["publisher"], "P05-T028 public subject", "BODY-PUBLIC-SUBJECT"), "BODY-PUBLIC")
    public = publish_metadata(actors["publisher"], public)
    resources = {"public": public["id"], "A-private": private["id"], "granted": shared["id"]}
    signed_in = ("A", "B", "viewer", "publisher")
    rows = []
    compressed = []
    before = counts()
    for actor_name, actor in actors.items():
        if actor_name == "expired":
            continue
        for resource_name, resource_id in resources.items():
            for encoding in ("none", "gzip"):
                for size in (LIMIT - 1, LIMIT, LIMIT + 1):
                    revision = int(sql(f"SELECT revision FROM spatial.resource_authorities WHERE id='{resource_id}'"))
                    # Alternate grant/revoke so every admitted owner request is a real state change.
                    action = "grant" if not sql(f"SELECT 1 FROM spatial.resource_grants WHERE resource_id='{resource_id}' AND subject='{actors['B'].subject}'") else "revoke"
                    base = {"action": action, "subject": actors["B"].subject, "revision": revision, "permissions": ["read"] if action == "grant" else []}
                    raw = json.dumps(base, separators=(",", ":")).encode()
                    assert len(raw) <= size
                    raw += b" " * (size - len(raw))
                    headers = {}
                    wire = raw
                    if encoding == "gzip":
                        wire = gzip.compress(raw, mtime=0)
                        headers["Content-Encoding"] = "gzip"
                    response = actor.mutation("POST", f"/api/v1/resource-grants/area/{resource_id}", raw=wire, headers=headers)
                    summary = response_summary(response)
                    events = events_for(summary["request_id"])
                    summary.update(actor=actor_name, resource=resource_name, encoding=encoding, expanded_bytes=size, wire_bytes=len(wire),
                                   answered_by="edge" if summary["request_id"] else "gateway",
                                   body_read=any(e.get("operation") == "upload" and e.get("stage") == "body" for e in events),
                                   identity_events=sum(e.get("operation") in ("resolve", "validate", "renew") for e in events))
                    assert not 200 <= summary["status"] < 300 or actor_name == "A" and resource_name != "public", summary
                    if encoding == "gzip":
                        # MapsGatewayFilter refuses every request Content-Encoding before reading a byte.
                        assert summary["answered_by"] == "gateway" and summary["status"] in (400, 415), summary
                        compressed.append(summary)
                    elif actor_name == "machine":
                        assert summary["answered_by"] == "gateway" and (summary["status"], summary["code"]) == (400, "MIXED_CREDENTIAL_REFUSED"), summary
                    elif size > LIMIT:
                        assert (summary["status"], summary["code"]) == (413, "PAYLOAD_TOO_LARGE"), summary
                        assert summary["answered_by"] == "edge" and not summary["body_read"] and summary["identity_events"] == 0, summary
                    else:
                        assert summary["status"] != 413 and summary["code"] != "PAYLOAD_TOO_LARGE", summary
                        if actor_name in signed_in:
                            assert summary["body_read"] and summary["identity_events"] >= 1, summary
                        else:
                            assert (summary["status"], summary["code"]) == (401, "SIGN_IN_REQUIRED") and not summary["body_read"], summary
                    if actor_name == "A" and resource_name != "public" and encoding == "none" and size <= LIMIT:
                        # Exact-limit body with trailing spaces must be applied whole: no truncation.
                        assert summary["status"] == 200, summary
                    rows.append(summary)
    after = counts()
    assert len(rows) == 126, len(rows)
    applied = sum(200 <= row["status"] < 300 for row in rows)
    assert applied == 4 and after["permission_events"] - before["permission_events"] == applied, (applied, delta(before, after))
    gzip_statuses = sorted({(row["status"], row["code"]) for row in compressed})
    report = {"scenario": "P05-T028", "production_ready": False, "limit": LIMIT, "gateway_limit": 8192, "cases": rows, "persisted_delta": delta(before, after),
              "uncompressed_expected_met": True,
              "compressed_variant": {"expected_met": False, "observed": gzip_statuses,
                                     "reason": "ApiGateway MapsGatewayFilter refuses any request Content-Encoding (415 REQUEST_ENCODING_REFUSED; 400 first for a mixed credential) before forwarding, so compressed L-1/L/L+1 bodies never reach the expanded-size limit the original procedure exercises."},
              "passed": False}
    (OUT / "P05-T028-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


# Session settings on a connection opened for one job and closed after it, never the request pool.
DEDICATED_CONNECTION_SETTINGS = {
    ("internal/searchindex/native.go", 'if _, e = db.Exec(ctx, "SET default_transaction_read_only=off"); e != nil {'),
}


def session_scoped_settings():
    """Source scan: request code may only change database settings for one transaction."""
    offenders = []
    pattern = re.compile(r"(?i)(?<![A-Za-z_])SET\s+(?!LOCAL\b)(ROLE|SESSION|search_path|statement_timeout|lock_timeout|[a-z_]+\s*(=|TO\b))|set_config\([^)]*,\s*false\s*\)|RESET\s+ALL|DISCARD\s+ALL")
    for path in sorted((ROOT / "internal").rglob("*.go")) + sorted((ROOT / "cmd").rglob("*.go")):
        if path.name.endswith("_test.go"):
            continue
        for number, line in enumerate(path.read_text().splitlines(), 1):
            if "`" in line or '"' in line:
                for match in pattern.finditer(line):
                    if "UPDATE" in line[:match.start()].upper().split("SET")[0] or re.search(r"(?i)\bUPDATE\b|ON CONFLICT", line):
                        continue
                    if (str(path.relative_to(ROOT)), line.strip()) in DEDICATED_CONNECTION_SETTINGS:
                        continue
                    offenders.append(f"{path.relative_to(ROOT)}:{number}")
    return offenders


def normalized_digest(response):
    """Body hash with only this response's own request id (from X-Request-ID) blanked."""
    raw, rid = response[3], response[2].get("x-request-id")
    if rid:
        assert re.fullmatch(r"[0-9a-f]{32}", rid)
        raw = raw.replace(rid.encode(), b"REQUEST-ID")
    return hashlib.sha256(raw).hexdigest()


def tenant_matrix(actors):
    offenders = session_scoped_settings()
    assert not offenders, offenders
    tenant_sources = [str(p.relative_to(ROOT)) for p in (ROOT / "internal").rglob("*.go") if not p.name.endswith("_test.go") and re.search(r"(?i)organi[sz]ation|tenant", p.read_text())]
    private = create_area(actors["A"], "P05-T022 private", "TENANT-CANARY-" + secrets.token_hex(6))
    shared = create_area(actors["A"], "P05-T022 granted", "TENANT-GRANTED-" + secrets.token_hex(6))
    grant(actors["A"], shared, actors["viewer"].subject, ["read"])
    rows = []
    bodies = {}
    for resource_name, resource in (("private", private), ("granted", shared)):
        url = f"/api/v1/resources/{resource['id']}"
        for sequence in (("A", "B", "A"), ("viewer", "B", "viewer")):
            for organisation in ("tenant-a", "tenant-b", "tenant-a"):
                for actor_name in sequence:
                    headers = {"X-Organisation-ID": organisation, "X-Tenant-ID": organisation, "X-Organization-ID": organisation}
                    response = actors[actor_name].request("GET", url, headers=headers)
                    summary = response_summary(response)
                    expected = 200 if actor_name == "A" or actor_name == "viewer" and resource_name == "granted" else 404
                    assert summary["status"] == expected, (resource_name, sequence, organisation, actor_name, summary)
                    if expected == 404:
                        assert_redacted(response[3], {"id": resource["id"], "canary": resource["canary"], "area": resource})
                    else:
                        assert resource["canary"].encode() in response[3], (resource_name, actor_name, "authorised body lacks its record")
                    # The same actor must see the same bytes whatever organisation header it sends.
                    key = (resource_name, actor_name)
                    digest = normalized_digest(response)
                    assert bodies.setdefault(key, digest) == digest, (key, organisation, "organisation header changed the representation")
                    rows.append({**summary, "actor": actor_name, "resource": resource_name, "organisation": organisation, "sequence": "→".join(sequence), "body_sha256": digest})
    # Existence: B's refusal for A's private record must equal its refusal for an id that never existed.
    absent = normalized_digest(actors["B"].request("GET", "/api/v1/resources/" + str(uuid.uuid4())))
    assert bodies[("private", "B")] == absent, "private existence distinguishable from absence"
    other_rows = []
    for actor_name, actor in actors.items():
        response = actor.request("GET", f"/api/v1/resources/{private['id']}", headers={"X-Organisation-ID": "tenant-b"})
        summary = response_summary(response)
        # Only A owns the private record. The machine client carries a bearer token on a
        # cookie route, which MapsGatewayFilter refuses as MIXED_CREDENTIAL_REFUSED.
        expected = {"A": (200, None), "B": (404, None), "viewer": (404, None), "publisher": (404, None), "anonymous": (401, "SIGN_IN_REQUIRED"), "revoked": (401, "SIGN_IN_REQUIRED"), "expired": (404, None), "machine": (400, "MIXED_CREDENTIAL_REFUSED")}[actor_name]
        assert summary["status"] == expected[0] and (expected[1] is None or summary["code"] == expected[1]), (actor_name, summary)
        if actor_name != "A":
            assert_redacted(response[3], {"id": private["id"], "canary": private["canary"], "area": private})
        other_rows.append({**summary, "actor": actor_name})
    open_transactions = int(sql("SELECT count(*) FROM pg_stat_activity WHERE datname='maps' AND usename LIKE 'maps\\_%' AND state LIKE 'idle in transaction%'"))
    assert open_transactions == 0, open_transactions
    report = {"scenario": "P05-T022", "production_ready": False, "alternating": rows, "all_actors": other_rows,
              "db_context": {"session_scoped_setting_statements": offenders, "pooled_connections_idle_in_transaction": open_transactions, "note": "Request code changes database settings only with SET LOCAL, which ends with its transaction; actor identity is passed as query arguments."},
              "tenant_context": {"maps_sources_with_tenant_or_organisation_context": tenant_sources, "organisation_headers_change_representation": False}, "passed": True}
    (OUT / "P05-T022-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def metadata_matrix(actors):
    private_area = create_area(actors["A"], "P10-T023 private subject", "P10-PRIVATE-AREA-" + secrets.token_hex(6))
    draft_area = create_area(actors["A"], "P10-T023 draft subject", "P10-DRAFT-AREA-" + secrets.token_hex(6))
    public_area = create_area(actors["publisher"], "P10-T023 public subject", "P10-PUBLIC-AREA-" + secrets.token_hex(6))
    private = create_metadata(actors["A"], private_area, "P10-PRIVATE-RECORD-" + secrets.token_hex(6))
    draft = create_metadata(actors["A"], draft_area, "P10-DRAFT-RECORD-" + secrets.token_hex(6))
    public = publish_metadata(actors["publisher"], create_metadata(actors["publisher"], public_area, "P10-PUBLIC-RECORD-" + secrets.token_hex(6)))
    grant(actors["A"], private_area, actors["viewer"].subject, ["read", "edit", "export"])
    grant(actors["A"], private, actors["viewer"].subject, ["read", "edit"], kind="area_metadata")
    grant(actors["A"], private_area, actors["revoked"].subject, ["read", "export"])
    expired_credential = actors["expired"].relay_cookie()
    credential_fixture(actors["expired"], "expired")
    z = 14
    n = 2 ** z
    x = int((77.603 + 180) / 360 * n)
    lat = math.radians(12.977)
    y = int((1 - math.asinh(math.tan(lat)) / math.pi) / 2 * n)
    rows = []
    # Areas each signed-in actor may read: A owns private/draft, viewer holds a read grant on
    # the private subject, publisher owns the public subject. Nobody else may see any of them.
    search_readable = {"A": ("private", "draft"), "viewer": ("private",), "publisher": ("public",)}
    expected_private = {"A": 200, "viewer": 200, "B": 404, "publisher": 404, "anonymous": 401, "revoked": 401, "expired": 401, "machine": 400}
    for actor_name, actor in actors.items():
        for record_name, record in (("private", private), ("draft", draft), ("public", public)):
            paths = {
                "direct": f"/api/v1/metadata/records/{record['id']}",
                "list": f"/api/v1/metadata/areas/{record['area']['id']}",
                "map": f"/api/v1/resources/{record['area']['id']}/tiles/{z}/{x}/{y}.mvt",
                "route": f"/api/v1/areas/{record['area']['id']}",
                "search": "/api/v1/search/resources?q=P10-T023",
                "history": f"/api/v1/metadata/records/{record['id']}/history",
                "export": f"/api/v1/resources/{record['area']['id']}/export",
            }
            for representation, path in paths.items():
                response = actor.request("GET", path)
                summary = response_summary(response)
                expected = expected_private[actor_name]
                if record_name == "draft" and actor_name == "viewer":
                    expected = 404  # the viewer's grants cover the private record and subject only
                if record_name == "public" and actor_name not in ("anonymous", "revoked", "expired", "machine"):
                    # Private record routes read private history (access.allowed: "Historical private values
                    # never inherit public visibility"); a published record is public only via /metadata/public.
                    expected = 200 if actor_name == "publisher" else 404
                if representation == "search":
                    # Search answers the caller's own filtered list; it never 404s.
                    expected = 200 if expected == 404 else expected
                assert summary["status"] == expected, (actor_name, record_name, representation, summary)
                if expected in (401, 404) and representation != "search":
                    assert_redacted(response[3], record)
                if representation == "search":
                    readable = record_name in search_readable.get(actor_name, ())
                    listed = record["area"]["id"].encode() in response[3]
                    assert listed == readable and (expected == 200 or not listed), (actor_name, record_name, "search", listed, readable)
                    if not readable:
                        assert record["id"].encode() not in response[3] and record["canary"].encode() not in response[3] and record["area"]["canary"].encode() not in response[3]
                rows.append({**summary, "actor": actor_name, "record": record_name, "representation": representation})
        mutation = actor.mutation("PUT", f"/api/v1/metadata/records/{private['id']}", private["value"], headers={"If-Match": private["etag"], "X-Change-Reason": "P10 actor matrix"})
        summary = response_summary(mutation)
        # Mutation needs an approved editor role plus ownership or an edit grant (access.allowed);
        # the viewer role is refused even though it holds an edit grant.
        expected = 200 if actor_name == "A" else 404 if actor_name == "viewer" else expected_private[actor_name]
        assert summary["status"] == expected, (actor_name, "mutation", summary)
        if expected == 200:
            private["etag"] = mutation[2]["etag"]
            private["revision"] += 1
        else:
            assert_redacted(mutation[3], private)
        rows.append({**summary, "actor": actor_name, "record": "private", "representation": "mutation"})
    # A record-level edit grant is what lets a non-owner editor change a record.
    shared_area = create_area(actors["A"], "P10-T023 shared subject", "P10-SHARED-AREA-" + secrets.token_hex(6))
    shared = create_metadata(actors["A"], shared_area, "P10-SHARED-RECORD-" + secrets.token_hex(6))
    # Replacing a record also needs edit on its subject area (metadata validateArea "edit"); with
    # only that, B must still be refused until the record itself is granted.
    grant(actors["A"], shared_area, actors["B"].subject, ["read", "edit"])
    change = lambda: actors["B"].mutation("PUT", f"/api/v1/metadata/records/{shared['id']}", shared["value"], headers={"If-Match": shared["etag"], "X-Change-Reason": "P10 record grant"})
    before_grant = change()
    assert before_grant[0] == 404, response_summary(before_grant)
    grant(actors["A"], shared, actors["B"].subject, ["read", "edit"], kind="area_metadata")
    after_grant = change()
    assert after_grant[0] == 200, response_summary(after_grant)
    rows.append({**response_summary(before_grant), "actor": "B", "record": "shared", "representation": "mutation-before-record-grant"})
    rows.append({**response_summary(after_grant), "actor": "B", "record": "shared", "representation": "mutation-after-record-grant"})
    public_projection = actors["anonymous"].request("GET", f"/api/v1/metadata/public/{public['id']}")
    assert public_projection[0] == 200
    projection = json.loads(public_projection[3])
    for forbidden in ("author", "reason", "recorded_at", "owner", "acl"):
        assert forbidden not in projection
    for sensitive in (private, draft):
        for value in (sensitive["id"], sensitive["canary"], sensitive["area"]["canary"]):
            assert value.encode() not in public_projection[3]
        assert actors["anonymous"].request("GET", f"/api/v1/metadata/public/{sensitive['id']}")[0] == 404
    assert json.loads(projection["document_json"])["attributes"]["title"] == public["canary"]
    report = {"scenario": "P10-T023", "production_ready": False, "matrix": rows, "public_projection": {"status": 200, "private_fields_absent": True, "separate_private_values_absent": True}, "passed": True}
    (OUT / "P10-T023-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


_ID = "11111111-1111-4111-8111-111111111111"
PREFIX_CHILDREN = {
    "/api/v1/areas/": [("GET", "/api/v1/areas/" + _ID), ("PUT", "/api/v1/areas/" + _ID), ("GET", "/api/v1/areas/" + _ID + "/history"), ("GET", "/api/v1/areas/" + _ID + "/export"), ("POST", "/api/v1/areas/" + _ID + "/archive"), ("POST", "/api/v1/areas/" + _ID + "/restore"), ("POST", "/api/v1/areas/" + _ID + "/repair"), ("POST", "/api/v1/areas/repair"), ("POST", "/api/v1/areas")],
    "/api/v1/area-editor/": [("POST", "/api/v1/area-editor/" + op) for op in ("import", "validate", "repair")],
    "/api/v1/resources/": [("GET", "/api/v1/resources/" + _ID)],
    "/api/v1/resource-jobs/": [("GET", "/api/v1/resource-jobs/" + _ID)],
}


def protected_patterns():
    values = set()
    for path in (ROOT / "internal/edge").glob("*.go"):
        if path.name.endswith("_test.go"):
            continue
        text = path.read_text()
        for match in re.finditer(r'"((?:GET |POST |PUT )?/api/v1/[^"\n]+)"', text):
            value = match.group(1)
            if any(part in value for part in ("maps-session", "/auth/", "/capabilities", "/metadata/public/", "/inspection/public", "/machine/")):
                continue
            method, route = value.split(" ", 1) if " " in value else ("GET", value)
            if route.endswith("/"):
                # Subtree mounts: probe their concrete children; an unknown subtree must be classified here.
                children = PREFIX_CHILDREN[route]
                for child_method, child in children:
                    values.add((child_method, child))
                continue
            replacements = {"{id}": "11111111-1111-4111-8111-111111111111", "{kind}": "area", "{revision}": "1", "{note}": "11111111-1111-4111-8111-111111111111", "{z}": "14", "{x}": "12075", "{y}": "7406", "{selection}": "a" * 64, "{alternative}": "0"}
            if "/tiles/" in route:
                replacements = {**replacements, "{y}": "7406.mvt"}
            for key, replacement in replacements.items():
                route = route.replace(key, replacement)
            values.add((method, route))
    assert len(values) >= 45, len(values)
    return sorted(values)


def mounted_here(patterns):
    """Split source routes into those mounted in this composition and those the Go mux 404s.

    Conditional mounts (for example reviewed road publication) are absent here; the mux answers
    them with its plain-text 404 for every caller, so they carry no protected data in this stack."""
    anonymous = Client("P15-mount-probe")
    anonymous.session()
    signed_in = Client("P15-mount-editor").login("editor")
    # Unmounted edge paths fall through to httpapi.NotFound, which answers every caller alike
    # before identity. A route is absent here only if an anonymous caller and a signed-in editor
    # get the same NOT_FOUND (apart from the request id); a mounted protected route gives 401.
    live, absent = [], []
    for method, path in patterns:
        def probe(client):
            return client.request(method, path, raw=b"" if method != "GET" else None, mutation=method != "GET", headers={"Idempotency-Key": secrets.token_hex(16)} if method != "GET" else None)
        first = probe(anonymous)
        status, body, headers, raw = first
        if status == 404 and headers.get("x-request-id") and isinstance(body.get("error"), dict) and body["error"].get("code") == "NOT_FOUND" and body["error"].get("message") == "This endpoint does not exist.":
            second = probe(signed_in)
            assert second[0] == 404 and normalized_digest(second) == normalized_digest(first), (method, path, "404 depends on identity")
            absent.append({"method": method, "path": path, "reason": "not mounted in this composition: same NOT_FOUND for anonymous and signed-in callers"})
        else:
            assert headers.get("x-request-id"), (method, path, "gateway does not route a mounted edge path", status)
            live.append((method, path))
    return live, absent


def credential_fixture(actor, variant):
    if variant == "expired":
        # The fixture forges exp = now - 1 s. RelayStore.open rejects a credential that expires before
        # the relay was created, so the relay must be older than that before an expired one is forged.
        wait = getattr(actor, "signed_in_at", 0) + 2.5 - time.monotonic()
        if wait > 0:
            time.sleep(wait)
    binary = RUNTIME / "identity-fixture.test"
    if not binary.exists():
        env = dict(os.environ, GOROOT="/Users/parthureddy/Documents/MapsService.nosync/.tools/go/go1.27.3-darwin-arm64/go", GOOS="linux", GOARCH="arm64", CGO_ENABLED="0")
        env["PATH"] = env["GOROOT"] + "/bin:" + env["PATH"]
        subprocess.run([env["GOROOT"] + "/bin/go", "test", "-c", "-o", binary, "./internal/identity"], cwd=ROOT, env=env, check=True, timeout=120)
        binary.chmod(0o700)
    image = command(["inspect", "--format", "{{.Image}}", PROJECT + "-edge-1"])
    args = ["run", "--rm", "-i", "--network", "container:" + PROJECT + "-edge-1", "--user", "0", "--read-only", "--cap-drop", "ALL", "--cap-add", "DAC_READ_SEARCH", "--tmpfs", "/tmp:rw,size=8m", "--label", "maps.local.feature=combined-credential-fixture", "-e", "MAPS_OWNED_FIXTURE_CREDENTIAL=1", "-e", "MAPS_FIXTURE_ADAPTER_CONFIG=/run/review/java-adapter.json", "-e", "MAPS_FIXTURE_SIGNING_KEY=/run/identity/identity-signing-key.pem", "-v", PROJECT + "_edge_secrets:/run/maps:ro", "-v", str(RUNTIME / "local-identity/private/java-adapter.json") + ":/run/review/java-adapter.json:ro", "-v", PROJECT + "_identity_secrets:/run/identity:ro", "-v", str(binary) + ":/fixture/identity.test:ro", "--entrypoint", "/fixture/identity.test", image, "-test.run", "^TestOwnedFixtureCredentialSubstitution$"]
    result = subprocess.run(["docker", *args], input=json.dumps({"cookie": actor.relay_cookie(), "variant": variant}), capture_output=True, text=True, timeout=45)
    line = next((line for line in result.stdout.splitlines() if line.startswith("MAPS_FIXTURE_CREDENTIAL ")), None)
    if not line:
        raise RuntimeError("owned credential fixture refused " + variant)
    value = json.loads(line[len("MAPS_FIXTURE_CREDENTIAL "):])
    for view_name in ("before", "after"):
        view = value.get(view_name)
        if view:
            value[view_name] = {key: view.get(key) for key in ("kid", "alg", "iss", "aud", "iat", "exp", "credential_fp", "credential_expires", "header_fields", "claim_fields")}
    return value


def invalid_identity_matrix():
    patterns, unmounted = mounted_here(protected_patterns())
    reports = []
    for variant in ("issuer", "audience", "untrusted_key", "expired", "unknown_kid"):
        actor = Client("P15-" + variant).login("editor")
        fixture = credential_fixture(actor, variant)
        before = counts()
        calls = []
        for method, path in patterns:
            empty = path.endswith("/export-jobs") or path.endswith("/execute")
            response = actor.request(method, path, raw=(b"" if empty else b"{}") if method != "GET" else None, mutation=method != "GET")
            summary = response_summary(response)
            assert summary["status"] == 401 and summary["code"] == "SIGN_IN_REQUIRED", (variant, method, path, summary)
            assert b"eyJ" not in response[3]
            calls.append({**summary, "method": method, "path": path})
        assert delta(before, counts()) == {table: 0 for table in TABLES}
        reports.append({"variant": variant, "credential": fixture, "routes": calls, "persisted_delta": "none"})
    old = Client("P15-old").login("editor")
    old_area = create_area(old, "P15 rotation old", "P15-OLD")
    assert credential_fixture(old, "report")["before"]["kid"] == "local-1"
    rotation("overlap")
    fresh = Client("P15-new").login("editor")
    fresh_area = create_area(fresh, "P15 rotation new", "P15-NEW")
    assert credential_fixture(old, "report")["before"]["kid"] == "local-1"
    assert credential_fixture(fresh, "report")["before"]["kid"] == "local-2"
    overlap = {"old": old.request("GET", "/api/v1/areas/" + old_area["id"])[0], "new": fresh.request("GET", "/api/v1/areas/" + fresh_area["id"])[0]}
    assert overlap == {"old": 200, "new": 200}
    rotation("revoked")
    assert fresh.request("GET", "/api/v1/areas/" + fresh_area["id"])[0] == 200
    revoked = old.request("GET", "/api/v1/areas/" + old_area["id"])
    assert revoked[0] == 401 and b"eyJ" not in revoked[3]
    rotation("old-only")
    report = {"scenario": "P15-T003", "production_ready": False, "mounted_protected_route_count": len(patterns), "source_routes_not_mounted_here": unmounted, "invalid_credentials": reports, "rotation": {"overlap": overlap, "old_after_revocation": revoked[0], "new_after_revocation": 200}, "passed": True}
    (OUT / "P15-T003-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def rotation(state):
    global ROTATION_USED
    if state != "old-only":
        ROTATION_USED = True
    volume = PROJECT + "_rotation_keys"
    assert command(["volume", "inspect", "--format", "{{index .Labels \"com.docker.compose.project\"}}", volume]) == PROJECT
    image = command(["inspect", "--format", "{{.Image}}", PROJECT + "-database-1"])
    yml = "" if state == "old-only" else "\n".join(["identity:", "  maps:", "    signing-key-id: local-2", "    private-key: file:/run/maps-rotation/local-2-private.pem", "    verification-key: file:/run/maps-rotation/local-2-public.pem", *(["    verification-keys:", "      local-1: file:/run/maps/identity-verify-key.pem"] if state == "overlap" else []), ""])
    shell = "rm -f /rotation/application-maps.yml" if state == "old-only" else "cat > /rotation/application-maps.yml.next && chmod 0444 /rotation/application-maps.yml.next && mv /rotation/application-maps.yml.next /rotation/application-maps.yml"
    command(["run", "--rm", "-i", "--network", "none", "--user", "0", "--label", "maps.local.feature=combined-key-rotation", "--mount", "type=volume,src=" + volume + ",dst=/rotation", "--entrypoint", "/bin/sh", image, "-c", shell], input=yml)
    command(["restart", "--timeout", "10", PROJECT + "-identity-1"], timeout=30)
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        if command(["inspect", "--format", "{{.State.Health.Status}}", PROJECT + "-identity-1"]) == "healthy":
            return {"state": state, "healthy": True}
        time.sleep(2)
    raise RuntimeError("identity rotation did not become healthy")


def public_reads():
    """Real public map reads: TileJSON, one populated vector tile, the street style and capabilities."""
    assets = json.loads((RUNTIME / "local-identity/map-assets/assets.json").read_text())
    manifest = (RUNTIME / "local-identity/map-assets/bundle/manifest.json").read_bytes()
    # internal/mapassets/assets.go: revision = sha256(manifest + "\n" + tilejson + "\n" + public_url)
    revision = hashlib.sha256(manifest + b"\n" + assets["tilejson"].encode() + b"\n" + assets["public_url"].encode()).hexdigest()
    tilejson = assets["tilejson"].removeprefix(ORIGIN)
    z, n = 14, 2 ** 14
    x = int((77.6 + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(12.98))) / math.pi) / 2 * n)
    tile = tilejson.removesuffix("basemap.json") + f"tiles/{z}/{x}/{y}.mvt"
    return {"tilejson": tilejson, "tile": tile, "style": f"/assets/{revision}/styles/streets.json", "capabilities": "/api/v1/capabilities"}


def read_digests(client, paths, headers=None):
    out = {}
    for name, path in paths.items():
        response = client.request("GET", path, headers=headers)
        out[name] = {"status": response[0], "bytes": len(response[3]), "sha256": normalized_digest(response)}
        if name == "tile":
            assert response[2].get("content-type") == "application/vnd.mapbox-vector-tile" and len(response[3]) > 0, out[name]
    return out


def outage_rotation():
    actor = Client("XC-old").login("editor")
    area = create_area(actor, "XC-T010 protected", "XC-PRIVATE")
    rotation("overlap")
    fresh = Client("XC-new").login("editor")
    fresh_area = create_area(fresh, "XC-T010 fresh", "XC-FRESH")
    invalid = {"expired": Client("XC-expired").login("viewer"), "unknown_key": Client("XC-unknown").login("viewer")}
    anonymous = Client("XC-public")
    public_paths = public_reads()
    healthy = read_digests(anonymous, public_paths)
    assert {value["status"] for value in healthy.values()} == {200}, healthy
    command(["pause", PROJECT + "-identity-1"])
    paused = True
    try:
        during = {}
        before = counts()
        for name, client in (("valid", actor), ("expired", invalid["expired"]), ("unknown_key", invalid["unknown_key"])):
            if name != "valid":
                credential_fixture(client, "expired" if name == "expired" else "unknown_kid")
            response = client.mutation("POST", "/api/v1/areas", {"name": "XC outage " + name, "geometry": POLYGON, "attributes": {}})
            summary = response_summary(response)
            assert summary["status"] == 503 and summary["code"] == "AUTHORITY_UNAVAILABLE", (name, summary)
            during[name] = summary
        assert delta(before, counts()) == {table: 0 for table in TABLES}
        public_during = read_digests(anonymous, public_paths)
        assert public_during == healthy, (public_during, healthy)
    finally:
        command(["unpause", PROJECT + "-identity-1"])
        paused = False
    assert not paused
    rotation("revoked")
    recovery = {"fresh": fresh.request("GET", "/api/v1/areas/" + fresh_area["id"])[0], "old": actor.request("GET", "/api/v1/areas/" + area["id"])[0]}
    assert recovery == {"fresh": 200, "old": 401}
    rotation("old-only")
    report = {"scenario": "XC-T010", "production_ready": False, "healthy_public": healthy, "protected_during_outage": during, "public_during_outage": public_during, "persisted_delta_during": "none", "recovery_after_old_key_revocation": recovery, "passed": True}
    (OUT / "XC-T010-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def hostile_origins(actors):
    actor = actors["A"]
    area = create_area(actor, "XC-T013 protected", "XC-HOSTILE")
    attacker = "attacker.maps-review.example"
    variants = {"host": {"Host": attacker}, "forwarded_host": {"X-Forwarded-Host": attacker}, "forwarded_proto": {"X-Forwarded-Proto": "http"}, "rfc7239": {"Forwarded": f"host={attacker};proto=http;for=203.0.113.5"}, "combined": {"X-Forwarded-Host": attacker, "X-Forwarded-Proto": "http", "X-Original-Host": attacker, "Forwarded": f"host={attacker};proto=http"}}
    public_paths = public_reads()
    baseline = read_digests(Client("trusted"), {k: v for k, v in public_paths.items() if k in ("tilejson", "style")})
    for name in ("tilejson", "style"):
        raw = Client("trusted").request("GET", public_paths[name])[3]
        urls = set(re.findall(rb'https?://[^"\s]+', raw))
        assert urls and all(url.startswith((ORIGIN + "/").encode()) for url in urls), (name, sorted(urls)[:5])
    auth_paths = ["/api/v1/auth/login", "/api/v1/auth/callback?state=x&code=y", "/api/v1/auth/logout"]
    rows = []
    for variant, headers in variants.items():
        for with_origin in (False, True):
            hostile = {**headers, **({"Origin": "https://" + attacker} if with_origin else {})}
            for name, path in list(public_paths.items()) + [("session", "/api/v1/maps-session/session"), ("logout_status", "/api/v1/maps-session/logout-status")] + [("auth", p) for p in auth_paths]:
                response = Client("hostile").request("GET", path, headers=hostile)
                raw, response_headers = response[3], response[2]
                assert attacker.encode() not in raw and attacker not in json.dumps(response_headers), (variant, path)
                assert response_headers.get("access-control-allow-origin") in (None, ORIGIN, "*"), (variant, path, response_headers.get("access-control-allow-origin"))
                location = response_headers.get("location")
                assert location is None or location.startswith(ORIGIN + "/"), (variant, path, location)
                if with_origin:
                    # Public routes share only with configured origins (MapsCorsFilter); a foreign origin is never granted.
                    assert response_headers.get("access-control-allow-origin") != "https://" + attacker, (variant, path)
                row = {**response_summary(response), "variant": variant, "attacker_origin": with_origin, "path": path, "attacker_reflected": False, "location": location}
                if name in ("tilejson", "style"):
                    if "Host" not in headers and not with_origin:
                        # Forwarded-header poisoning must not change any URL the public documents carry.
                        assert normalized_digest(response) == baseline[name]["sha256"], (variant, name)
                        row["identical_to_trusted"] = True
                rows.append(row)
        for check, extra, csrf in (("attacker_origin", {"Origin": "https://" + attacker}, True), ("missing_csrf", {}, False)):
            before = counts()
            saved = actor.csrf
            if not csrf:
                actor.csrf = ""
            try:
                response = actor.mutation("POST", f"/api/v1/resource-grants/area/{area['id']}", {"action": "grant", "subject": actors["B"].subject, "revision": 1, "permissions": ["read"]}, headers={**headers, **extra})
            finally:
                actor.csrf = saved
            # A forged Host never matches the TLS server name, so Caddy answers 421 before any hop.
            refused = response[0] == 403 or "Host" in headers and response[0] == 421 and not response[2].get("x-request-id")
            assert refused and counts() == before, (variant, check, response_summary(response))
            assert attacker.encode() not in response[3]
            rows.append({**response_summary(response), "variant": variant, "path": "protected-mutation:" + check, "persisted_delta": "none"})
    # The trusted origin still works through the same chain, so the refusals above are not a broken path.
    revision = int(sql(f"SELECT revision FROM spatial.resource_authorities WHERE id='{area['id']}'"))
    trusted = actor.mutation("POST", f"/api/v1/resource-grants/area/{area['id']}", {"action": "grant", "subject": actors["B"].subject, "revision": revision, "permissions": ["read"]})
    assert trusted[0] == 200, response_summary(trusted)
    report = {"scenario": "XC-T013", "production_ready": False, "public_paths": public_paths, "cases": rows, "trusted_mutation": response_summary(trusted), "passed": True}
    (OUT / "XC-T013-runtime.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


def main():
    started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    results = {}
    actors = None
    try:
        for scenario in SELECTED:
            print("START", scenario, flush=True)
            if scenario in ("P05-T022", "P05-T028", "P10-T023", "XC-T013"):
                if actors is None:
                    actors = make_actors()
                results[scenario] = {"P05-T022": tenant_matrix, "P05-T028": body_matrix, "P10-T023": metadata_matrix, "XC-T013": hostile_origins}[scenario](actors)
            elif scenario == "P15-T003":
                results[scenario] = invalid_identity_matrix()
            elif scenario == "XC-T010":
                results[scenario] = outage_rotation()
            else:
                raise ValueError(scenario)
            print("PASS" if results[scenario]["passed"] else "UNFINISHED", scenario, flush=True)
    except BaseException as error:
        failure = {"scenario": next((name for name in SELECTED if name not in results), "setup"), "type": type(error).__name__, "detail": str(error)[:1000], "started_at": started, "production_ready": False, "partial_results": list(results)}
        stamp = started.replace(":", "").replace("-", "")
        (OUT / f"runtime-failure-{stamp}.json").write_text(json.dumps(failure, indent=2) + "\n")
        raise
    finally:
        try:
            command(["unpause", PROJECT + "-identity-1"])
        except Exception:
            pass
        for client in (actors or {}).values():
            if client.cookies and client.name not in ("revoked", "expired"):
                try:
                    client.logout()
                except Exception:
                    pass
        if ROTATION_USED and (RUNTIME / "local-identity/private/java-adapter.json").exists():
            try:
                rotation("old-only")
            except Exception:
                if sys.exc_info()[0] is None:
                    raise
    summary = {"started_at": started, "completed_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "production_ready": False, "scenarios": {name: {"passed": results[name]["passed"], "receipt": str((OUT / (name + "-runtime.json")).relative_to(ROOT))} for name in results}, "passed": len(results) == len(SELECTED) and all(v["passed"] for v in results.values())}
    (OUT / "runtime-summary.json").write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    main()

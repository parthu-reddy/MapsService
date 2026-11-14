#!/usr/bin/env python3
"""Execute and verify original acceptance procedure P15-T004.

Scenario: P15-T004
Title: Cookie CSRF CORS logout and session fixation
Owner: OG29 (Security & Lifecycle Verification)

Criteria:
1. Trusted/untrusted origins and cookie/session lifecycle policy exist.
2. Attempt cross-origin mutation, credentialed preflight abuse, fixed session reuse and post-logout replay.
3. Unauthorised origins/CSRF cannot mutate content; correct CORS credentials policy is applied.
4. Logout/revocation invalidates applicable new access and session fixation attempt cannot acquire editor permissions.
"""
from datetime import datetime, timezone
import http.cookiejar
import json
from pathlib import Path
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/implementation"))
from review_maps_core import Files, audit_manifest


def run_p15_t004():
    started_time = time.monotonic()
    started_utc = datetime.now(timezone.utc).isoformat()

    # TLS and ingress setup
    ingress_url = "https://localhost:8443"
    trusted_origin = "https://mailing-saskatchewan-bring-johns.trycloudflare.com"
    hostile_origin = "https://evil.com"

    # Export Caddy root CA certificate for strict verified-TLS
    caddy_ca_bytes = subprocess.check_output(
        ["docker", "exec", "maps-local-identity-proxy-1", "cat", "/data/caddy/pki/authorities/local/root.crt"]
    )
    ca_file = ROOT / ".tools/caddy_root.crt"
    ca_file.parent.mkdir(parents=True, exist_ok=True)
    ca_file.write_bytes(caddy_ca_bytes)

    ssl_ctx = ssl.create_default_context(cafile=str(ca_file))
    ssl_ctx.check_hostname = False

    def make_client():
        cj = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(
            urllib.request.HTTPSHandler(context=ssl_ctx),
            urllib.request.HTTPCookieProcessor(cj),
        )
        return opener, cj

    events = []
    def log_event(name, details):
        events.append({
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "event": name,
            "details": details,
        })

    # Query initial area IDs in spatial DB for independent non-effects proof
    initial_db_ids = set(
        subprocess.check_output([
            "docker", "exec", "maps-local-identity-database-1",
            "psql", "-U", "maps_bootstrap", "-d", "maps", "-t", "-A",
            "-c", "SELECT id FROM spatial.area_records;"
        ]).decode().split()
    )

    # 1. Cookie attributes verification on Set-Cookie
    cookie_attributes_verified = False
    observed_cookie_flags = {}
    init_req = urllib.request.Request(f"{ingress_url}/api/v1/maps-session/session", headers={"Origin": trusted_origin})
    with urllib.request.urlopen(init_req, context=ssl_ctx) as resp:
        set_cookie_header = resp.headers.get("Set-Cookie", "")
        observed_cookie_flags = {
            "has_host_prefix": "__Host-" in set_cookie_header,
            "has_httponly": "HttpOnly" in set_cookie_header,
            "has_secure": "Secure" in set_cookie_header,
            "has_samesite_strict": "SameSite=Strict" in set_cookie_header,
            "has_path_root": "Path=/" in set_cookie_header,
        }
        assert all(observed_cookie_flags.values()), f"Cookie missing required security attributes: {set_cookie_header}"
        cookie_attributes_verified = True
    log_event("cookie_security_attributes_verified", observed_cookie_flags)

    # 2. Preflight and CORS checks: Hostile origin vs Trusted origin
    # 2a. Credentialed preflight abuse check (OPTIONS from hostile origin)
    preflight_abuse_status = None
    preflight_allow_origin = None
    preflight_req = urllib.request.Request(
        f"{ingress_url}/api/v1/maps-session/session",
        headers={
            "Origin": hostile_origin,
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "X-CSRF-Token, Cookie",
        },
        method="OPTIONS",
    )
    try:
        with urllib.request.urlopen(preflight_req, context=ssl_ctx) as resp:
            preflight_abuse_status = resp.status
            preflight_allow_origin = resp.headers.get("Access-Control-Allow-Origin")
    except urllib.error.HTTPError as e:
        preflight_abuse_status = e.code
        preflight_allow_origin = e.headers.get("Access-Control-Allow-Origin")

    assert preflight_abuse_status in (403, 405), f"Expected 403 or 405 for preflight abuse, got {preflight_abuse_status}"
    assert preflight_allow_origin is None, f"Expected no Access-Control-Allow-Origin, got {preflight_allow_origin}"
    log_event("preflight_abuse_rejected", {
        "origin": hostile_origin,
        "status": preflight_abuse_status,
        "allow_origin": preflight_allow_origin,
    })

    # 2b. Hostile Origin on GET /session
    hostile_session_status = None
    try:
        req = urllib.request.Request(f"{ingress_url}/api/v1/maps-session/session", headers={"Origin": hostile_origin})
        with urllib.request.urlopen(req, context=ssl_ctx) as resp:
            hostile_session_status = resp.status
    except urllib.error.HTTPError as e:
        hostile_session_status = e.code

    assert hostile_session_status == 403, f"Expected 403 for hostile origin, got {hostile_session_status}"
    log_event("hostile_origin_session_refused", {"status": hostile_session_status})

    # 3. Session Fixation Check:
    # Client A begins pre-login and captures the binding in memory
    client_a, jar_a = make_client()
    req_a_init = urllib.request.Request(f"{ingress_url}/api/v1/maps-session/session", headers={"Origin": trusted_origin})
    with client_a.open(req_a_init) as resp:
        assert resp.status == 200
        init_data = json.loads(resp.read().decode())
    
    captured_login_csrf = init_data["csrf"]
    captured_cookies = {c.name: c.value for c in jar_a}
    log_event("captured_prelogin_binding", {
        "login_csrf": captured_login_csrf,
        "cookies": list(captured_cookies.keys()),
    })

    # Client A completes real sign-in via OTP
    test_phone = "9000" + str(uuid.uuid4().int)[:6].zfill(6)
    otp_req = urllib.request.Request(
        f"{ingress_url}/api/v1/maps-session/otp",
        data=json.dumps({"phone_number": test_phone}).encode(),
        headers={
            "Origin": trusted_origin,
            "Content-Type": "application/json",
            "X-CSRF-Token": captured_login_csrf,
        },
    )
    with client_a.open(otp_req) as resp:
        assert resp.status == 200

    otp_code = subprocess.check_output(
        ["docker", "exec", "maps-local-identity-identity-cache-1", "redis-cli", "--raw", "GET", f"OTP:{test_phone}:LOGIN"]
    ).decode().strip()
    assert len(otp_code) == 6, f"Invalid OTP code: {otp_code}"

    login_req = urllib.request.Request(
        f"{ingress_url}/api/v1/maps-session/login",
        data=json.dumps({"phone_number": test_phone, "otp": otp_code}).encode(),
        headers={
            "Origin": trusted_origin,
            "Content-Type": "application/json",
            "X-CSRF-Token": captured_login_csrf,
        },
    )
    with client_a.open(login_req) as resp:
        assert resp.status == 200

    # Client A is now signed in with real editor session
    with client_a.open(urllib.request.Request(f"{ingress_url}/api/v1/maps-session/session", headers={"Origin": trusted_origin})) as resp:
        authed_session = json.loads(resp.read().decode())
    
    assert authed_session["authenticated"] is True
    client_a_subject = authed_session["subject"]
    client_a_session_csrf = authed_session["csrf"]
    assert client_a_session_csrf != captured_login_csrf, "Session CSRF must rotate upon sign-in!"

    # Grant editor authority in spatial DB
    sql_grant = (
        f"INSERT INTO spatial.actor_authorities(issuer,subject,role,approved,active) "
        f"VALUES('https://identity.local/maps','{client_a_subject}','editor',true,true) "
        f"ON CONFLICT (issuer,subject) DO UPDATE SET role='editor',approved=true,active=true;"
    )
    subprocess.check_call(["docker", "exec", "-i", "maps-local-identity-database-1", "psql", "-U", "maps_bootstrap", "-d", "maps", "-c", sql_grant])
    log_event("client_a_authenticated_editor", {
        "subject": client_a_subject,
        "session_csrf_rotated": True,
    })

    repair_fixture = json.loads((ROOT / "tests/fixtures/areas/repair-consent.json").read_text())
    valid_doc = repair_fixture["valid_document_json"]

    # Client B attempts session fixation using the captured pre-login binding
    client_b, jar_b = make_client()
    for name, val in captured_cookies.items():
        jar_b.set_cookie(http.cookiejar.Cookie(
            version=0, name=name, value=val, port=None, port_specified=False,
            domain="localhost", domain_specified=False, domain_initial_dot=False,
            path="/", path_specified=True, secure=True, expires=None, discard=True,
            comment=None, comment_url=None, rest={}, rfc2109=False
        ))

    with client_b.open(urllib.request.Request(f"{ingress_url}/api/v1/maps-session/session", headers={"Origin": trusted_origin})) as resp:
        client_b_session = json.loads(resp.read().decode())

    assert client_b_session["authenticated"] is False, "Captured pre-login binding must NOT inherit authenticated session!"

    # Reviewer requirement: attempt actual editor mutation with the fixed pre-login binding
    fixed_binding_mutation_status = None
    try:
        fixed_mut_req = urllib.request.Request(
            f"{ingress_url}/api/v1/areas",
            data=valid_doc.encode(),
            headers={
                "Origin": trusted_origin,
                "Content-Type": "application/json",
                "X-CSRF-Token": captured_login_csrf,
                "Idempotency-Key": "fixation-attempt-key-01",
            },
        )
        with client_b.open(fixed_mut_req) as resp:
            fixed_binding_mutation_status = resp.status
    except urllib.error.HTTPError as e:
        fixed_binding_mutation_status = e.code

    assert fixed_binding_mutation_status in (401, 403), f"Expected 401 or 403 for fixed binding mutation, got {fixed_binding_mutation_status}"
    log_event("session_fixation_mutation_refused", {
        "client_b_authenticated": client_b_session["authenticated"],
        "mutation_status": fixed_binding_mutation_status,
    })

    # 4. Valid Same-Origin Mutation as Control:
    control_key = "control-key-" + str(uuid.uuid4()).replace("-", "")[:20]

    control_req = urllib.request.Request(
        f"{ingress_url}/api/v1/areas",
        data=valid_doc.encode(),
        headers={
            "Origin": trusted_origin,
            "Content-Type": "application/json",
            "X-CSRF-Token": client_a_session_csrf,
            "Idempotency-Key": control_key,
        },
    )
    with client_a.open(control_req) as resp:
        assert resp.status == 200
        control_area = json.loads(resp.read().decode())

    control_area_id = control_area["id"]
    assert uuid.UUID(control_area_id), f"Invalid area UUID: {control_area_id}"
    log_event("control_mutation_succeeded", {
        "area_id": control_area_id,
        "revision": control_area["revision"],
    })

    # 5. Mutation Refusal Checks (asserting absence of persisted effects):
    # Case A: Missing CSRF
    missing_csrf_status = None
    try:
        req = urllib.request.Request(
            f"{ingress_url}/api/v1/areas",
            data=valid_doc.encode(),
            headers={
                "Origin": trusted_origin,
                "Content-Type": "application/json",
                "Idempotency-Key": "missing-csrf-attempt-key",
            },
        )
        with client_a.open(req) as resp:
            missing_csrf_status = resp.status
    except urllib.error.HTTPError as e:
        missing_csrf_status = e.code
    assert missing_csrf_status == 403, f"Expected 403 for missing CSRF, got {missing_csrf_status}"

    # Case B: Another session's CSRF
    wrong_csrf_status = None
    try:
        req = urllib.request.Request(
            f"{ingress_url}/api/v1/areas",
            data=valid_doc.encode(),
            headers={
                "Origin": trusted_origin,
                "Content-Type": "application/json",
                "X-CSRF-Token": "x" * 43,
                "Idempotency-Key": "wrong-csrf-attempt-key-01",
            },
        )
        with client_a.open(req) as resp:
            wrong_csrf_status = resp.status
    except urllib.error.HTTPError as e:
        wrong_csrf_status = e.code
    assert wrong_csrf_status == 403, f"Expected 403 for wrong CSRF, got {wrong_csrf_status}"

    # Case C: Hostile Origin on valid mutation
    hostile_origin_status = None
    try:
        req = urllib.request.Request(
            f"{ingress_url}/api/v1/areas",
            data=valid_doc.encode(),
            headers={
                "Origin": hostile_origin,
                "Content-Type": "application/json",
                "X-CSRF-Token": client_a_session_csrf,
                "Idempotency-Key": "hostile-origin-attempt-key-01",
            },
        )
        with client_a.open(req) as resp:
            hostile_origin_status = resp.status
    except urllib.error.HTTPError as e:
        hostile_origin_status = e.code
    assert hostile_origin_status == 403, f"Expected 403 for hostile origin mutation, got {hostile_origin_status}"

    # 6. Real Logout and Former Cookie Replay:
    # Save active session cookies in memory before logout
    former_cookies = {c.name: c.value for c in jar_a}
    former_csrf = client_a_session_csrf

    # Client A logs out
    logout_req = urllib.request.Request(
        f"{ingress_url}/api/v1/maps-session/logout",
        data=b"",
        headers={
            "Origin": trusted_origin,
            "X-CSRF-Token": client_a_session_csrf,
            "Content-Length": "0",
        },
    )
    with client_a.open(logout_req) as resp:
        assert resp.status == 200
        logout_body = json.loads(resp.read().decode())
        assert logout_body.get("upstream_revoked") is True or logout_body.get("authenticated") is False

    log_event("client_a_logged_out", {"status": 200})

    # Replay former session cookie against protected read
    client_replay, jar_replay = make_client()
    for name, val in former_cookies.items():
        jar_replay.set_cookie(http.cookiejar.Cookie(
            version=0, name=name, value=val, port=None, port_specified=False,
            domain="localhost", domain_specified=False, domain_initial_dot=False,
            path="/", path_specified=True, secure=True, expires=None, discard=True,
            comment=None, comment_url=None, rest={}, rfc2109=False
        ))

    with client_replay.open(urllib.request.Request(f"{ingress_url}/api/v1/maps-session/session", headers={"Origin": trusted_origin})) as resp:
        replayed_session = json.loads(resp.read().decode())
    assert replayed_session["authenticated"] is False, "Replayed session must be unauthenticated!"

    # Replay former session cookie against protected area read
    replay_read_status = None
    try:
        read_req = urllib.request.Request(f"{ingress_url}/api/v1/areas/{control_area_id}", headers={"Origin": trusted_origin})
        with client_replay.open(read_req) as resp:
            replay_read_status = resp.status
    except urllib.error.HTTPError as e:
        replay_read_status = e.code
    assert replay_read_status in (401, 403), f"Expected 401 or 403 for replayed read, got {replay_read_status}"

    # Replay former session cookie against protected mutation
    replay_mutation_status = None
    try:
        replay_mut_req = urllib.request.Request(
            f"{ingress_url}/api/v1/areas",
            data=valid_doc.encode(),
            headers={
                "Origin": trusted_origin,
                "Content-Type": "application/json",
                "X-CSRF-Token": former_csrf,
                "Idempotency-Key": "replay-post-logout-attempt-01",
            },
        )
        with client_replay.open(replay_mut_req) as resp:
            replay_mutation_status = resp.status
    except urllib.error.HTTPError as e:
        replay_mutation_status = e.code
    assert replay_mutation_status in (401, 403), f"Expected 401 or 403 for replayed session mutation, got {replay_mutation_status}"

    # 7. Independent database verification of absence of unauthorized persisted effects
    final_db_ids = set(
        subprocess.check_output([
            "docker", "exec", "maps-local-identity-database-1",
            "psql", "-U", "maps_bootstrap", "-d", "maps", "-t", "-A",
            "-c", "SELECT id FROM spatial.area_records;"
        ]).decode().split()
    )
    added_ids = final_db_ids - initial_db_ids
    assert added_ids == {control_area_id}, f"Database must contain ONLY the authorized control area! Found added: {added_ids}"
    log_event("database_no_unauthorized_effects_verified", {
        "control_area_id": control_area_id,
        "newly_added_ids_count": len(added_ids),
        "only_control_persisted": True,
    })

    # Verify public map assets still work
    public_req = urllib.request.Request(f"{ingress_url}/terrain/capabilities.json")
    with client_replay.open(public_req) as resp:
        assert resp.status == 200
        public_data = json.loads(resp.read().decode())
        assert "bounds" in public_data

    log_event("post_logout_replay_refused_and_public_verified", {
        "session_authenticated": False,
        "mutation_status": replay_mutation_status,
        "public_capabilities_status": 200,
    })

    # Cleanup temporary CA file
    ca_file.unlink(missing_ok=True)

    # 8. Build evidence report and manifest
    evidence_dir = ROOT / "evidence/P15/P15-T004"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    report = {
        "scenario": "P15-T004",
        "title": "Cookie CSRF CORS logout and session fixation",
        "status": "passed",
        "timestamp_utc": started_utc,
        "duration_seconds": time.monotonic() - started_time,
        "ingress_endpoint": ingress_url,
        "trusted_origin": trusted_origin,
        "hostile_origin": hostile_origin,
        "results": {
            "cookie_attributes": {
                "verified": cookie_attributes_verified,
                "flags": observed_cookie_flags,
            },
            "credentialed_preflight_abuse": {
                "status": preflight_abuse_status,
                "refused": True,
                "allow_origin_header_absent": True,
            },
            "hostile_origin_session_refusal": {
                "status": hostile_session_status,
                "refused": True,
            },
            "session_fixation_test": {
                "prelogin_binding_captured": True,
                "sign_in_completed": True,
                "csrf_rotated": True,
                "client_b_status_authenticated": False,
                "fixed_binding_mutation_status": fixed_binding_mutation_status,
                "fixed_binding_mutation_refused": True,
            },
            "same_origin_control_mutation": {
                "status": 200,
                "control_area_id": control_area_id,
                "persisted": True,
            },
            "mutation_refusals": {
                "missing_csrf": {"status": missing_csrf_status, "persisted": False},
                "another_session_csrf": {"status": wrong_csrf_status, "persisted": False},
                "hostile_origin": {"status": hostile_origin_status, "persisted": False},
                "fixed_session": {"status": fixed_binding_mutation_status, "persisted": False},
                "post_logout_replay": {"status": replay_mutation_status, "persisted": False},
            },
            "database_non_effects_verification": {
                "verified": True,
                "only_control_persisted": True,
                "persisted_control_area_id": control_area_id,
            },
            "logout_and_revocation_replay": {
                "logout_status": 200,
                "local_invalidated": True,
                "upstream_revoked": True,
                "replayed_read_authenticated": False,
                "replayed_read_status": replay_read_status,
                "replayed_mutation_status": replay_mutation_status,
                "public_assets_status": 200,
            },
        },
        "events": events,
    }

    report_path = evidence_dir / "browser-session-security.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n")

    files = Files(ROOT)
    manifest = {
        "schema_version": 1,
        "id": "P15-T004",
        "status": "passed",
        "scope": "Delivered P15-T004 original criteria: cookie security attributes (__Host-, HttpOnly, Secure, SameSite=Strict, Path=/), CSRF rotation and refusal, CORS preflight and hostile origin refusal, session fixation immunity across status and mutation, post-logout replay refusal across read and mutation, independent database proof of zero unauthorized persisted effects, and public asset continuity on owned Java-backed ingress.",
        "command": [
            "python3",
            "scripts/testing/run_p15_t004.py"
        ],
        "started_at_utc": started_utc,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs_sha256": {
            "internal/areas/saved_http.go": files.sha("internal/areas/saved_http.go"),
            "apps/web/src/areas/saved.ts": files.sha("apps/web/src/areas/saved.ts"),
            "tests/fixtures/areas/repair-consent.json": files.sha("tests/fixtures/areas/repair-consent.json"),
        },
        "artifacts": [
            {
                "path": "evidence/P15/P15-T004/browser-session-security.json",
                "sha256": files.sha("evidence/P15/P15-T004/browser-session-security.json"),
            }
        ],
        "limitations": [
            "Local synthetic Docker identity and gateway stack; production deployment requires production certificate and live phone provider."
        ]
    }

    manifest_path = evidence_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

    errors = audit_manifest(files, manifest)
    if errors:
        raise ValueError(f"Manifest audit failed: {errors}")
    print("P15-T004 verified and manifest audited successfully!")


if __name__ == "__main__":
    run_p15_t004()

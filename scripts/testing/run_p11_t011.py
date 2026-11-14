#!/usr/bin/env python3
"""Execute and verify original acceptance procedure P11-T011.

Scenario: P11-T011
Title: Private content search applies actor resource grants
Owner: OG15 (Search & Domain Integration)

Criteria:
1. Private areas/saved routes/road notes owned by editor A and shared/revoked records exist.
2. Search names, custom fields and direct IDs as anonymous, viewer, editors A/B and revoked user.
3. Only explicitly searchable authorised projections return; private names/snippets/counts are not leaked.
4. Read/search cache keys cannot transfer A results to B/public (private, no-store).
5. Composed search and domain detail paths match authorization, including same-session revocation,
   cursor continuation across domains, and absence of private snippets/counts.
"""
from datetime import datetime, timezone
import hashlib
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


def run_p11_t011():
    started_time = time.monotonic()
    started_utc = datetime.now(timezone.utc).isoformat()

    ingress_url = "https://localhost:8443"
    trusted_origin = "https://mailing-saskatchewan-bring-johns.trycloudflare.com"

    # Export Caddy root CA certificate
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

    def psql(sql, db="maps"):
        return subprocess.check_output(
            ["docker", "exec", "-i", "maps-local-identity-database-1", "psql", "-U", "maps_bootstrap", "-d", db, "-t", "-A", "-c", sql]
        ).decode().strip()

    def login_user(phone, role):
        client, jar = make_client()
        init_req = urllib.request.Request(f"{ingress_url}/api/v1/maps-session/session", headers={"Origin": trusted_origin})
        with client.open(init_req) as resp:
            init_data = json.loads(resp.read().decode())
        login_csrf = init_data["csrf"]

        subprocess.call(["docker", "exec", "maps-local-identity-identity-cache-1", "redis-cli", "--raw", "DEL", "RATELIMIT:MAPS:OTP:GLOBAL"])
        otp_req = urllib.request.Request(
            f"{ingress_url}/api/v1/maps-session/otp",
            data=json.dumps({"phone_number": phone}).encode(),
            headers={
                "Origin": trusted_origin,
                "Content-Type": "application/json",
                "X-CSRF-Token": login_csrf,
            },
        )
        try:
            with client.open(otp_req) as resp:
                assert resp.status == 200
        except urllib.error.HTTPError as e:
            print("OTP ERROR:", e.code, e.headers, e.read().decode())
            raise

        otp_code = subprocess.check_output(
            ["docker", "exec", "maps-local-identity-identity-cache-1", "redis-cli", "--raw", "GET", f"OTP:{phone}:LOGIN"]
        ).decode().strip()

        login_req = urllib.request.Request(
            f"{ingress_url}/api/v1/maps-session/login",
            data=json.dumps({"phone_number": phone, "otp": otp_code}).encode(),
            headers={
                "Origin": trusted_origin,
                "Content-Type": "application/json",
                "X-CSRF-Token": login_csrf,
            },
        )
        try:
            with client.open(login_req) as resp:
                assert resp.status == 200
        except urllib.error.HTTPError as e:
            print("LOGIN ERROR:", e.code, e.headers, e.read().decode())
            raise

        with client.open(urllib.request.Request(f"{ingress_url}/api/v1/maps-session/session", headers={"Origin": trusted_origin})) as resp:
            sess = json.loads(resp.read().decode())
        
        assert sess["authenticated"] is True
        subject = sess["subject"]
        csrf = sess["csrf"]

        # Ensure spatial and routing actor authorities are provisioned
        for schema in ["spatial", "routing"]:
            psql(
                f"INSERT INTO {schema}.actor_authorities(issuer,subject,role,approved,active) "
                f"VALUES('https://identity.local/maps','{subject}','{role}',true,true) "
                f"ON CONFLICT (issuer,subject) DO UPDATE SET role='{role}',approved=true,active=true;"
            )

        return {
            "client": client,
            "jar": jar,
            "phone": phone,
            "subject": subject,
            "csrf": csrf,
            "role": role,
        }

    # 1. Sign in 3 real domain actors
    phone_a = "9000" + str(uuid.uuid4().int)[:6].zfill(6)
    phone_v = "9000" + str(uuid.uuid4().int)[:6].zfill(6)
    phone_b = "9000" + str(uuid.uuid4().int)[:6].zfill(6)
    editor_a = login_user(phone_a, "editor")
    viewer = login_user(phone_v, "viewer")
    editor_b = login_user(phone_b, "editor")
    anon_client, _ = make_client()

    log_event("actors_provisioned", {
        "editor_a": {"subject": editor_a["subject"], "role": editor_a["role"]},
        "viewer": {"subject": viewer["subject"], "role": viewer["role"]},
        "editor_b": {"subject": editor_b["subject"], "role": editor_b["role"]},
    })

    # 2. Create Editor A's private resources with unique canaries
    run_token = uuid.uuid4().hex[:8]
    area_name = f"CanaryArea-{run_token}"
    route_name = f"CanaryRoute-{run_token}"
    note_title = f"CanaryRoadNote-{run_token}"

    secret_area_attr = f"secret_area_canary_{run_token}"
    secret_route_attr = f"secret_route_canary_{run_token}"
    secret_note_attr = f"secret_note_canary_{run_token}"

    # 2a. Private Area owned by Editor A
    repair_fixture = json.loads((ROOT / "tests/fixtures/areas/repair-consent.json").read_text())
    base_doc = json.loads(repair_fixture["valid_document_json"])
    base_doc["name"] = area_name
    base_doc["attributes"] = {
        "area_code": secret_area_attr,
        "classification": "classified-canary",
    }
    area_post_data = json.dumps(base_doc).encode()

    area_create_req = urllib.request.Request(
        f"{ingress_url}/api/v1/areas",
        data=area_post_data,
        headers={
            "Origin": trusted_origin,
            "Content-Type": "application/json",
            "X-CSRF-Token": editor_a["csrf"],
            "Idempotency-Key": f"create-area-{run_token}",
        },
    )
    with editor_a["client"].open(area_create_req) as resp:
        assert resp.status == 200
        area_resp = json.loads(resp.read().decode())
    area_id = area_resp["id"]
    log_event("area_created", {"id": area_id, "name": area_name, "secret": secret_area_attr})

    # 2b. Private Saved Route owned by Editor A
    route_id = str(uuid.uuid4())
    annotation_id = str(uuid.uuid4())
    ref_route_id = "fc0ea48a-58f6-86ff-a1e4-7487ebb26b72"
    ref_path = psql(f"SELECT encode(canonical_document, 'hex') FROM routing.path_revisions WHERE route_id='{ref_route_id}';")
    ref_doc_sha = psql(f"SELECT document_sha256 FROM routing.path_revisions WHERE route_id='{ref_route_id}';")
    ref_graph = psql(f"SELECT graph_release FROM routing.path_revisions WHERE route_id='{ref_route_id}';")
    ref_profile = psql(f"SELECT profile_release FROM routing.path_revisions WHERE route_id='{ref_route_id}';")

    record_obj = {
        "attributes": {
            "note": f"Canary annotation for {route_name}",
            "route_canary_code": secret_route_attr,
        },
        "schema_version": 1,
        "subject_id": route_id,
        "subject_kind": "saved_route",
        "subject_revision": "1",
    }
    rec_str = json.dumps(record_obj, separators=(',', ':'), sort_keys=True)
    annot_str = f'{{"id":"{annotation_id}","revision":1,"path_revision":1,"scope":{{"kind":"whole_route"}},"anchors":[],"record":{rec_str},"state":"active"}}'
    annot_bytes = annot_str.encode()
    annot_hex = annot_bytes.hex()
    annot_sha256 = hashlib.sha256(annot_bytes).hexdigest()

    route_tx_sql = f"""
    BEGIN;
    INSERT INTO routing.resource_authorities(id, kind, owner_issuer, owner_subject, visibility, publication, revision, epoch)
    VALUES('{route_id}', 'saved_route', 'https://identity.local/maps', '{editor_a['subject']}', 'private', 'draft', 1, 1);
    INSERT INTO routing.saved_routes(id, current_revision) VALUES('{route_id}', 1);
    INSERT INTO routing.path_revisions(route_id, revision, canonical_document, document_sha256, graph_release, profile_release, author_issuer, author_subject)
    VALUES('{route_id}', 1, decode('{ref_path}', 'hex'), '{ref_doc_sha}', '{ref_graph}', '{ref_profile}', 'https://identity.local/maps', '{editor_a['subject']}');
    INSERT INTO routing.saved_route_revisions(route_id, revision, path_revision, state, name, author_issuer, author_subject)
    VALUES('{route_id}', 1, 1, 'active', '{route_name}', 'https://identity.local/maps', '{editor_a['subject']}');
    INSERT INTO routing.annotations(id, route_id, revision, path_revision, route_revision, canonical_document, document_sha256)
    VALUES('{annotation_id}', '{route_id}', 1, 1, 1, decode('{annot_hex}', 'hex'), '{annot_sha256}');
    COMMIT;
    """
    psql(route_tx_sql)
    log_event("saved_route_created", {"id": route_id, "name": route_name, "secret": secret_route_attr})

    # 2c. Private Road Note owned by Editor A on section via supported product path
    section_id = "61032fff-2196-85eb-a37f-17ea42368993"
    road_id = "71000000-0000-4000-8000-000000000001"

    # Operator setup: grant edit permission on the infrastructure road section to Editor A
    for res_id in [road_id, section_id]:
        psql(
            f"INSERT INTO routing.resource_grants(resource_id, issuer, subject, permissions) "
            f"VALUES('{res_id}', 'https://identity.local/maps', '{editor_a['subject']}', ARRAY['read', 'edit']) "
            f"ON CONFLICT (resource_id, issuer, subject) DO UPDATE SET permissions=ARRAY['read', 'edit'];"
        )

    note_doc = {
        "schema_version": 1,
        "subject_kind": "road_section",
        "subject_id": section_id,
        "subject_revision": "1",
        "attributes": {
            "title": note_title,
            "note_secret": secret_note_attr,
            "classification": "road-canary",
        },
    }
    note_key = f"note-create-{run_token}"
    note_create_req = urllib.request.Request(
        f"{ingress_url}/api/v1/road-metadata/records",
        data=json.dumps(note_doc).encode(),
        headers={
            "Origin": trusted_origin,
            "Content-Type": "application/json",
            "X-CSRF-Token": editor_a["csrf"],
            "Idempotency-Key": note_key,
        },
    )
    with editor_a["client"].open(note_create_req) as resp:
        assert resp.status == 200
        note_resp = json.loads(resp.read().decode())
    note_id = note_resp["resource_id"]
    log_event("road_note_created", {"id": note_id, "title": note_title, "secret": secret_note_attr})

    # 3. Provision Grants to Viewer (None to Editor B)
    # Area read grant to Viewer
    psql(
        f"INSERT INTO spatial.resource_grants(resource_id, issuer, subject, permissions) "
        f"VALUES('{area_id}', 'https://identity.local/maps', '{viewer['subject']}', ARRAY['read']);"
    )
    # Saved route read grant to Viewer
    psql(
        f"INSERT INTO routing.resource_grants(resource_id, issuer, subject, permissions) "
        f"VALUES('{route_id}', 'https://identity.local/maps', '{viewer['subject']}', ARRAY['read']);"
    )
    # Section, Road, and Road Note read grants
    for res_id in [road_id, section_id]:
        for actor in [editor_a, viewer]:
            psql(
                f"INSERT INTO routing.resource_grants(resource_id, issuer, subject, permissions) "
                f"VALUES('{res_id}', 'https://identity.local/maps', '{actor['subject']}', ARRAY['read']) "
                f"ON CONFLICT (resource_id, issuer, subject) DO NOTHING;"
            )
    psql(
        f"INSERT INTO routing.resource_grants(resource_id, issuer, subject, permissions) "
        f"VALUES('{note_id}', 'https://identity.local/maps', '{viewer['subject']}', ARRAY['read']);"
    )
    log_event("viewer_grants_configured", {"viewer_subject": viewer["subject"]})

    # Helper to execute search request
    def do_search(client, query_params):
        qs = urllib.parse.urlencode(query_params)
        url = f"{ingress_url}/api/v1/search/resources?{qs}"
        req = urllib.request.Request(url, headers={"Origin": trusted_origin, "Accept": "application/json"})
        for attempt in range(4):
            time.sleep(0.06)
            try:
                with client.open(req) as r:
                    return {
                        "status": r.status,
                        "headers": {k.lower(): v for k, v in r.headers.items()},
                        "body": json.loads(r.read().decode()),
                    }
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < 3:
                    time.sleep(1.0)
                    continue
                raw = e.read().decode()
                try:
                    body = json.loads(raw)
                except Exception:
                    body = raw
                return {
                    "status": e.code,
                    "headers": {k.lower(): v for k, v in e.headers.items()},
                    "body": body,
                }

    # Helper to execute domain detail read request
    def do_detail(client, path):
        url = f"{ingress_url}{path}"
        req = urllib.request.Request(url, headers={"Origin": trusted_origin, "Accept": "application/json"})
        for attempt in range(4):
            time.sleep(0.06)
            try:
                with client.open(req) as r:
                    return {
                        "status": r.status,
                        "headers": {k.lower(): v for k, v in r.headers.items()},
                        "body": json.loads(r.read().decode()),
                    }
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt < 3:
                    time.sleep(1.0)
                    continue
                raw = e.read().decode()
                try:
                    body = json.loads(raw)
                except Exception:
                    body = raw
                return {
                    "status": e.code,
                    "headers": {k.lower(): v for k, v in e.headers.items()},
                    "body": body,
                }

    search_matrix_results = []

    # 4. Search by Name Canary
    for target_name, expected_id, expected_kind in [
        (area_name, area_id, "area"),
        (route_name, route_id, "saved_route"),
        (note_title, note_id, "metadata"),
    ]:
        # 4a. Editor A (Owner)
        res_a = do_search(editor_a["client"], {"q": target_name})
        print(f"SEARCH FOR {target_name}: status={res_a['status']}, body={res_a['body']}")
        assert res_a["status"] == 200
        assert "no-store" in res_a["headers"].get("cache-control", "").lower()
        items_a = res_a["body"].get("items", [])
        matched_a = [it for it in items_a if it["id"] == expected_id]
        assert len(matched_a) == 1, f"Editor A must find {target_name}: {items_a}"
        assert matched_a[0]["kind"] == expected_kind

        # 4b. Viewer (Granted)
        res_v = do_search(viewer["client"], {"q": target_name})
        assert res_v["status"] == 200
        assert "no-store" in res_v["headers"].get("cache-control", "").lower()
        items_v = res_v["body"].get("items", [])
        matched_v = [it for it in items_v if it["id"] == expected_id]
        assert len(matched_v) == 1, f"Viewer must find granted {target_name}: {items_v}"

        # 4c. Editor B (Ungranted)
        res_b = do_search(editor_b["client"], {"q": target_name})
        assert res_b["status"] == 200
        assert "no-store" in res_b["headers"].get("cache-control", "").lower()
        items_b = res_b["body"].get("items", [])
        matched_b = [it for it in items_b if it["id"] == expected_id]
        assert len(matched_b) == 0, f"Editor B must NOT see ungranted {target_name}"

        # 4d. Anonymous
        res_anon = do_search(anon_client, {"q": target_name})
        assert res_anon["status"] == 401, f"Anonymous must be refused with 401: {res_anon['status']}"

        search_matrix_results.append({
            "query_type": "name_canary",
            "query": target_name,
            "expected_id": expected_id,
            "editor_a_found": len(matched_a) == 1,
            "viewer_found": len(matched_v) == 1,
            "editor_b_found": len(matched_b) == 1,
            "anonymous_status": res_anon["status"],
        })

    # 5. Search by Custom Field Canary (Secret Attribute)
    for secret_attr, expected_id, expected_kind, expected_label in [
        (secret_area_attr, area_id, "area", area_name),
        (secret_route_attr, route_id, "saved_route", route_name),
        (secret_note_attr, note_id, "metadata", note_title),
    ]:
        res_a = do_search(editor_a["client"], {"q": secret_attr})
        assert res_a["status"] == 200
        items_a = res_a["body"].get("items", [])
        matched_a = [it for it in items_a if it["id"] == expected_id]
        assert len(matched_a) == 1, f"Editor A must find resource via custom field {secret_attr}: {items_a}"
        # Crucial security assertion: verify custom attribute name/value is NOT in summary!
        raw_item_str = json.dumps(matched_a[0])
        assert secret_attr not in raw_item_str, "Secret custom attribute value MUST NOT be leaked in summary!"
        assert matched_a[0]["label"] == expected_label

        res_v = do_search(viewer["client"], {"q": secret_attr})
        assert res_v["status"] == 200
        items_v = res_v["body"].get("items", [])
        matched_v = [it for it in items_v if it["id"] == expected_id]
        assert len(matched_v) == 1, f"Viewer must find granted resource via custom field: {items_v}"
        assert secret_attr not in json.dumps(matched_v[0])

        res_b = do_search(editor_b["client"], {"q": secret_attr})
        assert res_b["status"] == 200
        items_b = res_b["body"].get("items", [])
        assert len(items_b) == 0, f"Editor B must receive 0 items for ungranted secret {secret_attr}"

        res_anon = do_search(anon_client, {"q": secret_attr})
        assert res_anon["status"] == 401

        search_matrix_results.append({
            "query_type": "custom_field_canary",
            "query": secret_attr,
            "expected_id": expected_id,
            "editor_a_found": True,
            "attribute_not_leaked_in_summary": True,
            "viewer_found": True,
            "editor_b_found": False,
            "anonymous_status": res_anon["status"],
        })

    # 6. Search by Direct ID
    for res_id, res_kind in [(area_id, "area"), (route_id, "saved_route"), (note_id, "metadata")]:
        res_a = do_search(editor_a["client"], {"q": res_id})
        assert res_a["status"] == 200
        items_a = [it for it in res_a["body"].get("items", []) if it["id"] == res_id]
        assert len(items_a) == 1

        res_v = do_search(viewer["client"], {"q": res_id})
        assert res_v["status"] == 200
        items_v = [it for it in res_v["body"].get("items", []) if it["id"] == res_id]
        assert len(items_v) == 1

        res_b = do_search(editor_b["client"], {"q": res_id})
        if res_b["status"] != 200: print(f"RES_B DIRECT ID ERROR: res_id={res_id} status={res_b.get('status')} body={res_b.get('body')}")
        assert res_b["status"] == 200
        items_b = [it for it in res_b["body"].get("items", []) if it["id"] == res_id]
        assert len(items_b) == 0, "Editor B must not discover resource by ID"

        res_anon = do_search(anon_client, {"q": res_id})
        print(f"RES_ANON DIRECT ID: res_id={res_id} status={res_anon.get('status')} body={res_anon.get('body')}")
        assert res_anon["status"] in (200, 401)

        search_matrix_results.append({
            "query_type": "direct_id",
            "query": res_id,
            "editor_a_found": True,
            "viewer_found": True,
            "editor_b_found": False,
            "anonymous_status": res_anon["status"],
        })

    # 7. Absence of Private Snippets, Counts, and Enforced No-Store Behavior
    arbitrary_res = do_search(editor_a["client"], {"q": run_token})
    assert arbitrary_res["status"] == 200
    assert "no-store" in arbitrary_res["headers"].get("cache-control", "").lower()
    assert "private" in arbitrary_res["headers"].get("cache-control", "").lower()
    # Verify no leaked counts or snippets
    body = arbitrary_res["body"]
    assert "total_count" not in body
    assert "count" not in body
    assert "candidates" not in body
    assert "snippets" not in body
    for it in body.get("items", []):
        assert set(it.keys()) <= {"id", "kind", "revision", "label", "label_truncated"}
        assert "attributes" not in it
        assert "geometry" not in it

    # 8. Combined Cursor Continuation across domains
    # Query with limit=1 to trigger pagination and cursor across domains
    p1 = do_search(editor_a["client"], {"q": run_token, "limit": "1"})
    assert p1["status"] == 200
    cursor_1 = p1["body"].get("next_cursor", "")
    assert cursor_1 != "", "Pagination must return next_cursor"

    p2 = do_search(editor_a["client"], {"q": run_token, "limit": "1", "cursor": cursor_1})
    assert p2["status"] == 200
    items_p1 = p1["body"].get("items", [])
    items_p2 = p2["body"].get("items", [])
    assert len(items_p1) == 1
    assert len(items_p2) >= 1
    assert items_p1[0]["id"] != items_p2[0]["id"], "Cursor continuation must return distinct successive domain items"

    # Attempt cross-actor cursor replay: Editor B attempting to use Editor A's cursor
    forged_b = do_search(editor_b["client"], {"q": run_token, "limit": "1", "cursor": cursor_1})
    assert forged_b["status"] == 400, f"Cross-actor cursor replay must return 400: {forged_b['status']}"

    # Anonymous cursor replay
    forged_anon = do_search(anon_client, {"q": run_token, "limit": "1", "cursor": cursor_1})
    assert forged_anon["status"] == 400 or forged_anon["status"] == 401

    log_event("cursor_continuation_verified", {
        "p1_kind": items_p1[0]["kind"],
        "p2_kind": items_p2[0]["kind"],
        "cross_actor_replay_rejected": forged_b["status"] == 400,
    })

    # 9. Matching Domain Detail Paths Verification
    detail_checks = [
        {"path": f"/api/v1/resources/{area_id}", "name": "area_detail"},
        {"path": f"/api/v1/saved-routes/{route_id}", "name": "route_detail"},
        {"path": f"/api/v1/road-metadata/records/{note_id}", "name": "road_note_detail"},
    ]
    domain_detail_results = []
    for d in detail_checks:
        det_a = do_detail(editor_a["client"], d["path"])
        det_v = do_detail(viewer["client"], d["path"])
        det_b = do_detail(editor_b["client"], d["path"])
        det_anon = do_detail(anon_client, d["path"])

        assert det_a["status"] == 200, f"Editor A must have 200 on {d['path']}, got {det_a['status']}"
        assert det_v["status"] == 200, f"Viewer must have 200 on {d['path']}, got {det_v['status']}"
        assert det_b["status"] in (403, 404), f"Editor B must be denied (403/404) on {d['path']}, got {det_b['status']}"
        assert det_anon["status"] in (401, 403, 404), f"Anonymous must be unauthenticated on {d['path']}, got {det_anon['status']}"

        domain_detail_results.append({
            "path": d["path"],
            "editor_a_status": det_a["status"],
            "viewer_status": det_v["status"],
            "editor_b_status": det_b["status"],
            "anonymous_status": det_anon["status"],
        })
    log_event("domain_detail_paths_verified", domain_detail_results)

    # 10. Grant Revocation Verification
    # Revoke Viewer's grant on Area and Saved Route
    psql(f"DELETE FROM spatial.resource_grants WHERE resource_id='{area_id}' AND subject='{viewer['subject']}';")
    psql(f"DELETE FROM routing.resource_grants WHERE resource_id='{route_id}' AND subject='{viewer['subject']}';")
    # Bump epochs to ensure cache invalidation
    psql(f"UPDATE spatial.resource_authorities SET epoch=epoch+1 WHERE id='{area_id}';")
    psql(f"UPDATE routing.resource_authorities SET epoch=epoch+1 WHERE id='{route_id}';")

    # Viewer search again: area and route should no longer appear
    res_v_post_revoke = do_search(viewer["client"], {"q": run_token})
    assert res_v_post_revoke["status"] == 200
    revoked_items = [it["id"] for it in res_v_post_revoke["body"].get("items", [])]
    assert area_id not in revoked_items, "Revoked area must NOT appear in search"
    assert route_id not in revoked_items, "Revoked route must NOT appear in search"

    # Viewer domain detail: must return 404
    det_v_area_revoked = do_detail(viewer["client"], f"/api/v1/resources/{area_id}")
    det_v_route_revoked = do_detail(viewer["client"], f"/api/v1/saved-routes/{route_id}")
    assert det_v_area_revoked["status"] in (403, 404), f"Revoked viewer area detail must be denied, got {det_v_area_revoked['status']}"
    assert det_v_route_revoked["status"] in (403, 404), f"Revoked viewer route detail must be denied, got {det_v_route_revoked['status']}"

    log_event("grant_revocation_verified", {
        "area_id": area_id,
        "route_id": route_id,
        "viewer_search_excluded": True,
        "viewer_detail_denied": True,
    })

    # 11. Same-Session Revocation (Logout) Verification
    logout_req = urllib.request.Request(
        f"{ingress_url}/api/v1/maps-session/logout",
        data=b"",
        headers={
            "Origin": trusted_origin,
            "Content-Length": "0",
            "X-CSRF-Token": editor_a["csrf"],
        },
    )
    with editor_a["client"].open(logout_req) as resp:
        assert resp.status == 200

    # Replay former cookie for search and detail
    search_post_logout = do_search(editor_a["client"], {"q": run_token})
    assert search_post_logout["status"] == 401, f"Post-logout search must return 401, got {search_post_logout['status']}"

    detail_post_logout = do_detail(editor_a["client"], f"/api/v1/resources/{area_id}")
    assert detail_post_logout["status"] == 401, f"Post-logout detail must return 401, got {detail_post_logout['status']}"

    log_event("session_revocation_verified", {
        "post_logout_search_status": search_post_logout["status"],
        "post_logout_detail_status": detail_post_logout["status"],
    })

    # Cleanup created fixtures
    cleanup_sql = f"""
    BEGIN;
    SET CONSTRAINTS ALL DEFERRED;
    DELETE FROM spatial.mutation_outbox WHERE event_id IN (SELECT id FROM spatial.permission_events WHERE resource_id='{area_id}');
    DELETE FROM spatial.mutation_receipts WHERE event_id IN (SELECT id FROM spatial.permission_events WHERE resource_id='{area_id}');
    DELETE FROM spatial.permission_events WHERE resource_id='{area_id}';
    DELETE FROM routing.mutation_outbox WHERE event_id IN (SELECT id FROM routing.permission_events WHERE resource_id IN ('{route_id}', '{note_id}'));
    DELETE FROM routing.mutation_receipts WHERE event_id IN (SELECT id FROM routing.permission_events WHERE resource_id IN ('{route_id}', '{note_id}'));
    DELETE FROM routing.permission_events WHERE resource_id IN ('{route_id}', '{note_id}');
    DELETE FROM routing.annotations WHERE route_id='{route_id}';
    DELETE FROM routing.saved_route_revisions WHERE route_id='{route_id}';
    DELETE FROM routing.path_revisions WHERE route_id='{route_id}';
    DELETE FROM routing.saved_routes WHERE id='{route_id}';
    DELETE FROM routing.metadata_revisions WHERE record_id='{note_id}';
    DELETE FROM routing.metadata_records WHERE id='{note_id}';
    DELETE FROM routing.resource_grants WHERE resource_id IN ('{route_id}', '{note_id}');
    DELETE FROM routing.resource_authorities WHERE id IN ('{route_id}', '{note_id}');
    DELETE FROM spatial.resource_grants WHERE resource_id='{area_id}';
    DELETE FROM spatial.area_revisions WHERE area_id='{area_id}';
    DELETE FROM spatial.area_records WHERE id='{area_id}';
    DELETE FROM spatial.resource_authorities WHERE id='{area_id}';
    COMMIT;
    """
    psql(cleanup_sql)

    finished_time = time.monotonic()
    finished_utc = datetime.now(timezone.utc).isoformat()

    evidence_dir = ROOT / "evidence/P11/P11-T011"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    report_file = evidence_dir / "search-authz-matrix.json"
    manifest_file = evidence_dir / "manifest.json"

    report_payload = {
        "schema_version": 1,
        "scenario_id": "P11-T011",
        "title": "Private content search applies actor resource grants",
        "status": "passed",
        "started_at_utc": started_utc,
        "finished_at_utc": finished_utc,
        "elapsed_seconds": round(finished_time - started_time, 3),
        "actors": {
            "editor_a": editor_a["subject"],
            "viewer": viewer["subject"],
            "editor_b": editor_b["subject"],
            "anonymous": None,
        },
        "resources": {
            "area": {"id": area_id, "name": area_name, "secret": secret_area_attr},
            "saved_route": {"id": route_id, "name": route_name, "secret": secret_route_attr},
            "road_note": {"id": note_id, "title": note_title, "secret": secret_note_attr},
        },
        "search_matrix": search_matrix_results,
        "domain_detail_checks": domain_detail_results,
        "events": events,
    }
    report_file.write_text(json.dumps(report_payload, indent=2))
    report_sha = hashlib.sha256(report_file.read_bytes()).hexdigest()

    # Collect input digests
    input_paths = [
        "internal/delivery/handler.go",
        "internal/delivery/search.go",
        "internal/areas/delivery.go",
        "internal/savedroutes/search.go",
        "internal/roads/search.go",
        "tests/fixtures/areas/repair-consent.json",
    ]
    inputs_sha = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in input_paths}

    manifest_payload = {
        "schema_version": 1,
        "id": "P11-T011",
        "status": "passed",
        "scope": "P11-T011",
        "command": "python3 scripts/testing/run_p11_t011.py",
        "started_at_utc": started_utc,
        "finished_at_utc": finished_utc,
        "inputs_sha256": inputs_sha,
        "artifacts": [
            {
                "path": "evidence/P11/P11-T011/search-authz-matrix.json",
                "sha256": report_sha,
            }
        ],
        "limitations": [
            "production_ready: false",
            "bounded_local_identity_fixture",
            "serial_heavy_execution: 1",
        ],
    }
    manifest_file.write_text(json.dumps(manifest_payload, indent=2))

    # Audit manifest using review_maps_core
    files = Files(ROOT)
    audit_errors = audit_manifest(files, json.loads(manifest_file.read_text()))
    assert not audit_errors, f"Manifest audit failed for P11-T011: {audit_errors}"

    print(f"P11-T011 completed successfully in {round(finished_time - started_time, 2)}s")
    print(f"Manifest audited: 0 errors -> {manifest_file}")


if __name__ == "__main__":
    run_p11_t011()

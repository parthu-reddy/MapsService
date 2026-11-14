#!/usr/bin/env python3
"""XC-T021 Acceptance Test Runner: Queued job loses its authorizing grant.

Verifies:
1. Job queued while actor has an explicit grant.
2. Grant revoked before execution: execution is denied/aborted (404/403), status/download 404,
   and zero leaked result/artifact in spatial.delivery_jobs.
3. Permitted job executes, producing completed artifact with download 200 for grantee,
   and 404 for ungranted actors.
4. Grant revoked before retrieval: retrieval of completed artifact is immediately denied (404).
5. Epoch bump forces re-authorization: stale completed artifact cannot be downloaded until re-executed.
6. Audit check: spatial.delivery_jobs records actor/job/revision without sensitive metadata.
7. Generates evidence/P15/scenarios/XC-T021/cross-service-trace.json and manifest.json (audited, 0 errors).
"""

import hashlib
import http.cookiejar
import json
import os
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/implementation"))
from review_maps_core import Files, audit_manifest


def run_xc_t021():
    started_time = time.monotonic()
    started_utc = datetime.now(timezone.utc).isoformat()
    events = []

    def log_event(name, payload=None):
        evt = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "elapsed_ms": round((time.monotonic() - started_time) * 1000, 2),
            "event": name,
        }
        if payload is not None:
            evt["payload"] = payload
        events.append(evt)
        print(f"[{evt['elapsed_ms']}ms] {name}")

    def psql(sql, db="maps"):
        cmd = [
            "docker", "exec", "-i", "maps-local-identity-database-1",
            "psql", "-U", "maps_bootstrap", "-d", db, "-t", "-A", "-c", sql
        ]
        res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
        return res.stdout.strip()

    ingress_url = "https://localhost:8443"
    trusted_origin = "https://mailing-saskatchewan-bring-johns.trycloudflare.com"

    ca_file = ROOT / ".tools/caddy_root.crt"
    if not ca_file.exists():
        caddy_ca_bytes = subprocess.check_output(
            ["docker", "exec", "maps-local-identity-proxy-1", "cat", "/data/caddy/pki/authorities/local/root.crt"]
        )
        ca_file.parent.mkdir(parents=True, exist_ok=True)
        ca_file.write_bytes(caddy_ca_bytes)

    import ssl
    ssl_ctx = ssl.create_default_context(cafile=str(ca_file))
    ssl_ctx.check_hostname = False

    def make_client():
        cj = http.cookiejar.CookieJar()
        opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(cj),
            urllib.request.HTTPSHandler(context=ssl_ctx)
        )
        return opener, cj

    def do_request(opener, url, method="GET", data=None, headers=None, retries=5):
        if headers is None:
            headers = {}
        headers.setdefault("Origin", trusted_origin)
        body = None
        if data is not None:
            if isinstance(data, (dict, list)):
                body = json.dumps(data, separators=(',', ':')).encode()
                headers.setdefault("Content-Type", "application/json")
            elif isinstance(data, str):
                body = data.encode()
            elif isinstance(data, bytes):
                body = data
        for attempt in range(retries):
            req = urllib.request.Request(url, data=body, headers=headers, method=method)
            try:
                with opener.open(req) as resp:
                    resp_body = resp.read()
                    try:
                        parsed = json.loads(resp_body.decode())
                    except Exception:
                        parsed = resp_body.decode()
                    return {"status": resp.status, "headers": {k.lower(): v for k, v in resp.headers.items()}, "body": parsed}
            except urllib.error.HTTPError as e:
                resp_body = e.read()
                if e.code == 429 and attempt < retries - 1:
                    time.sleep(0.5 + attempt * 0.5)
                    continue
                try:
                    parsed = json.loads(resp_body.decode())
                except Exception:
                    parsed = resp_body.decode()
                return {"status": e.code, "headers": {k.lower(): v for k, v in e.headers.items()}, "body": parsed}
            except urllib.error.URLError as e:
                if attempt < retries - 1:
                    time.sleep(0.5)
                    continue
                raise
        raise RuntimeError("Failed after retries")

    def login_user(phone, role):
        subprocess.call(["docker", "exec", "maps-local-identity-identity-cache-1", "redis-cli", "--raw", "DEL", "RATELIMIT:MAPS:OTP:GLOBAL"])
        client, jar = make_client()
        init_req = urllib.request.Request(f"{ingress_url}/api/v1/maps-session/session", headers={"Origin": trusted_origin})
        with client.open(init_req) as resp:
            init_data = json.loads(resp.read().decode())
        login_csrf = init_data["csrf"]

        otp_req = urllib.request.Request(
            f"{ingress_url}/api/v1/maps-session/otp",
            data=json.dumps({"phone_number": phone}).encode(),
            headers={
                "Origin": trusted_origin,
                "Content-Type": "application/json",
                "X-CSRF-Token": login_csrf,
            },
        )
        with client.open(otp_req) as resp:
            assert resp.status == 200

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
        with client.open(login_req) as resp:
            assert resp.status == 200

        with client.open(urllib.request.Request(f"{ingress_url}/api/v1/maps-session/session", headers={"Origin": trusted_origin})) as resp:
            sess = json.loads(resp.read().decode())

        assert sess["authenticated"] is True
        subject = sess["subject"]
        csrf = sess["csrf"]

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

    # 1. Authenticate Actors
    log_event("authenticating_actors")
    phone_a = "9000" + str(uuid.uuid4().int)[:6].zfill(6)
    phone_v = "9000" + str(uuid.uuid4().int)[:6].zfill(6)
    phone_b = "9000" + str(uuid.uuid4().int)[:6].zfill(6)
    editor_a = login_user(phone_a, "editor")
    viewer = login_user(phone_v, "viewer")
    editor_b = login_user(phone_b, "editor")
    anon_client, _ = make_client()

    run_token = uuid.uuid4().hex[:8]

    # 2. Setup Area Fixture
    log_event("creating_area_fixture")
    repair_fixture = json.loads((ROOT / "tests/fixtures/areas/repair-consent.json").read_text())
    area_doc = json.loads(repair_fixture["valid_document_json"])
    area_doc["name"] = f"ExportJobArea-{run_token}"
    create_res = do_request(
        editor_a["client"],
        f"{ingress_url}/api/v1/areas",
        method="POST",
        data=area_doc,
        headers={"X-CSRF-Token": editor_a["csrf"], "Idempotency-Key": f"create-area-{run_token}"},
    )
    assert create_res["status"] == 200, f"Area creation must succeed: {create_res}"
    area_id = create_res["body"]["id"]

    # Function to grant / revoke export permissions to viewer
    def grant_viewer_export():
        sql = f"""
        INSERT INTO spatial.resource_grants(resource_id, issuer, subject, permissions)
        VALUES ('{area_id}', 'https://identity.local/maps', '{viewer['subject']}', ARRAY['read', 'export'])
        ON CONFLICT (resource_id, issuer, subject) DO UPDATE SET permissions = ARRAY['read', 'export'];
        """
        psql(sql)

    def revoke_viewer_export():
        sql = f"""
        DELETE FROM spatial.resource_grants
        WHERE resource_id='{area_id}' AND issuer='https://identity.local/maps' AND subject='{viewer['subject']}';
        """
        psql(sql)

    # 3. Timing 1: Job Queued while Allowed, Grant Revoked BEFORE Execution
    log_event("timing1_queue_and_revoke_before_execution")
    grant_viewer_export()

    # Enqueue job while actor has grant
    enqueue1_res = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resources/{area_id}/export-jobs",
        method="POST",
        data="",  # Empty body required
        headers={"X-CSRF-Token": viewer["csrf"], "Idempotency-Key": f"enqueue-1-{run_token}"},
    )
    assert enqueue1_res["status"] == 202, f"Enqueue 1 must return 202: {enqueue1_res}"
    jid1 = enqueue1_res["body"]["id"]
    assert enqueue1_res["body"]["state"] == "queued"
    log_event("job1_enqueued", {"job_id": jid1})

    # Verify GET /api/v1/resource-jobs filters by active person
    list_viewer = do_request(viewer["client"], f"{ingress_url}/api/v1/resource-jobs", method="GET")
    assert list_viewer["status"] == 200, f"Job list for viewer must be 200: {list_viewer}"
    viewer_jobs = list_viewer["body"] if isinstance(list_viewer["body"], list) else list_viewer["body"].get("items", [])
    assert any(job["id"] == jid1 for job in viewer_jobs), "Viewer must see own queued job in list"

    list_editor_b = do_request(editor_b["client"], f"{ingress_url}/api/v1/resource-jobs", method="GET")
    assert list_editor_b["status"] == 200, f"Job list for editor B must be 200: {list_editor_b}"
    b_jobs = list_editor_b["body"] if isinstance(list_editor_b["body"], list) else list_editor_b["body"].get("items", [])
    assert not any(job["id"] == jid1 for job in b_jobs), "Editor B must not see Viewer's job"

    list_anon = do_request(anon_client, f"{ingress_url}/api/v1/resource-jobs", method="GET")
    assert list_anon["status"] in (401, 403, 404), f"Anonymous job list must fail closed, got {list_anon['status']}"

    # Revoke grant before execution
    revoke_viewer_export()
    log_event("job1_grant_revoked")

    # Verify GET /api/v1/resource-jobs excludes revoked job
    list_revoked1 = do_request(viewer["client"], f"{ingress_url}/api/v1/resource-jobs", method="GET")
    assert list_revoked1["status"] == 200
    revoked1_jobs = list_revoked1["body"] if isinstance(list_revoked1["body"], list) else list_revoked1["body"].get("items", [])
    assert not any(job["id"] == jid1 for job in revoked1_jobs), "Revoked job must be excluded from active person list"

    # Run execution after grant revoked -> must be refused / denied (404/403)
    exec1_res = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid1}/execute",
        method="POST",
        data="",  # Empty body required
        headers={"X-CSRF-Token": viewer["csrf"], "Idempotency-Key": f"exec-1-{run_token}"},
    )
    assert exec1_res["status"] in (403, 404), f"Execution of revoked job must fail with 403/404, got {exec1_res['status']}"
    log_event("job1_execution_refused", {"status": exec1_res["status"]})

    # Probe status after revocation -> 404
    status1_res = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid1}",
        method="GET",
    )
    assert status1_res["status"] in (403, 404), f"Status of revoked job must return 404/403, got {status1_res['status']}"

    # Probe download after revocation -> 404
    download1_res = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid1}/download",
        method="GET",
    )
    assert download1_res["status"] in (403, 404), f"Download of revoked job must return 404/403, got {download1_res['status']}"

    # Check search/resources list after revocation -> area_id not visible to viewer
    search_res = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/search/resources?q={run_token}",
        method="GET",
    )
    assert search_res["status"] == 200
    assert len(search_res["body"].get("items", [])) == 0, "Revoked resource must not appear in search results"

    # Database assertion: zero leaked result / artifact
    job1_result_count = int(psql(f"SELECT count(*) FROM spatial.delivery_jobs WHERE id='{jid1}' AND result IS NOT NULL;"))
    assert job1_result_count == 0, f"Revoked job must have NO persisted artifact, found {job1_result_count}"
    log_event("job1_no_leaked_artifact_verified")

    # 4. Timing 2: Permitted Job Produces Artifact, Grant Revoked BEFORE Retrieval
    log_event("timing2_permitted_job_revoked_before_retrieval")
    grant_viewer_export()

    # Enqueue job 2 while allowed
    enqueue2_res = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resources/{area_id}/export-jobs",
        method="POST",
        data="",
        headers={"X-CSRF-Token": viewer["csrf"], "Idempotency-Key": f"enqueue-2-{run_token}"},
    )
    assert enqueue2_res["status"] == 202, f"Enqueue 2 must return 202: {enqueue2_res}"
    jid2 = enqueue2_res["body"]["id"]
    log_event("job2_enqueued", {"job_id": jid2})

    # Status before execution -> 200 queued
    status2_queued = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}",
        method="GET",
    )
    assert status2_queued["status"] == 200 and status2_queued["body"]["state"] == "queued"

    # Download before execution -> 404 (not yet complete)
    download2_incomplete = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}/download",
        method="GET",
    )
    assert download2_incomplete["status"] == 404, "Incomplete job download must be 404"

    # Execute job 2 while grant is active -> 200 complete
    exec2_res = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}/execute",
        method="POST",
        data="",
        headers={"X-CSRF-Token": viewer["csrf"], "Idempotency-Key": f"exec-2-{run_token}"},
    )
    assert exec2_res["status"] == 200, f"Execution must return 200, got {exec2_res}"
    assert exec2_res["body"]["state"] == "complete"
    log_event("job2_executed_complete")

    # Verify status after execution -> 200 complete
    status2_complete = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}",
        method="GET",
    )
    assert status2_complete["status"] == 200 and status2_complete["body"]["state"] == "complete"

    # Verify list shows completed job
    list_exec2 = do_request(viewer["client"], f"{ingress_url}/api/v1/resource-jobs", method="GET")
    assert list_exec2["status"] == 200
    exec2_jobs = list_exec2["body"] if isinstance(list_exec2["body"], list) else list_exec2["body"].get("items", [])
    assert any(job["id"] == jid2 and job.get("state") == "complete" for job in exec2_jobs), "Completed job must appear in list"

    # Download artifact -> 200
    download2_res = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}/download",
        method="GET",
    )
    assert download2_res["status"] == 200, f"Download must succeed: {download2_res}"
    assert download2_res["headers"].get("content-type") == "application/json"
    download_body_str = json.dumps(download2_res["body"])
    assert area_id in download_body_str or "features" in download_body_str or "type" in download_body_str
    log_event("job2_download_success", {"content_type": download2_res["headers"].get("content-type")})

    # Ungranted Editor B probe -> 404
    editor_b_status = do_request(
        editor_b["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}",
        method="GET",
    )
    editor_b_download = do_request(
        editor_b["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}/download",
        method="GET",
    )
    assert editor_b_status["status"] in (403, 404), "Editor B must not access job"
    assert editor_b_download["status"] in (403, 404), "Editor B must not download job artifact"

    # Anonymous probe -> 401/404
    anon_download = do_request(
        anon_client,
        f"{ingress_url}/api/v1/resource-jobs/{jid2}/download",
        method="GET",
    )
    assert anon_download["status"] in (401, 403, 404), "Anonymous must not download job artifact"

    # NOW REVOKE GRANT BEFORE RETRIEVAL
    revoke_viewer_export()
    log_event("job2_grant_revoked_before_subsequent_retrieval")

    # Re-probe download after revocation -> must be 404 (immediate denial of access to completed artifact)
    download2_revoked = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}/download",
        method="GET",
    )
    assert download2_revoked["status"] in (403, 404), f"Download after revocation must be denied with 403/404, got {download2_revoked['status']}"

    # Re-probe status after revocation -> must be 404
    status2_revoked = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}",
        method="GET",
    )
    assert status2_revoked["status"] in (403, 404), f"Status after revocation must be denied with 403/404, got {status2_revoked['status']}"

    # Verify list excludes revoked completed job
    list_revoked2 = do_request(viewer["client"], f"{ingress_url}/api/v1/resource-jobs", method="GET")
    assert list_revoked2["status"] == 200
    revoked2_jobs = list_revoked2["body"] if isinstance(list_revoked2["body"], list) else list_revoked2["body"].get("items", [])
    assert not any(job["id"] == jid2 for job in revoked2_jobs), "Revoked completed job must be excluded from list"
    log_event("job2_retrieval_revocation_verified")

    # 5. Timing 3: Epoch Bump Forces Re-authorization Ordering
    log_event("timing3_epoch_bump_reauthorization")
    grant_viewer_export()

    # Bump epoch of the resource in database
    current_epoch = int(psql(f"SELECT epoch FROM spatial.resource_authorities WHERE id='{area_id}';"))
    new_epoch = current_epoch + 1
    psql(f"UPDATE spatial.resource_authorities SET epoch={new_epoch} WHERE id='{area_id}';")
    log_event("resource_epoch_bumped", {"old_epoch": current_epoch, "new_epoch": new_epoch})

    # Download stale artifact without re-execution -> 404 (because result_epoch != res.Epoch)
    download2_stale_epoch = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}/download",
        method="GET",
    )
    assert download2_stale_epoch["status"] == 404, f"Stale epoch download must be 404, got {download2_stale_epoch['status']}"
    log_event("stale_epoch_download_refused")

    # Re-execute job to update to current epoch
    reexec_res = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}/execute",
        method="POST",
        data="",
        headers={"X-CSRF-Token": viewer["csrf"], "Idempotency-Key": f"reexec-{run_token}"},
    )
    assert reexec_res["status"] == 200, f"Re-execution must succeed: {reexec_res}"
    assert reexec_res["body"]["state"] == "complete"

    # Download updated artifact -> 200
    download2_reauth = do_request(
        viewer["client"],
        f"{ingress_url}/api/v1/resource-jobs/{jid2}/download",
        method="GET",
    )
    assert download2_reauth["status"] == 200, f"Download after re-auth must be 200, got {download2_reauth['status']}"
    log_event("reauthorized_download_success")

    # 6. Audit Trail & Persisted State Verification
    log_event("audit_trail_verification")
    db_job_rows = psql(f"SELECT id, resource_id, issuer, subject, mfa, state, result_epoch FROM spatial.delivery_jobs WHERE id IN ('{jid1}', '{jid2}') ORDER BY id;")
    audit_records = []
    for line in db_job_rows.splitlines():
        parts = line.split("|")
        audit_records.append({
            "id": parts[0],
            "resource_id": parts[1],
            "issuer": parts[2],
            "subject": parts[3],
            "mfa": parts[4],
            "state": parts[5],
            "result_epoch": parts[6] if len(parts) > 6 else None,
        })

    # Confirm audit records contain only safe identifiers without sensitive customer data
    for rec in audit_records:
        assert rec["issuer"] == "https://identity.local/maps"
        assert rec["subject"] == viewer["subject"]
        assert rec["resource_id"] == area_id
        # Ensure no sensitive tokens or query payloads in job row
        assert "password" not in json.dumps(rec)
        assert "csrf" not in json.dumps(rec)

    # 7. Cleanup Fixtures
    log_event("cleaning_up_fixtures")
    cleanup_sql = f"""
    BEGIN;
    SET CONSTRAINTS ALL DEFERRED;
    DELETE FROM spatial.delivery_jobs WHERE id IN ('{jid1}', '{jid2}');
    DELETE FROM spatial.resource_grants WHERE resource_id='{area_id}';
    DELETE FROM spatial.mutation_outbox WHERE event_id IN (SELECT id FROM spatial.permission_events WHERE resource_id='{area_id}');
    DELETE FROM spatial.mutation_receipts WHERE event_id IN (SELECT id FROM spatial.permission_events WHERE resource_id='{area_id}');
    DELETE FROM spatial.permission_events WHERE resource_id='{area_id}';
    DELETE FROM spatial.area_revisions WHERE area_id='{area_id}';
    DELETE FROM spatial.area_records WHERE id='{area_id}';
    DELETE FROM spatial.resource_authorities WHERE id='{area_id}';
    COMMIT;
    """
    psql(cleanup_sql)

    finished_time = time.monotonic()
    finished_utc = datetime.now(timezone.utc).isoformat()

    evidence_dir = ROOT / "evidence/P15/scenarios/XC-T021"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    report_file = evidence_dir / "cross-service-trace.json"
    manifest_file = evidence_dir / "manifest.json"

    report_payload = {
        "schema_version": 1,
        "scenario_id": "XC-T021",
        "title": "Queued job outlives the editor grant",
        "status": "passed",
        "started_at_utc": started_utc,
        "finished_at_utc": finished_utc,
        "elapsed_seconds": round(finished_time - started_time, 3),
        "actors": {
            "editor_a": editor_a["subject"],
            "viewer": viewer["subject"],
            "editor_b": editor_b["subject"],
        },
        "resources": {
            "area_id": area_id,
            "job1_revoked_before_exec": jid1,
            "job2_revoked_before_retrieval": jid2,
        },
        "assertions_verified": {
            "job1_enqueue_while_allowed": True,
            "job1_execution_refused_after_revocation": True,
            "job1_status_and_download_denied": True,
            "job1_zero_persisted_artifact": True,
            "job2_enqueue_and_execute_while_allowed": True,
            "job2_download_success_while_allowed": True,
            "job2_isolation_from_ungranted_actors": True,
            "job2_retrieval_denied_after_revocation": True,
            "epoch_bump_forces_reauthorization": True,
            "reexecution_updates_epoch_and_restores_download": True,
            "audit_trail_safe_identifiers_only": True,
        },
        "audit_records": audit_records,
        "events": events,
    }
    report_file.write_text(json.dumps(report_payload, indent=2))
    report_sha = hashlib.sha256(report_file.read_bytes()).hexdigest()

    input_paths = [
        "internal/delivery/handler.go",
        "internal/delivery/jobs.go",
        "internal/delivery/person_jobs.go",
        "internal/edge/areas.go",
        "internal/access/access.go",
        "tests/fixtures/areas/repair-consent.json",
    ]
    inputs_sha = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in input_paths}

    manifest_payload = {
        "schema_version": 1,
        "id": "XC-T021",
        "status": "passed",
        "scope": "XC-T021",
        "command": "python3 scripts/testing/run_xc_t021.py",
        "started_at_utc": started_utc,
        "finished_at_utc": finished_utc,
        "inputs_sha256": inputs_sha,
        "artifacts": [
            {
                "path": "evidence/P15/scenarios/XC-T021/cross-service-trace.json",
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

    files = Files(ROOT)
    audit_errors = audit_manifest(files, json.loads(manifest_file.read_text()))
    assert not audit_errors, f"Manifest audit failed for XC-T021: {audit_errors}"

    print(f"XC-T021 completed successfully in {round(finished_time - started_time, 2)}s")
    print(f"Manifest audited: 0 errors -> {manifest_file}")


if __name__ == "__main__":
    run_xc_t021()

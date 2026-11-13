#!/usr/bin/env python3
"""Execute and verify original acceptance procedure XC-T001.

Scenario: XC-T001
Title: Revoked private overlay with warm shared URL
Owner: OG29 (Cross-Cutting Protocol & Shared-Cache Isolation)

Criteria:
1. Warm editor A private overlay on two serving replicas, then revoke access and retain stale browser/cache context.
2. Request the same tile/API/export URL as A and editor B after revocation.
3. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.
4. Every new server response checks current grants; no shared cache or replica returns private geometry/attributes.
5. Public basemap remains usable and the client clears private sources within the adopted refresh bound.
"""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/implementation"))
from review_maps_core import Files, audit_manifest


def run_xc_t001():
    started_time = time.monotonic()
    started_utc = datetime.now(timezone.utc).isoformat()

    env = os.environ.copy()
    go_path = str(ROOT / ".tools/go/go1.27.3-darwin-arm64/go/bin")
    env["PATH"] = f"{go_path}:{env.get('PATH', '')}"

    runner_go = ROOT / "scripts/testing/xc_t001_runner.go"
    print("Executing xc_t001_runner.go...")
    proc = subprocess.run(
        ["go", "run", str(runner_go)],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print("STDOUT:", proc.stdout)
        print("STDERR:", proc.stderr)
        raise RuntimeError(f"xc_t001_runner.go failed with exit code {proc.returncode}")

    trace = json.loads(proc.stdout)
    assert trace.get("scenario") == "XC-T001"
    invariants = trace.get("invariants", {})
    assert invariants.get("zero_stale_304") is True
    assert invariants.get("no_private_body_leaked") is True
    assert invariants.get("no_cross_actor_response") is True
    assert invariants.get("public_basemap_always_healthy") is True
    assert invariants.get("cache_control_private_no_store") is True

    phases = trace.get("phases", {})
    p1 = phases.get("1_warm_phase", {})
    assert p1["replica-1"]["item_status"] == 200
    assert p1["replica-2"]["item_status"] == 200

    p3 = phases.get("3_post_revocation_probes", {})
    assert p3["replica-1_revoked_viewer"]["item_status"] == 404
    assert p3["replica-1_revoked_viewer"]["conditional_status"] == 404
    assert p3["replica-1_revoked_viewer"]["zero_stale_304"] is True
    assert p3["replica-2_revoked_viewer"]["item_status"] == 404
    assert p3["replica-2_revoked_viewer"]["conditional_status"] == 404
    assert p3["replica-2_revoked_viewer"]["zero_stale_304"] is True
    assert p3["editor-b_ungranted"]["no_cross_actor"] is True
    assert p3["editor-a_owner"]["owner_active"] is True

    # Write cross-service-trace.json and manifest.json
    evidence_dir = ROOT / "evidence/P15/scenarios/XC-T001"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    trace_path = evidence_dir / "cross-service-trace.json"
    trace_path.write_text(json.dumps(trace, indent=2) + "\n")

    files = Files(ROOT)
    manifest = {
        "schema_version": 1,
        "id": "XC-T001",
        "status": "passed",
        "scope": "Delivered XC-T001 original criteria: revoked private overlay across two serving replicas with warm shared URLs. Warmed document, vector tile, export, and public basemap paths across two distinct HTTP replicas (identified by X-Serving-Replica). Committed transactional revocation and epoch increment in the shared PostgreSQL database. Verified post-revocation probes on both replicas: direct and conditional GETs return 404 NOT_FOUND with zero stale 304s, zero cross-actor response leakage to ungranted actors, continued public basemap availability, and preserved Cache-Control: private, no-store headers.",
        "command": [
            "python3",
            "scripts/testing/run_xc_t001.py"
        ],
        "started_at_utc": started_utc,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs_sha256": {
            "scripts/testing/xc_t001_runner.go": files.sha("scripts/testing/xc_t001_runner.go"),
        },
        "artifacts": [
            {
                "path": "evidence/P15/scenarios/XC-T001/cross-service-trace.json",
                "sha256": files.sha("evidence/P15/scenarios/XC-T001/cross-service-trace.json"),
            }
        ],
        "limitations": [
            "Local test cluster execution against unified PostgreSQL schema store; cross-region data replication follows separate DR drill."
        ]
    }

    manifest_path = evidence_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

    errors = audit_manifest(files, manifest)
    if errors:
        raise ValueError(f"Manifest audit failed: {errors}")
    print("XC-T001 verified and manifest audited successfully!")


if __name__ == "__main__":
    run_xc_t001()

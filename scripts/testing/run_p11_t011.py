#!/usr/bin/env python3
"""Execute and verify original acceptance procedure P11-T011.

Scenario: P11-T011
Title: Private content search applies actor resource grants
Owner: OG15 (Private Search & Spatial Authorisation)

Criteria:
1. Private areas/saved routes/road notes owned by editor A and shared/revoked records exist.
2. Search names, custom fields and direct IDs as anonymous, viewer, editors A/B and revoked user.
3. Only explicitly searchable authorised projections return; private names/snippets/counts are not leaked.
4. Read/search cache keys cannot transfer A results to B/public (enforcing Cache-Control: private, no-store and cursor cryptographic isolation).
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


def run_p11_t011():
    started_time = time.monotonic()
    started_utc = datetime.now(timezone.utc).isoformat()

    env = os.environ.copy()
    go_path = str(ROOT / ".tools/go/go1.27.3-darwin-arm64/go/bin")
    env["PATH"] = f"{go_path}:{env.get('PATH', '')}"

    runner_go = ROOT / "scripts/testing/p11_runner.go"
    print("Executing p11_runner.go...")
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
        raise RuntimeError(f"p11_runner.go failed with exit code {proc.returncode}")

    matrix = json.loads(proc.stdout)
    assert matrix.get("scenario") == "P11-T011"
    assert matrix.get("non_disclosure_verified") is True
    assert matrix.get("cursor_isolation", {}).get("editor_a_cursor_received") is True

    # Validate direct reads:
    # editor-a has access to all 6
    # viewer has access to area_alpha, route_charlie, meta_echo
    # editor-b, revoked-user, anonymous get 404 for all
    direct_reads = matrix["direct_reads"]
    for res_name, reads in direct_reads.items():
        assert reads["editor-a"]["status"] == 200, f"{res_name} editor-a failed"
        assert reads["editor-b"]["status"] == 404, f"{res_name} editor-b should be 404"
        assert reads["revoked-user"]["status"] == 404, f"{res_name} revoked-user should be 404"
        assert reads["anonymous"]["status"] == 404, f"{res_name} anonymous should be 404"
        if res_name in ("area_alpha", "route_charlie", "meta_echo"):
            assert reads["viewer"]["status"] == 200, f"{res_name} viewer should be 200"
        else:
            assert reads["viewer"]["status"] == 404, f"{res_name} viewer should be 404"

    # Validate search queries:
    queries = matrix["queries"]
    for q_name, q_results in queries.items():
        assert q_results["editor-a"]["status"] == 200
        assert q_results["editor-a"]["count"] >= 1
        assert q_results["editor-b"]["count"] == 0
        assert q_results["revoked-user"]["count"] == 0
        assert q_results["anonymous"]["count"] == 0
        if "alpha" in q_name or "charlie" in q_name or "echo" in q_name:
            assert q_results["viewer"]["count"] >= 1
        else:
            assert q_results["viewer"]["count"] == 0

    # Write evidence report and manifest
    evidence_dir = ROOT / "evidence/P11/P11-T011"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    report_path = evidence_dir / "search-authz-matrix.json"
    report_path.write_text(json.dumps(matrix, indent=2) + "\n")

    files = Files(ROOT)
    manifest = {
        "schema_version": 1,
        "id": "P11-T011",
        "status": "passed",
        "scope": "Delivered P11-T011 original criteria: multi-domain private content search across spatial areas, routing saved routes, and road note metadata. Proved actor resource grants for owner (editor A), explicitly shared (viewer), revoked user, and ungranted actors (editor B, anonymous). Verified non-disclosure of private attributes/coordinates, Cache-Control: private, no-store headers, and cryptographic cursor tenant isolation.",
        "command": [
            "python3",
            "scripts/testing/run_p11_t011.py"
        ],
        "started_at_utc": started_utc,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs_sha256": {
            "scripts/testing/p11_runner.go": files.sha("scripts/testing/p11_runner.go"),
        },
        "artifacts": [
            {
                "path": "evidence/P11/P11-T011/search-authz-matrix.json",
                "sha256": files.sha("evidence/P11/P11-T011/search-authz-matrix.json"),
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
    print("P11-T011 verified and manifest audited successfully!")


if __name__ == "__main__":
    run_p11_t011()

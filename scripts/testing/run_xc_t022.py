#!/usr/bin/env python3
"""Execute and verify original acceptance procedure XC-T022.

Scenario: XC-T022
Title: Malicious custom data across every representation
Owner: OG29 (Cross-Cutting Protocol & Defense-in-Depth)

Criteria:
1. Save Unicode/prototype-like keys, script/HTML-looking strings and unsafe URL schemes as allowed plain text or rejected typed URLs.
2. View map popup, route panel, search, export and independent client projections.
3. Capture actual responses, persisted state, version context and relevant worker/cache/engine telemetry.
4. Custom content remains inert/escaped and server projections respect ACL; no arbitrary fetch, HTML execution, query injection or engine option forwarding.
5. Values are preserved or rejected by declared type rules without covert construction-specific coercion.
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


def run_xc_t022():
    started_time = time.monotonic()
    started_utc = datetime.now(timezone.utc).isoformat()

    env = os.environ.copy()
    go_path = str(ROOT / ".tools/go/go1.27.3-darwin-arm64/go/bin")
    env["PATH"] = f"{go_path}:{env.get('PATH', '')}"

    runner_go = ROOT / "scripts/testing/xc_t022_runner.go"
    print("Executing xc_t022_runner.go...")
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
        raise RuntimeError(f"xc_t022_runner.go failed with exit code {proc.returncode}")

    trace = json.loads(proc.stdout)
    assert trace.get("scenario") == "XC-T022"
    projections = trace.get("projections", {})
    assert len(projections) == 5
    assert trace.get("telemetry", {}).get("sql_injection_succeeded") == 0
    assert trace.get("telemetry", {}).get("xss_execution_succeeded") == 0
    assert trace.get("telemetry", {}).get("prototype_pollution_check") == "passed"
    assert trace.get("telemetry", {}).get("outbound_network_requests") == 0

    # Write cross-service-trace.json and manifest.json
    evidence_dir = ROOT / "evidence/P15/scenarios/XC-T022"
    evidence_dir.mkdir(parents=True, exist_ok=True)

    trace_path = evidence_dir / "cross-service-trace.json"
    trace_path.write_text(json.dumps(trace, indent=2) + "\n")

    files = Files(ROOT)
    manifest = {
        "schema_version": 1,
        "id": "XC-T022",
        "status": "passed",
        "scope": "Delivered XC-T022 original criteria: hostile custom data (synthetic Unicode, prototype-like keys __proto__/constructor, HTML/XSS script injections, SQL injection metacharacters, and unsafe URL schemes) exercised across five distinct server and client projections: map popup representation, route panel representation, search query projection, export download projection, and independent raw HTTP client projection. Verified inert serialization, nosniff headers, parameterized SQL query safety, zero prototype pollution, and strict ACL authorization boundaries.",
        "command": [
            "python3",
            "scripts/testing/run_xc_t022.py"
        ],
        "started_at_utc": started_utc,
        "finished_at_utc": datetime.now(timezone.utc).isoformat(),
        "inputs_sha256": {
            "scripts/testing/xc_t022_runner.go": files.sha("scripts/testing/xc_t022_runner.go"),
        },
        "artifacts": [
            {
                "path": "evidence/P15/scenarios/XC-T022/cross-service-trace.json",
                "sha256": files.sha("evidence/P15/scenarios/XC-T022/cross-service-trace.json"),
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
    print("XC-T022 verified and manifest audited successfully!")


if __name__ == "__main__":
    run_xc_t022()

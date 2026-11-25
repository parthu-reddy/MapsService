#!/usr/bin/env python3
"""Write canonical acceptance receipts from one completed final runtime run.

Reads runtime-summary.json and each scenario report it names, refuses anything
that is not a passed, production_ready=false report from that run, and writes
evidence/<phase>/scenarios/<id>/next-java-combined-runtime/{observations,manifest}.json
with the input and artifact digests that review_maps_core.audit_manifest checks.
It never edits ledger status; the ledger is reconciled separately.
"""
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/next-java-combined-runtime"
BATCH = "next-java-combined-runtime"
PHASE = {"P05-T022": "P05", "P05-T028": "P05", "P10-T023": "P10", "P15-T003": "P15", "XC-T010": "P15", "XC-T013": "P15"}
INPUTS = [
    "execution/maps-priority/next-java-combined-runtime/harness/runtime.py",
    "execution/maps-priority/next-java-combined-runtime/harness/stack.py",
    "execution/maps-priority/next-java-combined-runtime/runtime.json",
    "internal/edge/areas.go",
    "internal/edge/routing.go",
    "internal/edge/handler.go",
    "internal/delivery/grants.go",
    "internal/identity/java_relay.go",
    "internal/identity/java_store.go",
    "internal/identity/fixture_credential_test.go",
    "internal/metadata/http.go",
    "internal/metadata/lifecycle.go",
    "internal/access/access.go",
    "internal/mapassets/assets.go",
    "cmd/maps-edge/main.go",
]
LIMITATIONS = [
    "Owned synthetic inputs on one local Caddy, Java IdentityService, Java ApiGateway, Go edge and PostGIS composition; not production readiness.",
    "Forged and expired credentials come from the owned-fixture tool internal/identity/fixture_credential_test.go, which re-signs a live relay's claims with one targeted change; IdentityService does not issue them.",
    "Key rotation is a configuration change plus IdentityService restart; the identity outage is a docker pause of the owned identity container, not a host or network partition.",
    "The owned gateway raises MAPS_GATEWAY_SIGN_IN_CLIENT_RPH to 600 because every harness actor signs in from one proxy address; production keeps 30.",
]


def sha(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


def main():
    summary_path = OUT / "runtime-summary.json"
    summary = json.loads(summary_path.read_text())
    assert summary["production_ready"] is False
    run = summary["started_at"].replace(":", "").replace("-", "")
    final = OUT / f"final-{run}"
    final.mkdir(exist_ok=True)
    shutil.copyfile(summary_path, final / "runtime-summary.json")
    runtime = json.loads((OUT / "runtime.json").read_text())
    written = []
    for scenario, entry in sorted(summary["scenarios"].items()):
        report_path = ROOT / entry["receipt"]
        report = json.loads(report_path.read_text())
        assert report["scenario"] == scenario and report["production_ready"] is False
        shutil.copyfile(report_path, final / report_path.name)
        if not (entry["passed"] and report["passed"]):
            continue
        base = Path("evidence") / PHASE[scenario] / "scenarios" / scenario / BATCH
        (ROOT / base).mkdir(parents=True, exist_ok=True)
        observations = base / "observations.json"
        shutil.copyfile(report_path, ROOT / observations)
        manifest = {
            "schema_version": 1,
            "id": scenario,
            "status": "passed",
            "scope": f"Original procedure passed on the owned synthetic Caddy, Java IdentityService {runtime['java_heads']['IdentityService'][:7]}, Java ApiGateway {runtime['java_heads']['ApiGateway'][:7]}, Go edge and PostGIS composition. The Maps source under test is pinned by inputs_sha256 (built from a local pre-commit tree on main 6e092d4).",
            "command": ["python3", "execution/maps-priority/next-java-combined-runtime/harness/runtime.py"],
            "started_at_utc": summary["started_at"].replace("Z", "+00:00"),
            "finished_at_utc": summary["completed_at"].replace("Z", "+00:00"),
            "inputs_sha256": {path: sha(path) for path in INPUTS},
            "artifacts": [
                {"path": str(observations), "sha256": sha(observations)},
                {"path": str((final / "runtime-summary.json").relative_to(ROOT)), "sha256": sha((final / "runtime-summary.json").relative_to(ROOT))},
            ],
            "limitations": LIMITATIONS,
        }
        (ROOT / base / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
        written.append(str(base / "manifest.json"))
    print(json.dumps({"final_run": str(final.relative_to(ROOT)), "receipts": written}, indent=2))


if __name__ == "__main__":
    sys.exit(main())

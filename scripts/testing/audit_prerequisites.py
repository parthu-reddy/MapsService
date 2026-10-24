#!/usr/bin/env python3
"""Audit selected canonical proof bytes; owners still decide coverage and reuse."""
import argparse
import datetime as dt
import importlib.util
import json
from pathlib import Path
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
VERIFIERS = ["scripts/testing/audit_prerequisites.py", "scripts/implementation/review_maps_core.py"]
spec = importlib.util.spec_from_file_location("prerequisite_proof_verifier", ROOT / VERIFIERS[1])
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)


class ObservedFiles(verifier.Files):
    """Reuse the existing stat-keyed streaming hash cache across selected proofs."""
    def __init__(self, root):
        super().__init__(root)
        self.observed = {}
        self.hash_requests = 0

    def path(self, name):
        if not isinstance(name, str) or not name or Path(name).is_absolute() or ".." in Path(name).parts:
            raise ValueError("Expected project-relative path: " + str(name))
        return super().path(name)

    def sha(self, name):
        self.hash_requests += 1
        digest = super().sha(name)
        previous = self.observed.setdefault(name, digest)
        if digest != previous:
            raise ValueError("File changed during audit: " + name)
        return digest

    def stable_errors(self):
        errors = []
        for name in list(self.observed):
            try:
                self.sha(name)
            except (OSError, ValueError) as exc:
                errors.append(str(exc))
        return errors


def shape_errors(manifest):
    """Type guards for the existing canonical verifier, never infer run schemas."""
    if not isinstance(manifest, dict):
        return ["Expected canonical manifest object"]
    issues = []
    for field in ["id", "scope"]:
        if not isinstance(manifest.get(field), str) or not manifest[field].strip():
            issues.append("Invalid " + field)
    command = manifest.get("command")
    if not isinstance(command, list) or not command or any(not isinstance(v, str) or not v.strip() for v in command):
        issues.append("Invalid canonical command")
    limits = manifest.get("limitations")
    if not isinstance(limits, list) or any(not isinstance(v, str) for v in limits):
        issues.append("Invalid limitations")
    inputs, artifacts = manifest.get("inputs_sha256"), manifest.get("artifacts")
    if not isinstance(inputs, dict) or not inputs or not isinstance(artifacts, list) or not artifacts:
        return issues + ["Missing canonical input or artifact closure"]
    pairs = list(inputs.items())
    for artifact in artifacts:
        if not isinstance(artifact, dict) or set(artifact) != {"path", "sha256"}:
            issues.append("Invalid artifact entry")
        else:
            pairs.append((artifact["path"], artifact["sha256"]))
    for name, digest in pairs:
        if not isinstance(name, str) or not isinstance(digest, str) or not re.fullmatch(r"[a-f0-9]{64}", digest):
            issues.append("Invalid path/digest pair")
    return issues


def audit_selected(files, names):
    rows = []
    seen = set()
    for name in names:
        row = {"path": name, "declared_integrity": "failed", "errors": []}
        rows.append(row)
        try:
            path = files.path(name)
            if not path.is_relative_to(files.root / "evidence"):
                raise ValueError("Select a canonical manifest inside evidence/: " + name)
            if path in seen:
                raise ValueError("Duplicate selected manifest: " + name)
            seen.add(path)
            row["sha256"] = files.sha(name)
            raw = path.read_bytes()
            if verifier.hashlib.sha256(raw).hexdigest() != row["sha256"]:
                raise ValueError("Manifest changed while reading: " + name)
            manifest = json.loads(raw)
            row["errors"] = shape_errors(manifest)
            if row["errors"]:
                continue
            row.update(id=manifest["id"], original_status=manifest.get("status"),
                       scope=manifest["scope"], limitations=manifest["limitations"],
                       command=manifest["command"], inputs=len(manifest["inputs_sha256"]),
                       artifacts=len(manifest["artifacts"]),
                       recorded_interval={k: manifest.get(k) for k in ["started_at_utc", "finished_at_utc"]})
            row["errors"] = verifier.audit_manifest(files, manifest)
            if not row["errors"]:
                row["declared_integrity"] = "passed"
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
            row["errors"].append(type(exc).__name__ + ": " + str(exc))
    errors = files.stable_errors()
    if not rows:
        errors.append("No canonical manifests selected")
    return {
        "status": "failed" if errors or any(r["errors"] for r in rows) else "passed",
        "kind": "prerequisite_declared_integrity_audit", "acceptance": False,
        "automatic_reuse": False, "test_commands_executed": 0,
        "scope": "Current declared bytes only. Coverage, complete input/toolchain closure, environment, fixture isolation and required gates need owner review before reuse. No product test result is rerun or promoted.",
        "manifests": rows, "errors": errors,
        "inputs_sha256": dict(files.observed),
        "hashing": {"requests_including_final_stability_check": files.hash_requests,
                    "unique_file_versions_hashed": len(files.cache),
                    "unique_declared_paths": len(files.observed)},
    }


def main(argv=None, root=ROOT):
    root = root.resolve()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", nargs="+", help="Project-relative canonical manifest path (not a raw run report)")
    parser.add_argument("--output", help="New directory inside evidence/; existing directories are never overwritten")
    args = parser.parse_args(argv)
    started = dt.datetime.now(dt.timezone.utc)
    output = Path(args.output) if args.output else Path("evidence/P03/prerequisite-audits") / started.strftime("%Y%m%dT%H%M%S.%fZ")
    output = (root / output).resolve()
    if not output.is_relative_to((root / "evidence").resolve()):
        parser.error("--output must be inside evidence/")
    # Reserve before reading anything: preserve each attempt, including failures.
    output.mkdir(parents=True, exist_ok=False)
    clock = time.monotonic()
    files = ObservedFiles(root)
    try:
        for name in VERIFIERS:
            files.sha(name)
        report = audit_selected(files, args.manifest)
    except (OSError, ValueError) as exc:
        report = {"status": "failed", "errors": [str(exc)], "acceptance": False,
                  "automatic_reuse": False, "test_commands_executed": 0, "inputs_sha256": files.observed}
    report.update(started_at_utc=started.isoformat(), finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  duration_seconds=round(time.monotonic() - clock, 3),
                  command=[sys.executable, VERIFIERS[0], *(argv if argv is not None else sys.argv[1:])])
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "evidence": str((output / "report.json").relative_to(root)),
                      "duration_seconds": report["duration_seconds"],
                      "manifests": [{"path": r["path"], "declared_integrity": r["declared_integrity"], "errors": len(r["errors"])}
                                    for r in report.get("manifests", [])], "errors": report["errors"]}, indent=2))
    return int(report["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main())

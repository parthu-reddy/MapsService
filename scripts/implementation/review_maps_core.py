#!/usr/bin/env python3
"""Audit a recorded maps-core review; this does not execute product acceptance."""

import argparse
from collections import Counter
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
SPEC = "docs/implementation-plan/maps-core-review.v1.json"
TRACKER = "docs/implementation-plan/PLAN-TRACKER.json"
VERIFIED = {"passed", "locally_verified", "implementation_complete", "staging_accepted", "production_validated"}
DISPOSITIONS = {"bounded_slice_verified", "implementation_open", "source_gated", "dependency_gated"}


def supported(row):
    return row.get("status") in VERIFIED or row.get("maps_implementation", {}).get("status") == "verified"


def record_errors(group, record, manifest):
    # Work-package records mirror the closure. Legacy scenario records retain
    # only the canonical evidence path/run ID; their manifest remains mandatory.
    if group == "work_packages" or "input_sha256" in record:
        if record.get("input_sha256") != manifest["inputs_sha256"]:
            return ["Execution input closure mismatch"]
    return []


def review_errors(tracker, state, spec):
    errors = []
    policy = tracker["maps_first_execution"]
    expected = policy["maps_core"]["work_package_ids"]
    rows = spec["work_packages"]
    actual = [r["id"] for r in rows]
    if len(actual) != len(set(actual)) or set(actual) != set(expected):
        errors.append("Review must cover every maps work package exactly once")
    if spec.get("maps_stage_complete") is not False or spec.get("unlock_identity") is not False:
        errors.append("This incomplete implementation review cannot unlock identity")
    if policy["active_stage"] != "maps_core" or state["execution_priority"]["active_stage"] != "maps_core":
        errors.append("Maps stage changed without completed implementation")
    packages = {w["id"]: w for w in tracker["work_packages"]}
    for row in rows:
        wid = row["id"]
        if wid not in packages:
            continue
        if row.get("disposition") not in DISPOSITIONS:
            errors.append(wid + ": unknown disposition")
        if not row.get("remaining_maps_work") or not row.get("source_paths"):
            errors.append(wid + ": missing remaining-work assessment or source basis")
        if row.get("disposition") in {"bounded_slice_verified", "implementation_open"}:
            if not supported(state["work_packages"].get(wid, {})):
                errors.append(wid + ": claimed slice lacks recorded scoped proof")
    selected = spec["next_work"]["work_package_id"]
    by_id = {r["id"]: r for r in rows}
    if selected not in by_id or by_id[selected]["disposition"] != "implementation_open":
        errors.append("Next work must address recorded unfinished maps implementation")
    if selected in packages:
        deps = policy["maps_core"]["implementation_dependency_overrides"].get(selected, packages[selected]["dependencies"])
        if deps != spec["next_work"]["prerequisites"]:
            errors.append("Next work prerequisites differ from the current maps graph")
        for dep in deps:
            if not supported(state["work_packages"].get(dep, {})):
                errors.append("Next work prerequisite lacks verified maps evidence: " + dep)
    return errors


class Files:
    def __init__(self, root):
        self.root = root.resolve()
        self.cache = {}
        self.archive = None

    def path(self, name):
        path = (self.root / name).resolve()
        path.relative_to(self.root)
        if not path.is_file() and Path(name).parts and Path(name).parts[0] == 'evidence':
            # Only explicitly catalogued evidence may live on the user's
            # registered external archive. Arbitrary symlinks still fail the
            # confinement check above; callers verify original SHA-256 values.
            if self.archive is None:
                import importlib.util
                spec = importlib.util.spec_from_file_location('maps_evidence_archive', Path(__file__).resolve().parents[1] / 'maintenance/evidence_archive.py')
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                self.archive = module.Catalogue(self.root)
            archived = self.archive.resolve(name)
            if archived is not None:
                return archived
        if not path.is_file():
            raise ValueError("Missing file: " + str(name))
        return path

    def sha(self, name):
        path = self.path(name)
        before = path.stat()
        key = (path, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
        if key not in self.cache:
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            after = path.stat()
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                raise ValueError("File changed while hashing: " + str(name))
            self.cache[key] = digest
        return self.cache[key]


def audit_manifest(files, manifest):
    """Check canonical schema/status and every declared input/artifact digest."""
    required = {"schema_version", "id", "status", "scope", "command", "started_at_utc", "finished_at_utc", "inputs_sha256", "artifacts", "limitations"}
    errors = []
    if set(manifest) != required or type(manifest.get("schema_version")) is not int or manifest["schema_version"] != 1:
        return ["Manifest schema fields/version invalid"]
    if manifest["status"] != "passed" or not manifest["scope"] or not manifest["command"]:
        errors.append("Missing passed scoped invocation")
    if not manifest["inputs_sha256"] or not manifest["artifacts"]:
        errors.append("Missing input or artifact closure")
    try:
        start, finish = [dt.datetime.fromisoformat(manifest[k].replace("Z", "+00:00")) for k in ["started_at_utc", "finished_at_utc"]]
        if start.utcoffset() != dt.timedelta(0) or finish.utcoffset() != dt.timedelta(0) or finish < start:
            errors.append("Invalid UTC evidence interval")
    except (TypeError, ValueError, AttributeError):
        errors.append("Invalid UTC evidence interval")
    pairs = list(manifest["inputs_sha256"].items())
    for artifact in manifest["artifacts"]:
        if not isinstance(artifact, dict) or set(artifact) != {"path", "sha256"}:
            errors.append("Invalid artifact entry")
        else:
            pairs.append((artifact["path"], artifact["sha256"]))
    for name, expected in pairs:
        try:
            if files.sha(name) != expected:
                errors.append("Digest mismatch: " + name)
        except (OSError, ValueError, TypeError) as exc:
            errors.append(str(exc))
    return errors


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n")


def run(baseline, out):
    write(out / "report.json", {"status": "running", "maps_stage_complete": False, "unlock_identity": False})
    errors = []
    files = Files(ROOT)
    inputs = {}

    def read(name):
        inputs[name] = files.sha(name)
        return json.loads(files.path(name).read_text())

    tracker, state, cp, spec = [read(n) for n in [TRACKER, "execution/STATE.json", "execution/CHECKPOINT.json", SPEC]]
    errors.extend(review_errors(tracker, state, spec))
    packages = {w["id"]: w for w in tracker["work_packages"]}
    owners = {u["id"]: u for u in tracker["implementation_units"]}
    results, proofs, owner_paths = [], {}, set()
    # Audit all recorded accepted/scoped proofs, including prerequisites outside
    # maps_core. These are current byte checks, never fresh product executions.
    for group in ["work_packages", "scenarios"]:
        for wid, record in state[group].items():
            if not supported(record):
                continue
            name = record.get("evidence_path")
            if not name:
                errors.append(wid + ": missing evidence path")
                continue
            try:
                manifest = read(name)
                issues = audit_manifest(files, manifest)
                if manifest["id"] != wid:
                    issues.append("Manifest ID mismatch")
                issues.extend(record_errors(group, record, manifest))
                errors.extend(wid + ": " + issue for issue in issues)
                proofs[wid] = {"path": name, "sha256": inputs[name], "inputs": len(manifest["inputs_sha256"]), "artifacts": len(manifest["artifacts"]), "scope": manifest["scope"], "integrity": "failed" if issues else "passed"}
            except (OSError, ValueError, TypeError, KeyError) as exc:
                errors.append(wid + ": " + str(exc))
            if len(proofs) % 25 == 0:
                print(json.dumps({"proofs_audited": len(proofs)}), flush=True)
    for row in spec["work_packages"]:
        w = packages[row["id"]]
        owner = owners[w["implementation_unit_id"]]
        for file in ["plan.md", "checklist.md", "validation.md", "implementation.md"]:
            name = str(Path(owner["directory"]) / file)
            if file == "implementation.md" and not (ROOT / name).exists() and row["disposition"] in {"source_gated", "dependency_gated"}:
                continue
            owner_paths.add(name)
        for name in row["source_paths"]:
            inputs[name] = files.sha(name)
        results.append({**row, "owner": owner["id"], "tracker_status": w["status"], "deliverable": w["deliverable"], "acceptance": w["acceptance"], "original_dependencies": w["dependencies"], "maps_dependencies": tracker["maps_first_execution"]["maps_core"]["implementation_dependency_overrides"].get(w["id"], w["dependencies"]), "evidence": proofs.get(w["id"]), "owner_path": owner["directory"]})
    observations = []
    for anchor in spec["source_observations"]:
        name, needle = anchor["path"], anchor["contains"]
        inputs[name] = files.sha(name)
        matches = [i for i, line in enumerate(files.path(name).read_text().splitlines(), 1) if needle in line]
        if not matches:
            errors.append("Source observation drift: " + name + " / " + needle)
        observations.append({**anchor, "matching_lines": matches, "sha256": inputs[name]})
    for name in sorted(owner_paths | {"AGENTS.md", "docs/development/COMMON-PITFALLS.md", "docs/testing/AUTOMATION.md", "docs/implementation-plan/13-MAPS-FIRST-EXECUTION.md", "docs/implementation-plan/14-MAPS-COMPLETION-REVIEW.md", "scripts/implementation/review_maps_core.py", "tests/contract/test_maps_core_review.py"}):
        inputs[name] = files.sha(name)
    before = json.loads((baseline / "baseline.json").read_text())
    inputs[str((baseline / "baseline.json").relative_to(ROOT))] = files.sha(baseline / "baseline.json")
    for snapshot in (baseline / "before").rglob("*.snapshot"):
        inputs[str(snapshot.relative_to(ROOT))] = files.sha(snapshot)
    prior_state = json.loads((baseline / "before/execution/STATE.json.snapshot").read_text())
    prior_cp = json.loads((baseline / "before/execution/CHECKPOINT.json.snapshot").read_text())
    prior_tracker = json.loads((baseline / "before/docs/implementation-plan/PLAN-TRACKER.json.snapshot").read_text())
    preservation = {
        "baseline_snapshots": all(files.sha(baseline / "before" / (n + ".snapshot")) == h for n, h in before["inputs_sha256"].items()),
        "original_sources": all(files.sha(n) == before["inputs_sha256"][n] for n in ["Self-Hosted Maps Server Prompt.md", "maps-deep-research-report.md"]),
        "scenario_records": state["scenarios"] == prior_state["scenarios"],
        "active_release": cp["active_release"] == prior_cp["active_release"],
        "active_resources": cp["active_resources"] == prior_cp["active_resources"],
        "work_package_records": state["work_packages"] == prior_state["work_packages"],
        "tracker_dependencies_and_statuses": tracker["work_packages"] == prior_tracker["work_packages"],
        "protected_source_uploads_and_supplement": all(files.sha(n) == h for n, h in before["protected_sha256"].items()),
        "identity_deferred": tracker["maps_first_execution"]["identity_and_sessions"]["status"] == "deferred_until_maps_core_complete",
    }
    selected = spec["next_work"]["work_package_id"]
    if cp["current_task_id"] != selected or state["current_work_package_id"] != selected or state["active_unit_id"] != spec["next_work"]["unit_id"]:
        errors.append("Current checkpoint differs from selected next maps work")
    if not all(preservation.values()):
        errors.append("Preservation failed: " + str([n for n, ok in preservation.items() if not ok]))
    for name, digest in inputs.items():
        if files.sha(name) != digest:
            errors.append("Review input changed: " + name)
    counts = dict(Counter(r["disposition"] for r in results))
    report = {"status": "failed" if errors else "passed", "scope": "Maps completion document/source/evidence review only. No product/native/browser acceptance is executed or promoted.", "started_at_utc": before["started_at_utc"], "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "command": [sys.executable, *sys.argv], "errors": errors, "maps_stage_complete": False, "unlock_identity": False, "production_ready": False, "work_package_count": len(results), "dispositions": counts, "canonical_proof_count": len(proofs), "unique_files_hashed": len(files.cache), "inputs_sha256": inputs, "preserved": preservation, "next_work": spec["next_work"], "work_packages": results, "source_observations": observations, "prerequisite_proofs": {n: proofs.get(n) for n in spec["next_work"]["prerequisites"]}, "review_limitations": spec["limitations"]}
    write(out / "report.json", report)
    lines = ["# Maps core completion review", "", "**Maps implementation remains unfinished. Identity stays deferred.**", "", f"Reviewed {len(results)} work packages; checked {len(proofs)} canonical proof closures against current bytes. This is evidence integrity and a sourced implementation review, not a fresh acceptance run.", "", "| Work | Disposition | Remaining maps work | Evidence |", "| --- | --- | --- | --- |"]
    for row in results:
        evidence = row["evidence"]
        link = f"[{row['id']}]({(ROOT / evidence['path']).as_posix()})" if evidence else "No scoped proof; gated"
        lines.append(f"| {row['id']} / {row['owner']} | {row['disposition']} | {row['remaining_maps_work']} | {link} |")
    lines += ["", "Every row's owner documents, current source paths, original/maps dependencies and exact canonical proof hash are in report.json. A bounded_slice_verified row retains external and deferred acceptance; it is not whole-package completion.", "", "Next: " + spec["next_work"]["scope"], "", *spec["limitations"]]
    (out / "report.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"status": report["status"], "evidence": str((out / "report.json").relative_to(ROOT)), "work_packages": len(results), "proofs": len(proofs), "errors": errors}, indent=2), flush=True)
    return bool(errors)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    baseline, out = args.baseline.resolve(), args.output.resolve()
    baseline.relative_to(ROOT)
    out.relative_to(ROOT)
    # Refuse existing output before entering the error handler, so a bad rerun
    # cannot overwrite any prior success or failure.
    out.mkdir(parents=True, exist_ok=False)
    try:
        return run(baseline, out)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        write(out / "report.json", {"status": "failed", "command": [sys.executable, *sys.argv], "errors": [type(exc).__name__ + ": " + str(exc)], "maps_stage_complete": False, "unlock_identity": False})
        return 1


if __name__ == "__main__":
    sys.exit(main())

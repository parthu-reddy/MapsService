"""Selected-proof CLI contracts; canonical hashing semantics stay in their owner."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("prerequisite_audit", ROOT / "scripts/testing/audit_prerequisites.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


class PrerequisiteAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "evidence").mkdir()
        (self.root / "source.snapshot").write_bytes(b"unchanged owned fixture source")
        (self.root / "evidence/result.stdout").write_bytes(b"actual retained result")
        self.manifest = {
            "schema_version": 1, "id": "P03-W05", "status": "passed",
            "scope": "Tiny isolated engineering result", "command": ["owned-fixture-probe"],
            "started_at_utc": "2026-10-23T00:00:00Z", "finished_at_utc": "2026-10-23T00:00:01Z",
            "inputs_sha256": {"source.snapshot": self.digest("source.snapshot")},
            "artifacts": [{"path": "evidence/result.stdout", "sha256": self.digest("evidence/result.stdout")}],
            "limitations": ["No production or full acceptance"],
        }
        self.first = self.write("first", self.manifest)

    def digest(self, name):
        return hashlib.sha256((self.root / name).read_bytes()).hexdigest()

    def write(self, name, value):
        path = "evidence/" + name + ".json"
        (self.root / path).write_text(json.dumps(value))
        return path

    def run_audit(self, names):
        return audit.audit_selected(audit.ObservedFiles(self.root), names)

    def test_selected_proofs_preserve_scope_and_hash_shared_unchanged_bytes_once(self):
        second = self.write("second", {**self.manifest, "id": "P02-W01", "scope": "Separate narrow result"})
        before = {name: self.digest(name) for name in [self.first, second, "source.snapshot", "evidence/result.stdout"]}
        with mock.patch.object(audit.verifier.hashlib, "file_digest", wraps=hashlib.file_digest) as hashing:
            result = self.run_audit([self.first, second])
        self.assertEqual("passed", result["status"])
        self.assertEqual(4, hashing.call_count, "Two manifests and two shared files should each be hashed once")
        self.assertEqual(4, result["hashing"]["unique_file_versions_hashed"])
        self.assertGreater(result["hashing"]["requests_including_final_stability_check"], 4)
        self.assertFalse(result["acceptance"])
        self.assertFalse(result["automatic_reuse"])
        self.assertEqual(0, result["test_commands_executed"])
        self.assertEqual(before, result["inputs_sha256"])
        self.assertEqual([self.manifest["scope"], "Separate narrow result"], [r["scope"] for r in result["manifests"]])
        self.assertEqual(self.manifest["limitations"], result["manifests"][0]["limitations"])
        self.assertEqual(self.manifest["command"], result["manifests"][0]["command"])
        self.assertEqual(before, {name: self.digest(name) for name in before})

    def test_stale_input_and_changed_artifact_are_both_reported_without_skipping_other_proofs(self):
        (self.root / "source.snapshot").write_bytes(b"changed source")
        (self.root / "evidence/result.stdout").write_bytes(b"changed result")
        result = self.run_audit([self.first, "evidence/absent.json"])
        self.assertEqual("failed", result["status"])
        self.assertEqual(2, len(result["manifests"]))
        self.assertEqual(["Digest mismatch: source.snapshot", "Digest mismatch: evidence/result.stdout"],
                         result["manifests"][0]["errors"])
        self.assertIn("Missing file", result["manifests"][1]["errors"][0])

    def test_raw_run_reports_malformed_types_and_failed_canonical_proofs_cannot_pass(self):
        cases = [[], {"status": "passed", "stats": {"expected": 60}},
                 {**self.manifest, "inputs_sha256": []}, {**self.manifest, "artifacts": [None]},
                 {**self.manifest, "command": "probe"}, {**self.manifest, "limitations": None},
                 {**self.manifest, "status": "failed"}, {**self.manifest, "schema_version": 2},
                 {**self.manifest, "started_at_utc": "2026-10-23T00:00:00+05:30"}]
        for index, value in enumerate(cases):
            with self.subTest(index=index):
                result = self.run_audit([self.write("bad", value)])
                self.assertEqual("failed", result["status"])
                self.assertTrue(result["manifests"][0]["errors"])

    def test_change_after_verification_is_refused_by_final_stability_check(self):
        original = audit.verifier.audit_manifest

        def mutate_after_check(files, manifest):
            errors = original(files, manifest)
            (self.root / "source.snapshot").write_bytes(b"concurrent change")
            return errors

        with mock.patch.object(audit.verifier, "audit_manifest", side_effect=mutate_after_check):
            result = self.run_audit([self.first])
        self.assertEqual("failed", result["status"])
        self.assertEqual(["File changed during audit: source.snapshot"], result["errors"])

    def test_selection_requires_distinct_project_relative_evidence_paths(self):
        for name in [str(self.root / self.first), "../outside.json", "source.snapshot"]:
            with self.subTest(name=name):
                result = self.run_audit([name])
                self.assertEqual("failed", result["status"])
        duplicate = self.run_audit([self.first, self.first])
        self.assertIn("Duplicate selected manifest", duplicate["manifests"][1]["errors"][0])
        self.assertEqual("failed", self.run_audit([])["status"])
        (self.root / "evidence/link").symlink_to(self.root.parent, target_is_directory=True)
        escaped = self.run_audit(["evidence/link/outside.json"])
        self.assertEqual("failed", escaped["status"])

    def test_cli_retains_success_and_failure_and_cannot_overwrite_an_attempt(self):
        for name in audit.VERIFIERS:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
        for label, selected, code in [("pass", self.first, 0), ("fail", "evidence/missing.json", 1)]:
            output = "evidence/" + label
            argv = [selected, "--output", output]
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(code, audit.main(argv, root=self.root))
            path = self.root / output / "report.json"
            result = json.loads(path.read_text())
            self.assertEqual("passed" if code == 0 else "failed", result["status"])
            self.assertEqual(argv, result["command"][2:])
            before = path.read_bytes()
            with self.assertRaises(FileExistsError):
                audit.main(argv, root=self.root)
            self.assertEqual(before, path.read_bytes())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            audit.main([self.first, "--output", "outside-evidence"], root=self.root)


if __name__ == "__main__":
    unittest.main()

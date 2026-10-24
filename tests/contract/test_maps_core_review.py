import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
module_spec = importlib.util.spec_from_file_location("maps_core_review", ROOT / "scripts/implementation/review_maps_core.py")
review = importlib.util.module_from_spec(module_spec)
module_spec.loader.exec_module(review)


class MapsCoreReviewTests(unittest.TestCase):
    def setUp(self):
        self.tracker = {
            "work_packages": [{"id": "P10-W02", "dependencies": ["P02-W05"]}],
            "maps_first_execution": {
                "active_stage": "maps_core",
                "maps_core": {"work_package_ids": ["P10-W02"], "implementation_dependency_overrides": {}},
            },
        }
        self.state = {
            "execution_priority": {"active_stage": "maps_core"},
            "work_packages": {"P02-W05": {"status": "locally_verified"}, "P10-W02": {"maps_implementation": {"status": "verified"}}},
        }
        self.spec = {
            "maps_stage_complete": False,
            "unlock_identity": False,
            "work_packages": [{"id": "P10-W02", "disposition": "implementation_open", "remaining_maps_work": "Native curved edge bridge", "source_paths": ["catalog.go"]}],
            "next_work": {"work_package_id": "P10-W02", "prerequisites": ["P02-W05"]},
        }

    def test_exact_coverage_rejects_duplicate_and_omitted_rows(self):
        self.assertEqual([], review.review_errors(self.tracker, self.state, self.spec))
        for rows in [[], self.spec["work_packages"] * 2]:
            with self.subTest(rows=len(rows)):
                spec = {**self.spec, "work_packages": rows}
                self.assertTrue(any("exactly once" in e for e in review.review_errors(self.tracker, self.state, spec)))

    def test_partial_proof_cannot_unlock_identity(self):
        for field in ["maps_stage_complete", "unlock_identity"]:
            spec = {**self.spec, field: True}
            self.assertTrue(any("cannot unlock" in e for e in review.review_errors(self.tracker, self.state, spec)))

    def test_next_work_requires_exact_and_verified_prerequisites(self):
        spec = copy.deepcopy(self.spec)
        spec["next_work"]["prerequisites"] = []
        self.assertTrue(any("differ" in e for e in review.review_errors(self.tracker, self.state, spec)))
        state = copy.deepcopy(self.state)
        state["work_packages"]["P02-W05"] = {"status": "planned"}
        self.assertTrue(any("lacks verified" in e for e in review.review_errors(self.tracker, state, self.spec)))

    def test_current_inputs_and_historical_artifacts_are_independent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "input.go.snapshot").write_bytes(b"current source")
            (root / "result.json").write_text(json.dumps({"observed": 37}))
            digest = lambda name: hashlib.sha256((root / name).read_bytes()).hexdigest()
            manifest = {
                "schema_version": 1, "id": "P10-W02", "status": "passed", "scope": "Fixture only",
                "command": ["probe"], "started_at_utc": "2026-10-23T00:00:00Z", "finished_at_utc": "2026-10-23T00:00:01Z",
                "inputs_sha256": {"input.go.snapshot": digest("input.go.snapshot")},
                "artifacts": [{"path": "result.json", "sha256": digest("result.json")}], "limitations": [],
            }
            files = review.Files(root)
            self.assertEqual([], review.audit_manifest(files, manifest))
            (root / "input.go.snapshot").write_bytes(b"modified source")
            self.assertEqual(["Digest mismatch: input.go.snapshot"], review.audit_manifest(files, manifest))
            (root / "input.go.snapshot").write_bytes(b"current source")
            (root / "result.json").unlink()
            self.assertTrue(any("Missing file: result.json" in e for e in review.audit_manifest(files, manifest)))

    def test_path_escape_and_unsupported_claims_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            files = review.Files(Path(directory))
            with self.assertRaises(ValueError):
                files.path("../outside")
        spec = copy.deepcopy(self.spec)
        spec["work_packages"][0]["disposition"] = "all_done"
        self.assertTrue(any("unknown disposition" in e for e in review.review_errors(self.tracker, self.state, spec)))

    def test_legacy_scenario_proof_does_not_require_optional_mirror(self):
        manifest = {"inputs_sha256": {"contract.json": "a" * 64}}
        self.assertEqual([], review.record_errors("scenarios", {"evidence_path": "proof.json"}, manifest))
        self.assertEqual(["Execution input closure mismatch"], review.record_errors("work_packages", {}, manifest))
        self.assertEqual(["Execution input closure mismatch"], review.record_errors("scenarios", {"input_sha256": {}}, manifest))


if __name__ == "__main__":
    unittest.main()

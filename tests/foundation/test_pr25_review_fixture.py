import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts/testing"))
from pr25_fixture.inventory import SCENARIOS, verify_images, verify_selection


class PortableReviewInventoryTests(unittest.TestCase):
    @staticmethod
    def discovery(ids, project="chromium-desktop"):
        return {"suites": [{"specs": [
            {"title": "original " + identifier + " real procedure", "tests": [{"projectName": project}]}
            for identifier in ids
        ]}]}

    def test_only_the_nine_original_procedures_are_eligible(self):
        verify_selection(self.discovery(SCENARIOS))
        for identifier in ["P05-T035", "P03-T001", "P05-T005junk"]:
            with self.subTest(identifier=identifier), self.assertRaises(ValueError):
                verify_selection(self.discovery([identifier]))

    def test_empty_or_other_browser_projects_are_rejected(self):
        for document in [{}, self.discovery([]), self.discovery(["P05-T005"], "mobile-chromium")]:
            with self.assertRaises(ValueError):
                verify_selection(document)

    def test_every_actual_image_and_the_fault_injector_are_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            work = root / ".tools/pr25-portable"
            (work / "control").mkdir(parents=True)
            (root / "config/technology").mkdir(parents=True)
            tool = work / "control/identity-fixture.test"
            tool.write_bytes(b"synthetic-unit-test-operator-binary")
            core = {name: {"image_id": name} for name in ["app", "identity", "gateway", "postgis", "caddy", "redis"]}
            (work / "core-images.json").write_text(json.dumps(core))
            (work / "public-image.json").write_text(json.dumps({"image_id": "public"}))
            (work / "analysis-image.json").write_text(json.dumps({
                "image_id": "analysis", "fixture_tool_sha256": hashlib.sha256(tool.read_bytes()).hexdigest(),
            }))
            (root / "config/technology/P02-candidates.json").write_text(json.dumps({
                "images": {"martin": {"platforms": {"linux/amd64": "immutable-martin-unit-test-pin"}}},
            }))
            images = {name: "app" for name in ["edge", "spatial", "routing"]}
            images |= {name: name for name in ["identity", "gateway"]}
            images |= {name: "postgis" for name in ["database", "identity-database"]}
            images |= {"proxy": "caddy", "identity-cache": "redis", "public": "public", "assets": "public",
                       "martin": "martin", "keys-canary": "canary"}
            images |= {"analysis-" + name: "analysis" for name in ["matrix", "isochrones", "match", "optimise"]}
            def inspect_image(command, **_):
                return "martin" if command[-1] == "immutable-martin-unit-test-pin" else "canary"
            with patch("pr25_fixture.inventory.subprocess.check_output", side_effect=inspect_image):
                verify_images(images, root)
                for name in images:
                    with self.subTest(service=name), self.assertRaises(ValueError):
                        verify_images({**images, name: "unbound-image"}, root)
                tool.write_bytes(b"substituted-unit-test-operator")
                with self.assertRaises(ValueError):
                    verify_images(images, root)


if __name__ == "__main__":
    unittest.main()

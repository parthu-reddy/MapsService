"""Strict source/image inventory for the explicitly scoped Linux PR25 rerun."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

PROFILE = "pr25-portable"
SCENARIOS = {"P05-T005", "P05-T006", "P05-T007", "P05-T008", "P05-T009",
             "P05-T013", "P05-T027", "P03-T008", "P03-T010"}


def fixture_inputs(root):
    root = Path(root)
    work, runtime = root / ".tools/pr25-portable", root / ".tools/local-identity"
    paths = [
        Path(__file__), work / "core-images.json", work / "public-image.json",
        work / "browser-toolchain.json", root / "scripts/testing/pr25_fixture/browser.cjs",
        work / "core-ingress-check.json", work / "public-build-result.json",
        work / "road-source-result.json", root / "config/technology/P02-candidates.json",
        root / "tests/fixtures/areas/geometry.json",
        root / "tests/fixtures/areas/repair-consent.json",
        runtime / "private/java-adapter.json", runtime / "private/areas-config.json",
        runtime / "private/routing-config.json", runtime / "private/routing-source-manifest.json",
        runtime / "portable-core.json", runtime / "portable-domains.json", runtime / "Caddyfile",
        runtime / "public-maps/public.json", runtime / "map-assets/assets.json",
        runtime / "ingress-root.pem", root / "tests/e2e/independent-vite.config.ts",
        root / "tests/fixtures/local-stack/private-overlay-procedures.json",
    ]
    for name in ["public-maps/snapshot", "map-assets/bundle"]:
        paths += [p for p in (runtime / name).rglob("*") if p.is_file()]
    paths += list((root / "scripts/testing/pr25_fixture").glob("*.py"))
    paths += list((root / "scripts/testing/pr25_fixture/catalog").glob("*.go"))
    paths += [p for p in (root / "examples/public-map-client").iterdir() if p.is_file()]
    road = json.loads((work / "road-source-result.json").read_text())
    if road["status"] != "passed":
        raise ValueError("native_road_preparation_not_passed")
    paths += [root / road[k] for k in ["catalog", "report"]]
    paths += [p for p in (root / road["graph"]).rglob("*") if p.is_file()]
    public = json.loads((work / "public-build-result.json").read_text())
    if public["status"] != "passed":
        raise ValueError("native_public_preparation_not_passed")
    paths.append(root / public["report"])
    analysis = json.loads((work / "analysis-graph.json").read_text())
    paths += [work / "analysis-graph.json", runtime / "portable-analyses.json"]
    paths += [p for p in (root / analysis["graph"]).rglob("*") if p.is_file()]
    for name in ["core-images.json", "public-image.json", "analysis-image.json"]:
        paths.append(work / name)
        metadata = json.loads((work / name).read_text())
        closures = [metadata["app"]["inputs_sha256"]] if name == "core-images.json" else [metadata["inputs_sha256"]]
        for closure in closures:
            for filename, digest in closure.items():
                path = root / filename
                if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                    raise ValueError("compiled_review_source_drift")
                paths.append(path)
    if any(not path.is_file() or not path.resolve().is_relative_to(root.resolve()) for path in paths):
        raise ValueError("review_fixture_input_unavailable")
    return sorted(set(paths))


def verify_images(images, root):
    root = Path(root)
    work = root / ".tools/pr25-portable"
    core = json.loads((work / "core-images.json").read_text())
    public = json.loads((work / "public-image.json").read_text())
    analysis = json.loads((work / "analysis-image.json").read_text())
    expected = {s: core["app"]["image_id"] for s in ["edge", "spatial", "routing"]}
    expected |= {s: core[s]["image_id"] for s in ["identity", "gateway"]}
    expected |= {s: core["postgis"]["image_id"] for s in ["database", "identity-database"]}
    expected |= {"proxy": core["caddy"]["image_id"], "identity-cache": core["redis"]["image_id"]}
    expected |= {s: public["image_id"] for s in ["public", "assets"]}
    expected |= {"analysis-" + kind: analysis["image_id"] for kind in ["matrix", "isochrones", "match", "optimise"]}
    tool = root / ".tools/pr25-portable/control/identity-fixture.test"
    if hashlib.sha256(tool.read_bytes()).hexdigest() != analysis["fixture_tool_sha256"]:
        raise ValueError("credential_fault_injector_drift")
    pin = json.loads((root / "config/technology/P02-candidates.json").read_text())["images"]["martin"]["platforms"]["linux/amd64"]
    for service, image in [
        ("martin", pin),
        ("keys-canary", "mcr.microsoft.com/playwright@sha256:ee15712262f017b8157421b212b12099146645f44b1bc5c0514cbbe6a229b1d0"),
    ]:
        expected[service] = subprocess.check_output(
            ["docker", "image", "inspect", "--format", "{{.Id}}", image], text=True, timeout=5).strip()
    if images != expected:
        raise ValueError("review_fixture_image_drift")


def verify_selection(document):
    selected = []

    def walk(suites):
        for suite in suites:
            walk(suite.get("suites", []))
            for spec in suite.get("specs", []):
                match = re.match(r"^original (P05-T[0-9]{3}|P03-T[0-9]{3})\b", spec.get("title", ""))
                if not match or match[1] not in SCENARIOS:
                    raise ValueError("procedure_outside_portable_review_scope")
                if any(t.get("projectName") != "chromium-desktop" for t in spec.get("tests", [])):
                    raise ValueError("project_outside_portable_review_scope")
                selected.append(match[1])
    walk(document.get("suites", []))
    if not selected:
        raise ValueError("empty_portable_review_selection")

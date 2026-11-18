#!/usr/bin/env python3
"""Rebuild the review map archive and glyphs with the real pinned native engines."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.parse
import uuid

import bootstrap
import core

ROOT, WORK = bootstrap.ROOT, bootstrap.WORK


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def archive():
    acquisition = WORK / "public-acquisition" / uuid.uuid4().hex
    bundles = WORK / "public-bundles"
    build = WORK / "public-builds" / uuid.uuid4().hex
    snapshot = core.RUNTIME / "public-maps/snapshot"
    if snapshot.exists():
        raise RuntimeError("map source outputs already exist; preserve them for review")
    acquisition.mkdir(parents=True)
    bundles.mkdir(exist_ok=True)
    sys.path.insert(0, str(ROOT / "tools"))
    from source_intake import ingest
    _, manifest = ingest(acquisition, {
        "source_id": "pr25-owned-basemap", "synthetic": True, "crs_declared": "EPSG:4326",
    }, io.BytesIO((ROOT / "tests/fixtures/basemap/region.osm").read_bytes()))
    shutil.copyfile(ROOT / "tests/fixtures/basemap/osm-config.json", acquisition / "osm-config.json")
    go = Path(bootstrap.output(["go", "env", "GOROOT"])) / "bin/go"
    cli = WORK / "maps-basemap-prepare"
    bootstrap.call("build-basemap-preparer", [go, "build", "-trimpath", "-o", cli,
                                            "./cmd/maps-basemap-prepare"])
    release = str(uuid.uuid4())
    bootstrap.call("prepare-public-source", [
        cli, "--root", acquisition, "--manifest", manifest.relative_to(acquisition),
        "--config", "osm-config.json", "--release", release, "--output-root", bundles])
    pins = json.loads((ROOT / "config/technology/P02-candidates.json").read_text())["images"]
    bootstrap.call("pull-planetiler", ["docker", "pull", pins["planetiler"]["platforms"]["linux/amd64"]])
    bootstrap.call("build-public-archive", [
        sys.executable, ROOT / "scripts/basemap/build.py", "--bundle", bundles / release,
        "--output", build, "--platform", "linux/amd64", "--osmium", shutil.which("osmium"),
        "--worker-user", str(os.getuid()) + ":" + str(os.getgid())])
    report = json.loads((build / "report.json").read_text())
    if report["status"] != "passed" or report["errors"]:
        raise RuntimeError("native basemap construction did not pass")
    module("review_public_pack", "scripts/publicmaps/pack.py").pack(
        build / report["archive"]["path"], ROOT / "pipelines/basemap/schema.v1.json", snapshot)
    snapshot.chmod(0o755)
    (WORK / "public-build-result.json").write_text(json.dumps({
        "status": "passed", "report": str((build / "report.json").relative_to(ROOT)),
    }, indent=2) + "\n")
    print("Rebuilt and packed the actual native synthetic basemap.", flush=True)


def glyphs():
    out = WORK / "glyphs"
    if out.exists():
        raise RuntimeError("glyph outputs already exist; preserve them for review")
    out.mkdir()
    fonts = ROOT / "experiments/P02/cartographic/fonts"
    lock = json.loads((fonts / "font-lock.json").read_text())
    for item in lock["files"]:
        if hashlib.sha256((fonts / item["file"]).read_bytes()).hexdigest() != item["sha256"]:
            raise RuntimeError("font bytes changed from their immutable source lock")
    pins = json.loads((ROOT / "config/technology/P02-candidates.json").read_text())["images"]
    image = pins["martin"]["platforms"]["linux/amd64"]
    bootstrap.call("pull-martin", ["docker", "pull", image])
    name = core.PROJECT + "-glyph-builder"
    network = core.PROJECT + "_app"
    owner = "maps.review.owner=" + core.PROJECT
    cid = ""
    try:
        cid = subprocess.check_output([
            "docker", "run", "--detach", "--name", name, "--label", owner,
            "--network", network, "--read-only", "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", "--memory", "256m",
            "--cpus", "1", "--pids-limit", "128",
            "--mount", "type=bind,src=" + str(fonts) + ",dst=/fonts,readonly",
            image, "--workers", "1", "--cache-size", "0", "--font", "/fonts",
        ], text=True).strip()
        stack = ["Noto Sans Regular", "Noto Sans Kannada Regular", "Noto Sans Devanagari Regular"]
        for start in [0, 2304, 3072]:
            path = "/font/" + urllib.parse.quote(",".join(stack), safe=",") + f"/{start}-{start+255}"
            deadline = time.monotonic() + 20
            while True:
                result = subprocess.run([
                    "docker", "run", "--rm", "--network", network, "--read-only",
                    "--cap-drop", "ALL", "--memory", "64m", "--cpus", "1",
                    "--entrypoint", "wget", bootstrap.CADDY,
                    "-T", "3", "-qO-", "http://" + name + ":3000" + path,
                ], capture_output=True, timeout=10)
                if result.returncode == 0 and 0 < len(result.stdout) <= 1 << 20:
                    (out / f"glyph-{start}.bin").write_bytes(result.stdout)
                    break
                if time.monotonic() >= deadline:
                    raise RuntimeError("native Martin glyph request failed")
                time.sleep(0.25)
        (out / "report.json").write_text(json.dumps({
            "status": "passed", "native_image": image,
            "font_lock_sha256": hashlib.sha256((fonts / "font-lock.json").read_bytes()).hexdigest(),
            "artifacts_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                 for p in out.glob("glyph-*.bin")},
        }, indent=2) + "\n")
    finally:
        if cid:
            logs = subprocess.run(["docker", "logs", cid], capture_output=True)
            (WORK / "logs/glyph-builder.log").write_bytes(logs.stdout + logs.stderr)
            subprocess.run(["docker", "rm", "--force", cid], capture_output=True, check=True)
    target = core.RUNTIME / "map-assets/bundle"
    target.parent.mkdir(parents=True, exist_ok=True)
    module("review_assets", "scripts/mapassets/build.py").build(target, fonts, out)
    target.chmod(0o755)
    print("Generated native glyphs and the immutable licensed asset bundle.", flush=True)


if __name__ == "__main__":
    core.owned()
    if len(sys.argv) != 2 or sys.argv[1] not in ["archive", "glyphs"]:
        raise SystemExit("choose archive or glyphs")
    archive() if sys.argv[1] == "archive" else glyphs()

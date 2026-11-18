#!/usr/bin/env python3
"""Build and inspect the authored review road using real pinned Valhalla."""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

import bootstrap
import core

ROOT, WORK = bootstrap.ROOT, bootstrap.WORK


def main():
    core.owned()
    attempt = WORK / "road-builds" / uuid.uuid4().hex
    attempt.mkdir(parents=True)
    graph, acquired, results = [attempt / name for name in ["graph", "acquired", "results"]]
    for path in [graph, acquired, results]:
        path.mkdir()
    source = ROOT / "experiments/P02/routing/fixtures/network.osm"
    raw = source.read_bytes()
    sys.path.insert(0, str(ROOT / "tools"))
    from source_intake import ingest
    record, manifest = ingest(acquired, {
        "source_id": "pr25-owned-road", "synthetic": True, "crs_declared": "EPSG:4326",
    }, io.BytesIO(raw))
    # Preserve the full acquisition record separately. Graph snapshots use the
    # existing bounded ingestion.Manifest contract, not descriptive intake fields.
    fields = ["schema_version", "source_id", "record_kind", "sha256", "bytes",
              "original_object_uri", "crs_declared", "synthetic",
              "acquisition_status", "availability_gate"]
    (acquired / "manifest.json").write_text(json.dumps({k: record[k] for k in fields}) + "\n")
    shutil.copyfile(ROOT / "tests/fixtures/osm/config.json", acquired / "osm-config.json")
    (acquired / "profile.json").write_text(json.dumps({
        "version": "auto-smoke-v1",
        "locations": [{"lon": 77.592, "lat": 12.97}, {"lon": 77.608, "lat": 12.97}],
        "use_highways": 0.5, "min_metres": 1732, "max_metres": 1738,
    }) + "\n")
    go = Path(bootstrap.output(["go", "env", "GOROOT"])) / "bin/go"
    tool, importer = WORK / "maps-graph", WORK / "catalog"
    env = {**core.stack.go_environment(), "CGO_ENABLED": "0"}
    for name, path, pkg in [("graph", tool, "./cmd/maps-graph"),
                            ("catalog", importer, "./scripts/testing/pr25_fixture/catalog")]:
        bootstrap.call("build-road-" + name, [go, "build", "-trimpath", "-o", path, pkg], env=env)
    bootstrap.call("prepare-road-graph", [
        tool, "prepare", "--root", graph, "--acquired-root", acquired,
        "--manifest", "manifest.json", "--osm-config", "osm-config.json", "--profile", "profile.json"])
    bootstrap.call("convert-road-pbf", [
        shutil.which("osmium"), "cat", graph / "source.osm", "--output", graph / "network.osm.pbf"])
    pins = json.loads((ROOT / "config/technology/P02-candidates.json").read_text())["images"]
    image = pins["valhalla"]["platforms"]["linux/amd64"]
    bootstrap.call("pull-valhalla", ["docker", "pull", image])
    user = str(os.getuid()) + ":" + str(os.getgid())
    owner = "maps.review.owner=" + core.PROJECT
    base = ["docker", "run", "--rm", "--network", "none", "--read-only", "--user", user,
            "--label", owner, "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--memory", "768m", "--cpus", "1", "--pids-limit", "128",
            "--tmpfs", "/tmp:rw,size=32m",
            "--mount", "type=bind,src=" + str(graph) + ",dst=/data"]
    config = json.loads(subprocess.check_output(base + [
        image, "valhalla_build_config", "--mjolnir-tile-dir", "/data/tiles",
        "--mjolnir-concurrency", "1"], text=True, timeout=30))
    config["mjolnir"].update(tile_extract="", traffic_extract="", id_table_size=1000)
    config["service_limits"]["status"]["allow_verbose"] = True
    config["loki"]["use_connectivity"] = False
    (graph / "valhalla.json").write_text(json.dumps(config, sort_keys=True) + "\n")
    bootstrap.call("build-native-road-tiles", base + [
        image, "valhalla_build_tiles", "-c", "/data/valhalla.json", "/data/network.osm.pbf"], timeout=150)
    bootstrap.call("seal-native-road", [tool, "seal", "--root", graph, "--engine-image", image])
    name, cid = core.PROJECT + "-catalog-engine", ""
    try:
        cid = subprocess.check_output([
            "docker", "run", "--detach", "--name", name, "--label", owner,
            "--network", core.PROJECT + "_app", "--read-only", "--user", user,
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--memory", "512m", "--cpus", "1", "--pids-limit", "128",
            "--tmpfs", "/tmp:rw,size=32m",
            "--mount", "type=bind,src=" + str(graph) + ",dst=/data,readonly",
            image, "valhalla_service", "/data/valhalla.json", "1",
        ], text=True).strip()
        wait = ("import time,urllib.request\nfor _ in range(100):\n"
                " try:urllib.request.urlopen('http://127.0.0.1:8002/status',timeout=1).close();break\n"
                " except OSError:time.sleep(.2)\nelse:raise RuntimeError('native engine deadline')")
        bootstrap.call("native-road-engine-ready", ["docker", "exec", cid, "python3", "-c", wait], timeout=30)
        bootstrap.call("import-native-road-catalog", [
            "docker", "run", "--rm", "--network", core.PROJECT + "_app",
            "--label", owner, "--read-only", "--user", user, "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges", "--memory", "128m",
            "--cpus", "1", "--pids-limit", "64",
            "--mount", "type=bind,src=" + str(graph) + ",dst=/data,readonly",
            "--mount", "type=bind,src=" + str(results) + ",dst=/results",
            "--mount", "type=bind,src=" + str(importer) + ",dst=/catalog,readonly",
            "--entrypoint", "/catalog", image,
            "--graph", "/data", "--engine", "http://" + name + ":8002",
            "--output", "/results/catalog.json",
        ])
    finally:
        if cid:
            logs = subprocess.run(["docker", "logs", cid], capture_output=True)
            (WORK / "logs/catalog-engine.log").write_bytes(logs.stdout + logs.stderr)
            subprocess.run(["docker", "rm", "--force", cid], capture_output=True, check=True)
    catalog = json.loads((results / "catalog.json").read_text())
    if catalog["source_sha256"] != hashlib.sha256(raw).hexdigest():
        raise RuntimeError("catalogue source identity changed")
    (results / "report.json").write_text(json.dumps({
        "status": "passed", "engine_image": image,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "catalog_sha256": hashlib.sha256((results / "catalog.json").read_bytes()).hexdigest(),
        "scope": "Owned native road catalogue construction only; no browser acceptance.",
    }, indent=2) + "\n")
    (WORK / "road-source-result.json").write_text(json.dumps({
        "status": "passed", "graph": str(graph.relative_to(ROOT)),
        "catalog": str((results / "catalog.json").relative_to(ROOT)),
        "report": str((results / "report.json").relative_to(ROOT)),
    }, indent=2) + "\n")
    print("Exported the actual native synthetic road catalogue.")


if __name__ == "__main__":
    main()

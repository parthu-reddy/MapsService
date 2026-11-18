#!/usr/bin/env python3
"""Restore the real private workers required by the original isolation procedure."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import uuid

import actors
import bootstrap
import core

ROOT, WORK = bootstrap.ROOT, bootstrap.WORK
KINDS = ("matrix", "isochrones", "match", "optimise")
PIN = json.loads((ROOT / "config/technology/P02-candidates.json").read_text())["images"]["valhalla"]["platforms"]["linux/amd64"]


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def environment():
    return {**os.environ, **core.stack.go_environment(), "CGO_ENABLED": "0", "GOOS": "linux", "GOARCH": "amd64"}


def go_binary():
    return Path(bootstrap.output(["go", "env", "GOROOT"])) / "bin/go"


def prepare():
    core.owned()
    result = WORK / "analysis-graph.json"
    if result.exists():
        raise RuntimeError("the worker graph was already prepared")
    source = json.loads((WORK / "road-source-result.json").read_text())
    if source["status"] != "passed":
        raise RuntimeError("actual native road graph required")
    graph = WORK / "analysis-builds" / uuid.uuid4().hex / "graph"
    graph.parent.mkdir(parents=True)
    shutil.copytree(ROOT / source["graph"], graph)
    # This is a new release, not a mutation of the retained native import proof.
    (graph / "manifest.json").unlink()
    config = graph / "valhalla.json"
    value = json.loads(config.read_text())
    value["httpd"]["service"]["listen"] = "tcp://127.0.0.1:8002"
    config.chmod(0o600)
    write(config, value)
    bootstrap.call("seal-private-worker-graph", [
        go_binary(), "run", "./cmd/maps-graph", "seal", "--root", graph, "--engine-image", PIN,
    ], cwd=ROOT, env=environment())
    for path in graph.rglob("*"):
        path.chmod(0o755 if path.is_dir() else 0o444)
    graph.chmod(0o755)
    write(result, {"graph": str(graph.relative_to(ROOT)), "engine": PIN})


def images():
    core.owned()
    go, env = go_binary(), environment()
    sys.path.insert(0, str(ROOT / "scripts/testing"))
    from go_closure import project_inputs
    paths = project_inputs(ROOT, go, env, ["./cmd/maps-graph", "./cmd/maps-probe", "./internal/identity"])
    paths += list((ROOT / "internal/identity").glob("*_test.go")) + [ROOT / "go.mod", ROOT / "go.sum"]
    before = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    directory = WORK / "analysis-bin"
    directory.mkdir(exist_ok=True)
    for name in ["maps-graph", "maps-probe"]:
        bootstrap.call("build-native-" + name, [go, "build", "-trimpath", "-o", directory / name, "./cmd/" + name],
                      cwd=ROOT, env=env)
    fixture = actors.CONTROL / "identity-fixture.test"
    bootstrap.call("build-credential-fault-injector", [
        go, "test", "-c", "-trimpath", "-o", fixture, "./internal/identity",
    ], cwd=ROOT, env=env)
    fixture.chmod(0o555)
    recipe = directory / "Dockerfile"
    recipe.write_text(f"FROM {PIN}\nCOPY --chmod=0555 maps-graph /maps-graph\nCOPY --chmod=0555 maps-probe /maps-probe\nUSER 65532:65532\n")
    image = core.stack.image_from(recipe, {n: directory / n for n in ["maps-graph", "maps-probe"]},
                                  "maps-pr25-portable-analysis:review")
    after = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    if before != after:
        raise RuntimeError("private worker or credential fixture source drifted")
    write(WORK / "analysis-image.json", {
        "image_id": image, "engine": PIN, "inputs_sha256": before,
        "fixture_tool_sha256": hashlib.sha256(fixture.read_bytes()).hexdigest(),
    })
    metadata = {name: json.loads((WORK / filename).read_text()) for name, filename in [
        ("core", "core-images.json"), ("public", "public-image.json"), ("analysis", "analysis-image.json"),
    ]}
    write(actors.CONTROL / "images.json", metadata)


def start():
    core.owned()
    metadata = json.loads((WORK / "analysis-image.json").read_text())
    graph = ROOT / json.loads((WORK / "analysis-graph.json").read_text())["graph"]
    if metadata["engine"] != PIN:
        raise RuntimeError("approved native worker image required")
    template = json.loads((ROOT / "deploy/compose.local-analyses.json").read_text())
    services = {"routing": {"networks": ["app", "data", "analyses"]}}
    for kind in KINDS:
        name = "analysis-" + kind
        services[name] = template["services"][name]
        services[name]["image"] = metadata["image_id"]
        services[name]["volumes"] = [str(graph) + ":/data:ro"]
    write(core.RUNTIME / "portable-analyses.json", {"services": services, "networks": template["networks"]})
    core.stack.run(*core.compose(), "up", "--detach", "--wait", "--wait-timeout", "100",
                   *["analysis-" + kind for kind in KINDS], timeout=130)
    core.stack.run(*core.compose(), "up", "--detach", "routing", timeout=70)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["prepare", "images", "start"])
    globals()[parser.parse_args().stage]()

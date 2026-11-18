#!/usr/bin/env python3
"""Prepare pinned source dependencies and build the portable PR25 review core.

All clones, build caches and images are disposable local review inputs. This
does not start a stack, issue acceptance receipts or modify another checkout.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
CLONES = ROOT / ".tools/MapsDependenciesClones.nosync"
WORK = ROOT / ".tools/pr25-portable"
PINS = {
    "FoodDeliveryParentPOM": "cc3767b137786df10043172d3407399835f1a6ed",
    "IdentitySigning": "7bba4e9f73ac650b0d7d8f98e0410c134c257b5f",
    "FoodDeliveryCommonLibrary": "a239fe31efcbf66430c8d5031b356d5b050e416f",
    "IdentityService": "d964ac8ca045ac91b7361a667bfae6beb9b58be5",
    "ApiGateway": "99344d3135fcb172d69148883badf63382ad305e",
    "Deployment": "5106ac0694bfe4558698fc692765f62a2cc41d41",
}
POSTGIS = "postgis/postgis@sha256:530bb81ad6c5993ae870ea66095d9dc758ef5866007186833f31fb2bebdd5791"
REDIS = "redis@sha256:b690ae83413c6051e087c9fb92a420b002e820a9fe434ef6e266d612e3915306"
CADDY = "caddy@sha256:04913b1da43339a40ad1ea87827d70a576ac5aa6cf674c6e24fdca675887533a"
PLAYWRIGHT = "mcr.microsoft.com/playwright@sha256:ee15712262f017b8157421b212b12099146645f44b1bc5c0514cbbe6a229b1d0"
COMMANDS = []


def call(name, command, cwd=ROOT, env=None, timeout=600):
    logs = WORK / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    print(name, flush=True)
    path = logs / (name + ".log")
    if path.exists():
        path = logs / (name + f"-{time.time_ns()}.log")
    with path.open("x") as log:
        result = subprocess.run(list(map(str, command)), cwd=cwd,
                                env={**os.environ, **(env or {})},
                                stdout=log, stderr=subprocess.STDOUT, timeout=timeout)
    COMMANDS.append({"name": name, "log": str(path.relative_to(ROOT)), "exit_code": result.returncode,
                     "elapsed_seconds": round(time.monotonic() - started, 3)})
    if result.returncode:
        raise RuntimeError(name + " failed; log: " + str(path.relative_to(ROOT)))


def output(command):
    return subprocess.check_output(list(map(str, command)), cwd=ROOT, text=True).strip()


def sources():
    CLONES.mkdir(parents=True, exist_ok=True)
    for name, sha in PINS.items():
        repo = CLONES / name
        if not repo.exists():
            call("clone-" + name, ["git", "clone", "--depth", "1",
                                  "https://github.replit.internal/parthu-reddy/" + name, repo])
        if output(["git", "-C", repo, "status", "--porcelain"]):
            raise RuntimeError(name + " has source changes; refusing to overwrite them")
        if output(["git", "-C", repo, "rev-parse", "HEAD"]) != sha:
            call("fetch-" + name, ["git", "-C", repo, "fetch", "--depth", "1", "origin", sha],
                 env={"DANGEROUSLY_ALLOW_GIT": "1"})
            call("checkout-" + name, ["git", "-C", repo, "checkout", "--detach", sha],
                 env={"DANGEROUSLY_ALLOW_GIT": "1"})


def java():
    base = ["mvn", "-B", "-q", "-Dmaven.repo.local=" + str(WORK / "m2"), "-DskipTests"]
    for name, options in [
        ("FoodDeliveryParentPOM", ["-N", "install"]),
        ("IdentitySigning", ["install"]),
        ("FoodDeliveryCommonLibrary",
         ["-pl", "common-core,common-persistence,common-messaging,common-web,common-test", "-am", "install"]),
        ("IdentityService", ["package"]),
        ("ApiGateway", ["package"]),
    ]:
        call("build-" + name, base + options, cwd=CLONES / name)


def web():
    # Reuse each existing lockfile in its owning package; no new package graph.
    for name in ["tools/api-types", "apps/web", "tests/e2e"]:
        call("dependencies-" + name.replace("/", "-"),
             ["npm", "ci", "--ignore-scripts"], cwd=ROOT / name)
    call("e2e-typecheck", ["npm", "run", "typecheck"], cwd=ROOT / "tests/e2e")


def native_dependencies():
    call("dependencies-native-map-decoder", ["npm", "ci", "--ignore-scripts"],
         cwd=ROOT / "experiments/P02")


def images():
    sys.path.insert(0, str(ROOT / "scripts/dev"))
    sys.path.insert(0, str(ROOT / "scripts/testing"))
    import local_identity_stack as stack
    from go_closure import project_inputs
    stack.RUNTIME = WORK
    goroot = output(["go", "env", "GOROOT"])
    go = Path(goroot) / "bin/go"
    arch = {"x86_64": "amd64", "aarch64": "arm64"}.get(os.uname().machine)
    if arch != "amd64":
        raise RuntimeError("this portable database image is pinned for linux/amd64")
    env = {**os.environ, **stack.go_environment()}
    paths = project_inputs(ROOT, go, env, ["./cmd/maps-edge", "./cmd/maps-spatial",
                                         "./cmd/maps-routing", "./cmd/maps-probe"])
    paths += [ROOT / "go.mod", ROOT / "go.sum"]
    source_hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    result = {}
    for service, repo_name in [("identity", "IdentityService"), ("gateway", "ApiGateway")]:
        jar, = (CLONES / repo_name / "target").glob("*-SNAPSHOT.jar")
        tag = "maps-pr25-portable-" + service + ":review"
        result[service] = {
            "image": tag,
            "image_id": stack.image_from(
                CLONES / repo_name / "Dockerfile",
                {repo_name + "/target/" + jar.name: jar}, tag),
            "source_commit": PINS[repo_name],
            "jar_sha256": hashlib.sha256(jar.read_bytes()).hexdigest(),
        }
    tag = "maps-pr25-portable-app:review"
    result["app"] = {"image": tag, "image_id": stack.maps_image(go, arch, tag)}
    after = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    if after != source_hashes:
        raise RuntimeError("Maps inputs changed during the image build")
    result["app"]["inputs_sha256"] = source_hashes
    result["app"]["source_commit"] = output(["git", "rev-parse", "HEAD"])
    for service, image in [("postgis", POSTGIS), ("redis", REDIS), ("caddy", CADDY)]:
        call("pull-" + service, ["docker", "pull", image])
        result[service] = {"image": image, "image_id": output(
            ["docker", "image", "inspect", "--format", "{{.Id}}", image])}
    (WORK / "core-images.json").write_text(json.dumps(result, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["sources", "java", "web", "native-dependencies", "images", "all"])
    args = parser.parse_args()
    WORK.mkdir(parents=True, exist_ok=True)
    state = {"status": "failed", "source_pins": PINS, "commands": COMMANDS,
             "stage": args.stage, "production_ready": False}
    try:
        if args.stage in ["sources", "all"]:
            sources()
        if args.stage in ["java", "all"]:
            java()
        if args.stage in ["web", "all"]:
            web()
        if args.stage in ["native-dependencies", "all"]:
            native_dependencies()
        if args.stage in ["images", "all"]:
            images()
        state["status"] = "passed"
    finally:
        (WORK / ("bootstrap-" + args.stage + ".json")).write_text(json.dumps(state, indent=2) + "\n")


if __name__ == "__main__":
    main()

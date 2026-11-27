#!/usr/bin/env python3
"""Fresh owned Java/Gateway/Go/PostGIS/public-map/routing stack for the release-admin batch.

Derived from execution/maps-priority/p15-t005-derivatives/harness/stack.py, imported unchanged for its helpers
(its receipts pin it). Differences, each needed by a target procedure:
- ApiGateway fa19d80 on codex/maps-production-integration (b0bd345: release and layer-catalogue administration routes;
  fa19d80: public map data shared with any origin, needed by the P15-T024 independent client).
- The edge is configured with MAPS_RELEASE_ADMIN_CONFIG (internal/releaseadmin): the maps_spatial login of the
  areas fixture and synthetic_artifacts=true, because this stack registers only synthetic artifacts.
- One edge replica; reviewed road publication stays off (no target needs it).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/release-admin"
sys.path.insert(0, str(ROOT / "execution/maps-priority/p15-t005-derivatives/harness"))
import stack as prior  # noqa: E402  (unchanged predecessor; patches local_identity_stack on import)

lis = prior.stack
PROJECT = prior.PROJECT
JAVA_WORKSPACE = Path("/Users/parthureddy/Documents/MapsDependenciesClones.nosync/release-admin-java")
EXPECTED_HEADS = {
    "IdentityService": "60793156e9688972ea5815dd346cda313b8f36d0",
    "ApiGateway": "fa19d80",
    "Deployment": "b066ead809f7b0246b40f99654c56099142a5d13",
}
MAPS_BASE = "4b5dff5ef"
SERVICES = ("identity", "gateway", "edge", "public", "assets", "martin", "routing", "spatial")
docker, run = prior.docker, prior.run


def containers(service):
    return sorted(docker("ps", "-a", "--format", "{{.Names}}", "--filter", "label=com.docker.compose.project=" + PROJECT, "--filter", "label=com.docker.compose.service=" + service).stdout.split())


def enable_release_admin():
    """Configure the edge's release administration from the maps_spatial login the areas fixture created."""
    dsn = (lis.PRIVATE / "areas-dsn").read_bytes()
    target = lis.PRIVATE / "release-admin-dsn"
    target.write_bytes(dsn)
    target.chmod(0o600)
    config = lis.PRIVATE / "release-admin-config.json"
    config.write_text(json.dumps({"version": 1, "database_file": "/run/maps/release-admin-dsn", "synthetic_artifacts": True}, indent=2) + "\n")
    config.chmod(0o600)
    env = lis.RUNTIME / "compose.env"
    lines = [line for line in env.read_text().splitlines() if not line.startswith("MAPS_RELEASE_ADMIN_CONFIG=")]
    env.write_text("\n".join(lines) + "\nMAPS_RELEASE_ADMIN_CONFIG=/run/maps/release-admin-config.json\n")
    env.chmod(0o600)
    compose = lis.compose_command()
    for args in (("up", "--no-deps", "--force-recreate", "--exit-code-from", "secrets-init", "secrets-init"),
                 ("up", "--no-deps", "--force-recreate", "--detach", "--wait", "--wait-timeout", "90", "edge")):
        result = subprocess.run([*compose, *args], capture_output=True, text=True, timeout=150)
        assert result.returncode == 0, result.stderr[-2000:]
    inspected = docker("inspect", "--format", "{{range .Config.Env}}{{println .}}{{end}}", PROJECT + "-edge-1").stdout.split()
    assert "MAPS_RELEASE_ADMIN_CONFIG=/run/maps/release-admin-config.json" in inspected, "edge lacks release administration"


def up(port):
    assert ROOT.name == "MapsService-release-admin", ROOT
    assert not prior.owned_containers(), "owned project already has containers"
    heads = {}
    for name, expected in EXPECTED_HEADS.items():
        repo = JAVA_WORKSPACE / name
        heads[name] = run("git", "-C", repo, "rev-parse", "HEAD").stdout.strip()
        assert heads[name].startswith(expected), (name, heads[name])
        assert not run("git", "-C", repo, "status", "--porcelain").stdout.strip(), name
    assert run("git", "-C", ROOT, "merge-base", "--is-ancestor", MAPS_BASE, "HEAD").returncode == 0
    assert not run("git", "-C", ROOT, "status", "--porcelain", "--", *prior.SOURCE_PATHS).stdout.strip(), "uncommitted Maps source"
    maps_head = run("git", "-C", ROOT, "rev-parse", "HEAD").stdout.strip()
    prior.martin_password = prior.secrets.token_hex(32)
    prior.publisher = {"subject": str(prior.uuid.uuid4()), "phone": "9000" + str(prior.secrets.randbelow(1_000_000)).zfill(6), "password": prior.secrets.token_urlsafe(28)}
    lis.RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    prior.prepare_public(port)
    prior.OVERRIDE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    prior.OVERRIDE.write_text(json.dumps({
        "services": {
            # Every harness actor signs in from the one proxy address (fixture-only budget; production keeps 30).
            "gateway": {"environment": {"MAPS_GATEWAY_TRUSTED_PROXIES": prior.INGRESS_SUBNET, "MAPS_GATEWAY_SIGN_IN_CLIENT_RPH": "600"}},
            "martin": {"volumes": [str(lis.RUNTIME / "public-maps/snapshot") + ":/snapshot:ro"]},
            "public": {"depends_on": {"martin": {"condition": "service_healthy"}}},
            "identity": {
                "environment": {
                    "SPRING_CONFIG_ADDITIONAL_LOCATION": "optional:file:/run/maps-rotation/application-maps.yml",
                    "IDENTITY_MAPS_PUBLISHERSUBJECT": prior.publisher["subject"],
                    "IDENTITY_MAPS_PUBLISHERPASSWORDFILE": "/run/maps-publisher/password-hash",
                },
                "volumes": ["rotation_keys:/run/maps-rotation:ro", "publisher_keys:/run/maps-publisher:ro"],
            },
        },
        "volumes": {"rotation_keys": {}, "publisher_keys": {}},
        "networks": {"ingress": {"ipam": {"config": [{"subnet": prior.INGRESS_SUBNET}]}}},
    }, indent=2) + "\n")
    public_images = prior.build_public_images()
    original_write = lis.write_environment

    def environment(state, images, repo, origin, https_port, http_port):
        original_write(state, {**images, **public_images}, repo, origin, https_port, http_port)

    lis.write_environment = environment
    os.environ["GOROOT"] = str(prior.GOROOT)
    os.environ["PATH"] = str(prior.GOROOT / "bin") + os.pathsep + os.environ["PATH"]
    try:
        lis.up(argparse.Namespace(workspace=JAVA_WORKSPACE, port=port, java_home=Path("/opt/homebrew/opt/openjdk@21"), go=prior.GOROOT / "bin/go"))
        seeded = docker("exec", "-i", PROJECT + "-identity-database-1", "sh", "-c", 'exec psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"',
                        input=f"INSERT INTO users(id,phone_number) VALUES ('{prior.publisher['subject']}','{prior.publisher['phone']}');")
        assert seeded.returncode == 0, "publisher user seed refused"
        import local_routing_fixture as routing
        routing.DB = PROJECT + "-database-1"
        routing.VOLUME = prior.ROUTING_VOLUME
        routing.IMAGE = prior.ROUTING_IMAGE
        shutil.copytree(prior.RETAINED / "routing-graph", lis.RUNTIME / "routing-graph")
        work = lis.RUNTIME / "routing-fixture"
        work.mkdir(mode=0o700, exist_ok=True)
        shutil.copyfile(prior.RETAINED / "routing-fixture/profile-corpus.json", work / "profile-corpus.json")
        sys.argv = ["local_routing_fixture.py"]
        routing.main()
        enable_release_admin()
        result = docker("cp", PROJECT + "-proxy-1:/data/caddy/pki/authorities/local/root.crt", ROOT / ".tools/next-java-combined-runtime/caddy-root.pem")
        assert result.returncode == 0
        safe = {"project": PROJECT, "origin": f"https://localhost:{port}", "subnet": prior.INGRESS_SUBNET, "maps_head": maps_head, "java_heads": heads, "images": {}}
        for service in SERVICES:
            name = containers(service)[0]
            image = docker("inspect", "--format", "{{.Image}}", name).stdout.strip()
            safe["images"][service] = docker("image", "inspect", "--format", "{{.Id}}", image).stdout.strip()
        (OUT / "runtime.json").write_text(json.dumps(safe, indent=2) + "\n")
        print(json.dumps({"project": PROJECT, "origin": safe["origin"], "ready": True}))
    except BaseException:
        failure = lis.RUNTIME / "last-failure.log"
        logs = OUT / "logs"
        logs.mkdir(exist_ok=True)
        if failure.is_file():
            shutil.copyfile(failure, logs / "startup-last-failure.log")
        diagnostics = []
        for service in (*SERVICES, "proxy"):
            for name in containers(service):
                inspected = docker("inspect", "--format", "{{json .State}}", name)
                tail = docker("logs", "--tail", "80", name)
                path = logs / f"startup-{name.removeprefix(PROJECT + '-')}.log"
                path.write_text(tail.stdout + tail.stderr)
                diagnostics.append({"container": name, "state": json.loads(inspected.stdout), "log_receipt": str(path.relative_to(ROOT))})
        (logs / "startup-diagnostics.json").write_text(json.dumps(diagnostics, indent=2) + "\n")
        down("startup-failure")
        raise


def down(label="cleanup"):
    if prior.owned_containers() or (lis.RUNTIME / "compose.env").exists():
        subprocess.run([*lis.compose_command(), "down", "--volumes", "--remove-orphans", "--timeout", "10"], capture_output=True, timeout=180)
    volume = docker("volume", "inspect", "--format", "{{json .Labels}}", prior.ROUTING_VOLUME)
    if volume.returncode == 0 and json.loads(volume.stdout).get("maps.local.feature") == "routing":
        docker("volume", "rm", prior.ROUTING_VOLUME)
    for tag in (PROJECT + "-identity:current", PROJECT + "-gateway:current", PROJECT + "-maps:current", PROJECT + "-public:current", PROJECT + "-assets:current", prior.ROUTING_IMAGE):
        docker("image", "rm", tag)
    path = ROOT / ".tools/next-java-combined-runtime"
    if path.exists():
        for child in path.rglob("*"):
            if not child.is_symlink():
                child.chmod(0o700 if child.is_dir() else 0o600)
        shutil.rmtree(path)
    left = {
        "containers": prior.owned_containers(),
        "volumes": docker("volume", "ls", "-q", "--filter", "label=com.docker.compose.project=" + PROJECT).stdout.split(),
        "networks": docker("network", "ls", "-q", "--filter", "label=com.docker.compose.project=" + PROJECT).stdout.split(),
    }
    (OUT / "logs").mkdir(exist_ok=True)
    (OUT / "logs" / f"{label}.json").write_text(json.dumps({"project": PROJECT, "remaining": left, "passed": not any(left.values())}, indent=2) + "\n")
    print(json.dumps({"project": PROJECT, "remaining": left}))
    if any(left.values()):
        raise SystemExit("owned resources remain")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["up", "down", "release-admin"])
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--label", default="cleanup")
    args = parser.parse_args()
    if args.action == "release-admin":
        enable_release_admin()
    else:
        up(args.port or lis.free_port()) if args.action == "up" else down(args.label)

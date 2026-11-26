#!/usr/bin/env python3
"""Fresh owned two-edge Java/Gateway/Go/PostGIS/routing/analysis stack for the nine-resilience batch.

Derived from execution/maps-priority/p15-t005-derivatives/harness/stack.py, which is imported unchanged for its
helpers (its receipts pin it). Differences, each needed by a target procedure:
- ApiGateway 338ab26 (fd96fe6: routes and analyses reach the edge's shared heavy budget; editor family; X-Maps-Client).
- Two edge replicas (`scale: 2`) behind the one gateway URI `https://edge:8780`. Docker's embedded DNS lists both;
  reactor-netty 1.1.19 resolves every address and tries the next one on a refused connect
  (TransportConnector.doConnect), so a replica whose listener is closed receives no traffic.
- The synthetic routing fixture is prepared with analyses (matrix, isochrones, match, optimise engines).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = ROOT / "execution/maps-priority/nine-resilience"
sys.path.insert(0, str(ROOT / "execution/maps-priority/p15-t005-derivatives/harness"))
import stack as prior  # noqa: E402  (unchanged predecessor; patches local_identity_stack on import)

lis = prior.stack
PROJECT = prior.PROJECT
JAVA_WORKSPACE = Path("/Users/parthureddy/Documents/MapsDependenciesClones.nosync/nine-resilience-java")
EXPECTED_HEADS = {
    "IdentityService": "60793156e9688972ea5815dd346cda313b8f36d0",
    "ApiGateway": "338ab266fb422085fafda4318763b91c216e2bde",
    "Deployment": "b066ead809f7b0246b40f99654c56099142a5d13",
}
MAPS_BASE = "d80ddfb68"
EDGES = 2
SERVICES = ("identity", "gateway", "public", "assets", "martin", "routing", "spatial", "analysis-matrix", "analysis-isochrones", "analysis-match", "analysis-optimise")
docker, run = prior.docker, prior.run


def containers(service):
    return sorted(docker("ps", "-a", "--format", "{{.Names}}", "--filter", "label=com.docker.compose.project=" + PROJECT, "--filter", "label=com.docker.compose.service=" + service).stdout.split())


def enable_road_publication():
    """XC-T002 needs published road metadata on public route inspection, which the edge mounts only
    with reviewed_road_publication (internal/edge/routing.go); earlier batches set it the same way."""
    path = lis.PRIVATE / "routing-config.json"
    value = json.loads(path.read_text())
    if value.get("reviewed_road_publication") is not True:
        value["reviewed_road_publication"] = True
        path.write_text(json.dumps(value, indent=2) + "\n")
        path.chmod(0o600)
    compose = lis.compose_command()
    for args in (("up", "--no-deps", "--force-recreate", "--exit-code-from", "secrets-init", "secrets-init"),
                 ("up", "--no-deps", "--force-recreate", "--detach", "--wait", "--wait-timeout", "90", "edge")):
        result = subprocess.run([*compose, *args], capture_output=True, text=True, timeout=150)
        assert result.returncode == 0, result.stderr[-2000:]
    assert len(containers("edge")) == EDGES


def up(port):
    assert ROOT.name == "MapsService-nine-resilience"
    assert not prior.owned_containers(), "owned project already has containers"
    for name, expected in EXPECTED_HEADS.items():
        repo = JAVA_WORKSPACE / name
        assert run("git", "-C", repo, "rev-parse", "HEAD").stdout.strip() == expected, name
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
            "edge": {"scale": EDGES},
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
        sys.argv = ["local_routing_fixture.py", "--analyses"]
        routing.main()
        enable_road_publication()
        result = docker("cp", PROJECT + "-proxy-1:/data/caddy/pki/authorities/local/root.crt", ROOT / ".tools/next-java-combined-runtime/caddy-root.pem")
        assert result.returncode == 0
        edges = containers("edge")
        assert len(edges) == EDGES, edges
        safe = {"project": PROJECT, "origin": f"https://localhost:{port}", "subnet": prior.INGRESS_SUBNET, "maps_head": maps_head, "java_heads": EXPECTED_HEADS,
                "edges": edges, "images": {}}
        for service in (*SERVICES, "edge"):
            name = containers(service)[0]
            image = docker("inspect", "--format", "{{.Image}}", name).stdout.strip()
            safe["images"][service] = docker("image", "inspect", "--format", "{{.Id}}", image).stdout.strip()
        assert len({docker("inspect", "--format", "{{.Image}}", e).stdout.strip() for e in edges}) == 1, "edge replicas run different images"
        (OUT / "runtime.json").write_text(json.dumps(safe, indent=2) + "\n")
        print(json.dumps({"project": PROJECT, "origin": safe["origin"], "edges": edges, "ready": True}))
    except BaseException:
        failure = lis.RUNTIME / "last-failure.log"
        logs = OUT / "logs"
        logs.mkdir(exist_ok=True)
        if failure.is_file():
            shutil.copyfile(failure, logs / "startup-last-failure.log")
        diagnostics = []
        for service in (*SERVICES, "edge", "proxy"):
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
    parser.add_argument("action", choices=["up", "down", "roads"])
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--label", default="cleanup")
    args = parser.parse_args()
    if args.action == "roads":
        enable_road_publication()
    else:
        up(args.port or lis.free_port()) if args.action == "up" else down(args.label)

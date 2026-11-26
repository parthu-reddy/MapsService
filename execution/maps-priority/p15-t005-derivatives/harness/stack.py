#!/usr/bin/env python3
"""Fresh owned Java/Gateway/Go/PostGIS/public-map/routing acceptance stack.

A copy of the next-java-combined-runtime stack whose evidence is written to this batch's folder.
ApiGateway c2cbdb1 is runtime-identical to the branch tip 33ef230, which adds one test only."""
import argparse
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
# Reused unchanged from the previous batch; its receipts pin that folder, so nothing there is edited.
PREVIOUS_HARNESS = ROOT / "execution/maps-priority/next-java-combined-runtime/harness"
sys.path.insert(0, str(ROOT / "scripts/dev"))
import local_identity_stack as stack

PROJECT = "maps-review-javacombined"
JAVA_WORKSPACE = Path("/Users/parthureddy/Documents/MapsDependenciesClones.nosync/gw-overflow-e2e-java")
RETAINED = Path("/Users/parthureddy/Documents/MapsDependenciesClones.nosync/MapsService/.tools/local-identity")
GOROOT = Path("/Users/parthureddy/Documents/MapsService.nosync/.tools/go/go1.27.3-darwin-arm64/go")
EXPECTED_HEADS = {
    "IdentityService": "60793156e9688972ea5815dd346cda313b8f36d0",
    "ApiGateway": "c2cbdb148ae8e40d0616e629669fe4df2173614f",
}
# Maps main 6e092d4 carries the progress-based upload limits whose gateway side is ApiGateway c7bc7f7.
MAPS_BASE = "6e092d467"
SOURCE_PATHS = ("cmd", "internal", "deploy", "scripts", "config", "go.mod", "go.sum")
INGRESS_SUBNET = "172.30.244.0/24"
ROUTING_VOLUME = PROJECT + "-routing-inputs"
ROUTING_IMAGE = PROJECT + "-routing:local"
OVERRIDE = ROOT / ".tools/next-java-combined-runtime/compose.override.json"

stack.PROJECT = PROJECT
stack.RUNTIME = ROOT / ".tools/next-java-combined-runtime/local-identity"
stack.PRIVATE = stack.RUNTIME / "private"
stack.STATE = stack.RUNTIME / "state.json"
_original_compose = stack.compose_command
_original_environment = stack.write_environment
_original_relay_database = stack.relay_database
_original_write_config = stack.write_config
martin_password = None
publisher = None


def run(*args, **kwargs):
    return subprocess.run([str(a) for a in args], capture_output=True, text=True, timeout=kwargs.pop("timeout", 180), **kwargs)


def docker(*args, **kwargs):
    return run("docker", *args, **kwargs)


def compose_command():
    return [*_original_compose(), "--profile", "map-data", "--file", OVERRIDE]


def write_environment(state, images, repo, origin, port, http_port):
    _original_environment(state, images, repo, origin, port, http_port)
    pins = json.loads((ROOT / "config/technology/P02-candidates.json").read_text())["images"]["martin"]["platforms"]["linux/arm64"]
    replacements = {
        "MAPS_PUBLIC_IMAGE": images["public"],
        "MAPS_ASSETS_IMAGE": images["assets"],
        "MAPS_MARTIN_IMAGE": pins,
        "MAPS_MARTIN_DSN": f"postgres://martin_local:{martin_password}@database:5432/maps?sslmode=disable",
    }
    path = stack.RUNTIME / "compose.env"
    lines = [line for line in path.read_text().splitlines() if line.split("=", 1)[0] not in replacements]
    path.write_text("\n".join(lines) + "\n" + "".join(f"{key}={value}\n" for key, value in replacements.items()) + "\n")
    path.chmod(0o600)


def relay_database(go, arch, state):
    _original_relay_database(go, arch, state)
    sql = f"SET log_statement='none'; CREATE ROLE martin_local LOGIN NOINHERIT PASSWORD '{martin_password}'; GRANT maps_martin TO martin_local; GRANT CONNECT ON DATABASE maps TO martin_local; GRANT USAGE ON SCHEMA tiles_public TO martin_local; GRANT EXECUTE ON FUNCTION tiles_public.public_fixture(integer,integer,integer,json) TO martin_local;"
    stack.run(*stack.compose_command(), "exec", "--no-TTY", "database", "psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-U", "maps_bootstrap", "-d", "maps", input=sql)
    prepare_review_credentials()


def prepare_review_credentials():
    control = ROOT / ".tools/next-java-combined-runtime/control"
    control.mkdir(mode=0o700, parents=True, exist_ok=True)
    credentials = control / "publisher-login.json"
    credentials.write_text(json.dumps(publisher) + "\n")
    credentials.chmod(0o600)
    hashed = subprocess.run(["/usr/sbin/htpasswd", "-niBC", "12", "fixture"], input=publisher["password"] + "\n", capture_output=True, text=True, check=True, timeout=30).stdout.strip().split(":", 1)[1]
    image = docker("inspect", "--format", "{{.Image}}", PROJECT + "-database-1").stdout.strip()
    for volume in (PROJECT + "_publisher_keys", PROJECT + "_rotation_keys"):
        docker("volume", "create", "--label", "com.docker.compose.project=" + PROJECT, "--label", "com.docker.compose.volume=" + volume.removeprefix(PROJECT + "_"), volume)
    seed = docker("run", "--rm", "-i", "--network", "none", "--user", "0", "--mount", "type=volume,src=" + PROJECT + "_publisher_keys,dst=/factor", "--entrypoint", "/bin/sh", image, "-c", "umask 077; cat > /factor/password-hash && chown 1000:1000 /factor/password-hash", input=hashed + "\n")
    assert seed.returncode == 0
    generated = docker("run", "--rm", "--network", "none", "--user", "0", "--mount", "type=volume,src=" + PROJECT + "_rotation_keys,dst=/rotation", "--entrypoint", "/bin/sh", image, "-c", "set -e; umask 077; openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out /rotation/local-2-private.pem 2>/dev/null; openssl pkey -in /rotation/local-2-private.pem -pubout -out /rotation/local-2-public.pem; chown 1000:1000 /rotation/*.pem; chmod 0400 /rotation/*.pem")
    assert generated.returncode == 0


def write_config(state, origin):
    _original_write_config(state, origin)
    path = stack.PRIVATE / "java-adapter.json"
    value = json.loads(path.read_text())
    value["reviewed_machine_exports"] = True
    path.write_text(json.dumps(value, indent=2) + "\n")
    path.chmod(0o600)


stack.compose_command = compose_command
stack.write_environment = write_environment
stack.relay_database = relay_database
stack.write_config = write_config


def owned_containers():
    return docker("ps", "-aq", "--filter", "label=com.docker.compose.project=" + PROJECT).stdout.split()


def prepare_public(port):
    origin = f"https://localhost:{port}"
    for name in ("public-maps", "map-assets"):
        target = stack.RUNTIME / name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(RETAINED / name, target)
        for directory in (target / "snapshot", target / "bundle"):
            manifest = directory / "manifest.json"
            if manifest.exists():
                value = json.loads(manifest.read_text())
                assert value["synthetic"] is True and value["production_admitted"] is False
    snapshot = (stack.RUNTIME / "public-maps/snapshot/manifest.json").read_bytes()
    tile = origin + "/public/" + hashlib.sha256(snapshot).hexdigest() + "/basemap.json"
    for relative in ("public-maps/public.json", "map-assets/assets.json"):
        path = stack.RUNTIME / relative
        value = json.loads(path.read_text())
        value["public_url"] = origin + "/"
        if "tilejson" in value:
            value["tilejson"] = tile
        path.write_text(json.dumps(value, indent=2) + "\n")


def build_public_images():
    images = {}
    env = dict(os.environ, **stack.go_environment(), GOOS="linux", GOARCH="arm64")
    with tempfile.TemporaryDirectory(prefix="maps-combined-public-") as out:
        for name in ("public", "assets"):
            binary = "maps-" + name
            target = Path(out) / binary
            stack.run(GOROOT / "bin/go", "build", "-trimpath", "-o", target, "./cmd/" + binary, env=env)
            tag = f"{PROJECT}-{name}:current"
            stack.image_from(PREVIOUS_HARNESS / ("Dockerfile." + name), {binary: target}, tag)
            images[name] = tag
    return images


def up(port):
    global martin_password, publisher
    assert ROOT.name == "MapsService-next-java-combined-runtime"
    assert not owned_containers(), "owned project already has containers"
    for name, expected in EXPECTED_HEADS.items():
        repo = JAVA_WORKSPACE / name
        assert run("git", "-C", repo, "rev-parse", "HEAD").stdout.strip() == expected
        assert not run("git", "-C", repo, "status", "--porcelain").stdout.strip()
    assert run("git", "-C", ROOT, "merge-base", "--is-ancestor", MAPS_BASE, "HEAD").returncode == 0
    assert not run("git", "-C", ROOT, "status", "--porcelain", "--", *SOURCE_PATHS).stdout.strip(), "uncommitted Maps source"
    maps_head = run("git", "-C", ROOT, "rev-parse", "HEAD").stdout.strip()
    martin_password = secrets.token_hex(32)
    publisher = {"subject": str(uuid.uuid4()), "phone": "9000" + str(secrets.randbelow(1_000_000)).zfill(6), "password": secrets.token_urlsafe(28)}
    stack.RUNTIME.mkdir(mode=0o700, parents=True, exist_ok=True)
    prepare_public(port)
    OVERRIDE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    OVERRIDE.write_text(json.dumps({
        "services": {
            # Every harness actor signs in from the one proxy address; the production default (30 per
            # client per hour) would refuse the matrix's ~40 OTP/login requests. Fixture-only budget.
            "gateway": {"environment": {"MAPS_GATEWAY_TRUSTED_PROXIES": INGRESS_SUBNET, "MAPS_GATEWAY_SIGN_IN_CLIENT_RPH": "600"}},
            "martin": {"volumes": [str(stack.RUNTIME / "public-maps/snapshot") + ":/snapshot:ro"]},
            "public": {"depends_on": {"martin": {"condition": "service_healthy"}}},
            "identity": {
                "environment": {
                    "SPRING_CONFIG_ADDITIONAL_LOCATION": "optional:file:/run/maps-rotation/application-maps.yml",
                    "IDENTITY_MAPS_PUBLISHERSUBJECT": publisher["subject"],
                    "IDENTITY_MAPS_PUBLISHERPASSWORDFILE": "/run/maps-publisher/password-hash",
                },
                "volumes": ["rotation_keys:/run/maps-rotation:ro", "publisher_keys:/run/maps-publisher:ro"],
            },
        },
        "volumes": {"rotation_keys": {}, "publisher_keys": {}},
        "networks": {"ingress": {"ipam": {"config": [{"subnet": INGRESS_SUBNET}]}}},
    }, indent=2) + "\n")
    public_images = build_public_images()
    original_maps_image = stack.maps_image

    def maps_image(go, arch, tag):
        result = original_maps_image(go, arch, tag)
        return result

    stack.maps_image = maps_image
    original_up = stack.up

    def add_images(args):
        nonlocal public_images
        # The public images are already source-built; write_environment receives them below.
        return original_up(args)

    original_write = stack.write_environment

    def environment(state, images, repo, origin, https_port, http_port):
        original_write(state, {**images, **public_images}, repo, origin, https_port, http_port)

    stack.write_environment = environment
    os.environ["GOROOT"] = str(GOROOT)
    os.environ["PATH"] = str(GOROOT / "bin") + os.pathsep + os.environ["PATH"]
    try:
        add_images(argparse.Namespace(workspace=JAVA_WORKSPACE, port=port, java_home=Path("/opt/homebrew/opt/openjdk@21"), go=GOROOT / "bin/go"))
        # IdentityService admits the publisher factor only for the configured subject,
        # so that Java user must exist before its OTP login (as the P10-T025 stack did).
        seeded = docker("exec", "-i", PROJECT + "-identity-database-1", "sh", "-c", 'exec psql -X -q -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"', input=f"INSERT INTO users(id,phone_number) VALUES ('{publisher['subject']}','{publisher['phone']}');")
        assert seeded.returncode == 0, "publisher user seed refused"
        import local_routing_fixture as routing
        routing.DB = PROJECT + "-database-1"
        routing.VOLUME = ROUTING_VOLUME
        routing.IMAGE = ROUTING_IMAGE
        shutil.copytree(RETAINED / "routing-graph", stack.RUNTIME / "routing-graph")
        work = stack.RUNTIME / "routing-fixture"
        work.mkdir(mode=0o700, exist_ok=True)
        shutil.copyfile(RETAINED / "routing-fixture/profile-corpus.json", work / "profile-corpus.json")
        sys.argv = ["local_routing_fixture.py"]
        routing.main()
        result = docker("cp", PROJECT + "-proxy-1:/data/caddy/pki/authorities/local/root.crt", ROOT / ".tools/next-java-combined-runtime/caddy-root.pem")
        assert result.returncode == 0
        state = json.loads(stack.STATE.read_text())
        safe = {"project": PROJECT, "origin": f"https://localhost:{port}", "subnet": INGRESS_SUBNET, "maps_head": maps_head, "java_heads": EXPECTED_HEADS, "images": {}}
        for service in ("identity", "gateway", "edge", "public", "assets", "martin", "routing"):
            image = docker("inspect", "--format", "{{.Image}}", f"{PROJECT}-{service}-1").stdout.strip()
            safe["images"][service] = docker("image", "inspect", "--format", "{{.Id}}", image).stdout.strip()
        (ROOT / "execution/maps-priority/p15-t005-derivatives/runtime.json").write_text(json.dumps(safe, indent=2) + "\n")
        print(json.dumps({"project": PROJECT, "origin": safe["origin"], "ready": True}))
    except BaseException:
        failure = stack.RUNTIME / "last-failure.log"
        if failure.is_file():
            shutil.copyfile(failure, ROOT / "execution/maps-priority/p15-t005-derivatives/startup-last-failure.log")
        diagnostics = []
        for service in ("identity", "gateway", "edge", "public", "assets", "martin", "routing", "proxy"):
            inspected = docker("inspect", "--format", "{{json .State}}", f"{PROJECT}-{service}-1")
            if inspected.returncode == 0:
                logs = docker("logs", "--tail", "80", f"{PROJECT}-{service}-1")
                logfile = ROOT / f"execution/maps-priority/p15-t005-derivatives/startup-{service}.log"
                logfile.write_text(logs.stdout + logs.stderr)
                diagnostics.append({"service": service, "state": json.loads(inspected.stdout), "log_receipt": str(logfile.relative_to(ROOT))})
        (ROOT / "execution/maps-priority/p15-t005-derivatives/startup-diagnostics.json").write_text(json.dumps(diagnostics, indent=2) + "\n")
        down()
        raise


def down():
    if owned_containers() or (stack.RUNTIME / "compose.env").exists():
        subprocess.run([*stack.compose_command(), "down", "--volumes", "--remove-orphans", "--timeout", "10"], capture_output=True, timeout=180)
    volume = docker("volume", "inspect", "--format", "{{json .Labels}}", ROUTING_VOLUME)
    if volume.returncode == 0:
        labels = json.loads(volume.stdout)
        if labels.get("maps.local.feature") == "routing":
            docker("volume", "rm", ROUTING_VOLUME)
    for tag in (PROJECT + "-identity:current", PROJECT + "-gateway:current", PROJECT + "-maps:current", PROJECT + "-public:current", PROJECT + "-assets:current", ROUTING_IMAGE):
        docker("image", "rm", tag)
    for path in (ROOT / ".tools/next-java-combined-runtime",):
        if path.exists():
            for child in path.rglob("*"):
                if not child.is_symlink():
                    child.chmod(0o700 if child.is_dir() else 0o600)
            shutil.rmtree(path)
    left = {
        "containers": owned_containers(),
        "volumes": docker("volume", "ls", "-q", "--filter", "label=com.docker.compose.project=" + PROJECT).stdout.split(),
        "networks": docker("network", "ls", "-q", "--filter", "label=com.docker.compose.project=" + PROJECT).stdout.split(),
    }
    receipt = ROOT / "execution/maps-priority/p15-t005-derivatives/cleanup.json"
    receipt.write_text(json.dumps({"project": PROJECT, "remaining": left, "passed": not any(left.values())}, indent=2) + "\n")
    print(json.dumps({"project": PROJECT, "remaining": left}))
    if any(left.values()):
        raise SystemExit("owned resources remain")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["up", "down"])
    parser.add_argument("--port", type=int, default=0)
    args = parser.parse_args()
    up(args.port or stack.free_port()) if args.action == "up" else down()

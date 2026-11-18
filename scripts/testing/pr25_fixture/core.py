#!/usr/bin/env python3
"""Start the isolated core of the portable PR25 review composition.

Reuses the application's production/local-identity recipes and exact built
images. This prepares real authority and database services, not acceptance
evidence. A later fixture stage supplies the owned public/domain data.
"""
import argparse
import hashlib
import http.client
import json
import os
from pathlib import Path
import secrets
import shutil
import socket
import ssl
import sys
import time
import subprocess

import bootstrap

ROOT, WORK, CLONES = bootstrap.ROOT, bootstrap.WORK, bootstrap.CLONES
sys.path.insert(0, str(ROOT / "scripts/dev"))
import local_identity_stack as stack

PROJECT = "maps-review-p0503nine"
RUNTIME = ROOT / ".tools/local-identity"
ORIGIN = "https://maps-review.test"
stack.PROJECT, stack.RUNTIME = PROJECT, RUNTIME
stack.PRIVATE, stack.STATE = RUNTIME / "private", RUNTIME / "state.json"


def owned():
    if not stack.STATE.is_file():
        raise RuntimeError("prepare this owned review core first")
    state = json.loads(stack.STATE.read_text())
    if state.get("portable_review_owner") != PROJECT:
        raise RuntimeError("runtime belongs to another fixture")
    return state


def compose():
    command = stack.compose_command() + ["--file", RUNTIME / "portable-core.json"]
    if (RUNTIME / "portable-domains.json").exists():
        command += ["--file", RUNTIME / "portable-domains.json"]
    if (RUNTIME / "portable-analyses.json").exists():
        command += ["--file", RUNTIME / "portable-analyses.json"]
    return command


def prepare():
    if stack.STATE.exists():
        raise RuntimeError("runtime already prepared; refusing to replace it")
    images = json.loads((WORK / "core-images.json").read_text())
    if os.uname().machine != "x86_64" or images["postgis"]["image"] != bootstrap.POSTGIS:
        raise RuntimeError("review platform and explicit database pin required")
    old = os.umask(0o077)
    try:
        stack.PRIVATE.mkdir(parents=True, exist_ok=True)
        (RUNTIME / "web").mkdir(mode=0o755, exist_ok=True)
        RUNTIME.chmod(0o700)
        state = {name: secrets.token_hex(32) for name in [
            "store_password", "database_password", "relay_password",
            "identity_db_password", "hmac_secret", "auction_secret"]}
        state.update(portable_review_owner=PROJECT, identity_port=stack.free_port(),
                     port=stack.free_port())
        stack.STATE.write_text(json.dumps(state))
        java_home = Path(shutil.which("java")).resolve().parents[1]
        stack.certificates(java_home, state["store_password"])
        stack.write_config(state, ORIGIN)
        app_images = {"maps": images["app"]["image_id"],
                      **{s: images[s]["image_id"] for s in ["identity", "gateway"]}}
        stack.write_environment(state, app_images, CLONES, ORIGIN, state["port"], stack.free_port())
        envfile = RUNTIME / "compose.env"
        values = dict(line.split("=", 1) for line in envfile.read_text().splitlines())
        values["MAPS_POSTGIS_IMAGE"] = bootstrap.POSTGIS
        values["MAPS_LOCAL_IDENTITY_CACHE_IMAGE"] = bootstrap.REDIS
        values["MAPS_PROXY_IMAGE"] = bootstrap.CADDY
        values["MAPS_PUBLIC_HOST"] = "maps-review.test"
        envfile.write_text("".join(f"{key}={value}\n" for key, value in values.items()))
        caddy = (ROOT / "deploy/Caddyfile.production.example").read_text()
        caddy = caddy[caddy.index("{$MAPS_PUBLIC_HOST}"):]
        caddy = caddy.replace("{$MAPS_PUBLIC_HOST} {",
                              "https://maps-review.test {\n tls internal\n encode gzip", 1)
        (RUNTIME / "Caddyfile").write_text("{\n skip_install_trust\n}\n" + caddy)
        # Public configuration must be readable by the capability-restricted
        # proxy; private authority material remains under the private directory.
        (RUNTIME / "Caddyfile").chmod(0o644)
        overlay = {
            "services": {
                "gateway": {"environment": {"MAPS_GATEWAY_TRUSTED_PROXIES": "172.30.249.10/32"}},
                "proxy": {"networks": {"ingress": {
                    "aliases": ["maps-review.test"], "ipv4_address": "172.30.249.10"}}},
            },
            "networks": {"ingress": {"ipam": {"config": [{"subnet": "172.30.249.0/24"}]}}},
        }
        (RUNTIME / "portable-core.json").write_text(json.dumps(overlay, indent=2) + "\n")
    finally:
        os.umask(old)


def start():
    state = owned()
    go = Path(bootstrap.output(["go", "env", "GOROOT"])) / "bin/go"
    # The existing migrator uses the base compose set. No service exposes a
    # public database port; migration reaches this owned database internally.
    stack.run(*compose(), "up", "--detach", "--wait", "database")
    existing = stack.run(*compose(), "exec", "--no-TTY", "database", "psql", "-X", "-At",
                         "-U", "maps_bootstrap", "-d", "maps", "-c",
                         "SELECT count(*) FROM pg_roles WHERE rolname='relay_runtime'").strip()
    if existing == "0":
        stack.relay_database(go, "amd64", state)
    elif existing == "1":
        # A prior core start may have completed migration before a different
        # service failed. Verify migrations again; never recreate/rotate roles.
        tool, dsn = RUNTIME / "maps-db", stack.PRIVATE / "operator-dsn"
        stack.run(go, "build", "-trimpath", "-o", tool, "./cmd/maps-db",
                  env={**stack.go_environment(), "GOOS": "linux", "GOARCH": "amd64"})
        dsn.write_text(f"postgres://maps_bootstrap:{state['database_password']}@127.0.0.1:5432/maps?sslmode=disable")
        dsn.chmod(0o600)
        stack.run(*compose(), "cp", tool, "database:/tmp/maps-db")
        stack.run(*compose(), "cp", dsn, "database:/tmp/operator-dsn")
        try:
            stack.run(*compose(), "exec", "--no-TTY", "database", "/tmp/maps-db",
                      "--dsn-file", "/tmp/operator-dsn", "--local-insecure", "migrate")
        finally:
            stack.run(*compose(), "exec", "--no-TTY", "database", "rm", "-f",
                      "/tmp/maps-db", "/tmp/operator-dsn")
            dsn.unlink(missing_ok=True)
    else:
        raise RuntimeError("owned relay role inventory is invalid")
    stack.run(*compose(), "up", "--detach", "--wait", "--wait-timeout", "200",
              "identity", "edge", "spatial", "routing", "gateway", timeout=260)
    stack.run(*compose(), "up", "--detach", "--force-recreate", "--no-deps", "proxy", timeout=30)
    verify_proxy(state)
    print("Owned authority core started; domain/public fixture preparation is still required.")


def verify_proxy(state):
    target = RUNTIME / "ingress-root.pem"
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        result = subprocess.run(list(map(str, compose() + [
            "cp", "proxy:/data/caddy/pki/authorities/local/root.crt", target])),
            capture_output=True, timeout=5)
        if result.returncode == 0:
            connection = http.client.HTTPSConnection(
                "maps-review.test", state["port"], timeout=3,
                context=ssl.create_default_context(cafile=str(target)))
            connection._create_connection = lambda *a, **kw: socket.create_connection(
                ("127.0.0.1", state["port"]), timeout=3)
            try:
                connection.request("GET", "/healthz")
                response = connection.getresponse()
                response.read(1024)
                if response.status == 404:
                    (WORK / "core-ingress-check.json").write_text(json.dumps({
                        "status": "passed", "verified_tls": True,
                        "origin": ORIGIN, "closed_operator_path_status": 404,
                        "browser_acceptance": False,
                    }, indent=2) + "\n")
                    return
            except OSError:
                pass
            finally:
                connection.close()
        time.sleep(0.5)
    raise RuntimeError("owned ingress did not answer its verified TLS closed-path probe")


def refresh_images():
    owned()
    images = json.loads((WORK / "core-images.json").read_text())
    for name, digest in images["app"]["inputs_sha256"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise RuntimeError("Maps build inputs changed; rebuild before refreshing")
    file = RUNTIME / "compose.env"
    values = dict(line.split("=", 1) for line in file.read_text().splitlines())
    values.update(
        MAPS_APP_IMAGE=images["app"]["image_id"],
        MAPS_GATEWAY_IMAGE=images["gateway"]["image_id"],
        MAPS_LOCAL_IDENTITY_IMAGE=images["identity"]["image_id"],
        MAPS_POSTGIS_IMAGE=bootstrap.POSTGIS,
        MAPS_LOCAL_IDENTITY_CACHE_IMAGE=bootstrap.REDIS,
        MAPS_PROXY_IMAGE=bootstrap.CADDY,
    )
    file.write_text("".join(f"{key}={value}\n" for key, value in values.items()))
    (RUNTIME / "Caddyfile").chmod(0o644)


def stop():
    owned()
    # Stop only this exact project. Preserve private files and data volumes so
    # a failed verification can be diagnosed without erasing the first failure.
    stack.run(*compose(), "stop", "--timeout", "10", timeout=90)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "refresh-images", "start", "stop"])
    args = parser.parse_args()
    if args.action == "prepare":
        prepare()
    elif args.action == "start":
        start()
    elif args.action == "refresh-images":
        refresh_images()
    else:
        stop()


if __name__ == "__main__":
    main()

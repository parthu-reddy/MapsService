#!/usr/bin/env python3
"""Run one source-bound desktop selection in a fresh, normally trusted Chromium."""
import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

import actors
import bootstrap
import core
from inventory import SCENARIOS

ROOT, WORK = bootstrap.ROOT, bootstrap.WORK
NAME = core.PROJECT + "-chromium"


def call(command, **options):
    return subprocess.run(list(map(str, command)), capture_output=True, text=True, **options)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--procedure", required=True, choices=sorted(SCENARIOS),
                        help="Run exactly one original procedure per real client.")
    parser.add_argument("--client-ip", required=True,
                        help="Unused review client address; do not reuse within one hour.")
    parser.add_argument("--budget-seconds", type=int, default=1200)
    args = parser.parse_args()
    if not 30 <= args.budget_seconds <= 1200:
        parser.error("browser budget outside the existing runner bounds")
    ip = ipaddress.ip_address(args.client_ip)
    if ip not in ipaddress.ip_network("172.30.249.0/24") or not 100 <= int(str(ip).split(".")[-1]) <= 199:
        parser.error("explicit review client address required")
    core.owned()
    if not (actors.CONTROL / "ready.json").is_file():
        raise RuntimeError("the owned full fixture is not ready")
    if call(["docker", "inspect", NAME]).returncode == 0:
        raise RuntimeError("another review browser is present; refusing to replace it")
    # OTP and login each spend one of the Gateway's 30 hourly sign-in
    # requests. Browser contexts do not isolate that real-client bucket.
    # Reserve even failed attempts conservatively; never reset production limits.
    leases = WORK / "browser-client-leases"
    leases.mkdir(exist_ok=True)
    lease = leases / str(ip)
    if lease.exists() and time.time() - lease.stat().st_mtime < 3600:
        raise RuntimeError("review client already reserved within the last hour; choose an unused address")
    lease.write_text(args.procedure + "\n")
    certutil = Path(shutil.which("certutil") or "").resolve()
    if not certutil.is_file() or not str(certutil).startswith("/nix/store/"):
        raise RuntimeError("the immutable Nix NSS trust tool is required")
    package = certutil.parent.parent
    closure = subprocess.check_output(["nix-store", "--query", "--requisites", str(package)], text=True).splitlines()
    if not closure or any(not p.startswith("/nix/store/") or not Path(p).is_dir() for p in closure):
        raise RuntimeError("NSS immutable dependency closure unavailable")
    cert = actors.CONTROL / "browser-test-ca.crt"
    copied = call(["docker", "cp", core.PROJECT + "-proxy-1:/data/caddy/pki/authorities/local/root.crt", cert])
    if copied.returncode or "BEGIN CERTIFICATE" not in cert.read_text():
        raise RuntimeError("owned ingress certificate unavailable")
    cert.chmod(0o644)  # A public certificate, readable by the restricted browser.
    metadata = {
        "image": bootstrap.PLAYWRIGHT, "trust_tool": str(certutil), "trust_tool_closure": closure,
        "trust_tool_sha256": hashlib.sha256(certutil.read_bytes()).hexdigest(),
        "ingress_root_sha256": hashlib.sha256(cert.read_bytes()).hexdigest(),
        "certificate_exception": False,
    }
    (WORK / "browser-toolchain.json").write_text(json.dumps(metadata, indent=2) + "\n")
    script = f"""set -eu
mkdir -p /reviewhome/.pki/nssdb
env -u NODE_EXTRA_CA_CERTS node -e "fetch('https://maps-review.test/').then(() => process.exit(1), e => {{ if(!['UNABLE_TO_VERIFY_LEAF_SIGNATURE','UNABLE_TO_GET_ISSUER_CERT_LOCALLY','SELF_SIGNED_CERT_IN_CHAIN'].includes(e.cause?.code)) process.exit(2) }})"
{certutil} -N --empty-password -d sql:/reviewhome/.pki/nssdb
{certutil} -A -d sql:/reviewhome/.pki/nssdb -n maps-review-test-root -t 'C,,' -i /fixture/root.crt
node -e "async function w(){{for(let i=0;i<30;i++){{try{{const r=await Promise.all([fetch('https://maps-review.test/'),fetch('https://maps-review.test/api/v1/maps-session/session')]);if(r.every(x=>x.status===200))return;}}catch{{}}await new Promise(r=>setTimeout(r,1000));}}process.exit(1);}}w();"
exec node /fixture/browser.cjs
"""
    command = [
        "docker", "run", "--detach", "--name", NAME, "--label", "maps.local.feature=p05-complete-browser",
        "--label", "maps.review.owner=" + core.PROJECT,
        "--network", core.PROJECT + "_ingress", "--ip", args.client_ip, "--publish", "127.0.0.1::3000",
        "--read-only", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "--tmpfs", "/tmp:rw,exec,nosuid,size=256m", "--tmpfs", "/reviewhome:rw,nosuid,size=64m",
        "--shm-size", "768m", "--cpus", "2.5", "--memory", "2g", "--pids-limit", "448",
        "-e", "HOME=/reviewhome", "-e", "NODE_EXTRA_CA_CERTS=/fixture/root.crt",
    ]
    for path in closure:
        command += ["--mount", "type=bind,src=" + path + ",dst=" + path + ",readonly"]
    for source, target in [
        (cert, "/fixture/root.crt"),
        (ROOT / "scripts/testing/pr25_fixture/browser.cjs", "/fixture/browser.cjs"),
        (ROOT / "tests/e2e/node_modules", "/pw/node_modules"),
    ]:
        command += ["--mount", "type=bind,src=" + str(source) + ",dst=" + target + ",readonly"]
    command += ["--entrypoint", "/bin/sh", bootstrap.PLAYWRIGHT, "-c", script]
    cid = ""
    try:
        result = call(command, timeout=30)
        if result.returncode:
            raise RuntimeError("unable to start the pinned browser")
        cid = result.stdout.strip()
        deadline = time.monotonic() + 50
        while True:
            logs = call(["docker", "logs", cid], timeout=5)
            if "Review browser ready" in logs.stdout:
                break
            running = call(["docker", "inspect", "--format", "{{.State.Running}}", cid], timeout=5)
            if running.stdout.strip() != "true" or time.monotonic() >= deadline:
                raise RuntimeError("browser trust/bootstrap failed; isolated logs retained")
            time.sleep(0.5)
        address = call(["docker", "port", cid, "3000/tcp"], timeout=5).stdout.strip()
        if not re.fullmatch(r"127\.0\.0\.1:[0-9]+", address):
            raise RuntimeError("owned browser endpoint was not loopback-only")
        env = {**os.environ, "PW_TEST_CONNECT_WS_ENDPOINT": "ws://" + address + "/maps-review",
               "MAPS_LIVE_COMPOSE_PROJECT": core.PROJECT, "MAPS_REVIEW_FIXTURE_PROFILE": "pr25-portable"}
        result = subprocess.run([
            "python3", "scripts/e2e/maps_session.py", "--origin", core.ORIGIN, "--live-stack",
            "--project", "chromium-desktop", "--grep", r"original " + args.procedure + r"\b",
            "--budget-seconds", str(args.budget_seconds),
        ], env=env, timeout=args.budget_seconds + 160)
        raise SystemExit(result.returncode)
    finally:
        if cid:
            logs = call(["docker", "logs", cid], timeout=10)
            path = WORK / "logs" / ("browser-" + str(time.time_ns()) + ".log")
            path.write_text(logs.stdout + logs.stderr)
            call(["docker", "rm", "--force", cid], timeout=20)


if __name__ == "__main__":
    main()

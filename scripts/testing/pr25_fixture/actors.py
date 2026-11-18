"""Prepare the original publisher MFA, rotation, key canary and sentinel inputs."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import uuid
import zipfile

import bootstrap
import core

ROOT, WORK = bootstrap.ROOT, bootstrap.WORK
CONTROL = WORK / "control"


def prepare():
    core.owned()
    CONTROL.mkdir(mode=0o700, exist_ok=True)
    login = CONTROL / "publisher-login.json"
    if login.exists():
        raise RuntimeError("publisher fixture already prepared; refusing credential rotation")
    target = ROOT / ".tools/p05-complete/control"
    if target.exists() or target.is_symlink():
        raise RuntimeError("another original-procedure controller is present")
    sentinel = core.PROJECT + "-sentinel"
    if subprocess.run(["docker", "volume", "inspect", sentinel], capture_output=True).returncode == 0:
        raise RuntimeError("independent sentinel already exists; refusing to overwrite it")
    publisher = {"subject": str(uuid.uuid4()), "phone": "9000" + str(secrets.randbelow(1000000)).zfill(6),
                 "password": secrets.token_urlsafe(28)}
    old = os.umask(0o077)
    try:
        login.write_text(json.dumps(publisher))
        identity, = (bootstrap.CLONES / "IdentityService/target").glob("*-SNAPSHOT.jar")
        classes = WORK / "password-classpath"
        classes.mkdir(exist_ok=True)
        with zipfile.ZipFile(identity) as archive:
            libs = [n for n in archive.namelist() if n.startswith("BOOT-INF/lib/")
                    and Path(n).name.startswith(("spring-security-crypto-", "spring-jcl-", "commons-logging-"))]
            if not any(Path(n).name.startswith("spring-security-crypto-") for n in libs):
                raise RuntimeError("built Java password verifier dependency absent")
            for name in libs:
                (classes / Path(name).name).write_bytes(archive.read(name))
        source = WORK / "ReviewPassword.java"
        source.write_text(
            "import org.springframework.security.crypto.bcrypt.BCrypt;\n"
            "class ReviewPassword { public static void main(String[] args) throws Exception {\n"
            "String p = new java.io.BufferedReader(new java.io.InputStreamReader(System.in)).readLine();\n"
            "System.out.println(BCrypt.hashpw(p, BCrypt.gensalt(12))); } }\n")
        result = subprocess.run(["java", "--class-path", str(classes / "*"), str(source)],
                                input=publisher["password"] + "\n", text=True,
                                capture_output=True, timeout=30, check=True)
        if not result.stdout.startswith("$2a$12$"):
            raise RuntimeError("native Java publisher password hash was not generated")
        (core.stack.PRIVATE / "publisher-password-hash").write_text(result.stdout)
        core.stack.run("openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048",
                       "-out", core.stack.PRIVATE / "local-2-private.pem")
        core.stack.run("openssl", "pkey", "-in", core.stack.PRIVATE / "local-2-private.pem",
                       "-pubout", "-out", core.stack.PRIVATE / "local-2-public.pem")
    finally:
        os.umask(old)
    core.stack.run(*core.compose(), "exec", "--no-TTY", "identity-database",
                   "psql", "-X", "-q", "-v", "ON_ERROR_STOP=1", "-U", "identity_local",
                   "-d", "identity_db", input=(
                       f"INSERT INTO users(id,phone_number) VALUES('{publisher['subject']}','{publisher['phone']}');"))
    # The existing browser helpers use this protected control location.
    target.parent.mkdir(parents=True, exist_ok=True)
    target.symlink_to(CONTROL, target_is_directory=True)
    bootstrap.call("create-independent-sentinel", [
        "docker", "volume", "create", "--label", "maps.local.feature=p03-sentinel",
        "--label", "maps.local.owner=" + core.PROJECT, sentinel])
    bootstrap.call("seed-independent-sentinel", [
        "docker", "run", "--rm", "--network", "none", "--user", "0",
        "--mount", "type=volume,src=" + sentinel + ",dst=/sentinel",
        "--entrypoint", "/bin/sh", bootstrap.POSTGIS, "-c",
        "set -e; head -c 65536 /dev/urandom > /sentinel/user-data.bin; "
        "sha256sum /sentinel/user-data.bin > /sentinel/user-data.sha256"])
    (CONTROL / "sentinel.json").write_text(json.dumps({"volume": sentinel}) + "\n")
    return publisher


def overlay(publisher):
    return {
        "services": {
            "secrets-init": {
                "volumes": ["p10_publisher:/publisher", "rotation_keys:/rotation"],
                "entrypoint": ["sh", "-c",
                    "set -eu; sh /install-secrets.sh; "
                    "install -o 1000 -g 1000 -m 0400 /source/publisher-password-hash /publisher/password-hash; "
                    "install -o 1000 -g 1000 -m 0400 /source/local-2-private.pem /rotation/local-2-private.pem; "
                    "install -o 1000 -g 1000 -m 0400 /source/local-2-public.pem /rotation/local-2-public.pem"],
            },
            "identity": {
                "environment": {
                    "IDENTITY_MAPS_PUBLISHERSUBJECT": publisher["subject"],
                    "IDENTITY_MAPS_PUBLISHERPASSWORDFILE": "/run/maps-publisher/password-hash",
                    "SPRING_CONFIG_ADDITIONAL_LOCATION": "optional:file:/run/maps-rotation/",
                },
                "volumes": ["p10_publisher:/run/maps-publisher:ro", "rotation_keys:/run/maps-rotation:ro"],
            },
            "keys-canary": {
                "image": bootstrap.PLAYWRIGHT, "restart": "no", "read_only": True,
                "user": "65534:65534", "cap_drop": ["ALL"],
                "security_opt": ["no-new-privileges:true"], "mem_limit": "96m", "cpus": 0.25,
                "networks": {name: {"aliases": ["keys-canary.maps-review.test"]}
                             for name in ["identity_egress", "identity_data"]},
                "entrypoint": ["node", "-e",
                    "require('http').createServer((q,r)=>{console.log('KEY_FETCH '+q.method+' '+q.url.slice(0,80));"
                    "r.writeHead(404);r.end();}).listen(8080,()=>console.log('KEY_CANARY_READY'))"],
            },
        },
        "volumes": {"p10_publisher": {}, "rotation_keys": {}},
    }

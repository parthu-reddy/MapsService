#!/usr/bin/env python3
"""Run the relay actor-admission concurrency test on an owned socket-only PostgreSQL cluster.

No imported or production database is used. The real relay migration supplies
the table/role permissions. --baseline-ref uses a temporary Go build overlay,
without changing source files, to retain a named failing assertion.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-ref")
    parser.add_argument("--go", default=shutil.which("go"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    output = args.output or ROOT / "evidence/integration/relay-admission" / stamp
    output.mkdir(parents=True, exist_ok=False)
    commands = []
    status = "failed"
    native = Path("internal/identity/java_admission_native_test.go")
    production = Path("internal/identity/java_store.go")
    migration = Path("internal/platform/database/sql/migrations/0032_browser_identity_relays.sql")
    inputs = {str(p): hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
              for p in (native, production, migration)}

    def call(name, command, *, env=None, input=None, required=True):
        result = subprocess.run(list(map(str, command)), cwd=ROOT, env=env,
                                input=input, text=True, capture_output=True, timeout=180)
        (output / (name + ".log")).write_text(result.stdout + result.stderr)
        commands.append({"name": name, "exit_code": result.returncode})
        if required and result.returncode:
            raise RuntimeError(name + " failed; evidence retained")
        return result

    with tempfile.TemporaryDirectory(prefix="maps-relay-admission-") as directory:
        private = Path(directory)
        cluster, sockets = private / "db", private / "socket"
        sockets.mkdir(mode=0o700)
        started = False
        try:
            call("postgres-version", ["postgres", "--version"])
            call("initialize", ["initdb", "-D", cluster, "-A", "trust", "-U", "maps_review",
                                "--no-locale", "--encoding=UTF8"])
            # Local Unix socket only; no network listener and no project secrets.
            options = shlex.join(["-k", str(sockets), "-h", "", "-c", "max_connections=12"])
            call("start", ["pg_ctl", "-D", cluster, "-l", private / "postgres.log",
                           "-w", "start", "-o", options])
            started = True
            sql = ("CREATE SCHEMA platform; CREATE ROLE maps_relay; "
                   "CREATE TABLE platform.application_schema(version integer);\n"
                   + (ROOT / migration).read_text())
            call("schema", ["psql", "-X", "-v", "ON_ERROR_STOP=1", "-h", sockets,
                            "-U", "maps_review", "-d", "postgres"], input=sql)
            dsn = private / "dsn"
            dsn.write_text(f"host={sockets} user=maps_review dbname=postgres sslmode=disable")
            dsn.chmod(0o600)
            env = dict(os.environ, MAPS_JAVA_RELAY_TEST_OPERATOR_DSN=str(dsn), GOMAXPROCS="2")
            command = [args.go, "test", "-race", "-count=1", "-timeout=30s",
                       "-run", "^TestActorAdmissionConcurrentInsert$", "-v"]
            if args.baseline_ref:
                original = subprocess.run(["git", "show", args.baseline_ref + ":" + str(production)],
                                          cwd=ROOT, text=True, capture_output=True, check=True).stdout
                overlay_source = private / "java_store.go"
                overlay_source.write_text(original)
                inputs["baseline_java_store.go"] = hashlib.sha256(original.encode()).hexdigest()
                overlay = private / "overlay.json"
                overlay.write_text(json.dumps({"Replace": {str(ROOT / production): str(overlay_source)}}))
                command += ["-overlay", str(overlay)]
            result = call("regression", command + ["./internal/identity"], env=env, required=False)
            status = "passed" if result.returncode == 0 else "failed"
        finally:
            if started:
                call("cleanup", ["pg_ctl", "-D", cluster, "-m", "immediate", "-w", "stop"])
            (output / "report.json").write_text(json.dumps({
                "status": status, "baseline_ref": args.baseline_ref, "inputs_sha256": inputs,
                "commands": commands, "scope": __doc__.split("\n")[0],
                "production_ready": False,
            }, indent=2) + "\n")
    print(output / "report.json")
    return 0 if status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())

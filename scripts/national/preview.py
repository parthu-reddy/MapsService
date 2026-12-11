#!/usr/bin/env python3
"""Owned loopback country preview lifecycle; never publishes a release."""
import argparse
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import secrets
import signal
import socket
import subprocess
import sys
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/dev"))
from owned_process import run, install_cancellation


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "stop", "status"])
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--build", type=Path)
    parser.add_argument("--qa", type=Path)
    parser.add_argument("--port", type=int, default=8830)
    args = parser.parse_args()
    assert 1024 <= args.port <= 65533
    runtime, receipt = args.runtime.resolve(), args.receipt.resolve()
    runtime.mkdir(parents=True, exist_ok=True)
    receipt.mkdir(parents=True, exist_ok=False)
    lock = (runtime / "lifecycle.lock").open("a+")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    state_path = runtime / "state.json"
    state = json.loads(state_path.read_text()) if state_path.exists() else {}
    rid = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
    report = {"status": "running", "action": args.action, "run_id": rid, "commands": [], "production_ready": False}
    source_files = [Path(__file__), ROOT/"go.mod", ROOT/"go.sum", ROOT/"config/technology/P02-candidates.json", ROOT/"apps/web/package-lock.json", ROOT/"apps/web/country.html", ROOT/"apps/web/vite.country.config.ts", ROOT/"scripts/dev/maplibre-assets.mjs", *list((ROOT/"internal").rglob("*.go")), *list((ROOT/"cmd/maps-country-preview").glob("*.go")), *[p for p in (ROOT/"apps/web/src").rglob("*") if p.is_file()]]
    report["inputs_sha256"] = {str(p.relative_to(ROOT)):sha(p) for p in source_files}
    for source_file in source_files:
        snapshot=receipt/"sources"/(str(source_file.relative_to(ROOT))+".snapshot")
        snapshot.parent.mkdir(parents=True,exist_ok=True)
        snapshot.write_bytes(source_file.read_bytes())
    env = dict(os.environ, GOTOOLCHAIN="local", GOTELEMETRY="off", GOPATH=str(ROOT / ".tools/go-path"), GOCACHE=str(ROOT / ".tools/go-cache"), GOFLAGS="-mod=readonly", GOMAXPROCS="2", npm_config_cache=str(ROOT / ".tools/npm-cache"))
    def save():
        state_path.write_text(json.dumps(state, indent=2)+"\n")
        (receipt / "report.json").write_text(json.dumps(report, indent=2)+"\n")
    def call(stage, argv, timeout=120, required=True, cwd=ROOT):
        at = time.monotonic()
        p = run([str(v) for v in argv], cwd=cwd, env=env, timeout=timeout, grace=3)
        n = len(report["commands"])
        (receipt / (str(n)+".stdout")).write_text(p.stdout)
        (receipt / (str(n)+".stderr")).write_text(p.stderr)
        report["commands"].append({"operation":"country_preview_lifecycle","stage":stage,"run_id":rid,"argv":[str(v) for v in argv],"exit_code":p.returncode,"elapsed_seconds":time.monotonic()-at,"error_kind":"none" if p.returncode==0 else "command_failed"})
        save()
        if required and p.returncode:
            raise ValueError("OWNED_COMMAND_FAILED")
        return p
    def label(kind, name):
        format = '{{index .Config.Labels "mapsservice.country.preview"}}' if kind == "container" else '{{index .Labels "mapsservice.country.preview"}}'
        r = call("verify_owned_"+kind, ["docker", kind, "inspect", "--format", format, name], required=False)
        return r.returncode == 0 and r.stdout.strip() == state.get("owner")
    def stop():
        pid, binary = state.get("pid"), state.get("binary")
        if pid:
            r = call("verify_owned_process", ["ps","-p",str(pid),"-o","command="], required=False)
            expected = str(binary)+" --config "+str(runtime / "config.json")
            if r.returncode == 0 and r.stdout.strip() == expected:
                os.killpg(pid, signal.SIGTERM)
                for _ in range(50):
                    try:
                        if os.waitpid(pid, os.WNOHANG)[0]:
                            break
                    except ChildProcessError:
                        pass
                    try:
                        os.kill(pid,0)
                    except ProcessLookupError:
                        break
                    time.sleep(.1)
                else:
                    current = call("recheck_owned_process",["ps","-p",str(pid),"-o","command="],required=False)
                    if current.returncode == 0 and current.stdout.strip() == expected:
                        os.killpg(pid, signal.SIGKILL)
            elif r.returncode == 0 and "<defunct>" not in r.stdout:
                raise ValueError("PROCESS_OWNERSHIP_CHANGED")
            state.pop("pid",None)
        for kind in ["container","network"]:
            name = state.get(kind)
            if name and label(kind,name):
                if kind=="container":
                    logs=call("retain_owned_native_log",["docker","logs","--tail","100",name],required=False)
                    (receipt/"native-log.snapshot").write_text(logs.stdout+logs.stderr)
                call("remove_owned_"+kind,["docker",kind,"rm",*( ["--force"] if kind=="container" else []),name],required=False)
                state.pop(kind,None)
        save()
    def get(path):
        with urllib.request.urlopen(state["url"]+path,timeout=5) as response:
            raw=response.read(16*1024*1024+1)
            if len(raw)>16*1024*1024:
                raise ValueError("PREVIEW_RESPONSE_LIMIT")
            return raw
    install_cancellation()
    created = False
    try:
        if args.action == "stop":
            stop()
        elif args.action == "status":
            info = json.loads(get("preview.json"))
            if info["archive_sha256"] != state.get("archive_sha256"):
                raise ValueError("PREVIEW_IDENTITY_CHANGED")
            if hashlib.sha256(get(state["probe_tile_path"])).hexdigest()!=state["probe_tile_sha256"]:
                raise ValueError("PREVIEW_NATIVE_IDENTITY_CHANGED")
        else:
            if state.get("pid"):
                raise ValueError("PREVIEW_ALREADY_RUNNING")
            assert args.build and args.qa
            build, qa = args.build.resolve(), args.qa.resolve()
            proof = json.loads(qa.read_text())
            pins = json.loads((build / "build.json").read_text())
            assert proof["status"] == "passed_native_archive_semantics" and proof["archive_sha256"] == pins["archive_sha256"] and proof["source_sha256"] == pins["source_sha256"]
            assert sha(build / "basemap.mbtiles") == proof["archive_sha256"]
            assert sha(Path(str(qa)+".tile-index.bin")) == proof["tile_index_sha256"]
            for port in [args.port,args.port+1]:
                with socket.socket() as sock:
                    sock.bind(("127.0.0.1",port))
            owner = "maps-country-preview-"+secrets.token_hex(5)
            created = True
            state.update(owner=owner,container=owner,network=owner+"-net",url=f"http://127.0.0.1:{args.port}/",archive_sha256=proof["archive_sha256"],source_sha256=proof["source_sha256"])
            save()
            image = json.loads((ROOT / "config/technology/P02-candidates.json").read_text())["images"]["martin"]["platforms"]["linux/arm64"]
            # Docker Desktop cannot forward the published loopback port through
            # an internal-only bridge. Only this archive reader uses the owned
            # ordinary bridge; no host network, credentials or remote sources.
            call("create_owned_network",["docker","network","create","--label","mapsservice.country.preview="+owner,state["network"]])
            call("start_owned_martin",["docker","run","--detach","--name",owner,"--label","mapsservice.country.preview="+owner,"--network",state["network"],"--pull","never","--platform","linux/arm64","--publish",f"127.0.0.1:{args.port+1}:3000","--memory","384m","--memory-swap","384m","--cpus","1","--pids-limit","128","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges:true","--log-driver","local","--log-opt","max-size=1m","--log-opt","max-file=1","--log-opt","compress=false","--tmpfs","/tmp:rw,size=16777216","--mount",f"type=bind,src={build}/basemap.mbtiles,dst=/data/basemap.mbtiles,readonly","--mount",f"type=bind,src={ROOT}/.tools/P13/tile-adapter/20261025T004609.421120Z/assets/fonts,dst=/fonts,readonly",image,"--workers","2","--cache-size","32","--font","/fonts","/data/basemap.mbtiles"])
            for _ in range(100):
                try:
                    with urllib.request.urlopen(f"http://127.0.0.1:{args.port+1}/catalog",timeout=2) as response:
                        native_catalog=response.read(65537)
                    assert len(native_catalog)<=65536
                    (receipt/"owned-native-catalog.json").write_bytes(native_catalog)
                    break
                except OSError:
                    time.sleep(.2)
            else:
                raise ValueError("NATIVE_CATALOG_DEADLINE")
            binary = runtime / "maps-country-preview"
            call("compile_go_preview",[ROOT/".tools/go/go1.27.5-darwin-arm64/go/bin/go","build","-o",binary,"./cmd/maps-country-preview"])
            web = runtime / "web"
            call("compile_browser_preview",["node",ROOT/"apps/web/node_modules/vite/bin/vite.js","build","--config","vite.country.config.ts","--outDir",web],cwd=ROOT/"apps/web")
            config = {"preview":{"directory":str(build),"qa_file":str(qa),"qa_sha256":sha(qa),"assets_directory":str(ROOT/".tools/P13/tile-adapter/20261025T004609.421120Z/assets"),"martin_url":f"http://127.0.0.1:{args.port+1}","public_url":state["url"]},"web_directory":str(web)}
            (runtime/"config.json").write_text(json.dumps(config,indent=2)+"\n")
            state["binary"] = str(binary)
            with (runtime/"application.log").open("ab") as log:
                process = subprocess.Popen([str(binary),"--config",str(runtime/"config.json")],cwd=ROOT,env=env,stdout=log,stderr=log,start_new_session=True)
            state["pid"] = process.pid
            save()
            for _ in range(300):
                if process.poll() is not None:
                    raise ValueError("PREVIEW_STARTUP_FAILED")
                try:
                    info=json.loads(get("preview.json"))
                    if info["archive_sha256"]==proof["archive_sha256"]:
                        break
                except OSError:
                    pass
                time.sleep(.3)
            else:
                raise ValueError("PREVIEW_STARTUP_DEADLINE")
            # An actual native tile response, not merely supervisor health.
            import struct
            with Path(str(qa)+".tile-index.bin").open("rb") as file:
                first=file.read(44)
            z,x,y=struct.unpack(">III",first[:12])
            tile=get(f"public/{proof['archive_sha256']}/{z}/{x}/{y}.pbf")
            assert hashlib.sha256(tile).digest()==first[12:]
            state.update(probe_tile_path=f"public/{proof['archive_sha256']}/{z}/{x}/{y}.pbf",probe_tile_sha256=first[12:].hex())
            if any(sha(ROOT/name)!=expected for name,expected in report["inputs_sha256"].items()):
                raise ValueError("PREVIEW_BUILD_INPUTS_CHANGED")
            report["artifacts_sha256"] = {str(p.relative_to(ROOT)):sha(p) for p in [binary,runtime/"config.json",qa,*[f for f in web.rglob("*") if f.is_file()]]}
            report["archive_sha256"] = proof["archive_sha256"]
            report["tile_index_sha256"] = proof["tile_index_sha256"]
        report.update(status="passed",url=state.get("url"))
        save()
        print(json.dumps({"status":"passed","url":state.get("url"),"receipt":str(receipt)}))
    except BaseException as error:
        code=str(error) if isinstance(error,ValueError) and str(error).replace("_","").isupper() else "LIFECYCLE_FAILED"
        report.update(status="failed",error_kind=type(error).__name__,cause=code)
        save()
        if args.action=="start" and created:
            try:
                stop()
            except BaseException as cleanup_error:
                report["cleanup_error_kind"] = type(cleanup_error).__name__
                save()
        print(json.dumps({"status":"failed","error_kind":type(error).__name__,"receipt":str(receipt)}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

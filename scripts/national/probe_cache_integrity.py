#!/usr/bin/env python3
"""Reuse a verified tiny split-native fixture for distinct corruption refusals."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts/dev"))
from owned_process import run, install_cancellation


def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file,"sha256").hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture",type=Path,required=True)
    parser.add_argument("--evidence",type=Path,required=True)
    args=parser.parse_args()
    fixture,out=args.fixture.resolve(),args.evidence.resolve()
    result=json.loads((fixture/"build.json").read_text())
    profile=ROOT/"pipelines/national-basemap/NationalMapsProfile.java"
    assert result["prepared_cache_sha256"]==sha(fixture/"prepare-cache.sha256") and result["profile_sha256"]==sha(profile)
    files=[p for p in fixture.rglob("*") if p.is_file()]
    assert sum(p.stat().st_size for p in files)<1024*1024,"tiny verified fixture required"
    before={str(p.relative_to(fixture)):sha(p) for p in files}
    out.mkdir(parents=True,exist_ok=False)
    image=json.loads((ROOT/"config/technology/P02-candidates.json").read_text())["images"]["planetiler"]["platforms"]["linux/arm64"]
    cases=[]
    install_cancellation()
    for variant in ["changed_chunk","missing_dictionary"]:
        target=out/variant
        (target/"scratch").mkdir(parents=True)
        shutil.copytree(fixture/"scratch/feature.db",target/"scratch/feature.db")
        shutil.copyfile(fixture/"prepare-cache.sha256",target/"prepare-cache.sha256")
        if (fixture/"geometry-rejections.ndjson").exists():
            shutil.copyfile(fixture/"geometry-rejections.ndjson",target/"geometry-rejections.ndjson")
        if variant=="changed_chunk":
            chunk=next((target/"scratch/feature.db").glob("chunk*"))
            with chunk.open("ab") as file:file.write(b"owned-corruption")
        else:
            (target/"scratch/feature.db/feature.db.strings").unlink()
        name="maps-cache-fault-"+secrets.token_hex(5)
        argv=["docker","run","--name",name,"--label","mapsservice.cache.fault="+name,"--pull","never","--platform","linux/arm64","--network","none","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges:true","--memory","536870912","--memory-swap","536870912","--cpus","1","--pids-limit","128","--log-driver","none","--tmpfs","/tmp:rw,exec,size=67108864","--mount",f"type=bind,src={target},dst=/output","--mount",f"type=bind,src={profile},dst=/profile/NationalMapsProfile.java,readonly","--entrypoint","java",image,"-Xmx256m","-cp","@/app/jib-classpath-file","/profile/NationalMapsProfile.java","--reuse-featuredb=true","--encode-only=true","--geometry-policy=quarantine"]
        at=time.monotonic()
        try:
            native=run(argv,cwd=ROOT,timeout=20,grace=2)
            (target/"native.stdout").write_text(native.stdout)
            (target/"native.stderr").write_text(native.stderr)
            assert native.returncode!=0 and not (target/"basemap.mbtiles").exists() and not (target/"encode-cache-verified.txt").exists()
            assert "NationalMapsProfile.cacheIdentity" in native.stderr or "Prepared cache identity changed" in native.stderr
            cases.append({"variant":variant,"status":"passed_expected_refusal","argv":argv,"exit_code":native.returncode,"elapsed_seconds":time.monotonic()-at})
        finally:
            check=subprocess.run(["docker","inspect","--format",'{{index .Config.Labels "mapsservice.cache.fault"}}',name],capture_output=True,text=True,timeout=10)
            if check.returncode==0 and check.stdout.strip()==name:
                subprocess.run(["docker","rm","--force",name],capture_output=True,text=True,timeout=10,check=True)
    assert all(sha(fixture/name)==digest for name,digest in before.items())
    report={"status":"passed","scope":"Two independent corrupted copies of the exact current tiny native split cache refuse before archive creation. Original verified fixture unchanged; no country/source admission.","cases":cases,"fixture_sha256":before,"profile_sha256":sha(profile),"runner_sha256":sha(Path(__file__)),"production_ready":False}
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"status":"passed","cases":len(cases)}))


if __name__=="__main__":
    main()

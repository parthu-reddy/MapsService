#!/usr/bin/env python3
"""Bounded source-engineering recovery of an exact sealed native feature cache.

No domain HTTP service, source admission or publication. Preserves the failed
attempt; verifies its source/profile/policy lineage and every cache byte.
"""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import signal
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts/dev"))
from owned_process import install_cancellation
IMAGE=json.loads((ROOT/"config/technology/P02-candidates.json").read_text())["images"]["planetiler"]["platforms"]["linux/arm64"]
RUN_ID=secrets.token_hex(16)
STARTED=time.monotonic()
STAGE="review_documents"


def sha(path):
    assert path.is_file() and not path.is_symlink()
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()


def document(path,limit=65536):
    assert path.is_file() and not path.is_symlink() and path.stat().st_size<=limit
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError("AMBIGUOUS_DOCUMENT")
            result[key]=value
        return result
    return json.loads(path.read_text(),object_pairs_hook=unique)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ["source","profile","prepared","policy","approval","output"]:parser.add_argument("--"+name,type=Path,required=True)
    global STAGE
    a=parser.parse_args();started=time.monotonic();run_id=RUN_ID;name="maps-national-encode-"+run_id;status="failed";child=None
    for path in [a.source,a.profile,a.prepared,a.policy,a.approval,a.output.parent]:assert path.is_absolute() and path.resolve()==path
    p,approval,pins=document(a.policy),document(a.approval),document(a.prepared/"pins.json")
    policy_sha=sha(a.policy)
    assert approval["policy_sha256"]==policy_sha and approval["source_sha256"]==p["source_sha256"] and approval["source_use_reviewed"] is True and approval["resource_limits_authorized"] is True and approval["production_authorized"] is False and approval["source_use"]=="inactive_local_basemap_development"
    reviewed=datetime.datetime.fromisoformat(approval["reviewed_at_utc"]);assert datetime.timedelta(minutes=-1)<datetime.datetime.now(datetime.timezone.utc)-reviewed<datetime.timedelta(hours=24)
    assert p["engine_image"]==IMAGE and p["local_development_only"] is True and p["geometry_policy"]=="quarantine" and p["maxzoom"]==14
    assert 512*2**20<=p["memory_bytes"]<=4*2**30 and 128<=p["heap_mib"]<=1536 and p["heap_mib"]*2**20<p["memory_bytes"]-256*2**20 and 1<=p["cpus"]<=2 and 1<=p["timeout_seconds"]<=5400 and p["disk_bytes"]<=32*2**30 and p["minimum_host_free_bytes"]>=8*2**30 and 16<=p["archive_bytes"]<=12*2**30
    assert p["sqlite_cache_kib"]==65536 and p["sqlite_temp_store"]=="FILE"
    assert pins["engine_image"]==IMAGE and pins["source_sha256"]==p["source_sha256"] and pins["profile_sha256"]==p["profile_sha256"] and sha(a.source)==p["source_sha256"] and a.source.stat().st_size==p["source_bytes"] and sha(a.profile)==p["profile_sha256"]
    STAGE="verify_prepared_cache"
    assert sha(a.prepared/"prepare-cache.sha256")==p["prepared_cache_sha256"]
    seal=(a.prepared/"prepare-cache.sha256").read_text();assert len(seal)<=1000000
    cache=a.prepared/"scratch/feature.db";assert cache.is_dir() and not cache.is_symlink()
    cache_bytes=0;sealed_names=[]
    for line in seal.splitlines():
        fields=line.split('\t')
        if len(fields)==3:
            filename,size,digest=fields;assert filename==Path(filename).name and filename.startswith(("chunk","feature.db."));file=cache/filename;assert file.stat().st_size==int(size) and sha(file)==digest;cache_bytes+=int(size);sealed_names.append(filename)
        elif fields[0]=="profile":assert fields[1]==p["profile_sha256"]
        elif fields[0]=="geometry_ledger":assert fields[1]==sha(a.prepared/"geometry-rejections.ndjson")
        else:raise ValueError("INVALID_CACHE_SEAL")
    assert sorted(sealed_names)==sorted(f.name for f in cache.iterdir()) and cache_bytes<p["disk_bytes"]
    assert shutil.disk_usage(a.output.parent).free>=p["disk_bytes"]+p["minimum_host_free_bytes"]
    endpoint=subprocess.check_output(["docker","context","inspect","--format","{{.Endpoints.docker.Host}}"],text=True,timeout=10).strip();assert endpoint.startswith("unix://") and not os.environ.get("DOCKER_HOST") and not os.environ.get("DOCKER_CONTEXT")
    a.output.mkdir(mode=0o700);(a.output/"scratch/feature.db").mkdir(parents=True)
    shutil.copyfile(a.prepared/"prepare-cache.sha256",a.output/"prepare-cache.sha256");shutil.copyfile(a.prepared/"geometry-rejections.ndjson",a.output/"geometry-rejections.ndjson")
    (a.output/"pins.json").write_text(json.dumps(dict(run_id=run_id,source_sha256=p["source_sha256"],profile_sha256=p["profile_sha256"],policy_sha256=policy_sha,engine_image=IMAGE,prepared_attempt=str(a.prepared),prepared_cache_sha256=p["prepared_cache_sha256"]),indent=2)+'\n')
    worker='java -Xmx'+str(p['heap_mib'])+'m -XX:+UseSerialGC -XX:MaxDirectMemorySize=268435456 -XX:ActiveProcessorCount='+str(p['cpus'])+' -cp @/app/jib-classpath-file /profile/NationalMapsProfile.java "$@"; code=$?; cat /sys/fs/cgroup/memory.peak > /output/memory-peak.txt; cat /sys/fs/cgroup/memory.events > /output/memory-events.txt; exit "$code"'
    argv=["docker","run","--name",name,"--label","mapsservice.national.job="+name,"--pull","never","--platform","linux/arm64","--network","none","--read-only","--cap-drop","ALL","--security-opt","no-new-privileges:true","--memory",str(p['memory_bytes']),"--memory-swap",str(p['memory_bytes']),"--cpus",str(p['cpus']),"--pids-limit","256","--log-driver","none","--tmpfs","/tmp:rw,exec,size=268435456","--mount",f"type=bind,src={a.source},dst=/input/source.osm.pbf,readonly","--mount",f"type=bind,src={a.profile},dst=/profile/NationalMapsProfile.java,readonly","--mount",f"type=bind,src={a.output},dst=/output","--mount",f"type=bind,src={cache},dst=/output/scratch/feature.db,readonly","--entrypoint","/bin/sh",IMAGE,"-c",worker,"worker","--reuse-featuredb=true","--encode-only=true","--geometry-policy=quarantine","--minzoom=0","--maxzoom=14","--threads="+str(p['cpus']),"--mmap-temp=false","--tmpdir=/output/scratch","--download=false","--fetch-wikidata=false","--mbtiles-cache-size=-65536","--mbtiles-temp-store=FILE","--bounds="+','.join(str(v) for v in p['bounds'])]
    (a.output/"command.json").write_text(json.dumps({'argv':argv,'runner_sha256':sha(Path(__file__))},indent=2)+'\n')
    install_cancellation()
    try:
        STAGE="native_encoding"
        with (a.output/"native.log").open('x') as log:
            child=subprocess.Popen(argv,cwd=ROOT,stdout=log,stderr=log,start_new_session=True)
            while child.poll() is None:
                time.sleep(1);files=[f for f in a.output.rglob('*') if f.is_file()];total=sum(f.stat().st_size for f in files)+cache_bytes
                if time.monotonic()-started>p['timeout_seconds'] or total>p['disk_bytes'] or len(files)+len(sealed_names)>p['max_files'] or (a.output/'native.log').stat().st_size>8*2**20 or shutil.disk_usage(a.output).free<p['minimum_host_free_bytes']:raise ValueError('RESOURCE_OR_DEADLINE_LIMIT')
        assert child.returncode==0
        STAGE="seal_outputs"
        archive=a.output/'basemap.mbtiles';assert 16<=archive.stat().st_size<=p['archive_bytes']
        with archive.open('rb') as f:assert f.read(16)==b'SQLite format 3\0'
        peak=int((a.output/'memory-peak.txt').read_text());assert 0<peak<=p['memory_bytes'] and (a.output/'encode-cache-verified.txt').read_text()==p['prepared_cache_sha256']
        assert sha(a.source)==p['source_sha256'] and sha(a.profile)==p['profile_sha256']
        rows=[json.loads(line) for line in (a.output/'geometry-rejections.ndjson').read_text().splitlines()];assert len(rows)<=100000 and all(r['cause']=='UNSUPPORTED_POLYGON_GEOMETRY' for r in rows)
        result=dict(status='native_built_pending_cartographic_qa',run_id=run_id,source_sha256=p['source_sha256'],profile_sha256=p['profile_sha256'],policy_sha256=policy_sha,archive_sha256=sha(archive),archive_bytes=archive.stat().st_size,memory_peak_bytes=peak,elapsed_seconds=time.monotonic()-started,production_admitted=False,activated=False,rejected_display_geometries=len(rows),geometry_rejections_sha256=sha(a.output/'geometry-rejections.ndjson'),prepared_cache_sha256=p['prepared_cache_sha256'])
        (a.output/'build.json').write_text(json.dumps(result,indent=2)+'\n');status='passed';print(json.dumps(result));print(json.dumps({'operation':'prepared_country_encode','stage':'complete','run_id':run_id,'elapsed_seconds':time.monotonic()-started,'error_kind':'none'}),file=sys.stderr)
    finally:
        check=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "mapsservice.national.job"}}',name],capture_output=True,text=True,timeout=10)
        if check.returncode==0 and check.stdout.strip()==name:
            subprocess.run(['docker','stop','--time','2',name],capture_output=True,timeout=10)
            state=subprocess.run(['docker','inspect','--format','{{json .State}}',name],capture_output=True,text=True,timeout=10)
            if state.returncode==0:
                native=json.loads(state.stdout);(a.output/'native-exit.json').write_text(json.dumps({'exit_code':native['ExitCode'],'oom_killed':native['OOMKilled']},indent=2)+'\n')
            subprocess.run(['docker','rm','--force',name],capture_output=True,timeout=10,check=True)
        if child and child.poll() is None:child.wait(timeout=10)
        if status!='passed':(a.output/'failure.json').write_text(json.dumps({'status':'failed_retained','run_id':run_id,'elapsed_seconds':time.monotonic()-started,'activated':False},indent=2)+'\n')


if __name__=='__main__':
    try:main()
    except Exception as error:
        print(json.dumps({'operation':'prepared_country_encode','stage':STAGE,'run_id':RUN_ID,'elapsed_seconds':time.monotonic()-STARTED,'error_kind':type(error).__name__,'code':'ENCODE_FAILED_RETAINED'}),file=sys.stderr)
        raise SystemExit(1)

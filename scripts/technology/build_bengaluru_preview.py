#!/usr/bin/env python3
"""Capped regional Planetiler build; preserve each pilot/city attempt separately."""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', type=Path, required=True)
    ap.add_argument('--kind', choices=['pilot', 'city'], required=True)
    ap.add_argument('--pilot-receipt', type=Path)
    a = ap.parse_args()
    a.run = a.run.resolve()
    root_report = a.run / 'report.json'
    context = json.loads(root_report.read_text())
    runtime = ROOT / context['runtime']
    rid = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out = a.run / ('build-' + a.kind) / rid
    work = runtime / ('build-' + a.kind) / rid
    out.mkdir(parents=True)
    work.mkdir(parents=True)
    scratch, result = work / 'scratch', work / 'result'
    scratch.mkdir()
    result.mkdir()
    report = dict(status='running', run_id=rid, kind=a.kind, commands=[], errors=[], production_ready=False)
    image = json.loads((ROOT / 'config/technology/P02-candidates.json').read_text())['images']['planetiler']['platforms']['linux/arm64']
    profile = ROOT / 'experiments/P02/bengaluru-city/profile.yml'
    source = runtime / 'city.osm.pbf'
    label = 'mapsservice.bengaluru.preview=' + rid
    name = 'maps-bengaluru-build-' + rid.lower().replace('.', '-')
    created = False
    started = time.monotonic()

    def save():
        report['artifacts_sha256'] = {str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p != out / 'report.json'}
        (out / 'report.json').write_text(json.dumps(report, indent=2)+'\n')

    def call(stage, argv, timeout=90, required=True):
        at = time.monotonic()
        p = subprocess.run([str(v) for v in argv], cwd=ROOT, env=dict(os.environ,TMPDIR=str(runtime/'tmp')),capture_output=True,text=True,timeout=timeout)
        (out / (stage+'.stdout')).write_text(p.stdout)
        (out / (stage+'.stderr')).write_text(p.stderr)
        report['commands'].append(dict(operation='bengaluru_build',stage=stage,run_id=rid,argv=[str(v) for v in argv],exit_code=p.returncode,elapsed_seconds=time.monotonic()-at,error_kind='none' if not p.returncode else 'command_failed'))
        save()
        if p.returncode and required:
            raise ValueError(stage+' failed; retained output')
        return p

    try:
        extract = json.loads((a.run / 'city-extraction.json').read_text())
        if extract['status'] != 'passed' or sha(source) != extract['output_sha256'] or shutil.disk_usage(ROOT).free < 8*1024**3:
            raise ValueError('source identity or regional free-space gate')
        if a.kind == 'pilot':
            pilot = work / 'city.osm.pbf'
            call('pilot-extract',[ROOT/'.tools/pyosmium/bin/python',ROOT/'scripts/sources/extract_bengaluru_preview.py','--source',source,'--sha256',sha(source),'--bbox','77.55,12.92,77.66,13.04','--output',pilot,'--report',out/'pilot-extract.json'],timeout=180)
            source = pilot
            bounds = [77.55,12.92,77.66,13.04]
        else:
            if a.pilot_receipt:
                verified=json.loads(a.pilot_receipt.read_text())
                if verified['status']!='passed' or verified['profile_sha256']!=sha(profile) or sha(ROOT/verified['archive'])!=verified['archive_sha256'] or verified['worker_peak_bytes']>=2*1024**3:
                    raise ValueError('pilot artifact verification drift')
            else:
                pilot_reports = sorted((a.run / 'build-pilot').glob('*/report.json'))
                if not pilot_reports or json.loads(pilot_reports[-1].read_text())['status'] != 'passed':
                    raise ValueError('measured passing regional pilot required')
            bounds = context['bounds']
        memory = 2*1024**3 if a.kind=='pilot' else 3*1024**3
        heap = '1200m' if a.kind=='pilot' else '2g'
        worker = work / 'worker.sh'
        worker.write_text('''#!/bin/sh
set +e
java -cp @/app/jib-classpath-file com.onthegomap.planetiler.Main generate-custom --schema=/profile.yml "$@"
result=$?
cat /sys/fs/cgroup/memory.peak > /output/memory-peak.txt
exit "$result"
''')
        archive = result / 'bengaluru.mbtiles'
        argv=['docker','create','--name',name,'--label',label,'--pull','never','--platform','linux/arm64','--network','none','--hostname','bengaluru-build','--add-host','bengaluru-build:127.0.0.1',
              '--memory',str(memory),'--memory-swap',str(memory),'--cpus','2','--pids-limit','256','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,exec,size=134217728',
              '--env','JAVA_TOOL_OPTIONS=-Xmx'+heap+' -Duser.timezone=UTC',
              '--mount','type=bind,src='+str(source.resolve())+',dst=/input/city.osm.pbf,readonly',
              '--mount','type=bind,src='+str(profile)+',dst=/profile.yml,readonly',
              '--mount','type=bind,src='+str(worker)+',dst=/worker.sh,readonly',
              '--mount','type=bind,src='+str(scratch)+',dst=/work',
              '--mount','type=bind,src='+str(result)+',dst=/output',
              '--entrypoint','/bin/sh',image,'/worker.sh','--output=/output/bengaluru.mbtiles','--tmpdir=/work/tmp','--bounds='+','.join(map(str,bounds)),
              '--minzoom=8','--maxzoom=14','--threads=2','--download=false','--fetch-wikidata=false']
        report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),source,profile,worker,ROOT/'config/technology/P02-candidates.json']}
        report['budget']=dict(memory_bytes=memory,heap=heap,cpus=2,working_bytes=4*1024**3,minimum_free_bytes=7*1024**3,seconds=600)
        report['image_pin']=image
        call('create-worker',argv)
        created=True
        print(json.dumps(dict(operation='bengaluru_build',stage='native_build',event='started',kind=a.kind,run_id=rid)),flush=True)
        at=time.monotonic()
        with (out/'native-build.stdout').open('w') as stdout,(out/'native-build.stderr').open('w') as stderr:
            p=subprocess.Popen(['docker','start','--attach',name],cwd=ROOT,stdout=stdout,stderr=stderr)
            while p.poll() is None:
                size=sum(v.stat().st_size for v in work.rglob('*') if v.is_file())
                if size>4*1024**3 or shutil.disk_usage(ROOT).free<7*1024**3 or time.monotonic()-at>600:
                    subprocess.run(['docker','stop','--time','3',name],capture_output=True,timeout=15)
                    p.wait(timeout=10)
                    raise ValueError('native build resource/deadline gate')
                time.sleep(1)
        report['commands'].append(dict(operation='bengaluru_build',stage='native_build',run_id=rid,argv=['docker','start','--attach',name],exit_code=p.returncode,elapsed_seconds=time.monotonic()-at))
        call('worker-state',['docker','inspect','--format','{{json .State}}',name])
        if p.returncode or not archive.exists():
            raise ValueError('native build failed; first logs retained')
        with sqlite3.connect('file:'+str(archive.resolve())+'?mode=ro',uri=True) as db:
            metadata=dict(db.execute('SELECT name,value FROM metadata'))
            count=db.execute('SELECT count(*) FROM tiles').fetchone()[0]
            zooms=dict(db.execute('SELECT zoom_level,count(*) FROM tiles GROUP BY zoom_level'))
        if not count or 14 not in zooms or int(metadata['minzoom'])!=8:
            raise ValueError('incomplete multizoom archive')
        report.update(status='passed',archive=str(archive.relative_to(ROOT)),archive_sha256=sha(archive),archive_bytes=archive.stat().st_size,tile_count=count,tiles_by_zoom=zooms,metadata=metadata,
                      worker_peak_bytes=int((result/'memory-peak.txt').read_text()),elapsed_seconds=time.monotonic()-started,bounds=bounds,
                      scope='Measured local cartography build only; not production/source/India acceptance.')
        if a.kind=='city':
            context['city_build']=str((out/'report.json').relative_to(ROOT))
            context['status']='city_archive_built'
        else:
            context['pilot_build']=str((out/'report.json').relative_to(ROOT))
        root_report.write_text(json.dumps(context,indent=2)+'\n')
    except Exception as exc:
        report['status']='failed'
        report['errors'].append(str(exc))
    finally:
        if created:
            owner=call('worker-owner',['docker','inspect','--format','{{index .Config.Labels "mapsservice.bengaluru.preview"}}',name],required=False)
            if not owner.returncode and owner.stdout.strip()==rid:
                call('cleanup-worker',['docker','rm',name],required=False)
        report['elapsed_seconds']=time.monotonic()-started
        save()
    print(json.dumps(dict(status=report['status'],evidence=str((out/'report.json').relative_to(ROOT)),errors=report['errors'],elapsed_seconds=report['elapsed_seconds'],tile_count=report.get('tile_count'),worker_peak_bytes=report.get('worker_peak_bytes')),indent=2),flush=True)
    return report['status']!='passed'


if __name__ == '__main__':
    raise SystemExit(main())

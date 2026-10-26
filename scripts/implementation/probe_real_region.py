#!/usr/bin/env python3
"""Measured inactive actual Bengaluru pilot; never a national build or publication."""
from pathlib import Path
import argparse,datetime as dt,hashlib,json,os,secrets,shutil,sqlite3,subprocess,time

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'.tools/P02/bengaluru-city/20261025T121315.848576Z/build-pilot/20261025T122258.835109Z/city.osm.pbf'
SOURCE_SHA='301c12cfd54b2865143d9d1e2a1f60520706b654148d9ba21ae2cbe4ea8d6ac1'
EXTRACT=ROOT/'evidence/P02/bengaluru-city-preview/20261025T121315.848576Z/build-pilot/20261025T122258.835109Z/pilot-extract.json'
LABEL='mapsservice.actual-region.run'
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--reuse-builds',type=Path);args=parser.parse_args()
    rid=dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    out=ROOT/'evidence/P04/actual-region-runs'/rid;work=ROOT/'.tools/P04/actual-region'/rid
    out.mkdir(parents=True);work.mkdir(parents=True);names=[];volumes=[]
    pins=json.loads((ROOT/'config/technology/P02-candidates.json').read_text())['images']
    report=dict(status='running',run_id=rid,errors=[],commands=[],measurements={},production_admitted=False,published=False,
                budget=dict(memory_bytes=2<<30,cpus=1,seconds_per_engine=600,logical_working_bytes=6<<30,minimum_free_bytes=8<<30,physical_storage_reservation=False),
                scope='Actual 12 MB reference-complete Bengaluru development region through native tile/routing/search tooling. Separate inactive experiment; durable job workers retain their synthetic-only source gates. No national/source/cartographic/India/publication/operator/production acceptance.')
    paths=[Path(__file__),ROOT/'scripts/sources/real_region_oracle.py',ROOT/'scripts/technology/real_region_native.py',ROOT/'scripts/searchindex/native.sh',ROOT/'experiments/P02/bengaluru-city/profile.yml',ROOT/'config/technology/P02-candidates.json',ROOT/'config/searchindex/candidate-v1.json',EXTRACT]
    report['inputs_sha256']={str(p.relative_to(ROOT)):sha(p) for p in paths}
    for p in paths:
        dest=out/'sources'/(str(p.relative_to(ROOT))+'.snapshot');dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
    def save():
        report['artifacts_sha256']={str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and p.name!='report.json'}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    def call(stage,args,timeout=60,required=True):
        log_stage=stage+'-'+str(len(report['commands']))
        at=time.monotonic();p=subprocess.run([str(x) for x in args],cwd=ROOT,capture_output=True,timeout=timeout)
        (out/(log_stage+'.stdout')).write_bytes(p.stdout);(out/(log_stage+'.stderr')).write_bytes(p.stderr)
        report['commands'].append(dict(log=log_stage,operation='actual_region',stage=stage,run_id=rid,argv=[str(x) for x in args],exit_code=p.returncode,elapsed_seconds=time.monotonic()-at,error_kind='none' if not p.returncode else 'command_failed'));save()
        if p.returncode and required:raise ValueError(stage+'_failed')
        return p.stdout.decode(errors='replace')
    def create(stage,image,args,mounts=()):
        name='maps-actual-region-'+secrets.token_hex(5)+'-'+stage
        argv=['docker','create','--name',name,'--label',LABEL+'='+rid,'--platform','linux/arm64','--pull','never','--network','none','--memory','2g','--memory-swap','2g','--cpus','1','--pids-limit','256','--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,exec,size=128m']
        for src,dst,readonly in [(SOURCE,'/source.osm.pbf',True),(ROOT/'scripts/technology/real_region_native.py','/check.py',True),(out/'oracle.json','/oracle.json',True),*mounts]:
            argv+=['--mount','type=bind,src='+str(src.resolve())+',dst='+dst+(',readonly' if readonly else '')]
        argv+=args[:args.index('--image')] if '--image' in args else []
        args=args[args.index('--image')+1:] if '--image' in args else args
        call(stage+'-create',argv+['--entrypoint',args[0],image,*args[1:]])
        names.append(name);return name
    def run(stage,name,ready=False):
        at=time.monotonic();call(stage+'-start',['docker','start',name])
        while time.monotonic()-at<600:
            state=json.loads(call(stage+'-state',['docker','inspect','--format','{{json .State}}',name]))
            if not state['Running']:
                call(stage+'-logs',['docker','logs',name],required=False)
                if state['ExitCode'] or state.get('OOMKilled'):raise ValueError(stage+'_native_failed')
                break
            raw=call(stage+'-disk',['docker','exec',name,'/bin/sh','-c','du -sb /output /var/lib/postgresql /nominatim 2>/dev/null || true'],required=False)
            size=sum(int(line.split()[0]) for line in raw.splitlines() if line.split() and line.split()[0].isdigit())
            if size>6<<30 or shutil.disk_usage(ROOT).free<8<<30:raise ValueError(stage+'_disk_gate')
            if ready:
                result=call(stage+'-ready',['docker','exec',name,'python3','-c',"import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:8080/status?format=json',timeout=1).status)"],required=False)
                if result.strip()=='200':break
            time.sleep(1)
        else:raise ValueError(stage+'_deadline')
        peak=call(stage+'-memory',['docker','exec',name,'cat','/sys/fs/cgroup/memory.peak'],required=False).strip() if ready else ''
        report['measurements'][stage]=dict(elapsed_seconds=time.monotonic()-at,peak_bytes=int(peak) if peak.isdigit() else None,disk_bytes=size if 'size' in locals() else None)
        if not ready:
            metric=work/stage/'memory-peak.txt'
            report['measurements'][stage]['peak_bytes']=int(metric.read_text())
        save()
    started=time.monotonic()
    try:
        if shutil.disk_usage(ROOT).free<12<<30 or sha(SOURCE)!=SOURCE_SHA:raise ValueError('actual_source_or_budget_gate')
        predecessor=json.loads(EXTRACT.read_text())
        if predecessor['status']!='passed' or predecessor['output_sha256']!=SOURCE_SHA or predecessor['missing_references']!=0:raise ValueError('reference_complete_predecessor_required')
        report['source']=dict(path=str(SOURCE.relative_to(ROOT)),sha256=SOURCE_SHA,bytes=SOURCE.stat().st_size,extraction=str(EXTRACT.relative_to(ROOT)),extraction_sha256=sha(EXTRACT),parent_sha256=predecessor['source_sha256'],bounds=predecessor['bounds'])
        call('independent-source-oracle',[ROOT/'.tools/pyosmium/bin/python',ROOT/'scripts/sources/real_region_oracle.py',SOURCE,SOURCE_SHA,out/'oracle.json'],timeout=120)
        if args.reuse_builds:
            previous=args.reuse_builds.resolve();prior=json.loads(previous.read_text())
            if prior['source']!=report['source'] or not all(k in prior['measurements'] for k in ['tiles','routing']):raise ValueError('incomplete_source_build_reuse')
            for n,h in prior['inputs_sha256'].items():
                if n=='scripts/implementation/probe_real_region.py':continue
                if sha(ROOT/n)!=h:raise ValueError('reuse_input_drift')
            for n,h in prior['runtime_artifacts_sha256'].items():
                if sha(ROOT/n)!=h:raise ValueError('reuse_artifact_drift')
            for stage in ['tiles','routing']:
                rows=[c for c in prior['commands'] if c['stage']==stage+'-state']
                last=rows[-1];state=json.loads((previous.parent/(last['log']+'.stdout')).read_text())
                if state['Running'] or state['ExitCode'] or state.get('OOMKilled'):raise ValueError('incomplete_native_reuse')
                report['measurements'][stage]=prior['measurements'][stage]
                report['measurements'][stage]['reused']=True
                report[stage]=prior[stage]
            report['build_reuse']=dict(report=str(previous.relative_to(ROOT)),sha256=sha(previous),original_status=prior['status'],scope='Only sealed passing tile/routing stages reused; failed enclosing attempt remains failed. Search executes fresh.')
        else:
            # Fresh tile build on the same actual source, using the already reviewed
            # development profile. This does not weaken the durable worker's gate.
            tiles=work/'tiles';tiles.mkdir();profile=ROOT/'experiments/P02/bengaluru-city/profile.yml'
            tile_script=out/'tiles.sh';tile_script.write_text('''#!/bin/sh
    java -Xmx1200m -cp @/app/jib-classpath-file com.onthegomap.planetiler.Main generate-custom --schema=/profile.yml --output=/output/region.mbtiles --tmpdir=/output/tmp --bounds=77.55,12.92,77.66,13.04 --minzoom=8 --maxzoom=14 --threads=1 --download=false --fetch-wikidata=false --osm-path=/source.osm.pbf --mmap-temp=false
    result=$?
    cat /sys/fs/cgroup/memory.peak > /output/memory-peak.txt
    exit "$result"
    ''')
            # Profile's fixed source path is provided separately, read-only.
            image=pins['planetiler']['platforms']['linux/arm64']
            name=create('tiles',image,['/bin/sh','/worker.sh'],[(SOURCE,'/input/city.osm.pbf',True),(tiles,'/output',False),(profile,'/profile.yml',True),(tile_script,'/worker.sh',True)])
            run('tiles',name)
            archive=tiles/'region.mbtiles'
            with sqlite3.connect('file:'+str(archive)+'?mode=ro',uri=True) as db:
                if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('tile_sqlite_integrity')
                counts=dict(db.execute('SELECT zoom_level,count(*) FROM tiles GROUP BY zoom_level'))
            if 14 not in counts or not counts[14]:raise ValueError('tile_coverage_missing')
            report['tiles']=dict(archive=str(archive.relative_to(ROOT)),sha256=sha(archive),bytes=archive.stat().st_size,tiles_by_zoom=counts)
            routing=work/'routing';routing.mkdir();worker=out/'routing.sh'
            worker.write_text('''#!/bin/sh
    set -e
    valhalla_build_config --mjolnir-tile-dir /output/tiles --mjolnir-concurrency 1 > /output/valhalla.json
    valhalla_build_tiles -c /output/valhalla.json -j 1 /source.osm.pbf
    python3 /check.py routing > /output/proof.json
    cat /sys/fs/cgroup/memory.peak > /output/memory-peak.txt
    ''')
            image=pins['valhalla']['platforms']['linux/arm64'];name=create('routing',image,['/bin/sh','/worker.sh'],[(routing,'/output',False),(worker,'/worker.sh',True)])
            run('routing',name);report['routing']=json.loads((routing/'proof.json').read_text())
        search=work/'search';search.mkdir();candidate=search/'candidate';candidate.mkdir()
        # Native tooling autodetects PBF; original filename has no semantic role.
        shutil.copyfile(SOURCE,candidate/'source.osm.pbf')
        native_script=out/'native-search.sh'
        native_script.write_text((ROOT/'scripts/searchindex/native.sh').read_text().replace('/candidate/source.osm','/candidate/source.osm.pbf'))
        volume='maps-actual-region-db-'+secrets.token_hex(6)
        call('search-volume',['docker','volume','create','--label',LABEL+'='+rid,volume]);volumes.append(volume)
        image=json.loads((ROOT/'config/searchindex/candidate-v1.json').read_text())['engine_image']
        args=['--env','MAPS_SEARCH_FIXTURE=owned-disposable','--mount','type=volume,src='+volume+',dst=/var/lib/postgresql','--image','/bin/bash','/native.sh']
        name=create('search',image,args,[(candidate,'/candidate',True),(search,'/output',False),(native_script,'/native.sh',True)])
        run('search',name,True)
        raw=call('search-canaries',['docker','exec',name,'python3','/check.py','search'],timeout=90);report['search']=json.loads(raw)
        call('search-dump',['docker','exec',name,'/bin/bash','-c','runuser -u nominatim -- pg_dump --format=custom --no-owner nominatim > /output/index.dump'],timeout=120)
        report['search']['snapshot']=dict(path=str((search/'index.dump').relative_to(ROOT)),bytes=(search/'index.dump').stat().st_size,sha256=sha(search/'index.dump'))
        if sha(SOURCE)!=SOURCE_SHA:raise ValueError('source_changed')
        report['status']='passed'
    except Exception as error:
        report['status']='failed';report['errors'].append(str(error) if isinstance(error,ValueError) else type(error).__name__)
    finally:
        for name in reversed(names):
            owner=call('owner-'+name,['docker','inspect','--format','{{index .Config.Labels "'+LABEL+'"}}',name],required=False).strip()
            if owner==rid:
                call('logs-'+name,['docker','logs',name],required=False)
                call('cleanup-'+name,['docker','rm','--force',name],required=False)
        for name in volumes:
            owner=call('owner-'+name,['docker','volume','inspect','--format','{{index .Labels "'+LABEL+'"}}',name],required=False).strip()
            if owner==rid:call('cleanup-'+name,['docker','volume','rm',name],required=False)
        report['elapsed_seconds']=time.monotonic()-started
        report['runtime_artifacts_sha256']={str(p.relative_to(ROOT)):sha(p) for p in work.rglob('*') if p.is_file()}
        for n,h in report['inputs_sha256'].items():
            if sha(ROOT/n)!=h:report['errors'].append('source_drift:'+n);report['status']='failed'
        save()
    print(json.dumps(dict(status=report['status'],report=str((out/'report.json').relative_to(ROOT)),errors=report['errors'],measurements=report['measurements'])),flush=True)
    return report['status']!='passed'
if __name__=='__main__':raise SystemExit(main())

#!/usr/bin/env python3
"""Build one inactive tiny regional archive from a hash-pinned P04 OSM bundle.

This is bounded source/contract engineering, not an application service or a
production import job. The Go preparation command owns input validation.
"""
from pathlib import Path
import argparse
import base64
import datetime as dt
import gzip
import hashlib
import io
import json
import os
import shutil
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/dev'))
from owned_process import run as owned_run, install_cancellation
FILES = {'source.osm', 'config.json', 'source-manifest.json', 'features.geojson'}

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def now(): return dt.datetime.now(dt.timezone.utc).isoformat()
def strict(path):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result: raise ValueError('duplicate JSON key')
            result[key] = value
        return result
    return json.loads(path.read_text(), object_pairs_hook=pairs)

def bundle_inputs(bundle):
    bundle = bundle.resolve(strict=True)
    for name in FILES | {'build-inputs.json'}:
        p = bundle/name
        if p.is_symlink() or not p.is_file() or p.stat().st_size > 2097152: raise ValueError('invalid bounded bundle file '+name)
    m = strict(bundle/'build-inputs.json'); source = strict(bundle/'source-manifest.json')
    if m.get('schema_version') != 1 or m.get('transform_version') != 'osm-preserve-v1' or m.get('production_admitted') is not False:
        raise ValueError('inactive P04 bundle required')
    if source.get('synthetic') is not True or m['source'].get('synthetic') is not True: raise ValueError('actual source is not admitted')
    if source.get('crs_declared') != 'EPSG:4326' or m['source'].get('sha256') != source['sha256']:
        raise ValueError('source lineage mismatch')
    if set(m.get('artifacts_sha256', {})) != FILES: raise ValueError('exact bundle artifact set required')
    for name, expected in m['artifacts_sha256'].items():
        if sha(bundle/name) != expected: raise ValueError('bundle hash mismatch '+name)
    if m['source_manifest_sha256'] != sha(bundle/'source-manifest.json') or m['config_sha256'] != sha(bundle/'config.json'):
        raise ValueError('manifest/config lineage mismatch')
    if sha(bundle/'source.osm') != source['sha256'] or (bundle/'source.osm').stat().st_size != source['bytes']:
        raise ValueError('source byte identity mismatch')
    if m.get('input_roles') != {'graph':'source.osm','basemap':'source.osm','search':'features.geojson'}:
        raise ValueError('unexpected input role')
    return bundle, m

def build(bundle, output, platform='linux/arm64', osmium=None, worker_user=None):
    # Fail closed before creating a candidate when the bundle is incomplete.
    bundle, source = bundle_inputs(bundle)
    output = output.absolute()
    output.resolve().relative_to(ROOT)
    output.mkdir(parents=True, mode=0o700)  # Never reuse, overwrite or clean an output.
    report = dict(status='failed', started_at_utc=now(), commands=[], errors=[], production_ready=False,
                  scope='Tiny synthetic regional source-engineering archive; inactive only. No serving, styles, browser, actual-source admission or capacity acceptance.',
                  platform=platform, worker_user=worker_user, source_release=source['release_id'])
    paths = [Path(__file__), ROOT/'scripts/basemap/convert.py', ROOT/'scripts/basemap/decode.mjs',
             ROOT/'pipelines/basemap/MapsProfile.java', ROOT/'pipelines/basemap/schema.v1.json',
             ROOT/'pipelines/basemap/build-policy.v1.json', ROOT/'pipelines/basemap/worker.sh', ROOT/'config/technology/P02-candidates.json',
             ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock', ROOT/'experiments/P02/package-lock.json']
    report['inputs_sha256'] = {str(p.relative_to(ROOT)):sha(p) for p in paths}
    report['bundle_inputs_sha256'] = {name:sha(bundle/name) for name in FILES|{'build-inputs.json'}}
    policy = strict(ROOT/'pipelines/basemap/build-policy.v1.json'); limits = policy['limits']
    pins = strict(ROOT/'config/technology/P02-candidates.json')
    image = pins['images']['planetiler']['platforms'][platform]
    report['image'] = image; report['policy'] = policy
    name = 'maps-basemap-'+dt.datetime.now(dt.timezone.utc).strftime('%Y%m%d%H%M%S%f')
    label = 'mapsservice.basemap.build'; created = False
    def call(stage, argv, timeout=30, required=True):
        started = now()
        try:
            p = owned_run(argv,cwd=ROOT,timeout=timeout)
            code, out, err = p.returncode, p.stdout, p.stderr
        except subprocess.TimeoutExpired as e:
            code, out, err = 124, e.stdout or '', 'Bounded command timed out'
            if isinstance(out, bytes): out = out.decode(errors='replace')
        (output/(stage+'.stdout')).write_text(out); (output/(stage+'.stderr')).write_text(err)
        report['commands'].append(dict(name=stage,argv=argv,started_at_utc=started,finished_at_utc=now(),exit_code=code))
        if required and code: raise ValueError(stage+' failed; logs retained')
        return out, code
    try:
        if source['elements'] > limits['elements'] or source['references'] > limits['references'] or source['source']['bytes'] > limits['source_bytes']:
            raise ValueError('tiny source budget')
        endpoint, _ = call('local-engine',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://') or os.environ.get('DOCKER_HOST') or os.environ.get('DOCKER_CONTEXT'):
            raise ValueError('local Unix Docker context required')
        snapshot = output/'input'; snapshot.mkdir()
        for filename in FILES | {'build-inputs.json'}: shutil.copyfile(bundle/filename,snapshot/filename)
        # Recheck frozen copies to catch changes between inspection and copy.
        bundle_inputs(snapshot)
        if osmium is not None:
            # Explicit native converter for portable review environments. The
            # original Python converter remains the default fixture contract.
            call('converter-version',[str(osmium),'--version'])
            call('convert',[str(osmium),'cat',str(snapshot/'source.osm'),
                            '--output',str(snapshot/'source.osm.pbf')])
        else:
            call('convert',[str(ROOT/'.tools/pyosmium/bin/python'),str(ROOT/'scripts/basemap/convert.py'),str(snapshot/'source.osm'),str(snapshot/'source.osm.pbf')])
        report['pbf_sha256'] = sha(snapshot/'source.osm.pbf')
        frozen = output/'profile'; frozen.mkdir()
        for filename in ['MapsProfile.java','schema.v1.json','build-policy.v1.json','worker.sh']:
            shutil.copyfile(ROOT/'pipelines/basemap'/filename, frozen/filename)
        result = output/'archive'; result.mkdir()
        argv = ['docker','create','--name',name,'--label',label+'='+name,'--pull','never','--platform',platform,
                '--network','none','--hostname','basemap-worker','--add-host','basemap-worker:127.0.0.1',
                '--memory',str(limits['memory_bytes']),'--memory-swap',str(limits['memory_bytes']),
                '--cpus',str(limits['cpus']),'--pids-limit',str(limits['pids']),'--read-only','--cap-drop','ALL',
                '--security-opt','no-new-privileges:true','--tmpfs','/tmp:rw,exec,size=134217728',
                '--tmpfs','/work:rw,size='+str(limits['scratch_bytes']),
                '--env','JAVA_TOOL_OPTIONS=-Xmx768m -Duser.timezone=UTC',
                '--mount','type=bind,src='+str(snapshot)+',dst=/input,readonly',
                '--mount','type=bind,src='+str(frozen)+',dst=/profile,readonly',
                '--mount','type=bind,src='+str(result)+',dst=/output',
                '--entrypoint','/bin/sh',image,'/profile/worker.sh',
                '--download=false','--fetch-wikidata=false','--tmpdir=/work/tmp',
                '--output=/output/basemap.mbtiles','--bounds='+','.join(map(str,policy['bounds'])),
                '--minzoom='+str(policy['minzoom']),'--maxzoom='+str(policy['maxzoom']),
                '--threads='+str(policy['threads'])]
        if worker_user is not None:
            argv[2:2] = ['--user',worker_user]
        call('create-worker',argv); created = True
        _, build_code = call('build-archive',['docker','start','--attach',name],timeout=limits['build_seconds'],required=False)
        raw,_ = call('worker-state',['docker','inspect','--format','{{json .State}}',name]); state = json.loads(raw)
        report['worker_state'] = state
        call('worker-limits',['docker','inspect','--format','{{json .HostConfig}}',name])
        if (result/'memory.peak').is_file(): report['memory_peak_bytes'] = int((result/'memory.peak').read_text().strip())
        if (result/'scratch-kib.txt').is_file(): report['scratch_remaining_kib'] = int((result/'scratch-kib.txt').read_text().split()[0])
        if build_code or state['Running'] or state['ExitCode'] or state['OOMKilled']: raise ValueError('worker exit/oom/timeout')
        if report['memory_peak_bytes'] > limits['memory_bytes']: raise ValueError('worker memory measurement exceeds cap')
        archive = result/'basemap.mbtiles'
        if not 0 < archive.stat().st_size <= limits['archive_bytes']: raise ValueError('archive byte budget')
        tiles = []
        with sqlite3.connect('file:'+str(archive)+'?mode=ro',uri=True) as db:
            if db.execute('PRAGMA integrity_check').fetchone() != ('ok',): raise ValueError('SQLite integrity')
            metadata = dict(db.execute('SELECT name,value FROM metadata'))
            for z,x,tms,raw in db.execute('SELECT zoom_level,tile_column,tile_row,tile_data FROM tiles ORDER BY zoom_level,tile_column,tile_row'):
                if len(tiles) >= limits['tile_count'] or z < 0 or z > 14 or not(0 <= x < 2**z and 0 <= tms < 2**z): raise ValueError('tile inventory budget/address')
                if raw[:2] == b'\x1f\x8b':
                    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f: decoded = f.read(limits['tile_uncompressed_bytes']+1)
                else: decoded = raw
                if len(decoded) > limits['tile_uncompressed_bytes']: raise ValueError('uncompressed tile budget')
                tiles.append(dict(z=z,x=x,y=2**z-1-tms,base64=base64.b64encode(decoded).decode(),bytes=len(decoded)))
        if not tiles: raise ValueError('empty archive')
        report['archive'] = dict(path='archive/basemap.mbtiles',sha256=sha(archive),bytes=archive.stat().st_size,metadata=metadata,tile_count=len(tiles),max_decoded_tile_bytes=max(t['bytes'] for t in tiles))
        (output/'tiles.json').write_text(json.dumps(tiles,separators=(',',':'))+'\n')
        raw,_ = call('decode-all',['node',str(ROOT/'scripts/basemap/decode.mjs'),str(output/'tiles.json'),str(frozen/'schema.v1.json'),str(limits['tile_features'])])
        (output/'semantic-tiles.json').write_text(raw)
        report['semantic_sha256'] = sha(output/'semantic-tiles.json')
        report['status'] = 'passed'
        report['candidate'] = dict(schema='maps-basemap-v1',production_admitted=False,active=False,format='mbtiles',
                                   archive=report['archive']['path'],archive_sha256=report['archive']['sha256'],
                                   semantic_sha256=report['semantic_sha256'],schema_sha256=sha(frozen/'schema.v1.json'),
                                   profile_sha256=sha(frozen/'MapsProfile.java'),policy_sha256=sha(frozen/'build-policy.v1.json'),
                                   bounds=policy['bounds'],minzoom=0,maxzoom=14,source_release=source['release_id'],
                                   source_manifest_sha256=source['source_manifest_sha256'])
        # Publication consumers must require this file AND a passed build report.
        (output/'candidate.json').write_text(json.dumps(report['candidate'],indent=2)+'\n')
    except Exception as e:
        report['errors'].append(type(e).__name__+': '+str(e))
    finally:
        if created:
            owner,code = call('worker-owner',['docker','inspect','--format','{{index .Config.Labels "'+label+'"}}',name],required=False)
            if not code and owner.strip() == name:
                _,code = call('cleanup-worker',['docker','rm','--force',name],required=False)
                if code: report['errors'].append('owned worker cleanup failed')
            else: report['errors'].append('worker owner unavailable; resource retained')
        if report['errors']: report['status'] = 'failed'
        report['finished_at_utc'] = now()
        report['artifacts_sha256'] = {str(p.relative_to(output)):sha(p) for p in output.rglob('*') if p.is_file()}
        (output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    return report

def main():
    install_cancellation()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--bundle',type=Path,required=True); ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--platform',choices=['linux/arm64','linux/amd64'],default='linux/arm64')
    ap.add_argument('--osmium',type=Path,help='Explicit native osmium converter executable')
    ap.add_argument('--worker-user',help='Explicit UID:GID for owned native output files')
    a = ap.parse_args()
    try: report = build(a.bundle,a.output,a.platform,a.osmium,a.worker_user)
    except (ValueError,OSError,KeyError) as e:
        print(json.dumps(dict(status='rejected',error=str(e)))); return 1
    print(json.dumps(dict(status=report['status'],errors=report['errors'],evidence=str(a.output))))
    return report['status'] != 'passed'

if __name__ == '__main__': sys.exit(main())

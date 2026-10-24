#!/usr/bin/env python3
"""Build a graph/archive from the acquired tiny actual OSM sample."""
from pathlib import Path
import base64
import argparse
import datetime
import hashlib
import json
import secrets
import sqlite3
import subprocess

ROOT=Path(__file__).resolve().parents[2]


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--platform',choices=['linux/arm64','linux/amd64'],default='linux/arm64')
    args=parser.parse_args();selected=args.platform
    rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    run=ROOT/'evidence/P01/actual-osm-probes'/rid;run.mkdir(parents=True)
    data=ROOT/'.tools/P01'/rid;data.mkdir(parents=True)
    config=ROOT/'config/technology/P02-candidates.json';c=json.loads(config.read_text())
    images={name:row['platforms'][selected] for name,row in c['images'].items() if selected in row['platforms']}
    label='mapsservice.p01.run='+rid;prefix='maps-p01-'+secrets.token_hex(5)
    network=prefix+'-net';engine=prefix+'-engine';tiles=prefix+'-tiles'
    commands=[];resources=[];errors=[]
    inputs=[config,Path(__file__),ROOT/'scripts/sources/convert_actual_osm.py',
            ROOT/'data/manifests/sources/osm-bengaluru-reference-complete-sample/20261019T085207.794630Z-15b10023.json',ROOT/'scripts/sources/actual-osm-cartography.yml',ROOT/'scripts/sources/actual-osm-http-client.py',ROOT/'scripts/sources/decode-actual-tile.mjs',
            ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock',
            ROOT/'evidence/P02/pyosmium-installation.json']
    report={'run_id':rid,'started_at_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'inputs_sha256':{str(p.relative_to(ROOT)):digest(p) for p in inputs},'commands':commands,
            'runtime_directory':str(data.relative_to(ROOT)),
            'platform':selected,'runtime_mode':'native on arm64 Docker engine' if selected=='linux/arm64' else 'amd64 emulation on arm64 Docker engine',
            'scope':'Engine/file compatibility on one acquired actual OSM sample. No national coverage, source admission, browser or production acceptance.',
            'errors':errors,'resources_created':resources,'production_ready':False}

    def call(name,argv,timeout=60,required=True):
        start=datetime.datetime.now(datetime.timezone.utc).isoformat()
        try:
            p=subprocess.run(argv,text=True,capture_output=True,timeout=timeout)
            code,stdout,stderr=p.returncode,p.stdout,p.stderr
        except subprocess.TimeoutExpired as exc:
            code=124;stdout=(exc.stdout or b'').decode() if isinstance(exc.stdout,bytes) else exc.stdout or '';stderr='Timed out'
        (run/(name+'.stdout')).write_text(stdout);(run/(name+'.stderr')).write_text(stderr)
        commands.append({'name':name,'argv':argv,'started_at_utc':start,'exit_code':code})
        if required and code:raise RuntimeError(name+' failed; retained logs contain the error')
        return stdout,code

    def image_command(image):
        return ['docker','run','--rm','--label',label,'--network','none','--platform',selected,'--memory','1536m','--cpus','2',
                '--pids-limit','256','--mount','type=bind,src='+str(data)+',dst=/data',image]

    try:
        endpoint,_=call('endpoint',['docker','context','inspect','--format','{{.Endpoints.docker.Host}}'])
        if not endpoint.strip().startswith('unix://'):raise RuntimeError('Local development Docker engine required')
        call('convert',[str(ROOT/'.tools/pyosmium/bin/python'),str(ROOT/'scripts/sources/convert_actual_osm.py'),'--output-dir',str(data)])
        for fn in ('conversion.json','route-probe.json'):(run/fn).write_bytes((data/fn).read_bytes())
        raw,_=call('generate-config',image_command(images['valhalla'])+['valhalla_build_config','--mjolnir-tile-dir','/data/tiles','--mjolnir-concurrency','1','--mjolnir-tile-extract','/data/tiles.tar'])
        generated=json.loads(raw);generated['mjolnir']['tile_extract']='';generated['mjolnir']['id_table_size']=1000
        (data/'valhalla.json').write_text(json.dumps(generated,indent=2)+'\n')
        (run/'valhalla-config.json').write_text(json.dumps(generated,indent=2)+'\n')
        call('build-graph',image_command(images['valhalla'])+['valhalla_build_tiles','-c','/data/valhalla.json','/data/fixture.osm.pbf'],timeout=150)
        argv=image_command(images['planetiler']);argv[-1:-1]=['--env','JAVA_TOOL_OPTIONS=-Xmx768m','--mount','type=bind,src='+str(ROOT/'scripts/sources/actual-osm-cartography.yml')+',dst=/profile.yml,readonly']
        call('build-archive',argv+['generate-custom','--schema=/profile.yml','--output=/data/fixture.mbtiles','--tmpdir=/data/planetiler-tmp',
                                 '--minzoom=14','--maxzoom=14','--threads=2','--bounds=77.590,12.970,77.595,12.975'],timeout=150)
        with sqlite3.connect('file:'+str(data/'fixture.mbtiles')+'?mode=ro',uri=True) as db:
            report['archive']={'metadata':dict(db.execute('SELECT name,value FROM metadata')),
                               'tile_count':db.execute('SELECT count(*) FROM tiles').fetchone()[0],
                               'sha256':digest(data/'fixture.mbtiles')}
        if not 0<report['archive']['tile_count']<32:raise RuntimeError('Archive tile count outside tiny fixture budget')
        report['graph_files_sha256']={str(p.relative_to(data)):digest(p) for p in (data/'tiles').rglob('*') if p.is_file()}
        if not report['graph_files_sha256']:raise RuntimeError('No actual graph tiles built')
        call('create-network',['docker','network','create','--internal','--label',label,network]);resources.append(('network',network))
        common=['docker','run','--detach','--label',label,'--network',network,'--platform',selected,'--memory','512m','--cpus','1',
                '--pids-limit','128','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges',
                '--tmpfs','/tmp:rw,size=67108864','--mount','type=bind,src='+str(data)+',dst=/data,readonly']
        call('start-engine',common+['--name',engine,images['valhalla'],'valhalla_service','/data/valhalla.json','1']);resources.append(('container',engine))
        call('start-tiles',common+['--name',tiles,images['martin'],'/data/fixture.mbtiles']);resources.append(('container',tiles))
        raw,_=call('http-probe',['docker','run','--rm','--label',label,'--network',network,'--platform',selected,'--memory','128m','--cpus','0.5','--read-only','--cap-drop','ALL',
                               '--mount','type=bind,src='+str(data)+',dst=/data,readonly','--mount','type=bind,src='+str(ROOT/'scripts/sources/actual-osm-http-client.py')+',dst=/probe.py,readonly',
                               images['valhalla'],'python3','/probe.py','http://'+engine+':8002','http://'+tiles+':3000'],timeout=90)
        observed=json.loads(raw)
        tile=base64.b64decode(observed['tile'].pop('base64'),validate=True)
        (run/'tile.mvt').write_bytes(tile)
        report['actual']=observed
        if not tile:raise RuntimeError('Archive HTTP tile was empty')
        for name in ('route','trace_attributes','sources_to_targets'):
            if observed['engine'][name]['http_status']!=200:raise RuntimeError(name+' did not return a valid response')
        decoded,_=call('independent-tile-decode',['node',str(ROOT/'scripts/sources/decode-actual-tile.mjs'),str(run/'tile.mvt'),'roads'])
        report['decoded_tile']=json.loads(decoded)
        report['domain_assertions']=observed.get('domain_assertions',[])
        report['outcome']='passed_bounded_actual_source_interoperability_not_admitted'
    except Exception as exc:
        errors.append(type(exc).__name__+': '+str(exc));report['outcome']='failed'
    finally:
        for kind,name in reversed(resources):
            if kind=='container':
                call('logs-'+name,['docker','logs',name],required=False)
                actual,_=call('label-'+name,['docker','container','inspect','--format','{{index .Config.Labels "mapsservice.p01.run"}}',name],required=False)
                if actual.strip()==rid:call('remove-'+name,['docker','rm','--force','--volumes',name],required=False)
                else:errors.append('Container cleanup label mismatch: '+name)
            else:
                actual,_=call('network-label',['docker','network','inspect','--format','{{index .Labels "mapsservice.p01.run"}}',name],required=False)
                if actual.strip()==rid:call('remove-network',['docker','network','rm',name],required=False)
                else:errors.append('Network cleanup label mismatch')
        remaining,_=call('remaining-owned-containers',['docker','ps','--all','--filter','label='+label,'--format','{{.ID}}'],required=False)
        for cid in remaining.splitlines():
            if not cid or any(c not in '0123456789abcdef' for c in cid):continue
            actual,_=call('remaining-label-'+cid,['docker','inspect','--format','{{index .Config.Labels "mapsservice.p01.run"}}',cid],required=False)
            if actual.strip()==rid:call('remaining-remove-'+cid,['docker','rm','--force','--volumes',cid],required=False)
        report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat()
        report['artifacts_sha256']={p.name:digest(p) for p in run.iterdir() if p.is_file()}
        (run/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'outcome':report['outcome'],'errors':errors,'evidence':str(run.relative_to(ROOT))},indent=2))
    return bool(errors)


if __name__=='__main__':raise SystemExit(main())

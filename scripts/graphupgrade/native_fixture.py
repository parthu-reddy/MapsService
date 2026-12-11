"""Owned two-version native fixture; shared queue/database probe owns cleanup."""
from pathlib import Path
import hashlib
import json
import xml.etree.ElementTree as ET


def start(root, run, runtime, image, project, rid, call, owned):
    graphs = runtime / 'native-graphs'
    graphs.mkdir()
    label = 'mapsservice.p13.rebinding.run=' + rid
    graph_host = runtime / 'maps-graph-host'
    go = root / '.tools/go/go1.27.5-darwin-arm64/go/bin/go'
    call('graph-host-build', [str(go), 'build', '-trimpath', '-buildvcs=false', '-o', str(graph_host), './cmd/maps-graph'])

    def container(name, memory='512m', network='none'):
        name = project + '-' + name
        owned.append(name)
        return ['docker', 'run', '--name', name, '--label', label, '--platform', 'linux/arm64', '--pull', 'never',
                '--network', network, '--memory', memory, '--memory-swap', memory, '--cpus', '1', '--pids-limit', '128',
                '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--tmpfs', '/tmp:rw,size=32m']

    for version in [1, 2]:
        graph = graphs / ('g' + str(version))
        graph.mkdir()
        acquired = graphs / ('acquired' + str(version))
        acquired.mkdir()
        source = ET.fromstring((root / 'experiments/P02/routing/fixtures/network.osm').read_bytes())
        source.find('bounds').set('maxlon', '77.66')
        source.find('bounds').set('maxlat', '13.01')
        nodes = [(9001, 77.63, 12.99), (9002, 77.634, 12.99), (9003, 77.634, 12.994),
                 (9101, 77.65, 12.99), (9102, 77.654 if version == 1 else 77.65, 12.99 if version == 1 else 12.994),
                 (9103, 77.654, 12.994)]
        if version == 2:
            nodes.append((9004, 77.636, 12.99))
        for identity, lon, lat in sorted(nodes):
            source.insert(list(source).index(source.find('way')), ET.Element('node', id=str(identity), version='1', lon=str(lon), lat=str(lat)))
        ways = [(9001, [9001, 9002, 9003]), (9101, [9101, 9102, 9103])]
        if version == 2:
            ways.append((9002, [9002, 9004]))
        for identity, references in sorted(ways):
            way = ET.SubElement(source, 'way', id=str(identity), version='1')
            for reference in references:
                ET.SubElement(way, 'nd', ref=str(reference))
            for name, value in [('highway', 'residential'), ('name', 'Owned upgrade road'), ('maxspeed', '30')]:
                ET.SubElement(way, 'tag', k=name, v=value)
        raw = ET.tostring(source, encoding='utf-8', xml_declaration=True)
        digest = hashlib.sha256(raw).hexdigest()
        uri = 'data/originals/sha256/' + digest[:2] + '/' + digest + '/original'
        original = acquired / uri
        original.parent.mkdir(parents=True)
        original.write_bytes(raw)
        manifest = dict(schema_version=1, source_id='owned-native-upgrade-' + str(version), record_kind='original',
                        sha256=digest, bytes=len(raw), original_object_uri=uri, crs_declared='EPSG:4326', synthetic=True,
                        acquisition_status='acquired', availability_gate='passed')
        (acquired / 'manifest.json').write_text(json.dumps(manifest) + '\n')
        (acquired / 'osm-config.json').write_bytes((root / 'tests/fixtures/osm/config.json').read_bytes())
        (acquired / 'profile.json').write_text(json.dumps(dict(version='auto-smoke-v1',
            locations=[dict(lon=77.592, lat=12.97), dict(lon=77.608, lat=12.97)], use_highways=.5,
            min_metres=1732, max_metres=1738)) + '\n')
        call('prepare-g' + str(version), [str(graph_host), 'prepare', '--root', str(graph), '--acquired-root', str(acquired),
             '--manifest', 'manifest.json', '--osm-config', 'osm-config.json', '--profile', 'profile.json'])
        converter = 'import osmium,sys;w=osmium.SimpleWriter(sys.argv[2]);[(w.add(x)) for x in osmium.FileProcessor(sys.argv[1])];w.close()'
        call('convert-g' + str(version), [str(root / '.tools/pyosmium/bin/python'), '-c', converter, str(graph / 'source.osm'), str(graph / 'network.osm.pbf')])
        raw_config, _ = call('config-g' + str(version), container('config-' + str(version)) + [image, 'valhalla_build_config', '--mjolnir-tile-dir', '/data/tiles', '--mjolnir-concurrency', '1'])
        config = json.loads(raw_config)
        config['mjolnir'].update(tile_extract='', traffic_extract='', id_table_size=1000)
        config['service_limits']['status']['allow_verbose'] = True
        config['loki']['use_connectivity'] = False
        (graph / 'valhalla.json').write_text(json.dumps(config, sort_keys=True) + '\n')
        call('build-g' + str(version), container('build-' + str(version), '768m') + ['--mount', 'type=bind,src=' + str(graph) + ',dst=/data', image,
             'valhalla_build_tiles', '-c', '/data/valhalla.json', '/data/network.osm.pbf'], timeout=150)
        call('seal-g' + str(version), [str(graph_host), 'seal', '--root', str(graph)])
        call('serve-g' + str(version), container('engine-' + str(version), network=project + '_data') + ['--detach', '--mount',
             'type=bind,src=' + str(graph) + ',dst=/data,readonly', image, 'valhalla_service', '/data/valhalla.json', '1'])
        wait = "import urllib.request,time\nfor i in range(40):\n try:urllib.request.urlopen('http://" + project + '-engine-' + str(version) + ":8002/status',timeout=1).close();break\n except OSError:time.sleep(.2)\nelse:raise RuntimeError('Engine readiness deadline')"
        call('ready-g' + str(version), container('ready-' + str(version), '128m', project + '_data') + [image, 'python3', '-c', wait])
    return graphs

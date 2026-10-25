#!/usr/bin/env python3
"""Independent pinned libosmium fixtures for the Go PBF adapter; no source admission."""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import osmium

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / '.tools/P01/20261019T090525.437721Z/fixture.osm.pbf'
PARENT_SHA = '7a2c45015b547236a8a1ef0ca82e9018e4792cc278b0c12c1b5c3cc424ac94bf'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fixtures', type=Path, required=True)
    a = ap.parse_args()
    if importlib.metadata.version('osmium') != '4.3.2' or sha(PARENT) != PARENT_SHA:
        raise ValueError('pinned actual source/converter drift')
    out = a.fixtures.resolve()
    for name in ['complete', 'missing-node', 'invalid-area']:
        with osmium.SimpleWriter(str(out / ('pbf-' + name + '.osm.pbf'))) as w:
            for item in osmium.FileProcessor(out / 'osm' / (name + '.osm')):
                w.add(item)
    # Preserve primitives before the libosmium callback lifetime ends (CP-006).
    road = None
    for item in osmium.FileProcessor(PARENT):
        if item.is_way() and item.id == 36851759:
            road = dict(id=item.id, nodes=[n.ref for n in item.nodes], tags=dict(item.tags))
    if road is None:
        raise ValueError('known actual road missing')
    nodes = {}
    for item in osmium.FileProcessor(PARENT):
        if item.is_node() and item.id in road['nodes']:
            nodes[item.id] = dict(id=item.id, lon=item.location.lon, lat=item.location.lat, tags=dict(item.tags))
    if len(nodes) != len(set(road['nodes'])):
        raise ValueError('actual reference incomplete')
    with osmium.SimpleWriter(str(out / 'pbf-actual.osm.pbf')) as w:
        for n in sorted(nodes.values(), key=lambda n: n['id']):
            w.add_node(osmium.osm.mutable.Node(id=n['id'], location=(n['lon'], n['lat']), tags=n['tags']))
        w.add_way(osmium.osm.mutable.Way(id=road['id'], nodes=road['nodes'], tags=road['tags']))
    (out / 'pbf-corrupt.osm.pbf').write_bytes((out / 'pbf-complete.osm.pbf').read_bytes()[:-1])
    (out / 'pbf-bad-hash.osm.pbf').write_bytes((out / 'pbf-complete.osm.pbf').read_bytes())
    oracle = dict(status='passed', parent_pbf_sha256=PARENT_SHA,
                  parent_xml_sha256='0a0ee991b1b4b53959d5b6fb16c50fbbfec706bdef3aa92b3e8ea6e31a4657a1',
                  source_conversion='evidence/P01/actual-osm-probes/20261019T090525.437721Z/conversion.json',
                  converter='osmium==4.3.2', elements=len(nodes)+1, references=len(road['nodes']),
                  way_id=road['id'], tags=road['tags'],
                  coordinates=[[nodes[n]['lon'], nodes[n]['lat']] for n in road['nodes']],
                  files_sha256={p.name:sha(p) for p in out.glob('pbf-*.osm.pbf')},
                  scope='Real community OSM development subset only; no national source, rights or production admission')
    (out / 'pbf-oracle.json').write_text(json.dumps(oracle, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps(oracle, ensure_ascii=False))


if __name__ == '__main__':
    main()

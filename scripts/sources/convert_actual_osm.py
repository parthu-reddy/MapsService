#!/usr/bin/env python3
"""Convert the acquired tiny actual OSM sample without admitting it."""
from pathlib import Path
import argparse
from collections import Counter
import hashlib
import importlib.metadata
import json
import xml.etree.ElementTree as ET
import osmium


def canonical(path):
    rows=[]
    for item in osmium.FileProcessor(path):
        kind='node' if item.is_node() else ('way' if item.is_way() else 'relation')
        row={'kind':kind,'id':item.id,'tags':dict(item.tags)}
        if kind=='node':row.update(lon=item.location.lon,lat=item.location.lat)
        elif kind=='way':row['nodes']=[n.ref for n in item.nodes]
        else:row['members']=[(m.type,m.ref,m.role) for m in item.members]
        rows.append(row)
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',required=True);a=p.parse_args()
    root=Path(__file__).resolve().parents[2];manifest=json.loads((root/'data/manifests/sources/osm-bengaluru-reference-complete-sample/20261019T085207.794630Z-15b10023.json').read_text());source=root/manifest['original_object_uri']
    lock=root/'experiments/P02/requirements-tools-darwin-arm64.lock'
    versions={}
    for line in lock.read_text().splitlines():
        if not line or line.startswith('#'):continue
        name,version=line.split()[0].split('==')
        actual=importlib.metadata.version(name)
        if actual!=version:raise ValueError('Converter environment differs from pinned '+name)
        versions[name]=actual
    out=Path(a.output_dir).resolve();out.relative_to(root/'.tools/P01')
    out.mkdir(parents=True,exist_ok=True);target=out/'fixture.osm.pbf'
    if source.stat().st_size>1_000_000:raise ValueError('Only the bounded actual sample permitted')
    assert hashlib.sha256(source.read_bytes()).hexdigest()==manifest['sha256'];raw=out/'actual.osm';raw.write_bytes(source.read_bytes());source=raw
    tree=ET.parse(source).getroot();node_ids={int(n.attrib['id']) for n in tree.findall('node')}
    if any(int(n.attrib['ref']) not in node_ids for w in tree.findall('way') for n in w.findall('nd')):
        raise ValueError('Acquired XML contains a missing node reference')
    with osmium.SimpleWriter(str(target)) as writer:
        for item in osmium.FileProcessor(source):writer.add(item)
    original=canonical(source);converted=canonical(target)
    if original!=converted:raise ValueError('XML/PBF semantic round trip differs')
    report={'scope':'Tiny actual community OSM source only; no national coverage, source admission or production readiness',
            'converter':'osmium=='+importlib.metadata.version('osmium'),
            'engineering_dependency_versions':versions,'dependency_lock_sha256':hashlib.sha256(lock.read_bytes()).hexdigest(),
            'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'pbf_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
            'objects':dict(Counter(row['kind'] for row in converted)),
            'reference_complete':True,'semantic_round_trip':'passed','output':str(target)}
    byid={int(n.attrib['id']):(float(n.attrib['lon']),float(n.attrib['lat'])) for n in tree.findall('node')}
    import math
    chosen=None
    for way in tree.findall('way'):
        tags={t.attrib['k']:t.attrib['v'] for t in way.findall('tag')}
        if tags.get('highway') not in ('residential','tertiary','secondary','primary'):continue
        refs=[int(n.attrib['ref']) for n in way.findall('nd')]
        if len(refs)<3:continue
        coords=[byid[r] for r in refs]
        runs=[[]]
        for xy in coords:
            if 77.590<=xy[0]<=77.595 and 12.970<=xy[1]<=12.975:runs[-1].append(xy)
            elif runs[-1]:runs.append([])
        coords=max(runs,key=lambda r:len(r))
        if len(coords)<2 or math.dist(coords[0],coords[-1])<.0005:continue
        chosen={'way_id':int(way.attrib['id']),'road_class':tags['highway'],'shape':[{'lon':x,'lat':y} for x,y in coords]};break
    if chosen is None:raise ValueError('No adequate in-bbox connected road for independent endpoint checks')
    center=chosen['shape'][len(chosen['shape'])//2];z=14;lon=center['lon'];lat=center['lat']
    chosen['tile']=[z,int((lon+180)/360*(2**z)),int((1-math.asinh(math.tan(math.radians(lat)))/math.pi)/2*(2**z))]
    (out/'route-probe.json').write_text(json.dumps(chosen,indent=2)+'\n')
    report['probe_way_id']=chosen['way_id'];report['manifest_sha256']=hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest()
    (out/'conversion.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()

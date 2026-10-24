#!/usr/bin/env python3
"""Convert a tiny self-authored OSM fixture with pinned pyosmium, retaining proof."""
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
    root=Path(__file__).resolve().parents[2];source=root/'experiments/P02/fixture.osm'
    lock=root/'experiments/P02/requirements-tools-darwin-arm64.lock'
    versions={}
    for line in lock.read_text().splitlines():
        if not line or line.startswith('#'):continue
        name,version=line.split()[0].split('==')
        actual=importlib.metadata.version(name)
        if actual!=version:raise ValueError('Converter environment differs from pinned '+name)
        versions[name]=actual
    out=Path(a.output_dir).resolve();out.relative_to(root/'.tools/P02')
    out.mkdir(parents=True,exist_ok=True);target=out/'fixture.osm.pbf'
    if source.stat().st_size>100_000:raise ValueError('Only tiny fixture permitted')
    tree=ET.parse(source).getroot();node_ids={int(n.attrib['id']) for n in tree.findall('node')}
    if any(int(n.attrib['ref']) not in node_ids for w in tree.findall('way') for n in w.findall('nd')):
        raise ValueError('Hand-authored XML contains a missing node reference')
    with osmium.SimpleWriter(str(target)) as writer:
        for item in osmium.FileProcessor(source):writer.add(item)
    original=canonical(source);converted=canonical(target)
    if original!=converted:raise ValueError('XML/PBF semantic round trip differs')
    report={'scope':'Self-authored synthetic fixture only; no actual India coverage/source rights',
            'converter':'osmium=='+importlib.metadata.version('osmium'),
            'engineering_dependency_versions':versions,'dependency_lock_sha256':hashlib.sha256(lock.read_bytes()).hexdigest(),
            'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'pbf_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
            'objects':dict(Counter(row['kind'] for row in converted)),
            'reference_complete':True,'semantic_round_trip':'passed','output':str(target)}
    (out/'conversion.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()

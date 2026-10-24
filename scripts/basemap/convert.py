#!/usr/bin/env python3
"""Pinned source-engineering conversion; no application HTTP service."""
from pathlib import Path
import argparse
import importlib.metadata
import json
import osmium

ROOT = Path(__file__).resolve().parents[2]

def rows(path):
    result = []
    for item in osmium.FileProcessor(path):
        kind = 'node' if item.is_node() else ('way' if item.is_way() else 'relation')
        row = dict(kind=kind, id=item.id, tags=dict(item.tags))
        if kind == 'node': row.update(lon=item.location.lon, lat=item.location.lat)
        elif kind == 'way': row['nodes'] = [n.ref for n in item.nodes]
        else: row['members'] = [(m.type, m.ref, m.role) for m in item.members]
        result.append(row)
    return result

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path); ap.add_argument('target', type=Path)
    a = ap.parse_args()
    if a.source.stat().st_size > 1048576 or a.target.exists(): raise ValueError('bounded source and unused target required')
    versions = {}
    for line in (ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock').read_text().splitlines():
        if not line or line.startswith('#'): continue
        name, version = line.split()[0].split('==')
        if importlib.metadata.version(name) != version: raise ValueError('converter version drift: '+name)
        versions[name] = version
    before = rows(a.source)
    if not 0 < len(before) <= 1000: raise ValueError('element budget')
    known = {(r['kind'][0], r['id']) for r in before}
    refs = [(('n', n)) for r in before for n in r.get('nodes', [])]
    refs += [(kind, ref) for r in before for kind, ref, _ in r.get('members', [])]
    if len(known) != len(before) or len(refs) > 10000 or any(ref not in known for ref in refs): raise ValueError('incomplete references')
    with osmium.SimpleWriter(str(a.target)) as writer:
        for item in osmium.FileProcessor(a.source): writer.add(item)
    if rows(a.target) != before: raise ValueError('XML/PBF round-trip differs')
    print(json.dumps(dict(status='passed', elements=len(before), references=len(refs), versions=versions, semantic_round_trip=True)))

if __name__ == '__main__': main()

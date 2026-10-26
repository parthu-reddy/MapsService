#!/usr/bin/env python3
"""Reference-complete geographic cartography extract, using pinned libosmium.

Development preview only. Original inputs are read-only; nothing is admitted or
published. Keep administrative/routes out of relation backfill to avoid a small
city selection expanding into an entire country or rail network.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import os
import resource
import time
import osmium


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, required=True)
    ap.add_argument('--sha256', required=True)
    ap.add_argument('--bbox', required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--report', type=Path, required=True)
    a = ap.parse_args()
    start = time.monotonic()
    bounds = [float(x) for x in a.bbox.split(',')]
    if len(bounds) != 4 or not (-180 <= bounds[0] < bounds[2] <= 180 and -85 <= bounds[1] < bounds[3] <= 85):
        raise ValueError('invalid geographic bounds')
    if importlib.metadata.version('osmium') != '4.3.2' or a.source.stat().st_size > 600_000_000 or a.output.exists():
        raise ValueError('pinned converter, bounded source and unused output required')
    if sha(a.source) != a.sha256:
        raise ValueError('source identity mismatch')
    selection = osmium.IdTracker()
    selected = dict(node=0, way=0, relation=0)
    pool = osmium.io.ThreadPool(2)
    source = osmium.io.File(str(a.source), 'pbf')

    class Select(osmium.SimpleHandler):
        def node(self, n):
            if n.location.valid() and bounds[0] <= n.location.lon <= bounds[2] and bounds[1] <= n.location.lat <= bounds[3]:
                selection.add_node(n.id)
                writer.add_node(n)
                selected['node'] += 1

        def way(self, w):
            if selection.contains_any_references(w):
                selection.add_way(w.id)
                writer.add_way(w)
                selected['way'] += 1

        def relation(self, r):
            if r.tags.get('type') == 'multipolygon' and any(k in r.tags for k in ['building', 'landuse', 'natural', 'leisure', 'water', 'waterway']) and selection.contains_any_references(r):
                selection.add_relation(r.id)
                writer.add_relation(r)
                selected['relation'] += 1

    print(json.dumps(dict(operation='city_extract', stage='select', event='started')), flush=True)
    with osmium.BackReferenceWriter(str(a.output), source, remove_tags=False, relation_depth=16, thread_pool=pool) as writer:
        with osmium.io.Reader(source, thread_pool=pool) as reader:
            osmium.apply(reader, Select())
    if a.output.stat().st_size > 512_000_000:
        raise ValueError('regional output byte budget exceeded')
    print(json.dumps(dict(operation='city_extract', stage='independent_reference_check', event='started', selected=selected)), flush=True)
    known = osmium.IdTracker()
    counts = dict(node=0, way=0, relation=0, buildings=0, named_buildings=0, roads=0, places=0)
    places = []
    for item in osmium.FileProcessor(str(a.output), thread_pool=pool):
        kind = 'node' if item.is_node() else 'way' if item.is_way() else 'relation'
        getattr(known, 'add_' + kind)(item.id)
        counts[kind] += 1
        if sum(counts[k] for k in ['node', 'way', 'relation']) > 8_000_000:
            raise ValueError('regional element budget exceeded')
        if item.tags.get('building') not in [None, 'no']:
            counts['buildings'] += 1
            counts['named_buildings'] += int('name' in item.tags or 'name:en' in item.tags)
        if 'highway' in item.tags:
            counts['roads'] += 1
        if item.is_node() and 'place' in item.tags and 'name' in item.tags:
            counts['places'] += 1
            if len(places) < 1000:
                places.append(dict(name=item.tags['name'], place=item.tags['place'], lon=item.location.lon, lat=item.location.lat))
    ids = {'n': known.node_ids(), 'w': known.way_ids(), 'r': known.relation_ids()}
    references, missing = 0, 0
    for item in osmium.FileProcessor(str(a.output), thread_pool=pool):
        if item.is_way():
            for n in item.nodes:
                references += 1
                missing += int(n.ref not in ids['n'])
        elif item.is_relation():
            for m in item.members:
                references += 1
                missing += int(m.type not in ids or m.ref not in ids[m.type])
        if references > 30_000_000:
            raise ValueError('regional reference budget exceeded')
    if missing or not counts['node'] or not counts['way']:
        raise ValueError('regional references incomplete or extract empty')
    if sha(a.source) != a.sha256:
        raise ValueError('original changed during extraction')
    report = dict(status='passed', source_sha256=a.sha256, source_bytes=a.source.stat().st_size,
                  bounds=bounds, selected=selected, counts=counts, references=references,
                  missing_references=missing, output_sha256=sha(a.output), output_bytes=a.output.stat().st_size,
                  elapsed_seconds=time.monotonic()-start, peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  place_samples=places, converter='osmium==4.3.2', production_admitted=False,
                  scope='Geographic development extract with complete source geometries. Bounds are a map-preview extent, not an authoritative municipal or political boundary.')
    a.report.write_text(json.dumps(report, indent=2, ensure_ascii=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k != 'place_samples'}), flush=True)


if __name__ == '__main__':
    main()

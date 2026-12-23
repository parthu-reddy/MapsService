#!/usr/bin/env python3
"""Read the named places of an OSM extract for the type-ahead index, without a search database.

    .tools/pyosmium/bin/python scripts/national/suggest_osm.py EXTRACT.osm.pbf NEW_OUTPUT_DIR

Writes places.ndjson (id, category, point, names, population, known) and borders.ndjson (states and districts as
unordered boundary lines), then osm.json with the source hash and counts. cmd/maps-suggest-build reads them.

The point of a way is the middle of its bounding box over at most 16 of its nodes (an open highway: its middle node);
the point of a relation is its label or admin_centre node, otherwise the middle of its member ways.
"""
import array
import hashlib
import json
import sys
import time
from pathlib import Path

import osmium

KEYS = ('place', 'aeroway', 'railway', 'amenity', 'shop', 'tourism', 'historic', 'healthcare', 'leisure', 'office', 'craft', 'club',
        'emergency', 'public_transport', 'highway', 'natural', 'waterway', 'man_made', 'landuse', 'building', 'boundary')
SKIP = {'yes', 'no'}  # as a value of any key but these
PLAIN = {'building', 'shop', 'office', 'historic'}
NAMES = ('name', 'alt_name', 'old_name', 'short_name')
SAMPLE = 16


def category(tags):
    for key in KEYS:
        value = tags.get(key)
        if value and (value not in SKIP or value == 'yes' and key in PLAIN):
            return f'{key}:{value}'
    return None


def describe(o, kind):
    tags = o.tags
    cat = category(tags)
    if not cat:
        return None
    names = {t.k: t.v for t in tags if t.k in NAMES or t.k.startswith('name:')}
    population = ''.join(c for c in tags.get('population', '') if c.isdigit())[:10]
    return {'id': f'osm:{kind}:{o.id}', 'category': cat, 'names': names, 'population': int(population or 0),
            'known': 'wikidata' in tags or 'wikipedia' in tags}


def main():
    source, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(mode=0o700)
    started = time.time()

    def say(stage, **more):
        print(json.dumps({'operation': 'suggest_osm', 'stage': stage, 'elapsed_seconds': round(time.time() - started, 1), **more}), file=sys.stderr, flush=True)
    named = osmium.filter.KeyFilter('name')
    counts = {'node': 0, 'way': 0, 'relation': 0, 'without_point': 0}

    relations, need_ways, borders = [], {}, []
    for r in osmium.FileProcessor(str(source), osmium.osm.RELATION).with_filter(named):
        row = describe(r, 'relation')
        if not row or r.tags.get('type') not in ('multipolygon', 'boundary', 'site', 'waterway', 'associatedStreet'):
            continue
        ways = [m.ref for m in r.members if m.type == 'w' and m.role in ('outer', '', 'main_stream', 'street')]
        centre = next((m.ref for role in ('label', 'admin_centre') for m in r.members if m.type == 'n' and m.role == role), None)
        border = r.tags.get('boundary') == 'administrative' and r.tags.get('admin_level') in ('4', '5')
        relations.append((row, centre, ways[:200]))
        need_ways.update((w, False) for w in ways[:200] if w not in need_ways)
        if border:
            borders.append((int(r.tags['admin_level']), row['names'].get('name:en') or row['names']['name'], r.id, ways))
            need_ways.update((w, True) for w in ways)
    say('relations', relations=len(relations), borders=len(borders))

    ways, shapes = [], {}
    needed = set()
    # Named ways, and the member ways of the relations above whatever their tags.
    for w in osmium.FileProcessor(str(source), osmium.osm.WAY):
        whole = need_ways.get(w.id)
        name = 'name' in w.tags
        if whole is None and not name:
            continue
        refs = [n.ref for n in w.nodes]
        if not refs:
            continue
        if not whole:
            is_line = refs[0] != refs[-1]
            refs = [refs[len(refs) // 2]] if is_line and 'highway' in w.tags else refs[::max(1, -(-len(refs) // SAMPLE))]
        row = describe(w, 'way') if name else None
        if row is None and whole is None:
            continue
        refs = array.array('q', refs)
        needed.update(refs)
        if row:
            ways.append((row, refs))
        if whole is not None:
            shapes[w.id] = refs
    needed.update(c for _, c, _ in relations if c)
    say('ways', ways=len(ways), nodes_needed=len(needed))

    at = {}
    with open(out / 'places.ndjson', 'w', encoding='utf-8') as places:
        def put(row, points, kind):
            if not points:
                counts['without_point'] += 1
                return
            xs, ys = [p[0] for p in points], [p[1] for p in points]
            row['point'] = [round((min(xs) + max(xs)) / 2, 7), round((min(ys) + max(ys)) / 2, 7)]
            places.write(json.dumps(row, ensure_ascii=False, separators=(',', ':')) + '\n')
            counts[kind] += 1
        for n in osmium.FileProcessor(str(source), osmium.osm.NODE).with_filter(osmium.filter.IdFilter(needed)):
            at[n.id] = (n.lon, n.lat)
        for n in osmium.FileProcessor(str(source), osmium.osm.NODE).with_filter(named):
            row = describe(n, 'node')
            if row:
                put(row, [(n.lon, n.lat)], 'node')
        say('nodes', nodes=counts['node'])
        for row, refs in ways:
            put(row, [at[r] for r in refs if r in at], 'way')
        for row, centre, members in relations:
            put(row, [at[centre]] if centre in at else [at[r] for w in members for r in shapes.get(w, ()) if r in at], 'relation')
    with open(out / 'borders.ndjson', 'w', encoding='utf-8') as f:
        for level, name, ident, members in borders:
            lines = [[at[r] for r in shapes[w] if r in at] for w in members if w in shapes]
            f.write(json.dumps({'level': level, 'name': name, 'id': ident, 'missing_ways': sum(w not in shapes for w in members), 'lines': lines}, ensure_ascii=False) + '\n')
    with open(source, 'rb') as f:
        source_sha = hashlib.file_digest(f, 'sha256').hexdigest()
    done = {'source_sha256': source_sha, 'counts': counts, 'borders': len(borders), 'seconds': round(time.time() - started, 1)}
    (out / 'osm.json').write_text(json.dumps(done, indent=1) + '\n')
    say('complete', **done)


if __name__ == '__main__':
    main()

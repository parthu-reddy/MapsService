#!/usr/bin/env python3
"""Write rows.ndjson and queries.json from the retained Bengaluru extract (seconds, no database).

    .tools/pyosmium/bin/python tests/fixtures/suggest/prepare.py --region .tools/regional/bengaluru/source-v1

Names, tags, identities and points are real OSM data (c) OpenStreetMap contributors, ODbL 1.0. Only name tags are kept.
`importance` is NOT measured: it is Nominatim 5.3.2's default (0.40001 - rank_search/75) for an assumed rank per
category, so rows.ndjson tests ranking rules and does not stand in for a build from the search database.
Expected IDs come from the tag selections in QUERIES, never from the index under test.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

import osmium

HERE = Path(__file__).resolve().parent
KEYS = ('amenity', 'shop', 'tourism', 'leisure', 'place', 'highway', 'railway', 'building', 'landuse', 'office')
RANKS = {'place:city': 16, 'place:suburb': 20, 'place:quarter': 20, 'place:neighbourhood': 24}
CENTRE = [77.6, 12.975]
NAME = re.compile(r'^(name|name:(en|hi|kn)|alt_name|old_name|short_name)$')

# script, query, k, exact name tag of the target, target category prefix
QUERIES = [
    ('latin', 'indir', 3, 'Indiranagar', 'place:'),
    ('latin', 'Koramang', 3, 'Koramangala', 'place:'),
    ('latin', 'mg road', 3, 'Mahatma Gandhi Road', 'highway:'),
    ('latin', 'M.G. Road', 3, 'Mahatma Gandhi Road', 'highway:'),
    ('latin', 'gandhi road', 3, 'Mahatma Gandhi Road', 'highway:'),
    ('latin', 'south parade', 3, 'Mahatma Gandhi Road', 'highway:'),
    ('latin', 'church st', 3, 'Church Street', 'highway:'),
    ('latin', 'brigade r', 3, 'Brigade Road', 'highway:'),
    ('latin', 'commercial str', 3, 'Commercial Street', 'highway:'),
    ('latin', 'cubbon park', 5, 'Cubbon Park', 'leisure:park'),
    ('latin', 'halasuru', 1, 'Halasuru', 'place:'),
    ('latin', 'ulsoor', 3, 'Halasuru', 'place:'),
    ('latin', 'blackpully', 1, 'Shivajinagar', 'place:'),
    ('latin', 'shivaji', 3, 'Shivajinagar', 'place:'),
    ('latin', 'domlur', 1, 'Domlur', 'place:'),
    ('latin', 'richmond t', 3, 'Richmond Town', 'place:'),
    ('latin', 'taj mg', 1, 'Taj MG Road', 'tourism:hotel'),
    ('kannada', 'ಇಂದಿರಾ', 3, 'Indiranagar', 'place:'),
    ('kannada', 'ಕೋರಮಂಗಲ', 1, 'Koramangala', 'place:'),
    ('kannada', 'ಹಲಸೂರು', 1, 'Halasuru', 'place:'),
    ('kannada', 'ಮಹಾತ್ಮ ಗಾಂಧಿ ರ', 3, 'Mahatma Gandhi Road', 'highway:'),
    ('kannada', 'ಚರ್ಚ್ ಬೀ', 3, 'Church Street', 'highway:'),
    ('kannada', 'ಶಿವಾಜಿ', 3, 'Shivajinagar', 'place:'),
    ('kannada', 'ದೊಮ್ಮ', 3, 'Domlur', 'place:'),
    ('devanagari', 'इंदिरा', 3, 'Indiranagar', 'place:'),
    ('devanagari', 'कोरमंगला', 1, 'Koramangala', 'place:'),
    ('devanagari', 'शिवाजी', 3, 'Shivajinagar', 'place:'),
    ('devanagari', 'कब्बन', 3, 'Cubbon Park', 'leisure:park'),
    ('devanagari', 'रिचमंड', 3, 'Richmond Town', 'place:'),
]
LITERAL = [
    ('pin', '560001', 1, ['pin:560001']),
    ('coordinate', '12.9752, 77.6063', 1, ['lonlat:77.6063,12.9752']),
    ('coordinate', '77.6063 12.9752', 1, ['lonlat:77.6063,12.9752']),
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def loose(text):
    """Over-selects competitors for the fixture; it is not the index's normalisation."""
    return ' '.join(re.sub(r"[^\w\u0900-\u097f\u0c80-\u0cff]+", ' ', text.casefold()).split())


def point(geometry):
    """Representative point: a node's own position, else the middle vertex of the first line or ring."""
    values = geometry['coordinates']
    while isinstance(values[0][0], list) if isinstance(values[0], list) else False:
        values = values[0]
    return values if not isinstance(values[0], list) else values[len(values) // 2]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--region', type=Path, required=True)
    region = parser.parse_args().region
    pbf, features = region / 'display.osm.pbf', region / 'features.ndjson'
    tags = {}
    for item in osmium.FileProcessor(str(pbf)).with_filter(osmium.filter.KeyFilter('name')):
        values = dict(item.tags)
        kind = {'n': 'node', 'w': 'way', 'r': 'relation'}[item.type_str()]
        category = next((k + ':' + values[k] for k in KEYS if k in values), None)
        if category:
            tags[f'osm:{kind}:{item.id}'] = (category, {k: v for k, v in values.items() if NAME.match(k)})
    wanted = [loose(q) for _, q, *_ in QUERIES] + ['m g road']
    chosen = {}
    for key, (category, names) in tags.items():
        texts = [' ' + loose(part) for value in names.values() for part in value.split(';')]
        if any(' ' + q in text for q in wanted for text in texts):
            chosen[key] = (category, names)
    rows = []
    with features.open() as lines:
        for line in lines:
            key = line[7:line.index('"', 7)]
            if key not in chosen:
                continue
            geometry = json.loads(line)['geometry']
            if not geometry:
                continue
            category, names = chosen[key]
            rank = RANKS.get(category, 26 if category.startswith('highway:') and ':way:' in key else 30)
            rows.append(dict(id=key, category=category, importance=round(0.40001 - rank / 75, 5),
                             point=[round(v, 7) for v in point(geometry)], names=dict(sorted(names.items())),
                             context=['Bengaluru', 'Karnataka']))
    rows.sort(key=lambda r: r['id'])
    out = HERE / 'rows.ndjson'
    out.write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rows))
    entries = []
    for script, q, k, name, category in QUERIES:
        ids = [r['id'] for r in rows if r['names'].get('name') == name and r['category'].startswith(category)
               and (category != 'highway:' or ':way:' in r['id'])]
        if not ids:
            raise SystemExit(f'No source row for {q}')
        entries.append(dict(script=script, q=q, bias=CENTRE, expected_ids_in_top_k=ids, k=k))
    entries += [dict(script=s, q=q, bias=CENTRE, expected_ids_in_top_k=ids, k=k) for s, q, k, ids in LITERAL]
    corpus = dict(
        description='Type-ahead quality corpus. An entry passes when ANY listed ID is in the first k items: a street is '
                    'many OSM ways and the index keeps one of them. Typos are excluded.',
        attribution='(c) OpenStreetMap contributors, ODbL 1.0',
        source=dict(region='bengaluru', extract_sha256=sha(pbf), features_sha256=sha(features), rows_sha256=sha(out)),
        threshold=None,
        threshold_note='Set from the first run on an index built from the Bengaluru search database (P5.2). Null means '
                       'not measured, and a gate must refuse it. The fixture rows must pass every entry.',
        entries=entries)
    (HERE / 'queries.json').write_text(json.dumps(corpus, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(dict(rows=len(rows), entries=len(entries))))


if __name__ == '__main__':
    main()

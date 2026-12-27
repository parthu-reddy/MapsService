#!/usr/bin/env python3
"""Measure what the type-ahead finds of residential places and shops, on a fixed sample.

    python3 scripts/national/suggest_quality.py sample OSM_DIR OVERTURE_DIR SAMPLE.ndjson
    python3 scripts/national/suggest_quality.py questions SAMPLE.ndjson > questions.ndjson
    maps-suggest-probe INDEX_DIR < questions.ndjson > answers.ndjson
    python3 scripts/national/suggest_quality.py score SAMPLE.ndjson answers.ndjson
    python3 scripts/national/suggest_quality.py near internal/suggest/testdata/near.tsv INDEX_DIR PROBE [SAMPLE.ndjson BEFORE.ndjson]
    python3 scripts/national/suggest_quality.py live SAMPLE.ndjson   # about 30 read-only requests to the site, one at a time

The sample is drawn once from the inputs (by a hash of the id, so it repeats) and kept: before and after use one file.
"near" is a gate, exit 1 when it fails: mistyped names must find their place and made-up ones nothing. With a sample and the
answers another index gave to its questions, no name of the sample may be found further down than it was there.
"data" places are taken from the sources, so they measure finding and ranking, not coverage. "known" places are
known_societies.tsv, written from general knowledge; only those measure what neither source has.
"""
import collections
import hashlib
import json
import math
import re
import subprocess
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

CITIES = {  # centre, residential places, shops
    'bengaluru': (77.59, 12.97, 30, 14), 'hyderabad': (78.45, 17.43, 25, 12), 'chennai': (80.22, 13.05, 20, 10), 'mumbai': (72.88, 19.08, 25, 12),
    'pune': (73.86, 18.52, 20, 10), 'delhi': (77.21, 28.61, 15, 8), 'gurugram': (77.03, 28.46, 10, 5), 'noida': (77.38, 28.55, 10, 5),
    'kolkata': (88.38, 22.57, 10, 6), 'ahmedabad': (72.56, 23.03, 7, 4), 'mysuru': (76.65, 12.30, 6, 3), 'kochi': (76.30, 9.98, 6, 3),
    'coimbatore': (76.97, 11.02, 4, 2), 'indore': (75.86, 22.72, 3, 2), 'jaipur': (75.79, 26.91, 3, 1), 'lucknow': (80.95, 26.85, 2, 1),
    'nagpur': (79.09, 21.15, 2, 1), 'visakhapatnam': (83.30, 17.72, 2, 1),
}
REACH_KM = 30
RESIDENTIAL = {'building:apartments', 'building:residential', 'landuse:residential', 'overture:apartment', 'overture:condominium'}
SHOP = re.compile(r'^(shop:|overture:\w*(store|shop)$)')


def fold(s):
    s = unicodedata.normalize('NFKD', s).casefold()
    return ' '.join(re.sub(r'[^\w]+', ' ', ''.join(c for c in s if not unicodedata.combining(c)).replace("'", '')).split())


def km(a, b):
    return math.hypot((a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1]) * 111.195


def city_of(point):
    near = min((km(point, v[:2]), k) for k, v in CITIES.items())
    return near[1] if near[0] <= REACH_KM else None


def places(osm, overture):
    for path, source in ((Path(osm) / 'places.ndjson', 'osm'), (Path(overture) / 'overture.ndjson', 'overture')):
        with open(path, encoding='utf-8') as f:
            for line in f:
                p = json.loads(line)
                names = p['names'] if source == 'osm' else {'name': p['name']}
                name = names.get('name:en') or names.get('name')
                if name:
                    yield source, p['id'], p['category'], name, p['point']


def known():
    for line in (Path(__file__).with_name('known_societies.tsv')).read_text().splitlines():
        if line and not line.startswith('#'):
            yield line.split('\t')


def sample(osm, overture, out):
    pools = collections.defaultdict(list)
    societies = list(known())
    present = {i: collections.Counter() for i in range(len(societies))}
    wanted = [(fold(n).split(), CITIES[c][:2]) for c, n, _ in societies]
    for source, ident, category, name, point in places(osm, overture):
        folded = fold(name)
        for i, (words, centre) in enumerate(wanted):
            if words[0] in folded and all(w in folded.split() for w in words) and km(point, centre) <= REACH_KM + 10:
                present[i][source + ' ' + category] += 1
        kind = 'residential' if category in RESIDENTIAL else 'shop' if SHOP.match(category) else None
        if kind and len(folded) >= 4 and (city := city_of(point)):
            pools[kind, city].append((hashlib.sha256(ident.encode()).hexdigest(), source, ident, category, name, point))
    with open(out, 'x', encoding='utf-8') as f:
        for city, (lon, lat, homes, shops) in CITIES.items():
            for kind, quota in (('residential', homes), ('shop', shops)):
                for _, source, ident, category, name, point in sorted(pools[kind, city])[:quota]:
                    f.write(json.dumps({'id': ident, 'set': 'data', 'kind': kind, 'city': city, 'source': source, 'category': category, 'name': name, 'point': point}, ensure_ascii=False) + '\n')
        for i, (city, name, locality) in enumerate(societies):
            f.write(json.dumps({'id': f'known:{i}', 'set': 'known', 'kind': 'residential', 'city': city, 'name': name, 'locality': locality,
                                'point': list(CITIES[city][:2]), 'present': dict(present[i])}, ensure_ascii=False) + '\n')


def rows(path):
    return [json.loads(line) for line in open(path, encoding='utf-8')]


def forms(s):
    """What a person types: the whole name, the name without its last word, and the name with the locality."""
    words = s['name'].split()
    out = {'name': s['name']}
    if len(words) >= 3:
        out['shorter'] = ' '.join(words[:-1])
    if s['set'] == 'known':
        out['locality'] = f"{s['name']} {s['locality']}"
    return out


def questions(path):
    for s in rows(path):
        lon, lat = CITIES[s['city']][:2]
        for form, q in forms(s).items():
            # A query over 64 bytes is refused by the server; a person stops typing long before.
            q = q.encode()[:64].decode(errors='ignore')
            print(json.dumps({'id': s['id'] + '|' + form, 'q': q, 'lon': round(lon, 1), 'lat': round(lat, 1)}, ensure_ascii=False))


def judge(s, items):
    """top5, lower, elsewhere (the name, at another place) or missing; then the matching item."""
    want = fold(s['name']).split()
    elsewhere = None
    for i, item in enumerate(items or []):
        label = fold(item['label']).split()
        if not all(w in label for w in want):
            continue
        near = km(item['point'], s['point']) <= (REACH_KM + 10 if s['set'] == 'known' else 0.6)
        if near:
            return ('top5' if i < 5 else 'lower'), item
        elsewhere = elsewhere or item
    return ('elsewhere' if elsewhere else 'missing'), elsewhere


def score(path, answered):
    answers = {a['id']: a['items'] for a in rows(answered)}
    tally = collections.defaultdict(collections.Counter)
    for s in rows(path):
        for form in forms(s):
            items = answers[s['id'] + '|' + form]
            verdict, hit = judge(s, items)
            group = (s['set'], s['kind'], form)
            tally[group][verdict] += 1
            if s['set'] == 'known':
                group = ('known', 'in a source' if s['present'] else 'in neither', form)
                tally[group][verdict] += 1
            if verdict in ('top5', 'lower'):
                shown = [(fold(i['label']), i['point']) for i in items]
                if any(shown[a][0] == shown[b][0] and km(shown[a][1], shown[b][1]) <= 0.6 for a in range(len(shown)) for b in range(a)):
                    tally[group]['with duplicate'] += 1
    for group, counts in sorted(tally.items()):
        total = sum(v for k, v in counts.items() if k != 'with duplicate')
        print(' '.join(group), f'n={total}', ' '.join(f'{k}={counts[k]}' for k in ('top5', 'lower', 'elsewhere', 'missing', 'with duplicate')))


def ask(probe, index, wanted):
    """Answers by id; each question is (id, text, lon, lat)."""
    asked = ''.join(json.dumps({'id': i, 'q': q, 'lon': round(lon, 1), 'lat': round(lat, 1)}, ensure_ascii=False) + '\n' for i, q, lon, lat in wanted)
    done = subprocess.run([probe, index], input=asked, capture_output=True, text=True, check=True)
    return {a['id']: a for a in map(json.loads, done.stdout.splitlines())}


def place_of(items, name, point):
    """Where in the list the place is, from 1: its name, within 600 m. None when it is not there."""
    return next((n for n, i in enumerate(items or [], 1) if fold(i['label']) == fold(name) and km(i['point'], point) <= 0.6), None)


NEAR_FOUND, NEAR_FIRST, MADE_UP = 57, ('keerthi rendezvous', 'kirthi rendezvous'), 2


def near(cases, index, probe, sample_path=None, before=None):
    lines = [line.split('\t') for line in Path(cases).read_text().splitlines() if line and not line.startswith('#')]
    answers = ask(probe, index, [(q, q, float(lon), float(lat)) for q, _, lon, lat in lines])
    failed, found, invented, real = [], 0, 0, 0
    for q, name, lon, lat in lines:
        items = answers[q].get('items')
        if name == '-':
            if items:
                invented += 1
                print('made up, but found:', q, '->', items[0]['label'])
            continue
        real += 1
        at = place_of(items, name, (float(lon), float(lat)))
        if at and at <= 3:
            found += 1
        else:
            print('not in the first three:', q, '->', name, at, [i['label'] for i in (items or [])[:3]])
        if q in NEAR_FIRST and at != 1:
            failed.append(f'{q} is not first')
    print(f'mistyped: {found} of {real} in the first three; made up: {invented} of {len(lines) - real} found something')
    if found < NEAR_FOUND or real != 60:
        failed.append('mistyped names')
    if invented > MADE_UP or len(lines) - real != 40:
        failed.append('made-up names')
    if sample_path:
        kept, moved, old = rows(sample_path), 0, {a['id']: a['items'] for a in rows(before)}
        now = ask(probe, index, [(s['id'], s['name'].encode()[:64].decode(errors='ignore'), *CITIES[s['city']][:2]) for s in kept])
        for s in kept:
            # A known society has no point of its own, so its place is what the earlier answer gave.
            was = next((n for n, i in enumerate(old[s['id'] + '|name'] or [], 1) if judge(s, [i])[0] == 'top5'), None)
            item = was and old[s['id'] + '|name'][was - 1]
            at = was and place_of(now[s['id']].get('items'), item['label'], item['point'])
            if was and (not at or at > was):
                moved += 1
                print('moved down:', s['name'], was, '->', at)
        print(f'sample: {len(kept)} names, {moved} further down than before')
        if moved:
            failed.append('the sample')
    print('PASS' if not failed else 'FAIL: ' + ', '.join(failed))
    return 1 if failed else 0


def live(path, base='https://maps.labouffe.in/api/v1/release/', every=9):
    """The type-ahead and the full search of the running site for every `every`th known society: 30 requests."""
    def get(url):
        time.sleep(1.5)
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'maps-quality-check'}), timeout=20) as r:
            return json.load(r)
    search = urllib.parse.urljoin(base, get(base + 'bootstrap')['context']['services']['search'])
    for s in [p for p in rows(path) if p['set'] == 'known'][::every][:10]:
        lon, lat = CITIES[s['city']][:2]
        for form, endpoint, q in (('name', 'suggest', s['name']), ('locality', 'suggest', f"{s['name']} {s['locality']}"), ('locality', 'search', f"{s['name']} {s['locality']}")):
            body = get(search + endpoint + '?' + urllib.parse.urlencode({'q': q, 'lon': round(lon, 1), 'lat': round(lat, 1), 'lang': 'en', 'limit': 8}))
            if endpoint == 'suggest':
                items = body['suggestions']
            else:
                items = [{'label': f['name'] or f['label']['text'], 'point': f['geometry']['coordinates'], 'category': f['category']}
                         for f in body.get('features', []) if f.get('geometry', {}).get('type') == 'Point']
            verdict, _ = judge(s, items)
            print(f"{endpoint}\t{form}\t{verdict}\t{q}\t" + ' | '.join(i['label'] for i in items[:3]), flush=True)


if __name__ == '__main__':
    command, *args = sys.argv[1:]
    sys.exit({'sample': sample, 'questions': questions, 'score': score, 'near': near, 'live': live}[command](*args))

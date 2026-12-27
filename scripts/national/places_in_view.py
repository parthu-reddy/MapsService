#!/usr/bin/env python3
"""Check the places in view of a built type-ahead index against the source files it was made from.

    places_in_view.py INDEX PROBE OSM_DIRECTORY OVERTURE_DIRECTORY [--boxes 20] [--seed 1]

It reads the sources itself and takes nothing from the Go reader: for each box (around places drawn from the sources)
every place shown must be in the sources, at that point and of that group, and every named source place of a group must
be shown, unless one of the same name nearby stands for it (the index has one row for repeats of a name and address). Then it times city-wide boxes. Exit 1 on any difference.
"""
import argparse
import json
import math
import pathlib
import random
import re
import subprocess
import sys
import unicodedata

ROOT = pathlib.Path(__file__).resolve().parents[2]
SAME_KM = 5.0  # places of one name and address text are one row; further apart than this they never were
QUESTION_BYTES = 60
JUDGED = {'overture:historic_site', 'overture:real_estate_service', 'building:yes'}  # homes.go reads their names


def table():
    kinds = {}
    for group in json.loads((ROOT / 'internal/suggest/groups.json').read_text())['groups']:
        kinds.update({kind: group['name'] for kind in group['kinds']})
    return kinds


def group_of(category, kinds):
    return kinds.get(category) or kinds.get(category.split(':')[0] + ':*', '')


def plain(name):
    name = unicodedata.normalize('NFKD', name).casefold()
    return ' '.join(re.findall(r'[^\W_]+', ''.join(c for c in name if not unicodedata.combining(c) and c not in "'’")))


def typed(name):
    """The first whole words of a name, as many as one question may hold (suggest.MaxQueryBytes)."""
    kept = ''
    for word in name.split():
        if len((kept + ' ' + word).encode()) > QUESTION_BYTES:
            break
        kept = (kept + ' ' + word).strip()
    return kept or name


def kilometres(a, b):
    return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])), a[1] - b[1]) * 111.2


def sources(osm, overture):
    for path in (osm / 'places.ndjson', overture / 'overture.ndjson'):
        with path.open() as lines:
            for line in lines:
                p = json.loads(line)
                if 'names' in p and p['id'].startswith('osm:'):
                    yield p['id'], p['category'], p['names'], p['point']
                else:
                    yield 'overture:' + p['id'], p['category'], {'name': p['name'], **(p['names'] or {})}, p['point']


def ask(probe, index, questions):
    done = subprocess.run([probe, index], input=''.join(json.dumps(q) + '\n' for q in questions), capture_output=True, text=True, check=True)
    return [json.loads(line) for line in done.stdout.splitlines()]


def main():
    parser = argparse.ArgumentParser()
    for name in ('index', 'probe', 'osm', 'overture'):
        parser.add_argument(name, type=lambda p: pathlib.Path(p).resolve())
    parser.add_argument('--boxes', type=int, default=20)
    parser.add_argument('--seed', type=int, default=1)
    a = parser.parse_args()
    kinds, chance, places, cells = table(), random.Random(a.seed), {}, {}
    for id_, category, names, point in sources(a.osm, a.overture):
        places[id_] = (category, names, point)
        cells.setdefault((math.floor(point[0] * 50), math.floor(point[1] * 50)), []).append(id_)
    centres = [places[i][2] for i in chance.sample(sorted(places), 6 * a.boxes)]
    questions, side = [], 0.016
    for n, (lon, lat) in enumerate(centres):
        half = side / 2 if n % 2 else side / 8  # towns and villages, and streets of cities
        questions.append(dict(id=str(n), box=[round(v, 6) for v in (lon - half, lat - half, lon + half, lat + half)], groups=[]))
    checked, compared, stood_for, absent, wrong = 0, 0, 0, [], []
    for question, answer in zip(questions, ask(a.probe, a.index, questions)):
        if answer.get('error') or answer.get('total', 0) > 200 or answer.get('total', 0) < 5 or checked == a.boxes:
            if answer.get('error'):
                wrong.append(f"{question['box']}: {answer['error']}")
            continue
        checked += 1
        west, south, east, north = question['box']
        shown = {p['id']: p for p in answer['places']}
        if len(shown) != answer['total']:
            wrong.append(f"{question['box']}: {len(shown)} places, total {answer['total']}")
        for id_, p in shown.items():
            compared += 1
            category, names, point = places.get(id_, (None, {}, None))
            if point is None or kilometres(point, p['point']) > 0.001 or not (west - 1e-6 <= point[0] <= east + 1e-6 and south - 1e-6 <= point[1] <= north + 1e-6):
                wrong.append(f'{id_}: not in the sources, or elsewhere')
            elif category not in JUDGED and p['group'] != group_of(category, kinds):
                wrong.append(f"{id_}: {category} shown as {p['group']}")
        for x in range(math.floor(west * 50), math.floor(east * 50) + 1):
            for y in range(math.floor(south * 50), math.floor(north * 50) + 1):
                for id_ in cells.get((x, y), []):
                    category, names, point = places[id_]
                    if id_ in shown or category in JUDGED or not group_of(category, kinds) or not (west < point[0] < east and south < point[1] < north):
                        continue
                    compared += 1
                    absent.append((id_, category, names, point))
    # Each absent place is asked for by its name.
    answers = ask(a.probe, a.index, [dict(id=i, q=typed(names['name']), lon=round(at[0], 1), lat=round(at[1], 1)) for i, _, names, at in absent])
    for (id_, category, names, point), answer in zip(absent, answers):
        called = {plain(v) for v in names.values()} - {''}
        if not called or any(plain(s['label']) in called and kilometres(s['point'], point) <= SAME_KM for s in answer['items'] or []):
            stood_for += 1
        else:
            wrong.append(f"{id_} ({names['name']}, {category}) at {point} is not shown")
    cities = dict(Bengaluru=(77.5946, 12.9716), Mumbai=(72.8777, 19.076), Delhi=(77.209, 28.6139), Kolkata=(88.3639, 22.5726))
    timed = [dict(id=f'{city} {size} {" ".join(g) or "all"}', box=[lon - size / 2, lat - size / 2, lon + size / 2, lat + size / 2], groups=g)
             for city, (lon, lat) in cities.items() for size in (0.02, 0.08, 0.25) for g in ([], ['homes'])] * 5
    times = {}
    for answer in ask(a.probe, a.index, timed):
        times.setdefault(answer['id'], []).append(answer['ms'])
    print(json.dumps(dict(status='failed' if wrong or checked < a.boxes else 'passed', boxes=checked, places_compared=compared,
                          shown_by_another_of_the_same_name=stood_for, differences=wrong[:40], difference_count=len(wrong),
                          milliseconds={k: dict(first=v[0], median=sorted(v)[len(v) // 2]) for k, v in times.items()}), indent=1, ensure_ascii=False))
    return 1 if wrong or checked < a.boxes else 0


if __name__ == '__main__':
    sys.exit(main())

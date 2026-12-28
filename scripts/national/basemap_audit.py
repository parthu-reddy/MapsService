#!/usr/bin/env python3
"""Audit one national basemap build for what a visitor would see as a missing or slow tile. Read only, under a minute.

    python3 scripts/national/basemap_audit.py ARCHIVE.mbtiles

Prints one JSON object and exits 1 when a limit of config/basemap-audit.json is broken; `broken` names each one.
national_basemap.py prepare refuses such a build.
  largest_kb          the biggest stored tile of each zoom 0 to 11, and of a fixed sample of zooms 12 to 14
  states_missing      Indian states and union territories with no boundary of their own in any zoom 5 tile
  seams               polygons that cross an edge between two tiles, and how many are absent on the other side
  sea_tiles_water     of the open-sea points, how many have `sea` in their zoom 8 tile
  inland_sea          inland points whose zoom 12 tile wrongly holds `sea`, or is not in the archive
  sea_slivers         gaps between two pieces of the sea, which show as thin lines of land, in zooms 0 to 5
  rejected            shapes the build left out
  open_outlines       areas whose outline has a gap in the source, by layer; open_states: those among them that are a state,
                      with how many lines are missing and how many ends are open.
                      A boundary is drawn up to the gap; an area is drawn from its closed rings, or not at all
  log_problems        lines of the build log in which the engine warns or fails; a large tile is reported by largest_kb
  build_errors        what the engine itself dropped or repaired, by kind (data-errors.ndjson, written by the profile)
"""
import collections
import gzip
import json
import math
import random
import re
import sqlite3
import sys
from multiprocessing import Pool
from pathlib import Path

LIMITS = Path(__file__).resolve().parents[2]/'config/basemap-audit.json'
SEAM_SAMPLE = {5: 99, 6: 99, 7: 150, 8: 250, 10: 400, 12: 500, 13: 500, 14: 700}
EXTENT, PAST_EDGE = 4096, 64  # the archive's extent; half of the 8 pixel buffer
archive = None


def connect(path):
    global archive
    archive = sqlite3.connect(f'file:{path}?mode=ro&immutable=1', uri=True)


def tile(z, x, y):
    row = archive.execute('select tile_data from tiles where zoom_level=? and tile_column=? and tile_row=?', (z, x, (1 << z) - 1 - y)).fetchone()
    return gzip.decompress(row[0]) if row else b''


def varint(b, i):
    value = shift = 0
    while True:
        byte = b[i]
        i, value, shift = i + 1, value | (byte & 127) << shift, shift + 7
        if byte < 128:
            return value, i


def fields(b):
    i = 0
    while i < len(b):
        key, i = varint(b, i)
        if key & 7 == 0:
            value, i = varint(b, i)
        else:
            size, i = varint(b, i) if key & 7 == 2 else (4 if key & 7 == 5 else 8, i)
            value, i = b[i:i + size], i + size
        yield key >> 3, value


def packed(b):
    i, out = 0, []
    while i < len(b):
        value, i = varint(b, i)
        out.append(value)
    return out


def features(data, wanted):
    """(layer, geometry type, attributes, encoded geometry) of the wanted layers."""
    for number, layer in fields(data):
        parts = collections.defaultdict(list)
        if number == 3:
            for n, v in fields(layer):
                parts[n].append(v)
        if number != 3 or parts[1][0].decode() not in wanted:
            continue
        keys = [k.decode() for k in parts[3]]
        values = [next((v.decode() for n, v in fields(raw) if n == 1), None) for raw in parts[4]]
        for raw in parts[2]:
            one = dict(fields(raw))
            tags = packed(one.get(2, b''))
            yield parts[1][0].decode(), one.get(3), {keys[k]: values[v] for k, v in zip(tags[::2], tags[1::2])}, one.get(4, b'')


def rings(encoded):
    """The points of each ring, without the closing one."""
    raw, i, x, y, out = packed(encoded), 0, 0, 0, []
    while i < len(raw):
        command, i = raw[i], i + 1
        if command & 7 == 1:
            out.append([])
        if command & 7 != 7:
            for _ in range(command >> 3):
                x, y, i = x + ((raw[i] >> 1) ^ -(raw[i] & 1)), y + ((raw[i + 1] >> 1) ^ -(raw[i + 1] & 1)), i + 2
                out[-1].append((x, y))
    return out


def points(encoded):
    return [point for ring in rings(encoded) for point in ring]


def slivers(ring):
    """Corners under 2 degrees between two sides of 100 or more: no shore looks so at these zooms, a gap between two pieces does."""
    found = []
    for before, corner, after in zip(ring[-1:] + ring[:-1], ring, ring[1:] + ring[:1]):
        a, b = ((p[0] - corner[0], p[1] - corner[1]) for p in (before, after))
        sides = math.hypot(*a), math.hypot(*b)
        if min(sides) >= 100 and a[0] * b[0] + a[1] * b[1] > math.cos(math.radians(2)) * sides[0] * sides[1]:
            found.append(corner)
    return found


def sea_slivers():
    """'z/x/y at px,py' of every sliver of land in the sea of zooms 0 to 5, which show the whole country at once."""
    out = []
    for z, x, row in archive.execute('select zoom_level, tile_column, tile_row from tiles where zoom_level < 6').fetchall():
        y = (1 << z) - 1 - row
        for _, _, tags, encoded in features(tile(z, x, y), ('water',)):
            if tags.get('class') == 'sea':
                out += [f'{z}/{x}/{y} at {px},{py}' for ring in rings(encoded) for px, py in slivers(ring)]
    return out


def polygons(z, x, y):
    out = collections.defaultdict(list)
    for layer, kind, tags, encoded in features(tile(z, x, y), ('land', 'water')):
        if kind == 3 and 'feature_ref' in tags:  # the sea has no identity to look for on the other side
            out[layer, tags['feature_ref']] += points(encoded)
    return out


def seams(address):
    z, x, y = address
    here, crossing, absent = polygons(z, x, y), 0, 0
    for axis, other in ((0, polygons(z, x + 1, y)), (1, polygons(z, x, y + 1))):
        for near, far, past in ((here, other, lambda v: v > EXTENT + PAST_EDGE), (other, here, lambda v: v < -PAST_EDGE)):
            for name, line in near.items():
                along = [p[1 - axis] for p in line if past(p[axis])]
                if along and max(along) - min(along) > PAST_EDGE and min(along) < EXTENT - 96 and max(along) > 96:
                    crossing, absent = crossing + 1, absent + (name not in far)
    return crossing, absent


def address(lon, lat, z):
    n = 1 << z
    return z, int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def sea(lon, lat, zoom, absent=False):
    """Whether the tile of this point holds sea; `absent` is the answer when the archive has no such tile."""
    data = tile(*address(lon, lat, zoom))
    return any(tags.get('class') == 'sea' for _, _, tags, _ in features(data, ('water',))) if data else absent


def data_errors(path):
    """{kind: count} of what the engine dropped or repaired, over every process of the build; None unless each one reported."""
    if not path.is_file():
        return None
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    if [row['process'] for row in rows] not in (['prepare', 'encode'], ['single']):
        return None
    return dict(sorted(sum((collections.Counter(row['counts']) for row in rows), collections.Counter()).items()))


def log_problems(path):
    """The engine reports a feature it lost in its log alone, and goes on. None when there is no log."""
    if not path.is_file():
        return None
    return [line.strip()[:200] for line in path.read_text(errors='replace').splitlines()
            if re.search(r'\d:\d\d:\d\d (WAR|ERR)\b', line) and not re.search(r'\} \d+kb uncompressed$', line)]


def rows_of(path):
    return [json.loads(line) for line in path.read_text().splitlines()] if path.is_file() else None


def load():
    return json.loads(LIMITS.read_text())


def audit(path, limits=None):
    """What the archive and the two files beside it hold; `broken` judges it."""
    limits = limits or load()
    path = Path(path).resolve()
    connect(path)
    largest = dict(archive.execute('select zoom_level, max(length(tile_data)) from tiles where zoom_level < 12 group by zoom_level'))
    picks, chance = [], random.Random(1)
    for z, count in SEAM_SAMPLE.items():
        _, west, north = address(68, 36, z)
        _, east, south = address(97.4, 7, z)
        picks += [(z, chance.randint(west, east), chance.randint(north, south)) for _ in range(count)]
    for z in (12, 13, 14):
        sizes = [archive.execute('select max(length(tile_data)) from tiles where zoom_level=? and tile_column between ? and ? and tile_row between ? and ?',
                                 (z, x - 3, x + 3, (1 << z) - y - 4, (1 << z) - y + 2)).fetchone()[0] or 0
                 for _, x, y in (address(*city, z) for city in ((77.59, 12.97), (77.21, 28.61), (72.88, 19.08), (75.83, 22.74), (88.36, 22.57)))]
        largest[z] = max(sizes)
    named = set()
    for x, row in archive.execute('select tile_column, tile_row from tiles where zoom_level=5').fetchall():
        for _, _, tags, _ in features(tile(5, x, 31 - row), ('boundaries',)):
            if tags.get('admin_level') == '4':
                named |= {tags.get('name'), tags.get('name:en')}
    with Pool(6, connect, (path,)) as pool:
        found = pool.map(seams, picks, chunksize=16)
    ledger, outlines = rows_of(path.parent/'geometry-rejections.ndjson'), rows_of(path.parent/'open-outlines.ndjson')
    return {
        'archive': str(path), 'largest_kb': {z: size // 1024 for z, size in sorted(largest.items())},
        'states_missing': [s for s in limits['states'] if s not in named],
        'seams': {'crossing': sum(c for c, _ in found), 'absent': sum(a for _, a in found)},
        'sea_tiles_water': sum(sea(*at, 8) for at in limits['sea_points']),
        'inland_sea': [name for name, at in limits['inland_points'].items() if sea(*at, 12, absent=True)],
        'sea_slivers': sea_slivers(),
        'rejected': None if ledger is None else len(ledger),
        'open_outlines': None if outlines is None else dict(sorted(collections.Counter(name for row in outlines for name in row['layers']).items())),
        'open_states': None if outlines is None else {row['feature_ref']: [row['missing'], row['open_ends']] for row in outlines if row.get('admin_level') == '4'},
        'log_problems': log_problems(path.parent/'native.log'),
        'build_errors': data_errors(path.parent/'data-errors.ndjson')}


def broken(found, limits):
    """One plain sentence for each limit that what was found breaks."""
    out = []
    bands = {tuple(map(int, (band.split('-') * 2)[:2])): kb for band, kb in limits['largest_tile_kb'].items()}
    for zoom, size in found['largest_kb'].items():
        limit = next((kb for (low, high), kb in bands.items() if low <= int(zoom) <= high), None)
        if limit is None:
            out.append(f'Zoom {zoom} has tiles but no size limit.')
        elif size > limit:
            out.append(f'The largest tile of zoom {zoom} is {size} KB; the limit is {limit} KB.')
    missing, seams = found['states_missing'], found['seams']
    if len(missing) > limits['states_missing']:
        out.append(f'States with no boundary: {", ".join(missing)}.')
    if seams['absent'] > limits['seams_absent']:
        out.append(f'{seams["absent"]} shapes stop at the edge of a tile.')
    if seams['crossing'] < limits['seams_crossing_at_least']:
        out.append(f'Only {seams["crossing"]} shapes crossing a tile edge were seen; at least {limits["seams_crossing_at_least"]} are needed to judge the edges.')
    if found['sea_tiles_water'] < limits['sea_tiles_water']:
        out.append(f'Only {found["sea_tiles_water"]} of {limits["sea_tiles_water"]} open-sea tiles show sea.')
    if found['inland_sea']:
        out.append(f'Sea is drawn inland, or the tile is missing, at {", ".join(found["inland_sea"])}.')
    if found['sea_slivers']:
        out.append(f'{len(found["sea_slivers"])} slivers of land show in the sea, the first in {found["sea_slivers"][0]}.')
    if found['build_errors'] is None:
        out.append('The counts of engine errors (data-errors.ndjson) are missing or not from every process of the build.')
    else:
        out += [f'The engine reports {count} of {kind}; the reviewed number is {limits["build_errors"].get(kind, 0)}.'
                for kind, count in found['build_errors'].items() if count > limits['build_errors'].get(kind, 0)]
    if found['log_problems'] is None:
        out.append('The build log (native.log) is missing.')
    elif found['log_problems']:
        out.append(f'The build log holds {len(found["log_problems"])} warnings or errors, the first: {found["log_problems"][0]}')
    if found['rejected'] is None:
        out.append('The list of left-out shapes (geometry-rejections.ndjson) is missing.')
    elif found['rejected'] > limits['rejected_shapes']:
        out.append(f'The build left out {found["rejected"]} shapes; the reviewed number is {limits["rejected_shapes"]}.')
    if found['open_outlines'] is None:
        return out + ['The list of open outlines (open-outlines.ndjson) is missing.']
    out += [f'{count} outlines of {name} have a gap; the reviewed number is {limits["open_outlines"].get(name, 0)}.'
            for name, count in found['open_outlines'].items() if count > limits['open_outlines'].get(name, 0)]
    known, states = limits['open_states'], found['open_states']
    out += [f'The outline of {ref}, a state, has a gap and no reason is given.' for ref in states if not known.get(ref, {}).get('reason', '').strip()]
    out += [f'The outline of {ref} lacks {gap[0]} lines and has {gap[1]} open ends; the reviewed gap is {known[ref]["gap"]}.'
            for ref, gap in states.items() if ref in known and gap != known[ref]['gap']]
    out += [f'The outline of {ref} has no gap any more; take it off the list.' for ref in known if ref not in states]
    return out


def main(argv):
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    limits = load()
    found = audit(argv[0], limits)
    wrong = broken(found, limits)
    print(json.dumps(dict(found, broken=wrong), indent=1))
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

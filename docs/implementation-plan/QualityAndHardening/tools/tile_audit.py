#!/usr/bin/env python3
"""Audit one national basemap archive for what a visitor would see as a missing or slow tile. Read only, under a minute.

    python3 docs/implementation-plan/QualityAndHardening/tools/tile_audit.py ARCHIVE.mbtiles

Prints one JSON object. It reports; validation.md holds the limits.
  largest_kb          the biggest stored tile of each zoom 0 to 11, and of a fixed sample of zooms 12 to 14
  states_missing      Indian states and union territories with no boundary of their own in any zoom 5 tile
  seams               polygons that cross an edge between two tiles, and how many are absent on the other side
  sea_tiles_water     of five zoom 8 tiles that are open sea, how many hold water
  rejected            features the build left out; build_errors: Planetiler's own "data errors" lines
"""
import collections
import gzip
import json
import math
import random
import sqlite3
import sys
from multiprocessing import Pool
from pathlib import Path

STATES = ('Andaman and Nicobar Islands', 'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chandigarh', 'Chhattisgarh',
          'Dadra and Nagar Haveli and Daman and Diu', 'Delhi', 'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh', 'Jammu and Kashmir',
          'Jharkhand', 'Karnataka', 'Kerala', 'Ladakh', 'Lakshadweep', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya',
          'Mizoram', 'Nagaland', 'Odisha', 'Puducherry', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura',
          'Uttar Pradesh', 'Uttarakhand', 'West Bengal')
SEA = ((83.5, 13.5), (87.5, 17.5), (71.0, 15.0), (70.5, 18.0), (78.0, 6.5))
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


def points(encoded):
    raw, i, x, y, out = packed(encoded), 0, 0, 0, []
    while i < len(raw):
        command, i = raw[i], i + 1
        if command & 7 != 7:
            for _ in range(command >> 3):
                x, y, i = x + ((raw[i] >> 1) ^ -(raw[i] & 1)), y + ((raw[i + 1] >> 1) ^ -(raw[i + 1] & 1)), i + 2
                out.append((x, y))
    return out


def polygons(z, x, y):
    out = collections.defaultdict(list)
    for layer, kind, tags, encoded in features(tile(z, x, y), ('land', 'water')):
        if kind == 3:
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


def main(path):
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
    rejections, log = path.parent/'geometry-rejections.ndjson', path.parent/'native.log'
    errors = log.read_text(errors='replace').split('data errors:')[-1].splitlines() if log.is_file() else None
    print(json.dumps({
        'archive': str(path), 'largest_kb': {z: size // 1024 for z, size in sorted(largest.items())},
        'states_missing': [s for s in STATES if s not in named],
        'seams': {'crossing': sum(c for c, _ in found), 'absent': sum(a for _, a in found)},
        'sea_tiles_water': sum(any(True for _ in features(tile(*address(*at, 8)), ('water',))) for at in SEA),
        'rejected': len(rejections.read_text().splitlines()) if rejections.is_file() else None,
        'build_errors': None if errors is None else [e.split('- \t')[-1] for e in errors if '- \t' in e and 'overall' not in e and 'archive' not in e and '  ' not in e.split('- \t')[-1] and 'features' not in e]}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1])

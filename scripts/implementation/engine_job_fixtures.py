#!/usr/bin/env python3
"""Self-authored connected regional grid and independent spherical route bounds."""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import math

import osmium


def distance(a, b):
    lat1, lat2 = map(math.radians, (a[1], b[1]))
    dlat, dlon = lat2 - lat1, math.radians(b[0] - a[0])
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(h))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--side', type=int, default=224)
    args = ap.parse_args()
    if importlib.metadata.version('osmium') != '4.3.2':
        raise ValueError('converter version drift')
    if not 224 <= args.side <= 512: raise ValueError('bounded grid side')
    side, step, lon, lat = args.side, .001, 77.0, 12.0
    nodes, ways = side * side, 2 * side * (side - 1)
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / 'network.osm.pbf'

    def point(row, col):
        # Author integer microdegrees first, independently of the Go decoder.
        return ((77000000 + col * 1000) / 1000000, (12000000 + row * 1000) / 1000000)

    with osmium.SimpleWriter(str(path)) as writer:
        for row in range(side):
            for col in range(side):
                writer.add_node(osmium.osm.mutable.Node(id=row * side + col + 1, location=point(row, col)))
        wid = 0
        for row in range(side):
            for col in range(side):
                start = row * side + col + 1
                for delta, allowed, direction in [(1, col < side - 1, 'Row'), (side, row < side - 1, 'Column')]:
                    if not allowed:
                        continue
                    wid += 1
                    writer.add_way(osmium.osm.mutable.Way(id=wid, nodes=[start, start + delta], tags={
                        'highway': 'residential', 'maxspeed': '30',
                        'name': 'ಪ್ರಾದೇಶಿಕ ' + direction + ' ' + str(row if direction == 'Row' else col),
                        'fixture_entropy': hashlib.sha256(str(wid).encode()).hexdigest(),
                    }))
    # Count the actual independently encoded input, including reference order.
    counts, refs, last = {'node': 0, 'way': 0}, 0, {'node': 0, 'way': 0}
    for item in osmium.FileProcessor(path):
        kind = 'node' if item.is_node() else 'way' if item.is_way() else 'unexpected'
        if kind not in counts or item.id <= last[kind]:
            raise ValueError('unexpected entity or unsorted IDs')
        counts[kind] += 1
        last[kind] = item.id
        if item.is_way():
            ids = [n.ref for n in item.nodes]
            if len(ids) != 2 or not 1 <= ids[0] < ids[1] <= nodes or ids[1] - ids[0] not in (1, side):
                raise ValueError('invalid grid edge')
            refs += len(ids)
    if counts != {'node': nodes, 'way': ways} or refs != 2 * ways or path.stat().st_size <= 1 << 20:
        raise ValueError('regional workload cardinality/size mismatch')
    start, east, north, corner = point(0, 0), point(0, side - 1), point(side - 1, 0), point(side - 1, side - 1)
    horizontal = sum(distance(point(0, c), point(0, c + 1)) for c in range(side - 1))
    vertical = sum(distance(point(r, 0), point(r + 1, 0)) for r in range(side - 1))
    top = sum(distance(point(side - 1, c), point(side - 1, c + 1)) for c in range(side - 1))
    # The diagonal must use one of the grid's Manhattan paths; latitude bounds
    # its horizontal contribution. A 0.6% allowance covers native earth models
    # and metre rounding, while rejecting missing corridors and gross detours.
    routes = []
    for name, end, low, high in [('east', east, horizontal, horizontal), ('north', north, vertical, vertical), ('diagonal', corner, top + vertical, horizontal + vertical)]:
        routes.append(dict(name=name, start=start, end=end, expected_min=math.floor(low * .994), expected_max=math.ceil(high * 1.006)))
    oracle = dict(status='passed', synthetic=True, converter='osmium==4.3.2', side=side, spacing_degrees=step,
                  nodes=nodes, ways=ways, elements=nodes + ways, references=refs, bytes=path.stat().st_size,
                  bounds=[lon, lat, lon + (side - 1) * step, lat + (side - 1) * step], routes=routes,
                  scope='Self-authored connected grid; no actual regional/India coverage or source admission.')
    (args.output / 'oracle.json').write_text(json.dumps(oracle, indent=2) + '\n')
    print(json.dumps(oracle))


if __name__ == '__main__':
    main()

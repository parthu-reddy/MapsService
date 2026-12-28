#!/usr/bin/env python3
"""Ask the live site for a fixed sample of tiles, read only, four at a time (about 15 seconds). Prints one JSON object.

    python3 docs/implementation-plan/QualityAndHardening/tools/live_tiles.py REVISION
"""
import collections
import concurrent.futures
import json
import math
import sys
import time
import urllib.error
import urllib.request

PLACES = ((77.59, 12.97), (77.21, 28.61), (72.88, 19.08), (88.36, 22.57), (78.49, 17.39), (78.5, 23.2), (71.2, 27.0), (74.0, 15.4))


def ask(revision, address):
    request = urllib.request.Request(f'https://maps.labouffe.in/public/{revision}/tiles/%d/%d/%d.mvt' % address, headers={'Accept-Encoding': 'gzip', 'User-Agent': 'maps-tile-check'})
    started, size = time.monotonic(), 0
    try:
        with urllib.request.urlopen(request, timeout=20) as answer:
            size, code = len(answer.read()), answer.status
    except urllib.error.HTTPError as error:
        code = error.code
    except OSError as error:
        code = type(error).__name__
    return address, code, size, time.monotonic() - started


def main(revision):
    wanted = {(z, int((lon + 180) / 360 * (1 << z)), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * (1 << z))) for lon, lat in PLACES for z in range(15)}
    # Four at a time: far below the 100 a second that the gateway allows one client.
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(lambda address: ask(revision, address), sorted(wanted)))
    largest = collections.Counter()
    for (z, _, _), _, size, _ in rows:
        largest[z] = max(largest[z], size // 1024)
    print(json.dumps({'tiles': len(rows), 'status': collections.Counter(str(code) for _, code, _, _ in rows), 'largest_kb': largest,
                      'bad': [[*address, code] for address, code, size, _ in rows if code not in (200, 204) or (code == 200 and not size)],
                      'p95_s': round(sorted(seconds for *_, seconds in rows)[len(rows) * 95 // 100], 2)}))


if __name__ == '__main__':
    main(sys.argv[1])

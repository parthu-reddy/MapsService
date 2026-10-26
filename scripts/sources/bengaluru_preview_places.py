#!/usr/bin/env python3
"""Bounded place jump list from the hash-verified local Bengaluru extract."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time
import osmium


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, required=True)
    ap.add_argument('--sha256', required=True)
    ap.add_argument('--output', type=Path, required=True)
    ap.add_argument('--report', type=Path, required=True)
    a = ap.parse_args()
    start = time.monotonic()
    digest = lambda: hashlib.sha256(a.source.read_bytes()).hexdigest()
    if importlib.metadata.version('osmium') != '4.3.2' or a.source.stat().st_size > 512_000_000 or digest() != a.sha256:
        raise ValueError('pinned converter and bounded verified extract required')
    if a.output.exists() or a.report.exists():
        raise ValueError('unused output paths required')
    places = []
    for n in osmium.FileProcessor(str(a.source), entities=osmium.osm.NODE).with_filter(osmium.filter.KeyFilter('place')):
        name = n.tags.get('name:en') or n.tags.get('name')
        if name and n.location.valid() and 77.30 <= n.location.lon <= 77.95 and 12.65 <= n.location.lat <= 13.35:
            places.append(dict(name=name, lon=n.location.lon, lat=n.location.lat))
        if len(places) > 10_000:
            raise ValueError('place budget exceeded')
    places.sort(key=lambda p: (p['name'].casefold(), p['lon'], p['lat']))
    a.output.write_text(json.dumps(places, ensure_ascii=False, indent=2)+'\n')
    if digest() != a.sha256:
        raise ValueError('source drift')
    a.report.write_text(json.dumps(dict(status='passed', source_sha256=a.sha256, count=len(places),
                                      output_sha256=hashlib.sha256(a.output.read_bytes()).hexdigest(),
                                      elapsed_seconds=time.monotonic()-start), indent=2)+'\n')
    print(json.dumps(dict(operation='bengaluru_places', stage='complete', count=len(places),
                         elapsed_seconds=time.monotonic()-start)))


if __name__ == '__main__':
    main()

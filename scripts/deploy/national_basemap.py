#!/usr/bin/env python3
"""Prepare the admitted OSM India basemap (H6, 3 Dec 2026) for the deployment, from an existing national build.

A national build (`.tools/national/india-basemap/<run>/`: basemap.mbtiles, build.json, pins.json) is not rebuilt here. This
script turns one into what `stack.py configure --fixtures` consumes, reusing the build's receipts:

    python3 scripts/deploy/national_basemap.py prepare --build DIR [--out DIR] [--pin]
    python3 scripts/deploy/national_basemap.py push [--out DIR]       # basemap.mbtiles to the VM data root, hash-verified

`prepare` writes <out>/public-maps/snapshot/{manifest.json,schema.json}, <out>/map-assets/bundle (the OSM display bundle)
and <out>/national.json, and a receipt under evidence/deploy/oracle-staging/national/. It refuses a build whose source
is not the H6-admitted extract (stack_build.H6_ADMITTED_SOURCES): a newer extract needs a new H6 decision first
(scripts/deploy/national_rebuild.py check sizes and admits a new extract before any build).
The 3.3 GB archive is never put in the managed runtime trees (stack.place builds them in memory and the rollout
generation hashes them); it lives on the VM at /opt/maps/data/basemap/basemap.mbtiles, which Martin mounts read-only.
"""
import argparse
import gzip
import hashlib
import json
import math
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
sys.path.insert(0, str(ROOT/'scripts/mapassets'))
import stack_build  # noqa: E402
import build as mapassets_build  # noqa: E402

DEFAULT_OUT = ROOT/'.tools/deploy/oracle-staging/national'
RECEIPTS = ROOT/'evidence/deploy/oracle-staging/national'
SCHEMA = ROOT/'pipelines/basemap/schema.v1.json'
SERVER_DATA = '/opt/maps/data/basemap'
MAX_SAMPLES = 64  # internal/publicmaps maxNationalSamples
# (name, lon, lat, zooms): fixed sample sites, so a newer build is checked at the same places.
SITES = (('bengaluru', 77.5946, 12.9716, range(0, 15)), ('delhi', 77.2090, 28.6139, range(0, 15)),
         ('mumbai', 72.8777, 19.0760, (4, 8, 10, 12, 14)), ('kolkata', 88.3639, 22.5726, (4, 8, 10, 12, 14)),
         ('chennai', 80.2707, 13.0827, (4, 8, 10, 12, 14)), ('hyderabad', 78.4867, 17.3850, (4, 8, 10, 12, 14)),
         ('guwahati', 91.7362, 26.1445, (6, 10, 14)), ('port-blair', 92.7265, 11.6234, (6, 10, 14)))


class Refused(Exception):
    pass


def sha256_file(path, chunk=1 << 24):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        while block := handle.read(chunk):
            digest.update(block)
    return digest.hexdigest()


def tile_of(lon, lat, zoom):
    n = 1 << zoom
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)
    return zoom, min(max(x, 0), n - 1), min(max(y, 0), n - 1)


def samples(connection):
    """Existing tiles at the fixed sites, with the SHA-256 of the decoded tile Martin serves (MBTiles stores gzip)."""
    found, seen = [], set()
    for _, lon, lat, zooms in SITES:
        for zoom in zooms:
            z, x, y = tile_of(lon, lat, zoom)
            if (z, x, y) in seen:
                continue
            row = connection.execute('select tile_data from tiles where zoom_level=? and tile_column=? and tile_row=?',
                                     (z, x, (1 << z) - 1 - y)).fetchone()
            if row is None:
                continue
            seen.add((z, x, y))
            data = bytes(row[0])
            data = gzip.decompress(data) if data[:2] == b'\x1f\x8b' else data
            found.append(dict(z=z, x=x, y=y, sha256=hashlib.sha256(data).hexdigest()))
    if not found or len(found) > MAX_SAMPLES:
        raise Refused(f'sample count {len(found)} outside 1..{MAX_SAMPLES}')
    return sorted(found, key=lambda t: (t['z'], t['x'], t['y']))


def prepare(build, out, pin=False):
    build, out = Path(build).resolve(), Path(out)
    started = time.monotonic()
    info = json.loads((build/'build.json').read_text())
    if info.get('source_sha256') not in stack_build.H6_ADMITTED_SOURCES:
        raise Refused('build source is not the H6-admitted OSM India extract; a new extract needs a new H6 decision')
    archive = build/'basemap.mbtiles'
    if archive.stat().st_size != info['archive_bytes']:
        raise Refused('basemap.mbtiles size differs from build.json')
    cache = out/'archive-hash.json'
    key = f'{archive}:{archive.stat().st_size}:{archive.stat().st_mtime_ns}'
    cached = json.loads(cache.read_text()) if cache.is_file() else {}
    archive_sha = cached.get('sha256') if cached.get('key') == key else sha256_file(archive)  # reuse an unchanged hash
    if archive_sha != info['archive_sha256']:
        raise Refused('basemap.mbtiles hash differs from build.json')
    out.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(dict(key=key, sha256=archive_sha)))
    connection = sqlite3.connect(f'file:{archive}?mode=ro', uri=True)
    try:
        meta = dict(connection.execute('select name, value from metadata'))
        layers = json.loads(meta['json'])['vector_layers']
        bounds = [float(v) for v in meta['bounds'].split(',')]
        tiles = samples(connection)
    finally:
        connection.close()
    snapshot, bundle = out/'public-maps/snapshot', out/'map-assets/bundle'
    for target in (snapshot, bundle):
        if target.exists():
            raise Refused(f'{target} exists; prepare writes a fresh output directory (remove it or pass another --out)')
    snapshot.mkdir(parents=True)
    schema = SCHEMA.read_bytes()
    (snapshot/'schema.json').write_bytes(schema)
    manifest = dict(version=1, synthetic=False, production_admitted=True, source_sha256=info['source_sha256'],
                    archive_sha256=archive_sha, mbtiles_sha256=archive_sha, schema_sha256=stack_build.sha256(schema),
                    tilejson=dict(minzoom=int(meta['minzoom']), maxzoom=int(meta['maxzoom']), bounds=bounds, vector_layers=layers),
                    tiles=tiles)
    (snapshot/'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    bundle.parent.mkdir(parents=True, exist_ok=True)
    mapassets_build.build(bundle, info['source_sha256'])
    stack_build.admit((snapshot/'manifest.json').read_bytes(), 'snapshot')
    stack_build.admit((bundle/'manifest.json').read_bytes(), 'bundle')
    record = dict(build=str(build), source_sha256=info['source_sha256'], archive_sha256=archive_sha, archive_bytes=info['archive_bytes'],
                  profile_sha256=info.get('profile_sha256'), policy_sha256=info.get('policy_sha256'), sample_tiles=len(tiles),
                  snapshot_manifest_sha256=stack_build.sha256((snapshot/'manifest.json').read_bytes()),
                  bundle_manifest_sha256=stack_build.sha256((bundle/'manifest.json').read_bytes()),
                  archive_path=str(archive), elapsed_seconds=round(time.monotonic() - started, 2))
    (out/'national.json').write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
    (RECEIPTS/f'{stamp}-prepare.json').write_text(json.dumps(record, indent=2, sort_keys=True) + '\n')
    if pin:
        path = ROOT/'config/deploy/oracle-staging.json'
        config = json.loads(path.read_text())
        config['map_data'].update(fixtures=str(out), snapshot_manifest_sha256=record['snapshot_manifest_sha256'],
                                  bundle_manifest_sha256=record['bundle_manifest_sha256'], archive_sha256=archive_sha,
                                  archive_path=str(archive))
        path.write_text(json.dumps(config, indent=2) + '\n')
    return record


def push(out):
    """Send basemap.mbtiles to the VM data root (resumable rsync), then verify its SHA-256 there. A file that already
    verifies is not sent again."""
    sys.path.insert(0, str(ROOT/'scripts/deploy'))
    import remote
    record = json.loads((Path(out)/'national.json').read_text())
    target = remote.load_target()
    expected = record['archive_sha256']
    check = f'cd {SERVER_DATA} 2>/dev/null && [ "$(stat -c %s basemap.mbtiles)" = {record["archive_bytes"]} ] && sha256sum basemap.mbtiles | cut -c1-64 || true'
    present = remote.run(target, check, 'national_push', 'probe', timeout=300, root=True).strip()
    if present == expected:
        return dict(sent=False, archive_sha256=expected)
    remote.run(target, f'install -d -m 0755 -o {target["user"]} {SERVER_DATA}', 'national_push', 'directory', root=True)
    # The VM has no rsync (installing one would change the host): resume by appending the missing tail over ssh. A file
    # larger than the source is truncated first; the SHA-256 check below is the integrity gate either way.
    dest = f'{SERVER_DATA}/basemap.mbtiles'
    total = int(record['archive_bytes'])
    have = int(remote.run(target, f'stat -c %s {dest} 2>/dev/null || echo 0', 'national_push', 'resume', root=True).strip() or 0)
    if have > total:
        remote.run(target, f': > {dest}', 'national_push', 'truncate', root=True)
        have = 0
    with open(record['archive_path'], 'rb') as source:
        source.seek(have)
        subprocess.run([*remote.ssh_argv(target), f'cat >> {dest}'], stdin=source, check=True)
    verified = remote.run(target, f'cd {SERVER_DATA} && sha256sum basemap.mbtiles | cut -c1-64 && chmod 0644 basemap.mbtiles', 'national_push', 'verify', timeout=600, root=True).split()[-1]
    if verified != expected:
        # A corrupt full-length copy would otherwise be resumed as complete on every later run and never repaired.
        remote.run(target, f': > {dest}', 'national_push', 'discard_corrupt', root=True)
        raise Refused('archive on the VM does not match its SHA-256; the copy was discarded, run push again')
    return dict(sent=True, archive_sha256=expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('prepare'); p.add_argument('--build', required=True); p.add_argument('--out', default=str(DEFAULT_OUT)); p.add_argument('--pin', action='store_true')
    q = sub.add_parser('push'); q.add_argument('--out', default=str(DEFAULT_OUT))
    args = parser.parse_args()
    try:
        result = prepare(args.build, args.out, args.pin) if args.command == 'prepare' else push(args.out)
    except Refused as refusal:
        print(f'refused: {refusal}', file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())

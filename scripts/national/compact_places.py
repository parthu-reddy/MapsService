#!/usr/bin/env python3
"""Measure or prepare a source-pinned named-settlement point candidate.

Inventory streams the original source without writing an index. Preparation
requires the separate exact inventory/source/resource review. This candidate
does not include roads, addresses, ways, relations or complete POIs.
"""
from pathlib import Path
import argparse, collections, datetime as dt, hashlib, importlib.metadata, json
import math, os, resource, secrets, sys, time

os.environ['OSMIUM_POOL_THREADS'] = '1'
import osmium

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/dev'))
from owned_process import install_cancellation

PLACES = frozenset(('city', 'town', 'village', 'hamlet', 'suburb', 'neighbourhood', 'locality', 'isolated_dwelling', 'island'))
POLICY = {'version': 1, 'role': 'named_settlement_source_points_only',
          'places': sorted(PLACES), 'source_limit_bytes': 2 << 30,
          'record_limit': 1500000, 'output_limit_bytes': 256 << 20,
          'deadline_seconds': 180, 'reserve_bytes': 8 << 30,
          'production_admitted': False}

def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def encoded(row):
    return (json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':'))+'\n').encode()

def text(value, limit):
    return bool(value and len(value.encode()) <= limit and all(ord(c) >= 32 and ord(c) != 127 for c in value))

def selected(identity, lon, lat, tags):
    kind = tags.get('place', '')
    if kind not in PLACES:
        return None
    name = tags.get('name:en') or tags.get('name', '')
    if not text(name, 256):
        return None
    if not 0 < identity <= (1 << 63)-1 or not math.isfinite(lon) or not math.isfinite(lat) or not 67 <= lon <= 99 or not 5 <= lat <= 38:
        return None
    aliases = []
    for key in ('name:en', 'name', 'official_name:en', 'alt_name:en', 'alt_name'):
        for value in tags.get(key, '').split(';'):
            value = value.strip()
            if text(value, 256) and value != name and value not in aliases and len(aliases) < 8:
                aliases.append(value)
    address = {k: tags[k] for k in ('addr:city', 'addr:district', 'addr:state', 'addr:postcode') if k in tags and text(tags[k], 128)}
    return {'osm_id': str(identity), 'name': name, 'place': kind, 'lon': lon,
            'lat': lat, 'aliases': aliases, 'address': address}

class Inventory(osmium.SimpleHandler):
    def __init__(self, source_sha, output=None):
        super().__init__()
        self.source_sha, self.output = source_sha, output
        self.count = self.bytes = self.last = 0
        self.groups, self.examples = collections.Counter(), []
        self.digest = hashlib.sha256()
        self.started = time.monotonic()

    def node(self, node):
        if time.monotonic()-self.started > POLICY['deadline_seconds']:
            raise ValueError('SOURCE_INVENTORY_DEADLINE')
        if not node.location.valid():
            return
        row = selected(node.id, node.location.lon, node.location.lat, dict(node.tags))
        if row is None:
            return
        if node.id <= self.last:
            raise ValueError('SOURCE_ORDER_OR_DUPLICATE')
        self.last = node.id
        raw = encoded(row)
        self.count += 1
        self.bytes += len(raw)
        if self.count > POLICY['record_limit'] or self.bytes > POLICY['output_limit_bytes']:
            raise ValueError('COMPACT_CANDIDATE_LIMIT')
        self.digest.update(raw)
        self.groups[row['place']] += 1
        if row['place'] == 'city' and len(self.examples) < 20:
            self.examples.append(row)
        if self.output:
            self.output.write(raw)

def regular(path):
    if not path.is_absolute() or path.resolve() != path or path.is_symlink() or not path.is_file():
        raise ValueError('UNSAFE_SOURCE')
    info = path.stat()
    if not 1 <= info.st_size <= POLICY['source_limit_bytes']:
        raise ValueError('SOURCE_SIZE_LIMIT')
    return info.st_ino, info.st_size, info.st_mtime_ns

def prepare_review(review, inventory, source_sha):
    expected = {'source_sha256': source_sha, 'inventory_sha256': sha(inventory),
                'selected_sha256': json.loads(inventory.read_text())['selected_sha256'],
                'scope': 'local_named_settlement_points_only', 'maximum_output_bytes': 256 << 20,
                'minimum_free_bytes': 8 << 30, 'production_admitted': False, 'approved': True}
    if review != expected or type(review.get('approved')) is not bool or type(review.get('production_admitted')) is not bool:
        raise ValueError('EXACT_COMPACT_REVIEW_REQUIRED')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--source', type=Path, required=True)
    ap.add_argument('--source-sha256', required=True)
    ap.add_argument('--evidence', type=Path, required=True)
    ap.add_argument('--output', type=Path, help='Fresh inactive compact candidate; requires exact review and inventory')
    ap.add_argument('--inventory', type=Path)
    ap.add_argument('--review', type=Path)
    a = ap.parse_args()
    install_cancellation()
    at, rid = time.monotonic(), secrets.token_hex(8)
    out = a.evidence.absolute()
    if out.exists() or out.parent.resolve() != out.parent:
        raise ValueError('UNSAFE_EVIDENCE_OUTPUT')
    out.mkdir()
    report = {'status': 'running', 'operation': 'compact_place_inventory', 'run_id': rid,
              'scope': 'Read-only selected original nodes; no index, import, serving change, address completeness or admission',
              'policy': POLICY, 'production_ready': False}
    stage = 'source_identity'
    try:
        if importlib.metadata.version('osmium') != '4.3.2':
            raise ValueError('PINNED_PARSER_REQUIRED')
        before = regular(a.source)
        if sha(a.source) != a.source_sha256:
            raise ValueError('SOURCE_IDENTITY_CHANGED')
        if bool(a.output) != bool(a.review) or bool(a.output) != bool(a.inventory):
            raise ValueError('EXACT_COMPACT_REVIEW_REQUIRED')
        file = None
        if a.output:
            for path in (a.review, a.inventory):
                regular(path)
                if path.stat().st_size > 65536:
                    raise ValueError('REVIEW_LIMIT')
            prepare_review(json.loads(a.review.read_text()), a.inventory, a.source_sha256)
            if a.output.exists() or a.output.parent.resolve() != a.output.parent or a.source.is_relative_to(a.output) or a.output.is_relative_to(a.source.parent):
                raise ValueError('UNSAFE_CANDIDATE_OUTPUT')
            space = os.statvfs(a.output.parent)
            if space.f_bavail*space.f_frsize < POLICY['reserve_bytes']+POLICY['output_limit_bytes']:
                raise ValueError('INSUFFICIENT_STORAGE_RESERVE')
            a.output.mkdir()
            file = (a.output/'places.ndjson').open('xb')
            report['scope'] = 'Inactive original named-settlement point derivative; no roads, address geocoder, complete POIs or admission'
            report['review_sha256'] = sha(a.review)
        stage = 'selected_source_scan' if file else 'read_only_source_scan'
        inventory = Inventory(a.source_sha256, file)
        try:
            inventory.apply_file(str(a.source), locations=False, filters=[osmium.filter.EntityFilter(osmium.osm.NODE), osmium.filter.KeyFilter('place')])
        finally:
            if file:
                file.flush()
                os.fsync(file.fileno())
                file.close()
        if regular(a.source) != before or sha(a.source) != a.source_sha256:
            raise ValueError('SOURCE_IDENTITY_CHANGED')
        report.update(status='passed', source_sha256=a.source_sha256, records=inventory.count,
                      selected_bytes=inventory.bytes, selected_sha256=inventory.digest.hexdigest(),
                      groups=dict(inventory.groups), original_city_examples=inventory.examples,
                      parser_version=importlib.metadata.version('osmium'))
        if a.output:
            prior = json.loads(a.inventory.read_text())
            if prior.get('status') != 'passed' or prior.get('source_sha256') != a.source_sha256 or any(prior.get(k) != report[k] for k in ('records', 'selected_bytes', 'selected_sha256', 'groups')) or sha(a.output/'places.ndjson') != report['selected_sha256']:
                raise ValueError('INVENTORY_OR_OUTPUT_CHANGED')
            manifest = {'version': 1, 'scope': 'local_named_settlement_points_only',
                        'source_sha256': a.source_sha256, 'places_sha256': report['selected_sha256'],
                        'records': report['records'], 'bytes': report['selected_bytes'],
                        'production_admitted': False, 'review_sha256': report['review_sha256']}
            (a.output/'manifest.json').write_bytes(encoded(manifest))
            report['manifest_sha256'] = sha(a.output/'manifest.json')
            report['output'] = str(a.output)
    except BaseException as error:
        report.update(status='failed', stage=stage, cause=str(error) if isinstance(error, ValueError) else type(error).__name__)
    report.update(elapsed_seconds=time.monotonic()-at,
                  max_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                  finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                  inputs_sha256={str(Path(__file__).relative_to(ROOT)): sha(Path(__file__))})
    (out/'report.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k: v for k, v in report.items() if k != 'original_city_examples'}))
    return report['status'] != 'passed'

if __name__ == '__main__':
    raise SystemExit(main())

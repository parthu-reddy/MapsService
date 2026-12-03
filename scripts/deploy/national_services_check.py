#!/usr/bin/env python3
"""Phase 12 validation: all-India PIN lookup, place search and road routing on the staging VM.

    python3 scripts/deploy/national_services_check.py [--origin https://maps.labouffe.in] [--no-remote]

Every check is a named boolean in a receipt under evidence/deploy/oracle-staging/national/<stamp>-check.json; the process
exits 0 only when all pass (2 when any fails, 1 on an error before checks could run). The HTTP checks go through the public
hostname, so Cloudflare, Caddy, the ApiGateway policy and the release service are all on the path (CP-077). Expected
answers are derived here from the retained local files named in config/deploy/national-services.json, with code that
shares nothing with the server: shared edges and interior points are computed from the original GeoJSON, places are read
from the places file, route lengths come from the 29 October receipts. The remote checks (artifacts, memory, restarts)
read the VM over SSH and print no values.
"""
import argparse
import collections
import datetime
import hashlib
import json
import math
import random
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
CONFIG = ROOT/'config/deploy/national-services.json'
STAGING = ROOT/'config/deploy/oracle-staging.json'
RECEIPTS = ROOT/'evidence/deploy/oracle-staging/national'
SHIPMENT = ROOT/'.tools/deploy/oracle-staging/national-services/shipment.json'
SEED = 20261203
PIN_SAMPLE, PLACE_SAMPLE = 36, 30
ROUTE_TOLERANCE = 0.005
# Three of the 29 October source samples (auto profile, the browser's car), besides the interstate route.
ROUTE_SAMPLES = ('chennai_auto', 'kolkata_auto', 'mumbai_auto')
LIMITS = dict(release_memory_mib=1024, valhalla_memory_mib=1536, host_available_mib=4096)
CHECKS = ('bootstrap', 'pin_lookup', 'pin_neighbours', 'pin_at_point', 'place_search', 'route_interstate', 'browser_accepts_route',
          'release_headers', 'capabilities', 'attribution', 'limits', 'artifacts', 'memory', 'restarts')


def stamp():
    return datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')


# ------------------------------------------------------------------ independent expectations from the local files
def load_postal(config):
    """code -> (circle, polygons) from the original GeoJSON, after checking both pinned hashes."""
    source = ROOT/config['postal']['source_file']
    raw = source.read_bytes()
    if hashlib.sha256(raw).hexdigest() != config['postal']['source_sha256']:
        raise SystemExit('postal source hash differs from config/deploy/national-services.json')
    index_raw = (ROOT/config['postal']['index_file']).read_bytes()
    if hashlib.sha256(index_raw).hexdigest() != config['postal']['index_sha256']:
        raise SystemExit('postal index hash differs from config/deploy/national-services.json')
    features = {}
    for feature in json.loads(raw)['features']:
        geometry = feature['geometry']
        polygons = [geometry['coordinates']] if geometry['type'] == 'Polygon' else geometry['coordinates']
        features[feature['properties']['Pincode']] = ((feature['properties'].get('Circle') or '').strip(), polygons)
    rows = {row['postal_code']: row for row in json.loads(index_raw)['rows']}
    return features, rows


def contacts(features):
    """Shared-edge neighbours and vertex-only contacts, by exact coordinates (the source's polygons share edges exactly)."""
    edges, vertices = collections.defaultdict(set), collections.defaultdict(set)
    for code, (_, polygons) in features.items():
        for polygon in polygons:
            for ring in polygon:
                for a, b in zip(ring, ring[1:]):
                    a, b = tuple(a), tuple(b)
                    if a != b:
                        edges[(a, b) if a < b else (b, a)].add(code)
                    vertices[a].add(code)
    edge, corner = collections.defaultdict(set), collections.defaultdict(set)
    for owners in edges.values():
        for code in owners:
            edge[code] |= owners - {code}
    for owners in vertices.values():
        for code in owners:
            corner[code] |= owners - {code}
    return edge, {code: corner[code] - edge[code] for code in corner}


def pin_sample(features):
    """One PIN per postal circle (the source has no state field), then fill to PIN_SAMPLE - 1 by seed, plus 560016."""
    rng = random.Random(SEED)
    circles = collections.defaultdict(list)
    for code, (circle, _) in features.items():
        circles[circle].append(code)
    chosen = {rng.choice(sorted(codes)) for _, codes in sorted(circles.items())}
    chosen.add('560016')
    rest = sorted(set(features) - chosen)
    while len(chosen) < PIN_SAMPLE:
        chosen.add(rest.pop(rng.randrange(len(rest))))
    return sorted(chosen)


def inside_ring(x, y, ring):
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            inside = not inside
    return inside


def interior_point(polygons):
    """A point strictly inside the largest polygon: the midpoint of the widest interior span on a horizontal line
    through the middle of its outer ring, outside every hole. Lines on vertices are nudged."""
    def area(ring):
        return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:]))) / 2
    polygon = max(polygons, key=lambda p: area(p[0]))
    ys = sorted(y for _, y in polygon[0])
    for fraction in (0.5, 0.37, 0.63, 0.25, 0.75, 0.43, 0.57):
        y = ys[0] + (ys[-1] - ys[0]) * fraction + 1.234567e-7
        crossings = sorted(x1 + (y - y1) * (x2 - x1) / (y2 - y1)
                           for ring in polygon for (x1, y1), (x2, y2) in zip(ring, ring[1:]) if (y1 > y) != (y2 > y))
        spans = sorted(((b - a, (a + b) / 2) for a, b in zip(crossings[::2], crossings[1::2])), reverse=True)
        for width, x in spans:
            if width > 0 and inside_ring(x, y, polygon[0]) and not any(inside_ring(x, y, hole) for hole in polygon[1:]):
                return x, y
    raise ValueError('no interior point')


def positions(geometry):
    count, box = 0, [180.0, 90.0, -180.0, -90.0]

    def walk(value):
        nonlocal count
        if isinstance(value[0], (int, float)):
            count += 1
            box[0], box[1] = min(box[0], value[0]), min(box[1], value[1])
            box[2], box[3] = max(box[2], value[0]), max(box[3], value[1])
        else:
            for item in value:
                walk(item)
    walk(geometry['coordinates'])
    return count, box


def place_sample(config):
    """PLACE_SAMPLE settlements by seed among names that at most 50 records share, so a 50-result search must hold them."""
    directory = ROOT/config['places']['directory']
    raw = (directory/'places.ndjson').read_bytes()
    if hashlib.sha256(raw).hexdigest() != config['places']['places_sha256']:
        raise SystemExit('places file hash differs from config/deploy/national-services.json')
    rows = [json.loads(line) for line in raw.splitlines()]
    key = lambda name: ' '.join(''.join(c if c.isalnum() else ' ' for c in name.lower()).split())  # noqa: E731
    counts = collections.Counter(key(r['name']) for r in rows)
    eligible = [r for r in rows if key(r['name']) and counts[key(r['name'])] <= 50 and len(r['name']) <= 128]
    return random.Random(SEED).sample(eligible, PLACE_SAMPLE)


def metres(a, b):
    a, b = [v * math.pi / 180 for v in a], [v * math.pi / 180 for v in b]
    v = math.sin((b[1] - a[1]) / 2) ** 2 + math.cos(a[1]) * math.cos(b[1]) * math.sin((b[0] - a[0]) / 2) ** 2
    return 12742008.8 * math.asin(math.sqrt(min(1, v)))


# ------------------------------------------------------------------ the public chain
class Client:
    def __init__(self, origin):
        self.origin, self.context, self.release, self.headers_ok, self.calls = origin, ssl.create_default_context(), None, True, 0

    def request(self, url, body=None, service=True):
        url = url if url.startswith('http') else self.origin + url
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(url, data=data, method='POST' if data else 'GET', headers={
            'Accept': 'application/json', 'User-Agent': 'maps-national-services-check/1',
            **({'Content-Type': 'application/json'} if data else {})})
        try:
            response = urllib.request.urlopen(request, timeout=30, context=self.context)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            raw, status, headers = response.read(4 << 20), response.status, response.headers
        self.calls += 1
        if service and self.release is not None and headers.get('X-Maps-Release') != self.release:
            self.headers_ok = False
        try:
            return status, json.loads(raw) if raw else None
        except ValueError:
            return status, None


def public_checks(origin, config, results, details):
    client = Client(origin)
    status, boot = client.request('/api/v1/release/bootstrap', service=False)
    base = origin + '/api/v1/release/'
    results['bootstrap'] = status == 200 and isinstance(boot, dict) and boot.get('version') == 1 and boot.get('base') == '/api/v1/release/'
    details['bootstrap'] = dict(status=status)
    status, caps = client.request('/api/v1/capabilities', service=False)
    features = (caps or {}).get('features') or {}
    results['capabilities'] = status == 200 and all(features.get(n, {}).get('available') is True and features[n].get('reason') == 'RELEASE_ACTIVE'
                                                    for n in ('postal', 'routing', 'search')) \
        and features.get('editing', {}).get('available') is False and features.get('terrain', {}).get('available') is False
    details['capabilities'] = {n: features.get(n) for n in ('postal', 'routing', 'search', 'editing', 'terrain')}
    if not results['bootstrap']:
        return
    status, pin = client.request(base + 'v1/context', service=False)
    if status != 200:
        details['context'] = dict(status=status)
        return
    client.release = pin['release']
    services = {name: urllib.parse.urljoin(base, url) for name, url in pin['services'].items()}
    details['release'] = pin['release']

    status, notices = client.request(base + 'attribution.json', service=False)
    text = json.dumps(notices or {})
    results['attribution'] = status == 200 and 'OpenStreetMap' in text and 'ODbL' in text and 'CC0' in text \
        and config['postal']['source_sha256'] in text and config['osm_source_sha256'] in text

    # ---- postal
    features_by_code, rows = load_postal(config)
    edge, corner = contacts(features_by_code)
    sample = pin_sample(features_by_code)
    lookups, neighbours, points, failures = 0, 0, 0, []
    for code in sample:
        status, record = client.request(services['postal'] + code)
        if status != 200 or record.get('postal_code') != code or record.get('geometry_available') is not True:
            failures.append(f'lookup:{code}:{status}')
            continue
        release_id = record['release']['release_id']
        status, feature = client.request(services['postal'] + f'{code}/geometry?release_id={release_id}')
        row = rows[code]
        if status == 200 and feature.get('id') == f'IN:{code}':
            count, box = positions(feature['geometry'])
            if count == row['vertices'] and all(abs(a - b) < 1e-9 for a, b in zip(box, row['bounds'])):
                lookups += 1
            else:
                failures.append(f'geometry:{code}')
        else:
            failures.append(f'geometry:{code}:{status}')
        found = {'EDGE_NEIGHBOUR': set(), 'POINT_CONTACT': set()}
        cursor, pages = None, 0
        while pages < 16:
            query = dict(release_id=release_id, include_geometry='true', format='geojson', include_corners='true', limit='16')
            if cursor:
                query['cursor'] = cursor
            status, page = client.request(services['postal'] + f'{code}/neighbors?' + urllib.parse.urlencode(query))
            if status != 200:
                failures.append(f'neighbours:{code}:{status}')
                break
            for item in page['features']:
                found.setdefault(item['properties']['relation'], set()).add(item['properties']['postal_code'])
            cursor, pages = page.get('next_cursor'), pages + 1
            if not cursor:
                break
        if found['EDGE_NEIGHBOUR'] == edge.get(code, set()) and found['POINT_CONTACT'] == corner.get(code, set()):
            neighbours += 1
        else:
            failures.append(f'neighbour_set:{code}')
        x, y = interior_point(features_by_code[code][1])
        status, point = client.request(services['postal'] + 'at-point?' + urllib.parse.urlencode(dict(lon=repr(x), lat=repr(y))))
        if status == 200 and code in [m['postal_code'] for m in point.get('matches', [])]:
            points += 1
        else:
            failures.append(f'at_point:{code}:{status}')
    results['pin_lookup'] = lookups == len(sample)
    results['pin_neighbours'] = neighbours == len(sample)
    results['pin_at_point'] = points == len(sample)
    details['postal'] = dict(sample=sample, lookups=lookups, neighbours=neighbours, at_point=points, failures=failures[:40])

    # ---- places
    found, misses = 0, []
    for place in place_sample(config):
        status, page = client.request(services['search'] + 'search?' + urllib.parse.urlencode(dict(q=place['name'], limit='50', lang='en')))
        hit = next((f for f in (page or {}).get('features', []) if f.get('id') == f"osm:node:{place['osm_id']}"), None) if status == 200 else None
        if hit and metres(hit['geometry']['coordinates'], (place['lon'], place['lat'])) <= 1:
            found += 1
        else:
            misses.append(f"{place['osm_id']}:{status}")
    results['place_search'] = found == PLACE_SAMPLE
    details['places'] = dict(found=found, misses=misses)

    # ---- routing
    status, graph = client.request(services['graph'] + 'capabilities')
    corpus = {case['id']: case for case in json.loads((ROOT/config['routing']['corpus_file']).read_text())['cases']}
    recorded = {s['id']: s['distance_m'] for s in json.loads((ROOT/config['routing']['interstate']['receipt']).read_text())['samples']}

    def route(locations, extra=None):
        body = dict(locations=locations, profile='car', graph_release=graph['graph_release'], coverage_snapshot=graph['coverage_snapshot'],
                    profile_gate=graph['profile_gate'], exclude_ferries=True, alternatives=False, routing_scope='country_development', **(extra or {}))
        return client.request(services['graph'] + 'directions', body)
    routes = {}
    if status == 200:
        delhi = corpus['delhi_auto']['locations'][0]
        code, whole = route([delhi, config['routing']['interstate']['to']])
        want = config['routing']['interstate']['distance_m']
        routes['interstate'] = dict(status=code, distance_m=(whole or {}).get('routes', [{}])[0].get('distance_m') if code == 200 else None, recorded=want)
        ok = code == 200 and abs(whole['routes'][0]['distance_m'] - want) <= want * ROUTE_TOLERANCE
        for name in ROUTE_SAMPLES:
            code, answer = route(corpus[name]['locations'])
            got = answer['routes'][0]['distance_m'] if code == 200 else None
            routes[name] = dict(status=code, distance_m=got, recorded=recorded[name])
            # The receipt rounds these short samples to whole metres, so compare at that resolution too.
            ok = ok and got is not None and abs(round(got) - recorded[name]) <= max(recorded[name] * ROUTE_TOLERANCE, 0.5)
        results['route_interstate'] = ok
        # The browser re-validates every route (directions.ts checkDirections). Run that exact checker on the live
        # interstate answer, so a field the browser refuses fails here and not in a user's tab.
        accepted = None
        if routes['interstate']['status'] == 200:
            sent = dict(locations=[delhi, config['routing']['interstate']['to']], profile='car', graph_release=graph['graph_release'],
                        coverage_snapshot=graph['coverage_snapshot'], profile_gate=graph['profile_gate'], exclude_ferries=True,
                        alternatives=False, routing_scope='country_development')
            done = subprocess.run(['node', str(ROOT/'scripts/deploy/web_directions_check.mjs')], input=json.dumps(dict(request=sent, response=whole)),
                                  capture_output=True, text=True, timeout=60)
            accepted = done.returncode == 0 and done.stdout.strip() == 'accepted'
        results['browser_accepts_route'] = bool(accepted)
        routes['browser_accepts_route'] = accepted
        # Limits: 17 stops exceed the documented 16 (400 MALFORMED_REQUEST). Kanyakumari→Arunachal (3,946 km, 50,133
        # native vertices measured 3 Dec 2026) exceeds the 32,000-vertex country budget: it must answer within the
        # budget or be refused as 422 TOO_COMPLEX, never a 5xx (the first deploy answered 503 GRAPH_UNAVAILABLE).
        code, refused = route([corpus['delhi_auto']['locations'][0]] * 17)
        far_code, far = route([{'lon': 77.5385, 'lat': 8.0883}, {'lon': 94.9120, 'lat': 27.4728}])
        far_ok = far_code == 200 and sum(len(leg['coordinates']) for leg in far['routes'][0]['legs']) <= 32000 \
            or far_code == 422 and (far or {}).get('error', {}).get('code') == 'TOO_COMPLEX'
        # A stop with no road within the 50 m cutoff (inside Mysuru Palace grounds, the settlement point search returns for
        # "Mysuru") is the caller's input: 422 NO_NEARBY_ROAD. Until 3 Dec 2026 it answered 503 GRAPH_UNAVAILABLE.
        off_code, off = route([{'lon': 76.6554, 'lat': 12.3052}, config['routing']['interstate']['to']])
        off_ok = off_code == 422 and (off or {}).get('error', {}).get('code') == 'NO_NEARBY_ROAD'
        results['limits'] = code == 400 and (refused or {}).get('error', {}).get('code') == 'MALFORMED_REQUEST' and far_ok and off_ok
        routes['limits'] = dict(stops17=code, far=far_code, far_code=(far or {}).get('error', {}).get('code'), off_road=off_code,
                                off_road_code=(off or {}).get('error', {}).get('code'))
    details['routes'] = routes
    results['release_headers'] = client.headers_ok and client.calls > 0
    details['calls'] = client.calls


# ------------------------------------------------------------------ the VM
REMOTE = r"""set -u
out() { echo "$1"; }
if [ -f __MANIFEST__ ]; then
  bad=$(cd / && sha256sum --quiet -c __MANIFEST__ 2>/dev/null | wc -l); out "artifacts_bad=$bad"
else out "artifacts_bad=missing_manifest"; fi
for s in release valhalla; do
  id=$(docker ps -q --no-trunc --filter label=com.docker.compose.project=maps-staging --filter label=com.docker.compose.service=$s | head -1)
  if [ -z "$id" ]; then out "$s=absent"; continue; fi
  peak=$(cat /sys/fs/cgroup/system.slice/docker-$id.scope/memory.peak 2>/dev/null || echo none)
  restarts=$(docker inspect -f '{{.RestartCount}}' "$id")
  out "$s=peak:$peak restarts:$restarts"
done
out "available_mib=$(free -m | awk '/^Mem:/{print $7}')"
"""


def remote_checks(results, details, manifest_text):
    import remote
    target = remote.load_target()
    path = '/opt/maps/runtime/national-services.sha256'
    if manifest_text is not None:
        import national_services
        national_services.send(target, path, manifest_text.encode())
    lines = dict(line.split('=', 1) for line in remote.run(target, REMOTE.replace('__MANIFEST__', path), 'national_check', 'probe',
                                                            timeout=900, root=True).split('\n') if '=' in line)
    results['artifacts'] = manifest_text is not None and lines.get('artifacts_bad') == '0'
    memory, restarts = True, True
    for service in ('release', 'valhalla'):
        value = lines.get(service, 'absent')
        if value == 'absent':
            memory = restarts = False
            continue
        peak, count = (part.split(':', 1)[1] for part in value.split())
        memory = memory and peak.isdigit() and int(peak) <= LIMITS[f'{service}_memory_mib'] << 20
        restarts = restarts and count == '0'
        details[service] = dict(peak_mib=round(int(peak) / 1048576, 1) if peak.isdigit() else None, restarts=count)
    available = lines.get('available_mib', '0')
    details['host_available_mib'] = int(available) if available.isdigit() else None
    results['memory'] = memory and available.isdigit() and int(available) >= LIMITS['host_available_mib']
    results['restarts'] = restarts
    details['artifacts'] = lines.get('artifacts_bad')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--origin', default='https://' + json.loads(STAGING.read_text())['public_hostname'])
    parser.add_argument('--no-remote', action='store_true', help='skip the SSH checks (they then count as failed)')
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text())
    results, details, started = dict.fromkeys(CHECKS, False), {}, time.monotonic()
    try:
        public_checks(args.origin.rstrip('/'), config, results, details)
    except Exception as error:  # every failure stays a named False; the kind is recorded, never a value
        details['public_error'] = type(error).__name__
    if not args.no_remote:
        try:
            manifest = None
            if SHIPMENT.is_file():
                shipment = json.loads(SHIPMENT.read_text())
                manifest = ''.join(f'{digest}  {path.lstrip("/")}\n' for path, digest in sorted(shipment['files'].items()))
            remote_checks(results, details, manifest)
        except Exception as error:
            details['remote_error'] = getattr(error, 'kind', type(error).__name__)
    receipt = dict(run=stamp(), origin=args.origin, passed=all(results.values()), checks=results, details=details,
                   elapsed_seconds=round(time.monotonic() - started, 1))
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    path = RECEIPTS/f"{receipt['run']}-check.json"
    path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
    for name in CHECKS:
        print(f"{'ok  ' if results[name] else 'FAIL'} {name}")
    print(path.relative_to(ROOT))
    return 0 if receipt['passed'] else 2


if __name__ == '__main__':
    sys.exit(main())

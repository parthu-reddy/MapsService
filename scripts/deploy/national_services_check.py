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
import origin_probe  # noqa: E402
CONFIG = ROOT/'config/deploy/national-services.json'
STAGING = ROOT/'config/deploy/oracle-staging.json'
RECEIPTS = ROOT/'evidence/deploy/oracle-staging/national'
SHIPMENT = ROOT/'.tools/deploy/oracle-staging/national-services/shipment.json'
SEED = 20261203
PIN_SAMPLE, PLACE_SAMPLE = 36, 30
ROUTE_TOLERANCE = 0.005
# Three of the 29 October source samples (auto profile, the browser's car), besides the interstate route.
ROUTE_SAMPLES = ('chennai_auto', 'kolkata_auto', 'mumbai_auto')
# Points that search gives for large places whose middle has no open road within 50 m, and one with none within 2 km.
# A name typed wrongly and where the place it means lies; and a box that holds it among the homes there.
MISTYPED = dict(query='keerthi rendezvous', near=(77.6, 13.0), place=(77.6703, 12.9905), reach_m=300)
HOMES = dict(bbox=(77.66, 12.98, 77.68, 13.00), label='Keerthi Redezvour')
# Wider than the 0.25 degrees the service lists.
WIDE_BOX = (77.4, 12.9, 77.8, 13.1)
LARGE_PLACES = {'chinnaswamy_stadium': (77.599569, 12.9788285), 'golconda_fort': (78.4009086, 17.3835672),
                'hyderabad_airport': (78.4318122, 17.2316904), 'mysuru': (76.6553609, 12.3051828)}
OFF_ROAD = {'lon': 93.2892572, 'lat': 26.6443959}
COMPOSE = ROOT/'deploy/compose.production.json'
HOST_AVAILABLE_MIB = 4096
# Route latency on the VM through Caddy on loopback (routing-speed Phase 3): the browser's car profile on the four city
# corpus cases and a 1.7 km Bengaluru pair. The time limits are the frozen P13-T011 route budget
# (evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/policy.json): p95 300 ms, p99 800 ms. Its 5 routes/s
# are more than the gateway gives one client, so the whole run, warm-up included, keeps to the gateway's steady rate:
# this measures how fast a route is answered, not how many the site can answer at once.
LATENCY_CASES = ('chennai_auto', 'delhi_auto', 'kolkata_auto', 'mumbai_auto')
LATENCY_SHORT = [{'lon': 77.592, 'lat': 12.97}, {'lon': 77.608, 'lat': 12.97}]
# ApiGateway MapsGatewayProperties: publicClientDirectionsPerMinute, and a quarter of it saved up (DIRECTIONS_BURST_SHARE).
GATEWAY_DIRECTIONS = dict(per_minute=120, burst=30)
LATENCY = dict(warmup=5, sequential=60, paced=60, rate=GATEWAY_DIRECTIONS['per_minute'] / 60, p95_ms=300, p99_ms=800)
SEARCH_CORPUS = ROOT/'config/deploy/national-search-corpus.json'
CHECKS = ('bootstrap', 'pin_lookup', 'pin_neighbours', 'pin_at_point', 'place_search', 'address_search', 'search_places', 'suggest_mistyped', 'home_places',
          'overture_places',
          'browser_accepts_search', 'route_interstate', 'browser_accepts_route', 'route_large_places', 'release_headers', 'capabilities', 'attribution',
          'limits', 'route_latency', 'artifacts', 'memory', 'restarts')


def memory_limits_mib():
    """Each checked service's peak must stay inside its own compose memory limit; read here so the two never drift."""
    services = json.loads(COMPOSE.read_text())['services']
    limits = {}
    for name in ('release', 'valhalla', 'nominatim'):
        value = services[name]['mem_limit']
        if not value.endswith('m') or not value[:-1].isdigit():
            raise SystemExit(f'compose {name} mem_limit is not whole MiB')
        limits[name] = int(value[:-1])
    return limits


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


def pin_sample(features, count=PIN_SAMPLE, seed=SEED):
    """One PIN per postal circle (the source has no state field), then fill to count - 1 by seed, plus 560016.
    p14_oracle.py draws its larger load sample with its own count and seed."""
    rng = random.Random(seed)
    circles = collections.defaultdict(list)
    for code, (circle, _) in features.items():
        circles[circle].append(code)
    chosen = {rng.choice(sorted(codes)) for _, codes in sorted(circles.items())}
    chosen.add('560016')
    rest = sorted(set(features) - chosen)
    while len(chosen) < count:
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
    """PLACE_SAMPLE settlements by seed among names no other settlement shares. Nominatim matches every object whose
    name holds the words (streets, shops, other places), so a shared name such as "Pardi" (village and hamlet records)
    can fill its 50-result cap with others; a bare unique settlement name must still find that settlement."""
    directory = ROOT/config['places']['directory']
    raw = (directory/'places.ndjson').read_bytes()
    if hashlib.sha256(raw).hexdigest() != config['places']['places_sha256']:
        raise SystemExit('places file hash differs from config/deploy/national-services.json')
    rows = [json.loads(line) for line in raw.splitlines()]
    key = lambda name: ' '.join(''.join(c if c.isalnum() else ' ' for c in name.lower()).split())  # noqa: E731
    counts = collections.Counter(key(r['name']) for r in rows)
    eligible = [r for r in rows if key(r['name']) and counts[key(r['name'])] == 1 and len(r['name']) <= 128]
    return random.Random(SEED).sample(eligible, PLACE_SAMPLE)


def large_places(route, distance):
    """A route to and from each large place starts and ends away from its middle, but within the 2 km reach."""
    ok, seen = True, {}
    for name, (lon, lat) in LARGE_PLACES.items():
        for back in (False, True):
            stops = [{'lon': lon, 'lat': lat}, {'lon': lon - 0.04, 'lat': lat + 0.02}]
            code, answer = route(stops[::-1] if back else stops)
            away = None
            if code == 200:
                line = [point for leg in answer['routes'][0]['legs'] for point in leg['coordinates']]
                away = distance((lon, lat), tuple(line[-1 if back else 0]))
            ok = ok and away is not None and 50 < away <= 2000
            seen[name + ('_to' if back else '_from')] = dict(status=code, away_m=None if away is None else round(away))
    return ok, seen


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


def public_checks(origin, config, results, details, carry=None):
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
    # Search covers addresses and POIs only when the set says so (the startup document, read by the browser).
    details['search_kind'] = (boot.get('search_options') or {}).get('search_kind')
    results['capabilities'] = results['capabilities'] and details['search_kind'] == 'osm_addresses_places_and_pois'
    status, pin = client.request(base + 'v1/context', service=False)
    if status != 200:
        details['context'] = dict(status=status)
        return
    client.release = pin['release']
    services = {name: urllib.parse.urljoin(base, url) for name, url in pin['services'].items()}
    details['release'] = pin['release']

    text = json.dumps(boot.get('attribution') or {})
    results['attribution'] = 'OpenStreetMap' in text and 'ODbL' in text and 'CC0' in text \
        and config['postal']['source_sha256'] in text and config['osm_source_sha256'] in text \
        and config['suggest']['overture_sha256'] in text and 'Overture Maps Foundation' in text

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
    search_checks(client, services['search'], config, results, details)
    overture_checks(client, services['search'], config, results, details)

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
        if carry is not None:
            carry['latency_bodies'] = latency_bodies(corpus, graph)
            carry['latency_path'] = urllib.parse.urlsplit(services['graph'] + 'directions').path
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
        # Kaziranga National Park's point in search has no road within the 2 km reach. That is the caller's input: 422
        # NO_NEARBY_ROAD. Until 3 Dec 2026 it answered 503 GRAPH_UNAVAILABLE.
        off_code, off = route([OFF_ROAD, config['routing']['interstate']['to']])
        off_ok = off_code == 422 and (off or {}).get('error', {}).get('code') == 'NO_NEARBY_ROAD'
        # The middle of a large place has no open road within 50 m: the route starts and ends at the nearest one.
        results['route_large_places'], routes['large_places'] = large_places(route, metres)
        results['limits'] = code == 400 and (refused or {}).get('error', {}).get('code') == 'MALFORMED_REQUEST' and far_ok and off_ok
        routes['limits'] = dict(stops17=code, far=far_code, far_code=(far or {}).get('error', {}).get('code'), off_road=off_code,
                                off_road_code=(off or {}).get('error', {}).get('code'))
    details['routes'] = routes
    results['release_headers'] = client.headers_ok and client.calls > 0
    details['calls'] = client.calls


def search_checks(client, search, config, results, details):
    """Addresses from the national Nominatim build, and the places in view. The expected addresses come from
    config/deploy/national-search-corpus.json, sampled by seed from the engine's own database rows (national_search.py
    corpus), never from the release service."""
    corpus = json.loads(SEARCH_CORPUS.read_text())
    pages, details_for_browser, found, misses = [], [], 0, []
    for case in corpus['addresses']:
        status, page = client.request(search + 'search?' + urllib.parse.urlencode(dict(q=case['query'], limit='10', lang='en')))
        hit = next((f for f in (page or {}).get('features', []) if f.get('id') == case['id']), None) if status == 200 else None
        if hit and hit.get('geometry') and metres(hit['geometry']['coordinates'], (case['lon'], case['lat'])) <= 1:
            found += 1
            if len(details_for_browser) < 3:
                status, detail = client.request(search + 'features/' + hit['id'] + '?lang=en')
                details_for_browser.append(dict(page=page, feature=hit, detail=detail))
        else:
            misses.append(f"{case['id']}:{status}")
        if status == 200:
            pages.append(page)
    results['address_search'] = found == len(corpus['addresses'])
    details['addresses'] = dict(cases=len(corpus['addresses']), found=found, misses=misses)
    listed = places_checks(client, search, corpus['places'], pages[0]['release'] if pages else None, config['osm_source_sha256'], results, details)
    mistyped_check(client, search, results, details)
    homes_check(client, search, results, details)
    # The browser re-checks every page and the chosen feature's detail (discovery.ts); run that code on the live answers.
    accepted = None
    if pages and details_for_browser:
        done = subprocess.run(['node', str(ROOT/'scripts/deploy/web_search_check.mjs')], input=json.dumps(dict(pages=pages, places=listed, details=details_for_browser)),
                              capture_output=True, text=True, timeout=120)
        lines = done.stdout.split()
        accepted = done.returncode == 0 and len(done.stdout.splitlines()) == len(pages) + len(listed) + len(details_for_browser) and set(lines) == {'accepted'}
        details['browser_search'] = dict(pages=len(pages), places=len(listed), details=len(details_for_browser), refused=[l for l in done.stdout.splitlines() if l != 'accepted'][:10])
    results['browser_accepts_search'] = bool(accepted)


def in_view(client, search, bbox, group):
    """One places-in-view page of a group, its status, and whether every place is of the group and inside the box."""
    query = dict(bbox=','.join(map(str, bbox)), groups=group, limit='200', lang='en')
    status, page = client.request(search + 'places?' + urllib.parse.urlencode(query))
    page = page if status == 200 and isinstance(page, dict) else {}
    places, (west, south, east, north) = page.get('places') or [], bbox
    held = bool(places) and isinstance(page.get('total'), int) and page['total'] >= len(places) \
        and all(p.get('group') == group and west <= p['point'][0] <= east and south <= p['point'][1] <= north for p in places)
    return status, page, held


def places_checks(client, search, cases, release, source_sha256, results, details):
    """Every corpus case lists places of its group inside its box, in the release the addresses came from, built from
    the pinned OpenStreetMap extract; a box wider than the service lists is refused. Returns the pages."""
    ok, pages, seen = bool(release) and release.get('source_sha256') == source_sha256, [], []
    for case in cases:
        status, page, held = in_view(client, search, case['bbox'], case['group'])
        held = held and page.get('release') == release
        ok = ok and held
        seen.append(dict(group=case['group'], status=status, returned=len(page.get('places') or []), total=page.get('total'), ok=held))
        if status == 200:
            pages.append(page)
    status, far = client.request(search + 'places?' + urllib.parse.urlencode(dict(bbox=','.join(map(str, WIDE_BOX)), groups='food')))
    results['search_places'] = bool(ok) and status == 422 and (far or {}).get('error', {}).get('code') == 'ZOOM_IN'
    details['places_in_view'] = dict(cases=seen, over_wide=status)
    return pages


def mistyped_check(client, search, results, details):
    """A name typed wrongly is still suggested first, as the place it means."""
    query = dict(q=MISTYPED['query'], lon=str(MISTYPED['near'][0]), lat=str(MISTYPED['near'][1]), lang='en')
    status, page = client.request(search + 'suggest?' + urllib.parse.urlencode(query))
    first = next(iter((page or {}).get('suggestions') or []), {}) if status == 200 else {}
    away = metres(first['point'], MISTYPED['place']) if first.get('kind') == 'place' else None
    results['suggest_mistyped'] = away is not None and away <= MISTYPED['reach_m']
    details['suggest_mistyped'] = dict(status=status, away_m=None if away is None else round(away))


def homes_check(client, search, results, details):
    status, page, held = in_view(client, search, HOMES['bbox'], 'homes')
    labels = [p.get('label') for p in page.get('places') or []]
    results['home_places'] = held and HOMES['label'] in labels
    details['home_places'] = dict(status=status, returned=len(labels), total=page.get('total'), named=HOMES['label'] in labels)


def overture_checks(client, search, config, results, details):
    """The pinned Overture places are found while typing and by Enter, and open by their own id as the same place."""
    missed = []
    for case in config['suggest']['cases']:
        near = dict(q=case['query'], lon=f"{case['point'][0]:.1f}", lat=f"{case['point'][1]:.1f}", lang='en')
        _, typed = client.request(search + 'suggest?' + urllib.parse.urlencode(dict(near, limit='10')))
        _, listed = client.request(search + 'search?' + urllib.parse.urlencode(dict(near, limit='10')))
        _, opened = client.request(search + 'features/' + case['id'] + '?lang=en')
        card = next(iter((opened or {}).get('features', [])), {})
        if case['id'] not in [s['id'] for s in (typed or {}).get('suggestions', [])] or case['id'] not in [f['id'] for f in (listed or {}).get('features', [])] \
                or card.get('id') != case['id'] or metres(card['geometry']['coordinates'], case['point']) > 1:
            missed.append(case['id'])
    results['overture_places'] = not missed
    details['overture'] = dict(cases=len(config['suggest']['cases']), missed=missed)


# ------------------------------------------------------------------ the VM
REMOTE = r"""set -u
out() { echo "$1"; }
if [ -f __MANIFEST__ ]; then
  bad=$(cd / && sha256sum --quiet -c __MANIFEST__ 2>/dev/null | wc -l); out "artifacts_bad=$bad"
else out "artifacts_bad=missing_manifest"; fi
for s in release valhalla nominatim; do
  id=$(docker ps -q --no-trunc --filter label=com.docker.compose.project=maps-staging --filter label=com.docker.compose.service=$s | head -1)
  if [ -z "$id" ]; then out "$s=absent"; continue; fi
  peak=$(cat /sys/fs/cgroup/system.slice/docker-$id.scope/memory.peak 2>/dev/null || echo none)
  restarts=$(docker inspect -f '{{.RestartCount}}' "$id")
  out "$s=peak:$peak restarts:$restarts"
done
out "available_mib=$(free -m | awk '/^Mem:/{print $7}')"
"""


def latency_bodies(corpus, graph):
    pins = dict(profile='car', graph_release=graph['graph_release'], coverage_snapshot=graph['coverage_snapshot'],
                profile_gate=graph['profile_gate'], exclude_ferries=True, alternatives=False, routing_scope='country_development')
    cases = [('bengaluru_short', LATENCY_SHORT)] + [(name, corpus[name]['locations']) for name in LATENCY_CASES]
    return [dict(name=name, body=dict(locations=locations, **pins)) for name, locations in cases]


def percentile(values, share):
    """Nearest-rank percentile."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)]


def evaluate_latency(samples, budget=LATENCY):
    """samples: [{phase, name, status, ms, route_id}] from the VM probe. Passes only when every answer is 200 with the
    same route identity as that case's first answer and each phase meets the p95/p99 budget with its full sample count."""
    first, summary, ok = {}, {}, True
    for sample in samples:
        if sample['status'] != 200 or not sample.get('route_id') or sample.get('error'):
            ok = False
        elif first.setdefault(sample['name'], sample['route_id']) != sample['route_id']:
            ok = False
    for phase in ('sequential', 'paced'):
        times = [s['ms'] for s in samples if s['phase'] == phase]
        if len(times) != budget[phase]:
            summary[phase] = dict(samples=len(times))
            ok = False
            continue
        p95, p99 = percentile(times, .95), percentile(times, .99)
        summary[phase] = dict(samples=len(times), p50_ms=round(percentile(times, .5), 1), p95_ms=round(p95, 1), p99_ms=round(p99, 1),
                              max_ms=round(max(times), 1))
        ok = ok and p95 <= budget['p95_ms'] and p99 <= budget['p99_ms']
    summary['statuses'] = dict(collections.Counter(str(s['status']) for s in samples))
    summary['errors'] = dict(collections.Counter(s['error'] for s in samples if s.get('error')))
    summary['changed_answers'] = sum(1 for s in samples if s.get('route_id') and first.get(s['name']) != s['route_id'])
    return ok, summary


# Runs on the VM against its own proxy (origin_probe.py), so the operator's network is not measured. Prints one
# `latency=<json>` line.
LATENCY_PROBE = origin_probe.CLIENT + r'''
import threading, time
path, budget = spec['path'], spec['budget']
def call(case, phase, out):
    body = json.dumps(case['body']).encode()
    started = time.perf_counter()
    status, route, error = 0, None, None
    try:
        connection = Loopback(host, timeout=30)
        connection.request('POST', path, body, {'Content-Type': 'application/json', 'Accept': 'application/json', 'Host': host,
                                                'User-Agent': 'maps-national-services-check/1'})
        response = connection.getresponse()
        raw, status = response.read(), response.status
        connection.close()
        if status == 200:
            route = json.loads(raw)['routes'][0]['id']
    except Exception as failure:  # the class name only; never the message, which can carry addresses
        error = type(failure).__name__
    out.append(dict(phase=phase, name=case['name'], status=status, ms=(time.perf_counter() - started) * 1000, route_id=route, error=error))
cases, samples = spec['cases'], []
sent, start = 0, time.perf_counter()
def wait_for_turn():  # one schedule for every phase: the gateway counts them all against the same client
    global sent
    time.sleep(max(0, start + sent / budget['rate'] - time.perf_counter()))
    sent += 1
for i in range(budget['warmup']):
    wait_for_turn()
    call(cases[i % len(cases)], 'warmup', [])
for i in range(budget['sequential']):  # each waits for the answer before it
    wait_for_turn()
    call(cases[i % len(cases)], 'sequential', samples)
threads = []
for i in range(budget['paced']):  # sent on time, answered or not
    wait_for_turn()
    thread = threading.Thread(target=call, args=(cases[i % len(cases)], 'paced', samples))
    thread.start()
    threads.append(thread)
for thread in threads:
    thread.join()
print('latency=' + json.dumps(samples))
'''


def latency_checks(results, details, bodies, path, host):
    import remote
    from stack import SERVER_RUNTIME
    script = origin_probe.script(LATENCY_PROBE, host, SERVER_RUNTIME + '/private/origin.crt', path=path, budget=LATENCY, cases=bodies)
    out = remote.run(remote.load_target(), script, 'national_check', 'route_latency', timeout=300, root=True)
    line = next(line for line in out.split('\n') if line.startswith('latency='))
    results['route_latency'], details['route_latency'] = evaluate_latency(json.loads(line.split('=', 1)[1]))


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
    memory, restarts, limits = True, True, memory_limits_mib()
    for service in ('release', 'valhalla', 'nominatim'):
        value = lines.get(service, 'absent')
        if value == 'absent':
            memory = restarts = False
            continue
        peak, count = (part.split(':', 1)[1] for part in value.split())
        memory = memory and peak.isdigit() and int(peak) <= limits[service] << 20
        restarts = restarts and count == '0'
        details[service] = dict(peak_mib=round(int(peak) / 1048576, 1) if peak.isdigit() else None, restarts=count)
    available = lines.get('available_mib', '0')
    details['host_available_mib'] = int(available) if available.isdigit() else None
    results['memory'] = memory and available.isdigit() and int(available) >= HOST_AVAILABLE_MIB
    results['restarts'] = restarts
    details['artifacts'] = lines.get('artifacts_bad')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--origin', default='https://' + json.loads(STAGING.read_text())['public_hostname'])
    parser.add_argument('--no-remote', action='store_true', help='skip the SSH checks (they then count as failed)')
    args = parser.parse_args()
    config = json.loads(CONFIG.read_text())
    results, details, started = dict.fromkeys(CHECKS, False), {}, time.monotonic()
    carry = {}
    try:
        public_checks(args.origin.rstrip('/'), config, results, details, carry)
    except Exception as error:  # every failure stays a named False; the kind is recorded, never a value
        details['public_error'] = type(error).__name__
    if not args.no_remote and carry.get('latency_bodies'):
        try:
            latency_checks(results, details, carry['latency_bodies'], carry['latency_path'], urllib.parse.urlsplit(args.origin).hostname)
        except Exception as error:
            details['latency_error'] = getattr(error, 'kind', type(error).__name__)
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

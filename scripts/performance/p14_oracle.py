#!/usr/bin/env python3
"""P14 load on Oracle staging from one generator in capped shards on the VM: P14-T005 (the adopted small_pilot mix,
30 minutes), P14-T004 (the source's 500-rps mixed smoke, 60 seconds), P14-T007 (the small_pilot mix for eight hours)
and P14-T006 (the small_pilot mix in rising steps to a saturation hold and back to baseline).

    python3 scripts/performance/p14_oracle.py --procedure P14-T005 --seconds N     # bounded; 1800 is the rated run
    python3 scripts/performance/p14_oracle.py --procedure P14-T004 --seconds N     # bounded; 60 is the smoke of record
    python3 scripts/performance/p14_oracle.py --procedure P14-T007 --seconds N     # bounded; 28800 is the soak of record
    python3 scripts/performance/p14_oracle.py --procedure P14-T006 --seconds N     # bounded (steps scaled); 1320 is the stress of record
    python3 scripts/performance/p14_oracle.py --procedure P14-T004 --summary RUN   # a run's calibration facts
    python3 scripts/performance/p14_oracle.py --record-answers                     # one live answer per endpoint → tests/performance/fixtures

P14-T004 (execution/maps-priority/p14-t004-oracle/, E1–E12): 425 tiles + 50 postal + 20 routes + 5 signed-in writes per
second from production-workload.v1.json validation.source_500_rps_smoke, no warm-up, ten shards each owning one of ten
load users, ACL probes under load and a read-back of every acknowledged write; acceptance is fixed in
Phase4_Smoke/validation.md, whose SHA-256 each run's report carries.

P14-T007 (execution/maps-priority/p14-t007-oracle/, S1-S12): P14-T005's mix, shards and users for 28,800 s after the
30 s warm-up; ACL probes once a minute per shard and a read-back of every acknowledged write; a slow sampler
(SOAK_SAMPLER) beside the per-second one records memory, scratch disk, connections, queues and retry state once a
minute; rows are streamed to evidence, never held; the controller writes a provisional report once the stage is
launched, so a controller that dies (not only one that loses the VM) can be finished with --resume. Acceptance is the
recorder's (execution/maps-priority/p14-t007-oracle/record.py), against Phase3_Soak/validation.md.

P14-T006 (execution/maps-priority/p14-t006-oracle/, T1-T12): P14-T005's mix on one stepped open-arrival schedule (STRESS_STEPS:
300 s at the adopted rate, 120 s at 1.5x, 120 s at 2x, a 180 s saturation hold at 2.5x, then 600 s back at the adopted
rate) after the 30 s warm-up, in ten shards of one user each (users 481-490); ACL probes every 10 s per shard across every
step and a read-back of every acknowledged write; the slow sampler every 10 s; and a VM-side guard (stress_guard.py) that
kills the run's generators the moment a frozen safe limit is crossed. The controller asserts completeness and tooling;
acceptance (saturation reached, explicit backpressure, bounded limits, recovery within budget, no write lost, no private
response mixed) is the recorder's (execution/maps-priority/p14-t006-oracle/record.py), against Phase3_StepStress/validation.md.

P14-T005 plan and decisions: execution/maps-priority/p14-t005-oracle/ (Phase3_Generator; D1–D21). Workload:
config/operator/production-workload.v1.json, 200 logical tiles/s plus 20 dynamic/s (postal 6, routes 5, search 4, area
metadata reads 3, signed-in writes 1, spatial relations 1) from 25 actors. Placement is P13-T011's, through the shared
oracle_load module: six shards (D19), each a capped container on the stack's ingress network and its own client of
Caddy, all following one schedule from one start instant (CP-112). Each shard owns one load user (D13); its keeper
(p14_keeper.py) keeps that user signed in from inside the shard (D5, D15, D20), and the generator sends all of that
user's area reads, writes and relations.

Steps: cleanup of the load users' rows (must leave 0) → active data → readiness on the VM (tiles of 20 city centres,
the postal sample's identities, route candidates; D21) → the stage (warm-up plus --seconds) → cleanup (must leave 0) →
active data. Every input is drawn from the recorded seed. Fixed reads must equal their readiness capture; dynamic answers
must pass the browser's own validators (CP-095); writes must return the committed revision; refusals are counted by code.

Evidence goes to evidence/P14/P14-T005/generator-runs/<run>/: report.json with per-endpoint p50/p95/p99/max and
2xx/4xx/429/5xx/timeout/unsent counts, each shard's summary, gzipped response rows and session events. No phone number,
OTP, cookie, CSRF token or raw subject is ever printed or kept: the VM side refuses them (load_users_vm.emit) and every
fetched file passes scrub(), which also masks IP addresses. Exit 0 only when every assertion passes, 2 when any fails,
1 on an error. Everything the run creates on the VM carries the label maps.p14-oracle=<run> and is removed at the end.
"""
import argparse
import base64
import gzip
import hashlib
import json
import math
import random
import re
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import load_users  # noqa: E402
import load_users_vm as vm  # noqa: E402
import oracle_load as load  # noqa: E402
import remote  # noqa: E402

WORKLOAD = ROOT/'config/operator/production-workload.v1.json'
SERVICES = ROOT/'config/deploy/national-services.json'
SEARCH_CORPUS = ROOT/'config/deploy/national-search-corpus.json'
FIXTURE = ROOT/'tests/performance/fixtures/p14-live-answers.json'
LABEL = 'maps.p14-oracle'
SEED = 20261214
# The workload file's operation names → the generator's kinds.
KINDS = dict(postal='postal', routes='route', search_geocode_poi='search', area_metadata_reads='area_read',
             authenticated_writes='write', bounded_spatial_advanced='relation')
# The source smoke's names (production-workload.v1.json validation.source_500_rps_smoke) → the generator's kinds.
SMOKE_KINDS = dict(tiles='map', postal='postal', routes='route', writes='write')
SIGNED_ENDPOINTS = ('area_get', 'area_list', 'note_get', 'area_create', 'area_update', 'note_create', 'relation')
# Which signed-in endpoints each signed-in kind sends (mixed-public-load.mjs signedOp).
SIGNED_BY_KIND = dict(area_read=('area_get', 'area_list', 'note_get'), write=('area_create', 'area_update', 'note_create'), relation=('relation',))
# A signed-in offer picks its endpoint only when it is sent, so the generator labels an unsent one with its kind. Where the
# kind is not itself an endpoint (area_read, write) the label is the unsent count per kind, never an endpoint (T14).
UNSENT_LABELS = frozenset(SIGNED_BY_KIND) - {e for names in SIGNED_BY_KIND.values() for e in names}
# D19: six shards of ~37 offers/s, each inside the gateway's 100 public requests/s per client and each owning one load
# user. D18: request timeout 5 s and a 30 s warm-up that latency excludes (every warm-up answer must still be correct).
PLACEMENT = dict(shards=6, generator_cpus='0.3', generator_memory='256m', generator_pids=96, generator_network='maps-staging_ingress',
                 proxy='proxy', warmup_seconds=30, start_lead_seconds=90, keeper_interval_seconds=15, max_in_flight=64, timeout_ms=5000,
                 max_lag_ms=250)
# P14-T004 E4/E6/E10: ten shards of 49.5 public offers/s (the gateway counts each client in fixed one-second windows of
# 100), each owning one of ten users; 48 in flight per shard keeps 480 under the gateway's 512-connection backend pool;
# no warm-up (E3).
SMOKE_PLACEMENT = dict(PLACEMENT, shards=10, warmup_seconds=0, max_in_flight=48)
SMOKE_PLAN = 'execution/maps-priority/p14-t004-oracle'
# P14-T007 S4/S6/S14: P14-T005's placement; each shard may run 20 minutes past its window for the read-back of every
# acknowledged write (about 3,300 items a shard at one per 50 ms) and the keeper keeps the sessions alive through it.
# S14: the first calibration's shards grew 7-80 MiB/h outside page cache under a 256 MiB limit with node's heap sized from
# the VM. Old space is capped at 128 MB (calibration 2 with 160 MB still projected 260 MiB), so old space, young space
# (at most 48 MB) and native buffers stay inside the 256 MiB limit; each shard reports V8's own limit (heap.size_limit_bytes).
SOAK_PLACEMENT = dict(PLACEMENT, shard_slack_seconds=1200, generator_heap_mb=128)
SOAK_PLAN = 'execution/maps-priority/p14-t007-oracle'
# The ACL probe clocks (mixed-public-load.mjs PROFILES[*].acl): E7 one probe every 6 s per shard, the first at 2 s + 0.4 s
# × shard index; S5 one a minute, the first at 60 s + 10 s × shard index; each while it fits inside the window.
SMOKE_ACL = dict(first_ms=2000, step_ms=400, every_ms=6000)
SOAK_ACL = dict(first_ms=60000, step_ms=10000, every_ms=60000)
# P14-T006 T3-T5: ten shards of one user each (P14-T004 E4/E5). At the 2.5x hold each shard offers 53.75 public requests/s,
# about half the gateway's 100/s per client, and writes plus relations are 5/s over ten users, 30 a minute each. 64 in
# flight per shard (640 in all) is above the gateway's 512-connection backend pool, so the stack's own limits meet the
# saturation, not the generator's (T5).
STRESS_PLACEMENT = dict(PLACEMENT, shards=10, max_in_flight=64)
STRESS_PLAN = 'execution/maps-priority/p14-t006-oracle'
# T2: (measured seconds, multiplier of the adopted rate) after the warm-up: baseline, two rising steps, the saturation
# hold, the return to baseline. mixed-public-load.mjs PROFILES['p14-t006'].steps is the same with the warm-up first.
STRESS_STEPS = ((300, 1), (120, 1.5), (120, 2), (180, 2.5), (600, 1))
# T7: one ACL probe every 10 s per shard, the first at 5 s + 1 s x shard index, so every step holds probes.
STRESS_ACL = dict(first_ms=5000, step_ms=1000, every_ms=10000)
# T4: the frozen safe limits the VM-side guard enforces (memory and disk floors in MiB); T8: the slow sampler every 10 s.
STRESS_SIDE = (('soak-sampler.py', 'soak-samples.jsonl', '10'), ('stress-guard.py', 'stress-guard.jsonl', '{label}', '2048', '5120'))
SIDE_SCRIPTS = {'soak-sampler.py': 'scripts/performance/soak_sampler.py', 'stress-guard.py': 'scripts/performance/stress_guard.py'}
ACL_PROBES = ('acl_area_get_foreign', 'acl_note_get_foreign', 'acl_area_put_foreign', 'acl_area_get_anonymous')
PROCEDURES = {
    'P14-T005': dict(id='P14-T005', profile='p14-t005', users=load_users.USERS[:6], placement=PLACEMENT, full_stage='rated', full_seconds=1800,
                     runs=ROOT/'evidence/P14/P14-T005/generator-runs', vm_root='/opt/maps/p14-t005/runs', acl=None, validation=None,
                     decisions='execution/maps-priority/p14-t005-oracle/DECISIONS.md', side=(), keep_rows=True),
    'P14-T004': dict(id='P14-T004', profile='p14-t004', users=load_users.USERS, placement=SMOKE_PLACEMENT, full_stage='smoke', full_seconds=60,
                     runs=ROOT/'evidence/P14/P14-T004/generator-runs', vm_root='/opt/maps/p14-t004/runs', acl=SMOKE_ACL,
                     validation=f'{SMOKE_PLAN}/Phase4_Smoke/validation.md', decisions=f'{SMOKE_PLAN}/DECISIONS.md', side=(), keep_rows=True),
    'P14-T007': dict(id='P14-T007', profile='p14-t007', users=load_users.USERS[:6], placement=SOAK_PLACEMENT, full_stage='soak', full_seconds=28800,
                     runs=ROOT/'evidence/P14/P14-T007/generator-runs', vm_root='/opt/maps/p14-t007/runs', acl=SOAK_ACL,
                     validation=f'{SOAK_PLAN}/Phase3_Soak/validation.md', decisions=f'{SOAK_PLAN}/DECISIONS.md',
                     side=(('soak-sampler.py', 'soak-samples.jsonl'),), keep_rows=False),
    'P14-T006': dict(id='P14-T006', profile='p14-t006', users=load_users.USERS, placement=STRESS_PLACEMENT, full_stage='stress', full_seconds=1320,
                     runs=ROOT/'evidence/P14/P14-T006/generator-runs', vm_root='/opt/maps/p14-t006/runs', acl=STRESS_ACL,
                     validation=f'{STRESS_PLAN}/Phase3_StepStress/validation.md', decisions=f'{STRESS_PLAN}/DECISIONS.md', side=STRESS_SIDE,
                     keep_rows=False, steps=STRESS_STEPS),
}
# D21: city centres (approximate, public knowledge) for tiles and seeded short urban route pairs.
CITIES = (('delhi', 77.2090, 28.6139), ('mumbai', 72.8777, 19.0760), ('bengaluru', 77.5946, 12.9716), ('chennai', 80.2707, 13.0827),
          ('kolkata', 88.3639, 22.5726), ('hyderabad', 78.4867, 17.3850), ('pune', 73.8567, 18.5204), ('ahmedabad', 72.5714, 23.0225),
          ('jaipur', 75.7873, 26.9124), ('lucknow', 80.9462, 26.8467), ('kochi', 76.2673, 9.9312), ('bhubaneswar', 85.8245, 20.2961),
          ('guwahati', 91.7362, 26.1445), ('chandigarh', 76.7794, 30.7333), ('indore', 75.8577, 22.7196), ('patna', 85.1376, 25.5941),
          ('nagpur', 79.0882, 21.1458), ('visakhapatnam', 83.2185, 17.6868), ('thiruvananthapuram', 76.9366, 8.5241), ('srinagar', 74.7973, 34.0837))
# D23: the tiles a browser loads viewing each city at zooms 10-14: a 4x3 viewport of 512 px tiles (about 1600x1000 px plus
# a buffer) around the centre, every zoom weighted alike. Measured from the pinned national MBTiles: gzip mean 56-244 KB
# per zoom (z13 heaviest), against the z13/14 centres alone that D21 used (D22 found them).
TILE_ZOOMS, TILE_VIEWPORT_X, TILE_VIEWPORT_Y = (10, 11, 12, 13, 14), range(-2, 2), range(-1, 2)
POSTAL_SAMPLE, ROUTE_PAIRS_PER_CITY = 60, 2
CORPUS_ROUTES = ('chennai_auto', 'delhi_auto', 'kolkata_auto', 'mumbai_auto')
SHORT_ROUTE_M = 50000
MIN_ROUTE_CASES = 20
SESSION_GAP_S = 180
MAX_BODY_BYTES = 2**23  # the generator's p14-t005 maxBodyBytes; the largest tile seen on staging was 2068218 bytes


def mix(procedure, workload=None):
    """{kind: offers/s} from the workload file: P14-T005's adopted small_pilot mix, or P14-T004's source smoke."""
    document = workload or json.loads(WORKLOAD.read_text())
    if procedure['id'] == 'P14-T004':
        smoke = document['validation']['source_500_rps_smoke']
        if set(smoke) != set(SMOKE_KINDS) or sum(smoke.values()) != 500:
            raise RuntimeError('source_smoke_mix_inconsistent')
        return {SMOKE_KINDS[k]: v for k, v in smoke.items()}
    w = document['workload']
    out = dict(map=w['logical_tile_rps'], **{KINDS[k]: v for k, v in w['dynamic_operation_rps'].items()})
    if sum(v for k, v in out.items() if k != 'map') != w['dynamic_rps']:
        raise RuntimeError('workload_mix_inconsistent')
    return out


def step_plan(procedure, seconds):
    """[[seconds, multiplier]] the generator runs, the warm-up first, or None for a single-rate procedure. The full stage
    is STRESS_STEPS; a bounded stage keeps the multipliers with lengths scaled to its measured seconds (each at least 1 s,
    the last step taking the rounding)."""
    steps = procedure.get('steps')
    if not steps:
        return None
    full = sum(n for n, _ in steps)
    lengths = [max(1, round(n * seconds / full)) for n, _ in steps]
    lengths[-1] += seconds - sum(lengths)
    if lengths[-1] < 1:
        raise RuntimeError('stress_steps_too_short')
    return [[procedure['placement']['warmup_seconds'], 1]] + [[n, m] for n, (_, m) in zip(lengths, steps)]


def offer_schedule(procedure, total_seconds):
    """(count, at) of the single schedule for a stage of total_seconds (warm-up included): at(g) is offer g's instant in ms
    after the start, computed as the generator's schedule() computes it."""
    rate = sum(mix(procedure).values())
    plan = step_plan(procedure, total_seconds - procedure['placement']['warmup_seconds'])
    if not plan:
        return math.ceil(rate * total_seconds), lambda g: g * 1000 / rate
    starts, firsts, rates, t, n = [], [], [], 0, 0
    for seconds, multiplier in plan:
        starts.append(t)
        firsts.append(n)
        rates.append(rate * multiplier)
        t += seconds * 1000
        n += round(rate * multiplier * seconds)

    def at(g):
        i = max(k for k, first in enumerate(firsts) if first <= g)
        return starts[i] + (g - firsts[i]) * 1000 / rates[i]
    return n, at


def owner(procedure, user_index):
    return user_index % procedure['placement']['shards']


def acl_offsets_ms(procedure, index, window_ms):
    """E7/S5: the scheduled instants (ms after the start) of one shard's ACL probes inside the window; empty without ACL."""
    clock = procedure['acl']
    if not clock:
        return []
    return list(range(clock['first_ms'] + clock['step_ms'] * index, window_ms, clock['every_ms']))


def expected_acl_probes(procedure, window_ms):
    return sum(len(acl_offsets_ms(procedure, k, window_ms)) for k in range(procedure['placement']['shards']))


# ------------------------------------------------------------------ inputs (seeded, reproducible)
def tile_xy(lon, lat, z):
    n = 2 ** z
    return int((lon + 180) / 360 * n), int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n)


def tile_requests():
    out = []
    for _, lon, lat in CITIES:
        for z in TILE_ZOOMS:
            x0, y0 = tile_xy(lon, lat, z)
            out += [(z, x0 + dx, y0 + dy) for dy in TILE_VIEWPORT_Y for dx in TILE_VIEWPORT_X]
    return out


def postal_inputs():
    """[(code, lon, lat)]: one PIN per postal circle then filled by seed, each with an interior point of its own boundary."""
    import national_services_check as check
    features, _ = check.load_postal(json.loads(SERVICES.read_text()))
    return [(code, *check.interior_point(features[code][1])) for code in check.pin_sample(features, POSTAL_SAMPLE, SEED)]


def route_corpus():
    """The national route corpus named in national-services.json (retained under evidence/, read only on this machine)."""
    return json.loads((ROOT/json.loads(SERVICES.read_text())['routing']['corpus_file']).read_text())


def route_candidates(rng=None, corpus=None):
    """The national corpus's car cases plus seeded short urban pairs (1.5–6 km) near every city centre."""
    rng = rng or random.Random(SEED)
    corpus = {c['id']: c for c in (corpus or route_corpus())['cases']}
    out = [dict(name=name, locations=corpus[name]['locations']) for name in CORPUS_ROUTES]
    for city, lon, lat in CITIES:
        for k in range(ROUTE_PAIRS_PER_CITY):
            x, y = lon + rng.uniform(-0.02, 0.02), lat + rng.uniform(-0.02, 0.02)
            bearing, metres = rng.uniform(0, 2 * math.pi), rng.uniform(1500, 6000)
            dx, dy = metres * math.cos(bearing) / (111320 * math.cos(math.radians(y))), metres * math.sin(bearing) / 110540
            out.append(dict(name=f'{city}_{k}', locations=[dict(lon=round(x, 6), lat=round(y, 6)), dict(lon=round(x + dx, 6), lat=round(y + dy, 6))]))
    return out


def search_cases(search_path):
    """Text, reverse and POI cases from the national search corpus, interleaved so the three endpoints share the search
    rate evenly. Text expects the corpus's own id; POI its nearest; reverse is judged by the browser's validator alone."""
    corpus = json.loads(SEARCH_CORPUS.read_text())
    q = lambda name, params: search_path + name + '?' + urllib.parse.urlencode(params)  # noqa: E731
    text = [dict(endpoint='search_text', method='GET', path=q('search', dict(q=c['query'], limit='10', lang='en')), check=dict(type='search', expect_id=c['id']))
            for c in corpus['addresses']]
    reverse = [dict(endpoint='search_reverse', method='GET', path=q('reverse', dict(lon=repr(c['lon']), lat=repr(c['lat']), lang='en')), check=dict(type='search', expect_id=None))
               for c in corpus['addresses']]
    poi = [dict(endpoint='search_poi', method='GET', path=q('pois', dict(category=c['category'], lon=repr(c['lon']), lat=repr(c['lat']), radius_m=str(c['radius_m']),
                                                                         limit='10', lang='en')), check=dict(type='search', expect_id=c['nearest']))
           for c in corpus['pois']]
    n = max(len(text), len(reverse), len(poi))
    return [group[i % len(group)] for i in range(n) for group in (text, reverse, poi)]


# ------------------------------------------------------------------ readiness (on the VM, host loopback, paced)
# Runs on the VM (python3, as root). Follows the browser's chain to the services and the tile template, then captures the
# fixed answers once: tile hashes, postal identities, and each route candidate's outcome. Prints one `ready=` line.
READINESS = r'''
import base64, hashlib, json, socket, ssl, sys, time, http.client
from urllib.parse import urljoin, urlsplit
spec = json.loads(base64.b64decode(sys.argv[1]))
host = spec['host']
context = ssl.create_default_context(cafile=spec['ca_file'])
context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
last = [0.0]
def call(path, body=None):
    wait = last[0] + spec['pace_s'] - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    last[0] = time.monotonic()
    c = http.client.HTTPSConnection(host, timeout=30)
    c.sock = context.wrap_socket(socket.create_connection(('127.0.0.1', 443), timeout=30), server_hostname=host)
    c.request('POST' if body else 'GET', path, json.dumps(body).encode() if body else None,
              {'Host': host, 'Accept': 'application/json', 'User-Agent': 'maps-p14-t005-load/1', **({'Content-Type': 'application/json'} if body else {})})
    r = c.getresponse(); raw = r.read(); headers = {k.lower(): v for k, v in r.getheaders()}; c.close()
    return r.status, raw, headers
def path_of(url, base):
    return urlsplit(urljoin('https://' + host + base, url)).path
status, raw, _ = call('/api/v1/release/v1/context'); assert status == 200, ('context', status)
pin = json.loads(raw); base = '/api/v1/release/'
services = {k: path_of(v, base) for k, v in pin['services'].items()}
status, raw, _ = call(spec['asset_release']); assert status == 200, ('asset release', status)
tilejson = path_of(json.loads(raw)['tilejson'], spec['asset_release'])
status, raw, _ = call(tilejson); assert status == 200, ('tilejson', status)
template = path_of(json.loads(raw)['tiles'][0], tilejson)
tiles, tile_releases, tile_statuses = [], set(), {}
for z, x, y in spec['tiles']:
    path = template.replace('{z}', str(z)).replace('{x}', str(x)).replace('{y}', str(y))
    status, raw, headers = call(path)
    tile_statuses[str(status)] = tile_statuses.get(str(status), 0) + 1
    if status == 200 and raw:
        tiles.append(dict(path=path, sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw), xyz=[z, x, y]))
        tile_releases.add(headers.get('x-maps-release'))
dynamic = set()
postal = {}
for code in spec['postal']:
    status, raw, headers = call(services['postal'] + code)
    postal[code] = dict(status=status, sha256=hashlib.sha256(raw).hexdigest(), body=json.loads(raw) if status == 200 else None)
    dynamic.add(headers.get('x-maps-release'))
status, raw, _ = call(services['graph'] + 'capabilities'); assert status == 200, ('capabilities', status)
graph = json.loads(raw)
pins = dict(profile='car', graph_release=graph['graph_release'], coverage_snapshot=graph['coverage_snapshot'], profile_gate=graph['profile_gate'],
            exclude_ferries=True, alternatives=False, routing_scope='country_development')
routes = []
for case in spec['routes']:
    body = dict(locations=case['locations'], **pins)
    status, raw, headers = call(services['graph'] + 'directions', body)
    try:
        value = json.loads(raw)
    except ValueError:
        value = {}
    routes.append(dict(name=case['name'], body=body, status=status, code=(value.get('error') or {}).get('code') if status != 200 else None,
                       distance_m=value['routes'][0]['distance_m'] if status == 200 else None))
    if status == 200:
        dynamic.add(headers.get('x-maps-release'))
# A tile's release header may be absent (the asset service's own choice, as P13 saw); exactly one value must hold for all.
print('ready=' + json.dumps(dict(release=pin['release'], dynamic_releases=sorted(str(r) for r in dynamic), tile_release_count=len(tile_releases),
                                 tile_release=next(iter(tile_releases)) if tile_releases else None, tile_statuses=tile_statuses,
                                 services=services, tiles=tiles, postal=postal, routes=routes)))
'''


def readiness(run, host, asset_release, postal, routes, stage='readiness'):
    spec = dict(host=host, ca_file=load.ORIGIN_CERT, asset_release=f'/assets/{asset_release}/release.json', pace_s=0.025,
                tiles=tile_requests(), postal=[code for code, _, _ in postal], routes=routes)
    # The spec is sent on stdin through a file, not argv: it is too long for one command line.
    data = base64.b64encode(json.dumps(spec).encode()).decode()
    script = f"set -eu\ncat > {run.dir}/readiness-spec.b64 <<'B64'\n{data}\nB64\npython3 - \"$(cat {run.dir}/readiness-spec.b64)\" <<'PY'\n{READINESS}\nPY\n"
    return json.loads(run.sh(script, stage, timeout=900).split('ready=', 1)[1])


def cases(ready, postal, kinds):
    """The generator's public cases for the mix's kinds from the readiness capture. Refuses a capture that cannot support
    the run."""
    if ready['dynamic_releases'] != [ready['release']] or ready['tile_release_count'] != 1 or not ready['tiles']:
        raise RuntimeError('readiness_release_headers_inconsistent')
    if max(t['bytes'] for t in ready['tiles']) > MAX_BODY_BYTES:
        raise RuntimeError('readiness_tile_over_body_limit')  # the generator would cut a correct answer (run 20261214T061432Z)
    services = ready['services']
    # D23: the generator asks for gzip as a browser does; readiness captured the decoded tile, which the check compares.
    out = dict(map=[dict(endpoint='map', method='GET', path=t['path'], xyz=t['xyz'], check=dict(type='gzip_sha256', sha256=t['sha256'])) for t in ready['tiles']])
    out['postal'] = []
    for code, lon, lat in postal:
        got = ready['postal'][code]
        if got['status'] != 200:
            raise RuntimeError('readiness_postal_identity_unavailable')
        body = got['body']
        neighbours = urllib.parse.urlencode(dict(release_id=body['release']['release_id'], include_geometry='true', format='geojson', include_corners='false', limit='16'))
        out['postal'] += [dict(endpoint='postal_code', method='GET', path=services['postal'] + code, check=dict(type='postal_code', code=code, sha256=got['sha256'])),
                          dict(endpoint='postal_neighbours', method='GET', path=services['postal'] + code + '/neighbors?' + neighbours, check=dict(type='postal_page', target=body)),
                          dict(endpoint='postal_point', method='GET', path=services['postal'] + 'at-point?' + urllib.parse.urlencode(dict(lon=repr(lon), lat=repr(lat))),
                               check=dict(type='postal_point', pin=code))]
    accepted = [r for r in ready['routes'] if r['status'] == 200]
    if len(accepted) < MIN_ROUTE_CASES:
        raise RuntimeError('readiness_too_few_routes')
    out['route'] = [dict(endpoint='route_short' if r['distance_m'] < SHORT_ROUTE_M else 'route_long', method='POST', path=services['graph'] + 'directions',
                         body=r['body'], check=dict(type='directions', distance_m=r['distance_m'])) for r in accepted]
    if 'search' in kinds:
        out['search'] = search_cases(services['search'])
    return {k: v for k, v in out.items() if k in kinds}


def shard_config(procedure, public, ready, stage, seconds, run_id, ca, at, index):
    placement, rates = procedure['placement'], mix(procedure)
    config = dict(profile=procedure['profile'], origin='https://' + load.public_hostname() + '/', connect=dict(address=placement['proxy'], ca=ca),
                  stage=stage, shard=dict(index=index, count=placement['shards'], startAtEpochMs=at), runId=run_id, seconds=seconds,
                  rps=sum(rates.values()), actors=json.loads(WORKLOAD.read_text())['workload']['concurrent_interactive_sessions'],
                  maxInFlight=placement['max_in_flight'], timeoutMs=placement['timeout_ms'], maxLagMs=placement['max_lag_ms'],
                  cycle=load.cycle(rates), cases=public, release=ready['release'], tileRelease=ready['tile_release'],
                  users=list(procedure['users']), sessionsFile='/state/sessions.json')
    if procedure['acl']:
        config['aclDir'] = '/results'  # E7: each shard publishes its fixed area and note there and reads its peers'
    if procedure.get('steps'):
        config['steps'] = step_plan(procedure, seconds - placement['warmup_seconds'])  # T2: the stepped schedule
    return config


def keeper_config(procedure, base, index, max_seconds):
    placement = procedure['placement']
    users = [u for k, u in enumerate(procedure['users']) if owner(procedure, k) == index]
    return dict(base, users=users, state_dir='/state', ca_file='/origin.crt', connect=placement['proxy'], subjects_file='/secrets/subjects.json',
                interval_seconds=placement['keeper_interval_seconds'], max_seconds=max_seconds)


# Writes each shard's subjects (the registry entries of the users it owns) into the run folder, readable only by the
# container's user. Prints only a count.
SUBJECTS = r'''
import json, os, sys
run_dir, shards, users = sys.argv[1], json.loads(sys.argv[2]), json.loads(sys.argv[3])
registry = json.load(open('/opt/maps/p14-t005/load-users/subjects.json'))
written = 0
for shard, owned in shards.items():
    folder = os.path.join(run_dir, 'secrets-' + shard)
    os.makedirs(folder, mode=0o700, exist_ok=True)
    path = os.path.join(folder, 'subjects.json')
    with open(path, 'w') as file:
        json.dump({str(u): registry[str(u)] for u in owned}, file)
    os.chmod(path, 0o400); os.chown(path, 65534, 65534); os.chown(folder, 65534, 65534); os.chmod(folder, 0o500)
    written += len(owned)
print('subjects=%d' % written)
'''


def shard_command(shard):
    """The keeper beside the generator in one container; the generator's exit is the container's."""
    inner = (f'python3 /runner/scripts/performance/p14_keeper.py /keeper.json > /results/{shard}-sessions.jsonl 2> /results/{shard}-keeper-stderr.txt & k=$!; '
             f'/node /runner/{load.GENERATOR} /config.json /results/{shard}-load-result.json /results/{shard}-responses.jsonl /results/{shard}-progress.json; '
             'code=$?; kill -TERM $k; wait $k; exit $code')
    return f"--entrypoint /bin/sh {load.GENERATOR_IMAGE} -c '{inner}'"


def shard_mounts(run):
    return lambda shard: [(f'{run.dir}/keeper-{shard}.json', '/keeper.json', True), (f'{run.dir}/secrets-{shard}', '/secrets', True),
                          (load.ORIGIN_CERT, '/origin.crt', True)]


SHARD_EXTRA = '--tmpfs /state:rw,size=1m,mode=0700,uid=65534,gid=65534 --env PYTHONDONTWRITEBYTECODE=1 '


def runner_files():
    """The generator, its validators module and the browser's own sources it imports, and the keeper with its VM module."""
    files = load.runner_files(load.RUNNER + ('scripts/performance/web-validators.mjs', 'scripts/performance/p14_keeper.py',
                                            'scripts/performance/load_users_vm.py'))
    for path in sorted((ROOT/'apps/web/src').rglob('*.ts')):
        files['runner/' + str(path.relative_to(ROOT))] = (path, 0o444)
    return files


# ------------------------------------------------------------------ evidence
IPV4 = re.compile(rb'(?<![0-9.])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9.])')
IPV6 = re.compile(rb'(?<![0-9a-fA-F:])(?:[0-9a-fA-F]{1,4}:){1,7}:(?:[0-9a-fA-F]{1,4}(?::[0-9a-fA-F]{1,4})*)?(?![0-9a-fA-F:])')


def scrub(data):
    """Bytes for evidence: refused when a load user's phone is present, IP addresses masked."""
    if load_users.contains_phone(data):
        raise RuntimeError('secret_in_evidence')
    return IPV6.sub(b'ip-masked', IPV4.sub(b'ip-masked', data))


def keeper_facts(text, window_end):
    """One shard's keeper events → sign-in count, failed passes, and the longest gap between session refreshes (a 200
    activity or login) including the gap to the end of the load window."""
    rows = [json.loads(line) for line in text.splitlines() if line.startswith('{')]
    refresh = sorted(r['t'] for r in rows if r.get('population') == 'session' and r.get('endpoint') in ('activity', 'login') and r.get('status') == 200)
    passes = [r for r in rows if r.get('population') == 'keeper' and 'pass' in r]
    gaps = [b - a for a, b in zip(refresh, refresh[1:])] + ([window_end - refresh[-1]] if refresh else [])
    by_endpoint = {}
    for r in rows:
        if r.get('population') == 'session':
            e = by_endpoint.setdefault(r['endpoint'], dict(count=0, statuses={}, elapsed_ms=[]))
            e['count'] += 1
            e['statuses'][str(r.get('status'))] = e['statuses'].get(str(r.get('status')), 0) + 1
            e['elapsed_ms'].append(r.get('elapsed_ms') or 0)
    for e in by_endpoint.values():
        values = e.pop('elapsed_ms')
        e.update(p50_ms=load.rank(values, .5), p95_ms=load.rank(values, .95), max_ms=max(values))
    signed = sorted(p['t'] for p in passes for u in p.get('users') or [] if u.get('reused') is False)
    return dict(passes=len(passes), failed_passes=sum(1 for r in passes if r.get('error_kind')), secret_refusals=sum(1 for r in rows if r.get('error_kind') == 'secret_in_output'),
                sign_ins=len(signed), max_sign_ins_per_hour=max((sum(1 for t in signed if s <= t < s + 3600) for s in signed), default=0),
                users=sorted({u.get('subject_hash') for p in passes for u in p.get('users') or []}), refreshes=len(refresh),
                max_refresh_gap_s=round(max(gaps), 1) if gaps else None, endpoints=by_endpoint, stopped=any(r.get('event') == 'stopped' for r in rows))


def expected_kinds(procedure, total_seconds):
    cyc = load.cycle(mix(procedure))
    count, _ = offer_schedule(procedure, total_seconds)
    out = {}
    for g in range(count):
        out[cyc[g % len(cyc)]] = out.get(cyc[g % len(cyc)], 0) + 1
    return out


def writes_per_user_per_minute(writes_by_user, total_seconds, acl_rows=()):
    """Writes the relay charges to each user: measured writes and relations (Merge.facts), plus the ACL probes' foreign
    updates (E5)."""
    per = dict(writes_by_user)
    for r in acl_rows:
        if r.get('probe') == 'acl_area_put_foreign':
            per[r['user']] = per.get(r['user'], 0) + 1
    return {u: n * 60 / total_seconds for u, n in per.items()}


def classes(endpoints, *names):
    return sum(e['classes'].get(n, 0) for e in endpoints.values() for n in names)


def shard_blocks(results, key):
    """Each shard's `acl` or `readback` block from its load result, in shard order (None where a shard wrote none)."""
    return [(r or {}).get(key) for r in results]


def guard_facts(data):
    """The guard's lines (gzip) → whether it started with the serving set, every limit it reported crossed, whether it
    stopped at the stage's end, and the lowest memory and disk it saw (T4)."""
    lines = [json.loads(raw) for raw in gzip.decompress(data).splitlines() if raw.strip()]
    started = next((line for line in lines if line.get('event') == 'started'), None) or {}
    watched = [line for line in lines if line.get('event') in ('watch', 'tripped')]
    return dict(started=bool(started) and started.get('error_kind') is None, services=len(started.get('services') or []),
                tripped=sorted({reason for line in lines if line.get('event') == 'tripped' for reason in line.get('reasons') or []}),
                stopped=any(line.get('event') == 'stopped' for line in lines), watches=sum(1 for line in lines if line.get('event') == 'watch'),
                memory_available_min=min((line.get('memory_available_min', line.get('memory_available')) for line in watched), default=None),
                disk_available_min=min((line.get('disk_available_min', line.get('disk_available')) for line in watched), default=None))


def answered(endpoints, wanted):
    """(real endpoints, whether every offered endpoint is wanted and offered and every unsent label holds unsent rows only)."""
    real = {n: e for n, e in endpoints.items() if n not in UNSENT_LABELS}
    labels = all(e['offered'] > 0 and e['classes'] == {'unsent': e['offered']} for n, e in endpoints.items() if n in UNSENT_LABELS)
    return real, set(real) == wanted and all(e['offered'] > 0 for e in real.values()) and labels


def evaluate(procedure, stage, keepers, public, before, after, cleanup_before, cleanup_after, seconds, results=(), soak_samples=None, guard=None):
    """(passed, assertions) for one stage of the generator. Every assertion is computed from the run's own numbers; row
    facts come from the stage's single pass over its rows (stage['row_facts']). results: each shard's load result, for
    the ACL probes and read-back. P14-T007's controller asserts the run is complete and its tooling held; its acceptance
    (budgets, growth, recurring failures) is the recorder's (S10). soak_samples: the slow sampler's facts (S7). P14-T006
    likewise (T10); guard: the safety guard's facts (T4)."""
    placement, users = procedure['placement'], procedure['users']
    total = seconds + placement['warmup_seconds']
    signed = {e for kind in mix(procedure) for e in SIGNED_BY_KIND.get(kind, ())}
    wanted = {c['endpoint'] for kind in public for c in public[kind]} | signed
    offered_by = stage.get('endpoints') or {}  # every row, the unsent labels included: class counts
    endpoints, every_answered = answered(offered_by, wanted)
    a = {}
    facts = stage.get('row_facts') or {}
    acl = shard_blocks(results, 'acl')
    window_ms = total * 1000
    probes = [row for block in acl for row in ((block or {}).get('rows') or [])]
    if procedure['acl']:
        complete = len(acl) == placement['shards'] and all(acl) and \
            [len((b or {}).get('rows') or []) for b in acl] == [len(acl_offsets_ms(procedure, k, window_ms)) for k in range(placement['shards'])] and \
            len(probes) == expected_acl_probes(procedure, window_ms)
        if procedure.get('steps'):
            # T7: a probe refused or unanswered at saturation assesses nothing; the recorder judges each step's share.
            # The controller asserts every probe ran and none was answered 2xx (a breach under any load).
            a['acl_probes_complete_without_breach'] = complete and not any(200 <= (row.get('status') or 0) < 300 for row in probes)
        else:
            a['acl_sample_correct'] = complete and all(row.get('correct') for row in probes)
        back = shard_blocks(results, 'readback')
        a['acknowledged_writes_read_back'] = len(back) == placement['shards'] and all(
            b and b.get('complete') is True and b.get('lost') == 0 and b.get('rows') and all(r.get('correct') for r in b['rows']) for b in back)
    if procedure.get('steps'):
        a['schedule_offered_exactly'] = stage.get('offered') == stage.get('rows') == facts.get('rows') == sum(expected_kinds(procedure, total).values())
        a['every_endpoint_answered'] = every_answered
        a['soak_samples_complete'] = bool(soak_samples) and soak_samples['in_window'] >= seconds // 10 - 1 and soak_samples['max_gap_s'] <= 30 and \
            soak_samples['errors'] == 0
        a['safety_limits_held'] = bool(guard) and guard['started'] and guard['services'] >= 12 and not guard['tripped'] and guard['stopped']
    elif procedure['id'] == 'P14-T007':
        a['schedule_offered_exactly'] = stage.get('offered') == stage.get('rows') == facts.get('rows') == sum(expected_kinds(procedure, total).values())
        a['every_endpoint_answered'] = every_answered
        a['soak_samples_complete'] = bool(soak_samples) and soak_samples['in_window'] >= seconds // 60 - 1 and soak_samples['max_gap_s'] <= 180 and \
            soak_samples['errors'] == 0
        # S14: every shard ran with V8's heap limited below its container (old space cap plus at most 64 MB young space).
        a['generator_heap_capped'] = len(results) == placement['shards'] and all(
            r and (r.get('heap') or {}).get('size_limit_bytes', math.inf) <= (placement['generator_heap_mb'] + 64) << 20 for r in results)
    elif procedure['acl']:
        # P14-T004 (Phase4_Smoke/validation.md): 429 is reported, not failed; every other way an offer can go wrong is.
        a['schedule_offered_exactly'] = stage.get('offered') == stage.get('rows') == sum(expected_kinds(procedure, total).values())
        a['no_dropped_iterations'] = stage.get('unsent') == 0 and classes(offered_by, 'unsent') == 0
        a['every_offer_answered'] = a['no_dropped_iterations'] and classes(offered_by, 'timeout', 'transport', 'cancelled', 'other') == 0
        a['source_zero_5xx'] = classes(offered_by, '5xx') == 0 and a['every_offer_answered']
        dynamic = {n: e for n, e in offered_by.items() if e['kind'] != 'map'}
        offered = sum(e['offered'] for e in dynamic.values())
        a['dynamic_5xx_timeout_fraction_below_0_005'] = offered > 0 and classes(dynamic, '5xx', 'timeout') / offered < 0.005
        a['no_incorrect_2xx'] = facts.get('rows', 0) > 0 and facts.get('incorrect_2xx') == 0
        a['no_unexpected_4xx'] = classes(offered_by, '4xx') == 0
        a['every_429_named'] = facts.get('unnamed_429') == 0
        a['every_endpoint_answered'] = every_answered
    else:
        a['all_offered_work_correct'] = stage.get('status') == 'passed' and stage.get('failed') == 0 and stage.get('unsent') == 0 \
            and stage.get('offered') == stage.get('completed') and stage.get('offered', 0) > 0
        a['every_endpoint_answered_correctly'] = every_answered and all(e['correct'] == e['offered'] for e in endpoints.values())
    a['mix_offered_as_declared'] = stage.get('kinds') == expected_kinds(procedure, total)
    a['per_endpoint_statistics'] = bool(endpoints) and all(all(e.get(k) is not None for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms')) and e['measured'] > 0
                                                           for e in endpoints.values())
    a['actors'] = stage.get('logical_actors') == json.loads(WORKLOAD.read_text())['workload']['concurrent_interactive_sessions']
    a['setup_correct'] = len(stage.get('setup') or []) == 4 * len(users) and all(s.get('correct') for s in stage['setup'])
    rates = writes_per_user_per_minute(facts.get('writes_by_user') or {}, total, probes)
    a['per_user_write_rate_within_quota'] = sorted(rates) == sorted(users) and max(rates.values()) <= load_users.PER_USER_WRITE_LIMIT_PER_MINUTE
    a['every_shard_kept_its_session'] = len(keepers) == placement['shards'] and all(
        k['passes'] > 0 and k['failed_passes'] == 0 and k['secret_refusals'] == 0 and len(k['users']) == 1 and k['stopped'] for k in keepers.values())
    # The budget is per sliding hour (load_users_vm.sign_ins_allowed); an eight-hour soak signs in about five times an hour.
    a['sign_ins_within_budget'] = all(k['sign_ins'] >= 1 and k['max_sign_ins_per_hour'] <= vm.SIGN_IN_BUDGET for k in keepers.values()) if keepers else False
    a['session_refreshed_within_3_minutes'] = bool(keepers) and all(k['max_refresh_gap_s'] is not None and k['max_refresh_gap_s'] <= SESSION_GAP_S
                                                                    for k in keepers.values())
    for name, removed in (('before', cleanup_before), ('after', cleanup_after)):
        c = (removed or {}).get('cleanup') or {}
        a[f'cleanup_{name}_left_zero'] = (removed or {}).get('error_kind') is None and c.get('ok') is True \
            and (not c.get('subjects') or (bool(c.get('remaining')) and all(n == 0 for n in c['remaining'].values())))
    a['writes_were_removed'] = ((cleanup_after or {}).get('cleanup') or {}).get('deleted', 0) >= \
        sum(e['correct'] for n, e in endpoints.items() if n == 'area_create') + 3 * len(users)
    a['active_release_unchanged'] = bool(before.get('release')) and before.get('release') == after.get('release')
    a['serving_never_restarted'] = bool(before.get('containers')) and before.get('containers') == after.get('containers')
    return all(a.values()), a


# ------------------------------------------------------------------ recorded answers for the tests
ANSWERS = r'''
import base64, json, sys, urllib.parse
sys.path.insert(0, '/opt/maps/p14-t005')
import load_users_vm as vm
config = json.loads(base64.b64decode(sys.argv[1]))
state = vm.State(config['state_dir'])
edge = vm.Edge(config)
answers = {}
def get(name, path, body=None):
    status, headers, raw = edge.maps('POST' if body else 'GET', path, vm.Cookies(), None, body)
    answers[name] = dict(status=status, release=headers.get('x-maps-release'), body=json.loads(raw), request=body, path=path)
    return answers[name]['body']
context = get('context', '/api/v1/release/v1/context')
services = {k: urllib.parse.urlsplit(urllib.parse.urljoin('https://x/api/v1/release/', v)).path for k, v in context['services'].items()}
code = get('postal_code', services['postal'] + '560016')
get('postal_neighbours', services['postal'] + '560016/neighbors?' + urllib.parse.urlencode(dict(release_id=code['release']['release_id'], include_geometry='true', format='geojson', include_corners='false', limit='16')))
get('postal_point', services['postal'] + 'at-point?lon=77.6623&lat=12.9925')
graph = get('graph', services['graph'] + 'capabilities')
get('route', services['graph'] + 'directions', dict(locations=[dict(lon=77.592, lat=12.97), dict(lon=77.608, lat=12.97)], profile='car', graph_release=graph['graph_release'],
    coverage_snapshot=graph['coverage_snapshot'], profile_gate=graph['profile_gate'], exclude_ferries=True, alternatives=False, routing_scope='country_development'))
get('search_text', services['search'] + 'search?' + urllib.parse.urlencode(dict(q='Indiranagar', limit='10', lang='en')))
get('search_reverse', services['search'] + 'reverse?lon=77.6408&lat=12.9784&lang=en')
get('search_poi', services['search'] + 'pois?' + urllib.parse.urlencode(dict(category='amenity:hospital', lon='77.5946', lat='12.9716', radius_m='1000', limit='10', lang='en')))
del answers['context'], answers['graph']
sessions, _ = vm.sign_in_all(edge, dict(config, users=[config['users'][0]]), state)
session = sessions[config['users'][0]]
checks, bodies, statuses = vm.smoke_user(edge, config, session, 0)
removed = vm.cleanup(config, state)
signed = vm.scrub(bodies, {session.subject})
vm.emit(dict(public=answers, signed=signed, checks=checks, statuses=statuses, cleanup=removed, error_kind=None), vm.forbidden(config, state))
'''


def record_answers():
    import stack
    target = remote.load_target()
    remote.send_bytes(target, load_users.VM_SCRIPT, (ROOT/'scripts/performance/load_users_vm.py').read_bytes(), mode='0700')
    spec = base64.b64encode(json.dumps(load_users.vm_config(stack.load_config(), stack.COMPOSE)).encode()).decode()
    text = remote.run(target, f"python3 - '{spec}' <<'PY'\n{ANSWERS}\nPY\n", 'p14_oracle', 'record_answers', timeout=300, root=True, retain_stderr=False)
    payload = load_users.checked_output(text)
    removed = payload.get('cleanup') or {}
    if payload.get('error_kind') or not removed.get('ok') or any(n for n in (removed.get('remaining') or {}).values()):
        raise SystemExit(json.dumps(dict(error_kind=payload.get('error_kind') or 'cleanup_incomplete', cleanup=removed)))
    data = scrub(json.dumps(dict(recorded_at_utc=load.stamp(), public=payload['public'], signed=payload['signed'], checks=payload['checks']),
                            indent=1, sort_keys=True).encode() + b'\n')
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    FIXTURE.write_bytes(data)
    print(json.dumps(dict(fixture=str(FIXTURE.relative_to(ROOT)), checks=payload['checks'], cleanup=removed)))
    return 0


# ------------------------------------------------------------------ main
def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--procedure', choices=sorted(PROCEDURES), help='P14-T005 (adopted rated mix), P14-T004 (source 500-rps smoke), P14-T007 (eight-hour soak) '
                        'or P14-T006 (step stress)')
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--seconds', type=int, help='measured seconds after the warm-up; the procedure\'s full length (1800, 60, 28800 or 1320) is its run of record')
    group.add_argument('--record-answers', action='store_true', help='record one live answer per endpoint as the tests\' fixture')
    group.add_argument('--resume', metavar='RUN_ID', help='finish a run whose controller lost the VM during the stage')
    group.add_argument('--summary', metavar='RUN_ID', help='print a finished run\'s calibration facts (Phase3_Calibration/validation.md)')
    args = parser.parse_args(argv)
    if args.record_answers:
        return record_answers()
    if not args.procedure:
        parser.error('--procedure is required')
    procedure = PROCEDURES[args.procedure]
    if args.resume:
        return resume(procedure, args.resume)
    if args.summary:
        print(json.dumps(summary_facts(json.loads((procedure['runs']/args.summary/'report.json').read_text())), indent=2, sort_keys=True))
        return 0
    low = len(procedure.get('steps') or ()) or 1  # a stepped stage needs a whole second for every step
    if not low <= args.seconds <= procedure['full_seconds']:
        parser.error(f'--seconds must be {low}..{procedure["full_seconds"]}')
    import stack
    placement, users = procedure['placement'], procedure['users']
    stage_name = procedure['full_stage'] if args.seconds == procedure['full_seconds'] else 'bounded'
    run_id = load.stamp()
    out = procedure['runs']/run_id
    out.mkdir(parents=True)
    lock = controller_lock(out)  # noqa: F841  (held for the process's life; --resume refuses while it is held)
    run = load.Run(run_id, procedure['vm_root'], 'p14_oracle', LABEL)
    host = load.public_hostname()
    rates = mix(procedure)
    report = dict(run_id=run_id, procedure=procedure['id'], stage=stage_name, seconds=args.seconds, workload=str(WORKLOAD.relative_to(ROOT)),
                  workload_sha256=load.sha(WORKLOAD), mix=rates, cycle_sha256=hashlib.sha256(json.dumps(load.cycle(rates)).encode()).hexdigest(),
                  seed=SEED, placement=placement, load_users=list(users), generator_image=load.GENERATOR_IMAGE, profile=procedure['profile'],
                  decisions=procedure['decisions'], capacity_rated=False, production_ready=False, errors=[])
    if procedure['validation']:
        report.update(validation=procedure['validation'], validation_sha256=load.sha(ROOT/procedure['validation']))
    if procedure.get('steps'):
        report['steps'] = step_plan(procedure, args.seconds)  # T2: what every shard runs, warm-up first
    stage = 'prepare'
    try:
        if load.sha(load.NODE) != load.NODE_SHA256:
            raise RuntimeError('node_binary_pin_mismatch')
        postal = postal_inputs()
        routes = route_candidates()
        report['inputs'] = dict(cities=[c for c, _, _ in CITIES], tile_requests=len(tile_requests()), postal_codes=[c for c, _, _ in postal],
                                route_candidates=len(routes), search_corpus_sha256=load.sha(SEARCH_CORPUS))
        files = {'node': (load.NODE, 0o555), 'sampler.sh': (load.SAMPLER.encode(), 0o555), **runner_files()}
        for script, *_ in procedure['side']:
            files[script] = (ROOT/SIDE_SCRIPTS[script], 0o500)
        report['inputs_sha256'] = {name: load.sha(src) if isinstance(src, Path) else hashlib.sha256(src).hexdigest() for name, (src, _) in files.items()}
        run.upload(files, stage)
        load.log('p14_oracle', stage, run_id, run.started)
        stage = 'cleanup_before'
        report['cleanup_before'] = load_users.run_vm('cleanup')
        stage = 'active_data_before'
        report['before'] = load.active_data(run, stage, host)
        stage = 'readiness'
        report['asset_release'] = asset_release = load.deployed_asset_release()
        ready = readiness(run, host, asset_release, postal, routes)
        public = cases(ready, postal, rates)
        report['readiness'] = dict(release=ready['release'], tile_release=ready['tile_release'], tile_statuses=ready['tile_statuses'], tiles=len(ready['tiles']),
                                   routes={r['name']: dict(status=r['status'], code=r['code'], distance_m=r['distance_m']) for r in ready['routes']},
                                   cases={k: len(v) for k, v in public.items()},
                                   endpoints=sorted({c['endpoint'] for v in public.values() for c in v}))
        ca = run.sh(f'cat {load.ORIGIN_CERT}', 'origin_certificate')
        load.log('p14_oracle', stage, run_id, run.started)
        stage = 'keepers'
        shards = [f'{stage_name}-{k}' for k in range(placement['shards'])]
        base = load_users.vm_config(stack.load_config(), stack.COMPOSE)
        base.pop('compose')
        keeper_seconds = args.seconds + placement['warmup_seconds'] + placement['start_lead_seconds'] + placement.get('shard_slack_seconds', 300)
        owned = {shard: keeper_config(procedure, base, k, keeper_seconds)['users'] for k, shard in enumerate(shards)}
        run.upload({f'keeper-{shard}.json': (json.dumps(keeper_config(procedure, base, k, keeper_seconds)).encode(), 0o444) for k, shard in enumerate(shards)}, stage)
        written = run.sh(f"python3 - {run.dir} '{json.dumps(owned)}' '{json.dumps(list(users))}' <<'PY'\n{SUBJECTS}\nPY\n", stage, retain_stderr=False)
        if written.strip() != f'subjects={len(users)}':
            raise RuntimeError('subjects_unavailable')
        stage = stage_name
        summary, rows, extras = load.run_stage(
            run, out, stage_name, args.seconds, placement,
            lambda shard, at: json.dumps(shard_config(procedure, public, ready, stage_name, args.seconds + placement['warmup_seconds'], run_id, ca, at,
                                                      int(shard.rsplit('-', 1)[1]))).encode(),
            'p14-gen', command=shard_command, mounts=shard_mounts(run), extra=SHARD_EXTRA, shard_files=('sessions.jsonl', 'keeper-stderr.txt'), scrub=scrub,
            side=procedure['side'], keep_rows=procedure['keep_rows'], on_launch=lambda at: launched(out, report, at))
        finish(procedure, run, out, report, host, public, summary, extras)
    except Exception as error:
        fail(report, stage, error)
    return close(run, out, report)


def launched(out, report, at):
    """The stage is running on the VM: write a provisional report, so a controller that dies before the stage ends (the
    Mac sleeps, reboots or the process is killed, not only an ssh loss) leaves a run that --resume can finish (S9)."""
    report.update(state='stage_running', start_at_epoch_ms=at)
    (out/'report.json').write_bytes(scrub(json.dumps(report, indent=2, sort_keys=True).encode() + b'\n'))


def controller_lock(out):
    """An exclusive lock on the run's evidence folder for this process's life; the kernel drops it however the process
    ends. Returns the open file, or None when another live controller holds it."""
    import fcntl
    handle = open(out/'controller.lock', 'a')
    try:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        handle.close()
        return None
    return handle


def soak_sample_facts(data, window):
    """The slow sampler's lines (gzip) → count in the measured window, the longest gap between samples (window edges
    included) and lines that recorded an error or did not parse. The recorder judges growth from the same lines (S7)."""
    lines, bad = [], 0
    for raw in gzip.decompress(data).splitlines():
        try:
            lines.append(json.loads(raw))
        except ValueError:
            bad += 1
    times = sorted(line['t'] for line in lines if 'containers' in line)
    inside = [t for t in times if window[0] <= t <= window[1]]
    edges = [window[0]] + inside + [window[1]]
    return dict(lines=len(lines), in_window=len(inside), max_gap_s=round(max(b - a for a, b in zip(edges, edges[1:])), 1),
                errors=bad + sum(1 for line in lines if line.get('errors')))


def finish(procedure, run, out, report, host, public, summary, extras):
    """Everything after the stage: keeper facts, cleanup, active data and the assertions."""
    placement = procedure['placement']
    stage_name, seconds = report['stage'], report['seconds']
    shards = [f'{stage_name}-{k}' for k in range(placement['shards'])]
    summary['setup'] = []
    results = []
    for shard in shards:
        got = json.loads((out/f'{shard}-load-result.json').read_text() or 'null') or {}
        results.append(got)
        summary['setup'] += got.get('setup') or []
    window_end = summary['start_epoch'] + seconds + placement['warmup_seconds']
    report['keepers'] = keepers = {shard: keeper_facts(extras.get(shard, {}).get('sessions.jsonl', b'').decode(), window_end) for shard in shards}
    soak = guard = None
    for script, output, *_ in procedure['side']:
        data = (out/f'{stage_name}-{output}.gz').read_bytes()
        if script == 'stress-guard.py':
            report['guard'] = guard = guard_facts(data)
        else:
            report['soak_samples'] = soak = soak_sample_facts(data, (window_end - seconds, window_end))
    report['resources'] = summary.pop('resources')
    report['stages'] = {stage_name: summary}
    probes = [row for block in shard_blocks(results, 'acl') for row in ((block or {}).get('rows') or [])]
    report['writes_per_user_per_minute'] = writes_per_user_per_minute(summary['row_facts']['writes_by_user'], seconds + placement['warmup_seconds'], probes)
    report['setup_retries'] = sum(len(r.get('setup_retries') or []) for r in results)
    if procedure['acl']:
        report['acl'] = dict(expected=expected_acl_probes(procedure, (seconds + placement['warmup_seconds']) * 1000), rows=len(probes),
                             correct=sum(1 for r in probes if r.get('correct')), refused_attempts=sum(r.get('refused_attempts') or 0 for r in probes), by_probe={p: sum(1 for r in probes if r.get('probe') == p) for p in ACL_PROBES})
        back = shard_blocks(results, 'readback')
        report['readback'] = dict(complete=all(b and b.get('complete') for b in back), lost=sum((b or {}).get('lost') or 0 for b in back),
                                  uncertain=sum((b or {}).get('uncertain') or 0 for b in back), unacknowledged_creates=sum((b or {}).get('unacknowledged_creates') or 0 for b in back),
                                  refused_attempts=sum((b or {}).get('refused_attempts') or 0 for b in back),
                                  rows=sum(len((b or {}).get('rows') or []) for b in back))
        report['dropped_iterations'] = {reason: sum(((r or {}).get('unsent_by_reason') or {}).get(reason, 0) for r in results)
                                        for reason in sorted({k for r in results for k in ((r or {}).get('unsent_by_reason') or {})})}
    load.log('p14_oracle', stage_name, run.id, run.started, None if summary['status'] == 'passed' else 'offered_work_failed', status=summary['status'])
    report['cleanup_after'] = cleanup_after = load_users.run_vm('cleanup')
    report['after'] = after = load.active_data(run, 'active_data_after', host)
    report['passed'], report['assertions'] = evaluate(procedure, summary, keepers, public, report['before'], after, report['cleanup_before'],
                                                      cleanup_after, seconds, results, soak, guard)


def summary_facts(report):
    """Phase3_Calibration/validation.md: what a bounded run says about the generator, setup and tooling."""
    stage = next(iter((report.get('stages') or {}).values()), {})
    roles = ((report.get('resources') or {}).get('all') or {}).get('roles') or {}
    endpoints = stage.get('endpoints') or {}
    return dict(run=report.get('run_id'), procedure=report.get('procedure'), stage=report.get('stage'), passed=report.get('passed'),
                errors=report.get('errors'), assertions={k: v for k, v in (report.get('assertions') or {}).items() if not v},
                offered=stage.get('offered'), unsent=stage.get('unsent'), dropped_iterations=report.get('dropped_iterations'),
                max_in_flight=stage.get('max_in_flight'), classes={c: classes(endpoints, c) for c in ('2xx', '4xx', '429', '5xx', 'timeout', 'transport', 'unsent')},
                refusals={n: e['refusals'] for n, e in endpoints.items() if e.get('refusals')},
                latency_ms={n: dict(p50=e.get('p50_ms'), p95=e.get('p95_ms'), p99=e.get('p99_ms'), max=e.get('max_ms')) for n, e in endpoints.items()},
                host=((report.get('resources') or {}).get('all') or {}).get('host'),
                cores={r: v['cores'] for r, v in roles.items()}, generator_throttled_ms_per_s=(roles.get('generator') or {}).get('throttled_ms_per_s'),
                acl=report.get('acl'), readback=report.get('readback'), setup_retries=report.get('setup_retries'),
                keepers={k: dict(sign_ins=v['sign_ins'], failed_passes=v['failed_passes']) for k, v in (report.get('keepers') or {}).items()},
                cleanup_after=((report.get('cleanup_after') or {}).get('cleanup') or {}).get('remaining'))


def fail(report, stage, error):
    """Record an error by kind, never a message that could carry an address, and never leave the load users' writes
    behind once the stage was reached."""
    report['errors'].append(dict(stage=stage, error_kind=type(error).__name__, detail=str(error)[:120] if isinstance(error, (RuntimeError, AssertionError, KeyError)) else None))
    report['passed'] = False
    if stage == report['stage'] and 'cleanup_after' not in report:
        try:
            report['cleanup_after'] = load_users.run_vm('cleanup')
        except Exception as cleanup_error:  # still unreachable: the run directory stays, so --resume can finish it
            report['errors'].append(dict(stage='cleanup_after', error_kind=type(cleanup_error).__name__, detail=None))
    return stage


def close(run, out, report):
    """Remove the run directory once the run is finished or cannot be resumed, and write the report."""
    report.pop('state', None)
    if resumable(report):
        report['cleanup'] = 'kept_for_resume'
    else:
        try:
            run.remove()
            report['cleanup'] = 'removed'
        except Exception as error:
            report['cleanup'] = type(error).__name__
    report['elapsed_seconds'] = round(time.monotonic() - run.started, 1)
    (out/'report.json').write_bytes(scrub(json.dumps(report, indent=2, sort_keys=True).encode() + b'\n'))
    load.log('p14_oracle', 'finished', run.id, run.started, None if report['passed'] else 'assertion_failed', passed=report['passed'])
    print(out.relative_to(ROOT))
    return 0 if report['passed'] else (1 if report['errors'] else 2)


def resumable(report):
    """A run whose stage was started and whose controller then lost the VM, or died while the stage ran (its provisional
    report still says stage_running): its directory still holds the stage."""
    if report.get('passed') or 'stages' in report:
        return False
    return report.get('state') == 'stage_running' or any(
        e['stage'] == report['stage'] and e['error_kind'] in ('RemoteError', 'TimeoutExpired') for e in report['errors'])


def resume(procedure, run_id):
    """Finish a run whose controller lost its ssh connection during the stage: wait for the stage on the VM, then do
    everything after it, as the run itself would have. The lost connection stays in the report."""
    out = procedure['runs']/run_id
    lock = controller_lock(out)
    if lock is None:
        raise SystemExit(json.dumps(dict(error_kind='controller_still_running', run_id=run_id)))
    report = json.loads((out/'report.json').read_text())
    if not resumable(report) or report.get('procedure') != procedure['id']:
        raise SystemExit(json.dumps(dict(error_kind='not_resumable', run_id=run_id)))
    placement = procedure['placement']
    run = load.Run(run_id, procedure['vm_root'], 'p14_oracle', LABEL)
    if report.pop('state', None) == 'stage_running' and not report['errors']:
        report['errors'] = [dict(stage=report['stage'], error_kind='ControllerStopped', detail=None)]  # it died without a word
    report['interrupted'] = report.pop('errors')
    report['errors'] = []
    report.pop('cleanup', None)
    stage = report['stage']
    try:
        total = report['seconds'] + placement['warmup_seconds']
        lost = load.wait_stage(run, stage, load.stage_deadline(total, placement))
        summary, _, extras = load.collect_stage(run, out, stage, placement, lost, shard_files=('sessions.jsonl', 'keeper-stderr.txt'), scrub=scrub,
                                                side=procedure['side'], keep_rows=procedure['keep_rows'])
        public = json.loads(run.fetch(f'config-{stage}-0.json', 'resume'))['cases']
        finish(procedure, run, out, report, load.public_hostname(), public, summary, extras)
    except Exception as error:
        fail(report, stage, error)
    return close(run, out, report)


if __name__ == '__main__':
    sys.exit(main())

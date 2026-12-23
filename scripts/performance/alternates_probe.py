#!/usr/bin/env python3
"""What route alternatives cost on the country graph, and how often a mapped place cannot start or end a route.

    python3 scripts/performance/alternates_probe.py [--skip-places]

Two short, read-only parts (LiquidGlassMapsUX P6.2), under two minutes in all. First: on the Oracle staging VM, eight car
routes from 1 km to 2,000 km are asked of the engine itself, one at a time, with 0 and with 2 alternates, three times each
after one warm-up. Times, how many routes came back, the largest answer and the engine's memory are recorded. The part
stops at its own deadline and says so. Second: 24 seeded pairs of named Bengaluru places (tests/fixtures/suggest) are routed
through the public site, and the refusals are counted by code.

It refuses to start while the VM is busy, so it never measures beside another run. Evidence goes to
evidence/P06/alternates/<stamp>.json.
"""
import argparse
import base64
import collections
import datetime
import json
import random
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import remote  # noqa: E402

STAGING = ROOT/'config/deploy/oracle-staging.json'
ROWS = ROOT/'tests/fixtures/suggest/rows.ndjson'
OUT = ROOT/'evidence/P06/alternates'
PAIRS = {
    'bengaluru_1km': [77.592, 12.970, 77.608, 12.970], 'bengaluru_12km': [77.5946, 12.9716, 77.6408, 12.8452],
    'bengaluru_airport': [77.5946, 12.9716, 77.7068, 13.1986], 'mumbai_20km': [72.8347, 18.9220, 72.8697, 19.0896],
    'bengaluru_mysuru': [77.5946, 12.9716, 76.6552, 12.3052], 'mumbai_pune': [72.8777, 19.0760, 73.8567, 18.5204],
    'delhi_jaipur': [77.2090, 28.6139, 75.7873, 26.9124], 'delhi_bengaluru': [77.2090, 28.6139, 77.5946, 12.9716]}

# Runs on the VM as root. Prints one `state=<json>` line and never prints addresses.
PROBE = r'''
import base64, json, os, subprocess, sys, time, urllib.error, urllib.request
spec = json.loads(base64.b64decode(sys.argv[1]))
load, cores = os.getloadavg()[0], os.cpu_count()
if load > cores * 0.5:
    print('state=' + json.dumps({'refused': 'host_busy', 'load': load, 'cores': cores})); sys.exit(0)
ids = subprocess.run(['docker', 'ps', '-q', '--no-trunc', '--filter', 'label=com.docker.compose.project=maps-staging',
                      '--filter', 'label=com.docker.compose.service=valhalla'], capture_output=True, text=True).stdout.split()
cid = sorted(ids)[0]
networks = json.loads(subprocess.run(['docker', 'inspect', '-f', '{{json .NetworkSettings.Networks}}', cid], capture_output=True, text=True).stdout)
address = next(n['IPAddress'] for n in networks.values() if n.get('IPAddress'))
def memory():
    with open(f'/sys/fs/cgroup/system.slice/docker-{cid}.scope/memory.current') as f: return int(f.read())
costing = {'ignore_restrictions': False, 'ignore_oneways': False, 'ignore_access': False, 'ignore_closures': False,
           'ignore_non_vehicular_restrictions': False, 'exclude_ferries': False, 'shortest': False, 'private_access_penalty': 450, 'speed_types': [], 'use_ferry': 1.0}
def ask(pair, alternates):
    body = {'locations': [{'lon': pair[i], 'lat': pair[i + 1], 'type': 'break', 'radius': 50, 'search_cutoff': 50, 'minimum_reachability': 0} for i in (0, 2)],
            'costing': 'auto', 'units': 'kilometers', 'language': 'en-US', 'shape_format': 'polyline6', 'costing_options': {'auto': costing}, 'alternates': alternates}
    started = time.monotonic()
    try:
        with urllib.request.urlopen(urllib.request.Request(f'http://{address}:8002/route', json.dumps(body).encode(), {'Content-Type': 'application/json'}), timeout=20) as r:
            raw = r.read()
        ms = (time.monotonic() - started) * 1000
        doc = json.loads(raw)
        return {'ms': round(ms, 1), 'routes': 1 + len(doc.get('alternates', [])), 'bytes': len(raw), 'km': round(doc['trip']['summary']['length'], 1)}
    except urllib.error.HTTPError as e:
        try: code = json.loads(e.read()).get('error_code')
        except Exception: code = None
        return {'ms': round((time.monotonic() - started) * 1000, 1), 'error': e.code, 'engine_code': code}
    except Exception as e:
        return {'ms': round((time.monotonic() - started) * 1000, 1), 'error': type(e).__name__}
began, before, out, complete = time.monotonic(), memory(), {}, True
for name, pair in spec['pairs'].items():
    if time.monotonic() - began > spec['deadline']: complete = False; break
    ask(pair, 0)
    out[name] = {'0': [], '2': []}
    for _ in range(3):
        for n in (0, 2): out[name][str(n)].append(ask(pair, n))
print('state=' + json.dumps({'load': load, 'cores': cores, 'replicas': len(ids), 'memory_before': before, 'memory_after': memory(),
                             'complete': complete, 'seconds': round(time.monotonic() - began, 1), 'pairs': out}))
'''


def percentile(values, q):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))] if ordered else None


def engine():
    spec = base64.b64encode(json.dumps(dict(pairs=PAIRS, deadline=45)).encode()).decode()
    text = remote.run(remote.load_target(), f"python3 - '{spec}' <<'PY'\n{PROBE}\nPY\n", 'alternates_probe', 'engine', timeout=120, root=True)
    state = json.loads(text.split('state=', 1)[1])
    for n in ('0', '2'):
        answers = [a for pair in state.get('pairs', {}).values() for a in pair[n]]
        times = [a['ms'] for a in answers if 'error' not in a]
        state[f'alternates_{n}'] = dict(answers=len(answers), errors=len(answers) - len(times), p50_ms=percentile(times, .5), p95_ms=percentile(times, .95),
                                        slowest_ms=max(times, default=None))
    return state


def places():
    origin = 'https://' + json.loads(STAGING.read_text())['public_hostname']

    def call(path, body=None):
        request = urllib.request.Request(origin + path, json.dumps(body).encode() if body else None,
                                         {'Accept': 'application/json', 'User-Agent': 'maps-alternates-probe/1', **({'Content-Type': 'application/json'} if body else {})})
        try:
            with urllib.request.urlopen(request, timeout=20) as answer:
                return answer.status, json.loads(answer.read())
        except urllib.error.HTTPError as error:
            raw = error.read()
            try:
                return error.code, json.loads(raw)
            except ValueError:
                return error.code, {}
    caps = call('/api/v1/release/bootstrap')[1]
    graph, caps = caps['context']['services']['graph'], caps['route_capabilities']
    rows = [json.loads(line) for line in ROWS.read_text().splitlines() if line.strip()]
    chosen, codes, refused = random.Random(20261223).sample(rows, 48), collections.Counter(), []
    for a, b in zip(chosen[::2], chosen[1::2]):
        point = [{'lon': r['point'][0], 'lat': r['point'][1]} for r in (a, b)]
        status, answer = call(graph + 'directions', dict(routing_scope='country_development', locations=point, profile='car', graph_release=caps['graph_release'],
                              coverage_snapshot=caps['coverage_snapshot'], profile_gate=caps['profile_gate'], exclude_ferries=False, alternatives=False))
        code = 'OK' if status == 200 else (answer.get('error') or {}).get('code') or str(status)
        codes[code] += 1
        if code != 'OK':
            refused.append(dict(code=code, ends=[[r['category'], r['id']] for r in (a, b)]))
        time.sleep(0.25)
    return dict(pairs=24, codes=dict(codes), refused=refused)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--skip-places', action='store_true')
    args = parser.parse_args()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    record = dict(measured_at_utc=stamp, engine=engine())
    if not args.skip_places and 'refused' not in record['engine']:
        record['places'] = places()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/f'{stamp}.json').write_text(json.dumps(record, indent=1, sort_keys=True) + '\n')
    print(json.dumps(record, sort_keys=True))
    return 0 if record['engine'].get('complete') else 2


if __name__ == '__main__':
    sys.exit(main())

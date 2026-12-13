#!/usr/bin/env python3
"""Valhalla's cost per route on Oracle staging, now: a short, low-rate probe through the public path.

    python3 scripts/performance/valhalla_state.py [--routes 60] [--interval 0.2]

Sends --routes copies of the P13 short Bengaluru route, one at a time every --interval seconds, through Caddy on the
VM's loopback (the same chain the browser uses: release context → graph capabilities → directions). Reads the valhalla
container's cgroup CPU and memory before and after, and its process threads' CPU. Prints one JSON line: route latency
p50/p95, Valhalla CPU milliseconds and page faults per route, memory and per-thread CPU deltas. Evidence goes to
evidence/P13/P13-T011/valhalla-state/<stamp>.json. Read-only for the stack: no restart, no configuration change.

Written for P13-T011 O3 (run 20261213T094627Z: after a 30-minute baseline, Valhalla used about 25% more CPU per route
and kept doing so). Repeat it to see whether the state persists, and before and after any engine change.
"""
import argparse
import base64
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import remote  # noqa: E402

STAGING = ROOT/'config/deploy/oracle-staging.json'
OUT = ROOT/'evidence/P13/P13-T011/valhalla-state'
SHORT_ROUTE = [{'lon': 77.592, 'lat': 12.97}, {'lon': 77.608, 'lat': 12.97}]

# Runs on the VM as root. Prints one `state=<json>` line and never prints addresses.
PROBE = r'''
import base64, glob, json, os, socket, ssl, subprocess, sys, time, http.client
from urllib.parse import urljoin, urlsplit
spec = json.loads(base64.b64decode(sys.argv[1]))
host = spec['host']
context = ssl.create_default_context(cafile='/opt/maps/runtime/private/origin.crt')
context.verify_flags |= ssl.VERIFY_X509_PARTIAL_CHAIN
def call(path, body=None):
    c = http.client.HTTPSConnection(host, timeout=30)
    c.sock = context.wrap_socket(socket.create_connection(('127.0.0.1', 443), timeout=30), server_hostname=host)
    c.request('POST' if body else 'GET', path, json.dumps(body).encode() if body else None,
              {'Host': host, 'Accept': 'application/json', 'User-Agent': 'maps-valhalla-state/1', **({'Content-Type': 'application/json'} if body else {})})
    r = c.getresponse(); raw = r.read(); c.close()
    return r.status, raw
cid = subprocess.run(['docker', 'ps', '-q', '--no-trunc', '--filter', 'label=com.docker.compose.project=maps-staging',
                      '--filter', 'label=com.docker.compose.service=valhalla'], capture_output=True, text=True).stdout.split()[0]
cg = f'/sys/fs/cgroup/system.slice/docker-{cid}.scope'
pid = int(subprocess.run(['docker', 'inspect', '-f', '{{.State.Pid}}', cid], capture_output=True, text=True).stdout)
tick = os.sysconf('SC_CLK_TCK')
def snapshot():
    cpu = dict(line.split() for line in open(f'{cg}/cpu.stat'))
    mem = dict(line.split() for line in open(f'{cg}/memory.stat'))
    threads = {}
    for task in glob.glob(f'/proc/{pid}/task/*'):
        try:
            fields = open(f'{task}/stat').read().rsplit(')', 1)[1].split()
            threads[task.rsplit('/', 1)[1]] = (int(fields[11]) + int(fields[12])) * 1000 // tick
        except OSError:
            pass
    status = dict(line.split(':', 1) for line in open(f'/proc/{pid}/status'))
    return dict(usage_usec=int(cpu['usage_usec']), pgfault=int(mem['pgfault']), anon=int(mem['anon']), rss_kb=int(status['VmRSS'].split()[0]), threads=threads,
                started=subprocess.run(['docker', 'inspect', '-f', '{{.State.StartedAt}} {{.RestartCount}}', cid], capture_output=True, text=True).stdout.strip())
status, raw = call('/api/v1/release/v1/context'); assert status == 200, ('context', status)
graph = urlsplit(urljoin('https://' + host + '/api/v1/release/', json.loads(raw)['services']['graph'])).path
status, raw = call(graph + 'capabilities'); assert status == 200, ('capabilities', status)
cap = json.loads(raw)
body = dict(locations=spec['route'], profile='car', graph_release=cap['graph_release'], coverage_snapshot=cap['coverage_snapshot'],
            profile_gate=cap['profile_gate'], exclude_ferries=True, alternatives=False, routing_scope='country_development')
primed = None
for pair in spec['prime']:  # optional routes sent before measuring, to reproduce an engine state
    primed = call(graph + 'directions', dict(body, locations=[dict(lon=pair[0], lat=pair[1]), dict(lon=pair[2], lat=pair[3])]))[0]
before, latencies, failures = snapshot(), [], 0
started = time.monotonic()
for k in range(spec['routes']):
    target = started + k * spec['interval']
    time.sleep(max(0, target - time.monotonic()))
    t = time.monotonic(); status, _ = call(graph + 'directions', body); latencies.append((time.monotonic() - t) * 1000)
    failures += status != 200
after = snapshot()
tunables = next((item.split(b'=', 1)[1].decode() for item in open(f'/proc/{pid}/environ', 'rb').read().split(b'\0') if item.startswith(b'GLIBC_TUNABLES=')), None)
latencies.sort()
pick = lambda q: round(latencies[min(len(latencies) - 1, int(len(latencies) * q))], 1)
threads = sorted(((after['threads'].get(t, 0) - before['threads'].get(t, 0)) for t in after['threads']), reverse=True)
print('state=' + json.dumps(dict(routes=spec['routes'], failures=failures, primed_status=primed, p50_ms=pick(.5), p95_ms=pick(.95),
      valhalla_cpu_ms_per_route=round((after['usage_usec'] - before['usage_usec']) / 1000 / spec['routes'], 2),
      page_faults_per_route=round((after['pgfault'] - before['pgfault']) / spec['routes'], 1),
      thread_cpu_ms=[t for t in threads if t], anon_before=before['anon'], anon_after=after['anon'], rss_kb=after['rss_kb'],
      container=after['started'], restarted=before['started'] != after['started'], glibc_tunables=tunables)))
'''


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--routes', type=int, default=60)
    parser.add_argument('--interval', type=float, default=0.2)
    parser.add_argument('--prime', action='append', default=[], metavar='LON,LAT,LON,LAT',
                        help='a route sent once before measuring (repeatable), such as a long national route')
    parser.add_argument('--label', default='', help='a short note stored with the result, such as "after idle"')
    args = parser.parse_args(argv)
    if not 1 <= args.routes <= 600 or not 0.05 <= args.interval <= 10:
        parser.error('routes 1–600, interval 0.05–10 s')
    try:
        prime = [[float(x) for x in item.split(',')] for item in args.prime]
    except ValueError:
        parser.error('--prime takes LON,LAT,LON,LAT')
    if any(len(pair) != 4 for pair in prime):
        parser.error('--prime takes LON,LAT,LON,LAT')
    spec = base64.b64encode(json.dumps(dict(host=json.loads(STAGING.read_text())['public_hostname'], route=SHORT_ROUTE,
                                            routes=args.routes, interval=args.interval, prime=prime)).encode()).decode()
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    text = remote.run(remote.load_target(), f"python3 - '{spec}' <<'PY'\n{PROBE}\nPY\n", 'valhalla_state', 'probe',
                      timeout=args.routes * args.interval + 300, root=True)
    state = dict(json.loads(text.split('state=', 1)[1]), measured_at_utc=stamp, label=args.label, interval_seconds=args.interval, prime=prime)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/f'{stamp}.json').write_text(json.dumps(state, indent=2, sort_keys=True) + '\n')
    print(json.dumps(state, sort_keys=True))
    return 0 if state['failures'] == 0 else 2


if __name__ == '__main__':
    sys.exit(main())

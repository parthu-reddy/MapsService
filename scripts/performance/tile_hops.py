#!/usr/bin/env python3
"""Save a P14-T006 run's tile time records (TELEMETRY.md, "Tile hop times") beside its evidence as hops.jsonl.

    python3 scripts/performance/tile_hops.py RUN            # collect hops.jsonl
    python3 scripts/performance/tile_hops.py RUN --waits    # from the saved files: hop times and CPU waiting

Reads the proxy and public containers' logs for the run's window over ssh, read-only, and keeps only the two timing records:
one object per window, end_s in seconds from the run's start. Run it before the next deploy, which replaces the containers
and their logs. Exit 1 when either service has no record in the window.
"""
import argparse
import datetime
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT/'evidence/P14/P14-T006/generator-runs'
FIELDS = ('count', 'p50_ms', 'p95_ms', 'max_ms', 'upstream_count', 'upstream_p50_ms', 'upstream_p95_ms', 'upstream_max_ms', 'window_ms')
MESSAGES = {'proxy': 'proxy tile time', 'public': 'public tile time'}
STEPS_SECONDS = 1350  # the 30 s warm-up and the 1,320 s of steps


def epoch(stamp):
    """Docker's RFC 3339 stamp, which has nanoseconds, as seconds since 1970."""
    whole, _, rest = stamp.rstrip('Z').partition('.')
    return datetime.datetime.fromisoformat(whole+'+00:00').timestamp()+float('0.'+(rest or '0'))


def parse(service, text, start):
    """The service's timing records in `docker logs --timestamps` output. The proxy logs JSON, public key=value text."""
    rows = []
    for line in text.splitlines():
        stamp, _, body = line.partition(' ')
        if MESSAGES[service] not in body:
            continue
        values = json.loads(body) if service == 'proxy' else {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)(?=\s|$)', body)}
        rows.append(dict(service=service, end_s=round(epoch(stamp)-start, 3), **{k: values[k] for k in FIELDS if k in values}))
    return rows


def script(service, start):
    """The remote command: every container of the service, only its timing records, from the start to a minute after."""
    begin, end = int(start), int(start)+STEPS_SECONDS+60
    return (f"set -e; found=$(docker ps --filter name=maps-staging-{service}- --format '{{{{.Names}}}}'); [ -n \"$found\" ]; for c in $found; do "
            f"docker logs --timestamps --since {begin} --until {end} \"$c\" 2>&1 | {{ grep -F '{MESSAGES[service]}' || true; }}; done")


def at_1x(second):
    return 30 <= second < 330 or 870 <= second < 1350


def waiting(lines, start):
    """(second, host busy 0-1, {'host' or service or 'generator': ms per second waiting for a CPU}) between samples at 1x.
    A service with a missing reading is left out of that interval; the generator is the sum of its shards."""
    samples, names, out = [], {}, []
    for line in lines:
        part = line.split()
        if not part:
            continue
        if part[0] == 't':
            samples.append(dict(t=float(part[1])-start, stall={}))
        elif part[0] == 'cpu':
            samples[-1]['cpu'] = [int(v) for v in part[1:9]]
        elif part[0] == 'p' and part[1].isdigit():
            samples[-1]['stall']['host'] = int(part[1])
        elif part[0] == 'n':
            names[part[1]] = 'generator' if 'p14-gen' in part[2] else re.sub(r'^/?maps-staging-|-\d+$', '', part[2])
        elif part[0] == 'c':
            found = re.search(r'stall_usec=(\d+)', line)
            samples[-1]['stall'][part[1]] = int(found[1]) if found else None
    names['host'] = 'host'
    for a, b in zip(samples, samples[1:]):
        if not at_1x(a['t']) or 'cpu' not in a or 'cpu' not in b:
            continue
        spent, seconds, waits, unknown = [y-x for x, y in zip(a['cpu'], b['cpu'])], b['t']-a['t'], defaultdict(float), set()
        for key, after in b['stall'].items():
            before, name = a['stall'].get(key), names.get(key, 'other')
            if after is None or before is None:
                unknown.add(name)
            else:
                waits[name] += (after-before)/1e3/seconds
        out.append((a['t'], 1-(spent[3]+spent[4])/sum(spent), {k: v for k, v in waits.items() if k not in unknown}))
    return out


def summary(rows, intervals):
    """Hop times by quarter of the proxy's p95, and mean CPU waiting by how busy the host was."""
    mean = lambda values: round(sum(values)/len(values), 1) if values else None  # noqa: E731
    held = {s: [r for r in rows if r['service'] == s and at_1x(r['end_s']-5)] for s in MESSAGES}
    pairs = sorted(((p, min(held['public'], key=lambda q: abs(q['end_s']-p['end_s']))) for p in held['proxy']), key=lambda x: x[0]['p95_ms'])
    quarter = len(pairs)//4
    hops = {name: dict(proxy_p95_ms=mean([p['p95_ms'] for p, _ in part]), public_p95_ms=mean([q['p95_ms'] for _, q in part]),
                       martin_p95_ms=mean([q['upstream_p95_ms'] for _, q in part]))
            for name, part in (('fastest_quarter', pairs[:quarter]), ('slowest_quarter', pairs[-quarter:]), ('all', pairs))}
    waits = {}
    for name, low, high in (('under_70', 0, .7), ('70_80', .7, .8), ('80_90', .8, .9), ('90_up', .9, 1.01)):
        inside = [w for _, busy, w in intervals if low <= busy < high]
        waits[name] = dict(intervals=len(inside), **{k: mean([w[k] for w in inside if k in w]) for k in sorted({k for w in inside for k in w})})
    return dict(hops=hops, cpu_wait_ms_per_s_by_host_busy=waits)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('run')
    parser.add_argument('--waits', action='store_true', help='analyse the saved files; no server access')
    args = parser.parse_args()
    folder = RUNS/args.run
    if args.waits:
        start = json.loads((folder/'report.json').read_text())['start_at_epoch_ms']/1000
        rows = [json.loads(line) for line in (folder/'hops.jsonl').read_text().splitlines()]
        with gzip.open(folder/'stress-samples.txt.gz', 'rt') as handle:
            print(json.dumps(summary(rows, waiting(handle, start)), indent=1))
        return 0
    sys.path.insert(0, str(ROOT/'scripts/deploy'))
    import remote
    start, target = json.loads((folder/'report.json').read_text())['start_at_epoch_ms']/1000, remote.load_target()
    rows = {s: parse(s, remote.run(target, script(s, start), 'tile_hops', s, root=True), start) for s in MESSAGES}
    (folder/'hops.jsonl').write_text(''.join(json.dumps(r)+'\n' for s in rows for r in rows[s]))
    print(json.dumps({s: len(r) for s, r in rows.items()}))
    return 0 if all(rows.values()) else 1


if __name__ == '__main__':
    sys.exit(main())

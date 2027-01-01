#!/usr/bin/env python3
"""Compare the CPU and latency of two P14-T006 runs, window by window, from their committed samples.

    python3 scripts/performance/compare_runs.py RUN_A RUN_B

CPU is cores used (cgroup usage_usec per container, /proc/stat for the host), so a slower run can be traced to the
service that spends more, or to the host (steal). Latency is the report's own per-step percentiles.
"""
import gzip
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

RUNS = Path(__file__).resolve().parents[2]/'evidence/P14/P14-T006/generator-runs'
WINDOWS = {'baseline': (30, 330), 'hold': (570, 750), 'recovered': (870, 1350)}
TICKS = 100


def samples(text):
    """(time, {'host': /proc/stat cpu fields, 'services': {service: {container: usage_usec}}}) per sample."""
    out, names = [], {}
    for line in text.splitlines():
        part = line.split()
        if not part:
            continue
        if part[0] == 't':
            out.append((float(part[1]), {'host': None, 'services': defaultdict(dict)}))
        elif part[0] == 'cpu' and out:
            out[-1][1]['host'] = [int(v) for v in part[1:9]]
        elif part[0] == 'n':
            names[part[1]] = re.sub(r'^/?maps-staging-|-\d+$', '', part[2])
        elif part[0] == 'c' and out and part[1] in names:
            usage = re.search(r'usage_usec=(\d+)', line)
            if usage:
                out[-1][1]['services'][names[part[1]]][part[1]] = int(usage.group(1))
    return out


def cores(rows, start, span):
    """Mean cores per service and per host state between the first and last sample of the window."""
    inside = [(t, s) for t, s in rows if start+span[0] <= t <= start+span[1] and s['host']]
    if len(inside) < 2:
        return {}
    seconds = inside[-1][0]-inside[0][0]
    first, last = inside[0][1], inside[-1][1]
    delta = [(b-a)/TICKS/seconds for a, b in zip(first['host'], last['host'])]
    user, nice, system, _, iowait, irq, softirq, steal = delta
    out = {'host:user': user+nice, 'host:system': system, 'host:irq': irq+softirq, 'host:iowait': iowait, 'host:steal': steal}
    # A container that appears or goes inside the window (an added replica) is counted over the samples that hold it.
    seen = defaultdict(list)
    for _, sample in inside:
        for service, containers in sample['services'].items():
            for container, usage in containers.items():
                seen[service, container].append(usage)
    for (service, _), values in seen.items():
        out[service] = out.get(service, 0)+(values[-1]-values[0])/1e6/seconds
    return out


def load(run):
    folder = RUNS/run
    report = json.loads((folder/'report.json').read_text())
    with gzip.open(folder/'stress-samples.txt.gz', 'rt') as handle:
        rows = samples(handle.read())
    start = report['start_at_epoch_ms']/1000
    return {name: cores(rows, start, span) for name, span in WINDOWS.items()}


def main(a, b):
    left, right = load(a), load(b)
    for window in WINDOWS:
        print(f'== {window}: cores  {a}  {b}  change')
        keys = sorted(set(left[window]) | set(right[window]), key=lambda k: -abs(right[window].get(k, 0)-left[window].get(k, 0)))
        for key in keys:
            x, y = left[window].get(key, 0), right[window].get(key, 0)
            if max(x, y) >= 0.02:
                print(f'{key:14} {x:6.2f} {y:6.2f} {y-x:+6.2f}')


if __name__ == '__main__':
    main(*sys.argv[1:])

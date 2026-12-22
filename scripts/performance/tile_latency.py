#!/usr/bin/env python3
"""Per-minute map latency of a P14-T006 run and what the slow minutes are made of, from the run's committed files.

    python3 -I scripts/performance/tile_latency.py RUN [--runs DIR] [--json OUT]

Read-only and standard library only. Exit 0 when every 1x minute after the warm-up meets the map target (p95 <= 100 ms),
1 when one does not, 2 when the evidence cannot be judged. Minutes: five baseline and eight recovered (record.py's).
"""
import argparse
import bisect
import gzip
import json
import math
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

TARGET_MS, CORES, SHARDS = 100, 4, 10
MINUTES = [*range(30, 330, 60), *range(870, 1350, 60)]
SERVICES = ('gateway', 'proxy', 'public', 'martin', 'valhalla', 'nominatim')
TILES_PER_MINUTE = 12000


def p95(values):
    ordered = sorted(values)
    return ordered[math.ceil(len(ordered)*.95)-1]


def at_1x(second):
    return 30 <= second < 330 or 870 <= second < 1350


def tiles(folder, captured):
    """(scheduled s, offered ms, dispatch lag, verification ms, gzip bytes, decoded bytes, case) per answered map offer at 1x.
    captured: the report's decoded sizes by case. Runs from before MapTileLatency Phase 2 hold the size in each row instead.
    A size neither holds is None, never 0."""
    out, unanswered = [], 0
    for shard in range(SHARDS):
        with gzip.open(folder/f'stress-{shard}-responses.jsonl.gz', 'rt') as handle:
            for line in handle:
                if '"endpoint":"map"' not in line:
                    continue
                r = json.loads(line)
                if not at_1x(r['scheduled_ms']/1000):
                    continue
                if r.get('offered_elapsed_ms') is None or r.get('status') != 200:
                    unanswered += 1
                    continue
                out.append((r['scheduled_ms']/1000, r['offered_elapsed_ms'], r['dispatch_lag_ms'], r.get('verification_ms') or 0,
                            r['bytes'], captured[r['case']] if captured else r.get('decoded_bytes'), r['case']))
    return out, unanswered


def intervals(folder, start):
    """(second, length, host busy 0-1, {service or 'generator': cores}) between consecutive samples."""
    out, names, now, before = [], {}, None, None

    def close():
        if not before or not now or 'cpu' not in now or 'cpu' not in before:
            return
        seconds = now['t']-before['t']
        spent = [b-a for a, b in zip(before['cpu'], now['cpu'])]
        cores = defaultdict(float)
        for key, usage in now['usage'].items():
            if key in before['usage']:
                name = names[key]
                cores['generator' if 'p14-gen' in name else re.sub(r'^/?maps-staging-|-\d+$', '', name)] += (usage-before['usage'][key])/1e6/seconds
        out.append((before['t']-start, seconds, 1-(spent[3]+spent[4])/sum(spent), dict(cores)))
    with gzip.open(folder/'stress-samples.txt.gz', 'rt') as handle:
        for line in handle:
            part = line.split()
            if not part:
                continue
            if part[0] == 't':
                close()
                before, now = now, {'t': float(part[1]), 'usage': {}}
            elif part[0] == 'cpu':
                now['cpu'] = [int(v) for v in part[1:9]]
            elif part[0] == 'n':
                names[part[1]] = part[2]
            elif part[0] == 'c' and part[1] in names:
                now['usage'][part[1]] = int(re.search(r'usage_usec=(\d+)', line)[1])
    close()
    return out


def slope(x, y):
    mx, my = sum(x)/len(x), sum(y)/len(y)
    return sum((a-mx)*(b-my) for a, b in zip(x, y))/sum((a-mx)**2 for a in x)


def judge(folder, seed=1, draws=300):
    rng = random.Random(seed)
    report = json.loads((folder/'report.json').read_text())
    start = report['start_at_epoch_ms']/1000
    rows, unanswered = tiles(folder, (report.get('readiness') or {}).get('tile_decoded_bytes'))
    samples = [s for s in intervals(folder, start) if at_1x(s[0])]
    minutes = {}
    for a in MINUTES:
        inside = [r for r in rows if a <= r[0] < a+60]
        if len(inside) < .99*TILES_PER_MINUTE:
            raise ValueError(f'minute {a}: {len(inside)} answered tiles')
        minutes[a] = dict(offered=p95([r[1] for r in inside]), without_verification=p95([r[1]-r[3] for r in inside]),
                          without_verification_and_lag=p95([r[1]-r[3]-r[2] for r in inside]))
    begins, held = [s[0] for s in samples], defaultdict(list)
    for r in rows:
        k = bisect.bisect_right(begins, r[0])-1
        if k >= 0 and r[0] < begins[k]+samples[k][1]:
            held[k].append(r)
    # Warm intervals only: a cold gateway spends extra CPU for reasons of its own (Phase 3).
    warm = [k for k in held if samples[k][0] >= 870]
    if len(warm) < 300:
        raise ValueError(f'{len(warm)} per-second samples in the recovered window')
    mb = {k: sum(r[4] for r in held[k])/1e6/samples[k][1] for k in warm}
    misses = sum(r[1] > TARGET_MS for k in warm for r in held[k])
    classes = {}
    for name, low, high in (('under_70', 0, .7), ('70_80', .7, .8), ('80_90', .8, .9), ('90_up', .9, 1.01)):
        keys = [k for k in warm if low <= samples[k][2] < high]
        seconds = sum(samples[k][1] for k in keys) or 1
        inside = [r[1] for k in keys for r in held[k]]
        classes[name] = dict(intervals=len(keys), share_of_misses=round(sum(v > TARGET_MS for v in inside)/max(1, misses), 2),
                             p95_ms=round(p95(inside), 1) if inside else None, tile_mb_per_s=round(sum(mb[k]*samples[k][1] for k in keys)/seconds, 1),
                             cores={n: round(sum(samples[k][3].get(n, 0)*samples[k][1] for k in keys)/seconds, 2) for n in ('generator', *SERVICES)})
    x = [mb[k] for k in warm]
    per_mb = dict(host=round(slope(x, [CORES*samples[k][2] for k in warm]), 4),
                  **{n: round(slope(x, [samples[k][3].get(n, 0) for k in warm]), 4) for n in ('generator', *SERVICES)})
    # Generator checking cost, as CPU per decoded MB, read where it was least preempted (5th percentile of big tiles).
    # Unavailable when a tile's decoded size is unknown or no tile is big.
    sized = all(r[5] is not None for k in warm for r in held[k])
    big = sorted(r[3]/(r[5]/1e6) for k in warm for r in held[k] if r[5] > 3e5) if sized else []
    check_ms = big[len(big)//20] if big else None
    if big:
        decoded = {k: sum(r[5] for r in held[k])/1e6/samples[k][1] for k in warm}

    # Minutes redrawn from the run's own seconds, with host busy lowered by `less(k)`: each second borrows the latencies
    # of the 12 seconds whose busy is nearest. An estimate: it assumes latency follows host busy and nothing else.
    order = sorted(warm, key=lambda k: samples[k][2])
    busy = [samples[k][2] for k in order]

    def risk(less):
        failed = 0
        for _ in range(draws):
            values = []
            for _ in range(52):
                k = rng.choice(order)
                near = max(0, min(bisect.bisect_left(busy, samples[k][2]-less(k))-6, len(order)-12))
                values += [r[1] for r in held[order[near+rng.randrange(12)]]]
            failed += p95(values) > TARGET_MS
        return round(failed/draws, 3)
    recovered = [r[1] for r in rows if r[0] >= 870]
    return dict(run=folder.name, target_p95_ms=TARGET_MS, unanswered_1x=unanswered,
                minute_p95_ms={a: {k: round(v, 1) for k, v in m.items()} for a, m in minutes.items()},
                minutes_over_target=[a for a, m in minutes.items() if m['offered'] > TARGET_MS],
                minutes_over_without_generator_time=[a for a, m in minutes.items() if m['without_verification_and_lag'] > TARGET_MS],
                recovered_window_p95_ms=round(p95(recovered), 1), by_host_busy=classes, cores_per_tile_mb_s=per_mb,
                generator_check=dict(ms_per_decoded_mb=round(check_ms, 2), mean_cores=round(check_ms*sum(decoded.values())/len(decoded)/1000, 2)) if big else 'unavailable',
                minute_miss_risk=dict(as_run=risk(lambda k: 0), without_generator_check=risk(lambda k: check_ms*decoded[k]/1000/CORES) if big else 'unavailable',
                                      busy_less_0_2_core=risk(lambda k: .2/CORES)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--runs', type=Path, default=Path('evidence/P14/P14-T006/generator-runs'))
    parser.add_argument('--json', type=Path)
    a = parser.parse_args()
    try:
        out = judge(a.runs/a.run)
    except (OSError, KeyError, IndexError, ValueError, TypeError) as cause:
        print(json.dumps(dict(run=a.run, error=type(cause).__name__, detail=str(cause)[:200])))
        return 2
    text = json.dumps(out, indent=1)
    print(text)
    if a.json:
        a.json.write_text(text+'\n')
    return 1 if out['minutes_over_target'] else 0


if __name__ == '__main__':
    sys.exit(main())

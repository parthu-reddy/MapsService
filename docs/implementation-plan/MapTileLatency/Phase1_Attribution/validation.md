# Phase 1 validation

Run from the repository root. Every check prints its numbers and exits non-zero on failure.

## V1. The tool reproduces the recorded runs

Save as `scripts/performance/tile_latency.py`. This exact text was run on the five runs on 22 December 2026, about 15 s for all five in parallel.

```python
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
```

Then check it against the known answers. All five runs must be judged as failing (exit 1), with exactly these minutes:

```python
import json, subprocess, sys
KNOWN = {
    '20261220T134347Z': ([30, 90, 210, 270, 870, 930, 990, 1050, 1110, 1170, 1230, 1290], 128.6),
    '20261221T003557Z': ([150, 210, 270, 930, 990, 1050, 1110], 102.9),
    '20261221T010755Z': ([270, 870, 930, 1110, 1230], 92.1),
    '20261221T073448Z': ([90, 270, 870], 94.6),
    '20261222T011433Z': ([30, 90, 210, 990, 1110], 93.4)}
running = {run: subprocess.Popen([sys.executable, '-I', 'scripts/performance/tile_latency.py', run], stdout=subprocess.PIPE, text=True) for run in KNOWN}
bad = []
for run, (minutes, whole) in KNOWN.items():
    out = json.loads(running[run].communicate()[0])
    ok = running[run].returncode == 1 and out['minutes_over_target'] == minutes and out['recovered_window_p95_ms'] == whole \
        and .025 <= out['cores_per_tile_mb_s']['generator'] <= .031
    print(run, 'ok' if ok else 'MISMATCH', out['minutes_over_target'], out['recovered_window_p95_ms'])
    bad += [] if ok else [run]
sys.exit(bool(bad))
```

## V2. The hop records are tested, and the tests can fail

- `go test -json -race ./internal/publicmaps/...` and the same in `proxy/`, both with the pinned toolchain. A script counts the named tests from the
  JSON: each new test must be present and passed, none skipped.
- New assertions, in the existing gate tests:
  - a window with known durations reports the right count, p50, p95 and maximum;
  - a window without traffic writes nothing;
  - no field holds a path or an address.
- Planted defects in the two `admission_mutations.json` files, each of which must make a test fail: the timer starts after the queue; the Martin time
  includes the client write; the window never resets.

## V3. The run's hop records are complete and make sense

Input: `hops.jsonl`, one object per window: `{"service": "proxy"|"public", "end_s", "count", "p95_ms", "upstream_p95_ms"}`. `end_s` is seconds from
the run's start.

```python
import json, sys
rows = [json.loads(line) for line in open(sys.argv[1])]
judged = {s: [r for r in rows if r['service'] == s and (40 <= r['end_s'] <= 330 or 880 <= r['end_s'] <= 1350)] for s in ('proxy', 'public')}
count = {s: sum(r['count'] for r in v) for s, v in judged.items()}
weighted = {s: sum(r['p95_ms']*r['count'] for r in v)/max(1, count[s]) for s, v in judged.items()}
checks = {
    'windows_cover_95_percent': all(len(v) >= .95*76 for v in judged.values()),
    'counts_agree_within_2_percent': bool(count['proxy']) and abs(count['proxy']-count['public']) <= .02*count['proxy'],
    'proxy_time_contains_public_time': weighted['proxy'] >= weighted['public'] > 0,
    'public_time_contains_martin_time': bool(judged['public']) and all(r['upstream_p95_ms'] <= r['p95_ms'] for r in judged['public'])}
print(json.dumps(dict(checks=checks, count=count, weighted_p95_ms=weighted), indent=1))
sys.exit(not all(checks.values()))
```

The measurement must stay cheap: `compare_runs.py 20261221T073448Z NEW_RUN` may show at most +0.02 cores for `proxy` and for `public` in the
`recovered` window.

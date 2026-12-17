#!/usr/bin/env python3
"""Phase 2 calibration facts for one bounded P14-T007 run: Phase2_Calibration/validation.md items 1-4 judged, and the
measurements S13 records (evidence size, host busy, database bytes per acknowledged write, generator memory).

    python3 execution/maps-priority/p14-t007-oracle/calibrate.py <run id>

Prints one JSON object; exits 1 when an item fails. Item 5 is record.py RUN --check --scaled; item 6 is a decision.
"""
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUNS = ROOT/'evidence/P14/P14-T007/generator-runs'
SOAK_SECONDS, WARMUP, SHARDS, LIMIT = 28800, 30, 6, 256 << 20
MIB = 1 << 20


def median(values):
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def theil_sen(points):
    return median([(b[1] - a[1]) / (b[0] - a[0]) for i, a in enumerate(points) for b in points[i + 1:]])


def facts(run):
    folder = RUNS/run
    report = json.loads((folder/'report.json').read_text())
    stage = report['stage']
    start = report['stages'][stage]['start_epoch']
    total = report['seconds'] + WARMUP
    w0, w1 = start + WARMUP, start + total
    names, t, memory, busy, previous = {}, None, {}, [], None
    for line in gzip.decompress((folder/f'{stage}-samples.txt.gz').read_bytes()).decode().splitlines():
        if line.startswith('t '):
            t = float(line[2:])
        elif line.startswith('n '):
            _, cid, name = line.split()
            names[cid] = name
        elif line.startswith('c ') and w0 <= t <= w1:
            parts = line.split()
            kv = dict(x.split('=', 1) for x in parts[2:])
            name = names.get(parts[1], '')
            if '-gen-' in name:
                memory.setdefault(name.rsplit('-', 1)[1], []).append((t - w0, int(kv['current']) - int(kv['file'])))
        elif line.startswith('cpu ') and w0 <= t <= w1:
            v = [int(x) for x in line.split()[1:]]
            now = (v[3] + v[4], sum(v))
            if previous:
                busy.append(1 - (now[0] - previous[0]) / (now[1] - previous[1]))
            previous = now
    generators = {}
    for shard, points in sorted(memory.items()):
        minutes = [(lo + 30, median([v for x, v in points if lo <= x < lo + 60])) for lo in range(150, int(total - WARMUP) - 59, 60)]
        slope = theil_sen(minutes)
        generators[shard] = dict(peak_mib=round(max(v for _, v in points) / MIB, 1), slope_mib_per_h=round(slope * 3600 / MIB, 1),
                                 projected_mib=round((minutes[-1][1] + slope * (SOAK_SECONDS + WARMUP - minutes[-1][0])) / MIB, 1))
    slow = [json.loads(x) for x in gzip.decompress((folder/f'{stage}-soak-samples.jsonl.gz').read_bytes()).splitlines() if x.strip()]
    inside = [s for s in slow if w0 <= s['t'] <= w1 and s.get('database')]
    endpoints = report['stages'][stage]['endpoints']
    acknowledged = sum(endpoints[n]['correct'] for n in ('area_create', 'area_update', 'note_create') if n in endpoints)
    db_growth = inside[-1]['database']['db_bytes'] - inside[0]['database']['db_bytes']
    rows = report['stages'][stage]['offered']
    gz = sum((folder/f'{stage}-{k}-responses.jsonl.gz').stat().st_size for k in range(SHARDS))
    raw = sum(1 for _ in gzip.open(folder/f'{stage}-0-responses.jsonl.gz', 'rb'))  # rows of shard 0
    raw_bytes = sum(len(x) for x in gzip.open(folder/f'{stage}-0-responses.jsonl.gz', 'rb'))
    soak_rows = 220 * (SOAK_SECONDS + WARMUP)
    acl, back, samples = report.get('acl') or {}, report.get('readback') or {}, report.get('soak_samples') or {}
    results = [json.loads((folder/f'{stage}-{k}-load-result.json').read_text() or 'null') or {} for k in range(SHARDS)]
    expected_acl = sum(len(range(60000 + 10000 * k, total * 1000, 60000)) for k in range(SHARDS))
    items = {
        '1_report': stage == 'bounded' and report['seconds'] == 1200 and report.get('errors') == [] and report.get('cleanup') == 'removed'
        and report.get('interrupted') == [dict(detail=None, error_kind='ControllerStopped', stage=stage)] and all(report['assertions'].values()),
        '2_slow_samples': samples.get('in_window', 0) >= 19 and samples.get('max_gap_s', 999) <= 180 and samples.get('errors') == 0,
        '3_acl_and_readback': acl.get('rows') == acl.get('expected') == acl.get('correct') == expected_acl and back.get('lost') == 0 and back.get('complete') is True,
        '4_generator_memory': len(generators) == SHARDS and all(g['peak_mib'] < 0.6 * LIMIT / MIB for g in generators.values()) and
        all(0 < (r.get('heap') or {}).get('size_limit_bytes', 0) <= (128 + 64) * MIB for r in results) and report['assertions'].get('generator_heap_capped') is True,
    }
    for k, r in enumerate(results):
        generators.setdefault(str(k), {})['heap_size_limit_mib'] = round((r.get('heap') or {}).get('size_limit_bytes', 0) / MIB, 1)
    return dict(run=run, items=items, passed=all(items.values()), generators=generators,
                host_busy=dict(p50=round(median(busy), 2), p95=round(sorted(busy)[int(.95 * len(busy))], 2), max=round(max(busy), 2)),
                database=dict(growth_bytes=db_growth, acknowledged_writes=acknowledged, bytes_per_write=round(db_growth / acknowledged, 1),
                              wal_first=inside[0]['database']['wal_bytes'], wal_last=inside[-1]['database']['wal_bytes']),
                evidence=dict(rows=rows, gzip_bytes=gz, gzip_bytes_per_row=round(gz / rows, 1), raw_bytes_per_row=round(raw_bytes / raw, 1),
                              soak_rows=soak_rows, soak_raw_gb=round(soak_rows * raw_bytes / raw / 1e9, 2), soak_gzip_gb=round(soak_rows * gz / rows / 1e9, 2)),
                slow_sampler=dict(samples, max_elapsed_ms=max(s['elapsed_ms'] for s in slow), services=len(inside[0]['containers'])),
                acl=dict(acl, formula=expected_acl), readback=back)


if __name__ == '__main__':
    out = facts(sys.argv[1])
    print(json.dumps(out, indent=2))
    sys.exit(0 if out['passed'] else 1)

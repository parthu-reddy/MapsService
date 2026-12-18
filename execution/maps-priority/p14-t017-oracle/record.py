#!/usr/bin/env python3
"""Record the P14-T017 cache drill of record (Phase 3): passed or failed, never hidden.

    python3 execution/maps-priority/p14-t017-oracle/record.py <run id> [--check]
    python3 execution/maps-priority/p14-t017-oracle/record.py <run id> --check --scaled   # calibration dry run (Phase 2)

Re-derives every gate of Phase3_Drill/validation.md from the run's raw files, not from the controller's summary: the cache
drill's lines, each shard's burst rows, ACL probes and read-back, the streamed response rows, the safety guard's lines and
the Cloudflare check. Every bound is restated here and was fixed in validation.md before the run (CP-117); the report
carries that file's SHA-256 and the recorder refuses a run whose validation.md changed since.

Writes evidence/P14/P14-T017/{cache-stampede-drill.json, manifest.json}. `--check` writes nothing. `--scaled` judges a
bounded run (its drills scaled with its window) and never records. The ledger, STATE and checklist are updated by the
session that records, from the printed verdict.
"""
import gzip
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SID = 'P14-T017'
PLAN = Path('execution/maps-priority/p14-t017-oracle')
VALIDATION = PLAN/'Phase3_Drill/validation.md'
RUNS = Path('evidence/P14/P14-T017/generator-runs')
EVIDENCE = Path('evidence/P14/P14-T017')
BUDGETS_FILE = 'config/contracts/workloads.v1.json'

# ---- restated bounds (Phase3_Drill/validation.md)
STAGE, SECONDS, WARMUP_S, SHARDS = 'drill', 1500, 30, 6
FRACTIONS = (0.2, 7 / 15, 11 / 15)
BURST = dict(map=20, postal=20, search=20, route=20, area_get=0)   # K10: the user declined the private burst (18 Dec 2026)
RETRIES = 3
DROP_LATE_MS_MAX = 1000                    # gate 1: the drop starts within 1 s of its plan
CACHED_AFTER_FRACTION_MAX = 0.5            # gate 1: the page cache really emptied
EXPLICIT = (429, 503)                      # gates 2, 3: an explicit shed is one of these with a refusal code
READINGS_MIN = 120                         # gate 4: one database reading a second over the 130 s around each drill
RESERVED_CONNECTIONS = 3                   # gate 4: PostgreSQL's superuser_reserved_connections default
LEAD_S, IMPACT_S = 15, 120                 # gates 5, 6: from the drop, 15 s before each burst, to 120 s after it; the rest is judged steady
LATENCY_MIN_SAMPLES = 20                   # gate 6: an endpoint's p95 is judged with at least 20 samples in the window
ERROR_FRACTION_MAX_EXCLUSIVE = 0.005       # gates 5, 6: production-workload.v1.json, tiles and dynamic separately
ACL_ASSESSED_MIN = 0.5                     # gate 7: at least half the probes in each impact window got their expected answer
ACL_EXPECT = dict(acl_area_get_foreign=(404, 'NOT_FOUND'), acl_note_get_foreign=(404, 'NOT_FOUND'), acl_area_put_foreign=(404, 'NOT_FOUND'),
                  acl_area_get_anonymous=(401, None))
TARGET_OF = dict(map='dynamic_public_mvt', postal_neighbours='postal_neighbours', route_short='short_route', route_long='long_route',
                 search_text='forward_geocode', search_poi='forward_geocode', search_reverse='reverse_geocode',
                 **{e: 'area_metadata' for e in ('area_get', 'area_list', 'note_get', 'area_create', 'area_update', 'note_create')})


def instants(seconds):
    return [(WARMUP_S + math.floor(f * seconds + 0.5)) * 1000 for f in FRACTIONS]


def sha_file(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def p95(values):
    ordered = sorted(values)
    return ordered[max(1, math.ceil(.95 * len(ordered))) - 1] if ordered else None


def jsonl_gz(path):
    with gzip.open(path, 'rb') as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


def explicit(row):
    return row.get('status') in EXPLICIT and bool(row.get('refusal_code'))


# ---------------------------------------------------------------- gates
def judge_drops(lines, start_ms, at):
    """Gate 1 for every drill."""
    drops = {x['drill']: x for x in lines if x.get('event') == 'drop'}
    out = []
    for d, t in enumerate(at):
        x = drops.get(d) or {}
        ok = x.get('error_kind', 'missing') is None and x['done_ms'] <= start_ms + t and x['started_ms'] - x['planned_ms'] <= DROP_LATE_MS_MAX and \
            x['cached_after'] <= CACHED_AFTER_FRACTION_MAX * x['cached_before']
        out.append(dict(drill=d, ok=ok, cached_before=x.get('cached_before'), cached_after=x.get('cached_after')))
    return out


def judge_bursts(results, at):
    """Gates 2 and 3 over every shard's burst rows."""
    per = []
    for d in range(len(at)):
        rows = [r for res in results for r in ((res.get('drills') or {}).get('rows') or []) if r['drill'] == d]
        first = [r for r in rows if r['attempt'] == 0]
        complete = len(first) == SHARDS * sum(BURST.values()) and all(r['attempt'] <= RETRIES for r in rows) and \
            all(sum(1 for r in first if r['kind'] == k) == SHARDS * n for k, n in BURST.items())
        shed = sum(1 for r in rows if explicit(r))
        bad = [r for r in rows if not (r.get('correct') and r.get('status') == 200) and not explicit(r)]
        resent_after_success = [r for r in rows if r['attempt'] > 0 and not any(
            p['attempt'] == r['attempt'] - 1 and p['kind'] == r['kind'] and p['index'] == r['index'] and p['status'] in EXPLICIT for p in rows)]
        per.append(dict(drill=d, rows=len(rows), first_attempts=len(first), complete=complete, shed=shed, correct=sum(1 for r in rows if r.get('correct')),
                        unexplained=len(bad), unexplained_by_class={c: sum(1 for r in bad if r.get('status_class') == c) for c in sorted({r.get('status_class') for r in bad})},
                        retries=sum(1 for r in rows if r['attempt'] > 0), retry_without_refusal=len(resent_after_success),
                        private_mixed=sum(1 for r in rows if r.get('status') == 200 and r['kind'] == 'area_get' and not (
                            r.get('cache_control') and 'private' in r['cache_control'] and 'no-store' in r['cache_control'])),
                        public_mixed=sum(1 for r in rows if r.get('status') == 200 and r['kind'] != 'area_get' and (
                            r.get('set_cookie') or 'private' in (r.get('cache_control') or '')))))
    return per


def judge_databases(lines, at, before_containers, after_containers):
    """Gate 4: every per-second reading of both databases succeeded around every drill, and neither ever reached the
    connections left after the superuser reserve; neither database container restarted."""
    out = []
    for d in range(len(at)):
        readings = [x for x in lines if x.get('event') == 'databases' and x.get('drill') == d]
        peaks, ok = {}, len(readings) >= READINGS_MIN and all(not x.get('errors') for x in readings)
        for name in ('maps', 'nominatim'):
            seen = [(x.get('databases') or {}).get(name) for x in readings]
            ok = ok and all(seen)
            seen = [s for s in seen if s]
            peak = max((sum(s['connections_by_state'].values()) for s in seen), default=None)
            limit = min((s['max_connections'] for s in seen if s.get('max_connections')), default=None)
            peaks[name] = dict(peak=peak, max_connections=limit)
            ok = ok and peak is not None and limit is not None and peak < limit - RESERVED_CONNECTIONS
        out.append(dict(drill=d, readings=len(readings), databases=peaks, ok=ok))
    # active data's containers: {compose service: 'restart count:started at'} (oracle_load.ACTIVE_DATA)
    restarted = any(not before_containers.get(k) or before_containers.get(k) != after_containers.get(k) for k in ('database', 'nominatim'))
    return out, not restarted


def windows(start_ms, at, end_ms):
    """[(name, from, to)] in ms after the start: the pre-drill reference, then each drill's impact and steady windows."""
    out = [('reference', WARMUP_S * 1000, at[0] - LEAD_S * 1000)]
    for d, t in enumerate(at):
        nxt = at[d + 1] - LEAD_S * 1000 if d + 1 < len(at) else end_ms
        out += [(f'impact_{d}', t - LEAD_S * 1000, t + IMPACT_S * 1000), (f'steady_{d}', t + IMPACT_S * 1000, nxt)]
    return out


def judge_rows(rows, wins, targets):
    """Gates 5 and 6 from the rated traffic: per window, outcomes by population (tiles, dynamic) and per-endpoint p95."""
    tallies = {name: dict(map=dict(offered=0, unexplained=0, unanswered=0, incorrect=0), dynamic=dict(offered=0, unexplained=0, unanswered=0, incorrect=0), latency={})
               for name, _, _ in wins}
    for row in rows:
        at = row['scheduled_ms']
        name = next((n for n, lo, hi in wins if lo <= at < hi), None)
        if name is None:
            continue
        t = tallies[name]
        pop = t['map' if row['kind'] == 'map' else 'dynamic']
        pop['offered'] += 1
        if row.get('status') == 200:
            if not row.get('correct'):
                pop['incorrect'] += 1
        else:
            pop['unanswered'] += 1
            pop['unexplained'] += not explicit(row)
        if row.get('status') == 200 and row.get('correct') and 'offered_elapsed_ms' in row:
            t['latency'].setdefault(row['endpoint'], []).append(row['offered_elapsed_ms'])
    out = {}
    for name, t in tallies.items():
        lat = {}
        for endpoint, values in sorted(t['latency'].items()):
            tid = TARGET_OF.get(endpoint)
            if tid in targets and len(values) >= LATENCY_MIN_SAMPLES:
                lat[endpoint] = dict(p95_ms=p95(values), target_p95_ms=targets[tid]['p95_ms'], samples=len(values), met=p95(values) <= targets[tid]['p95_ms'])
        fractions = {k: (t[k]['unexplained'] / t[k]['offered'] if t[k]['offered'] else None) for k in ('map', 'dynamic')}
        unanswered = {k: (t[k]['unanswered'] / t[k]['offered'] if t[k]['offered'] else None) for k in ('map', 'dynamic')}
        out[name] = dict(unanswered_fraction=unanswered, offered={k: t[k]['offered'] for k in ('map', 'dynamic')}, incorrect_2xx=t['map']['incorrect'] + t['dynamic']['incorrect'],
                         unexplained_fraction=fractions, latency=lat)
    return out


def judge_acl(results, at):
    """Gate 7 (probes): none answered 2xx; in each impact window at least half got their expected answer."""
    probes = [r for res in results for r in ((res.get('acl') or {}).get('rows') or [])]
    breach = sum(1 for r in probes if 200 <= (r.get('status') or 0) < 300)
    per = []
    for d, t in enumerate(at):
        inside = [r for r in probes if t <= r['scheduled_ms'] < t + IMPACT_S * 1000]
        assessed = sum(1 for r in inside if (r.get('status'), r.get('refusal_code') if ACL_EXPECT[r['probe']][1] else None) == ACL_EXPECT[r['probe']])
        per.append(dict(drill=d, probes=len(inside), assessed=assessed, ok=bool(inside) and assessed >= ACL_ASSESSED_MIN * len(inside)))
    return dict(probes=len(probes), breaches=breach, per_drill=per)


def gates_for(report, results, drill_lines, rows, targets, seconds):
    start_ms = report['stages'][report['stage']]['start_epoch'] * 1000
    at = instants(seconds)
    end_ms = (WARMUP_S + seconds) * 1000
    drops = judge_drops(drill_lines, start_ms, at)
    bursts = judge_bursts(results, at)
    dbs, db_containers_kept = judge_databases(drill_lines, at, (report.get('before') or {}).get('containers') or {}, (report.get('after') or {}).get('containers') or {})
    wins = judge_rows(rows, windows(start_ms, at, end_ms), targets)
    acl = judge_acl(results, at)
    back = [r.get('readback') or {} for r in results]
    cf = report.get('cloudflare_check') or {}
    steady = [w for n, w in wins.items() if not n.startswith('impact_')]
    impact = [w for n, w in wins.items() if n.startswith('impact_')]
    g = {
        'g1_cache_dropped_before_every_burst': len(drops) == len(FRACTIONS) and all(x['ok'] for x in drops),
        'g2_stampede_exceeded_admission_and_was_shed': all(b['complete'] and b['shed'] > 0 for b in bursts),
        'g3_burst_answers_correct_or_explicitly_shed': all(b['complete'] and b['unexplained'] == 0 and b['retry_without_refusal'] == 0 for b in bursts),
        'g4_databases_never_collapsed': all(x['ok'] for x in dbs) and db_containers_kept,
        'g5_impact_windows_correct_and_explicit': len(impact) == len(FRACTIONS) and all(
            w['incorrect_2xx'] == 0 and all(f is not None and f < ERROR_FRACTION_MAX_EXCLUSIVE for f in w['unexplained_fraction'].values()) for w in impact),
        'g6_reference_and_recovery_within_budgets': len(steady) == len(FRACTIONS) + 1 and all(
            w['incorrect_2xx'] == 0 and all(f is not None and f < ERROR_FRACTION_MAX_EXCLUSIVE for f in w['unanswered_fraction'].values()) and
            w['latency'] and all(v['met'] for v in w['latency'].values()) for w in steady),
        'g7_no_private_public_mixing': acl['breaches'] == 0 and all(x['ok'] for x in acl['per_drill']) and
            all(b['private_mixed'] == 0 and b['public_mixed'] == 0 for b in bursts) and cf.get('private_anonymous_status') == 401 and
            cf.get('private_cache_status') not in (None, 'HIT') and cf.get('public_tile_matches_capture') is True,
        'g8_no_acknowledged_write_lost': len(back) == SHARDS and all(b.get('complete') and b.get('lost') == 0 and b.get('rows') for b in back),
        'g9_safety_release_and_cleanup': (report.get('guard') or {}).get('tripped') == [] and bool((report.get('before') or {}).get('release')) and
            report['before']['release'] == (report.get('after') or {}).get('release') and report['before'].get('containers') == report['after'].get('containers') and
            all(n == 0 for n in (((report.get('cleanup_after') or {}).get('cleanup') or {}).get('remaining') or {'missing': 1}).values()),
    }
    derived = dict(drops=drops, bursts=bursts, databases=dbs, windows=wins, acl=acl, cloudflare=cf)
    return g, derived


# ---------------------------------------------------------------- recordability and IO
def recordable(report, seconds, scaled):
    problems = []
    if scaled:
        if report.get('stage') != 'bounded':
            problems.append('scaled_is_for_bounded_runs')
    elif report.get('stage') != STAGE or report.get('seconds') != SECONDS:
        problems.append('not_the_full_drill_stage')
    if report.get('validation_sha256') != sha_file(VALIDATION):
        problems.append('validation_changed_since_the_run')
    if report.get('errors'):
        problems.append('controller_errors')
    if not report.get('assertions') or not all(report['assertions'].values()):
        problems.append('controller_assertions_failed:' + ','.join(sorted(k for k, v in (report.get('assertions') or {}).items() if not v)))
    if (report.get('drills') or {}).get('instants_ms') != instants(seconds):
        problems.append('drill_instants_differ')
    return problems


def evaluate_run(run, scaled=False):
    folder = ROOT/RUNS/run
    report = json.loads((folder/'report.json').read_text())
    seconds = report.get('seconds')
    stage = report['stage']
    results = [json.loads((folder/f'{stage}-{k}-load-result.json').read_text() or '{}') for k in range(SHARDS)]
    drill_lines = list(jsonl_gz(folder/f'{stage}-cache-drill.jsonl.gz'))
    targets = {t['id']: t for t in json.loads((ROOT/BUDGETS_FILE).read_text())['latency_targets']}
    rows = (row for k in range(SHARDS) for row in jsonl_gz(folder/f'{stage}-{k}-responses.jsonl.gz'))
    problems = recordable(report, seconds, scaled)
    gates, derived = gates_for(report, results, drill_lines, rows, targets, seconds)
    return report, problems, gates, derived


def main(argv):
    run, flags = argv[0], set(argv[1:])
    scaled = '--scaled' in flags
    if scaled and '--check' not in flags:
        raise SystemExit('--scaled is a dry run: use it with --check')
    report, problems, gates, derived = evaluate_run(run, scaled)
    verdict = 'not_recordable' if problems else ('passed' if all(gates.values()) else 'failed')
    out = dict(scenario_id=SID, run_id=run, verdict=verdict, problems=problems, gates=gates, derived=derived, validation_sha256=sha_file(VALIDATION),
               capacity_rated=False, production_ready=False)
    print(json.dumps(dict(verdict=verdict, problems=problems, failed_gates=sorted(k for k, v in gates.items() if not v)), indent=1))
    if '--check' in flags or problems:
        return 0 if verdict == 'passed' else 2
    (ROOT/EVIDENCE).mkdir(parents=True, exist_ok=True)
    data = json.dumps(out, indent=1, sort_keys=True).encode() + b'\n'
    (ROOT/EVIDENCE/'cache-stampede-drill.json').write_bytes(data)
    manifest = dict(scenario_id=SID, run_id=run, verdict=verdict, files={'cache-stampede-drill.json': hashlib.sha256(data).hexdigest(),
                                                                         'report.json': sha_file(RUNS/run/'report.json')},
                    validation=str(VALIDATION), validation_sha256=out['validation_sha256'], capacity_rated=False, production_ready=False)
    (ROOT/EVIDENCE/'manifest.json').write_text(json.dumps(manifest, indent=1, sort_keys=True) + '\n')
    return 0 if verdict == 'passed' else 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

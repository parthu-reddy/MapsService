#!/usr/bin/env python3
"""Record the P14-T007 eight-hour soak of record (Phase 3): passed or failed, never hidden.

    python3 execution/maps-priority/p14-t007-oracle/record.py <run id> [--check]
    python3 execution/maps-priority/p14-t007-oracle/record.py <run id> --check --scaled   # calibration dry run (Phase 2)

Re-derives every gate of Phase3_Soak/validation.md from the run's raw response rows (streamed, never held), its shards'
ACL and read-back blocks and keeper rows, the per-second and per-minute samplers, and the repository; not from the
controller's summary. Every bound it judges by is restated below, not imported from the controller (P14-T004 Phase 1
lesson), and was fixed in validation.md before the run (CP-117); the report carries that file's SHA-256.
- **Recordable:** the full `soak` stage of 28,800 s after the 30 s warm-up, no controller error other than a resumed
  interruption (S9), validation.md unchanged since the run, and the report's own counts and percentiles agree with the
  rows. A shorter or bounded run is refused: it can never be labelled an eight-hour soak.
- **Gates:** each one in validation.md is judged; the verdict is `passed` only when all hold.
- **Writes:** evidence/P14/P14-T007/{eight-hour-soak-report.json, manifest.json}, audited with
  review_maps_core.audit_manifest (a failed run: the not-passed finding only).
- **Updates:** the ledger row (passed: counts move by one; failed: `failed_on_staging`, counts stay), execution/STATE.json,
  the OG28 checklist entry and validation status.
`--check` prints the re-derivation and writes nothing. `--scaled` (with --check only) judges a bounded calibration run
with its window cut into eight equal buckets in place of hours; it is never a recording.
"""
import array
import gzip
import hashlib
import importlib.util
import json
import math
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for folder in ('scripts/implementation', 'scripts/performance', 'scripts/deploy'):
    sys.path.insert(0, str(ROOT/folder))

SID = 'P14-T007'
PLAN = Path('execution/maps-priority/p14-t007-oracle')
VALIDATION = PLAN/'Phase3_Soak/validation.md'
RUNS = Path('evidence/P14/P14-T007/generator-runs')
EVIDENCE = Path('evidence/P14/P14-T007')
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
BUDGETS_FILE = 'config/contracts/workloads.v1.json'
WORKLOAD_FILE = 'config/operator/production-workload.v1.json'

# ---- the run (S2, S3)
SECONDS, WARMUP_SECONDS, SHARDS, ACTORS, BUCKETS = 28800, 30, 6, 25, 8
USERS = [481, 482, 483, 484, 485, 486]
MIX = dict(map=200, postal=6, route=5, search=4, area_read=3, write=1, relation=1)
START_SPREAD_S = 0.05
RESUMED_KINDS = ('RemoteError', 'TimeoutExpired', 'ControllerStopped')
# ---- probes and sessions (S4, S5)
ACL_FIRST_MS, ACL_STEP_MS, ACL_EVERY_MS = 60000, 10000, 60000
ACL_EXPECT = dict(acl_area_get_foreign=(404, 'NOT_FOUND'), acl_note_get_foreign=(404, 'NOT_FOUND'), acl_area_put_foreign=(404, 'NOT_FOUND'),
                  acl_area_get_anonymous=(401, None))
ACL_ORDER = ('acl_area_get_foreign', 'acl_note_get_foreign', 'acl_area_put_foreign', 'acl_area_get_anonymous')
SIGN_IN_BUDGET_PER_HOUR = 14
SESSION_GAP_S = 180
WRITE_LIMIT_PER_MINUTE = 40
# ---- errors and latency (S12): workloads.v1.json targets as D24/D25 map them, judged over the full window and each hour
TARGET_OF = dict(map='dynamic_public_mvt', postal_neighbours='postal_neighbours', route_short='short_route', route_long='long_route',
                 search_text='forward_geocode', search_places='forward_geocode', search_reverse='reverse_geocode',
                 **{e: 'area_metadata' for e in ('area_get', 'area_list', 'note_get', 'area_create', 'area_update', 'note_create')})
NOT_MEASURED = ('immutable_tile_hit',)
ERROR_FRACTION_MAX_EXCLUSIVE = 0.005  # unanswered (5xx, timeout, transport, other) per population, full window and each hour
RECURRING_HOURS = 3                   # a failure signature seen in this many distinct hours is a recurring failure
MINIMUMS = dict(tile_cities=20, route_cities=10, search_places=10)  # postal: every circle in the pinned source (D25)
SEARCH_PLACE_KM = 25
CLASSES = ('2xx', '4xx', '429', '5xx', 'timeout', 'transport', 'unsent')
BUCKETS_MS = (5, 10, 25, 50, 75, 100, 120, 150, 200, 250, 300, 400, 500, 800, 1000, 2000, 5000)
# ---- growth (S11)
MIB = 1 << 20
MEMORY_GROWTH_MIN, MEMORY_GROWTH_FRACTION, HORIZON_HOURS, LIMIT_FRACTION = 32 * MIB, 0.05, 168, 0.9
# S23: Postgres reserves its main shared memory once, at start (shared_memory_size, 150 MB with shared_buffers = 128 MB), and
# only touches more of it as its cache fills. Its shmem is bounded while it stays inside that reservation plus 8 MiB for
# dynamic segments (1 MiB measured), if every sample of the run reports this same reservation; otherwise S11's rule judges it.
DATABASE_SHARED_MEMORY, DATABASE_DYNAMIC_MAX = 150 * MIB, 8 * MIB
BOUNDED_FRACTION = 0.10
BOUNDED_MIN = dict(fds=16, threads=8, pids=8, established_in=16, established_out=16, time_wait=64, connections=4, idle_in_transaction=2,
                   outbox_pending=8, outbox_pending_after_failed_attempt=2, delivery_jobs_open=2, locks_waiting=4, wal_bytes=64 * MIB,
                   scratch_bytes=256 * MIB, swap_used=64 * MIB)
BYTE_SERIES = ('wal_bytes', 'scratch_bytes', 'swap_used')
MEM_AVAILABLE_DROP_MAX = 512 * MIB
DB_BYTES_PER_WRITE_MAX, DB_GROWTH_SLACK = 5 * 1024, 64 * MIB  # twice calibration's largest 2,371 B, to a whole KiB (S17)
FAST_SAMPLE_GAP_MAX_S, SLOW_SAMPLE_GAP_MAX_S = 10, 180
INPUTS = ['scripts/performance/p14_oracle.py', 'scripts/performance/oracle_load.py', 'scripts/performance/soak_sampler.py',
          'scripts/performance/mixed-public-load.mjs', 'scripts/performance/open-arrival.mjs', 'scripts/performance/web-validators.mjs',
          'scripts/performance/load_users.py', 'scripts/performance/load_users_vm.py', 'scripts/performance/p14_keeper.py',
          'tests/performance/test_p14_oracle.py', 'tests/performance/test_p14_t007_oracle.py', 'tests/performance/p14-t007.test.mjs', 'tests/performance/p14-fixture.mjs',
          'tests/performance/test_p14_t007_record.py', 'tests/performance/mutations/p14_t007.json', 'tests/performance/mutations/p14_t007_record.json',
          str(PLAN/'record.py'), str(PLAN/'DECISIONS.md'), str(VALIDATION), BUDGETS_FILE, WORKLOAD_FILE, 'config/deploy/national-services.json',
          'config/deploy/national-search-corpus.json', 'deploy/compose.production.json'] + \
         [f'deploy/pins/{n}.env' for n in ('app', 'gateway', 'release', 'valhalla', 'caddy', 'postgis', 'martin', 'public', 'nominatim')]
LIMITATIONS = [
    'Oracle staging (maps.labouffe.in), one 4-CPU arm64 VM serving and generating: the adopted small_pilot mix of 200 logical '
    'tiles/s plus 20 dynamic operations/s from 25 logical actors for eight hours, in six generator shards of at most one CPU each on the stack '
    'ingress network. The generator shares the VM with the stack it measures: no separate generator host exists (user, '
    '16 Dec 2026), and the Mac\'s link measured 4-27 Mbps (P14-T004 E15/E16). capacity_rated and production_ready stay false.',
    'No edge or cache is on this path: the origin answered every logical tile; immutable_tile_hit is not measured (D23, D24).',
    'Growth is judged over eight hours against bounds fixed before the run (S11): a series that grows within them, or that '
    'could not reach its container limit within a week at the measured rate, is bounded for this horizon; longer horizons '
    'and data volumes beyond eight hours of the rated writes are not proven.',
    'Load users are six seeded Dev customers signed in through the Dev OTP lookup and kept signed in by each shard\'s keeper; '
    'their writes were removed after the run. Saved routes were not exercised (D2).',
    'Response rows stay local and are bound by SHA-256 in eight-hour-soak-report.json; the committed run files are the '
    'controller report, per-shard results and configs, keeper session rows and both samplers\' records.',
]


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT/path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


RATED = module('execution/maps-priority/p14-t005-oracle/record.py', 'p14_t005_record')  # repository context and helpers (D25)
SMOKE = module('execution/maps-priority/p14-t004-oracle/record.py', 'p14_t004_record')  # the restated cycle


def sha(path):
    return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()


def load(path):
    return json.loads((ROOT/path).read_text())


def dump(path, value):
    (ROOT/path).parent.mkdir(parents=True, exist_ok=True)
    (ROOT/path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def ranks(values):
    """p50/p95/p99/max by nearest rank, sorting once."""
    ordered = sorted(values)
    pick = lambda p: ordered[max(1, math.ceil(p * len(ordered))) - 1] if ordered else None  # noqa: E731
    return dict(p50_ms=pick(.5), p95_ms=pick(.95), p99_ms=pick(.99), max_ms=ordered[-1] if ordered else None)


def median(values):
    ordered = sorted(values)
    return ordered[len(ordered) // 2] if ordered else None


def p95(values):
    ordered = sorted(values)
    return ordered[max(1, math.ceil(.95 * len(ordered))) - 1]


def theil_sen(points):
    """Median of pairwise slopes of (x, y) points; None with fewer than two."""
    slopes = [(b[1] - a[1]) / (b[0] - a[0]) for i, a in enumerate(points) for b in points[i + 1:] if b[0] != a[0]]
    return median(slopes)


def acl_offsets(index, window_ms):
    return list(range(ACL_FIRST_MS + ACL_STEP_MS * index, window_ms, ACL_EVERY_MS))


class Spec:
    """The window being judged: the soak's 28,800 s in hours, or (--scaled) a bounded run's window in eight buckets."""
    def __init__(self, seconds, scaled=False):
        self.seconds, self.scaled = seconds, scaled
        self.bucket_s = SECONDS / BUCKETS if not scaled else seconds / BUCKETS
        self.total = seconds + WARMUP_SECONDS

    def bucket(self, ms_after_warmup):
        return min(BUCKETS - 1, int(ms_after_warmup / 1000 // self.bucket_s))


# ------------------------------------------------------------------ rows
def read_rows(folder, stage):
    """Yields every response row of the stage, streaming each shard's file, and returns {file: sha256}."""
    hashes = {}
    for k in range(SHARDS):
        name = Path(folder)/f'{stage}-{k}-responses.jsonl.gz'
        digest = hashlib.sha256()
        with open(name, 'rb') as raw:
            for block in iter(lambda: raw.read(1 << 20), b''):
                digest.update(block)
        hashes[str(name.relative_to(ROOT))] = digest.hexdigest()
        with gzip.open(name, 'rb') as source:
            for line in source:
                if line.strip():
                    yield json.loads(line)
    return hashes


class Rows:
    def __init__(self, folder, stage):
        self.gen, self.value = read_rows(folder, stage), None

    def __iter__(self):
        self.value = yield from self.gen


def unanswered(cls):
    return cls in ('5xx', 'timeout', 'transport', 'other', 'cancelled')


def rows_pass(rows, ctx, spec):
    """One pass over every row: schedule coverage, per-endpoint full-window statistics, per-bucket statistics, failure
    signatures by bucket, writes per user, creates and geography."""
    assign = SMOKE.assignment(ctx['cycle'])
    total = sum(ctx['expected_kinds'].values())
    seen = bytearray(total)
    warmup_ms = WARMUP_SECONDS * 1000
    endpoints, buckets, latency, latency_bucket, signatures = {}, {}, {}, {}, {}
    kinds, actors, bad = {}, set(), []
    geo = dict(tile_cities=set(), postal_circles=set(), route_cities=set(), search_places=set())
    writes, creates, notes = {}, {}, {}
    warmup_rows = 0
    for row in rows:
        g = row['offer']
        if not 0 <= g < total or seen[g]:
            bad.append(f'offer {g} outside the schedule or repeated')
            continue
        seen[g] = 1
        kind, k = assign(g)
        endpoint = row.get('endpoint')
        if row['kind'] != kind:
            bad.append(f'offer {g}: kind {row["kind"]} where the schedule has {kind}')
        cls = RATED.status_class(row)
        if cls != row.get('status_class'):
            bad.append(f'offer {g}: class {row.get("status_class")} where status gives {cls}')
        if row['logical_actor'] != g % ACTORS:
            bad.append(f'offer {g}: actor {row["logical_actor"]}')
        correct = bool(row.get('correct')) and not row.get('unsent')
        e = endpoints.setdefault(endpoint, dict(kind=kind, offered=0, correct=0, classes={}, refusals={}, bytes=0, incorrect_2xx=0))
        e['offered'] += 1
        e['correct'] += correct
        e['classes'][cls] = e['classes'].get(cls, 0) + 1
        e['bytes'] += row.get('bytes') or 0
        e['incorrect_2xx'] += cls == '2xx' and not row.get('correct')
        if row.get('refusal_code'):
            e['refusals'][row['refusal_code']] = e['refusals'].get(row['refusal_code'], 0) + 1
        kinds[kind] = kinds.get(kind, 0) + 1
        actors.add(row['logical_actor'])
        if row['scheduled_ms'] < warmup_ms:
            warmup_rows += 1
            h = None
        else:
            h = spec.bucket(row['scheduled_ms'] - warmup_ms)
            b = buckets.setdefault((endpoint, h), dict(offered=0, classes={}))
            b['offered'] += 1
            b['classes'][cls] = b['classes'].get(cls, 0) + 1
            if not row.get('unsent'):
                latency.setdefault(endpoint, array.array('d')).append(row['offered_elapsed_ms'])
                latency_bucket.setdefault(endpoint, array.array('B')).append(h)
        if not correct:
            key = f'{endpoint}|{cls}|{row.get("refusal_code") or row.get("error_kind") or ""}'
            signatures.setdefault(key, set()).add('warmup' if h is None else h)
        if kind in ('write', 'relation'):
            user = row.get('user')
            if user != USERS[k % len(USERS)]:
                bad.append(f'offer {g}: {kind} by user {user} where the schedule has {USERS[k % len(USERS)]}')
            writes[user] = writes.get(user, 0) + 1
            if endpoint == 'area_create':
                creates[user] = creates.get(user, 0) + 1
            elif endpoint == 'note_create' and row.get('correct'):
                notes[user] = notes.get(user, 0) + 1
        elif kind == 'map':
            city = ctx['tile_city'].get(tuple(row.get('tile_xyz') or ())) if not row.get('unsent') else None
            if not row.get('unsent') and city is None:
                bad.append(f'offer {g}: tile {row.get("tile_xyz")} outside the declared set')
            geo['tile_cities'].add(city)
        elif kind in ctx['cases']:
            cases = ctx['cases'][kind]
            if row.get('case') != k % len(cases):
                bad.append(f'offer {g}: case {row.get("case")} where the schedule has {k % len(cases)}')
            case_endpoint, where = cases[k % len(cases)]
            if case_endpoint != endpoint:
                bad.append(f'offer {g}: endpoint {endpoint} where case {k % len(cases)} is {case_endpoint}')
            geo[dict(postal='postal_circles', route='route_cities', search='search_places')[kind]].add(where)
    missing = total - sum(seen)
    if bad or missing:
        raise SystemExit(f'not recordable: {len(bad)} rows disagree with the schedule ({"; ".join(bad[:3])}); {missing} offers have no row')
    hourly = {}
    for name, e in endpoints.items():
        values, hours = latency.get(name, array.array('d')), latency_bucket.get(name, array.array('B'))
        e.update(measured=len(values), **ranks(values), mean_bytes=round(e.pop('bytes') / e['offered']), histogram=RATED.histogram(values))
        e['counts'] = {c: e['classes'].get(c, 0) for c in CLASSES}
        split = [array.array('d') for _ in range(BUCKETS)]
        for value, h in zip(values, hours):
            split[h].append(value)
        hourly[name] = [dict(buckets.get((name, h), dict(offered=0, classes={})), measured=len(split[h]), **ranks(split[h])) for h in range(BUCKETS)]
    return dict(endpoints=endpoints, hourly=hourly, signatures={k: sorted(v, key=str) for k, v in signatures.items()}, kinds=kinds, actors=len(actors),
                geo={k: len(v - {None}) for k, v in geo.items()}, writes=writes, creates=creates, notes=notes, warmup_rows=warmup_rows, total=total)


# ------------------------------------------------------------------ errors, latency, recurring failures (S12)
def judge_latency(targets, endpoints, hourly):
    out = {}
    for tid, target in targets.items():
        mapped = sorted(e for e, t in TARGET_OF.items() if t == tid and e in endpoints)
        if tid in NOT_MEASURED:
            out[tid] = dict(verdict='not_measured', p95_ms=target['p95_ms'], p99_ms=target.get('p99_ms'))
            continue
        if not mapped:
            out[tid] = dict(verdict='not_exercised', p95_ms=target['p95_ms'], p99_ms=target.get('p99_ms'))
            continue
        within = lambda s: s['p95_ms'] is not None and s['p95_ms'] <= target['p95_ms'] and (target.get('p99_ms') is None or s['p99_ms'] <= target['p99_ms'])  # noqa: E731
        per = {e: dict(p95_ms=endpoints[e]['p95_ms'], p99_ms=endpoints[e]['p99_ms'], met=within(endpoints[e]),
                       hours_failed=[h for h, s in enumerate(hourly[e]) if not within(s)]) for e in mapped}
        met = all(v['met'] and not v['hours_failed'] for v in per.values())
        out[tid] = dict(verdict='met' if met else 'failed', p95_ms=target['p95_ms'], p99_ms=target.get('p99_ms'), boundary=target['measurement_boundary'], endpoints=per)
    return out


def judge_errors(endpoints, hourly):
    out = {}
    for population, select in (('dynamic', lambda e: e['kind'] != 'map'), ('tiles', lambda e: e['kind'] == 'map')):
        names = [n for n, e in endpoints.items() if select(e)]
        rows = sum(endpoints[n]['offered'] for n in names)
        errors = sum(n_ for n in names for c, n_ in endpoints[n]['classes'].items() if unanswered(c))
        per_hour = []
        for h in range(BUCKETS):
            offered = sum(hourly[n][h]['offered'] for n in names)
            failed = sum(n_ for n in names for c, n_ in hourly[n][h]['classes'].items() if unanswered(c))
            per_hour.append(dict(offered=offered, unanswered=failed, fraction=failed / offered if offered else None))
        fraction = errors / rows if rows else None
        met = fraction is not None and fraction < ERROR_FRACTION_MAX_EXCLUSIVE and all(x['fraction'] is not None and x['fraction'] < ERROR_FRACTION_MAX_EXCLUSIVE for x in per_hour)
        out[population] = dict(verdict='met' if met else 'failed', max_exclusive=ERROR_FRACTION_MAX_EXCLUSIVE, rows=rows, unanswered=errors, fraction=fraction, hours=per_hour)
    return out


# ------------------------------------------------------------------ growth (S11)
def slow_samples(folder, stage):
    with gzip.open(Path(folder)/f'{stage}-soak-samples.jsonl.gz', 'rb') as source:
        return [json.loads(line) for line in source if line.strip()]


def series(samples, window, spec):
    """{name: {'points': [(seconds after window start, value)], 'limit': bytes or None}} from the slow samples in the window."""
    out = {}

    def put(name, t, value, limit=None):
        if value is not None:
            s = out.setdefault(name, dict(points=[], limit=limit))
            s['points'].append((t, value))
    first = None
    for line in samples:
        t = line['t'] - window[0]
        if not 0 <= t <= window[1] - window[0] or not line.get('containers') or not line.get('host') or not line.get('database'):
            continue
        db, host = line['database'], line['host']
        if first is None:
            first = dict(db=db['db_bytes'], wal=db['wal_bytes'])
        for service, c in line['containers'].items():
            for key in ('anon', 'shmem'):
                put(f'memory:{service}:{key}', t, c.get(key), c.get('memory_max'))
            if service == 'database' and f'memory:{service}:shmem' in out:
                out[f'memory:{service}:shmem'].setdefault('reserved', []).append(db.get('shared_memory_bytes'))
            for key in ('fds', 'threads', 'pids', 'established_in', 'established_out', 'time_wait'):
                put(f'bounded:{service}:{key}', t, c.get(key))
            put(f'restarts:{service}', t, c.get('restarts'))
        connections = db.get('connections_by_state') or {}
        put('bounded:database:connections', t, sum(connections.values()))
        put('bounded:database:idle_in_transaction', t, sum(v for k, v in connections.items() if k.startswith('idle in transaction')))
        outbox = db.get('outbox') or {}
        put('bounded:database:outbox_pending', t, outbox.get('pending'))
        put('bounded:database:outbox_pending_after_failed_attempt', t, outbox.get('pending_after_failed_attempt'))
        put('zero:database:outbox_dead_lettered', t, outbox.get('dead_lettered'))
        put('bounded:database:delivery_jobs_open', t, sum(v for k, v in (db.get('delivery_jobs') or {}).items() if k != 'complete'))
        put('bounded:database:locks_waiting', t, db.get('locks_waiting'))
        put('bounded:database:wal_bytes', t, db['wal_bytes'])
        put('data:database:db_bytes', t, db['db_bytes'])
        # Scratch: the root filesystem less the run's own results and the database's own growth (data and WAL).
        put('bounded:host:scratch_bytes', t, host['root_used'] - host['results_bytes'] - (db['db_bytes'] - first['db']) - (db['wal_bytes'] - first['wal']))
        put('bounded:host:swap_used', t, host['swap_used'])
        put('floor:host:mem_available', t, host['mem_available'])
    return out


def hour_values(points, spec):
    hours = [[] for _ in range(BUCKETS)]
    for t, v in points:
        hours[min(BUCKETS - 1, int(t // spec.bucket_s))].append(v)
    return hours


def judge_growth(all_series, spec, acknowledged_writes):
    """One verdict per series, by the rule for its class. Returns {name: {..., 'verdict': 'bounded'|'growth'}}."""
    out = {}
    half = BUCKETS // 2
    for name, s in sorted(all_series.items()):
        hours = hour_values(s['points'], spec)
        if any(not h for h in hours):
            out[name] = dict(verdict='growth', reason='an hour without samples')
            continue
        values = [v for _, v in s['points']]
        cls, key = name.split(':', 1)[0], name.rsplit(':', 1)[1]
        first_max, second_max = max(v for h in hours[:half] for v in h), max(v for h in hours[half:] for v in h)
        m1, m7 = median(hours[1]), median(hours[-1])
        row = dict(first=values[0], last=values[-1], min=min(values), max=max(values), median_hour_2=m1, median_hour_8=m7,
                   max_first_half=first_max, max_second_half=second_max)
        if cls == 'memory':
            tenths = {}
            for t, v in s['points']:
                if t >= spec.bucket_s:
                    tenths.setdefault(int(t // (spec.bucket_s / 6)), []).append(v)
            slope = theil_sen([(k * spec.bucket_s / 6 / spec.bucket_s, median(v)) for k, v in sorted(tenths.items())]) or 0.0
            limit = s['limit']
            allowed = max(MEMORY_GROWTH_MIN, MEMORY_GROWTH_FRACTION * limit) if limit else MEMORY_GROWTH_MIN
            projected = m7 + max(0.0, slope) * (HORIZON_HOURS - BUCKETS)
            reserved = set(s.get('reserved') or [None])
            inside_reservation = reserved == {DATABASE_SHARED_MEMORY} and max(values) <= DATABASE_SHARED_MEMORY + DATABASE_DYNAMIC_MAX
            grew = m7 - m1 > allowed and (limit is None or projected > LIMIT_FRACTION * limit) and not inside_reservation
            row.update(limit=limit, inside_reservation=inside_reservation, slope_per_hour=slope, growth=m7 - m1, growth_allowed=allowed, projected_at_one_week=projected,
                       verdict='growth' if grew else 'bounded')
        elif cls == 'bounded':
            # Counts may move by a fraction of their level; byte series sit on large baselines (the root filesystem, WAL
            # segments, swap), so their tolerance is the fixed minimum alone.
            tolerance = BOUNDED_MIN[key] if key in BYTE_SERIES else max(BOUNDED_MIN[key], math.ceil(BOUNDED_FRACTION * abs(p95([v for h in hours[:half] for v in h]))))
            # The 95th percentile of each half, not its maximum: a one-sample spike (martin's descriptors 39 -> 56 -> 38 in
            # calibration 1) is not growth; a level that rises is.
            first_p95, second_p95 = p95([v for h in hours[:half] for v in h]), p95([v for h in hours[half:] for v in h])
            grew = second_p95 > first_p95 + tolerance or m7 > m1 + tolerance
            row.update(tolerance=tolerance, p95_first_half=first_p95, p95_second_half=second_p95, verdict='growth' if grew else 'bounded')
        elif cls in ('zero', 'restarts'):
            # a container restart, or a write dead-lettered during the window: never explained by load
            row.update(verdict='growth' if max(values) > values[0] else 'bounded')
        elif cls == 'floor':
            first_min, second_min = min(v for h in hours[:half] for v in h), min(v for h in hours[half:] for v in h)
            row.update(min_first_half=first_min, min_second_half=second_min, verdict='growth' if second_min < first_min - MEM_AVAILABLE_DROP_MAX else 'bounded')
        elif cls == 'data':
            allowed = (DB_BYTES_PER_WRITE_MAX or 0) * acknowledged_writes + DB_GROWTH_SLACK
            row.update(growth=values[-1] - values[0], acknowledged_writes=acknowledged_writes, growth_allowed=allowed,
                       bytes_per_write=(values[-1] - values[0]) / acknowledged_writes if acknowledged_writes else None,
                       verdict='growth' if DB_BYTES_PER_WRITE_MAX is None or values[-1] - values[0] > allowed else 'bounded')
        out[name] = row
    return out


def sample_coverage(fast_text, slow, window):
    """Longest gap of each sampler inside the measured window, edges included, and the slow sampler's count and errors."""
    fast = sorted(float(line[2:]) for line in fast_text.splitlines() if line.startswith('t '))
    def gap(times):
        inside = [t for t in times if window[0] <= t <= window[1]]
        edges = [window[0]] + inside + [window[1]]
        return round(max(b - a for a, b in zip(edges, edges[1:])), 1), len(inside)
    fast_gap, fast_n = gap(fast)
    slow_gap, slow_n = gap(sorted(line['t'] for line in slow))
    return dict(fast_max_gap_s=fast_gap, fast_samples=fast_n, slow_max_gap_s=slow_gap, slow_samples=slow_n,
                slow_errors=sum(1 for line in slow if line.get('errors') and window[0] <= line['t'] <= window[1]))


# ------------------------------------------------------------------ the whole re-derivation
def context_for(report, spec):
    ctx = RATED.context_for(dict(report, seconds=spec.seconds))
    ctx['cycle'] = SMOKE.cycle(MIX)
    total = math.ceil(sum(MIX.values()) * spec.total)
    ctx['expected_kinds'] = {}
    for g in range(total):
        kind = ctx['cycle'][g % len(ctx['cycle'])]
        ctx['expected_kinds'][kind] = ctx['expected_kinds'].get(kind, 0) + 1
    ctx['validation_sha256'] = sha(VALIDATION)
    return ctx


def rederive(report, rows, results, keepers_text, fast_text, slow, ctx, spec):
    """(derived, gates). Raises SystemExit when the run is not recordable; a failed gate is returned, never raised."""
    if report.get('procedure') != SID or (not spec.scaled and (report.get('stage') != 'soak' or report.get('seconds') != SECONDS)):
        raise SystemExit(f'refused: not the {SID} soak stage (stage={report.get("stage")!r}, seconds={report.get("seconds")!r}); '
                         'a shorter or bounded run is never an eight-hour soak')
    stage_name = report.get('stage')
    problems = []
    for key, want in (('errors', []), ('cleanup', 'removed'), ('capacity_rated', False), ('production_ready', False)):
        if report.get(key) != want:
            problems.append(f'report {key}={report.get(key)!r}')
    interrupted = report.get('interrupted', [])
    if not all(i.get('stage') == stage_name and i.get('error_kind') in RESUMED_KINDS for i in interrupted) or len(interrupted) > 1:
        problems.append(f'report interrupted={interrupted!r}')
    if not spec.scaled and report.get('validation_sha256') != ctx['validation_sha256']:
        problems.append('validation.md changed after the run (its SHA-256 differs from the report\'s)')
    placement = report['placement']
    if placement.get('warmup_seconds') != WARMUP_SECONDS or placement.get('shards') != SHARDS or report.get('load_users') != USERS:
        problems.append('placement warm-up, shards or users differ from S2')
    stage = (report.get('stages') or {}).get(stage_name)
    if not stage or len(results) != SHARDS or not all(results):
        raise SystemExit('not recordable: ' + '; '.join(problems + ['the stage or a shard result is missing']))
    starts = [datetime.fromisoformat(r['started_at_utc'].replace('Z', '+00:00')).timestamp() for r in results if r.get('started_at_utc')]
    if len(starts) != SHARDS or max(starts) - min(starts) > START_SPREAD_S:
        problems.append('shards did not share one start instant')
    if problems:
        raise SystemExit('not recordable: ' + '; '.join(problems))

    gates = {}
    gates['workload_adopted_and_mix_is_small_pilot'] = report.get('workload_sha256') == ctx['workload_sha256'] and \
        ctx['budgets_sha256'] == ctx['adopted_budgets_sha256'] and report.get('mix') == MIX and \
        report.get('cycle_sha256') == hashlib.sha256(json.dumps(ctx['cycle']).encode()).hexdigest()
    r = rows_pass(rows, ctx, spec)
    endpoints, hourly = r['endpoints'], r['hourly']
    reported = stage['endpoints']
    if set(endpoints) != set(reported) or any(
            tuple(reported[n].get(k) for k in ('offered', 'correct', 'classes', 'measured', 'p50_ms', 'p95_ms', 'p99_ms', 'max_ms')) !=
            tuple(e[k] for k in ('offered', 'correct', 'classes', 'measured', 'p50_ms', 'p95_ms', 'p99_ms', 'max_ms')) for n, e in endpoints.items()):
        raise SystemExit('not recordable: the report\'s counts or percentiles differ from the rows')

    # Full window (S3): every scheduled offer once, the whole window ran, both samplers covered it.
    window = (stage['start_epoch'] + WARMUP_SECONDS, stage['start_epoch'] + spec.total)
    coverage = sample_coverage(fast_text, slow, window)
    gates['full_window_covered'] = r['kinds'] == ctx['expected_kinds'] and r['actors'] == ACTORS and stage.get('offered') == r['total'] and \
        all((x.get('elapsed_seconds') or 0) >= spec.total for x in results) and r['warmup_rows'] > 0 and \
        coverage['fast_max_gap_s'] <= FAST_SAMPLE_GAP_MAX_S and coverage['slow_max_gap_s'] <= SLOW_SAMPLE_GAP_MAX_S and coverage['slow_errors'] == 0
    count = {c: sum(e['counts'][c] for e in endpoints.values()) for c in CLASSES}
    count['other'] = sum(n for e in endpoints.values() for c, n in e['classes'].items() if c not in CLASSES)
    gates['no_dropped_iterations'] = count['unsent'] == 0
    gates['no_incorrect_2xx'] = sum(e['incorrect_2xx'] for e in endpoints.values()) == 0
    gates['no_unexpected_4xx'] = count['4xx'] == 0
    gates['no_429'] = count['429'] == 0
    errors = judge_errors(endpoints, hourly)
    gates['unanswered_fraction_within_budget_every_hour'] = all(v['verdict'] == 'met' for v in errors.values())
    latency = judge_latency(ctx['targets'], endpoints, hourly)
    gates['latency_targets_met_full_window_and_every_hour'] = all(v['verdict'] in ('met', 'not_measured', 'not_exercised') for v in latency.values())
    recurring = {k: v for k, v in r['signatures'].items() if sum(1 for h in v if h != 'warmup') >= RECURRING_HOURS}
    gates['no_recurring_failure'] = not recurring

    # ACL probes once a minute per shard (S5).
    acl_rows, acl_bad = [], []
    for k, result in enumerate(results):
        got = (result.get('acl') or {}).get('rows') or []
        offsets = acl_offsets(k, spec.total * 1000)
        if len(got) != len(offsets):
            acl_bad.append(f'shard {k}: {len(got)} probes, schedule {len(offsets)}')
        for j, probe in enumerate(got):
            name = ACL_ORDER[j % 4]
            status, code = ACL_EXPECT[name]
            peer = None if name == 'acl_area_get_anonymous' else USERS[(k + 1 + j % (SHARDS - 1)) % SHARDS]
            ok = probe.get('probe') == name and probe.get('user') == USERS[k] and probe.get('peer') == peer and \
                probe.get('scheduled_ms') == (offsets[j] if j < len(offsets) else None) and probe.get('status') == status and (code is None or probe.get('refusal_code') == code)
            if ok != bool(probe.get('correct')) or not ok:
                acl_bad.append(f'shard {k} probe {j} ({name}): status {probe.get("status")} {probe.get("refusal_code")}, correct={probe.get("correct")}')
            acl_rows.append(dict(probe=name, user=probe.get('user'), status=probe.get('status'), judged_correct=ok, refused_attempts=probe.get('refused_attempts') or 0))
    expected_probes = sum(len(acl_offsets(k, spec.total * 1000)) for k in range(SHARDS))
    gates['acl_probes_correct'] = len(acl_rows) == expected_probes and not acl_bad

    # Read-back of every acknowledged write (S6).
    back_bad, back = [], dict(rows=0, lost=0, uncertain=0, unacknowledged_creates=0, refused_attempts=0)
    for k, result in enumerate(results):
        b = result.get('readback') or {}
        user, got = USERS[k], (result.get('readback') or {}).get('rows') or []
        items = 4 + r['creates'].get(user, 0) + r['notes'].get(user, 0)
        lost = sum(1 for x in got if x.get('status') == 404 or (x.get('status') == 200 and isinstance(x.get('revision'), int) and x['revision'] < x['expected_revision']))
        for key in ('uncertain', 'unacknowledged_creates', 'refused_attempts'):
            back[key] += b.get(key) or 0
        back['lost'] += lost
        back['rows'] += len(got)
        if [x for x in got if x.get('slot') == 'a' and x.get('revision') != 1]:
            back_bad.append(f'shard {k}: area A changed: a foreign PUT committed')
        if b.get('complete') is not True or lost or b.get('lost') != lost or len(got) + (b.get('unacknowledged_creates') or 0) != items or \
                not all(x.get('status') == 200 and x.get('correct') for x in got):
            back_bad.append(f'shard {k}: complete={b.get("complete")} lost={lost} rows={len(got)}+{b.get("unacknowledged_creates")} expected {items}')
    gates['no_acknowledged_write_lost'] = not back_bad

    # Sessions, sign-ins and the write quota (S4, S6), from the keepers' own rows.
    sessions, session_bad = {}, []
    window_end = window[1]
    for k in range(SHARDS):
        lines = [json.loads(x) for x in keepers_text[k].splitlines() if x.startswith('{')]
        signed = sorted(p['t'] for p in lines if p.get('population') == 'keeper' and 'pass' in p for u in p.get('users') or [] if u.get('reused') is False)
        refresh = sorted(x['t'] for x in lines if x.get('population') == 'session' and x.get('endpoint') in ('activity', 'login') and x.get('status') == 200)
        gaps = [b - a for a, b in zip(refresh, refresh[1:])] + ([window_end - refresh[-1]] if refresh else [])
        per_hour = max((sum(1 for t in signed if s <= t < s + 3600) for s in signed), default=0)
        failed = sum(1 for p in lines if p.get('population') == 'keeper' and 'pass' in p and p.get('error_kind'))
        sessions[k] = dict(sign_ins=len(signed), max_sign_ins_per_hour=per_hour, refreshes=len(refresh), max_refresh_gap_s=round(max(gaps), 1) if gaps else None,
                           failed_passes=failed, stopped=any(x.get('event') == 'stopped' for x in lines))
        if not signed or per_hour > SIGN_IN_BUDGET_PER_HOUR or not gaps or max(gaps) > SESSION_GAP_S or failed or not sessions[k]['stopped']:
            session_bad.append(f'shard {k}: {sessions[k]}')
    probe_writes = {u: sum(1 for x in acl_rows if x['probe'] == 'acl_area_put_foreign' and x['user'] == u) for u in USERS}
    per_minute = {u: (r['writes'].get(u, 0) + probe_writes[u]) * 60 / spec.total for u in USERS}
    setup = stage.get('setup') or []
    gates['sessions_rotated_within_budget_and_quota'] = not session_bad and sorted(r['writes']) == USERS and max(per_minute.values()) <= WRITE_LIMIT_PER_MINUTE and \
        len(setup) == 4 * len(USERS) and all(s.get('correct') for s in setup)

    # Growth (S11).
    acknowledged = sum((endpoints.get(n) or {}).get('correct', 0) for n in ('area_create', 'area_update', 'note_create'))
    growth = judge_growth(series(slow, window, spec), spec, acknowledged)
    unbounded = sorted(n for n, v in growth.items() if v['verdict'] != 'bounded')
    services = sorted({n.split(':')[1] for n in growth if n.startswith('memory:')})
    gates['no_unexplained_growth'] = not unbounded and len(services) >= 12 and \
        all(f'bounded:database:{k}' in growth for k in ('connections', 'outbox_pending', 'outbox_pending_after_failed_attempt', 'wal_bytes'))

    # Data and side effects (S6): cleanup left 0, the writes were removed, release and containers unchanged.
    clean = {}
    for name in ('cleanup_before', 'cleanup_after'):
        c = report.get(name) or {}
        removed = c.get('cleanup') or {}
        clean[name] = c.get('error_kind') is None and removed.get('ok') is True and bool(removed.get('remaining')) and not any(removed['remaining'].values())
    deleted = ((report.get('cleanup_after') or {}).get('cleanup') or {}).get('deleted', 0)
    creates_ok = sum((endpoints.get(n) or {}).get('correct', 0) for n in ('area_create', 'note_create'))
    gates['cleanup_zero_release_and_containers_unchanged'] = all(clean.values()) and deleted >= creates_ok + 4 * len(USERS) and \
        bool(report['before'].get('release')) and report['before'].get('release') == report['after'].get('release') and \
        bool(report['before'].get('containers')) and report['before'].get('containers') == report['after'].get('containers')
    minimums = dict(MINIMUMS, postal_circles=ctx['minimums']['postal_circles'])
    gates['geography_minimums'] = all(r['geo'][k] >= v for k, v in minimums.items())

    derived = dict(
        offers=r['total'], mix=MIX, counts=count, endpoints=dict(sorted(endpoints.items())), hourly=hourly, errors=errors, latency_targets=latency,
        failure_signatures=r['signatures'], recurring_failures=recurring, coverage=coverage, warmup_rows=r['warmup_rows'],
        acl=dict(probes=len(acl_rows), expected=expected_probes, breaches=sum(1 for x in acl_rows if x['status'] is not None and 200 <= x['status'] < 300),
                 refused_attempts=sum(x['refused_attempts'] for x in acl_rows), problems=acl_bad[:20]),
        readback=dict(back, problems=back_bad), sessions=sessions, session_problems=session_bad, writes_per_user_per_minute=per_minute,
        growth=growth, unbounded_series=unbounded, acknowledged_writes=acknowledged, geography=dict(observed=r['geo'], minimums=minimums),
        cleanup=clean, deleted=deleted, buckets=dict(seconds=spec.bucket_s, count=BUCKETS, scaled=spec.scaled))
    return derived, gates


def check(run, scaled=False):
    folder = ROOT/RUNS/run
    report = json.loads((folder/'report.json').read_text())
    spec = Spec(report.get('seconds') or 0, scaled)
    if not scaled and (report.get('stage') != 'soak' or report.get('seconds') != SECONDS):
        rederive(report, [], [], [], '', [], {}, spec)  # refuses before reading anything else
    stage = report['stage']
    if stage not in (report.get('stages') or {}):
        # e.g. 20261217T052454Z: the upload before the stage failed (upload_failed:prepare) and nothing was offered (S18).
        raise SystemExit(f'not recordable: the {stage} stage never ran (errors={report.get("errors")!r})')
    results = [json.loads((folder/f'{stage}-{k}-load-result.json').read_text() or 'null') for k in range(SHARDS)]
    keepers = [(folder/f'{stage}-{k}-sessions.jsonl').read_text() for k in range(SHARDS)]
    fast = gzip.decompress((folder/f'{stage}-samples.txt.gz').read_bytes()).decode()
    rows = Rows(folder, stage)
    derived, gates = rederive(report, rows, results, keepers, fast, slow_samples(folder, stage), context_for(report, spec), spec)
    derived['rows_sha256'] = rows.value
    return report, derived, gates


def summary_of(run, derived, gates):
    failing = sorted(k for k, v in gates.items() if not v)
    return dict(run=run, verdict='failed' if failing else 'passed', failing_gates=failing, counts=derived['counts'],
                errors={k: dict(verdict=v['verdict'], fraction=v['fraction']) for k, v in derived['errors'].items()},
                latency_targets={k: v['verdict'] for k, v in derived['latency_targets'].items()},
                recurring_failures=derived['recurring_failures'], unbounded_series=derived['unbounded_series'],
                growth={n: {k: v.get(k) for k in ('verdict', 'median_hour_2', 'median_hour_8', 'max_first_half', 'max_second_half', 'slope_per_hour', 'growth',
                                                  'bytes_per_write') if k in v} for n, v in derived['growth'].items()},
                acl={k: derived['acl'][k] for k in ('probes', 'expected', 'breaches', 'problems')}, readback=derived['readback'],
                sessions=derived['sessions'], coverage=derived['coverage'], geography=derived['geography'],
                endpoints={n: dict(offered=e['offered'], counts=e['counts'], **{k: round(e[k], 1) if e[k] is not None else None for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms')})
                           for n, e in derived['endpoints'].items()})


def unmarked(line):
    """A checklist line without the verdict an earlier failed run of record added to its end."""
    return re.sub(r' \*\*Failed on staging\*\* \([a-z0-9_, ]+\) — \[receipt\]\([^)]*\)\.$', '', line)


def restated(line, status):
    """The procedure's status line with its verdict replaced; only an unrun or a failed procedure may be recorded."""
    out, n = re.subn(r'^\*\*Status:\*\* (planned / not run\.|failed on staging, run \w+ \(\[receipt\]\([^)]*\)\)\.)', lambda _: status, line)
    assert n == 1, 'unexpected validation status'
    return out


def main(run, *flags):
    if flags not in ((), ('--check',), ('--check', '--scaled')):
        raise SystemExit('usage: record.py <run id> [--check [--scaled]]')
    report, derived, gates = check(run, scaled='--scaled' in flags)
    summary = summary_of(run, derived, gates)
    if flags:
        print(json.dumps(summary, indent=2, default=str))
        return
    passed, failing = summary['verdict'] == 'passed', summary['failing_gates']
    ledger = load(LEDGER)
    passed_rows = sum(r['status'] == 'passed' for r in ledger['rows'])
    assert ledger['new_passed'] == passed_rows and ledger['current_passed'] == ledger['baseline_passed'] + passed_rows, 'ledger counts disagree'
    row = next(r for r in ledger['rows'] if r['scenario_id'] == SID)
    assert row['status'] != 'passed', 'already recorded'
    # A second run of record (S23) follows a recorded failure, whose own folder and git history keep it whole.
    earlier = load(EVIDENCE/'eight-hour-soak-report.json') if row['status'] == 'failed_on_staging' else None
    assert not earlier or earlier['run_id'] != run, 'this run is already recorded'
    folder = RUNS/run
    report_path = EVIDENCE/'eight-hour-soak-report.json'
    dump(report_path, dict(
        schema_version=1, id=SID, run_id=run, verdict=summary['verdict'], gates=gates, failing_gates=failing,
        validation=str(VALIDATION), validation_sha256=report['validation_sha256'], workload=report['workload'], workload_sha256=report['workload_sha256'],
        budgets_file=BUDGETS_FILE, budgets_sha256=sha(BUDGETS_FILE), placement=report['placement'],
        latency='offered latency: completion minus the scheduled instant, nearest rank over requests scheduled after the 30 s warm-up; '
                'every warm-up request is still judged for correctness. Hours are counted from the end of the warm-up.',
        derived_from_rows=derived, setup=report['stages']['soak']['setup'], setup_retries=report.get('setup_retries'),
        keepers=report['keepers'], resources=report['resources'], soak_samples=report.get('soak_samples'), interrupted=report.get('interrupted', []),
        response_rows_sha256=derived['rows_sha256'], capacity_rated=False, production_ready=False, limitations=LIMITATIONS))
    committed = sorted(p for p in (ROOT/folder).iterdir() if not p.name.endswith('-responses.jsonl.gz') and p.name != 'controller.lock')
    results = [json.loads((ROOT/folder/f'soak-{k}-load-result.json').read_text()) for k in range(SHARDS)]
    start = min(datetime.fromisoformat(x['started_at_utc'].replace('Z', '+00:00')) for x in results)
    finish = max(datetime.fromisoformat(x['started_at_utc'].replace('Z', '+00:00')).timestamp() + x['elapsed_seconds'] for x in results)
    status = 'passed' if passed else 'failed'
    manifest_path = EVIDENCE/'manifest.json'
    manifest = {
        'schema_version': 1, 'id': SID, 'status': status,
        'scope': ('Original procedure executed on Oracle staging (maps.labouffe.in): the adopted small_pilot mix (200 logical tiles/s '
                  'plus 20 dynamic operations/s, 25 actors, six rotating signed-in load users) for 28,800 s after a 30 s warm-up, from '
                  'one schedule in six generator shards on the serving VM, with ACL probes once a minute per shard and a read-back of '
                  'every acknowledged write. Memory, scratch disk, connections, queues and retry state judged for growth from '
                  'per-minute samples; full-window and hourly errors, latency and invariants re-derived from raw rows. Does not prove '
                  'capacity, availability, longer horizons or any other mix.'),
        'command': ['python3', 'scripts/performance/p14_oracle.py', '--procedure', SID, '--seconds', str(SECONDS)],
        'started_at_utc': start.isoformat(), 'finished_at_utc': datetime.fromtimestamp(finish, timezone.utc).isoformat(),
        'inputs_sha256': {p: sha(p) for p in INPUTS},
        'artifacts': [{'path': str(report_path), 'sha256': sha(report_path)}] +
                     [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p.relative_to(ROOT))} for p in committed],
        'limitations': LIMITATIONS,
    }
    dump(manifest_path, manifest)
    from review_maps_core import Files, audit_manifest
    found = audit_manifest(Files(ROOT), manifest)
    assert found == ([] if passed else ['Missing passed scoped invocation']), found
    c = derived['counts']
    text = (f'Oracle staging soak {run}: {derived["offers"]} offers over 28,800 s after a 30 s warm-up; 5xx {c["5xx"]}, timeouts {c["timeout"]}, '
            f'transport {c["transport"]}, dropped {c["unsent"]}, 429 {c["429"]}, other 4xx {c["4xx"]}; ACL probes {derived["acl"]["probes"]}, breaches '
            f'{derived["acl"]["breaches"]}; acknowledged writes lost {derived["readback"]["lost"]}; series judged for growth {len(derived["growth"])}, '
            f'unbounded {len(derived["unbounded_series"])}. ')
    text += 'All gates of Phase3_Soak/validation.md hold. ' if passed else f'Failed gates: {", ".join(failing)}. '
    text += 'One 4-CPU VM serving and generating; no capacity, availability or longer-horizon claim.'
    if passed:
        row.update(status='passed', verified_receipt=str(manifest_path), decision=text)
        ledger['current_passed'] += 1
        ledger['new_passed'] += 1
        ledger['remaining'] -= 1
    else:
        row.update(status='failed_on_staging', verified_receipt=str(manifest_path), decision=text)
    ledger['updated_at_utc'] = datetime.now(timezone.utc).isoformat()
    dump(LEDGER, ledger)
    state = load('execution/STATE.json')
    state['scenarios'][SID] = dict(status=status if passed else 'failed_on_staging', evidence_path=str(manifest_path), scope=manifest['scope'], run_id=run,
                                   previous_state=state['scenarios'].get(SID))
    dump('execution/STATE.json', state)
    checklist, validation = ROOT/row['checklist_path'], ROOT/row['validation_path']
    old = '- [ ] `' + SID + '` —'
    body = checklist.read_text()
    assert body.count(old) == 1, 'checklist entry not found once'
    line = next(item for item in body.splitlines() if item.startswith(old))
    plain = unmarked(line)
    mark = ('- [x]', ' **Passed on staging**') if passed else ('- [ ]', ' **Failed on staging** (' + ', '.join(failing) + ')')
    checklist.write_text(body.replace(line, plain.replace('- [ ]', mark[0], 1) + mark[1] + ' — [receipt](../../../' + str(manifest_path) + ').'))
    body = validation.read_text()
    head = '### ' + SID + ' '
    section = body[body.index(head):]
    status_line = next(item for item in section.splitlines() if item.startswith('**Status:**'))
    verdict = 'passed on staging' if passed else 'failed on staging'
    validation.write_text(body[:body.index(head)] + section.replace(status_line, restated(
        status_line, f'**Status:** {verdict}, run {run} ([receipt](../../../{manifest_path})).'), 1))
    print(json.dumps({'recorded': SID, 'verdict': summary['verdict'], 'failing_gates': failing, 'receipt': str(manifest_path),
                      'counts': {k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')}}))


if __name__ == '__main__':
    main(*sys.argv[1:])

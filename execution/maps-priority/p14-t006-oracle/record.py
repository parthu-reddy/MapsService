#!/usr/bin/env python3
"""Record the P14-T006 step stress of record (Phase 3): passed or failed, never hidden.

    python3 execution/maps-priority/p14-t006-oracle/record.py <run id> [--check]
    python3 execution/maps-priority/p14-t006-oracle/record.py <run id> --check --scaled   # calibration dry run (Phase 2)

Re-derives every gate of Phase3_StepStress/validation.md from the run's raw response rows (streamed, never held), its
shards' ACL and read-back blocks and keeper rows, the per-second and 10-second samplers, the safety guard's lines and the
repository; not from the controller's summary. Every bound it judges by is restated below, not imported from the
controller, and was fixed in validation.md before the run (CP-117); the report carries that file's SHA-256.
- **Recordable:** the full `stress` stage (1,320 s after the 30 s warm-up, the frozen steps), no controller error other than
  a resumed interruption, validation.md unchanged since the run, and the report's own counts and percentiles agree with
  the rows. A bounded run is refused. A run the safety guard stopped is recorded as failed (`safety_limits_held`).
- **Gates:** each one in validation.md is judged; the verdict is `passed` only when all hold.
- **Writes:** evidence/P14/P14-T006/{step-stress-recovery.json, manifest.json}, audited with
  review_maps_core.audit_manifest (a failed run: the not-passed finding only).
- **Updates:** the ledger row (passed: counts move by one; failed: `failed_on_staging`, counts stay), execution/STATE.json,
  the OG28 checklist entry and validation status.
- **Reruns:** a failed verdict is superseded by a newer run's when a serving input (compose, Caddyfile, image pins)
  differs from the recorded receipt's; an identical rerun is refused, and a passed verdict is final. The superseded receipt and report
  are archived unchanged under evidence/P14/P14-T006/superseded/<run>/, and the ledger row's `attempts` keeps each one.
`--check` prints the re-derivation and writes nothing. `--scaled` (with --check only) judges a bounded calibration run
with every window scaled to its length (the steps the controller scaled); it is never a recording.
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

SID = 'P14-T006'
PLAN = Path('execution/maps-priority/p14-t006-oracle')
VALIDATION = PLAN/'Phase3_StepStress/validation.md'
RUNS = Path('evidence/P14/P14-T006/generator-runs')
EVIDENCE = Path('evidence/P14/P14-T006')
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
BUDGETS_FILE = 'config/contracts/workloads.v1.json'
WORKLOAD_FILE = 'config/operator/production-workload.v1.json'

# ---- the run (T1-T3)
SECONDS, WARMUP_SECONDS, SHARDS, ACTORS = 1320, 30, 10, 25
USERS = list(range(481, 491))
MIX = dict(map=200, postal=6, route=5, search=4, area_read=3, write=1, relation=1)
STEPS = ((300, 1), (120, 1.5), (120, 2), (180, 2.5), (600, 1))  # measured seconds and multiplier, after the warm-up
WINDOWS = ('warmup', 'baseline', 'step_1_5x', 'step_2x', 'hold_2_5x', 'recovery')
BASELINE, HOLD, RECOVERY = 1, 4, 5
START_SPREAD_S, SCHEDULE_TOLERANCE_MS = 0.05, 0.001
RESUMED_KINDS = ('RemoteError', 'TimeoutExpired', 'ControllerStopped')
# ---- recovery (T9): 120 s budget, then eight 60 s buckets; resources compared over the last 300 s
RECOVERY_BUDGET_S, BUCKET_S, LATE_RECOVERY_S = 120, 60, 300
# ---- probes and sessions (T3, T7)
ACL_FIRST_MS, ACL_STEP_MS, ACL_EVERY_MS = 5000, 1000, 10000
ACL_EXPECT = dict(acl_area_get_foreign=(404, 'NOT_FOUND'), acl_note_get_foreign=(404, 'NOT_FOUND'), acl_area_put_foreign=(404, 'NOT_FOUND'),
                  acl_area_get_anonymous=(401, None))
ACL_ORDER = ('acl_area_get_foreign', 'acl_note_get_foreign', 'acl_area_put_foreign', 'acl_area_get_anonymous')
ACL_ASSESSED_MIN = 0.5
SIGN_IN_BUDGET_PER_HOUR, SESSION_GAP_S, WRITE_LIMIT_PER_MINUTE, SETUP_PER_USER = 14, 180, 40, 4
# ---- errors, latency and saturation (gates 3, 5, 6, 8)
TARGET_OF = dict(map='dynamic_public_mvt', postal_neighbours='postal_neighbours', route_short='short_route', route_long='long_route',
                 search_text='forward_geocode', search_places='forward_geocode', search_reverse='reverse_geocode',
                 **{e: 'area_metadata' for e in ('area_get', 'area_list', 'note_get', 'area_create', 'area_update', 'note_create')})
NOT_MEASURED = ('immutable_tile_hit',)
ERROR_FRACTION_MAX_EXCLUSIVE = 0.005
EXPLICIT_STATUSES = (429, 503)
SATURATION_GOODPUT_MIN, SATURATION_HOST_BUSY_PCT = 0.95, 90
BUCKET_MIN_SAMPLES, RELATIVE_MIN_SAMPLES, RELATIVE_FACTOR, RELATIVE_SLACK_MS = 20, 100, 1.25, 10
HOST_BUSY_RECOVERY_SLACK_PCT = 10
MINIMUMS = dict(tile_cities=20, route_cities=10, search_places=10)  # postal: every circle in the pinned source (D25)
CLASSES = ('2xx', '4xx', '429', '5xx', 'timeout', 'transport', 'unsent')
# ---- limits and resources (gates 7, 9)
MIB = 1 << 20
MEMORY_LIMIT_FRACTION, SWAP_GROWTH_MAX, MIN_SERVICES = 0.9, 64 * MIB, 12
BOUNDED_FRACTION = 0.10
BOUNDED_MIN = dict(fds=16, threads=8, pids=8, established_in=16, established_out=16, time_wait=64, connections=4, idle_in_transaction=2,
                   locks_waiting=4, outbox_pending=8, outbox_pending_after_failed_attempt=2, delivery_jobs_open=2)
FAST_SAMPLE_GAP_MAX_S, SLOW_SAMPLE_GAP_MAX_S = 10, 30
INPUTS = ['scripts/performance/p14_oracle.py', 'scripts/performance/oracle_load.py', 'scripts/performance/soak_sampler.py',
          'scripts/performance/stress_guard.py', 'scripts/performance/mixed-public-load.mjs', 'scripts/performance/open-arrival.mjs',
          'scripts/performance/web-validators.mjs', 'scripts/performance/load_users.py', 'scripts/performance/load_users_vm.py',
          'scripts/performance/p14_keeper.py', 'tests/performance/test_p14_oracle.py', 'tests/performance/test_p14_t006_oracle.py',
          'tests/performance/p14-load.test.mjs', 'tests/performance/test_p14_t006_record.py', 'tests/performance/mutations/p14_t006.json',
          'tests/performance/mutations/p14_t006_record.json', str(PLAN/'record.py'), str(PLAN/'DECISIONS.md'), str(VALIDATION), BUDGETS_FILE,
          WORKLOAD_FILE, 'config/deploy/national-services.json', 'config/deploy/national-search-corpus.json', 'deploy/compose.production.json'] + \
         [f'deploy/pins/{n}.env' for n in ('app', 'gateway', 'release', 'valhalla', 'caddy', 'postgis', 'martin', 'public', 'nominatim')]
# What the stack served: a rerun is recordable only when one of these differs from the recorded run's receipt (T23).
SERVING_INPUTS = ['deploy/compose.production.json', 'deploy/Caddyfile.cloudflare'] + \
                 [f'deploy/pins/{n}.env' for n in ('app', 'gateway', 'release', 'valhalla', 'caddy', 'postgis', 'martin', 'public', 'nominatim')]
INPUTS += [p for p in SERVING_INPUTS if p not in INPUTS]
LIMITATIONS = [
    'Oracle staging (maps.labouffe.in), one 4-CPU arm64 VM serving and generating: the adopted small_pilot mix (200 logical '
    'tiles/s plus 20 dynamic operations/s, 25 logical actors) offered on one stepped open-arrival schedule (300 s at 1x, '
    '120 s at 1.5x, 120 s at 2x, a 180 s hold at 2.5x, 600 s back at 1x) in ten 0.3-CPU generator shards on the stack '
    'ingress network. The generator shares the VM it saturates: no separate generator host exists (user, 16 Dec 2026, '
    'H28-GEN), so generator lateness at saturation is reported apart from the stack\'s backpressure (T12). capacity_rated '
    'and production_ready stay false.',
    'Saturation here is this VM\'s with the co-located generator; the multipliers and the 120 s recovery budget were fixed '
    'by the agent before the run (DECISIONS T2, T9), not adopted operator numbers.',
    'No edge or cache is on this path: the origin answered every logical tile; immutable_tile_hit is not measured (D23, D24).',
    'Private responses were probed by ACL probes in every step and by id-specific reads; an area list is checked for shape, '
    'not membership (T7).',
    'Load users are ten seeded Dev customers signed in through the Dev OTP lookup and kept signed in by each shard\'s '
    'keeper; their writes were removed after the run. Saved routes were not exercised (D2).',
    'Response rows stay local and are bound by SHA-256 in step-stress-recovery.json; the committed run files are the '
    'controller report, per-shard results and configs, keeper session rows, both samplers\' records and the guard\'s lines.',
]


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT/path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


RATED = module('execution/maps-priority/p14-t005-oracle/record.py', 'p14_t005_record')  # repository context and helpers (D25)
SMOKE = module('execution/maps-priority/p14-t004-oracle/record.py', 'p14_t004_record')  # the restated cycle and assignment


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
    return ordered[max(1, math.ceil(.95 * len(ordered))) - 1] if ordered else None


def acl_offsets(index, window_ms):
    return list(range(ACL_FIRST_MS + ACL_STEP_MS * index, window_ms, ACL_EVERY_MS))


class Spec:
    """The stepped schedule being judged: the frozen steps, or (--scaled) a bounded run's steps scaled to its length as
    the controller scales them. Windows, the recovery buckets and the late-recovery span scale with it."""
    def __init__(self, seconds, scaled=False):
        self.seconds, self.scaled = seconds, scaled
        full = sum(n for n, _ in STEPS)
        if scaled:
            lengths = [max(1, round(n * seconds / full)) for n, _ in STEPS]
            lengths[-1] += seconds - sum(lengths)
        else:
            lengths = [n for n, _ in STEPS]
        self.scale = seconds / full if scaled else 1
        self.plan = [[WARMUP_SECONDS, 1]] + [[n, m] for n, (_, m) in zip(lengths, STEPS)]
        rate = sum(MIX.values())
        self.starts, self.firsts, self.rates, self.offers, t, n = [], [], [], [], 0, 0
        for length, multiplier in self.plan:
            self.starts.append(t)
            self.firsts.append(n)
            self.rates.append(rate * multiplier)
            self.offers.append(round(rate * multiplier * length))
            t += length * 1000
            n += self.offers[-1]
        self.total, self.count, self.end_ms = seconds + WARMUP_SECONDS, n, t
        self.bucket_ms = BUCKET_S * 1000 * self.scale
        self.budget_buckets = round(RECOVERY_BUDGET_S / BUCKET_S)
        self.recovery_buckets = round(self.plan[RECOVERY][0] * 1000 / self.bucket_ms) if self.plan[RECOVERY][0] * 1000 >= self.bucket_ms else 1
        self.late = (self.end_ms - LATE_RECOVERY_S * 1000 * self.scale, self.end_ms)

    def window(self, g):
        return max(i for i, first in enumerate(self.firsts) if first <= g)

    def at(self, g):
        i = self.window(g)
        return self.starts[i] + (g - self.firsts[i]) * 1000 / self.rates[i]

    def window_of_ms(self, ms):
        return max(i for i, start in enumerate(self.starts) if start <= ms)

    def span(self, w):
        return self.starts[w], self.starts[w + 1] if w + 1 < len(self.starts) else self.end_ms

    def recovery_bucket(self, ms):
        """The 60 s bucket of the recovery step (0 is the first after the return), or None outside it."""
        if ms < self.starts[RECOVERY]:
            return None
        return min(self.recovery_buckets - 1, int((ms - self.starts[RECOVERY]) // self.bucket_ms))


# ------------------------------------------------------------------ rows
def read_rows(folder, stage):
    """Yields every response row of the stage, streaming each shard's file, and returns {file: sha256}."""
    hashes = {}
    for k in range(SHARDS):
        name = Path(folder)/f'{stage}-{k}-responses.jsonl.gz'
        if not name.exists():
            continue
        digest = hashlib.sha256()
        with open(name, 'rb') as raw:
            for block in iter(lambda: raw.read(1 << 20), b''):
                digest.update(block)
        hashes[str(name.relative_to(ROOT) if name.is_relative_to(ROOT) else name)] = digest.hexdigest()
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


def answer_class(row, cls):
    """The class of the answer the generator got: a 2xx whose body did not arrive within the timeout was never answered,
    so it is a timeout, not a wrong answer (T15). cls is the status class the row carries (RATED.status_class, which
    P14-T005's re-derivation shares and the controller's counts use), kept unchanged for that comparison."""
    return 'timeout' if cls == '2xx' and row.get('error_kind') == 'timeout' else cls


def outcome(row, cls):
    """ok, explicit (429/503 with a refusal code), incorrect_2xx, unsent or unexplained; cls is the answer class."""
    if row.get('unsent'):
        return 'unsent'
    if cls == '2xx':
        return 'ok' if row.get('correct') else 'incorrect_2xx'
    if row.get('status') in EXPLICIT_STATUSES and row.get('refusal_code'):
        return 'explicit'
    return 'unexplained'


def tally():
    return dict(offered=0, ok=0, explicit=0, unexplained=0, incorrect_2xx=0, unsent=0, classes={}, refusals={}, unsent_by_reason={})


def add(t, row, cls, out):
    t['offered'] += 1
    t[out] += 1
    t['classes'][cls] = t['classes'].get(cls, 0) + 1
    if row.get('refusal_code'):
        t['refusals'][row['refusal_code']] = t['refusals'].get(row['refusal_code'], 0) + 1
    if out == 'unsent':
        reason = row.get('error_kind') or 'unsent'
        t['unsent_by_reason'][reason] = t['unsent_by_reason'].get(reason, 0) + 1


def rows_pass(rows, ctx, spec):
    """One pass over every row: schedule coverage (offer, kind, actor, case, endpoint, user, class, step, instant), per
    endpoint full-window statistics, per window and per recovery bucket outcomes and latency, writes per user by instant,
    creates, notes and geography."""
    assign = SMOKE.assignment(ctx['cycle'])
    seen = bytearray(spec.count)
    warmup_ms = WARMUP_SECONDS * 1000
    endpoints, latency, windows, buckets = {}, {}, {}, {}
    kinds, actors, bad = {}, set(), []
    geo = dict(tile_cities=set(), postal_circles=set(), route_cities=set(), search_places=set())
    writes, creates, notes = {}, {}, {}
    warmup_rows, unnamed = 0, 0
    for row in rows:
        g = row['offer']
        if not 0 <= g < spec.count or seen[g]:
            bad.append(f'offer {g} outside the schedule or repeated')
            continue
        seen[g] = 1
        kind, k = assign(g)
        endpoint = row.get('endpoint')
        w = spec.window(g)
        if row['kind'] != kind:
            bad.append(f'offer {g}: kind {row["kind"]} where the schedule has {kind}')
        if row.get('step') != w:
            bad.append(f'offer {g}: step {row.get("step")} where the schedule has {w}')
        if abs(row['scheduled_ms'] - spec.at(g)) > SCHEDULE_TOLERANCE_MS:
            bad.append(f'offer {g}: scheduled at {row["scheduled_ms"]} ms where the schedule has {spec.at(g)}')
        cls = RATED.status_class(row)
        if cls != row.get('status_class'):
            bad.append(f'offer {g}: class {row.get("status_class")} where status gives {cls}')
        if row['logical_actor'] != g % ACTORS:
            bad.append(f'offer {g}: actor {row["logical_actor"]}')
        answer = answer_class(row, cls)
        out = outcome(row, answer)
        unnamed += row.get('status') in EXPLICIT_STATUSES and not row.get('refusal_code')
        e = endpoints.setdefault(endpoint, dict(kind=kind, offered=0, correct=0, classes={}, answers={}, refusals={}, bytes=0, incorrect_2xx=0))
        e['offered'] += 1
        e['correct'] += bool(row.get('correct')) and not row.get('unsent')
        e['classes'][cls] = e['classes'].get(cls, 0) + 1
        e['answers'][answer] = e['answers'].get(answer, 0) + 1
        e['bytes'] += row.get('bytes') or 0
        e['incorrect_2xx'] += out == 'incorrect_2xx'
        if row.get('refusal_code'):
            e['refusals'][row['refusal_code']] = e['refusals'].get(row['refusal_code'], 0) + 1
        kinds[kind] = kinds.get(kind, 0) + 1
        actors.add(row['logical_actor'])
        add(windows.setdefault((w, endpoint), tally()), row, answer, out)
        b = spec.recovery_bucket(row['scheduled_ms'])
        if b is not None:
            add(buckets.setdefault((b, endpoint), tally()), row, answer, out)
        if not row.get('unsent'):
            value = row['offered_elapsed_ms']
            latency.setdefault(('w', w, endpoint), array.array('d')).append(value)
            if b is not None:
                latency.setdefault(('b', b, endpoint), array.array('d')).append(value)
                if b >= spec.budget_buckets:
                    latency.setdefault(('r', endpoint), array.array('d')).append(value)
            if row['scheduled_ms'] >= warmup_ms:
                latency.setdefault(('all', endpoint), array.array('d')).append(value)
        if row['scheduled_ms'] < warmup_ms:
            warmup_rows += 1
        if kind in ('write', 'relation', 'area_read'):
            user = row.get('user')
            if user != USERS[k % len(USERS)]:
                bad.append(f'offer {g}: {kind} by user {user} where the schedule has {USERS[k % len(USERS)]}')
            if kind != 'area_read':
                writes.setdefault(user, []).append(row['scheduled_ms'])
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
    missing = spec.count - sum(seen)
    if bad or missing:
        raise SystemExit(f'not recordable: {len(bad)} rows disagree with the schedule ({"; ".join(bad[:3])}); {missing} offers have no row')
    for name, e in endpoints.items():
        values = latency.get(('all', name), array.array('d'))
        e.update(measured=len(values), **ranks(values), mean_bytes=round(e.pop('bytes') / e['offered']))
        e['counts'] = {c: e['answers'].get(c, 0) for c in CLASSES}  # by answer: a 2xx whose body timed out counts as a timeout
    return dict(endpoints=endpoints, windows=windows, buckets=buckets, latency=latency, kinds=kinds, actors=len(actors), unnamed_refusals=unnamed,
                geo={k: len(v - {None}) for k, v in geo.items()}, writes=writes, creates=creates, notes=notes, warmup_rows=warmup_rows)


def combine(tallies):
    out = tally()
    for t in tallies:
        for key in ('offered', 'ok', 'explicit', 'unexplained', 'incorrect_2xx', 'unsent'):
            out[key] += t[key]
        for key in ('classes', 'refusals', 'unsent_by_reason'):
            for name, n in t[key].items():
                out[key][name] = out[key].get(name, 0) + n
    return out


def populations(groups, select):
    """{'dynamic': tally, 'tiles': tally} over the (window or bucket, endpoint) tallies whose first key `select` takes."""
    out = dict(dynamic=[], tiles=[])
    for (w, endpoint), t in groups.items():
        if select(w):
            out['tiles' if endpoint == 'map' else 'dynamic'].append(t)
    return {k: combine(v) for k, v in out.items()}


def fraction(t):
    return t['unexplained'] / t['offered'] if t['offered'] else None


def within(target, stats):
    return stats['p95_ms'] is not None and stats['p95_ms'] <= target['p95_ms'] and (target.get('p99_ms') is None or stats['p99_ms'] <= target['p99_ms'])


def latency_verdicts(targets, latency, key, minimum=1):
    """{endpoint: {p95_ms, p99_ms, measured, met}} for every mapped endpoint with at least `minimum` measured requests under
    `key(endpoint)`; met is None (not judged) below it."""
    out = {}
    for endpoint, tid in sorted(TARGET_OF.items()):
        if tid in NOT_MEASURED or tid not in targets:
            continue
        values = latency.get(key(endpoint))
        if not values:
            continue
        stats = ranks(values)
        out[endpoint] = dict(stats, measured=len(values), target=tid, met=within(targets[tid], stats) if len(values) >= minimum else None)
    return out


# ------------------------------------------------------------------ samplers
def host_busy(fast_text):
    """[(t, busy %)] per second from the per-second sampler's /proc/stat lines (user..steal), as oracle_load.resources
    reads them, restated."""
    samples, current = [], None
    for line in fast_text.splitlines():
        kind, _, rest = line.partition(' ')
        if kind == 't':
            current = dict(t=float(rest))
            samples.append(current)
        elif kind == 'cpu' and current is not None:
            current['cpu'] = [int(x) for x in rest.split()]
    out = []
    for before, after in zip(samples, samples[1:]):
        if 'cpu' in before and 'cpu' in after:
            delta = [b - a for a, b in zip(before['cpu'], after['cpu'])]
            total = sum(delta[:8]) or 1
            out.append((after['t'], 100 * (total - delta[3] - delta[4]) / total))
    return out


def mean_busy(busy, start, end):
    values = [v for t, v in busy if start < t <= end]
    return sum(values) / len(values) if values else None


def sample_coverage(fast_text, slow, window):
    """Longest gap of each sampler inside the window, edges included, and the slow sampler's count and errors."""
    fast = sorted(float(line[2:]) for line in fast_text.splitlines() if line.startswith('t '))

    def gap(times):
        inside = [t for t in times if window[0] <= t <= window[1]]
        edges = [window[0]] + inside + [window[1]]
        return round(max(b - a for a, b in zip(edges, edges[1:])), 1), len(inside)
    fast_gap, fast_n = gap(fast)
    slow_gap, slow_n = gap(sorted(line['t'] for line in slow))
    return dict(fast_max_gap_s=fast_gap, fast_samples=fast_n, slow_max_gap_s=slow_gap, slow_samples=slow_n,
                slow_errors=sum(1 for line in slow if line.get('errors') and window[0] <= line['t'] <= window[1]))


def slow_series(slow, start_epoch, end_ms):
    """{name: [(ms after the start instant, value)]} and the containers' memory limits, from the 10-second samples."""
    out, limits = {}, {}

    def put(name, t, value):
        if value is not None:
            out.setdefault(name, []).append((t, value))
    for line in slow:
        t = (line['t'] - start_epoch) * 1000
        if not 0 <= t <= end_ms or not line.get('containers') or not line.get('host') or not line.get('database'):
            continue
        db = line['database']
        for service, c in line['containers'].items():
            put(f'memory:{service}', t, (c.get('anon') or 0) + (c.get('shmem') or 0))
            limits[service] = c.get('memory_max')
            for key in ('fds', 'threads', 'pids', 'established_in', 'established_out', 'time_wait'):
                put(f'bounded:{service}:{key}', t, c.get(key))
            put(f'restarts:{service}', t, c.get('restarts'))
        connections = db.get('connections_by_state') or {}
        put('bounded:database:connections', t, sum(connections.values()))
        put('bounded:database:idle_in_transaction', t, sum(v for k, v in connections.items() if k.startswith('idle in transaction')))
        outbox = db.get('outbox') or {}
        put('bounded:database:outbox_pending', t, outbox.get('pending'))
        put('bounded:database:outbox_pending_after_failed_attempt', t, outbox.get('pending_after_failed_attempt'))
        put('bounded:database:delivery_jobs_open', t, sum(v for k, v in (db.get('delivery_jobs') or {}).items() if k != 'complete'))
        put('bounded:database:locks_waiting', t, db.get('locks_waiting'))
        put('zero:database:outbox_dead_lettered', t, outbox.get('dead_lettered'))
        put('swap:host:swap_used', t, line['host'].get('swap_used'))
    return out, limits


def judge_limits(series, limits):
    """Gate 7 over the whole window: restarts, disappearance, memory against limits, dead letters, swap growth."""
    problems = []
    services = sorted(n.split(':')[1] for n in series if n.startswith('memory:'))
    times = sorted({t for points in series.values() for t, _ in points})
    for service in services:
        restarts = [v for _, v in series.get(f'restarts:{service}', [])]
        if restarts and max(restarts) > restarts[0]:
            problems.append(f'{service} restarted')
        seen = [t for t, _ in series[f'memory:{service}']]
        if times and seen[-1] < times[-1]:
            problems.append(f'{service} disappeared')
        limit = limits.get(service)
        peak = max(v for _, v in series[f'memory:{service}'])
        if limit and peak > MEMORY_LIMIT_FRACTION * limit:
            problems.append(f'{service} memory {peak} over {MEMORY_LIMIT_FRACTION} of {limit}')
    dead = [v for _, v in series.get('zero:database:outbox_dead_lettered', [])]
    if not dead or max(dead) > dead[0]:
        problems.append('outbox dead letters rose or were not sampled')
    swap = [v for _, v in series.get('swap:host:swap_used', [])]
    if not swap or max(swap) - swap[0] > SWAP_GROWTH_MAX:
        problems.append('swap grew or was not sampled')
    if len(services) < MIN_SERVICES:
        problems.append(f'{len(services)} services sampled')
    return problems, services


def judge_resources(series, spec):
    """Gate 9's bounded series: the late-recovery median against the baseline maximum plus the tolerance."""
    base, late = spec.span(BASELINE), spec.late
    out = {}
    for name, points in sorted(series.items()):
        if not name.startswith('bounded:'):
            continue
        key = name.rsplit(':', 1)[1]
        before = [v for t, v in points if base[0] <= t < base[1]]
        after = [v for t, v in points if late[0] <= t <= late[1]]
        if not before or not after:
            out[name] = dict(verdict='unsampled')
            continue
        tolerance = max(BOUNDED_MIN[key], math.ceil(BOUNDED_FRACTION * abs(p95(before))))
        peak = max(v for t, v in points if base[0] <= t <= late[1])
        recovered = median(after) <= max(before) + tolerance
        out[name] = dict(baseline_max=max(before), baseline_p95=p95(before), stress_max=peak, late_median=median(after), tolerance=tolerance,
                         verdict='recovered' if recovered else 'not_recovered')
    return out


def guard_summary(lines):
    started = next((x for x in lines if x.get('event') == 'started'), None) or {}
    return dict(started=bool(started) and started.get('error_kind') is None, services=started.get('services') or [],
                tripped=sorted({r for x in lines if x.get('event') == 'tripped' for r in x.get('reasons') or []}),
                stopped=any(x.get('event') == 'stopped' for x in lines))


# ------------------------------------------------------------------ the whole re-derivation
def context_for(report, spec):
    ctx = RATED.context_for(dict(report, seconds=spec.seconds))
    ctx['cycle'] = SMOKE.cycle(MIX)
    ctx['expected_kinds'] = {}
    for g in range(spec.count):
        kind = ctx['cycle'][g % len(ctx['cycle'])]
        ctx['expected_kinds'][kind] = ctx['expected_kinds'].get(kind, 0) + 1
    ctx['validation_sha256'] = sha(VALIDATION)
    return ctx


def recordable(report, results, ctx, spec):
    if report.get('procedure') != SID or (not spec.scaled and (report.get('stage') != 'stress' or report.get('seconds') != SECONDS)):
        raise SystemExit(f'refused: not the {SID} stress stage (stage={report.get("stage")!r}, seconds={report.get("seconds")!r}); '
                         'a bounded run is never the step stress of record')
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
        problems.append('placement warm-up, shards or users differ from T3')
    if report.get('steps') != spec.plan:
        problems.append(f'report steps {report.get("steps")!r} are not the plan {spec.plan!r}')
    stage = (report.get('stages') or {}).get(stage_name)
    if not stage or len(results) != SHARDS or not all(results):
        raise SystemExit('not recordable: ' + '; '.join(problems + ['the stage or a shard result is missing']))
    starts = [datetime.fromisoformat(r['started_at_utc'].replace('Z', '+00:00')).timestamp() for r in results if r.get('started_at_utc')]
    if len(starts) != SHARDS or max(starts) - min(starts) > START_SPREAD_S:
        problems.append('shards did not share one start instant')
    if problems:
        raise SystemExit('not recordable: ' + '; '.join(problems))
    return stage


def judge_acl(results, spec):
    """Gate 11: every probe on its schedule, no breach, at least half of each window's probes assessed, and every
    other probe refused explicitly or unanswered."""
    rows, bad = [], []
    window_ms = spec.end_ms
    per = {w: dict(probes=0, assessed=0) for w in range(len(WINDOWS))}
    for k, result in enumerate(results):
        got = (result.get('acl') or {}).get('rows') or []
        offsets = acl_offsets(k, window_ms)
        if len(got) != len(offsets):
            bad.append(f'shard {k}: {len(got)} probes, schedule {len(offsets)}')
        for j, probe in enumerate(got):
            name = ACL_ORDER[j % 4]
            status, code = ACL_EXPECT[name]
            peer = None if name == 'acl_area_get_anonymous' else USERS[(k + 1 + j % (SHARDS - 1)) % SHARDS]
            at = offsets[j] if j < len(offsets) else None
            if probe.get('probe') != name or probe.get('user') != USERS[k] or probe.get('peer') != peer or probe.get('scheduled_ms') != at:
                bad.append(f'shard {k} probe {j}: not the scheduled {name}')
            got_status = probe.get('status')
            assessed = got_status == status and (code is None or probe.get('refusal_code') == code)
            breach = got_status is not None and 200 <= got_status < 300
            refused = got_status in EXPLICIT_STATUSES and bool(probe.get('refusal_code'))
            unanswered = got_status is None or got_status >= 500
            if breach:
                bad.append(f'shard {k} probe {j} ({name}): breach, status {got_status}')
            elif not (assessed or refused or unanswered):
                bad.append(f'shard {k} probe {j} ({name}): wrong status {got_status} {probe.get("refusal_code")}')
            if at is not None:
                w = spec.window_of_ms(at)
                per[w]['probes'] += 1
                per[w]['assessed'] += assessed
            rows.append(dict(probe=name, user=probe.get('user'), status=got_status, scheduled_ms=probe.get('scheduled_ms'), assessed=assessed, breach=breach,
                             refused=refused, refused_attempts=probe.get('refused_attempts') or 0))
    for w, n in per.items():
        n['fraction'] = n['assessed'] / n['probes'] if n['probes'] else None
        if not n['probes'] or n['fraction'] < ACL_ASSESSED_MIN:
            bad.append(f'{WINDOWS[w]}: {n["assessed"]} of {n["probes"]} probes assessed')
    expected = sum(len(acl_offsets(k, window_ms)) for k in range(SHARDS))
    return rows, bad, expected, {WINDOWS[w]: n for w, n in per.items()}


def judge_readback(results, r):
    bad, back = [], dict(rows=0, lost=0, uncertain=0, unacknowledged_creates=0, refused_attempts=0)
    for k, result in enumerate(results):
        b = result.get('readback') or {}
        user, got = USERS[k], b.get('rows') or []
        items = SETUP_PER_USER + r['creates'].get(user, 0) + r['notes'].get(user, 0)
        lost = sum(1 for x in got if x.get('status') == 404 or (x.get('status') == 200 and isinstance(x.get('revision'), int) and x['revision'] < x['expected_revision']))
        for key in ('uncertain', 'unacknowledged_creates', 'refused_attempts'):
            back[key] += b.get(key) or 0
        back['lost'] += lost
        back['rows'] += len(got)
        if [x for x in got if x.get('slot') == 'a' and x.get('revision') != 1]:
            bad.append(f'shard {k}: area A changed: a foreign PUT committed')
        if b.get('complete') is not True or lost or b.get('lost') != lost or len(got) + (b.get('unacknowledged_creates') or 0) != items or \
                not all(x.get('status') == 200 and x.get('correct') for x in got):
            bad.append(f'shard {k}: complete={b.get("complete")} lost={lost} rows={len(got)}+{b.get("unacknowledged_creates")} expected {items}')
    return back, bad


def judge_sessions(keepers_text, acl_rows, r, window_end):
    sessions, bad = {}, []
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
            bad.append(f'shard {k}: {sessions[k]}')
    peak = {}
    for user in USERS:
        times = sorted(r['writes'].get(user, []) + [x['scheduled_ms'] for x in acl_rows if x['probe'] == 'acl_area_put_foreign' and x['user'] == user])
        most, lo = 0, 0
        for hi, t in enumerate(times):
            while t - times[lo] >= 60000:
                lo += 1
            most = max(most, hi - lo + 1)
        peak[user] = most
    return sessions, bad, peak


def rederive(report, rows, results, keepers_text, fast_text, slow, ctx, spec):
    """(derived, gates). Raises SystemExit when the run is not recordable; a failed gate is returned, never raised."""
    stage = recordable(report, results, ctx, spec)
    gates = {}
    gates['workload_adopted_and_steps_frozen'] = report.get('workload_sha256') == ctx['workload_sha256'] and \
        ctx['budgets_sha256'] == ctx['adopted_budgets_sha256'] and report.get('mix') == MIX and \
        report.get('cycle_sha256') == hashlib.sha256(json.dumps(ctx['cycle']).encode()).hexdigest()
    r = rows_pass(rows, ctx, spec)
    endpoints, latency, targets = r['endpoints'], r['latency'], ctx['targets']
    reported = stage['endpoints']
    if set(endpoints) != set(reported) or any(
            tuple(reported[n].get(k) for k in ('offered', 'correct', 'classes', 'measured', 'p50_ms', 'p95_ms', 'p99_ms', 'max_ms')) !=
            tuple(e[k] for k in ('offered', 'correct', 'classes', 'measured', 'p50_ms', 'p95_ms', 'p99_ms', 'max_ms')) for n, e in endpoints.items()):
        raise SystemExit('not recordable: the report\'s counts or percentiles differ from the rows')
    start = stage['start_epoch']
    window = (start, start + spec.total)
    by_window = {w: populations(r['windows'], lambda x, w=w: x == w) for w in range(len(WINDOWS))}
    offers_by_window = [sum(t['offered'] for (w, _), t in r['windows'].items() if w == i) for i in range(len(WINDOWS))]

    # 2. Full window: the whole window ran and both samplers covered it. Every scheduled offer once, and so every step its
    # count (offers_by_window), is already a condition of recording at all: rows_pass refuses a missing or repeated offer.
    coverage = sample_coverage(fast_text, slow, window)
    gates['full_window_covered'] = r['kinds'] == ctx['expected_kinds'] and r['actors'] == ACTORS and \
        stage.get('offered') == spec.count and all((x.get('elapsed_seconds') or 0) >= spec.total for x in results) and r['warmup_rows'] > 0 and \
        coverage['fast_max_gap_s'] <= FAST_SAMPLE_GAP_MAX_S and coverage['slow_max_gap_s'] <= SLOW_SAMPLE_GAP_MAX_S and coverage['slow_errors'] == 0

    # 3. Saturation reached in the hold.
    busy = host_busy(fast_text)
    hold_span, base_span = spec.span(HOLD), spec.span(BASELINE)
    hold = combine(by_window[HOLD].values())
    hold_latency = latency_verdicts(targets, latency, lambda e: ('w', HOLD, e))
    hold_busy = mean_busy(busy, start + hold_span[0] / 1000, start + hold_span[1] / 1000)
    saturation = dict(explicit_refusals=hold['explicit'], endpoints_over_target=sorted(e for e, v in hold_latency.items() if v['met'] is False),
                      goodput=hold['ok'] / hold['offered'] if hold['offered'] else None, host_busy_mean_pct=hold_busy)
    gates['saturation_reached'] = saturation['explicit_refusals'] > 0 or bool(saturation['endpoints_over_target']) or \
        (saturation['goodput'] is not None and saturation['goodput'] < SATURATION_GOODPUT_MIN) or \
        (hold_busy is not None and hold_busy >= SATURATION_HOST_BUSY_PCT)

    # 4. No offer dropped, by reason.
    unsent = combine(t for t in r['windows'].values())['unsent_by_reason']
    gates['no_offer_dropped'] = not unsent

    # 5. Backpressure explicit in every window.
    error_windows = {WINDOWS[w]: {p: dict(offered=t['offered'], unexplained=t['unexplained'], explicit=t['explicit'], fraction=fraction(t))
                                  for p, t in by_window[w].items()} for w in range(len(WINDOWS))}
    gates['backpressure_explicit'] = r['unnamed_refusals'] == 0 and all(
        v['offered'] and v['fraction'] < ERROR_FRACTION_MAX_EXCLUSIVE for pops in error_windows.values() for v in pops.values())

    # 6. The baseline is the adopted baseline.
    base = by_window[BASELINE]
    base_latency = latency_verdicts(targets, latency, lambda e: ('w', BASELINE, e))
    gates['baseline_within_adopted_targets'] = all(t['explicit'] == 0 and t['offered'] and fraction(t) < ERROR_FRACTION_MAX_EXCLUSIVE for t in base.values()) and \
        bool(base_latency) and all(v['met'] for v in base_latency.values())

    # 7. Limits bounded under stress.
    series, limits = slow_series(slow, start, spec.end_ms)
    limit_problems, services = judge_limits(series, limits)
    gates['limits_bounded_under_stress'] = not limit_problems

    # 8. Latency and errors recovered within the budget.
    recovery = []
    for b in range(spec.recovery_buckets):
        pops = populations(r['buckets'], lambda x, b=b: x == b)
        lat = latency_verdicts(targets, latency, lambda e, b=b: ('b', b, e), BUCKET_MIN_SAMPLES)
        # The gate judges `answered` per bucket and latency over the whole window (T26); `passed` adds the bucket's latency.
        answered = all(t['explicit'] == 0 and t['offered'] and fraction(t) < ERROR_FRACTION_MAX_EXCLUSIVE for t in pops.values())
        ok = answered and all(v['met'] is not False for v in lat.values())
        recovery.append(dict(bucket=b, from_s=round(b * spec.bucket_ms / 1000, 3), passed=ok, answered=answered, populations={p: dict(offered=t['offered'], explicit=t['explicit'],
                             unexplained=t['unexplained']) for p, t in pops.items()}, failed_endpoints=sorted(e for e, v in lat.items() if v['met'] is False)))
    first_good = next((b for b in range(spec.recovery_buckets) if all(x['passed'] for x in recovery[b:])), None)
    recovered_latency = latency_verdicts(targets, latency, lambda e: ('r', e))
    relative = {}
    for name in sorted(endpoints):
        before, after = latency.get(('w', BASELINE, name)), latency.get(('r', name))
        if before and after and len(before) >= RELATIVE_MIN_SAMPLES and len(after) >= RELATIVE_MIN_SAMPLES:
            b95, a95 = ranks(before)['p95_ms'], ranks(after)['p95_ms']
            relative[name] = dict(baseline_p95_ms=b95, recovered_p95_ms=a95, allowed_ms=RELATIVE_FACTOR * b95 + RELATIVE_SLACK_MS,
                                  met=a95 <= RELATIVE_FACTOR * b95 + RELATIVE_SLACK_MS)
    gates['latency_recovered_within_budget'] = all(x['answered'] for x in recovery[spec.budget_buckets:]) and \
        bool(recovered_latency) and all(v['met'] for v in recovered_latency.values()) and bool(relative) and all(v['met'] for v in relative.values())

    # 9. Resources recovered.
    recovered_span = (spec.starts[RECOVERY] + spec.budget_buckets * spec.bucket_ms, spec.end_ms)
    busy_base = mean_busy(busy, start + base_span[0] / 1000, start + base_span[1] / 1000)
    busy_recovered = mean_busy(busy, start + recovered_span[0] / 1000, start + recovered_span[1] / 1000)
    resources = judge_resources(series, spec)
    expected_series = {f'bounded:{s}:{k}' for s in services for k in ('fds', 'threads', 'pids', 'established_in', 'established_out', 'time_wait')} | \
        {f'bounded:database:{k}' for k in ('connections', 'idle_in_transaction', 'locks_waiting', 'outbox_pending', 'outbox_pending_after_failed_attempt',
                                            'delivery_jobs_open')}
    gates['resources_recovered'] = busy_base is not None and busy_recovered is not None and busy_recovered <= busy_base + HOST_BUSY_RECOVERY_SLACK_PCT and \
        expected_series <= set(resources) and all(v['verdict'] == 'recovered' for v in resources.values())

    # 10. No incorrect 2xx anywhere.
    gates['no_incorrect_2xx'] = sum(e['incorrect_2xx'] for e in endpoints.values()) == 0

    # 11. No private response mixed.
    acl_rows, acl_bad, expected_probes, acl_windows = judge_acl(results, spec)
    gates['no_private_response_mixed'] = len(acl_rows) == expected_probes and not acl_bad

    # 12. No acknowledged write lost.
    back, back_bad = judge_readback(results, r)
    gates['no_acknowledged_write_lost'] = not back_bad

    # 13. Sessions and quota.
    sessions, session_bad, peak = judge_sessions(keepers_text, acl_rows, r, window[1])
    setup = stage.get('setup') or []
    gates['sessions_within_budget_and_quota'] = not session_bad and sorted(r['writes']) == USERS and max(peak.values()) <= WRITE_LIMIT_PER_MINUTE and \
        len(setup) == SETUP_PER_USER * len(USERS) and all(s.get('correct') for s in setup)

    # 14. Cleanup, release and containers.
    clean = {}
    for name in ('cleanup_before', 'cleanup_after'):
        c = report.get(name) or {}
        removed = c.get('cleanup') or {}
        clean[name] = c.get('error_kind') is None and removed.get('ok') is True and bool(removed.get('remaining')) and not any(removed['remaining'].values())
    deleted = ((report.get('cleanup_after') or {}).get('cleanup') or {}).get('deleted', 0)
    creates_ok = sum((endpoints.get(n) or {}).get('correct', 0) for n in ('area_create', 'note_create'))
    gates['cleanup_zero_release_and_containers_unchanged'] = all(clean.values()) and deleted >= creates_ok + SETUP_PER_USER * len(USERS) and \
        bool(report['before'].get('release')) and report['before'].get('release') == report['after'].get('release') and \
        bool(report['before'].get('containers')) and report['before'].get('containers') == report['after'].get('containers')

    # 15. Geography.
    minimums = dict(MINIMUMS, postal_circles=ctx['minimums']['postal_circles'])
    gates['geography_minimums'] = all(r['geo'][k] >= v for k, v in minimums.items())

    count = {c: sum(e['counts'][c] for e in endpoints.values()) for c in CLASSES}
    derived = dict(
        offers=spec.count, mix=MIX, steps=spec.plan, offers_by_window=dict(zip(WINDOWS, offers_by_window)), counts=count,
        endpoints=dict(sorted(endpoints.items())), windows=error_windows,
        window_latency={WINDOWS[w]: {key[2]: ranks(v) | dict(measured=len(v)) for key, v in latency.items() if key[0] == 'w' and key[1] == w}
                        for w in range(len(WINDOWS))},
        saturation=saturation, unsent_by_reason=unsent, unnamed_refusals=r['unnamed_refusals'],
        baseline_latency=base_latency, recovery_buckets=recovery, recovery_budget_s=RECOVERY_BUDGET_S * spec.scale,
        time_to_recover_s=None if first_good is None else round(first_good * spec.bucket_ms / 1000, 3),
        recovered_latency=recovered_latency, relative_latency=relative,
        host_busy_mean_pct=dict(baseline=busy_base, hold=hold_busy, recovered=busy_recovered),
        limits=dict(problems=limit_problems, services=services), resources=resources, coverage=coverage, warmup_rows=r['warmup_rows'],
        acl=dict(probes=len(acl_rows), expected=expected_probes, breaches=sum(1 for x in acl_rows if x['breach']), windows=acl_windows,
                 refused_attempts=sum(x['refused_attempts'] for x in acl_rows), problems=acl_bad[:20]),
        readback=dict(back, problems=back_bad), sessions=sessions, session_problems=session_bad, peak_writes_per_minute=peak,
        geography=dict(observed=r['geo'], minimums=minimums), cleanup=clean, deleted=deleted, scaled=spec.scaled)
    return derived, gates


def safety_stop(report, rows, spec):
    """A run the guard stopped (T4): recorded failed with the limits it crossed and whatever rows exist, by window."""
    windows = {}
    for row in rows:
        g = row.get('offer')
        w = spec.window(g) if isinstance(g, int) and 0 <= g < spec.count else None
        t = windows.setdefault(WINDOWS[w] if w is not None else 'outside', dict(rows=0, classes={}))
        t['rows'] += 1
        cls = RATED.status_class(row)
        t['classes'][cls] = t['classes'].get(cls, 0) + 1
    return dict(guard=report.get('guard'), rows_by_window=windows, steps=spec.plan, offers=spec.count, scaled=spec.scaled), dict(safety_limits_held=False)


def check(run, scaled=False):
    folder = ROOT/RUNS/run
    report = json.loads((folder/'report.json').read_text())
    spec = Spec(report.get('seconds') or 0, scaled)
    if not scaled and (report.get('stage') != 'stress' or report.get('seconds') != SECONDS):
        recordable(report, [], {}, spec)  # refuses before reading anything else
    stage = report['stage']
    if stage not in (report.get('stages') or {}):
        raise SystemExit(f'not recordable: the {stage} stage never ran (errors={report.get("errors")!r})')
    rows = Rows(folder, stage)
    if (report.get('guard') or {}).get('tripped'):
        derived, gates = safety_stop(report, rows, spec)
        derived['rows_sha256'] = rows.value
        return report, derived, gates
    results = [json.loads((folder/f'{stage}-{k}-load-result.json').read_text() or 'null') for k in range(SHARDS)]
    keepers = [(folder/f'{stage}-{k}-sessions.jsonl').read_text() for k in range(SHARDS)]
    fast = gzip.decompress((folder/f'{stage}-samples.txt.gz').read_bytes()).decode()
    with gzip.open(folder/f'{stage}-soak-samples.jsonl.gz', 'rb') as source:
        slow = [json.loads(line) for line in source if line.strip()]
    derived, gates = rederive(report, rows, results, keepers, fast, slow, context_for(report, spec), spec)
    derived['rows_sha256'] = rows.value
    return report, derived, gates


def summary_of(run, derived, gates):
    failing = sorted(k for k, v in gates.items() if not v)
    if 'safety_limits_held' in gates:
        return dict(run=run, verdict='failed', failing_gates=failing, guard=derived['guard'], rows_by_window=derived['rows_by_window'])
    return dict(run=run, verdict='failed' if failing else 'passed', failing_gates=failing, counts=derived['counts'], saturation=derived['saturation'],
                unsent_by_reason=derived['unsent_by_reason'], windows=derived['windows'], time_to_recover_s=derived['time_to_recover_s'],
                recovery_buckets=[dict(bucket=b['bucket'], passed=b['passed'], answered=b['answered'], failed_endpoints=b['failed_endpoints']) for b in derived['recovery_buckets']],
                baseline_latency={e: {k: v[k] for k in ('p95_ms', 'p99_ms', 'measured', 'target', 'met')} for e, v in derived['baseline_latency'].items()},
                recovered_latency={e: {k: v[k] for k in ('p95_ms', 'p99_ms', 'measured', 'target', 'met')} for e, v in derived['recovered_latency'].items()},
                incorrect_2xx={n: e['incorrect_2xx'] for n, e in derived['endpoints'].items() if e['incorrect_2xx']},
                relative_latency=derived['relative_latency'], host_busy_mean_pct=derived['host_busy_mean_pct'], limits=derived['limits'],
                resources_not_recovered={n: v for n, v in derived['resources'].items() if v['verdict'] != 'recovered'},
                acl={k: derived['acl'][k] for k in ('probes', 'expected', 'breaches', 'windows', 'problems')}, readback=derived['readback'],
                sessions=derived['sessions'], peak_writes_per_minute=derived['peak_writes_per_minute'], coverage=derived['coverage'],
                geography=derived['geography'])


# Reruns (user decision, 18 December 2026): a failed verdict may be superseded by a newer run's; a passed verdict is final.
# The superseded receipt and report are archived byte for byte under EVIDENCE/superseded/<run>/, and the ledger row keeps
# every earlier attempt, so recording a rerun never loses the verdict it replaces.
RUN_ID = re.compile(r'^\d{8}T\d{6}Z$')
STATUS = re.compile(r'\*\*Status:\*\* (?:planned / not run\.|open; the pass of run (?P<withdrawn>\d{8}T\d{6}Z) was withdrawn on [^()]* '
                    r'\(\[decision\]\([^)]*\)\)\.|(?:passed|failed) on staging, run \d{8}T\d{6}Z \(\[receipt\]\([^)]*\)\)\.'
                    r'(?: Superseded: (?:failed|withdrawn) run \d{8}T\d{6}Z \(\[receipt\]\([^)]*\)\)\.)?)')


def prior_attempt(row, state_entry, run):
    """The recorded verdict a rerun supersedes, or None for a first recording."""
    assert RUN_ID.match(run), f'not a run id: {run}'
    if row['status'] == 'passed':
        raise AssertionError('already passed: a passed verdict is final')
    if row['status'] != 'failed_on_staging':
        return None
    previous = (state_entry or {}).get('run_id')
    assert previous and RUN_ID.match(previous), 'the failed verdict names no run'
    assert run > previous, f'a rerun must be newer than the recorded run {previous}'
    return dict(run_id=previous, verdict='failed', decision=row['decision'],
                receipt=str(EVIDENCE/'superseded'/previous/'manifest.json'))


def serving_changes(previous_inputs, current_inputs):
    """The serving inputs whose hash differs from the recorded run's receipt. A file the old receipt did not hash cannot
    show a change, so only files both receipts hash are compared."""
    shared = [p for p in SERVING_INPUTS if p in previous_inputs and p in current_inputs]
    assert shared, 'the recorded receipt hashes no serving input'
    changed = sorted(p for p in shared if previous_inputs[p] != current_inputs[p])
    assert changed, 'identical serving inputs: a rerun on unchanged code and images is refused'
    return changed


def archive_superseded(root, attempt):
    """Copy the current receipt and report to the superseded folder unchanged, and return their hashes."""
    folder = root/EVIDENCE/'superseded'/attempt['run_id']
    assert not folder.exists(), f'{folder} already exists'
    folder.mkdir(parents=True)
    hashes = {}
    for name in ('manifest.json', 'step-stress-recovery.json'):
        data = (root/EVIDENCE/name).read_bytes()
        (folder/name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    recorded = {a['path']: a['sha256'] for a in json.loads((folder/'manifest.json').read_text())['artifacts']}
    assert recorded.get(str(EVIDENCE/'step-stress-recovery.json')) == hashes['step-stress-recovery.json'], \
        'the report differs from the one its receipt recorded'
    assert json.loads((folder/'step-stress-recovery.json').read_text())['run_id'] == attempt['run_id'], 'the report is not the recorded run'
    return dict(attempt, manifest_sha256=hashes['manifest.json'], report_sha256=hashes['step-stress-recovery.json'])


def mark_checklist(body, passed, failing, receipt):
    """The checklist with the scenario's line marked for this verdict, replacing an earlier failed or reopened mark."""
    old = '- [ ] `' + SID + '` —'
    lines = [item for item in body.splitlines() if item.startswith(old)]
    assert len(lines) == 1, 'checklist entry not found once'
    base = re.split(r' \*\*(?:Failed on staging\*\*|Open again \()', lines[0], maxsplit=1)[0]
    mark = ('- [x]', ' **Passed on staging**') if passed else ('- [ ]', ' **Failed on staging** (' + ', '.join(failing) + ')')
    return body.replace(lines[0], base.replace('- [ ]', mark[0], 1) + mark[1] + ' — [receipt](../../../' + receipt + ').')


def mark_status(line, passed, run, receipt, attempt):
    """The validation status line for this verdict, naming the failed or withdrawn run it supersedes."""
    match = STATUS.match(line)
    assert match, 'unexpected validation status'
    withdrawn = match['withdrawn']
    assert not withdrawn or (attempt and attempt['run_id'] == withdrawn), f'the ledger row does not keep the withdrawn run {withdrawn}'
    text = f'**Status:** {"passed" if passed else "failed"} on staging, run {run} ([receipt](../../../{receipt})).'
    if attempt:
        text += f' Superseded: {attempt["verdict"]} run {attempt["run_id"]} ([receipt](../../../{attempt["receipt"]})).'
    return text + line[match.end():]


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
    state = load('execution/STATE.json')
    attempt = prior_attempt(row, state['scenarios'].get(SID), run)
    if attempt:
        previous_inputs = json.loads((ROOT/EVIDENCE/'manifest.json').read_text())['inputs_sha256']
        changed = serving_changes(previous_inputs, {p: sha(p) for p in SERVING_INPUTS})
        attempt = dict(archive_superseded(ROOT, attempt), superseded_because=changed)
    folder = RUNS/run
    report_path = EVIDENCE/'step-stress-recovery.json'
    dump(report_path, dict(
        schema_version=1, id=SID, run_id=run, verdict=summary['verdict'], gates=gates, failing_gates=failing,
        validation=str(VALIDATION), validation_sha256=report['validation_sha256'], workload=report['workload'], workload_sha256=report['workload_sha256'],
        budgets_file=BUDGETS_FILE, budgets_sha256=sha(BUDGETS_FILE), placement=report['placement'], steps=report.get('steps'),
        latency='offered latency: completion minus the scheduled instant, nearest rank; windows are the steps after the 30 s warm-up, and the '
                'recovered window is the recovery step after its 120 s budget, in 60 s buckets.',
        derived_from_rows=derived, setup=((report.get('stages') or {}).get('stress') or {}).get('setup'), setup_retries=report.get('setup_retries'),
        keepers=report.get('keepers'), resources=report.get('resources'), soak_samples=report.get('soak_samples'), guard=report.get('guard'),
        interrupted=report.get('interrupted', []), response_rows_sha256=derived['rows_sha256'], capacity_rated=False, production_ready=False,
        limitations=LIMITATIONS))
    committed = sorted(p for p in (ROOT/folder).iterdir() if not p.name.endswith('-responses.jsonl.gz') and p.name != 'controller.lock')
    results = [json.loads((ROOT/folder/f'stress-{k}-load-result.json').read_text() or 'null') or {} for k in range(SHARDS)]
    times = [(datetime.fromisoformat(x['started_at_utc'].replace('Z', '+00:00')), x.get('elapsed_seconds') or 0) for x in results if x.get('started_at_utc')]
    start = min(t for t, _ in times) if times else None
    finish = max(t.timestamp() + e for t, e in times) if times else None
    status = 'passed' if passed else 'failed'
    manifest_path = EVIDENCE/'manifest.json'
    manifest = {
        'schema_version': 1, 'id': SID, 'status': status,
        'scope': ('Original procedure executed on Oracle staging (maps.labouffe.in): the adopted small_pilot mix (200 logical tiles/s '
                  'plus 20 dynamic operations/s, 25 actors, ten signed-in load users) offered on one stepped open-arrival schedule: 300 s '
                  'at the adopted rate, 120 s at 1.5x, 120 s at 2x, a 180 s saturation hold at 2.5x, then 600 s back at the adopted '
                  'rate, from ten generator shards on the serving VM, with ACL probes every 10 s per shard, a read-back of every '
                  'acknowledged write and a safety guard. Saturation, explicit backpressure, bounded limits and recovery within a 120 s '
                  'budget re-derived from raw rows and samples. Does not prove capacity, availability or any other mix.'),
        'command': ['python3', 'scripts/performance/p14_oracle.py', '--procedure', SID, '--seconds', str(SECONDS)],
        'started_at_utc': start.isoformat() if start else None,
        'finished_at_utc': datetime.fromtimestamp(finish, timezone.utc).isoformat() if finish else None,
        'inputs_sha256': {p: sha(p) for p in INPUTS},
        'artifacts': [{'path': str(report_path), 'sha256': sha(report_path)}] +
                     [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p.relative_to(ROOT))} for p in committed],
        'limitations': LIMITATIONS,
    }
    dump(manifest_path, manifest)
    from review_maps_core import Files, audit_manifest
    found = audit_manifest(Files(ROOT), manifest)
    assert found == ([] if passed else ['Missing passed scoped invocation']), found
    if 'safety_limits_held' in gates:
        text = (f'Oracle staging step stress {run}: the safety guard stopped the run ({", ".join((derived.get("guard") or {}).get("tripped") or [])}). '
                'Failed gate: safety_limits_held. ')
    else:
        c, s = derived['counts'], derived['saturation']
        text = (f'Oracle staging step stress {run}: {derived["offers"]} offers over 1,320 s after a 30 s warm-up, holding 2.5x for 180 s; '
                f'hold explicit refusals {s["explicit_refusals"]}, hold goodput {s["goodput"]}, hold host busy {s["host_busy_mean_pct"]}%; '
                f'5xx {c["5xx"]}, timeouts {c["timeout"]}, transport {c["transport"]}, dropped {c["unsent"]}, 429 {c["429"]}; '
                f'time to recover {derived["time_to_recover_s"]} s against a 120 s budget; ACL probes {derived["acl"]["probes"]}, breaches '
                f'{derived["acl"]["breaches"]}; acknowledged writes lost {derived["readback"]["lost"]}. ')
        text += 'All gates of Phase3_StepStress/validation.md hold. ' if passed else f'Failed gates: {", ".join(failing)}. '
    text += 'One 4-CPU VM serving and generating; no capacity or availability claim.'
    if attempt:
        row['attempts'] = row.get('attempts', []) + [attempt]
    if passed:
        row.update(status='passed', verified_receipt=str(manifest_path), decision=text)
        ledger['current_passed'] += 1
        ledger['new_passed'] += 1
        ledger['remaining'] -= 1
    else:
        row.update(status='failed_on_staging', verified_receipt=str(manifest_path), decision=text)
    ledger['updated_at_utc'] = datetime.now(timezone.utc).isoformat()
    dump(LEDGER, ledger)
    state['scenarios'][SID] = dict(status=status if passed else 'failed_on_staging', evidence_path=str(manifest_path), scope=manifest['scope'], run_id=run,
                                   previous_state=state['scenarios'].get(SID))
    dump('execution/STATE.json', state)
    checklist, validation = ROOT/row['checklist_path'], ROOT/row['validation_path']
    checklist.write_text(mark_checklist(checklist.read_text(), passed, failing, str(manifest_path)))
    body = validation.read_text()
    head = '### ' + SID + ' '
    section = body[body.index(head):]
    status_line = next(item for item in section.splitlines() if item.startswith('**Status:**'))
    validation.write_text(body[:body.index(head)] + section.replace(status_line, mark_status(status_line, passed, run, str(manifest_path), attempt), 1))
    print(json.dumps({'recorded': SID, 'verdict': summary['verdict'], 'failing_gates': failing, 'receipt': str(manifest_path),
                      'superseded': attempt and attempt['run_id'],
                      'counts': {k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')}}))


if __name__ == '__main__':
    main(*sys.argv[1:])

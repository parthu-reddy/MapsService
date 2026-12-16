#!/usr/bin/env python3
"""Record the P14-T004 smoke of record (Phase 4): passed or failed, never hidden.

    python3 execution/maps-priority/p14-t004-oracle/record.py <run id> [--check]

Re-derives every item of Phase4_Smoke/validation.md from the run's raw response rows, its shards' ACL and read-back
blocks and the repository, not from the controller's summary.
- **Recordable:** the run is the full `smoke` stage with no controller error (other than D24's resumed shape). Its
  `validation_sha256` equals validation.md's current SHA-256, and the report's own counts and percentiles agree with
  the rows.
- **Gates:** each one in validation.md is judged. The verdict is `passed` only when all hold.
- **Writes:** evidence/P14/P14-T004/{500rps-smoke-report.json, manifest.json}. The manifest is audited with
  review_maps_core.audit_manifest: a passed run with no finding, a failed run with only the not-passed finding (the
  canonical schema has no field for failing gates; they are in the report and the ledger decision).
- **Updates:**
  - a pass marks the ledger row passed and moves its counts by one. A fail marks it `failed_on_staging` with the
    failing gates, and the counts stay;
  - execution/STATE.json, and the OG28 checklist entry and validation status.
`--check` prints the re-derivation and writes nothing.
"""
import gzip
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'scripts/implementation'))
sys.path.insert(0, str(ROOT/'scripts/performance'))
sys.path.insert(0, str(ROOT/'scripts/deploy'))

SID = 'P14-T004'
PLAN = Path('execution/maps-priority/p14-t004-oracle')
VALIDATION = PLAN/'Phase4_Smoke/validation.md'
RUNS = Path('evidence/P14/P14-T004/generator-runs')
EVIDENCE = Path('evidence/P14/P14-T004')
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
BUDGETS_FILE = 'config/contracts/workloads.v1.json'
WORKLOAD_FILE = 'config/operator/production-workload.v1.json'
SECONDS, SHARDS, USERS, ACTORS = 60, 10, list(range(481, 491)), 25
MIX = dict(map=425, postal=50, route=20, write=5)
SMOKE_NAMES = dict(tiles='map', postal='postal', routes='route', writes='write')
RESUMED = ([dict(detail=None, error_kind='RemoteError', stage='smoke')], [dict(detail=None, error_kind='TimeoutExpired', stage='smoke')])
# E7, written here rather than imported, so the controller's own constants are not checking themselves.
ACL_FIRST_MS, ACL_STEP_MS, ACL_EVERY_MS = 2000, 400, 6000
ACL_EXPECT = dict(acl_area_get_foreign=(404, 'NOT_FOUND'), acl_note_get_foreign=(404, 'NOT_FOUND'), acl_area_put_foreign=(404, 'NOT_FOUND'),
                  acl_area_get_anonymous=(401, None))
ACL_ORDER = ('acl_area_get_foreign', 'acl_note_get_foreign', 'acl_area_put_foreign', 'acl_area_get_anonymous')
WRITE_LIMIT_PER_MINUTE = 40
START_SPREAD_S = 0.05  # one start instant (item 1): T005's six shards began within 2 ms of each other
SIGN_IN_BUDGET = 14  # load_users_vm.SIGN_IN_BUDGET, restated: the recorder does not trust the controller's constant
DYNAMIC_FRACTION_MAX_EXCLUSIVE = 0.005
MINIMUMS = dict(tile_cities=20, route_cities=10)  # postal: every circle in the 60-PIN sample (validation item 16)
CLASSES = ('2xx', '4xx', '429', '5xx', 'timeout', 'transport', 'unsent')
BUCKETS_MS = (5, 10, 25, 50, 75, 100, 150, 200, 250, 300, 400, 500, 800, 1000, 2000, 5000)
INPUTS = ['scripts/performance/p14_oracle.py', 'scripts/performance/oracle_load.py', 'scripts/performance/mixed-public-load.mjs',
          'scripts/performance/open-arrival.mjs', 'scripts/performance/web-validators.mjs', 'scripts/performance/load_users.py',
          'scripts/performance/load_users_vm.py', 'scripts/performance/p14_keeper.py', 'tests/performance/test_p14_oracle.py',
          'tests/performance/p14-load.test.mjs', 'tests/performance/test_p14_t004_record.py', 'tests/performance/mutations/p14_t004.json',
          'tests/performance/mutations/p14_t004_record.json', str(PLAN/'record.py'), str(PLAN/'DECISIONS.md'), str(VALIDATION),
          BUDGETS_FILE, WORKLOAD_FILE, 'config/deploy/national-services.json', 'deploy/compose.production.json'] + \
         [f'deploy/pins/{n}.env' for n in ('app', 'gateway', 'release', 'valhalla', 'caddy', 'postgis', 'martin', 'public')]
LIMITATIONS = [
    'Oracle staging (maps.labouffe.in), one 4-CPU arm64 VM serving and generating: the source mixture of 425 tiles, 50 postal, '
    '20 routes and 5 signed-in writes per second for 60 s, in ten 0.3-CPU generator shards on the stack ingress network '
    '(E1-E6). The generator shares the VM with the stack it measures (user choice, 14 Dec 2026).',
    'This 60 s smoke does not prove soak, availability, capacity or any other mix; capacity_rated and production_ready stay false.',
    'No edge or cache is on this path: the origin answered every logical tile. No warm-up: every one of the 30,000 offers counts (E3).',
    'Latency is offered latency (from each request\'s scheduled instant), reported without a verdict: the source sets no latency '
    'target for the smoke.',
    'ACL correctness is sampled: 100 probes (foreign area and note reads, foreign area updates, anonymous reads) inside the window, '
    'reported apart from the mix (E7). Data correctness is judged on every answer, not a sample.',
    'Response rows stay local and are bound by SHA-256 in 500rps-smoke-report.json; the committed run files are the controller '
    'report, per-shard results and configs, keeper session rows and resource samples.',
]


def sha_of(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def sha(path):
    return sha_of(ROOT/path)


def load(path):
    return json.loads((ROOT/path).read_text())


def dump(path, value):
    (ROOT/path).parent.mkdir(parents=True, exist_ok=True)
    (ROOT/path).write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')


def nearest_rank(values, p):
    ordered = sorted(values)
    return ordered[max(1, math.ceil(p * len(ordered))) - 1] if ordered else None


def status_class(row):
    """The generator's statusClass (mixed-public-load.mjs), from the row's raw status and error kind."""
    if row.get('unsent'):
        return 'unsent'
    status = row.get('status')
    if status is None:
        return {'timeout': 'timeout', 'cancelled': 'cancelled'}.get(row.get('error_kind'), 'transport')
    return '429' if status == 429 else '5xx' if status >= 500 else '4xx' if status >= 400 else '2xx' if 200 <= status < 300 else 'other'


def cycle(mix):
    """oracle_load.cycle, written out here: each non-map kind spread evenly, the rest tiles."""
    n = sum(mix.values())
    slots = [None] * n
    others = sorted(((k, v) for k, v in mix.items() if k != 'map'), key=lambda kv: (-kv[1], kv[0]))
    step = n // (len(others) * max(v for _, v in others))
    for i, (kind, rate) in enumerate(others):
        for j in range(rate):
            p = (j * n // rate + i * step) % n
            while slots[p] is not None:
                p = (p + 1) % n
            slots[p] = kind
    return [s or 'map' for s in slots]


def assignment(cyc):
    """(kind, k) of offer g, as mixed-public-load.mjs assignment() computes it."""
    per, rank = {}, []
    for kind in cyc:
        rank.append(per.get(kind, 0))
        per[kind] = per.get(kind, 0) + 1
    return lambda g: (cyc[g % len(cyc)], (g // len(cyc)) * per[cyc[g % len(cyc)]] + rank[g % len(cyc)])


def acl_offsets(index, window_ms):
    return list(range(ACL_FIRST_MS + ACL_STEP_MS * index, window_ms, ACL_EVERY_MS))


def tile_indices(tiles):
    """{xyz: [declared indexes]}: a tile in two cities' viewports is declared twice (10/720/457 is)."""
    out = {}
    for i, t in enumerate(tiles):
        out.setdefault(tuple(t), []).append(i)
    return out


def ordered_cities(tile_of_case, indices, city_of_index):
    """Each case's city, assigning cases in order to the smallest declared index past the previous case's; None when the
    cases are not an ordered subset of the declared tiles (the generator's cases are readiness's 200 tiles in order)."""
    last, out = -1, {}
    for case in sorted(tile_of_case):
        index = next((i for i in indices.get(tile_of_case[case], ()) if i > last), None)
        if index is None:
            return None
        out[case], last = city_of_index[index], index
    return out


def histogram(values):
    counts = [0] * (len(BUCKETS_MS) + 1)
    for v in values:
        counts[next((i for i, b in enumerate(BUCKETS_MS) if v <= b), len(BUCKETS_MS))] += 1
    return dict(upper_bounds_ms=list(BUCKETS_MS) + [None], counts=counts)


def context_for(report):
    """Everything the re-derivation compares against, from the repository (not from the report it checks)."""
    import national_services_check as check
    import p14_oracle
    services = load('config/deploy/national-services.json')
    features, _ = check.load_postal(services)
    codes = report['inputs']['postal_codes']
    if codes != [c for c, _, _ in p14_oracle.postal_inputs()]:
        raise SystemExit('not recordable: the report\'s postal sample is not the seeded sample')
    ready = report['readiness']['routes']
    names = [c['name'] for c in p14_oracle.route_candidates()]
    if sorted(names) != sorted(ready):
        raise SystemExit('not recordable: readiness routes are not the seeded candidates')
    routes = [('route_short' if ready[n]['distance_m'] < p14_oracle.SHORT_ROUTE_M else 'route_long', n.rsplit('_', 1)[0])
              for n in names if ready[n]['status'] == 200]
    postal = [(endpoint, features[code][0]) for code in codes for endpoint in ('postal_code', 'postal_neighbours', 'postal_point')]
    tiles = p14_oracle.tile_requests()
    per_city = len(tiles) // len(p14_oracle.CITIES)
    workload = load(WORKLOAD_FILE)
    smoke = {SMOKE_NAMES[k]: v for k, v in workload['validation']['source_500_rps_smoke'].items()}
    cyc = cycle(smoke)
    # The generator's tile cases are the declared tiles that answered 200 at readiness, in declared order (p14_oracle.cases);
    # a 204 (empty) tile is not a case. The count comes from readiness and must agree with its own status tally.
    statuses = report['readiness']['tile_statuses']
    ready_tiles = report['readiness']['tiles']
    if statuses.get('200') != ready_tiles or sum(statuses.values()) != len(tiles) or not 0 < ready_tiles <= len(tiles):
        raise SystemExit(f'not recordable: readiness tiles {ready_tiles} disagree with their statuses {statuses} over {len(tiles)} declared')
    return dict(mix=smoke, cycle=cyc, cases=dict(postal=postal, route=routes), tiles=ready_tiles,
                tile_indices=tile_indices(tiles), tile_city_of_index=[p14_oracle.CITIES[i // per_city][0] for i in range(len(tiles))],
                postal_circles=len({features[c][0] for c in codes}), workload_sha256=sha(WORKLOAD_FILE),
                budgets_sha256=sha(BUDGETS_FILE),
                adopted_budgets_sha256=workload['references'][BUDGETS_FILE], validation_sha256=sha(VALIDATION),
                source_smoke_5xx_max=load(BUDGETS_FILE)['additional_targets']['source_smoke_5xx_max'],
                dynamic_fraction_max=load(BUDGETS_FILE)['additional_targets']['dynamic_5xx_timeout_fraction_max_exclusive'])


def read_rows(folder):
    """Yields every response row of the smoke and returns {file: sha256}."""
    hashes = {}
    for k in range(SHARDS):
        name = Path(folder)/f'smoke-{k}-responses.jsonl.gz'
        data = name.read_bytes()
        hashes[str(name.relative_to(ROOT))] = hashlib.sha256(data).hexdigest()
        for line in gzip.decompress(data).splitlines():
            if line:
                yield json.loads(line)
    return hashes


class Rows:
    """An iterator over read_rows that keeps the generator's return value (the file hashes)."""
    def __init__(self, folder):
        self.gen, self.value = read_rows(folder), None

    def __iter__(self):
        self.value = yield from self.gen


def rederive(report, rows, results, ctx):
    """(derived, gates) from the raw rows, shard results and repository. Raises SystemExit when the run is not
    recordable; a failed gate is returned, never raised."""
    if report.get('procedure') != SID or report.get('stage') != 'smoke' or report.get('seconds') != SECONDS:
        raise SystemExit(f'refused: not the {SID} smoke stage (stage={report.get("stage")!r}, seconds={report.get("seconds")!r}); '
                         'a bounded run is engineering evidence only')
    problems = []
    for key, want in (('errors', []), ('cleanup', 'removed'), ('capacity_rated', False), ('production_ready', False)):
        if report.get(key) != want:
            problems.append(f'report {key}={report.get(key)!r}')
    if report.get('engineering_only'):
        problems.append('report is engineering_only')
    if report.get('interrupted', []) not in ([],) + RESUMED:
        problems.append(f'report interrupted={report.get("interrupted")!r}')
    if report.get('validation_sha256') != ctx['validation_sha256']:
        problems.append('validation.md changed after the run (its SHA-256 differs from the report\'s)')
    placement = report['placement']
    if placement.get('warmup_seconds') != 0 or placement.get('shards') != SHARDS or report.get('load_users') != USERS:
        problems.append('placement warm-up, shards or users differ from E3-E5')
    stage = (report.get('stages') or {}).get('smoke')
    if not stage or len(results) != SHARDS:
        raise SystemExit('not recordable: ' + '; '.join(problems + ['the smoke stage or a shard result is missing']))
    starts = [datetime.fromisoformat(r['started_at_utc'].replace('Z', '+00:00')).timestamp() for r in results if r and r.get('started_at_utc')]
    if len(starts) != SHARDS or max(starts) - min(starts) > START_SPREAD_S:
        problems.append(f'shards did not share one start instant (spread {max(starts) - min(starts) if starts else None} s)')
    if problems:
        raise SystemExit('not recordable: ' + '; '.join(problems))

    gates = {}
    gates['workload_adopted_and_mix_is_the_source_smoke'] = report.get('workload_sha256') == ctx['workload_sha256'] and \
        ctx['budgets_sha256'] == ctx['adopted_budgets_sha256'] and ctx['mix'] == MIX and report.get('mix') == MIX and \
        report.get('cycle_sha256') == hashlib.sha256(json.dumps(ctx['cycle']).encode()).hexdigest()
    total = SECONDS * sum(MIX.values())
    assign = assignment(ctx['cycle'])
    seen = bytearray(total)
    endpoints, kinds, actors, bad = {}, {}, set(), []
    latency, geo, users_writes = {}, dict(tile_cities=set(), postal_circles=set(), route_cities=set()), {}
    incorrect_2xx, unnamed_429 = 0, 0
    area_creates, notes_made, tile_of_case = {}, {}, {}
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
        cls = status_class(row)
        if cls != row.get('status_class'):
            bad.append(f'offer {g}: class {row.get("status_class")} where status gives {cls}')
        if row['logical_actor'] != g % ACTORS:
            bad.append(f'offer {g}: actor {row["logical_actor"]}')
        e = endpoints.setdefault(endpoint, dict(kind=kind, offered=0, correct=0, classes={}, refusals={}, bytes=0))
        e['offered'] += 1
        e['correct'] += bool(row.get('correct')) and not row.get('unsent')
        e['classes'][cls] = e['classes'].get(cls, 0) + 1
        e['bytes'] += row.get('bytes') or 0
        if row.get('refusal_code'):
            e['refusals'][row['refusal_code']] = e['refusals'].get(row['refusal_code'], 0) + 1
        incorrect_2xx += cls == '2xx' and not row.get('correct')
        unnamed_429 += cls == '429' and not row.get('refusal_code')
        kinds[kind] = kinds.get(kind, 0) + 1
        actors.add(row['logical_actor'])
        if not row.get('unsent'):
            latency.setdefault(endpoint, []).append(row['offered_elapsed_ms'])
        if kind == 'map':
            n = ctx['tiles']
            if row.get('case') != k % n:
                bad.append(f'offer {g}: case {row.get("case")} where the schedule has {k % n}')
            if not row.get('unsent'):  # a dropped tile has no tile_xyz: it fails item 5, not the schedule
                xyz = tuple(row.get('tile_xyz') or ())
                if xyz not in ctx['tile_indices']:
                    bad.append(f'offer {g}: tile {row.get("tile_xyz")} outside the declared set')
                if tile_of_case.setdefault(row.get('case'), xyz) != xyz:
                    bad.append(f'offer {g}: case {row.get("case")} is tile {list(xyz)} and also {list(tile_of_case[row.get("case")])}')
        elif kind == 'write':
            user = row.get('user')
            if user != USERS[k % len(USERS)]:
                bad.append(f'offer {g}: write by user {user} where the schedule has {USERS[k % len(USERS)]}')
            users_writes[user] = users_writes.get(user, 0) + 1
            if endpoint == 'area_create':
                area_creates[user] = area_creates.get(user, 0) + 1
            elif endpoint == 'note_create' and row.get('correct'):
                notes_made[user] = notes_made.get(user, 0) + 1
        else:
            cases = ctx['cases'][kind]
            if row.get('case') != k % len(cases):
                bad.append(f'offer {g}: case {row.get("case")} where the schedule has {k % len(cases)}')
            case_endpoint, where = cases[k % len(cases)]
            if case_endpoint != endpoint:
                bad.append(f'offer {g}: endpoint {endpoint} where case {k % len(cases)} is {case_endpoint}')
            geo['postal_circles' if kind == 'postal' else 'route_cities'].add(where)
    city_of_case = ordered_cities(tile_of_case, ctx['tile_indices'], ctx['tile_city_of_index'])
    if city_of_case is None:
        bad.append('tile cases are not an ordered subset of the declared tiles')
    else:
        geo['tile_cities'] = set(city_of_case.values())
    missing = total - sum(seen)
    if bad or missing:
        raise SystemExit(f'not recordable: {len(bad)} rows disagree with the schedule ({"; ".join(bad[:3])}); {missing} offers have no row')
    reported = stage['endpoints']
    for name, e in endpoints.items():
        values = latency.get(name, [])
        e.update(measured=len(values), p50_ms=nearest_rank(values, .5), p95_ms=nearest_rank(values, .95), p99_ms=nearest_rank(values, .99),
                 max_ms=max(values) if values else None, mean_bytes=round(e.pop('bytes') / e['offered']), histogram=histogram(values))
        e['counts'] = {c: e['classes'].get(c, 0) for c in CLASSES}
        r = reported.get(name) or {}
        if r.get('offered') != e['offered'] or r.get('correct') != e['correct'] or r.get('classes') != e['classes'] or r.get('measured') != e['measured'] \
                or any(r.get(k) != e[k] for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms')):
            raise SystemExit(f'not recordable: {name}: the report\'s counts or percentiles differ from the rows')
    if set(endpoints) != set(reported):
        raise SystemExit('not recordable: the report\'s endpoints differ from the rows\'')

    count = {c: sum(e['counts'][c] for e in endpoints.values()) for c in CLASSES}
    count['other'] = sum(n for e in endpoints.values() for c, n in e['classes'].items() if c not in CLASSES)
    answered = total - count['unsent'] - count['timeout'] - count['transport'] - count['other'] - sum(e['classes'].get('cancelled', 0) for e in endpoints.values())
    correct = sum(e['correct'] for e in endpoints.values())
    per_kind = {kind: dict(offered=sum(e['offered'] for e in endpoints.values() if e['kind'] == kind),
                           correct=sum(e['correct'] for e in endpoints.values() if e['kind'] == kind)) for kind in MIX}
    rates = dict(attempted_per_s=total / SECONDS, sent_per_s=(total - count['unsent']) / SECONDS, answered_per_s=answered / SECONDS,
                 correct_per_s=correct / SECONDS, per_kind={k: dict(attempted_per_s=v['offered'] / SECONDS, correct_per_s=v['correct'] / SECONDS)
                                                            for k, v in per_kind.items()})
    dropped = {}
    for result in results:
        for reason, n in ((result or {}).get('unsent_by_reason') or {}).items():
            dropped[reason] = dropped.get(reason, 0) + n
    dynamic = [e for e in endpoints.values() if e['kind'] != 'map']
    dynamic_rows = sum(e['offered'] for e in dynamic)
    dynamic_errors = sum(e['counts']['5xx'] + e['counts']['timeout'] for e in dynamic)

    gates['schedule_covered_exactly_with_the_exact_mix'] = kinds == {k: v * SECONDS for k, v in MIX.items()} and \
        stage.get('offered') == total and stage.get('rows') == total and len(actors) == ACTORS
    gates['no_dropped_iterations'] = count['unsent'] == 0 and not any(dropped.values())
    unanswered = {c: count[c] for c in ('timeout', 'transport', 'unsent', 'other')}
    gates['source_zero_5xx'] = count['5xx'] <= ctx['source_smoke_5xx_max'] and not any(unanswered.values())
    fraction = dynamic_errors / dynamic_rows if dynamic_rows else None
    gates['dynamic_5xx_timeout_fraction'] = fraction is not None and fraction < ctx['dynamic_fraction_max']
    gates['every_429_named'] = unnamed_429 == 0
    gates['no_incorrect_2xx'] = incorrect_2xx == 0
    gates['no_unexpected_4xx'] = count['4xx'] == 0

    # ACL probes (item 12): re-derived from each probe's own status and code, and its place in the rotation.
    acl_rows, acl_bad = [], []
    for k, result in enumerate(results):
        rows_k = ((result or {}).get('acl') or {}).get('rows') or []
        offsets = acl_offsets(k, SECONDS * 1000)
        if len(rows_k) != len(offsets):
            acl_bad.append(f'shard {k}: {len(rows_k)} probes, schedule {len(offsets)}')
        for j, probe in enumerate(rows_k):
            name = ACL_ORDER[j % 4]
            status, code = ACL_EXPECT[name]
            peer = None if name == 'acl_area_get_anonymous' else USERS[(k + 1 + j % (SHARDS - 1)) % SHARDS]
            ok = probe.get('probe') == name and probe.get('user') == USERS[k] and probe.get('peer') == peer and \
                probe.get('scheduled_ms') == (offsets[j] if j < len(offsets) else None) and probe.get('status') == status and \
                (code is None or probe.get('refusal_code') == code)
            if ok != bool(probe.get('correct')):
                acl_bad.append(f'shard {k} probe {j}: correct={probe.get("correct")} where status/code give {ok}')
            if not ok:
                acl_bad.append(f'shard {k} probe {j} ({name}): status {probe.get("status")} {probe.get("refusal_code")}')
            acl_rows.append(dict(probe, expected_status=status, expected_code=code, judged_correct=ok))
    by_probe = {n: dict(sent=sum(1 for r in acl_rows if r['probe'] == n), correct=sum(1 for r in acl_rows if r['probe'] == n and r['judged_correct']))
                for n in ACL_ORDER}
    breaches = sum(1 for r in acl_rows if r.get('status') is not None and 200 <= r['status'] < 300)
    gates['acl_sample_correct'] = len(acl_rows) == 100 and not acl_bad

    # Read-back (item 13): shard k holds user USERS[k]'s setup a, b, pool area and note, one pool slot per area_create
    # offer and one note per acknowledged note_create (mixed-public-load.mjs E8). A slot whose create was never
    # acknowledged has nothing to read; every other item must be read back at its acknowledged revision.
    back_bad, back_total = [], dict(rows=0, lost=0, uncertain=0, unacknowledged_creates=0, refused_attempts=0)
    for k, result in enumerate(results):
        b = (result or {}).get('readback') or {}
        user = USERS[k]
        got = b.get('rows') or []
        items = 4 + area_creates.get(user, 0) + notes_made.get(user, 0)
        lost = sum(1 for r in got if r.get('status') == 404 or (r.get('status') == 200 and isinstance(r.get('revision'), int) and r['revision'] < r['expected_revision']))
        for key in ('uncertain', 'unacknowledged_creates', 'refused_attempts'):
            back_total[key] += b.get(key) or 0
        back_total['lost'] += lost
        back_total['rows'] += len(got)
        foreign = [r for r in got if r.get('slot') == 'a' and r.get('revision') != 1]
        if foreign:
            back_bad.append(f'shard {k}: area A at revision {foreign[0].get("revision")}: a foreign PUT committed')
        if b.get('complete') is not True or lost or b.get('lost') != lost or len(got) + (b.get('unacknowledged_creates') or 0) != items or \
                (b.get('unacknowledged_creates') or 0) > area_creates.get(user, 0) or not all(r.get('status') == 200 and r.get('correct') for r in got):
            back_bad.append(f'shard {k}: complete={b.get("complete")} lost={lost} (reported {b.get("lost")}) rows={len(got)}+'
                            f'{b.get("unacknowledged_creates")} unacknowledged, expected {items}')
    gates['no_acknowledged_write_lost'] = not back_bad

    # Quotas, sessions, side effects (items 14, 15).
    probe_writes = {u: sum(1 for r in acl_rows if r['probe'] == 'acl_area_put_foreign' and r.get('user') == u) for u in USERS}
    per_minute = {u: (users_writes.get(u, 0) + probe_writes[u]) * 60 / SECONDS for u in USERS}
    setup = stage.get('setup') or []
    keepers = report.get('keepers') or {}
    gates['writes_within_quota_setup_and_sessions'] = sorted(users_writes) == USERS and max(per_minute.values()) <= WRITE_LIMIT_PER_MINUTE and \
        len(setup) == 4 * len(USERS) and all(s.get('correct') for s in setup) and len(keepers) == SHARDS and \
        all(v['passes'] > 0 and v['failed_passes'] == 0 and v['secret_refusals'] == 0 and len(v['users']) == 1 and v['stopped'] and 1 <= v['sign_ins'] <= SIGN_IN_BUDGET
            for v in keepers.values())
    cleanup = {}
    for name in ('cleanup_before', 'cleanup_after'):
        c = report.get(name) or {}
        removed = c.get('cleanup') or {}
        cleanup[name] = c.get('error_kind') is None and removed.get('ok') is True and bool(removed.get('remaining')) and not any(removed['remaining'].values())
    deleted = ((report.get('cleanup_after') or {}).get('cleanup') or {}).get('deleted', 0)
    # Item 15: acknowledged creates (areas and notes) plus setup's 30 areas and 10 notes. Every created resource, a note
    # included, has a spatial.resource_authorities row (internal/access/access.go), which is what cleanup deletes.
    creates_ok = sum((endpoints.get(n) or {}).get('correct', 0) for n in ('area_create', 'note_create'))
    gates['cleanup_zero_writes_removed_release_and_containers_unchanged'] = all(cleanup.values()) and deleted >= creates_ok + 4 * len(USERS) and \
        bool(report['before'].get('release')) and report['before'].get('release') == report['after'].get('release') and \
        bool(report['before'].get('containers')) and report['before'].get('containers') == report['after'].get('containers')
    spread = {k: len(v - {None}) for k, v in geo.items()}
    gates['geography_minimums'] = spread['tile_cities'] >= MINIMUMS['tile_cities'] and spread['route_cities'] >= MINIMUMS['route_cities'] and \
        spread['postal_circles'] == ctx['postal_circles']

    zero_5xx = dict(verdict='met' if gates['source_zero_5xx'] else 'not_met', fivexx=count['5xx'], unanswered=unanswered,
                    rule='met only when 5xx = 0 and every offer received an HTTP status (no timeout, transport error or dropped iteration)')
    derived = dict(
        offers=total, mix=MIX, rates=rates, counts=count, dropped_iterations=dropped, endpoints=dict(sorted(endpoints.items())),
        zero_5xx=zero_5xx, dynamic_5xx_timeout=dict(verdict='met' if gates['dynamic_5xx_timeout_fraction'] else 'failed', observed=fraction,
                                                    max_exclusive=ctx['dynamic_fraction_max'], rows=dynamic_rows, errors=dynamic_errors),
        refusals_429={n: e['refusals'] for n, e in endpoints.items() if e['counts']['429']},
        acl=dict(probes=len(acl_rows), breaches=breaches, by_probe=by_probe, refused_attempts=sum(r.get('refused_attempts') or 0 for r in acl_rows),
                 problems=acl_bad, rows=acl_rows),
        readback=dict(back_total, problems=back_bad), writes_per_user_per_minute=per_minute, actors=len(actors),
        geography=dict(observed=spread, minimums=dict(MINIMUMS, postal_circles=ctx['postal_circles'])), cleanup=cleanup, deleted=deleted)
    return derived, gates


def check(run):
    folder = ROOT/RUNS/run
    report = json.loads((folder/'report.json').read_text())
    if report.get('stage') != 'smoke' or report.get('seconds') != SECONDS:
        rederive(report, [], [], {})  # refuses before reading anything else
    results = [json.loads((folder/f'smoke-{k}-load-result.json').read_text() or 'null') for k in range(SHARDS)]
    rows = Rows(folder)
    derived, gates = rederive(report, rows, results, context_for(report))
    derived['rows_sha256'] = rows.value
    return report, derived, gates


def main(run, *flags):
    if flags not in ((), ('--check',)):
        raise SystemExit('usage: record.py <run id> [--check]')
    report, derived, gates = check(run)
    passed = all(gates.values())
    failing = sorted(k for k, v in gates.items() if not v)
    summary = dict(run=run, verdict='passed' if passed else 'failed', failing_gates=failing, rates=derived['rates'], counts=derived['counts'],
                   zero_5xx=derived['zero_5xx']['verdict'], dropped=derived['dropped_iterations'], refusals_429=derived['refusals_429'],
                   acl=dict(probes=derived['acl']['probes'], breaches=derived['acl']['breaches'], problems=derived['acl']['problems'][:5]),
                   readback={k: v for k, v in derived['readback'].items()}, geography=derived['geography'],
                   endpoints={n: dict(offered=e['offered'], counts=e['counts'], **{k: round(e[k], 1) if e[k] is not None else None
                                                                                   for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms')})
                              for n, e in derived['endpoints'].items()})
    if flags:
        print(json.dumps(summary, indent=2))
        return
    folder = RUNS/run
    ledger = load(LEDGER)
    passed_rows = sum(r['status'] == 'passed' for r in ledger['rows'])
    assert ledger['new_passed'] == passed_rows and ledger['current_passed'] == ledger['baseline_passed'] + passed_rows, 'ledger counts disagree'
    row = next(r for r in ledger['rows'] if r['scenario_id'] == SID)
    assert row['status'] not in ('passed', 'failed_on_staging'), 'already recorded'

    report_path = EVIDENCE/'500rps-smoke-report.json'
    stage = report['stages']['smoke']
    dump(report_path, dict(
        schema_version=1, id=SID, run_id=run, verdict=summary['verdict'], gates=gates, failing_gates=failing,
        validation=str(VALIDATION), validation_sha256=report['validation_sha256'], workload=report['workload'],
        workload_sha256=report['workload_sha256'], budgets_file=BUDGETS_FILE, budgets_sha256=sha(BUDGETS_FILE), placement=report['placement'],
        latency='offered latency: completion minus the scheduled instant, nearest rank over all 30,000 offers (no warm-up, E3)',
        derived_from_rows=derived, setup=stage['setup'], setup_retries=report.get('setup_retries'), keepers=report['keepers'],
        resources=report['resources'], active_data_unchanged=report['before'] == report['after'], interrupted=report.get('interrupted', []),
        response_rows_sha256=derived['rows_sha256'], capacity_rated=False, production_ready=False, limitations=LIMITATIONS))
    committed = sorted(p for p in (ROOT/folder).iterdir() if not p.name.endswith('-responses.jsonl.gz'))
    start = datetime.strptime(run, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
    results = [json.loads((ROOT/folder/f'smoke-{k}-load-result.json').read_text()) for k in range(SHARDS)]
    finish = max(datetime.fromisoformat(r['started_at_utc'].replace('Z', '+00:00')).timestamp() + r['elapsed_seconds'] for r in results)
    status = 'passed' if passed else 'failed'
    manifest_path = EVIDENCE/'manifest.json'
    manifest = {
        'schema_version': 1, 'id': SID, 'status': status,
        'scope': ('Original procedure executed on Oracle staging (maps.labouffe.in): the source 500-rps mixture of 425 tiles, 50 postal, '
                  '20 routes and 5 signed-in writes per second for 60 s, open arrival from one schedule in ten generator shards, '
                  'against the actual staging dependencies. Exact mix, attempted/sent/answered/correct rates, dropped iterations, '
                  'errors per population, data correctness of every answer, 100 sampled ACL probes and a read-back of every '
                  'acknowledged write re-derived from raw rows; the source zero-5xx condition judged with unanswered requests counted '
                  'against it. Does not prove soak, availability, capacity or any other mix.'),
        'command': ['python3', 'scripts/performance/p14_oracle.py', '--procedure', SID, '--seconds', str(SECONDS)],
        'started_at_utc': start.isoformat(), 'finished_at_utc': datetime.fromtimestamp(finish, timezone.utc).isoformat(),
        'inputs_sha256': {p: sha(p) for p in INPUTS},
        'artifacts': [{'path': str(report_path), 'sha256': sha(report_path)}] +
                     [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p.relative_to(ROOT))} for p in committed],
        'limitations': LIMITATIONS,
    }
    dump(manifest_path, manifest)
    from review_maps_core import Files, audit_manifest
    # The canonical audit certifies only a passed receipt; on a failed run its digest and schema closure must still hold,
    # so its single finding is the status itself. The failing gates are in the report and the ledger decision.
    errors = audit_manifest(Files(ROOT), manifest)
    assert errors == ([] if passed else ['Missing passed scoped invocation']), errors

    c, r = derived['counts'], derived['rates']
    text = (f'Oracle staging smoke {run}: {derived["offers"]} offers at {r["attempted_per_s"]:.0f}/s attempted, {r["sent_per_s"]:.1f}/s sent, '
            f'{r["answered_per_s"]:.1f}/s answered, {r["correct_per_s"]:.1f}/s correct; 5xx {c["5xx"]}, timeouts {c["timeout"]}, transport {c["transport"]}, '
            f'dropped {c["unsent"]}, 429 {c["429"]} {json.dumps(derived["refusals_429"], sort_keys=True)}, other 4xx {c["4xx"]}. '
            f'Source zero-5xx condition {derived["zero_5xx"]["verdict"]}. ACL probes {derived["acl"]["probes"]}, breaches {derived["acl"]["breaches"]}; '
            f'acknowledged writes lost {derived["readback"]["lost"]}. ')
    text += 'All gates of Phase4_Smoke/validation.md hold. ' if passed else f'Failed gates: {", ".join(failing)}. '
    text += 'One 4-CPU VM serving and generating; 60 s only: no soak, availability, capacity or other-mix claim.'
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
    mark = ('- [x]', ' **Passed on staging**') if passed else ('- [ ]', ' **Failed on staging** (' + ', '.join(failing) + ')')
    checklist.write_text(body.replace(line, line.replace('- [ ]', mark[0], 1) + mark[1] + ' — [receipt](../../../' + str(manifest_path) + ').'))
    body = validation.read_text()
    head = '### ' + SID + ' '
    section = body[body.index(head):]
    status_line = next(item for item in section.splitlines() if item.startswith('**Status:**'))
    assert status_line.startswith('**Status:** planned / not run.'), 'unexpected validation status'
    verdict = 'passed on staging' if passed else 'failed on staging'
    validation.write_text(body[:body.index(head)] + section.replace(status_line, status_line.replace(
        '**Status:** planned / not run.', f'**Status:** {verdict}, run {run} ([receipt](../../../{manifest_path})).', 1), 1))
    print(json.dumps({'recorded': SID, 'verdict': summary['verdict'], 'failing_gates': failing, 'receipt': str(manifest_path),
                      'counts': {k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')}}))


if __name__ == '__main__':
    main(*sys.argv[1:])

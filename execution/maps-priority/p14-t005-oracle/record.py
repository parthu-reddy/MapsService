#!/usr/bin/env python3
"""Record a passing P14-T005 rated run as the original acceptance (Phase 4).

    python3 execution/maps-priority/p14-t005-oracle/record.py <run id> [--check]

Re-derives the result from the run's own raw response rows before recording anything (Phase4_RatedRun/validation.md):
rows equal the offers per endpoint and cover the single schedule exactly once, every row correct, per-endpoint
counts of 2xx/4xx/429/5xx/timeouts, nearest-rank p50/p95/p99/max of offered latency after the 30 s warm-up equal the
report's, every adopted budget in config/contracts/workloads.v1.json judged as D24/D25 state, the warm-up recorded,
25 distinct actors, the geography spread at its D25 minimums, cleanup left 0, and the controller's 15 assertions true.
It refuses a bounded run. Then writes evidence/P14/P14-T005/{rated-load-histograms.json, manifest.json}, audits the
manifest, marks the ledger row passed with consistent counts, and updates execution/STATE.json and the OG28 checklist
entry and validation status. --check runs only the re-derivation and prints it.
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

SID = 'P14-T005'
RUNS = Path('evidence/P14/P14-T005/generator-runs')
EVIDENCE = Path('evidence/P14/P14-T005')
LEDGER = 'execution/maps-priority/pr-5-followup/CURRENT-LEDGER.json'
BUDGETS_FILE = 'config/contracts/workloads.v1.json'
WORKLOAD_FILE = 'config/operator/production-workload.v1.json'
RATED_SECONDS, WARMUP_SECONDS, SHARDS, ASSERTIONS = 1800, 30, 6, 15
# A run whose controller lost the VM during its stage and was finished by `p14_oracle.py --resume` (D24).
RESUMED = [dict(detail=None, error_kind='RemoteError', stage='rated')]
# D24: each endpoint → the workloads.v1.json latency target it is judged against. Endpoints absent here have no adopted
# latency target (D25); they are still recorded with their percentiles and classes.
TARGET_OF = dict(map='dynamic_public_mvt', postal_neighbours='postal_neighbours', route_short='short_route', route_long='long_route',
                 search_text='forward_geocode', search_places='forward_geocode', search_reverse='reverse_geocode',
                 **{e: 'area_metadata' for e in ('area_get', 'area_list', 'note_get', 'area_create', 'area_update', 'note_create')})
# D24: targets defined at a boundary this path does not have.
NOT_MEASURED = dict(immutable_tile_hit='defined at the local/edge boundary for a warmed immutable tile; staging has no edge '
                                       'cache on this path, so the origin answered every logical tile (D23, D24)')
# The verdicts D24 states for this run, plus D25's error budget. The recorder refuses when the rows judge otherwise.
STATED = dict(dynamic_public_mvt='met', postal_neighbours='met', area_metadata='met', short_route='met', forward_geocode='met',
              reverse_geocode='met', immutable_tile_hit='not_measured', dynamic_5xx_timeout_fraction='met')
# D25: "broad geography" as minimums over the cases the rows actually exercised.
MINIMUMS = dict(tile_cities=20, postal_circles='every circle in the pinned postal source', route_cities=10, search_places=10)
SEARCH_PLACE_KM = 25
BUCKETS_MS = (5, 10, 25, 50, 75, 100, 120, 150, 200, 250, 300, 400, 500, 800, 1000, 2000, 5000)
INPUTS = ['scripts/performance/p14_oracle.py', 'scripts/performance/oracle_load.py', 'scripts/performance/mixed-public-load.mjs',
          'scripts/performance/open-arrival.mjs', 'scripts/performance/web-validators.mjs', 'scripts/performance/load_users.py',
          'scripts/performance/load_users_vm.py', 'scripts/performance/p14_keeper.py', 'tests/performance/test_p14_oracle.py',
          'tests/performance/p14-load.test.mjs', 'tests/performance/test_p14_record.py', 'tests/performance/mutations/p14_record.json',
          'execution/maps-priority/p14-t005-oracle/record.py', 'execution/maps-priority/p14-t005-oracle/DECISIONS.md',
          BUDGETS_FILE, WORKLOAD_FILE, 'config/deploy/national-services.json', 'config/deploy/national-search-corpus.json',
          'deploy/compose.production.json'] + \
         [f'deploy/pins/{n}.env' for n in ('app', 'gateway', 'release', 'valhalla', 'caddy', 'postgis', 'martin', 'public', 'nominatim')]
LIMITATIONS = [
    'Oracle staging (maps.labouffe.in), one 4-CPU arm64 VM serving and generating: the adopted mix of 200 logical tiles/s '
    'plus 20 dynamic operations/s from 25 logical actors, in six 0.3-CPU generator shards on the stack ingress network '
    '(D1, D19). Not a production capacity rating; capacity_rated and production_ready stay false.',
    'No edge or cache is on this path: the origin answered all 200 logical tiles/s, and immutable_tile_hit (an edge '
    'target for a warmed immutable tile) is not measured. Tiles are judged against dynamic_public_mvt (D23, D24).',
    'The controller lost its connection to the VM 11 minutes in; the VM-side stage ran to its end and the run was finished '
    'with p14_oracle.py --resume (D24). The lost connection stays in report.json as interrupted.',
    'Latency is offered latency (from each request\'s scheduled instant) over requests scheduled after a 30 s warm-up; '
    'every warm-up request still had to be correct (D18).',
    'Postal identity, postal at-point and bounded relations have no adopted latency target; they are recorded, not judged. '
    'Saved routes were not exercised (D2). Long routes, matrices and browser targets are outside this workload.',
    'Response rows (56 MB) stay local and are bound by SHA-256 in rated-load-histograms.json; the committed run files are '
    'the controller report, per-shard results and configs, keeper session rows and resource samples.',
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
    """Nearest rank, written here rather than imported, so the controller's own helper is not checking itself."""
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


def km(a, b):
    (lon1, lat1), (lon2, lat2) = a, b
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def places(points, radius_km=SEARCH_PLACE_KM):
    """Each point's place: the first earlier place centre within radius_km, else a new place (greedy, in order)."""
    centres, out = [], []
    for point in points:
        k = next((i for i, c in enumerate(centres) if km(c, point) <= radius_km), None)
        if k is None:
            centres.append(point)
            k = len(centres) - 1
        out.append(k)
    return out


def assignment(cycle):
    """(kind, k) of offer g, as mixed-public-load.mjs assignment() computes it: k is the offer's occurrence among its
    kind's offers in the single schedule, and a public case is cases[kind][k % len]."""
    per, rank = {}, []
    for kind in cycle:
        rank.append(per.get(kind, 0))
        per[kind] = per.get(kind, 0) + 1
    return lambda g: (cycle[g % len(cycle)], (g // len(cycle)) * per[cycle[g % len(cycle)]] + rank[g % len(cycle)])


def context_for(report):
    """Everything the re-derivation compares against, from the repository (not from the report it checks)."""
    import national_services_check as check
    import oracle_load
    import p14_oracle
    seconds = report['seconds'] + WARMUP_SECONDS
    services = load('config/deploy/national-services.json')
    features, _ = check.load_postal(services)
    codes = report['inputs']['postal_codes']
    if codes != [c for c, _, _ in p14_oracle.postal_inputs()]:
        raise SystemExit('not recordable: the report\'s postal sample is not the seeded sample')
    postal = [(endpoint, features[code][0]) for code in codes for endpoint in ('postal_code', 'postal_neighbours', 'postal_point')]
    names = [c['name'] for c in p14_oracle.route_candidates()]
    ready = report['readiness']['routes']
    if sorted(names) != sorted(ready):
        raise SystemExit('not recordable: readiness routes are not the seeded candidates')
    routes = [('route_short' if ready[n]['distance_m'] < p14_oracle.SHORT_ROUTE_M else 'route_long', n.rsplit('_', 1)[0])
              for n in names if ready[n]['status'] == 200]
    corpus = load('config/deploy/national-search-corpus.json')
    groups = ([('search_text', (c['lon'], c['lat'])) for c in corpus['addresses']], [('search_reverse', (c['lon'], c['lat'])) for c in corpus['addresses']],
              [('search_places', (c['lon'], c['lat'])) for c in corpus['places']])
    n = max(len(g) for g in groups)
    search = [g[i % len(g)] for i in range(n) for g in groups]  # p14_oracle.search_cases' interleave
    if [e for e, _ in search] != [c['endpoint'] for c in p14_oracle.search_cases('/s/')]:
        raise SystemExit('not recordable: search case order differs from p14_oracle.search_cases')
    search = list(zip([e for e, _ in search], places([p for _, p in search])))
    tiles = p14_oracle.tile_requests()
    per_city = len(tiles) // len(p14_oracle.CITIES)
    workload = load(WORKLOAD_FILE)
    procedure = p14_oracle.PROCEDURES[SID]
    return dict(cycle=oracle_load.cycle(p14_oracle.mix(procedure)), rate=sum(p14_oracle.mix(procedure).values()), expected_kinds=p14_oracle.expected_kinds(procedure, seconds),
                cases=dict(postal=postal, route=routes, search=search),
                tile_city={tuple(t): p14_oracle.CITIES[i // per_city][0] for i, t in enumerate(tiles)},
                minimums=dict(MINIMUMS, postal_circles=len({circle for circle, _ in features.values()})), actors=workload['workload']['concurrent_interactive_sessions'],
                targets={t['id']: t for t in load(BUDGETS_FILE)['latency_targets']},
                error_budget=load(BUDGETS_FILE)['additional_targets']['dynamic_5xx_timeout_fraction_max_exclusive'],
                budgets_sha256=sha(BUDGETS_FILE), adopted_budgets_sha256=workload['references'][BUDGETS_FILE],
                workload_sha256=sha(WORKLOAD_FILE), stated=STATED)


def read_rows(folder, shards):
    """Yields every response row of the stage and returns {file: sha256}."""
    hashes = {}
    for k in range(shards):
        name = Path(folder)/f'rated-{k}-responses.jsonl.gz'
        data = name.read_bytes()
        hashes[str(name.relative_to(ROOT))] = hashlib.sha256(data).hexdigest()
        for line in gzip.decompress(data).splitlines():
            if line:
                yield json.loads(line)
    return hashes


def judge(targets, endpoints, error_budget, dynamic_rows, dynamic_errors):
    """{target: verdict} over the adopted latency targets and the dynamic 5xx/timeout budget."""
    out = {}
    for tid, target in targets.items():
        mapped = sorted(e for e, t in TARGET_OF.items() if t == tid and e in endpoints)
        if tid in NOT_MEASURED:
            out[tid] = dict(verdict='not_measured', reason=NOT_MEASURED[tid], p95_ms=target['p95_ms'], p99_ms=target.get('p99_ms'))
            continue
        if not mapped:
            out[tid] = dict(verdict='not_exercised', p95_ms=target['p95_ms'], p99_ms=target.get('p99_ms'))
            continue
        per = {e: dict(p95_ms=endpoints[e]['p95_ms'], p99_ms=endpoints[e]['p99_ms'],
                       met=endpoints[e]['p95_ms'] <= target['p95_ms'] and (target.get('p99_ms') is None or endpoints[e]['p99_ms'] <= target['p99_ms']))
               for e in mapped}
        out[tid] = dict(verdict='met' if all(v['met'] for v in per.values()) else 'failed', p95_ms=target['p95_ms'], p99_ms=target.get('p99_ms'),
                        boundary=target['measurement_boundary'], endpoints=per)
    fraction = dynamic_errors / dynamic_rows if dynamic_rows else None
    out['dynamic_5xx_timeout_fraction'] = dict(verdict='met' if fraction is not None and fraction < error_budget else 'failed',
                                               max_exclusive=error_budget, observed=fraction, dynamic_rows=dynamic_rows, errors=dynamic_errors)
    return out


def rederive(report, rows, ctx):
    """The run's result from its raw rows and the repository, independent of the controller's summary. Raises
    SystemExit on any disagreement; returns the histogram document's derived part."""
    if report.get('procedure') != SID or report.get('stage') != 'rated' or report.get('seconds') != RATED_SECONDS:
        raise SystemExit(f'refused: not a rated {SID} run (stage={report.get("stage")!r}, seconds={report.get("seconds")!r}); '
                         'a bounded run is engineering evidence only')
    problems = []
    for key, want in (('passed', True), ('errors', []), ('cleanup', 'removed'), ('capacity_rated', False), ('production_ready', False)):
        if report.get(key) != want:
            problems.append(f'report {key}={report.get(key)!r}')
    if report.get('engineering_only'):
        problems.append('report is engineering_only')
    if report.get('interrupted') not in ([], RESUMED):
        problems.append(f'report interrupted={report.get("interrupted")!r}')
    assertions = report.get('assertions') or {}
    if len(assertions) != ASSERTIONS or not all(assertions.values()):
        problems.append(f'not all {ASSERTIONS} controller assertions true')
    placement = report['placement']
    if placement.get('warmup_seconds') != WARMUP_SECONDS or placement.get('shards') != SHARDS:
        problems.append('placement warm-up or shards differ from D18/D19')
    if report.get('workload_sha256') != ctx['workload_sha256'] or ctx['budgets_sha256'] != ctx['adopted_budgets_sha256']:
        problems.append('workload or budget file differs from the adopted one')
    if report.get('cycle_sha256') != hashlib.sha256(json.dumps(ctx['cycle']).encode()).hexdigest():
        problems.append('schedule cycle differs from the adopted mix')
    stage = report['stages']['rated']
    warmup_ms = WARMUP_SECONDS * 1000
    assign = assignment(ctx['cycle'])
    # Decoded tile sizes are the readiness capture's, in case order; a map offer's case is its occurrence k (no row holds one).
    sizes = (report.get('readiness') or {}).get('tile_decoded_bytes')
    if not isinstance(sizes, list) or len(sizes) != report['readiness']['tiles'] or not sizes or not all(type(n) is int and n > 0 for n in sizes):
        raise SystemExit('refused: the report holds no readiness tile sizes')
    total = sum(ctx['expected_kinds'].values())
    seen = bytearray(total)
    endpoints, kinds, actors, latency, geo = {}, {}, set(), {}, dict(tile_cities=set(), postal_circles=set(), route_cities=set(), search_places=set())
    warmup_rows = 0
    bad = []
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
        e = endpoints.setdefault(endpoint, dict(kind=row['kind'], offered=0, correct=0, classes={}, bytes=0, decoded_bytes=0, refusals={}))
        e['offered'] += 1
        e['correct'] += bool(row.get('correct')) and not row.get('unsent')
        e['classes'][cls] = e['classes'].get(cls, 0) + 1
        e['bytes'] += row.get('bytes') or 0
        e['decoded_bytes'] += sizes[k % len(sizes)] if kind == 'map' and row.get('correct') else 0
        if row.get('refusal_code'):
            e['refusals'][row['refusal_code']] = e['refusals'].get(row['refusal_code'], 0) + 1
        kinds[row['kind']] = kinds.get(row['kind'], 0) + 1
        actors.add(row['logical_actor'])
        if row['logical_actor'] != g % ctx['actors']:
            bad.append(f'offer {g}: actor {row["logical_actor"]}')
        if row['scheduled_ms'] >= warmup_ms and not row.get('unsent'):
            latency.setdefault(endpoint, []).append(row['offered_elapsed_ms'])
        elif row['scheduled_ms'] < warmup_ms:
            warmup_rows += 1
        if kind == 'map':
            city = ctx['tile_city'].get(tuple(row.get('tile_xyz') or ()))
            if city is None:
                bad.append(f'offer {g}: tile {row.get("tile_xyz")} outside the declared set')
            geo['tile_cities'].add(city)
        elif kind in ctx['cases']:
            cases = ctx['cases'][kind]
            case_endpoint, where = cases[k % len(cases)]
            if case_endpoint != endpoint:
                bad.append(f'offer {g}: endpoint {endpoint} where case {k % len(cases)} is {case_endpoint}')
            geo[dict(postal='postal_circles', route='route_cities', search='search_places')[kind]].add(where)
    if bad:
        problems.append(f'{len(bad)} rows disagree with the schedule, e.g. ' + '; '.join(bad[:3]))
    missing = total - sum(seen)
    if missing:
        problems.append(f'{missing} scheduled offers have no row')
    if kinds != ctx['expected_kinds']:
        problems.append('offered kinds differ from the declared mix')
    reported = stage['endpoints']
    if set(endpoints) != set(reported):
        problems.append(f'endpoints {sorted(endpoints)} differ from the report\'s {sorted(reported)}')
    for name, e in endpoints.items():
        values = latency.get(name, [])
        e.update(measured=len(values), p50_ms=nearest_rank(values, .5), p95_ms=nearest_rank(values, .95), p99_ms=nearest_rank(values, .99),
                 max_ms=max(values) if values else None, mean_bytes=round(e.pop('bytes') / e['offered']),
                 histogram=histogram(values))
        decoded = e.pop('decoded_bytes')
        if decoded:
            e['mean_decoded_bytes'] = round(decoded / e['offered'])
        e['counts'] = {c: e['classes'].get(c, 0) for c in ('2xx', '4xx', '429', '5xx', 'timeout', 'transport', 'unsent')}
        if e['correct'] != e['offered']:
            problems.append(f'{name}: {e["offered"] - e["correct"]} incorrect rows')
        r = reported.get(name) or {}
        if r.get('offered') != e['offered'] or r.get('correct') != e['correct'] or r.get('classes') != e['classes'] or r.get('measured') != e['measured']:
            problems.append(f'{name}: counts differ from the report')
        if any(r.get(k) != e[k] for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms')):
            problems.append(f'{name}: re-derived percentiles differ from the report')
    if stage.get('offered') != total or stage.get('rows') != total or stage.get('failed') or stage.get('unsent'):
        problems.append(f'stage offered {stage.get("offered")} rows {stage.get("rows")} against the schedule\'s {total}')
    expected_warmup = sum(1 for g in range(total) if g * 1000 / ctx['rate'] < warmup_ms)  # offer g goes at g/rate s (D19)
    if not warmup_rows or warmup_rows != expected_warmup or not (report['resources'].get('warmup') or {}).get('samples'):
        problems.append(f'warm-up not recorded: {warmup_rows} rows (schedule {expected_warmup}), samples {(report["resources"].get("warmup") or {}).get("samples")}')
    if len(actors) != ctx['actors'] or stage.get('logical_actors') != ctx['actors']:
        problems.append(f'{len(actors)} distinct actors, adopted {ctx["actors"]}')
    spread = {k: len(v - {None}) for k, v in geo.items()}
    minimum = ctx['minimums']
    for key, least in minimum.items():
        if spread[key] < least:
            problems.append(f'geography: {spread[key]} {key}, minimum {least}')
    for name in ('cleanup_before', 'cleanup_after'):
        c = (report.get(name) or {})
        removed = c.get('cleanup') or {}
        if c.get('error_kind') is not None or removed.get('ok') is not True or not removed.get('remaining') or any(removed['remaining'].values()):
            problems.append(f'{name} did not leave 0 rows')
    dynamic = [e for e in endpoints.values() if e['kind'] != 'map']
    verdicts = judge(ctx['targets'], endpoints, ctx['error_budget'], sum(e['offered'] for e in dynamic),
                     sum(e['counts']['5xx'] + e['counts']['timeout'] for e in dynamic))
    judged = {t: v['verdict'] for t, v in verdicts.items() if t in ctx['stated']}
    if judged != ctx['stated']:
        problems.append(f'budget verdicts {judged} differ from those D24/D25 state {ctx["stated"]}')
    if problems:
        raise SystemExit('not recordable: ' + '; '.join(problems))
    return dict(endpoints=dict(sorted(endpoints.items())), budgets=verdicts, warmup=dict(seconds=WARMUP_SECONDS, rows=warmup_rows,
                resource_samples=report['resources']['warmup']['samples']), actors=len(actors), offers=total,
                geography=dict(observed=spread, minimums=minimum, search_place_radius_km=SEARCH_PLACE_KM))


def histogram(values):
    """Counts per latency bucket (upper bound ms, inclusive), with the budget thresholds among the bounds."""
    counts = [0] * (len(BUCKETS_MS) + 1)
    for v in values:
        counts[next((i for i, b in enumerate(BUCKETS_MS) if v <= b), len(BUCKETS_MS))] += 1
    return dict(upper_bounds_ms=list(BUCKETS_MS) + [None], counts=counts)


class Rows:
    """An iterator over read_rows that keeps the generator's return value (the file hashes)."""
    def __init__(self, folder, shards):
        self.gen, self.value = read_rows(folder, shards), None

    def __iter__(self):
        self.value = yield from self.gen


def check(run):
    folder = ROOT/RUNS/run
    report = json.loads((folder/'report.json').read_text())
    if report.get('stage') != 'rated' or report.get('seconds') != RATED_SECONDS:
        return report, rederive(report, [], {})  # refuses before reading anything else
    rows = Rows(folder, report['placement']['shards'])
    derived = rederive(report, rows, context_for(report))
    derived['rows_sha256'] = rows.value
    return report, derived


def main(run, *flags):
    if flags not in ((), ('--check',)):
        raise SystemExit('usage: record.py <run id> [--check]')
    report, derived = check(run)
    summary = dict(run=run, offers=derived['offers'], actors=derived['actors'], warmup=derived['warmup'], geography=derived['geography'],
                   budgets={t: v['verdict'] for t, v in derived['budgets'].items()},
                   endpoints={n: dict(offered=e['offered'], measured=e['measured'], counts=e['counts'],
                                      **{k: round(e[k], 1) for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms')}) for n, e in derived['endpoints'].items()})
    if flags:
        print(json.dumps(summary, indent=2))
        return
    folder = RUNS/run
    ledger = load(LEDGER)
    passed = sum(r['status'] == 'passed' for r in ledger['rows'])
    assert ledger['new_passed'] == passed and ledger['current_passed'] == ledger['baseline_passed'] + passed, 'ledger counts disagree'
    row = next(r for r in ledger['rows'] if r['scenario_id'] == SID)
    assert row['status'] != 'passed', 'already recorded'

    histograms_path = EVIDENCE/'rated-load-histograms.json'
    stage = report['stages']['rated']
    dump(histograms_path, dict(
        schema_version=1, id=SID, run_id=run, workload=report['workload'], workload_sha256=report['workload_sha256'],
        budgets_file=BUDGETS_FILE, budgets_sha256=sha(BUDGETS_FILE), mix=report['mix'], placement=report['placement'],
        latency='offered latency: completion minus the scheduled instant, nearest rank over requests scheduled after the warm-up',
        derived_from_rows=derived, setup=stage['setup'], keepers=report['keepers'], writes_per_user_per_minute=report['writes_per_user_per_minute'],
        resources={k: report['resources'][k] for k in ('warmup', 'measured')}, active_data_unchanged=report['before'] == report['after'],
        interrupted=report['interrupted'], resumed=report['interrupted'] == RESUMED, response_rows_sha256=derived['rows_sha256'],
        capacity_rated=False, production_ready=False, limitations=LIMITATIONS))
    committed = sorted(p for p in (ROOT/folder).iterdir() if not p.name.endswith('-responses.jsonl.gz'))
    start = datetime.strptime(run, '%Y%m%dT%H%M%SZ').replace(tzinfo=timezone.utc)
    results = [json.loads((ROOT/folder/f'rated-{k}-load-result.json').read_text()) for k in range(SHARDS)]
    finish = max(datetime.fromisoformat(r['started_at_utc'].replace('Z', '+00:00')).timestamp() + r['elapsed_seconds'] for r in results)
    manifest_path = EVIDENCE/'manifest.json'
    manifest = {
        'schema_version': 1, 'id': SID, 'status': 'passed',
        'scope': ('Original procedure executed on Oracle staging (maps.labouffe.in): 30 minutes after a recorded 30 s warm-up '
                  'of the adopted mix (200 logical tiles/s plus 20 dynamic operations/s: postal, short routes, search, signed-in '
                  'area/note reads and writes, bounded relations) from 25 distinct actors over 20 cities and every postal circle. '
                  'Per-endpoint p50/p95/p99/max and 2xx/4xx/429/5xx/timeouts re-derived from raw rows and judged against '
                  'workloads.v1.json. Not a capacity rating and not production acceptance.'),
        'command': ['python3', 'scripts/performance/p14_oracle.py', '--seconds', '1800'],
        'started_at_utc': start.isoformat(), 'finished_at_utc': datetime.fromtimestamp(finish, timezone.utc).isoformat(),
        'inputs_sha256': {p: sha(p) for p in INPUTS},
        'artifacts': [{'path': str(histograms_path), 'sha256': sha(histograms_path)}] +
                     [{'path': str(p.relative_to(ROOT)), 'sha256': sha(p.relative_to(ROOT))} for p in committed],
        'limitations': LIMITATIONS,
    }
    dump(manifest_path, manifest)
    from review_maps_core import Files, audit_manifest
    errors = audit_manifest(Files(ROOT), manifest)
    assert not errors, errors

    e = derived['endpoints']
    row.update(status='passed', verified_receipt=str(manifest_path), decision=(
        f'Oracle staging rated run {run} (finished with --resume after a lost controller connection, D24): all 15 controller '
        f'assertions pass and re-derive from raw rows. {derived["offers"]} offers after a 30 s warm-up, all correct, no 4xx/429/5xx/'
        f'timeouts, {derived["actors"]} actors, tiles from {derived["geography"]["observed"]["tile_cities"]} cities, postal from all '
        f'{derived["geography"]["observed"]["postal_circles"]} circles. p95/p99 ms: map {e["map"]["p95_ms"]:.1f}/{e["map"]["p99_ms"]:.1f}, '
        f'route_short {e["route_short"]["p95_ms"]:.1f}/{e["route_short"]["p99_ms"]:.1f}, search_places {e["search_places"]["p95_ms"]:.1f}/'
        f'{e["search_places"]["p99_ms"]:.1f}. Budgets met: dynamic_public_mvt, postal_neighbours, area_metadata, short_route, '
        'forward_geocode, reverse_geocode, dynamic 5xx/timeout fraction; immutable_tile_hit not measured (no edge cache). '
        'One 4-CPU VM; capacity_rated and production_ready false.'))
    ledger['current_passed'] += 1
    ledger['new_passed'] += 1
    ledger['remaining'] -= 1
    ledger['updated_at_utc'] = datetime.now(timezone.utc).isoformat()
    dump(LEDGER, ledger)

    state = load('execution/STATE.json')
    state['scenarios'][SID] = dict(status='passed', evidence_path=str(manifest_path), scope=manifest['scope'], run_id=run,
                                   previous_state=state['scenarios'].get(SID))
    dump('execution/STATE.json', state)

    checklist, validation = ROOT/row['checklist_path'], ROOT/row['validation_path']
    old = '- [ ] `' + SID + '` —'
    text = checklist.read_text()
    assert text.count(old) == 1, 'checklist entry not found once'
    line = next(item for item in text.splitlines() if item.startswith(old))
    checklist.write_text(text.replace(line, line.replace('- [ ]', '- [x]', 1) + ' **Passed on staging** — [receipt](../../../' + str(manifest_path) + ').'))
    text = validation.read_text()
    head = '### ' + SID + ' '
    section = text[text.index(head):]
    status_line = next(item for item in section.splitlines() if item.startswith('**Status:**'))
    assert status_line.startswith('**Status:** planned / not run.'), 'unexpected validation status'
    validation.write_text(text[:text.index(head)] + section.replace(status_line, status_line.replace(
        '**Status:** planned / not run.', '**Status:** passed on staging, run ' + run + ' ([receipt](../../../' + str(manifest_path) + ')).', 1), 1))
    print(json.dumps({'recorded': SID, 'receipt': str(manifest_path), 'counts': {k: ledger[k] for k in ('current_passed', 'new_passed', 'remaining')}}))


if __name__ == '__main__':
    main(*sys.argv[1:])

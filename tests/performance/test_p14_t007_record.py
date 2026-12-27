"""P14-T007 recorder (execution/maps-priority/p14-t007-oracle/record.py) on a synthetic, scaled 120 s soak.

The fixture's report endpoints come from the controller's own oracle_load.merge, so the recorder must re-derive the
controller's numbers independently. Each gate of Phase3_Soak/validation.md is shown failing on its own defect while every
other gate holds, and a run that is not recordable (not the full soak, changed validation.md, rows off the schedule,
report disagreement) is refused before any gate is judged.
Planted defects: tests/performance/mutations/p14_t007_record.json.
"""
import copy
import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
import oracle_load  # noqa: E402
import p14_oracle  # noqa: E402

spec = importlib.util.spec_from_file_location('p14_t007_record', ROOT/'execution/maps-priority/p14-t007-oracle/record.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)

MIB = 1 << 20
SECONDS = 90  # scaled: 120 s with the warm-up, eight 11.25 s buckets
RATE = sum(record.MIX.values())
TOTAL = RATE * (SECONDS + record.WARMUP_SECONDS)
CYCLE = record.SMOKE.cycle(record.MIX)
START = 1_800_000_000.0
WINDOW = (START + record.WARMUP_SECONDS, START + SECONDS + record.WARMUP_SECONDS)
TILES = {(12, i, i): f'city{i}' for i in range(20)}
POSTAL = [(e, c) for c in ('north', 'south') for e in ('postal_code', 'postal_neighbours', 'postal_point')]
ROUTES = [('route_short' if i % 2 else 'route_long', f'rcity{i}') for i in range(10)]
SEARCH = [(('search_text', 'search_reverse', 'search_places')[i % 3], i) for i in range(10)]
WRITES = ('area_update', 'area_create', 'note_create')
TARGETS = {t['id']: t for t in (
    dict(id='immutable_tile_hit', p95_ms=25, p99_ms=75, measurement_boundary='edge'),
    dict(id='dynamic_public_mvt', p95_ms=100, p99_ms=250, measurement_boundary='ingress'),
    dict(id='postal_neighbours', p95_ms=120, p99_ms=250, measurement_boundary='ingress'),
    dict(id='area_metadata', p95_ms=200, p99_ms=500, measurement_boundary='ingress'),
    dict(id='short_route', p95_ms=300, p99_ms=800, measurement_boundary='ingress'),
    dict(id='long_route', p95_ms=800, p99_ms=2000, measurement_boundary='ingress'),
    dict(id='forward_geocode', p95_ms=400, p99_ms=None, measurement_boundary='ingress'),
    dict(id='reverse_geocode', p95_ms=250, p99_ms=None, measurement_boundary='ingress'))}
LATENCY = dict(map=20, postal_code=10, postal_neighbours=30, postal_point=40, route_short=150, route_long=400, search_text=100,
               search_reverse=60, search_places=200, area_get=50, area_update=60, area_create=70, note_create=50, relation=80)
SERVICES = ('proxy', 'gateway', 'edge', 'spatial', 'routing', 'assets', 'public', 'martin', 'database', 'valhalla', 'nominatim', 'release')
SPEC = record.Spec(SECONDS, scaled=True)


def context(**changes):
    kinds = {}
    for g in range(TOTAL):
        kinds[CYCLE[g % len(CYCLE)]] = kinds.get(CYCLE[g % len(CYCLE)], 0) + 1
    ctx = dict(cycle=CYCLE, expected_kinds=kinds, cases=dict(postal=POSTAL, route=ROUTES, search=SEARCH), tile_city=dict(TILES),
               minimums=dict(postal_circles=2), targets=TARGETS, workload_sha256='w', budgets_sha256='b', adopted_budgets_sha256='b',
               validation_sha256='v')
    ctx.update(changes)
    return ctx


def rows():
    assign = record.SMOKE.assignment(CYCLE)
    tiles, out = list(TILES), []
    for g in range(TOTAL):
        kind, k = assign(g)
        user = record.USERS[k % len(record.USERS)]
        if kind == 'map':
            endpoint, extra = 'map', dict(tile_xyz=list(tiles[k % len(tiles)]))
        elif kind == 'write':
            endpoint, extra = WRITES[k % 3], dict(user=user)
        elif kind == 'relation':
            endpoint, extra = 'relation', dict(user=user)
        elif kind == 'area_read':
            endpoint, extra = 'area_get', dict(user=user)
        else:
            cases = context()['cases'][kind]
            endpoint, extra = cases[k % len(cases)][0], dict(case=k % len(cases))
        out.append(dict(offer=g, kind=kind, endpoint=endpoint, logical_actor=g % record.ACTORS, scheduled_ms=g * 1000 / RATE, status=200,
                        status_class='2xx', correct=True, error_kind='none', bytes=1000,
                        offered_elapsed_ms=LATENCY[endpoint] * (1 + (g % 97) / 97), **extra))
    return out


def acl_rows(k):
    out = []
    for j, at in enumerate(record.acl_offsets(k, SPEC.total * 1000)):
        probe = record.ACL_ORDER[j % 4]
        status, code = record.ACL_EXPECT[probe]
        peer = None if probe == 'acl_area_get_anonymous' else record.USERS[(k + 1 + j % 5) % 6]
        out.append(dict(probe=probe, user=record.USERS[k], peer=peer, scheduled_ms=at, status=status, refusal_code=code, correct=True))
    return out


def results(data):
    creates = {u: sum(1 for r in data if r.get('user') == u and r['endpoint'] == 'area_create') for u in record.USERS}
    notes = {u: sum(1 for r in data if r.get('user') == u and r['endpoint'] == 'note_create' and r['correct']) for u in record.USERS}
    out = []
    for k, user in enumerate(record.USERS):
        item = dict(target='area', slot='pool', status=200, correct=True, expected_revision=1, revision=1)
        back = [dict(item, slot='a')] + [dict(item) for _ in range(3 + creates[user] + notes[user])]
        out.append(dict(started_at_utc='2027-01-15T08:00:00.00%dZ' % k, elapsed_seconds=SPEC.total + 1.0, acl=dict(rows=acl_rows(k)),
                        readback=dict(rows=back, lost=0, uncertain=0, unacknowledged_creates=0, refused_attempts=0, complete=True)))
    return out


def keepers():
    out = []
    for _ in record.USERS:
        lines = [dict(population='keeper', **{'pass': 0}, t=START - 5, users=[dict(reused=False)])]
        lines += [dict(population='session', endpoint='activity', status=200, t=START + s) for s in range(0, SECONDS + 31, 60)]
        lines += [dict(event='stopped')]
        out.append('\n'.join(json.dumps(x) for x in lines))
    return out


def fast():
    return '\n'.join(f't {START + s}' for s in range(SECONDS + record.WARMUP_SECONDS + 2))


def slow():
    out = []
    for s in range(0, SECONDS + record.WARMUP_SECONDS + 1):  # every second, so each half holds about 45 samples
        containers = {name: dict(anon=100 * MIB, shmem=MIB, memory_max=512 * MIB, fds=50, threads=20, pids=10, established_in=5,
                                 established_out=5, time_wait=3, restarts=0) for name in SERVICES}
        out.append(dict(t=START + s, errors=[], containers=containers,
                        host=dict(root_used=10_000 * MIB, results_bytes=0, swap_used=0, mem_available=8_000 * MIB),
                        database=dict(db_bytes=500 * MIB + s * 1000, wal_bytes=64 * MIB, locks_waiting=0, shared_memory_bytes=150 * MIB,
                                      connections_by_state=dict(active=3, idle=10), delivery_jobs=dict(complete=5),
                                      outbox=dict(pending=1, pending_after_failed_attempt=0, dead_lettered=0))))
    return out


def report(data, stage='bounded'):
    merged = oracle_load.merge([dict(status='passed', offered=len(data), completed=len(data), failed=0, unsent=0,
                                     elapsed_seconds=SPEC.total)], data, 6, record.WARMUP_SECONDS * 1000)
    merged.update(start_epoch=START, setup=[dict(user=u, correct=True) for u in record.USERS for _ in range(4)])
    creates = sum(1 for r in data if r['endpoint'] in ('area_create', 'note_create') and r['correct'])
    return dict(procedure='P14-T007', stage=stage, seconds=SECONDS, errors=[], cleanup='removed', capacity_rated=False, production_ready=False,
                interrupted=[], validation_sha256='v', placement=dict(warmup_seconds=30, shards=6), load_users=list(record.USERS),
                workload_sha256='w', mix=dict(record.MIX), cycle_sha256=hashlib.sha256(json.dumps(CYCLE).encode()).hexdigest(),
                stages={stage: merged}, before=dict(release='r1', containers=dict(app='c1')), after=dict(release='r1', containers=dict(app='c1')),
                cleanup_before=dict(error_kind=None, cleanup=dict(ok=True, remaining=dict(t=0), deleted=0)),
                cleanup_after=dict(error_kind=None, cleanup=dict(ok=True, remaining=dict(t=0, u=0), deleted=creates + 24)))


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_rows = rows()

    def setUp(self):
        self.saved = record.DB_BYTES_PER_WRITE_MAX
        self.assertEqual(record.DB_BYTES_PER_WRITE_MAX, 5 * 1024, 'the bound Phase 2 fixed (S17)')
        record.DB_BYTES_PER_WRITE_MAX = 64 * 1024  # the fixture's database grows 1,000 B a second on few writes
        self.rows = copy.deepcopy(self.base_rows)
        self.results, self.keepers, self.fast, self.slow = results(self.rows), keepers(), fast(), slow()

    def tearDown(self):
        record.DB_BYTES_PER_WRITE_MAX = self.saved

    def run_it(self, rep=None, ctx=None, spec=SPEC):
        return record.rederive(rep or report(self.rows), iter(self.rows), self.results, self.keepers, self.fast, self.slow, ctx or context(), spec)

    def failing(self, **kw):
        _, gates = self.run_it(**kw)
        return sorted(k for k, v in gates.items() if not v)

    def refused(self, text, **kw):
        with self.assertRaises(SystemExit) as caught:
            self.run_it(**kw)
        self.assertIn(text, str(caught.exception))

    def rows_where(self, test):
        return [r for r in self.rows if test(r)]

    def in_bucket(self, h, kind=None):
        lo, hi = (record.WARMUP_SECONDS + h * SPEC.bucket_s) * 1000, (record.WARMUP_SECONDS + (h + 1) * SPEC.bucket_s) * 1000
        return self.rows_where(lambda r: lo <= r['scheduled_ms'] < hi and (kind is None or r['kind'] == kind))


class Recordable(Fixture):
    def test_a_clean_soak_passes_every_gate_and_rederives_the_controllers_numbers(self):
        derived, gates = self.run_it()
        self.assertEqual(len(gates), 15)
        self.assertTrue(all(gates.values()), sorted(k for k, v in gates.items() if not v))
        stats = oracle_load.endpoint_stats(self.rows, record.WARMUP_SECONDS * 1000)
        for name, e in derived['endpoints'].items():
            self.assertEqual([e[k] for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms', 'measured', 'offered')],
                             [stats[name][k] for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms', 'measured', 'offered')])
        self.assertEqual(derived['acl']['probes'], derived['acl']['expected'])
        self.assertEqual(derived['unbounded_series'], [])
        self.assertEqual(len([n for n in derived['growth'] if n.startswith('memory:')]), 2 * len(SERVICES))
        self.assertEqual(derived['geography']['observed'], dict(tile_cities=20, postal_circles=2, route_cities=10, search_places=10))

    def test_the_recorders_constants_are_the_controllers_and_the_generators(self):
        procedure = p14_oracle.PROCEDURES['P14-T007']
        self.assertEqual(record.MIX, p14_oracle.mix(procedure))
        self.assertEqual(record.USERS, list(procedure['users']))
        self.assertEqual(record.SECONDS, procedure['full_seconds'])
        for k in range(6):
            self.assertEqual(record.acl_offsets(k, 28830000), p14_oracle.acl_offsets_ms(procedure, k, 28830000))
        self.assertEqual(sum(len(record.acl_offsets(k, 28830000)) for k in range(6)), 2877)
        self.assertEqual(record.SMOKE.cycle(record.MIX), oracle_load.cycle(record.MIX))
        self.assertEqual(RATE * (record.SECONDS + record.WARMUP_SECONDS), 6_342_600)

    def test_without_a_calibrated_bound_database_growth_is_never_bounded(self):
        record.DB_BYTES_PER_WRITE_MAX = None
        self.assertEqual(self.failing(), ['no_unexplained_growth'])

    def test_refuses_any_run_but_the_full_soak(self):
        full = record.Spec(record.SECONDS)
        for change in (dict(stage='bounded'), dict(stage='soak', seconds=1200), dict(procedure='P14-T005', stage='soak', seconds=28800)):
            self.refused('a shorter or bounded run is never an eight-hour soak', rep=dict(report(self.rows), **change), spec=full)

    def test_refuses_a_changed_validation_file_and_unresumed_interruptions(self):
        full = record.Spec(record.SECONDS)
        rep = report(self.rows, 'soak')
        rep['seconds'] = record.SECONDS
        self.refused('validation.md changed after the run', rep=rep, ctx=context(validation_sha256='edited'), spec=full)
        two = [dict(stage='bounded', error_kind='ControllerStopped')] * 2
        self.refused('report interrupted=', rep=dict(report(self.rows), interrupted=two))
        self.refused('report interrupted=', rep=dict(report(self.rows), interrupted=[dict(stage='bounded', error_kind='ValueError')]))
        derived, _ = self.run_it(rep=dict(report(self.rows), interrupted=[dict(stage='bounded', error_kind='ControllerStopped', detail=None)]))
        self.assertTrue(derived)
        self.refused('report errors=', rep=dict(report(self.rows), errors=['x']))

    def test_refuses_rows_off_the_schedule_and_report_disagreement(self):
        rep = report(self.rows)
        self.rows[next(r['offer'] for r in self.rows if r['kind'] == 'route')]['kind'] = 'map'
        self.refused('where the schedule has', rep=rep)
        self.rows = copy.deepcopy(self.base_rows)
        self.rows[next(r['offer'] for r in self.rows if r['kind'] == 'write')]['user'] = 999
        self.refused('by user 999', rep=rep)
        self.rows = copy.deepcopy(self.base_rows)
        self.rows.pop()
        self.refused('1 offers have no row', rep=rep)
        self.rows = copy.deepcopy(self.base_rows)
        rep['stages']['bounded']['endpoints']['route_short']['p95_ms'] += 1
        self.refused('differ from the rows', rep=rep)

    def test_refuses_a_soak_whose_stage_never_ran(self):
        with tempfile.TemporaryDirectory() as runs, mock.patch.object(record, 'RUNS', Path(runs)):
            (Path(runs)/'R1').mkdir()
            (Path(runs)/'R1'/'report.json').write_text(json.dumps(dict(procedure='P14-T007', stage='soak', seconds=record.SECONDS, cleanup='removed',
                                                                         errors=[dict(stage='prepare', error_kind='RuntimeError', detail='upload_failed:prepare')])))
            with self.assertRaisesRegex(SystemExit, 'not recordable: the soak stage never ran'):
                record.check('R1')

    def test_refuses_shards_that_did_not_share_one_start(self):
        self.results[3]['started_at_utc'] = '2027-01-15T08:00:00.200Z'
        self.refused('one start instant')


class Inputs(unittest.TestCase):
    def test_every_named_input_is_in_the_repository(self):
        """24 Dec 2026: a test file split a week earlier was still named here, so the recorder stopped half-way through writing a pass."""
        self.assertEqual([p for p in record.INPUTS if not (ROOT/p).is_file()], [])


class SecondRunOfRecord(unittest.TestCase):
    def test_a_recorded_failure_is_replaced_and_a_pass_is_not(self):
        folder = ROOT/'phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity'
        failed = '- [ ] `P14-T007` — Soak; all variants. **Failed on staging** (no_429, full_window_covered) — [receipt](../a.json).'
        self.assertEqual(record.unmarked(failed), '- [ ] `P14-T007` — Soak; all variants.')
        self.assertEqual(record.unmarked('- [ ] `P14-T007` — Soak.'), '- [ ] `P14-T007` — Soak.')
        line = next(x for x in (folder/'checklist.md').read_text().splitlines() if '`P14-T007`' in x)
        self.assertNotIn('Failed on staging', record.unmarked(line), 'the real checklist line')
        new = '**Status:** passed on staging, run R ([receipt](x)).'
        for old in ('**Status:** planned / not run.', '**Status:** failed on staging, run 20261217T081025Z ([receipt](../m.json)).'):
            self.assertEqual(record.restated(old + ' **Category:** performance.', new), new + ' **Category:** performance.')
        with self.assertRaises(AssertionError):
            record.restated('**Status:** passed on staging, run R ([receipt](x)). **Category:** performance.', new)


class EachGate(Fixture):
    def test_workload_or_mix(self):
        self.assertEqual(self.failing(rep=dict(report(self.rows), workload_sha256='other')), ['workload_adopted_and_mix_is_small_pilot'])

    def test_full_window(self):
        self.fast = '\n'.join(line for line in fast().splitlines() if not START + 50 <= float(line[2:]) <= START + 62)
        self.assertEqual(self.failing(), ['full_window_covered'])
        self.fast = fast()
        self.slow[50]['errors'] = ['database:database_query_failed']
        self.assertEqual(self.failing(), ['full_window_covered'])
        self.slow = slow()
        self.results[2]['elapsed_seconds'] = SPEC.total - 1
        self.assertEqual(self.failing(), ['full_window_covered'])

    def test_dropped_iteration(self):
        row = self.in_bucket(2, 'map')[0]
        row.update(unsent=True, status=None, status_class='unsent', correct=False)
        self.assertEqual(self.failing(), ['no_dropped_iterations'])

    def test_incorrect_2xx(self):
        self.in_bucket(2, 'map')[0]['correct'] = False
        self.assertEqual(self.failing(), ['no_incorrect_2xx'])

    def test_unexpected_4xx_and_429(self):
        self.in_bucket(2, 'map')[0].update(status=404, status_class='4xx', correct=False)
        self.assertEqual(self.failing(), ['no_unexpected_4xx'])
        self.rows = copy.deepcopy(self.base_rows)
        self.in_bucket(2, 'map')[0].update(status=429, status_class='429', correct=False)
        self.assertEqual(self.failing(), ['no_429'])

    def test_unanswered_fraction_in_one_hour(self):
        for row in self.in_bucket(4, 'area_read')[:3]:
            row.update(status=503, status_class='5xx', correct=False)
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['unanswered_fraction_within_budget_every_hour'])
        self.assertLess(derived['errors']['dynamic']['fraction'], record.ERROR_FRACTION_MAX_EXCLUSIVE)  # the full window alone holds
        self.rows = copy.deepcopy(self.base_rows)
        for row in self.in_bucket(4, 'map')[:12]:
            row.update(status=None, error_kind='timeout', status_class='timeout', correct=False)
        self.assertEqual(self.failing(), ['unanswered_fraction_within_budget_every_hour'])

    def test_latency_in_one_hour(self):
        maps = self.in_bucket(5, 'map')
        for row in maps[:len(maps) // 14]:  # 7% of one hour: its p95 fails, the full window's p99 (0.9%) holds
            row['offered_elapsed_ms'] = 400
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['latency_targets_met_full_window_and_every_hour'])
        self.assertTrue(derived['latency_targets']['dynamic_public_mvt']['endpoints']['map']['met'])  # the full window alone holds
        self.assertEqual(derived['latency_targets']['dynamic_public_mvt']['endpoints']['map']['hours_failed'], [5])

    def test_recurring_failure(self):
        for h in (1, 3, 6):
            self.in_bucket(h, 'map')[0].update(status=502, status_class='5xx', correct=False)
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['no_recurring_failure'])
        self.assertEqual(list(derived['recurring_failures']), ['map|5xx|none'])
        self.rows = copy.deepcopy(self.base_rows)
        for h in (1, 3):
            self.in_bucket(h, 'map')[0].update(status=502, status_class='5xx', correct=False)
        self.assertEqual(self.failing(), [])

    def test_acl_probe(self):
        self.results[4]['acl']['rows'][0].update(status=200, refusal_code=None)
        self.assertEqual(self.failing(), ['acl_probes_correct'])
        self.results = results(self.rows)
        self.results[4]['acl']['rows'].pop()
        self.assertEqual(self.failing(), ['acl_probes_correct'])

    def test_acknowledged_write_lost(self):
        self.results[1]['readback']['rows'][2].update(status=404, correct=False)
        self.assertEqual(self.failing(), ['no_acknowledged_write_lost'])
        self.results = results(self.rows)
        self.results[1]['readback']['rows'][0]['revision'] = 2  # area A changed: a foreign PUT committed
        self.assertEqual(self.failing(), ['no_acknowledged_write_lost'])

    def test_sessions_budget_and_gaps(self):
        burst = [json.dumps(dict(population='keeper', **{'pass': i}, t=START + i, users=[dict(reused=False)])) for i in range(15)]
        self.keepers[0] += '\n' + '\n'.join(burst)
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['sessions_rotated_within_budget_and_quota'])
        self.assertEqual(derived['sessions'][0]['max_sign_ins_per_hour'], 16)
        self.keepers = keepers()
        self.keepers[2] = '\n'.join(line for line in self.keepers[2].splitlines() if '"stopped"' not in line)
        self.assertEqual(self.failing(), ['sessions_rotated_within_budget_and_quota'])
        self.keepers = keepers()
        self.keepers[3] = '\n'.join(line for line in self.keepers[3].splitlines() if '"activity"' not in line or '"t": %s' % START in line)
        self.assertEqual(self.failing(), [])  # 120 s from the only refresh to the window end is within 180 s
        self.keepers[3] = '\n'.join(line for line in self.keepers[3].splitlines() if '"activity"' not in line)
        self.assertEqual(self.failing(), ['sessions_rotated_within_budget_and_quota'])

    def test_growth_of_each_class(self):
        def grow(apply):
            self.slow = slow()
            for line in self.slow:
                apply(line, (line['t'] - START) / (SECONDS + record.WARMUP_SECONDS))
            derived, gates = self.run_it()
            self.assertEqual(sorted(k for k, v in gates.items() if not v), ['no_unexplained_growth'])
            return derived['unbounded_series']
        self.assertEqual(grow(lambda line, f: line['containers']['gateway'].update(anon=int(100 * MIB + f * 400 * MIB))), ['memory:gateway:anon'])
        self.assertEqual(grow(lambda line, f: line['containers']['public'].update(fds=50 + int(f * 200))), ['bounded:public:fds'])
        self.assertEqual(grow(lambda line, f: line['containers']['routing'].update(restarts=int(f > .5))), ['restarts:routing'])
        self.assertEqual(grow(lambda line, f: line['database']['outbox'].update(dead_lettered=int(f > .9))), ['zero:database:outbox_dead_lettered'])
        self.assertEqual(grow(lambda line, f: line['database']['outbox'].update(pending=1 + int(f * 100))), ['bounded:database:outbox_pending'])
        self.assertEqual(grow(lambda line, f: line['host'].update(mem_available=8_000 * MIB - int(f > .7) * 1024 * MIB)), ['floor:host:mem_available'])
        self.assertEqual(grow(lambda line, f: line['database'].update(db_bytes=500 * MIB + int(f * 1024 * MIB))), ['data:database:db_bytes'])
        self.assertEqual(grow(lambda line, f: line['host'].update(root_used=10_000 * MIB + int(f * 1536 * MIB))), ['bounded:host:scratch_bytes'])

    def test_database_shared_memory_is_judged_against_the_cap_postgres_enforces(self):
        def fill(top, service='database', cap=150):
            self.slow = slow()
            for line in self.slow:
                f = (line['t'] - START) / (SECONDS + record.WARMUP_SECONDS)
                line['containers'][service].update(shmem=int((30 + f * (top - 30)) * MIB))
                line['database'].update(shared_memory_bytes=cap and cap * MIB)
            derived, gates = self.run_it()
            return derived['unbounded_series'], gates['no_unexplained_growth']
        self.assertEqual(fill(150), ([], True), 'a buffer cache filling its fixed reservation (S22)')
        self.assertEqual(fill(400), (['memory:database:shmem'], False), 'past the reservation it is judged as any memory')
        self.assertEqual(fill(150, cap=None), (['memory:database:shmem'], False), 'a run that did not record the cap gets no exemption')
        self.assertEqual(fill(150, cap=300), (['memory:database:shmem'], False), 'nor one whose cap is not the one fixed before the run')
        self.assertEqual(fill(150, service='gateway'), (['memory:gateway:shmem'], False), 'no other service is exempt')

    def test_growth_within_bounds_and_a_missing_service(self):
        self.slow = slow()
        for line in self.slow:  # 20 MiB of memory growth and 10 more descriptors are within the bounds
            f = (line['t'] - START) / (SECONDS + record.WARMUP_SECONDS)
            line['containers']['gateway'].update(anon=int(100 * MIB + f * 20 * MIB), fds=50 + int(f * 10))
            line['host']['results_bytes'] = line['host']['root_used'] = 10_000 * MIB + int(f * 4096 * MIB)  # the run's own results
        self.assertEqual(self.failing(), [])
        self.slow = slow()
        self.slow[-10]['containers']['martin']['fds'] = 250  # one second-half sample spikes and falls back: not growth
        self.assertEqual(self.failing(), [])
        self.slow = slow()
        for line in self.slow:
            line['containers'].pop('nominatim')
        self.assertEqual(self.failing(), ['no_unexplained_growth'])

    def test_cleanup_release_and_containers(self):
        rep = report(self.rows)
        rep['cleanup_after']['cleanup']['remaining']['u'] = 1
        self.assertEqual(self.failing(rep=rep), ['cleanup_zero_release_and_containers_unchanged'])
        rep = report(self.rows)
        rep['after'] = dict(release='r2', containers=dict(app='c1'))
        self.assertEqual(self.failing(rep=rep), ['cleanup_zero_release_and_containers_unchanged'])

    def test_geography(self):
        self.assertEqual(self.failing(ctx=context(minimums=dict(postal_circles=3))), ['geography_minimums'])


if __name__ == '__main__':
    unittest.main()

"""P14-T006 recorder (execution/maps-priority/p14-t006-oracle/record.py) on a synthetic step stress scaled to 66 s.

The scaled plan is the controller's own scaling of the frozen steps: 30 s warm-up, 15 s baseline, 6 s at 1.5x, 6 s at 2x,
9 s holding 2.5x and 30 s back at 1x (26,070 offers), with every window, the 3 s recovery buckets and the late-recovery
span scaled alike. The fixture's report endpoints come from the controller's own oracle_load.merge, so the recorder must
re-derive the controller's numbers independently. Each gate of Phase3_StepStress/validation.md is shown failing on its own
defect while every other gate holds, and a run that is not recordable is refused before any gate is judged.
Planted defects: tests/performance/mutations/p14_t006_record.json.
"""
import copy
import hashlib
import importlib.util
import tempfile
import json
import sys
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
import oracle_load  # noqa: E402
import p14_oracle  # noqa: E402

spec = importlib.util.spec_from_file_location('p14_t006_record', ROOT/'execution/maps-priority/p14-t006-oracle/record.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)

MIB = 1 << 20
SECONDS = 66
SPEC = record.Spec(SECONDS, scaled=True)
CYCLE = record.SMOKE.cycle(record.MIX)
START = 1_800_000_000.0
TILES = {(12, i, i): f'city{i}' for i in range(20)}
POSTAL = [(e, c) for c in ('north', 'south') for e in ('postal_code', 'postal_neighbours', 'postal_point')]
ROUTES = [('route_short' if i % 2 else 'route_long', f'rcity{i}') for i in range(10)]
SEARCH = [(('search_text', 'search_reverse', 'search_places')[i % 3], i) for i in range(10)]
WRITES = ('area_update', 'area_create', 'note_create')
READS = ('area_get', 'area_list', 'note_get')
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
               search_reverse=60, search_places=200, area_get=50, area_list=50, note_get=50, area_update=60, area_create=70, note_create=50, relation=80)
SERVICES = ('proxy', 'gateway', 'edge', 'spatial', 'routing', 'assets', 'public', 'martin', 'database', 'valhalla', 'nominatim', 'release')
BUSY = dict(warmup=60, baseline=60, step_1_5x=75, step_2x=85, hold_2_5x=96, recovery=60)


def context(**changes):
    kinds = {}
    for g in range(SPEC.count):
        kinds[CYCLE[g % len(CYCLE)]] = kinds.get(CYCLE[g % len(CYCLE)], 0) + 1
    ctx = dict(cycle=CYCLE, expected_kinds=kinds, cases=dict(postal=POSTAL, route=ROUTES, search=SEARCH), tile_city=dict(TILES),
               minimums=dict(postal_circles=2), targets=TARGETS, workload_sha256='w', budgets_sha256='b', adopted_budgets_sha256='b',
               validation_sha256='v')
    ctx.update(changes)
    return ctx


def rows():
    assign = record.SMOKE.assignment(CYCLE)
    tiles, out = list(TILES), []
    for g in range(SPEC.count):
        kind, k = assign(g)
        user = record.USERS[k % len(record.USERS)]
        if kind == 'map':
            endpoint, extra = 'map', dict(tile_xyz=list(tiles[k % len(tiles)]))
        elif kind == 'write':
            endpoint, extra = WRITES[k % 3], dict(user=user)
        elif kind == 'relation':
            endpoint, extra = 'relation', dict(user=user)
        elif kind == 'area_read':
            endpoint, extra = READS[k % 3], dict(user=user)
        else:
            cases = context()['cases'][kind]
            endpoint, extra = cases[k % len(cases)][0], dict(case=k % len(cases))
        out.append(dict(offer=g, kind=kind, endpoint=endpoint, logical_actor=g % record.ACTORS, scheduled_ms=SPEC.at(g), step=SPEC.window(g), status=200,
                        status_class='2xx', correct=True, error_kind='none', bytes=1000,
                        offered_elapsed_ms=LATENCY[endpoint] * (1 + (g % 97) / 97), **extra))
    return out


def acl_rows(k):
    out = []
    for j, at in enumerate(record.acl_offsets(k, SPEC.end_ms)):
        probe = record.ACL_ORDER[j % 4]
        status, code = record.ACL_EXPECT[probe]
        peer = None if probe == 'acl_area_get_anonymous' else record.USERS[(k + 1 + j % 9) % 10]
        out.append(dict(probe=probe, user=record.USERS[k], peer=peer, scheduled_ms=at, status=status, refusal_code=code or 'SIGN_IN_REQUIRED', correct=True))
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
        lines += [dict(population='session', endpoint='activity', status=200, t=START + s) for s in range(0, SPEC.total + 1, 60)]
        lines += [dict(event='stopped')]
        out.append('\n'.join(json.dumps(x) for x in lines))
    return out


def fast(busy=None):
    """The per-second sampler: a `t` line and a cumulative /proc/stat cpu line each second; each second's busy share is
    its window's."""
    busy = dict(BUSY, **(busy or {}))
    counters, lines = [0] * 8, []
    for s in range(SPEC.total + 2):
        lines += [f't {START + s}', 'cpu  ' + ' '.join(map(str, counters))]
        pct = busy[record.WINDOWS[SPEC.window_of_ms(min(s * 1000, SPEC.end_ms - 1))]]
        counters[0] += 10 * pct
        counters[3] += 1000 - 10 * pct
    return '\n'.join(lines)


def slow():
    out = []
    for s in range(0, SPEC.total + 1):
        containers = {name: dict(anon=100 * MIB, shmem=MIB, memory_max=512 * MIB, fds=50, threads=20, pids=10, established_in=5,
                                 established_out=5, time_wait=3, restarts=0) for name in SERVICES}
        out.append(dict(t=START + s, errors=[], containers=containers, host=dict(root_used=10_000 * MIB, results_bytes=0, swap_used=0, mem_available=8_000 * MIB),
                        database=dict(db_bytes=500 * MIB, wal_bytes=64 * MIB, locks_waiting=0, connections_by_state=dict(active=3, idle=10),
                                      delivery_jobs=dict(complete=5), outbox=dict(pending=1, pending_after_failed_attempt=0, dead_lettered=0))))
    return out


def report(data, stage='bounded'):
    merged = oracle_load.merge([dict(status='passed', offered=len(data) // 10, completed=len(data) // 10, failed=0, unsent=0, elapsed_seconds=SPEC.total)] * 10,
                               data, 10, record.WARMUP_SECONDS * 1000)
    merged.update(start_epoch=START, setup=[dict(user=u, correct=True) for u in record.USERS for _ in range(4)])
    creates = sum(1 for r in data if r['endpoint'] in ('area_create', 'note_create') and r['correct'])
    return dict(procedure='P14-T006', stage=stage, seconds=SECONDS, errors=[], cleanup='removed', capacity_rated=False, production_ready=False,
                interrupted=[], validation_sha256='v', placement=dict(warmup_seconds=30, shards=10), load_users=list(record.USERS), steps=SPEC.plan,
                workload_sha256='w', mix=dict(record.MIX), cycle_sha256=hashlib.sha256(json.dumps(CYCLE).encode()).hexdigest(),
                stages={stage: merged}, before=dict(release='r1', containers=dict(app='c1')), after=dict(release='r1', containers=dict(app='c1')),
                cleanup_before=dict(error_kind=None, cleanup=dict(ok=True, remaining=dict(t=0), deleted=0)),
                cleanup_after=dict(error_kind=None, cleanup=dict(ok=True, remaining=dict(t=0, u=0), deleted=creates + 40)))


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_rows = rows()

    def setUp(self):
        self.rows = copy.deepcopy(self.base_rows)
        self.results, self.keepers, self.fast, self.slow = results(self.rows), keepers(), fast(), slow()

    def run_it(self, rep=None, ctx=None, spec=SPEC):
        return record.rederive(rep or report(self.rows), iter(self.rows), self.results, self.keepers, self.fast, self.slow, ctx or context(), spec)

    def failing(self, **kw):
        _, gates = self.run_it(**kw)
        return sorted(k for k, v in gates.items() if not v)

    def refused(self, text, **kw):
        with self.assertRaises(SystemExit) as caught:
            self.run_it(**kw)
        self.assertIn(text, str(caught.exception))

    def window(self, name, kind=None):
        w = record.WINDOWS.index(name)
        return [r for r in self.rows if r['step'] == w and (kind is None or r['kind'] == kind)]

    def bucket(self, b, kind=None):
        return [r for r in self.rows if SPEC.recovery_bucket(r['scheduled_ms']) == b and (kind is None or r['kind'] == kind)]

    def slow_at(self, from_s):
        return [line for line in self.slow if line['t'] - START >= from_s]


class Recordable(Fixture):
    def test_a_clean_stress_passes_every_gate_and_rederives_the_controllers_numbers(self):
        derived, gates = self.run_it()
        self.assertEqual(len(gates), 15)
        self.assertTrue(all(gates.values()), sorted(k for k, v in gates.items() if not v))
        stats = oracle_load.endpoint_stats(self.rows, record.WARMUP_SECONDS * 1000)
        for name, e in derived['endpoints'].items():
            self.assertEqual([e[k] for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms', 'measured', 'offered')],
                             [stats[name][k] for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms', 'measured', 'offered')])
        self.assertEqual(list(derived['offers_by_window'].values()), [6600, 3300, 1980, 2640, 4950, 6600])
        self.assertEqual(derived['saturation']['host_busy_mean_pct'], 96)
        self.assertEqual(derived['time_to_recover_s'], 0)
        self.assertEqual(derived['acl']['probes'], derived['acl']['expected'])
        self.assertIn('map', derived['relative_latency'])
        self.assertEqual(derived['geography']['observed'], dict(tile_cities=20, postal_circles=2, route_cities=10, search_places=10))

    def test_the_recorders_constants_are_the_controllers(self):
        procedure = p14_oracle.PROCEDURES['P14-T006']
        self.assertEqual(record.MIX, p14_oracle.mix(procedure))
        self.assertEqual(record.USERS, list(procedure['users']))
        self.assertEqual((record.SECONDS, record.STEPS), (procedure['full_seconds'], procedure['steps']))
        self.assertEqual((record.SHARDS, record.WARMUP_SECONDS), (procedure['placement']['shards'], procedure['placement']['warmup_seconds']))
        for seconds in (1320, 264, 66, 5):
            self.assertEqual(record.Spec(seconds, scaled=seconds != 1320).plan, p14_oracle.step_plan(procedure, seconds), seconds)
            count, at = p14_oracle.offer_schedule(procedure, seconds + 30)
            ours = record.Spec(seconds, scaled=seconds != 1320)
            self.assertEqual(ours.count, count)
            self.assertTrue(all(ours.at(g) == at(g) for g in range(0, count, 997)), seconds)
        for k in range(10):
            self.assertEqual(record.acl_offsets(k, 1350000), p14_oracle.acl_offsets_ms(procedure, k, 1350000))
        self.assertEqual(sum(len(record.acl_offsets(k, 1350000)) for k in range(10)), 1345)
        self.assertEqual(record.Spec(1320).count, 396000)
        self.assertEqual(record.Spec(1320).offers, [6600, 66000, 39600, 52800, 99000, 132000])

    def test_refuses_a_bounded_run_unless_scaled_and_steps_off_the_plan(self):
        full = record.Spec(record.SECONDS)
        for change in (dict(stage='bounded'), dict(stage='stress', seconds=264), dict(procedure='P14-T007', stage='stress', seconds=1320)):
            self.refused('a bounded run is never the step stress of record', rep=dict(report(self.rows), **change), spec=full)
        self.refused('are not the plan', rep=dict(report(self.rows), steps=[[30, 1], [15, 1], [6, 1.5], [6, 2], [9, 3], [30, 1]]))

    def test_refuses_a_changed_validation_file_and_unresumed_interruptions(self):
        full = record.Spec(record.SECONDS)
        rep = dict(report(self.rows, 'stress'), seconds=record.SECONDS, steps=full.plan)
        self.refused('validation.md changed after the run', rep=rep, ctx=context(validation_sha256='edited'), spec=full)
        self.refused('report interrupted=', rep=dict(report(self.rows), interrupted=[dict(stage='bounded', error_kind='ValueError')]))
        self.assertTrue(self.run_it(rep=dict(report(self.rows), interrupted=[dict(stage='bounded', error_kind='ControllerStopped', detail=None)]))[0])
        self.refused('report errors=', rep=dict(report(self.rows), errors=['x']))

    def test_refuses_rows_off_the_stepped_schedule_and_report_disagreement(self):
        rep = report(self.rows)
        hold = self.window('hold_2_5x')[5]
        hold['scheduled_ms'] = hold['offer'] * 1000 / 220  # the single-rate instant, not the stepped one
        self.refused('scheduled at', rep=rep)
        self.rows = copy.deepcopy(self.base_rows)
        self.window('step_2x')[0]['step'] = 2
        self.refused('step 2 where the schedule has 3', rep=rep)
        self.rows = copy.deepcopy(self.base_rows)
        self.window('baseline', 'area_read')[0]['user'] = 999
        self.refused('by user 999', rep=rep)
        self.rows = copy.deepcopy(self.base_rows)
        self.rows.pop()
        self.refused('1 offers have no row', rep=rep)
        self.rows = copy.deepcopy(self.base_rows)
        rep['stages']['bounded']['endpoints']['route_short']['p95_ms'] += 1
        self.refused('differ from the rows', rep=rep)

    def test_refuses_shards_that_did_not_share_one_start(self):
        self.results[3]['started_at_utc'] = '2027-01-15T08:00:00.200Z'
        self.refused('one start instant')

    def test_a_run_the_guard_stopped_is_failed_on_safety_alone(self):
        derived, gates = record.safety_stop(dict(guard=dict(tripped=['memory_available_below_floor'])), iter(self.rows[:9000]), SPEC)
        self.assertEqual(gates, dict(safety_limits_held=False))
        self.assertEqual(derived['guard']['tripped'], ['memory_available_below_floor'])
        self.assertEqual(sum(w['rows'] for w in derived['rows_by_window'].values()), 9000)


class EachGate(Fixture):
    def test_workload_or_mix(self):
        self.assertEqual(self.failing(rep=dict(report(self.rows), workload_sha256='other')), ['workload_adopted_and_steps_frozen'])
        self.assertEqual(self.failing(rep=dict(report(self.rows), mix=dict(record.MIX, map=199))), ['workload_adopted_and_steps_frozen'])
        self.assertEqual(self.failing(rep=dict(report(self.rows), cycle_sha256='0' * 64)), ['workload_adopted_and_steps_frozen'])

    def test_full_window(self):
        self.fast = '\n'.join(fast().split('\n')[:2 * 40] + fast().split('\n')[2 * 52:])  # a 12 s hole in the per-second sampler
        self.assertEqual(self.failing(), ['full_window_covered'])
        self.fast = fast()
        self.slow = [line for line in slow() if not 40 <= line['t'] - START <= 72]
        self.assertEqual(self.failing(), ['full_window_covered'])
        self.slow = slow()
        self.slow[50]['errors'] = ['database:database_query_failed']
        self.assertEqual(self.failing(), ['full_window_covered'])
        self.slow = slow()
        self.results[2]['elapsed_seconds'] = SPEC.total - 1
        self.assertEqual(self.failing(), ['full_window_covered'])

    def test_saturation_not_reached(self):
        self.fast = fast(dict(hold_2_5x=70))
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['saturation_reached'])
        self.assertEqual(derived['saturation'], dict(explicit_refusals=0, endpoints_over_target=[], goodput=1.0, host_busy_mean_pct=70))

    def test_each_sign_of_saturation_alone_is_enough(self):
        self.fast = fast(dict(hold_2_5x=70))
        self.window('hold_2_5x', 'route')[0].update(status=429, status_class='429', correct=False, refusal_code='ROUTING_BUSY')
        self.assertEqual(self.failing(), [], 'an explicit refusal at the hold is saturation, not a failure')
        self.rows = copy.deepcopy(self.base_rows)
        maps = self.window('hold_2_5x', 'map')
        for row in maps[:len(maps) // 10]:
            row['offered_elapsed_ms'] = 400
        self.assertEqual(self.failing(), [], 'the hold\'s tile p95 over its target')

    def test_dropped_offer(self):
        self.window('hold_2_5x', 'map')[3].update(unsent=True, status=None, status_class='unsent', correct=False, error_kind='unsent_capacity')
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['no_offer_dropped'])
        self.assertEqual(derived['unsent_by_reason'], dict(unsent_capacity=1))

    def test_backpressure_not_explicit(self):
        self.window('hold_2_5x', 'route')[0].update(status=429, status_class='429', correct=False, refusal_code=None)
        self.assertEqual(self.failing(), ['backpressure_explicit'], 'a 429 without a code')
        self.rows = copy.deepcopy(self.base_rows)
        for row in [r for r in self.window('hold_2_5x') if r['kind'] != 'map'][:3]:  # 3 of 450 dynamic offers: 0.0067
            row.update(status=None, status_class='timeout', error_kind='timeout', correct=False)
        self.assertEqual(self.failing(), ['backpressure_explicit'])
        self.rows = copy.deepcopy(self.base_rows)
        for row in [r for r in self.window('step_2x') if r['kind'] != 'map'][:2]:  # a 502 with a code is still not backpressure
            row.update(status=502, status_class='5xx', correct=False, refusal_code='UPSTREAM_UNAVAILABLE')
        self.assertEqual(self.failing(), ['backpressure_explicit'])
        self.rows = copy.deepcopy(self.base_rows)
        for row in [r for r in self.window('step_2x') if r['kind'] != 'map'][:2]:
            row.update(status=503, status_class='5xx', correct=False, refusal_code='ROUTING_UNAVAILABLE')
        self.assertEqual(self.failing(), [], 'a named 503 is explicit')

    def test_baseline_outside_adopted_targets(self):
        maps = self.window('baseline', 'map')
        for row in maps[:len(maps) // 10]:
            row['offered_elapsed_ms'] = 400
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['baseline_within_adopted_targets'])
        # T16: the check summary names the endpoint and its target, so a failing baseline is never read as empty
        shown = record.summary_of('run', derived, gates)['baseline_latency']
        self.assertEqual((shown['map']['target'], shown['map']['met']), ('dynamic_public_mvt', False))
        self.assertTrue(all(v['met'] for e, v in shown.items() if e != 'map'), shown)
        self.rows = copy.deepcopy(self.base_rows)
        self.window('baseline', 'route')[0].update(status=429, status_class='429', correct=False, refusal_code='ROUTING_BUSY')
        self.assertEqual(self.failing(), ['baseline_within_adopted_targets'])

    def test_limits_not_bounded(self):
        for line in self.slow_at(60):
            line['containers']['routing']['restarts'] = 1
        self.assertEqual(self.failing(), ['limits_bounded_under_stress'])
        self.slow = slow()
        self.slow[60]['containers']['gateway']['anon'] = 470 * MIB
        self.assertEqual(self.failing(), ['limits_bounded_under_stress'])
        self.slow = slow()
        for line in self.slow_at(80):
            line['containers'].pop('nominatim')
        self.assertIn('limits_bounded_under_stress', self.failing())
        self.slow = slow()
        for line in self.slow_at(62):
            line['database']['outbox']['dead_lettered'] = 1
        self.assertEqual(self.failing(), ['limits_bounded_under_stress'])

    def test_latency_not_recovered_after_the_budget(self):
        maps = self.bucket(5, 'map')
        for row in maps[:len(maps) // 10]:
            row['offered_elapsed_ms'] = 400
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['latency_recovered_within_budget'])
        self.assertEqual([b['bucket'] for b in derived['recovery_buckets'] if not b['passed']], [5])
        self.assertEqual(derived['time_to_recover_s'], 18)
        shown = record.summary_of('run', derived, gates)  # T16: the summary carries every value this gate judged
        self.assertEqual([b['bucket'] for b in shown['recovery_buckets'] if not b['passed']], [5])
        self.assertEqual(shown['recovered_latency']['map']['met'], False)
        self.rows = copy.deepcopy(self.base_rows)
        self.bucket(7, 'route')[0].update(status=429, status_class='429', correct=False, refusal_code='ROUTING_BUSY')
        self.assertEqual(self.failing(), ['latency_recovered_within_budget'])
        self.assertEqual([b['bucket'] for b in self.run_it()[0]['recovery_buckets'] if not b['answered']], [7])

    def test_one_slow_minute_is_reported_and_the_whole_window_judged(self):
        maps = self.bucket(5, 'map')
        for row in maps[:len(maps) // 16]:
            row['offered_elapsed_ms'] = 150  # over the 100 ms p95 target for this bucket, not for the window
        derived, gates = self.run_it()
        self.assertTrue(all(gates.values()), sorted(k for k, v in gates.items() if not v))
        slow = derived['recovery_buckets'][5]
        self.assertEqual((slow['passed'], slow['answered'], slow['failed_endpoints']), (False, True, ['map']))
        self.assertEqual(derived['time_to_recover_s'], 18)

    def test_a_window_slow_in_every_minute_has_not_recovered(self):
        first, end = SPEC.starts[record.BASELINE], SPEC.starts[record.BASELINE + 1]
        base = [r for r in self.rows if first <= r['scheduled_ms'] < end and r['kind'] == 'map']
        for row in base[:len(base) // 16]:
            row['offered_elapsed_ms'] = 95  # a baseline just inside the target, so only the target itself can refuse 101 ms
        for b in range(SPEC.budget_buckets, SPEC.recovery_buckets):
            maps = self.bucket(b, 'map')
            for row in maps[:len(maps) // 16]:
                row['offered_elapsed_ms'] = 101
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['latency_recovered_within_budget'])
        self.assertFalse(derived['recovered_latency']['map']['met'])
        self.assertTrue(derived['relative_latency']['map']['met'])

    def test_slow_recovery_inside_the_budget_passes(self):
        self.bucket(1, 'route')[0].update(status=429, status_class='429', correct=False, refusal_code='ROUTING_BUSY')
        maps = self.bucket(1, 'map')
        for row in maps[:len(maps) // 10]:
            row['offered_elapsed_ms'] = 400
        derived, gates = self.run_it()
        self.assertTrue(all(gates.values()), sorted(k for k, v in gates.items() if not v))
        self.assertEqual(derived['time_to_recover_s'], 6)

    def test_recovered_but_slower_than_the_baseline(self):
        for row in self.rows:
            if SPEC.recovery_bucket(row['scheduled_ms']) is not None and row['endpoint'] == 'map':
                row['offered_elapsed_ms'] *= 1.6  # still inside the 100 ms target, 60% above the baseline
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['latency_recovered_within_budget'])
        self.assertFalse(derived['relative_latency']['map']['met'])

    def test_resources_not_recovered(self):
        for line in self.slow_at(80):
            line['containers']['public']['fds'] = 150
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['resources_recovered'])
        self.assertEqual(derived['resources']['bounded:public:fds']['verdict'], 'not_recovered')
        self.slow = slow()
        for line in self.slow_at(45):
            if line['t'] - START < 75:
                line['database']['connections_by_state'] = dict(active=60, idle=10)  # a pool that filled under stress and drained
        self.assertEqual(self.failing(), [])
        self.slow = slow()
        self.fast = fast(dict(recovery=75))
        self.assertEqual(self.failing(), ['resources_recovered'])

    def test_incorrect_2xx(self):
        self.window('step_2x', 'map')[0]['correct'] = False
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['no_incorrect_2xx'])
        self.assertEqual(record.summary_of('run', derived, gates)['incorrect_2xx'], dict(map=1), 'the summary names the endpoint (T16)')

    def test_a_2xx_whose_body_timed_out_is_a_timeout_not_a_wrong_answer(self):
        # T15 (calibration 20261218T002145Z): about 400 rows had status 200 and error_kind timeout, the body not read in 5 s.
        clean, _ = self.run_it()
        self.window('step_2x', 'map')[0].update(correct=False, error_kind='timeout')
        derived, gates = self.run_it()
        self.assertTrue(all(gates.values()), sorted(k for k, v in gates.items() if not v))
        self.assertEqual((derived['counts']['2xx'], derived['counts']['timeout']), (clean['counts']['2xx'] - 1, clean['counts']['timeout'] + 1))
        self.assertEqual(derived['endpoints']['map']['classes'], clean['endpoints']['map']['classes'], 'the wire class the controller counted is kept')
        self.assertEqual(derived['windows']['step_2x']['tiles']['unexplained'], 1)
        self.rows = copy.deepcopy(self.base_rows)
        for row in [r for r in self.window('hold_2_5x') if r['kind'] != 'map'][:3]:  # 3 of 450 dynamic offers: 0.0067
            row.update(correct=False, error_kind='timeout')
        self.assertEqual(self.failing(), ['backpressure_explicit'], 'an unanswered 2xx counts against the error fraction')
        self.rows = copy.deepcopy(self.base_rows)
        self.window('step_2x', 'map')[0].update(correct=False, error_kind='response_contract')
        self.assertEqual(self.failing(), ['no_incorrect_2xx'], 'a whole body that fails its check is still a wrong answer')

    def test_private_response_mixed(self):
        self.results[4]['acl']['rows'][3].update(status=200, refusal_code=None)
        self.assertEqual(self.failing(), ['no_private_response_mixed'])
        self.results = results(self.rows)
        self.results[4]['acl']['rows'][0].update(status=403, refusal_code='FORBIDDEN')
        self.assertEqual(self.failing(), ['no_private_response_mixed'], 'a wrong status is neither assessed nor backpressure')
        self.results = results(self.rows)
        self.results[4]['acl']['rows'].pop()
        self.assertEqual(self.failing(), ['no_private_response_mixed'])

    def test_probes_refused_at_saturation_count_only_up_to_half_a_window(self):
        hold = record.WINDOWS.index('hold_2_5x')
        probes = [p for r in self.results for p in r['acl']['rows'] if SPEC.window_of_ms(p['scheduled_ms']) == hold]
        for p in probes[:len(probes) // 2]:
            p.update(status=429, refusal_code='AREA_BUSY', correct=False)
        self.assertEqual(self.failing(), [], 'half refused explicitly: still assessed')
        probes[len(probes) // 2].update(status=None, refusal_code=None, correct=False)
        self.assertEqual(self.failing(), ['no_private_response_mixed'])

    def test_acknowledged_write_lost(self):
        self.results[1]['readback']['rows'][2].update(status=404, correct=False)
        self.assertEqual(self.failing(), ['no_acknowledged_write_lost'])
        self.results = results(self.rows)
        self.results[1]['readback']['rows'][0]['revision'] = 2  # area A changed: a foreign PUT committed
        self.assertEqual(self.failing(), ['no_acknowledged_write_lost'])

    def test_sessions_budget_gaps_and_write_quota(self):
        burst = [json.dumps(dict(population='keeper', **{'pass': i}, t=START + i, users=[dict(reused=False)])) for i in range(15)]
        self.keepers[0] += '\n' + '\n'.join(burst)
        self.assertEqual(self.failing(), ['sessions_within_budget_and_quota'])
        self.keepers = keepers()
        self.keepers[3] = '\n'.join(line for line in self.keepers[3].splitlines() if '"activity"' not in line)
        self.assertEqual(self.failing(), ['sessions_within_budget_and_quota'])
        self.keepers = keepers()
        r = dict(writes={u: [] for u in record.USERS})
        r['writes'][481] = [1000.0 * k for k in range(39)]
        puts = [dict(probe='acl_area_put_foreign', user=481, scheduled_ms=39500.0), dict(probe='acl_area_put_foreign', user=481, scheduled_ms=59999.0)]
        self.assertEqual(record.judge_sessions(self.keepers, puts, r, START + SPEC.total)[2][481], 41, 'writes and foreign puts in one sliding minute')
        self.assertEqual(record.judge_sessions(self.keepers, puts[:1], r, START + SPEC.total)[2][481], 40)
        _, _, peak = record.judge_sessions(self.keepers, [], record.rows_pass(iter(self.rows), context(), SPEC), START + SPEC.total)
        with mock.patch.object(record, 'WRITE_LIMIT_PER_MINUTE', max(peak.values()) - 1):
            self.assertEqual(self.failing(), ['sessions_within_budget_and_quota'], 'the gate applies the sliding-minute quota')

    def test_cleanup_release_and_containers(self):
        rep = report(self.rows)
        rep['cleanup_after']['cleanup']['remaining']['u'] = 1
        self.assertEqual(self.failing(rep=rep), ['cleanup_zero_release_and_containers_unchanged'])
        rep = report(self.rows)
        rep['after'] = dict(release='r2', containers=dict(app='c1'))
        self.assertEqual(self.failing(rep=rep), ['cleanup_zero_release_and_containers_unchanged'])
        rep = report(self.rows)
        rep['cleanup_after']['cleanup']['deleted'] -= 1  # one acknowledged create or setup item not deleted
        self.assertEqual(self.failing(rep=rep), ['cleanup_zero_release_and_containers_unchanged'])

    def test_geography(self):
        self.assertEqual(self.failing(ctx=context(minimums=dict(postal_circles=3))), ['geography_minimums'])


class Reruns(unittest.TestCase):
    """A failed verdict may be superseded by a newer run's; a passed verdict is final; nothing recorded is lost."""
    RECEIPT = 'evidence/P14/P14-T006/manifest.json'

    def test_first_recording_has_no_prior_attempt(self):
        self.assertIsNone(record.prior_attempt({'status': 'planned', 'decision': None}, None, '20261218T074538Z'))

    def test_a_failed_verdict_is_superseded_only_by_a_newer_run(self):
        row = {'status': 'failed_on_staging', 'decision': 'first verdict'}
        attempt = record.prior_attempt(row, {'run_id': '20261218T010130Z'}, '20261218T074538Z')
        self.assertEqual(attempt, {'run_id': '20261218T010130Z', 'verdict': 'failed', 'decision': 'first verdict',
                                   'receipt': 'evidence/P14/P14-T006/superseded/20261218T010130Z/manifest.json'})
        for run in ('20261218T010130Z', '20261217T235959Z'):
            with self.assertRaisesRegex(AssertionError, 'newer'):
                record.prior_attempt(row, {'run_id': '20261218T010130Z'}, run)
        with self.assertRaisesRegex(AssertionError, 'names no run'):
            record.prior_attempt(row, {}, '20261218T074538Z')
        with self.assertRaisesRegex(AssertionError, 'not a run id'):
            record.prior_attempt(row, {'run_id': '20261218T010130Z'}, '../x')

    def test_a_rerun_needs_a_changed_serving_input(self):
        old = {p: '0' * 64 for p in record.SERVING_INPUTS if p != 'deploy/Caddyfile.cloudflare'}
        old['scripts/performance/p14_oracle.py'] = '1' * 64
        new = dict(old, **{'deploy/Caddyfile.cloudflare': '2' * 64, 'scripts/performance/p14_oracle.py': '3' * 64})
        # Only tooling changed (and a file the old receipt never hashed): the same code and images served.
        with self.assertRaisesRegex(AssertionError, 'identical serving inputs'):
            record.serving_changes(old, new)
        new['deploy/pins/caddy.env'] = '4' * 64
        new['deploy/pins/gateway.env'] = '5' * 64
        self.assertEqual(record.serving_changes(old, new), ['deploy/pins/caddy.env', 'deploy/pins/gateway.env'])
        with self.assertRaisesRegex(AssertionError, 'hashes no serving input'):
            record.serving_changes({'scripts/performance/p14_oracle.py': '1' * 64}, new)
        self.assertTrue(set(record.SERVING_INPUTS) <= set(record.INPUTS), 'every serving input is hashed into the receipt')

    def test_a_passed_verdict_is_final(self):
        with self.assertRaisesRegex(AssertionError, 'already passed'):
            record.prior_attempt({'status': 'passed', 'decision': 'x'}, {'run_id': '20261218T010130Z'}, '20261218T074538Z')

    def test_the_superseded_receipt_and_report_are_archived_unchanged(self):
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ev = root/record.EVIDENCE
            ev.mkdir(parents=True)
            report = json.dumps({'run_id': '20261218T010130Z', 'verdict': 'failed'}).encode()
            (ev/'step-stress-recovery.json').write_bytes(report)
            manifest = json.dumps({'artifacts': [{'path': str(record.EVIDENCE/'step-stress-recovery.json'),
                                                  'sha256': hashlib.sha256(report).hexdigest()}]}).encode()
            (ev/'manifest.json').write_bytes(manifest)
            attempt = {'run_id': '20261218T010130Z', 'verdict': 'failed', 'decision': 'd', 'receipt': 'r'}
            got = record.archive_superseded(root, attempt)
            folder = ev/'superseded'/'20261218T010130Z'
            self.assertEqual((folder/'step-stress-recovery.json').read_bytes(), report)
            self.assertEqual((folder/'manifest.json').read_bytes(), manifest)
            self.assertEqual(got['report_sha256'], hashlib.sha256(report).hexdigest())
            self.assertEqual(got['manifest_sha256'], hashlib.sha256(manifest).hexdigest())
            with self.assertRaisesRegex(AssertionError, 'already exists'):
                record.archive_superseded(root, attempt)
        with tempfile.TemporaryDirectory() as raw:
            root = Path(raw)
            ev = root/record.EVIDENCE
            ev.mkdir(parents=True)
            (ev/'step-stress-recovery.json').write_text(json.dumps({'run_id': '20261218T010130Z'}))
            (ev/'manifest.json').write_text(json.dumps({'artifacts': [{'path': str(record.EVIDENCE/'step-stress-recovery.json'), 'sha256': '0' * 64}]}))
            with self.assertRaisesRegex(AssertionError, 'differs'):
                record.archive_superseded(root, {'run_id': '20261218T010130Z'})

    def test_checklist_and_status_name_the_new_verdict_and_the_superseded_run(self):
        first = ('x\n- [ ] `P14-T006` — Step stress; execute all variants. **Failed on staging** (a, b) — '
                 '[receipt](../../../evidence/P14/P14-T006/manifest.json).\ny\n')
        again = record.mark_checklist(first, False, ['c'], self.RECEIPT)
        self.assertEqual(again, 'x\n- [ ] `P14-T006` — Step stress; execute all variants. **Failed on staging** (c) — '
                                '[receipt](../../../evidence/P14/P14-T006/manifest.json).\ny\n')
        self.assertIn('- [x] `P14-T006` — Step stress; execute all variants. **Passed on staging** — [receipt]',
                      record.mark_checklist(first, True, [], self.RECEIPT))
        planned = 'x\n- [ ] `P14-T006` — Step stress; execute all variants.\n'
        self.assertIn('variants. **Failed on staging** (c) — [receipt]', record.mark_checklist(planned, False, ['c'], self.RECEIPT))
        status = ('**Status:** failed on staging, run 20261218T010130Z ([receipt](../../../evidence/P14/P14-T006/manifest.json)). '
                  '**Category:** recovery.')
        attempt = {'run_id': '20261218T010130Z', 'verdict': 'failed', 'receipt': 'evidence/P14/P14-T006/superseded/20261218T010130Z/manifest.json'}
        new = record.mark_status(status, False, '20261218T074538Z', self.RECEIPT, attempt)
        self.assertEqual(new, '**Status:** failed on staging, run 20261218T074538Z ([receipt](../../../evidence/P14/P14-T006/manifest.json)). '
                              'Superseded: failed run 20261218T010130Z ([receipt](../../../evidence/P14/P14-T006/superseded/'
                              '20261218T010130Z/manifest.json)). **Category:** recovery.')
        # A later rerun replaces the superseded note instead of stacking it; a planned status takes the first verdict.
        newer = dict(attempt, run_id='20261218T074538Z', receipt='evidence/P14/P14-T006/superseded/20261218T074538Z/manifest.json')
        third = record.mark_status(new, True, '20261219T000000Z', self.RECEIPT, newer)
        self.assertEqual(third.count('Superseded:'), 1)
        self.assertTrue(third.endswith(' **Category:** recovery.'))
        self.assertTrue(record.mark_status('**Status:** planned / not run. **Category:** recovery.', False, '20261218T010130Z',
                                           self.RECEIPT, None).startswith('**Status:** failed on staging, run 20261218T010130Z'))
        with self.assertRaisesRegex(AssertionError, 'unexpected validation status'):
            record.mark_status('**Status:** something else.', False, '20261218T074538Z', self.RECEIPT, None)


if __name__ == '__main__':
    unittest.main()

"""P14-T004 Phase 4 recorder (execution/maps-priority/p14-t004-oracle/record.py) on a synthetic 30,000-offer smoke.

The fixture's report endpoints come from the controller's own oracle_load.merge, so the tests check that the recorder
re-derives the controller's numbers independently. They also check two kinds of outcome:
- a failed gate is returned as failed (and recorded), never raised;
- a run that is not recordable (wrong stage, changed validation.md, rows off the schedule) is refused.
Planted defects: tests/performance/mutations/p14_t004_record.json.
"""
import copy
import hashlib
import importlib.util
import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
import oracle_load  # noqa: E402
import p14_oracle  # noqa: E402

spec = importlib.util.spec_from_file_location('p14_t004_record', ROOT/'execution/maps-priority/p14-t004-oracle/record.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)

CYCLE = record.cycle(record.MIX)
TOTAL = 30000
RATE = 500
# Twenty cities, and like the real list one tile declared twice: (12, 3, 3) is also the twenty-first, city20's.
TILE_LIST = [(12, i, i) for i in range(20)] + [(12, 3, 3)]
CITY_OF_INDEX = [f'city{i}' for i in range(21)]
POSTAL = [(e, c) for c in ('north', 'south', 'east') for e in ('postal_code', 'postal_neighbours', 'postal_point')]
ROUTES = [('route_short' if i % 2 else 'route_long', f'rcity{i}') for i in range(10)]
WRITES = ('area_update', 'area_create', 'note_create')
LATENCY = dict(map=20, postal_code=10, postal_neighbours=30, postal_point=40, route_short=150, route_long=400, area_update=60, area_create=70,
               note_create=50)
START = datetime(2026, 12, 16, 3, 0, tzinfo=timezone.utc)


def context(**changes):
    ctx = dict(mix=dict(record.MIX), cycle=CYCLE, cases=dict(postal=POSTAL, route=ROUTES), tiles=len(TILE_LIST),
               tile_indices=record.tile_indices(TILE_LIST), tile_city_of_index=list(CITY_OF_INDEX), postal_circles=3, workload_sha256='w', budgets_sha256='b', adopted_budgets_sha256='b',
               validation_sha256='v', source_smoke_5xx_max=0, dynamic_fraction_max=0.005)
    ctx.update(changes)
    return ctx


def rows():
    assign = record.assignment(CYCLE)
    tiles = TILE_LIST
    out = []
    for g in range(TOTAL):
        kind, k = assign(g)
        if kind == 'map':
            endpoint, extra = 'map', dict(tile_xyz=list(tiles[k % len(tiles)]), case=k % len(tiles))
        elif kind == 'write':
            endpoint, extra = WRITES[(k // 10) % 3], dict(user=record.USERS[k % 10])
        else:
            cases = context()['cases'][kind]
            endpoint, extra = cases[k % len(cases)][0], dict(case=k % len(cases))
        out.append(dict(offer=g, kind=kind, endpoint=endpoint, logical_actor=g % record.ACTORS, scheduled_ms=g * 1000 / RATE, status=200,
                        status_class='2xx', correct=True, error_kind='none', bytes=1000,
                        offered_elapsed_ms=LATENCY[endpoint] * (1 + (g % 97) / 97), **extra))
    return out


def acl_rows(k):
    out = []
    for j, at in enumerate(record.acl_offsets(k, 60000)):
        probe = record.ACL_ORDER[j % 4]
        status, code = record.ACL_EXPECT[probe]
        peer = None if probe == 'acl_area_get_anonymous' else record.USERS[(k + 1 + j % 9) % 10]
        out.append(dict(probe=probe, user=record.USERS[k], peer=peer, scheduled_ms=at, status=status, refusal_code=code, correct=True,
                        error_kind='none'))
    return out


def results(data):
    creates = {u: sum(1 for r in data if r['kind'] == 'write' and r['user'] == u and r['endpoint'] == 'area_create') for u in record.USERS}
    notes = {u: sum(1 for r in data if r['kind'] == 'write' and r['user'] == u and r['endpoint'] == 'note_create' and r['correct'])
             for u in record.USERS}
    out = []
    for k, user in enumerate(record.USERS):
        back = [dict(target='area', slot=slot, status=200, correct=True, expected_revision=1, revision=1, uncertain=False)
                for slot in ('a', 'b', 'pool')]
        back += [dict(target='area', slot='pool', status=200, correct=True, expected_revision=1, revision=1, uncertain=False)] * creates[user]
        back += [dict(target='note', slot='note', status=200, correct=True, expected_revision=1, revision=1, uncertain=False)] * (1 + notes[user])
        out.append(dict(started_at_utc=(START + timedelta(milliseconds=k)).isoformat().replace('+00:00', 'Z'), elapsed_seconds=60.0,
                        unsent_by_reason={}, acl=dict(rows=acl_rows(k)),
                        readback=dict(rows=copy.deepcopy(back), lost=0, uncertain=0, unacknowledged_creates=0, complete=True, error_kind=None)))
    return out


def report(data):
    stage = oracle_load.merge([dict(status='passed', offered=len(data), completed=len(data), failed=0, unsent=0, elapsed_seconds=60)], data, 1, 0)
    stage['setup'] = [dict(user=u, endpoint=e, status=201, correct=True) for u in record.USERS for e in ('area_create',) * 3 + ('note_create',)]
    keepers = {str(k): dict(passes=3, failed_passes=0, secret_refusals=0, users=[u], stopped=True, sign_ins=1) for k, u in enumerate(record.USERS)}
    creates = sum(1 for r in data if r['endpoint'] in ('area_create', 'note_create') and r['correct'])
    return dict(procedure='P14-T004', stage='smoke', seconds=60, errors=[], cleanup='removed', capacity_rated=False, production_ready=False,
                interrupted=[], validation_sha256='v', placement=dict(warmup_seconds=0, shards=10, max_in_flight=48), load_users=list(record.USERS),
                workload_sha256='w', mix=dict(record.MIX), cycle_sha256=hashlib.sha256(json.dumps(CYCLE).encode()).hexdigest(),
                stages=dict(smoke=stage), keepers=keepers,
                before=dict(release='r1', containers=dict(app='c1')), after=dict(release='r1', containers=dict(app='c1')),
                cleanup_before=dict(error_kind=None, cleanup=dict(ok=True, remaining=dict(t=0), deleted=0)),
                cleanup_after=dict(error_kind=None, cleanup=dict(ok=True, remaining=dict(t=0, u=0), deleted=creates + 40)))


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_rows = rows()

    def setUp(self):
        self.rows = copy.deepcopy(self.base_rows)
        self.results = results(self.rows)
        self.report = report(self.rows)

    def run_it(self, data=None, rep=None, res=None, ctx=None):
        data = self.rows if data is None else data
        return record.rederive(rep or report(data), data, res or self.results, ctx or context())

    def failing(self, **kw):
        _, gates = self.run_it(**kw)
        return sorted(k for k, v in gates.items() if not v)

    def refused(self, text, **kw):
        with self.assertRaises(SystemExit) as caught:
            self.run_it(**kw)
        self.assertIn(text, str(caught.exception))


class Recordable(Fixture):
    def test_clean_smoke_passes_every_gate_and_rederives_the_controllers_numbers(self):
        derived, gates = self.run_it(rep=self.report)
        self.assertEqual(len(gates), 13)  # validation items 2, 3, 5, 7-16; item 1 refuses rather than fails
        self.assertTrue(all(gates.values()), gates)
        stats = oracle_load.endpoint_stats(self.rows, 0)
        for name, e in derived['endpoints'].items():
            self.assertEqual([e[k] for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms', 'measured', 'offered')],
                             [stats[name][k] for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms', 'measured', 'offered')])
        self.assertEqual(derived['rates']['attempted_per_s'], 500.0)
        self.assertEqual({k: v['attempted_per_s'] for k, v in derived['rates']['per_kind'].items()}, {k: float(v) for k, v in record.MIX.items()})
        self.assertEqual(derived['zero_5xx']['verdict'], 'met')
        self.assertEqual((derived['acl']['probes'], derived['acl']['breaches']), (100, 0))
        self.assertEqual(derived['geography']['observed'], dict(tile_cities=21, postal_circles=3, route_cities=10))
        self.assertEqual(max(derived['writes_per_user_per_minute'].values()), 32.0)  # 30 measured + 2 foreign PUT probes

    def test_the_recorders_schedule_and_acl_clock_are_the_generators(self):
        self.assertEqual(CYCLE, oracle_load.cycle(record.MIX))
        procedure = p14_oracle.PROCEDURES['P14-T004']
        for k in range(10):
            self.assertEqual(record.acl_offsets(k, 60000), p14_oracle.acl_offsets_ms(procedure, k, 60000))
        self.assertEqual(sum(len(record.acl_offsets(k, 60000)) for k in range(10)), 100)

    def test_refuses_a_run_that_is_not_the_smoke_stage(self):
        for change in (dict(stage='bounded', seconds=20), dict(seconds=20), dict(procedure='P14-T005')):
            self.refused('refused: not the P14-T004 smoke', rep=dict(self.report, **change))

    def test_refuses_a_changed_validation_file(self):
        self.refused('validation.md changed after the run', rep=self.report, ctx=context(validation_sha256='edited'))

    def test_refuses_controller_errors_and_other_interruptions(self):
        self.refused('report errors=', rep=dict(self.report, errors=['x']))
        self.refused('report interrupted=', rep=dict(self.report, interrupted=[dict(detail=None, error_kind='RemoteError', stage='setup')]))
        for resumed in record.RESUMED:
            self.run_it(rep=dict(self.report, interrupted=copy.deepcopy(resumed)))

    def test_refuses_rows_off_the_schedule(self):
        self.rows[next(r['offer'] for r in self.rows if r['kind'] == 'route')]['kind'] = 'map'
        self.refused('where the schedule has', rep=self.report)
        data = copy.deepcopy(self.base_rows)
        g = next(r['offer'] for r in data if r['kind'] == 'postal')
        data[g]['case'] += 1
        self.refused('case', data=data)
        data = copy.deepcopy(self.base_rows)
        g = next(r['offer'] for r in data if r['kind'] == 'write')
        data[g]['user'] = 999
        self.refused('write by user 999', data=data)

    def test_refuses_tile_cases_that_are_not_an_ordered_subset_of_the_declared_tiles(self):
        maps = [r for r in self.rows if r['kind'] == 'map']
        maps[0]['tile_xyz'] = list(TILE_LIST[5])  # case 0 answered as tile 5 while later rows of case 0 are tile 0
        self.refused('case 0 is tile', rep=self.report)
        self.rows = copy.deepcopy(self.base_rows)
        swapped = TILE_LIST[:]
        swapped[0], swapped[1] = swapped[1], swapped[0]  # the declared order differs from the cases' order
        self.refused('not an ordered subset', ctx=context(tile_indices=record.tile_indices(swapped)))

    def test_a_tile_declared_twice_counts_for_the_city_of_its_place_in_order(self):
        derived, _ = self.run_it(rep=self.report)
        self.assertEqual(derived['geography']['observed']['tile_cities'], 21)  # case 20 is city20's copy of (12, 3, 3)
        self.assertEqual(record.ordered_cities({0: (1,), 1: (1,)}, {(1,): [4, 9]}, list('abcdefghij')), {0: 'e', 1: 'j'})

    def test_refuses_a_missing_offer_and_report_disagreement(self):
        self.refused('1 offers have no row', data=self.rows[:-1], rep=self.report)
        self.report['stages']['smoke']['endpoints']['route_short']['p95_ms'] += 1
        self.refused('route_short: the report', rep=self.report)

    def test_refuses_shards_that_did_not_share_one_start(self):
        self.results[9]['started_at_utc'] = (START + timedelta(seconds=1)).isoformat()
        self.refused('one start instant', rep=self.report)


class Gates(Fixture):
    def test_a_5xx_fails_zero_5xx_and_is_recorded(self):
        next(r for r in self.rows if r['kind'] == 'map').update(status=503, status_class='5xx', correct=False)  # a tile: tiles count for the source condition
        derived, gates = self.run_it()
        self.assertFalse(gates['source_zero_5xx'])
        self.assertTrue(gates['dynamic_5xx_timeout_fraction'])
        self.assertEqual((derived['zero_5xx']['verdict'], derived['zero_5xx']['fivexx']), ('not_met', 1))

    def test_zero_5xx_not_met_while_an_offer_lacks_a_status(self):
        self.rows[5].update(status=None, status_class='timeout', error_kind='timeout', correct=False)
        derived, gates = self.run_it()
        self.assertEqual(derived['counts']['5xx'], 0)
        self.assertEqual(derived['zero_5xx']['verdict'], 'not_met')
        self.assertEqual(derived['zero_5xx']['unanswered']['timeout'], 1)

    def test_a_dropped_tile_fails_dropped_and_zero_5xx_without_refusal(self):
        row = next(r for r in self.rows if r['kind'] == 'map')
        for key in ('status', 'tile_xyz', 'bytes', 'offered_elapsed_ms'):
            row.pop(key)
        row.update(unsent=True, status_class='unsent', error_kind='unsent_generator_late', correct=False)
        self.results[0]['unsent_by_reason'] = dict(unsent_generator_late=1)
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['no_dropped_iterations', 'source_zero_5xx'])
        self.assertEqual(derived['dropped_iterations'], dict(unsent_generator_late=1))

    def test_dropped_iterations_reported_by_a_shard_fail_even_without_rows(self):
        self.results[3]['unsent_by_reason'] = dict(unoffered_after_cancellation=2)
        self.assertEqual(self.failing(), ['no_dropped_iterations'])

    def test_dynamic_fraction_is_exclusive_at_half_a_percent(self):
        dynamic = [r for r in self.rows if r['kind'] in ('postal', 'route')]
        for r in dynamic[:22]:
            r.update(status=503, status_class='5xx', correct=False)
        self.assertNotIn('dynamic_5xx_timeout_fraction', self.failing())  # 22/4500 = 0.00489
        dynamic[22].update(status=503, status_class='5xx', correct=False)
        self.assertIn('dynamic_5xx_timeout_fraction', self.failing())  # 23/4500 = 0.00511

    def test_named_429_is_reported_and_unnamed_429_fails(self):
        r = next(r for r in self.rows if r['endpoint'] == 'route_short')
        r.update(status=429, status_class='429', correct=False, refusal_code='ROUTING_BUSY')
        derived, gates = self.run_it()
        self.assertTrue(all(gates.values()), gates)
        self.assertEqual(derived['refusals_429'], dict(route_short=dict(ROUTING_BUSY=1)))
        r.pop('refusal_code')
        self.assertEqual(self.failing(), ['every_429_named'])

    def test_incorrect_2xx_and_other_4xx_fail(self):
        self.rows[2]['correct'] = False
        self.assertEqual(self.failing(), ['no_incorrect_2xx'])
        self.rows[2].update(correct=True)
        self.rows[3].update(status=404, status_class='4xx', correct=False, refusal_code='NOT_FOUND')
        self.assertEqual(self.failing(), ['no_unexpected_4xx'])

    def test_an_acl_breach_fails_the_acl_gate(self):
        probe = self.results[4]['acl']['rows'][0]
        probe.update(status=200, refusal_code=None, correct=False, error_kind='acl_breach')
        derived, gates = self.run_it()
        self.assertEqual(sorted(k for k, v in gates.items() if not v), ['acl_sample_correct'])
        self.assertEqual(derived['acl']['breaches'], 1)

    def test_an_acl_probe_the_generator_calls_correct_is_judged_from_its_status(self):
        probe = self.results[1]['acl']['rows'][1]  # acl_note_get_foreign
        probe.update(status=403, refusal_code='FORBIDDEN')  # still claims correct
        self.assertEqual(self.failing(), ['acl_sample_correct'])

    def test_an_acl_probe_against_the_wrong_peer_or_instant_fails(self):
        self.results[2]['acl']['rows'][0]['peer'] = record.USERS[2]  # its own user
        self.assertEqual(self.failing(), ['acl_sample_correct'])
        self.results = results(self.rows)
        self.results[2]['acl']['rows'][3]['scheduled_ms'] += 1
        self.assertEqual(self.failing(), ['acl_sample_correct'])
        self.results = results(self.rows)
        self.results[2]['acl']['rows'].pop()
        self.assertEqual(self.failing(), ['acl_sample_correct'])

    def test_a_lost_write_fails_the_readback_gate(self):
        self.results[6]['readback']['rows'][1].update(status=404, correct=False)
        self.assertEqual(self.failing(), ['no_acknowledged_write_lost'])
        self.results = results(self.rows)
        self.results[6]['readback']['rows'][1].update(revision=1, expected_revision=2, correct=False)
        self.assertEqual(self.failing(), ['no_acknowledged_write_lost'])
        self.results = results(self.rows)
        self.results[6]['readback']['rows'][1].update(revision=1, expected_revision=2)  # the generator still calls it correct
        derived, gates = self.run_it()
        self.assertFalse(gates['no_acknowledged_write_lost'])
        self.assertEqual(derived['readback']['lost'], 1)

    def test_a_committed_foreign_put_fails_the_readback_gate(self):
        self.results[7]['readback']['rows'][0].update(revision=2, expected_revision=2)  # area A moved, though only foreign PUTs target it
        self.assertEqual(self.failing(), ['no_acknowledged_write_lost'])

    def test_a_skipped_readback_item_fails(self):
        self.results[8]['readback']['rows'].pop()
        self.assertEqual(self.failing(), ['no_acknowledged_write_lost'])
        self.results = results(self.rows)
        self.results[8]['readback']['complete'] = False
        self.assertEqual(self.failing(), ['no_acknowledged_write_lost'])

    def test_an_unacknowledged_create_is_reported_not_lost(self):
        user = record.USERS[0]
        create = next(r for r in self.rows if r['kind'] == 'write' and r['user'] == user and r['endpoint'] == 'area_create')
        create.update(status=None, status_class='timeout', error_kind='timeout', correct=False)
        rep = report(self.rows)
        back = self.results[0]['readback']
        back['rows'].pop(3)
        back['unacknowledged_creates'] = 1
        derived, gates = record.rederive(rep, self.rows, self.results, context())
        self.assertTrue(gates['no_acknowledged_write_lost'])
        self.assertEqual(derived['readback']['unacknowledged_creates'], 1)

    def test_setup_keepers_cleanup_and_release(self):
        self.report['stages']['smoke']['setup'].pop()
        self.assertEqual(self.failing(rep=self.report), ['writes_within_quota_setup_and_sessions'])
        self.report = report(self.rows)
        self.report['keepers']['3']['sign_ins'] = 15
        self.assertEqual(self.failing(rep=self.report), ['writes_within_quota_setup_and_sessions'])
        self.report = report(self.rows)
        self.report['cleanup_after']['cleanup']['deleted'] -= 1
        self.assertEqual(self.failing(rep=self.report), ['cleanup_zero_writes_removed_release_and_containers_unchanged'])
        self.report = report(self.rows)
        self.report['after'] = dict(release='r2', containers=dict(app='c1'))
        self.assertEqual(self.failing(rep=self.report), ['cleanup_zero_writes_removed_release_and_containers_unchanged'])

    def test_geography_minimums(self):
        self.assertEqual(self.failing(ctx=context(postal_circles=4)), ['geography_minimums'])
        cities = ['one', 'one', 'two'] + CITY_OF_INDEX[3:20] + ['one']  # 19 cities
        self.assertEqual(self.failing(ctx=context(tile_city_of_index=cities)), ['geography_minimums'])

    def test_a_changed_budget_file_fails_the_mix_gate(self):
        self.assertEqual(self.failing(ctx=context(budgets_sha256='changed')), ['workload_adopted_and_mix_is_the_source_smoke'])


if __name__ == '__main__':
    unittest.main()

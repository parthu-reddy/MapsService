"""P14-T005 Phase 4 recorder (execution/maps-priority/p14-t005-oracle/record.py) on a small synthetic rated run.

The fixture's report endpoints come from the controller's own oracle_load.endpoint_stats, so each test checks that the
recorder re-derives the controller's numbers independently and refuses when the rows and the report disagree.
Planted defects: tests/performance/mutations/p14_record.json.
"""
import copy
import hashlib
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/performance'))
import oracle_load  # noqa: E402

spec = importlib.util.spec_from_file_location('p14_record', ROOT/'execution/maps-priority/p14-t005-oracle/record.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)

CYCLE = ['map', 'postal', 'route', 'search', 'area_read']
RATE = 5  # offers/s, so 30 s of warm-up is 150 offers
TOTAL = RATE * (record.RATED_SECONDS + record.WARMUP_SECONDS)
ACTORS = 5
TILES = {(10, 1, 1): 'delhi', (10, 2, 2): 'pune', (10, 3, 3): 'pune'}
TARGETS = {t['id']: t for t in (
    dict(id='immutable_tile_hit', p95_ms=25, p99_ms=75, measurement_boundary='edge'),
    dict(id='dynamic_public_mvt', p95_ms=100, p99_ms=250, measurement_boundary='ingress'),
    dict(id='postal_neighbours', p95_ms=120, p99_ms=250, measurement_boundary='ingress'),
    dict(id='area_metadata', p95_ms=200, p99_ms=500, measurement_boundary='ingress'),
    dict(id='short_route', p95_ms=300, p99_ms=800, measurement_boundary='ingress'),
    dict(id='long_route', p95_ms=800, p99_ms=2000, measurement_boundary='ingress'),
    dict(id='forward_geocode', p95_ms=400, p99_ms=None, measurement_boundary='ingress'),
    dict(id='reverse_geocode', p95_ms=250, p99_ms=None, measurement_boundary='ingress'))}
STATED = dict(dynamic_public_mvt='met', postal_neighbours='met', area_metadata='met', short_route='met', forward_geocode='met',
              reverse_geocode='met', immutable_tile_hit='not_measured', dynamic_5xx_timeout_fraction='met')
LATENCY = dict(map=20, postal_code=10, postal_neighbours=30, postal_point=40, route_short=150, search_text=100, search_reverse=60,
               search_places=200, area_get=50)


def context(**changes):
    ctx = dict(cycle=CYCLE, rate=RATE, expected_kinds={k: TOTAL // len(CYCLE) for k in CYCLE},
               cases=dict(postal=[(e, c) for c in ('north', 'south') for e in ('postal_code', 'postal_neighbours', 'postal_point')],
                          route=[('route_short', 'delhi'), ('route_short', 'pune')],
                          search=[('search_text', 0), ('search_reverse', 0), ('search_places', 1)]),
               tile_city=TILES, minimums=dict(tile_cities=2, postal_circles=2, route_cities=2, search_places=2), actors=ACTORS,
               targets=TARGETS, error_budget=0.005, budgets_sha256='b', adopted_budgets_sha256='b', workload_sha256='w', stated=dict(STATED))
    ctx.update(changes)
    return ctx


def rows():
    assign = record.assignment(CYCLE)
    tiles = list(TILES)
    out = []
    for g in range(TOTAL):
        kind, k = assign(g)
        if kind == 'map':
            endpoint, extra = 'map', dict(tile_xyz=list(tiles[k % len(tiles)]))
        elif kind == 'area_read':
            endpoint, extra = 'area_get', dict(user=481)
        else:
            cases = context()['cases'][kind]
            endpoint, extra = cases[k % len(cases)][0], {}
        out.append(dict(offer=g, kind=kind, endpoint=endpoint, logical_actor=g % ACTORS, scheduled_ms=g * 1000 / RATE, status=200,
                        status_class='2xx', correct=True, error_kind='none', bytes=1000,
                        offered_elapsed_ms=LATENCY[endpoint] * (1 + (g % 97) / 97), **extra))
    return out


def report(data):
    """A passing report whose numbers the controller's own merge computes from the rows."""
    stage = oracle_load.merge([dict(status='passed', offered=len(data), completed=len(data), failed=0, unsent=0, elapsed_seconds=1830)] * 1,
                              data, 1, record.WARMUP_SECONDS * 1000)
    return dict(procedure='P14-T005', stage='rated', seconds=record.RATED_SECONDS, passed=True, errors=[], cleanup='removed',
                capacity_rated=False, production_ready=False, interrupted=copy.deepcopy(record.RESUMED),
                assertions={f'a{i}': True for i in range(record.ASSERTIONS)}, placement=dict(warmup_seconds=30, shards=6),
                workload_sha256='w', cycle_sha256=hashlib.sha256(json.dumps(CYCLE).encode()).hexdigest(),
                stages=dict(rated=stage), resources=dict(warmup=dict(samples=27)), readiness=dict(tiles=2, tile_decoded_bytes=[3000, 5000]),
                cleanup_before=dict(error_kind=None, cleanup=dict(ok=True, remaining=dict(t=0))),
                cleanup_after=dict(error_kind=None, cleanup=dict(ok=True, remaining=dict(t=0, u=0))))


class RecorderTest(unittest.TestCase):
    def setUp(self):
        self.rows = rows()
        self.report = report(self.rows)

    def refused(self, text, data=None, rep=None, ctx=None):
        with self.assertRaises(SystemExit) as caught:
            record.rederive(rep or self.report, data if data is not None else self.rows, ctx or context())
        self.assertIn(text, str(caught.exception))

    def test_clean_run_rederives_the_controllers_numbers(self):
        derived = record.rederive(self.report, self.rows, context())
        stats = oracle_load.endpoint_stats(self.rows, record.WARMUP_SECONDS * 1000)
        self.assertEqual(set(derived['endpoints']), set(LATENCY))
        for name, e in derived['endpoints'].items():
            self.assertEqual([e[k] for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms', 'measured')],
                             [stats[name][k] for k in ('p50_ms', 'p95_ms', 'p99_ms', 'max_ms', 'measured')])
            self.assertEqual(sum(e['histogram']['counts']), e['measured'])
            self.assertEqual(e['counts']['2xx'], e['offered'])
        self.assertEqual(derived['offers'], TOTAL)
        self.assertEqual(derived['actors'], ACTORS)
        self.assertEqual(derived['warmup']['rows'], 150)
        self.assertEqual(derived['geography']['observed'], dict(tile_cities=2, postal_circles=2, route_cities=2, search_places=2))
        self.assertEqual({t: v['verdict'] for t, v in derived['budgets'].items()}, dict(STATED, long_route='not_exercised'))

    def test_decoded_sizes_come_from_the_readiness_capture_by_case(self):
        got = record.rederive(self.report, self.rows, context())['endpoints']['map']
        self.assertEqual(got['mean_decoded_bytes'], 4000, 'map offers alternate between the two cases')
        for readiness in (None, dict(tiles=2), dict(tiles=3, tile_decoded_bytes=[3000, 5000]), dict(tiles=2, tile_decoded_bytes=[3000, 0])):
            self.refused('no readiness tile sizes', rep=dict(self.report, readiness=readiness))

    def test_refuses_a_bounded_run(self):
        for change in (dict(stage='bounded', seconds=120), dict(seconds=120), dict(stage='bounded')):
            self.refused('refused: not a rated', rep=dict(self.report, **change))

    def test_warmup_excluded_from_percentiles(self):
        self.rows[0]['offered_elapsed_ms'] = 4900.0  # a slow first answer, inside the warm-up
        rep = report(self.rows)
        derived = record.rederive(rep, self.rows, context())
        self.assertLess(derived['endpoints']['map']['max_ms'], 100)
        self.assertEqual(derived['endpoints']['map']['measured'], derived['endpoints']['map']['offered'] - 30)

    def test_nearest_rank(self):
        values = list(range(1, 101))
        self.assertEqual([record.nearest_rank(values, p) for p in (.5, .95, .99, 1)], [50, 95, 99, 100])
        self.assertEqual(record.nearest_rank([7], .99), 7)
        self.assertEqual(record.nearest_rank([2, 1], .5), 1)
        self.assertIsNone(record.nearest_rank([], .5))

    def test_status_classes(self):
        got = [record.status_class(r) for r in (dict(status=200), dict(status=404), dict(status=429), dict(status=503),
                                                dict(status=None, error_kind='timeout'), dict(error_kind='reset'), dict(unsent=True))]
        self.assertEqual(got, ['2xx', '4xx', '429', '5xx', 'timeout', 'transport', 'unsent'])

    def test_refuses_an_incorrect_row(self):
        self.rows[500]['correct'] = False
        self.refused('incorrect rows', rep=report(self.rows))

    def test_refuses_a_class_that_does_not_match_its_status(self):
        self.rows[600].update(status=503)  # the row still claims 2xx and correct
        self.refused('where status gives 5xx', rep=report(self.rows))

    def test_refuses_report_percentiles_that_differ(self):
        self.report['stages']['rated']['endpoints']['route_short']['p95_ms'] -= 1
        self.refused('route_short: re-derived percentiles differ')

    def test_refuses_report_counts_that_differ(self):
        self.report['stages']['rated']['endpoints']['search_places']['classes'] = {'2xx': 1}
        self.refused('search_places: counts differ')

    def test_refuses_a_missing_offer(self):
        del self.rows[700]
        self.refused('1 scheduled offers have no row', rep=report(self.rows))

    def test_refuses_rows_off_the_schedule(self):
        self.rows[3]['kind'] = 'map'  # offer 3 is a search in the cycle
        self.refused('where the schedule has search', rep=report(self.rows))
        data = rows()
        data[1]['endpoint'] = 'postal_point'  # offer 1 is case 0, a postal_code
        self.refused('where case 0 is postal_code', data=data, rep=report(data))

    def test_refuses_too_few_actors(self):
        self.refused('distinct actors', ctx=context(actors=ACTORS + 1))

    def test_refuses_narrow_geography(self):
        self.refused('geography: 2 route_cities, minimum 3', ctx=context(minimums=dict(context()['minimums'], route_cities=3)))
        self.refused('geography: 2 tile_cities, minimum 3', ctx=context(minimums=dict(context()['minimums'], tile_cities=3)))

    def test_refuses_cleanup_left_rows(self):
        self.report['cleanup_after']['cleanup']['remaining']['u'] = 1
        self.refused('cleanup_after did not leave 0 rows')

    def test_resumed_run_accepted_other_interruption_refused(self):
        record.rederive(dict(self.report, interrupted=[]), self.rows, context())
        self.refused('report interrupted=', rep=dict(self.report, interrupted=[dict(detail=None, error_kind='RemoteError', stage='setup')]))

    def test_refuses_controller_failures(self):
        self.refused('not all 15 controller assertions', rep=dict(self.report, assertions=dict(self.report['assertions'], a3=False)))
        self.refused('report capacity_rated=True', rep=dict(self.report, capacity_rated=True))
        self.refused('report is engineering_only', rep=dict(self.report, engineering_only=True))

    def test_budget_p99_breach_judged_failed(self):
        for r in self.rows:
            if r['endpoint'] == 'route_short' and r['offer'] % 250 == 2:  # every 50th route (2%): p95 stays inside, p99 over 800
                r['offered_elapsed_ms'] = 900.0
        rep = report(self.rows)
        self.refused('differ from those D24/D25 state', rep=rep)
        derived = record.rederive(rep, self.rows, context(stated=dict(STATED, short_route='failed')))
        verdict = derived['budgets']['short_route']
        self.assertEqual((verdict['verdict'], verdict['endpoints']['route_short']['met']), ('failed', False))
        self.assertLessEqual(verdict['endpoints']['route_short']['p95_ms'], 300)

    def test_not_measured_target_stays_unjudged(self):
        for r in self.rows:
            if r['endpoint'] == 'map':
                r['offered_elapsed_ms'] = 90.0  # inside dynamic_public_mvt, far over immutable_tile_hit's 25 ms
        derived = record.rederive(report(self.rows), self.rows, context())
        self.assertEqual(derived['budgets']['immutable_tile_hit']['verdict'], 'not_measured')
        self.assertEqual(derived['budgets']['dynamic_public_mvt']['verdict'], 'met')

    def test_error_budget(self):
        verdicts = record.judge(TARGETS, {}, 0.005, 1000, 5)
        self.assertEqual(verdicts['dynamic_5xx_timeout_fraction']['verdict'], 'failed')  # 0.5% is not below 0.5%
        self.assertEqual(record.judge(TARGETS, {}, 0.005, 1000, 4)['dynamic_5xx_timeout_fraction']['verdict'], 'met')

    def test_refuses_a_changed_budget_file(self):
        self.refused('budget file differs', ctx=context(budgets_sha256='changed'))


if __name__ == '__main__':
    unittest.main()

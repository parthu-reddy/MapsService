"""National services check (scripts/deploy/national_services_check.py): route latency evaluation, the probe that runs on
the VM, and memory limits read from the compose file."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import national_services_check as check  # noqa: E402


def samples(sequential_ms=20.0, paced_ms=25.0, **change):
    out = []
    for phase, ms in (('sequential', sequential_ms), ('paced', paced_ms)):
        for i in range(check.LATENCY[phase]):
            out.append(dict(phase=phase, name=f'case{i % 5}', status=200, ms=ms, route_id=f'sha256:{i % 5}'))
    for index, values in change.items():
        out[int(index.lstrip('_'))].update(values)
    return out


class RouteLatency(unittest.TestCase):
    def test_in_budget_samples_pass_and_report_each_phase(self):
        ok, summary = check.evaluate_latency(samples())
        self.assertTrue(ok)
        self.assertEqual(summary['sequential'], dict(samples=60, p50_ms=20.0, p95_ms=20.0, p99_ms=20.0, max_ms=20.0))
        self.assertEqual(summary['paced']['samples'], 60)
        self.assertEqual(summary['statuses'], {'200': 120})
        self.assertEqual(summary['changed_answers'], 0)

    def test_the_frozen_p13_time_limits_are_used(self):
        policy = json.loads((ROOT/'evidence/acceptance/rated-build-isolation/20261101T132723.322819Z/policy.json').read_text())
        self.assertEqual((check.LATENCY['p95_ms'], check.LATENCY['p99_ms']),
                         (policy['absolute_p95_ms']['route'], policy['absolute_p99_ms']['route']))

    def run_probe(self, answer_s=0.05, **changed):
        """The probe's own code on a clock of its own, against the gateway's rule for directions (MapsGatewayFilter.Allowance)."""
        clock, interval, due = [100.0], 60 / check.GATEWAY_DIRECTIONS['per_minute'], [0.0]

        class Gateway:
            def __init__(self, host, timeout):
                pass

            def request(self, *_):
                due[0] = max(due[0], clock[0])
                admitted = due[0] - clock[0] - (check.GATEWAY_DIRECTIONS['burst'] - 1) * interval <= 1e-9
                due[0] += interval if admitted else 0
                self.status = 200 if admitted else 429
                clock[0] += answer_s

            def getresponse(self):
                return self

            def read(self):
                return b'{"routes": [{"id": "r"}]}'

            def close(self):
                pass

        class Now:
            def __init__(self, target, args):
                self.start = lambda: target(*args)

            def join(self):
                pass
        printed, code = io.StringIO(), check.LATENCY_PROBE.removeprefix(check.origin_probe.CLIENT)
        self.assertNotEqual(code, check.LATENCY_PROBE)
        spec = dict(path='/directions', budget={**check.LATENCY, **changed}, cases=[dict(name='a', body={})])
        with mock.patch('time.perf_counter', lambda: clock[0]), mock.patch('threading.Thread', Now), \
                mock.patch('time.sleep', lambda s: clock.__setitem__(0, clock[0] + s)), contextlib.redirect_stdout(printed):
            exec(code, dict(json=json, spec=spec, host='maps.example', Loopback=Gateway))
        return check.evaluate_latency(json.loads(printed.getvalue().split('=', 1)[1])), clock[0] - 100

    def test_the_whole_run_stays_inside_the_gateways_budget_for_one_client(self):
        for answer_s in (0, 0.05, 0.25):
            (ok, summary), seconds = self.run_probe(answer_s)
            self.assertEqual((ok, summary['statuses']), (True, {'200': 120}))
            self.assertLess(seconds, 90)
        # The gateway of this test does refuse: at the 5 routes/s of before, most of the run is over the budget.
        (ok, summary), _ = self.run_probe(rate=5.0)
        self.assertFalse(ok)
        self.assertGreater(summary['statuses']['429'], 30)

    def test_slow_tail_fails_at_p95_and_at_p99(self):
        slow = samples()
        for sample in slow[:3]:  # 3 of 60 sequential samples over 300 ms: p95 (57th of 60) stays in budget, p99 (60th) does not
            sample['ms'] = 900.0
        ok, summary = check.evaluate_latency(slow)
        self.assertFalse(ok)
        self.assertEqual(summary['sequential']['p95_ms'], 20.0)
        self.assertEqual(summary['sequential']['p99_ms'], 900.0)
        ok, _ = check.evaluate_latency(samples(paced_ms=301.0))
        self.assertFalse(ok)
        self.assertTrue(check.evaluate_latency(samples(sequential_ms=300.0))[0])

    def test_busy_refusal_error_or_missing_answer_fails(self):
        for change in (dict(status=429, route_id=None), dict(status=503, route_id=None), dict(status=0, route_id=None), dict(route_id=None)):
            ok, summary = check.evaluate_latency(samples(_7=change))
            self.assertFalse(ok, change)
        self.assertEqual(check.evaluate_latency(samples(_7=dict(status=429, route_id=None)))[1]['statuses'], {'200': 119, '429': 1})

    def test_a_changed_answer_for_the_same_case_fails(self):
        ok, summary = check.evaluate_latency(samples(_70=dict(route_id='sha256:other')))
        self.assertFalse(ok)
        self.assertEqual(summary['changed_answers'], 1)

    def test_a_short_phase_fails(self):
        ok, summary = check.evaluate_latency(samples()[:-1])
        self.assertFalse(ok)
        self.assertEqual(summary['paced'], dict(samples=59))

    def test_request_bodies_pin_the_graph_and_use_the_browser_profile(self):
        corpus = {name: dict(locations=[{'lon': 1, 'lat': 2}, {'lon': 3, 'lat': 4}]) for name in check.LATENCY_CASES}
        graph = dict(graph_release='sha256:' + 'a'*64, coverage_snapshot='c', profile_gate='g')
        bodies = check.latency_bodies(corpus, graph)
        self.assertEqual([b['name'] for b in bodies], ['bengaluru_short', *check.LATENCY_CASES])
        for body in (b['body'] for b in bodies):
            self.assertEqual((body['profile'], body['routing_scope'], body['alternatives'], body['graph_release']),
                             ('car', 'country_development', False, graph['graph_release']))

    def test_probe_is_valid_python_and_prints_one_parsed_line(self):
        compile(check.LATENCY_PROBE, 'probe', 'exec')
        bodies = [dict(name='a', body={})]
        sent = {}

        def run(target, script, operation, stage, timeout, root):
            sent.update(script=script, stage=stage, root=root)
            return 'noise\nlatency=' + json.dumps(samples()) + '\n'
        with mock.patch('remote.load_target', return_value={}), mock.patch('remote.run', side_effect=run):
            results, details = {}, {}
            check.latency_checks(results, details, bodies, '/api/v1/release/v1/sets/x/graph/directions', 'maps.example')
        self.assertTrue(results['route_latency'])
        self.assertEqual(details['route_latency']['sequential']['samples'], 60)
        self.assertEqual(sent['stage'], 'route_latency')
        self.assertTrue(sent['script'].startswith("python3 - '") and "<<'PY'" in sent['script'])
        # Root reads the installed origin certificate, the only certificate the probe trusts.
        import base64
        spec = json.loads(base64.b64decode(sent['script'].split("'")[1]))
        self.assertTrue(sent['root'])
        self.assertEqual(spec['origin_certificate'], '/opt/maps/runtime/private/origin.crt')
        self.assertIn("ssl.create_default_context(cafile=spec['origin_certificate'])", check.LATENCY_PROBE)
        self.assertNotIn('CERT_NONE', check.LATENCY_PROBE)
        self.assertNotIn('check_hostname = False', check.LATENCY_PROBE)


class OverturePlaces(unittest.TestCase):
    CASE = dict(query='scoops', id='overture:0000049d-5431-44b2-8711-a2a83cd4d597', point=[77.59, 12.97])

    def run_with(self, **changed):
        feature = dict(id=self.CASE['id'], geometry=dict(type='Point', coordinates=self.CASE['point']))
        answers = dict(suggest=dict(suggestions=[dict(id=self.CASE['id'])]), search=dict(features=[feature]), features=dict(features=[feature]))
        answers.update(changed)
        client = mock.Mock()
        client.request.side_effect = lambda url: (200, answers[url.split('/')[1].split('?')[0]])
        results = {}
        check.overture_checks(client, '/', dict(suggest=dict(cases=[self.CASE])), results, {})
        return results['overture_places']

    def test_a_place_must_be_typed_searched_and_opened(self):
        self.assertTrue(self.run_with())
        self.assertFalse(self.run_with(suggest=dict(suggestions=[])))
        self.assertFalse(self.run_with(search=dict(features=[])))
        self.assertFalse(self.run_with(features=None))
        self.assertFalse(self.run_with(features=dict(features=[dict(id=self.CASE['id'], geometry=dict(coordinates=[77.6, 12.97]))])))


def answering(status=200, **body):
    client = mock.Mock()
    client.request.return_value = (status, body)
    return client


class PlacesInView(unittest.TestCase):
    CASE = dict(group='food', lon=77.6, lat=12.97, bbox=[77.59, 12.96, 77.62, 12.99])
    RELEASE = dict(source_sha256='a' * 64, release_id='r')

    def run_with(self, far=(422, {'error': {'code': 'ZOOM_IN'}}), status=200, source='a' * 64, **changed):
        page = dict(release=self.RELEASE, places=[dict(id='osm:node:1', group='food', point=[77.6, 12.97])], total=1)
        page.update(changed)
        client, results = mock.Mock(), {}
        client.request.side_effect = [(status, page), far]
        check.places_checks(client, '/', [self.CASE], self.RELEASE, source, results, {})
        asked = client.request.call_args_list[0].args[0]
        self.assertEqual(asked, '/places?bbox=77.59%2C12.96%2C77.62%2C12.99&groups=food&limit=200&lang=en')
        return results['search_places']

    def test_places_are_of_the_group_inside_the_box_and_of_the_release(self):
        self.assertTrue(self.run_with())
        self.assertTrue(self.run_with(total=40))
        for wrong in (dict(places=[], total=0), dict(places=[dict(group='health', point=[77.6, 12.97])]),
                      dict(places=[dict(group='food', point=[77.63, 12.97])]), dict(places=[dict(group='food', point=[77.6, 12.95])]),
                      dict(total=0), dict(release=dict(self.RELEASE, release_id='other')), dict(source='b' * 64),
                      dict(status=503), dict(far=(200, {})), dict(far=(422, {'error': {'code': 'TOO_COMPLEX'}}))):
            self.assertFalse(self.run_with(**wrong), wrong)


class MistypedName(unittest.TestCase):
    def run_with(self, status=200, kind='place', point=(77.6703, 12.9905), before=()):
        results = {}
        check.mistyped_check(answering(status, suggestions=[*before, dict(kind=kind, point=list(point))]), '/', results, {})
        return results['suggest_mistyped']

    def test_the_meant_place_is_suggested_first(self):
        self.assertTrue(self.run_with())
        self.assertTrue(self.run_with(point=(77.6703, 12.9930)))
        self.assertFalse(self.run_with(point=(77.6703, 12.9940)))
        self.assertFalse(self.run_with(before=[dict(kind='place', point=[77.6, 13.0])]))
        self.assertFalse(self.run_with(kind='coordinate'))
        self.assertFalse(self.run_with(status=503))


class HomesOnTheMap(unittest.TestCase):
    def run_with(self, label='Keerthi Redezvour', group='homes', point=(77.6703, 12.9905), status=200):
        results = {}
        page = dict(places=[dict(label=label, group=group, point=list(point))], total=1)
        check.homes_check(answering(status, **page), '/', results, {})
        return results['home_places']

    def test_only_homes_and_the_named_one(self):
        self.assertTrue(self.run_with())
        self.assertFalse(self.run_with(label='Another Home'))
        self.assertFalse(self.run_with(group='food'))
        self.assertFalse(self.run_with(point=(77.69, 12.99)))
        self.assertFalse(self.run_with(status=422))


class LargePlaces(unittest.TestCase):
    """Directions to the middle of a stadium or an airport start and end at the nearest open road."""
    def run_with(self, status=200, north=0.003):
        def route(stops):
            if status != 200:
                return status, {'error': {'code': 'NO_NEARBY_ROAD'}}
            middles = set(check.LARGE_PLACES.values())
            line = [[s['lon'], s['lat'] + (north if (s['lon'], s['lat']) in middles else 0)] for s in stops]
            return 200, {'routes': [{'legs': [{'coordinates': line}]}]}
        return check.large_places(route, check.metres)

    def test_each_place_is_asked_for_both_ways(self):
        ok, seen = self.run_with()
        self.assertTrue(ok)
        self.assertEqual(len(seen), 2 * len(check.LARGE_PLACES))
        self.assertEqual({row['away_m'] for row in seen.values()}, {334})

    def test_a_refusal_a_far_road_or_a_route_from_the_middle_fails(self):
        self.assertFalse(self.run_with(status=422)[0])
        self.assertFalse(self.run_with(north=0.02)[0])
        self.assertFalse(self.run_with(north=0)[0])


class MemoryLimits(unittest.TestCase):
    def test_limits_are_the_compose_memory_limits(self):
        services = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']
        self.assertEqual(check.memory_limits_mib(), {name: int(services[name]['mem_limit'][:-1]) for name in ('release', 'valhalla', 'nominatim')})

    def test_a_limit_not_in_whole_mib_is_refused(self):
        compose = json.loads((ROOT/'deploy/compose.production.json').read_text())
        compose['services']['valhalla']['mem_limit'] = '2g'
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'compose.json'
            path.write_text(json.dumps(compose))
            with mock.patch.object(check, 'COMPOSE', path), self.assertRaises(SystemExit):
                check.memory_limits_mib()


    def test_remote_memory_check_uses_each_compose_limit(self):
        limits = check.memory_limits_mib()

        def probe(valhalla_mib):
            out = '\n'.join([f'artifacts_bad=0', f'release=peak:{100 << 20} restarts:0', f'valhalla=peak:{valhalla_mib << 20} restarts:0',
                              f'nominatim=peak:{100 << 20} restarts:0', 'available_mib=8000'])
            with mock.patch('remote.load_target', return_value={}), mock.patch('remote.run', return_value=out):
                results, details = {}, {}
                check.remote_checks(results, details, None)
            return results['memory']
        # A peak just inside the Valhalla limit passes; one MiB over fails.
        self.assertTrue(probe(limits['valhalla']))
        self.assertFalse(probe(limits['valhalla'] + 1))


if __name__ == '__main__':
    unittest.main()

"""The owned review stack: what it may touch, what it starts, how it reads a result, and its release address."""
import ast
import contextlib
import http.client
import importlib.util
import io
import json
import os
import re
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]


def load(name, project='maps-review-unit'):
    with patch.dict(os.environ, {'MAPS_LIVE_COMPOSE_PROJECT': project}):
        spec = importlib.util.spec_from_file_location(name, ROOT/f'scripts/e2e/{name}.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    return module


review, release = load('review_stack'), load('review_release')


class OwnedOnly(unittest.TestCase):
    def setUp(self):
        self.raw = tempfile.TemporaryDirectory()
        self.addCleanup(self.raw.cleanup)
        self.root = Path(self.raw.name).resolve()
        runtime = self.root/'local-identity'
        for target, name, value in [(review.stack, 'RUNTIME', runtime), (review.stack, 'STATE', runtime/'state.json'), (review.stack, 'PROJECT', 'maps-review-unit'),
                                    (review.stack, 'REVIEW_OVERLAY', runtime/'compose.review.json'), (review, 'PROJECT', 'maps-review-unit'),
                                    (review, 'WORK', self.root/'review-stack'), (review, 'ROOT', self.root)]:
            patcher = patch.object(target, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_every_action_refuses_a_project_that_is_not_a_review_stack(self):
        for project in ('maps-local-identity', 'maps', 'maps-review-', 'maps-review-a-b', 'other-review-a'):
            for action in (review.up, review.run, review.down):
                with self.subTest(project=project, action=action.__name__), patch.object(review, 'PROJECT', project), \
                        patch.object(review, 'docker', side_effect=AssertionError('reached Docker')), self.assertRaises(SystemExit):
                    action(None)

    def test_removal_touches_only_this_projects_resources(self):
        calls, images = [], ['maps-review-unit-maps:current', 'maps-review-other-maps:current', 'maps-local-identity-maps:current', 'maps-review-unit-routing:local']
        volumes = ['maps-review-unit-routing-inputs', 'maps-review-other-routing-inputs', 'maps-local-identity-postal-inputs']

        def docker(*args, **_):
            calls.append(args)
            if args[:2] == ('image', 'ls'):
                return '\n'.join(images)
            if args[:2] == ('image', 'rm'):
                for name in args[2:]:
                    images.remove(name)
            if args[:2] == ('volume', 'rm'):
                volumes.remove(args[2])
            if args[:3] == ('volume', 'ls', '-q') and 'maps.local.feature' in args[-1]:
                return '\n'.join(volumes)
            return ''
        sealed = review.stack.RUNTIME/'routing-graph/tiles'
        sealed.mkdir(parents=True)
        (sealed/'one.gph').write_text('x')
        for path in (sealed, sealed.parent):
            path.chmod(0o555)
        with patch.object(review, 'docker', docker), contextlib.redirect_stdout(io.StringIO()):
            review.down(None)
        self.assertEqual(images, ['maps-review-other-maps:current', 'maps-local-identity-maps:current'])
        self.assertEqual(volumes, ['maps-review-other-routing-inputs', 'maps-local-identity-postal-inputs'])
        self.assertFalse(review.stack.RUNTIME.exists(), 'A sealed read-only directory was left behind')
        self.assertFalse([c for c in calls if 'prune' in c], 'Global cleanup is never used')

    def test_removal_refuses_containers_another_checkout_started(self):
        def docker(*args, **_):
            if args[0] == 'ps':
                return 'abc'
            if args[0] == 'inspect':
                return '/elsewhere/deploy/compose.json'
            raise AssertionError(args)
        with patch.object(review, 'docker', docker), self.assertRaisesRegex(SystemExit, 'another checkout'):
            review.down(None)

    def test_removal_that_leaves_anything_fails(self):
        def docker(*args, **_):
            return 'maps-review-unit_app' if args[0] == 'network' else ''
        with patch.object(review, 'docker', docker), contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(SystemExit, 'remain'):
            review.down(None)
        receipt = json.loads(next(self.root.glob('evidence/P12/review-stack/*-removed/receipt.json')).read_text())
        self.assertFalse(receipt['passed'])

    def test_only_a_review_project_reads_the_review_overlay(self):
        review.stack.RUNTIME.mkdir()
        self.assertNotIn(review.stack.REVIEW_OVERLAY, review.stack.compose_command())
        review.stack.REVIEW_OVERLAY.write_text('{}')
        self.assertIn(review.stack.REVIEW_OVERLAY, review.stack.compose_command())
        with patch.object(review.stack, 'PROJECT', 'maps-local-identity'):
            self.assertNotIn(review.stack.REVIEW_OVERLAY, review.stack.compose_command(), 'Fixture budgets reached the developer stack')

    def test_a_stand_in_must_be_an_image_the_stack_uses_and_already_here(self):
        with patch.object(review, 'docker', return_value='sha256:1'):
            self.assertEqual(review.stand_ins(['caddy=owned:local']), {'caddy': 'owned:local'})
            self.assertEqual(review.stand_ins(None), {})
            with self.assertRaises(SystemExit):
                review.stand_ins(['unknown=owned:local'])
        with patch.object(review, 'docker', return_value=''), self.assertRaises(SystemExit):
            review.stand_ins(['caddy=absent:local'])

    def test_a_stand_in_is_never_pulled_and_replaces_only_its_own_pin(self):
        asked = []
        found = {name: 'sha256:'+'0'*64 for name in review.PULLED}
        with patch.object(review, 'docker', side_effect=lambda *args, **_: asked.append(args) or 'sha256:1'), \
             patch.object(review.pins, 'reference', side_effect=lambda name, digest: 'pinned/'+name), \
             patch.object(review.pins, 'load', return_value=(found, [])):
            images = review.pull_missing(None, {'caddy': 'owned:local'})
        self.assertEqual(images, {name: 'pinned/'+name for name in review.PULLED} | {'caddy': 'owned:local'})
        self.assertNotIn('pinned/caddy', [argument for call in asked for argument in call])
        self.assertFalse([call for call in asked if call[0] == 'pull'])

    def test_the_second_edge_is_the_first_ones_copy_on_its_own_network(self):
        first = {'image': 'edge:1', 'networks': {'app': {'aliases': ['edge']}, 'data': None}, 'ports': ['1:1'], 'depends_on': {'database': {}}}
        pair = review.second_edge({'edge': first, 'gateway': {'image': 'gateway:1', 'networks': {'app': None, 'ingress': None}}})
        self.assertEqual(pair, {'edge-b': {'image': 'edge:1', 'networks': {'data': None, 'app-b': {'aliases': ['edge']}}},
                                'gateway-b': {'image': 'gateway:1', 'networks': {'ingress': None, 'app-b': {'aliases': ['gateway']}}}})
        self.assertIn('ports', first)

    def test_the_front_door_names_the_edge_that_answered_and_refuses_a_file_it_does_not_know(self):
        written = review.routed_twice((ROOT/'deploy/Caddyfile.production.example').read_text())
        self.assertEqual(written.count('reverse_proxy gateway-b:8080'), 1)
        self.assertEqual(written.count('reverse_proxy gateway:8080'), 1)
        self.assertEqual(written.count('header_up -X-Maps-Review-Replica'), 2)
        with self.assertRaises(SystemExit):
            review.routed_twice(written)

    def test_the_canary_joins_the_front_door_once(self):
        file = (ROOT/'deploy/Caddyfile.production.example').read_text()
        recipe = (ROOT/'tests/fixtures/local-stack/hostile-content-caddy.conf').read_text()
        written = review.with_canary(review.routed_twice(file), recipe)
        self.assertIn(recipe.rstrip(), written)
        self.assertIn('gateway-b:8080', written)
        with self.assertRaises(SystemExit):
            review.with_canary(written, recipe)

    def test_a_publisher_is_one_account_whose_second_factor_only_identity_can_read(self):
        value = review.publisher_settings(review.overlay({name: name for name in review.PULLED}), 'subject-1')
        identity = value['services']['identity']
        self.assertEqual(identity['environment']['IDENTITY_MAPS_PUBLISHERSUBJECT'], 'subject-1')
        self.assertEqual(identity['volumes'], ['publisher_factor:/run/maps-publisher:ro'])
        self.assertEqual([name for name, service in value['services'].items() if 'publisher_factor' in json.dumps(service)], ['identity'])
        self.assertIn('IDENTITY_MAPS_CREDENTIALLIFETIME', identity['environment'])

    def test_the_hole_and_island_coverage_is_loaded_from_the_fixture_the_checks_measure_against(self):
        raw = (ROOT/'tests/fixtures/areas/geometry.json').read_bytes()
        text = review.hole_coverage_sql(raw)
        regions = json.loads(raw)['coverage']
        self.assertEqual(text.count('INSERT INTO spatial.postal_coverage'), len(regions))
        for region in regions:
            self.assertIn(f"'{region['id']}','{region['purpose']}'", text)
            self.assertIn(json.dumps(region['geometry']), text)
        self.assertIn(review.hashlib.sha256(raw).hexdigest(), text)
        # The checks name the release they expect, so the two must stay the same one.
        spec = (ROOT/'tests/e2e/maps-live/p05-authorization.spec.ts').read_text()
        self.assertIn(f"const P08_COVERAGE='{review.HOLE_COVERAGE}';", spec)
        with self.assertRaises(ValueError):
            review.hole_coverage_sql(raw.replace(b'"product_supported"', b'"anything"'))

    def test_the_plain_coverage_is_the_one_the_routing_fixture_loads(self):
        fixture = (ROOT/'scripts/dev/local_routing_fixture.py').read_text()
        self.assertIn(f"COVERAGE='{review.PLAIN_COVERAGE}'", fixture)

    def test_an_unverified_identity_jar_is_refused(self):
        jar = self.root/'identity.jar'
        jar.write_bytes(b'not the verified build')
        for path in (jar, self.root/'absent.jar'):
            with self.assertRaisesRegex(SystemExit, 'not the verified IdentityService jar'):
                review.identity_jar(path)
        with patch.object(review, 'IDENTITY_JAR_SHA256', review.sha256(jar)):
            self.assertEqual(review.identity_jar(jar), jar)

    def test_a_routing_graph_sealed_for_another_engine_is_never_chosen(self):
        engine = json.loads((ROOT/'config/toolchain/native-road-sdk.json').read_text())['engine_identity']
        (self.root/'config/toolchain').mkdir(parents=True)
        (self.root/'config/toolchain/native-road-sdk.json').write_text(json.dumps({'engine_identity': engine}))
        runs = self.root/'.tools/P09/directions'
        for name, image in (('1', engine), ('2', 'retired-engine@sha256:'+'a'*64)):
            (runs/name/'g4').mkdir(parents=True)
            (runs/name/'g4/manifest.json').write_text(json.dumps({'engine_image': image}))
            (runs/name/'corpus.json').write_text('{}')
        self.assertEqual(review.routing_runtime(), runs/'1')
        with self.assertRaisesRegex(SystemExit, 'no sealed synthetic routing graph'):
            review.routing_runtime(runs/'2')


class Composition(unittest.TestCase):
    def test_overlay_adds_no_published_port_and_changes_no_product_service_beyond_its_fixture_settings(self):
        value = review.overlay({'nominatim': 'nominatim@sha256:'+'a'*64})
        self.assertEqual(set(value['services']), {'gateway', 'identity', 'release-fixture'})
        self.assertEqual(set(value['services']['gateway']['environment']), {'MAPS_GATEWAY_TRUSTED_PROXIES', 'MAPS_GATEWAY_SIGN_IN_CLIENT_RPH', 'MAPS_GATEWAY_PUBLIC_CLIENT_RPS'})
        self.assertEqual(value['services']['identity'], {'environment': {'IDENTITY_MAPS_CREDENTIALLIFETIME': 'PT15M'}})
        fixture = value['services']['release-fixture']
        self.assertNotIn('ports', fixture)
        self.assertEqual((fixture['read_only'], fixture['cap_drop'], list(fixture['networks'])), (True, ['ALL'], ['app']))
        production = json.loads((ROOT/'deploy/compose.production.json').read_text())
        self.assertNotIn('release-fixture', production['services'])
        self.assertNotIn(review.INGRESS_SUBNET, json.dumps(production), 'The review subnet must not collide with the server\'s')

    def test_every_journey_names_exactly_one_test_and_every_pinned_engine_is_offered(self):
        titles = re.findall(r"^test\('([^']+)'", '\n'.join(p.read_text() for p in sorted((ROOT/'tests/e2e/maps-live').glob('*.spec.ts'))), re.M)
        for name, (title, _) in review.JOURNEYS.items():
            self.assertEqual(titles.count(title), 1, name)
        projects = re.findall(r"name:'([a-z-]+)'", (ROOT/'tests/e2e/playwright.config.ts').read_text())
        self.assertEqual(sorted(review.PROFILES), sorted(projects))
        self.assertEqual([name for name, (_, lifetime) in review.JOURNEYS.items() if lifetime != review.STANDARD], ['P15-T016'])


class Outcome(unittest.TestCase):
    def read(self, report, title='a journey', profile='webkit-desktop'):
        with tempfile.TemporaryDirectory() as raw:
            if report is not None:
                (Path(raw)/'playwright.json').write_text(json.dumps(report))
            return review.outcome(Path(raw), title, profile)

    def report(self, status='passed', expected='expected', title='a journey', profile='webkit-desktop', results=1, errors=()):
        result = {'status': status, 'duration': 5, **({} if status == 'passed' else {'error': {'message': '\x1b[31mfirst failure\x1b[0m'}})}
        return {'errors': list(errors), 'suites': [{'suites': [{'specs': [{'title': title, 'tests': [{'projectName': profile, 'status': expected, 'results': [result]*results}]}]}]}]}

    def test_only_one_passed_attempt_of_the_named_test_in_the_named_engine_passes(self):
        self.assertEqual(self.read(self.report())['result'], 'passed')
        noted = self.report()
        noted['suites'][0]['suites'][0]['specs'][0]['tests'][0]['annotations'] = [{'type': 'body-read-again', 'description': '/api/v1/reverse'}]
        self.assertEqual((self.read(noted)['bodies_read_again'], self.read(self.report())['bodies_read_again']), (['/api/v1/reverse'], []))
        failed = self.read(self.report('failed', 'unexpected'))
        self.assertEqual((failed['result'], failed['error']), ('failed', 'first failure'))
        for label, report in {'skipped': self.report('skipped', 'skipped'), 'failure marked expected': self.report('failed', 'expected'),
                              'runner error': self.report(errors=[{'message': 'x'}])}.items():
            self.assertEqual(self.read(report)['result'], 'failed', label)
        for label, report in {'no report': None, 'other test': self.report(title='another'), 'other engine': self.report(profile='chromium-desktop'),
                              'retried': self.report(results=2), 'nothing selected': {'suites': [], 'errors': []}}.items():
            self.assertEqual(self.read(report)['result'], 'not_run', label)


class Credentials(unittest.TestCase):
    def test_the_identity_service_is_waited_for_even_when_its_setting_already_matches(self):
        """A run stopped during the restart leaves the setting written and the service down."""
        with tempfile.TemporaryDirectory() as raw:
            overlay = Path(raw)/'overlay.json'
            overlay.write_text(json.dumps({'services': {'identity': {'environment': {'IDENTITY_MAPS_CREDENTIALLIFETIME': 'PT15M'}}}}))
            with patch.object(review.stack, 'REVIEW_OVERLAY', overlay), patch.object(review, 'compose') as compose, \
                 patch.object(review, 'write_overlay') as write, patch.object(review.stack, 'step'), \
                 patch.object(review, 'docker', return_value=review.stack.PROJECT+'-identity-1\n') as docker:
                review.credentials('PT15M')
                write.assert_not_called()
                self.assertEqual((compose.call_args.args[0], compose.call_args.args[-1], '--wait' in compose.call_args.args), ('up', 'identity', True))
                review.credentials('PT60S')
                self.assertEqual(write.call_args.args[0]['services']['identity']['environment']['IDENTITY_MAPS_CREDENTIALLIFETIME'], 'PT60S')
                self.assertEqual(compose.call_count, 2)
                for left in ('9d092bcbc990_'+review.stack.PROJECT+'-identity-1', review.stack.PROJECT+'-identity-1\n9d0_other', ''):
                    compose.reset_mock()
                    docker.return_value = left
                    review.credentials('PT15M')
                    self.assertEqual([call.args for call in compose.call_args_list][0], ('rm', '--stop', '--force', 'identity'), left)


class Selection(unittest.TestCase):
    def test_every_journey_has_tags_and_names_the_spec_that_holds_it(self):
        self.assertEqual(set(review.TAGS), set(review.JOURNEYS))
        for name, (spec, tags) in review.TAGS.items():
            self.assertIn(review.JOURNEYS[name][0], (ROOT/f'tests/e2e/maps-live/{spec}.spec.ts').read_text(), name)
            self.assertTrue(tags, name)

    def test_a_browser_test_cannot_be_added_without_tags(self):
        listed = {(spec, review.JOURNEYS[name][0]) for name, (spec, _) in review.TAGS.items()}
        for path in sorted((ROOT/'tests/e2e/maps-live').glob('*.spec.ts')):
            spec = path.name.removesuffix('.spec.ts')
            if spec in review.OTHER_SPECS:
                continue
            titles = re.findall(r'''^\s*test(?:\.(?:only|skip|fixme|fail|slow))?\(\s*(['"`])(.+?)\1''', path.read_text(), re.M)
            self.assertTrue(titles, spec)
            for _, title in titles:
                self.assertIn((spec, title), listed, 'add it to JOURNEYS and TAGS in scripts/e2e/review_stack.py')

    def test_the_tags_cover_the_controls_a_journey_uses(self):
        sys.path.insert(0, str(Path(__file__).parent))
        from test_tags import used_by_test
        for name, (spec, tags) in review.TAGS.items():
            with self.subTest(name):
                self.assertLessEqual(used_by_test((ROOT/f'tests/e2e/maps-live/{spec}.spec.ts').read_text())[review.JOURNEYS[name][0]], tags)

    def test_a_feature_change_runs_only_its_journeys(self):
        for path, expected in {'internal/relations/store.go': ['lifecycle-area', 'P07-T034'],
                               'apps/web/src/quiet-sign-in.ts': ['lifecycle-area', 'lifecycle-route', 'P15-T004', 'sign-in', 'P15-T016', 'saved-home'],
                               'apps/web/src/roads/RoadPanel.tsx': ['P12-T004', 'P12-T002', 'lifecycle-route'],
                               'tests/e2e/maps-live/boundaries.spec.ts': ['P11-T007', 'P07-T034'],
                               'tests/e2e/workflows/flows.spec.ts': [], 'tests/e2e/workflows/retained.ts': [], 'tests/e2e/areas/resources.ts': ['P12-T002'],
                               'tests/e2e/maps-live/fixtures.ts': list(review.JOURNEYS),
                               'docs/testing/AUTOMATION.md': [], 'internal/roads/store_test.go': []}.items():
            self.assertEqual(review.affected([path]), (expected, None), path)
        self.assertEqual(review.affected(['internal/relations/a.go', 'tests/e2e/maps-live/overlays.spec.ts'])[0], ['P06-T018', 'P06-T027', 'lifecycle-area', 'P07-T034'])

    def test_shared_or_unknown_files_run_everything(self):
        for path in ('tests/e2e/recording.ts', 'tests/e2e/package.json', 'apps/web/src/session-controller.ts', 'apps/web/src/map/Workspace.tsx', 'internal/access/a.go',
                     'internal/brand-new/a.go', 'scripts/dev/local_identity_stack.py', 'tests/fixtures/local-stack/postal/coverage.json', 'go.mod'):
            self.assertEqual(review.affected(['docs/a.md', path]), (list(review.JOURNEYS), path), path)


class ReleaseAddress(unittest.TestCase):
    """Real HTTP through the fixture's own handler to a recording upstream."""

    @classmethod
    def setUpClass(cls):
        cls.seen = seen = []

        class Upstream(BaseHTTPRequestHandler):
            def do_GET(self):
                body = self.rfile.read(int(self.headers.get('Content-Length') or 0))
                seen.append((self.command, self.path, body, dict(self.headers)))
                answer = b'{"from":"stack"}'
                self.send_response(404 if 'missing' in self.path else 200)
                self.send_header('Content-Type', 'application/geo+json')
                self.send_header('Content-Length', str(len(answer)))
                self.end_headers()
                self.wfile.write(answer)
            do_POST = do_GET

            def log_message(self, *_):
                pass
        cls.servers = [ThreadingHTTPServer(('127.0.0.1', 0), handler) for handler in (Upstream, release.Handler)]
        for server in cls.servers:
            threading.Thread(target=server.serve_forever, daemon=True).start()
        upstream = f'http://127.0.0.1:{cls.servers[0].server_port}'
        cls.forwards = [(m, p, base.replace(release.SPATIAL, upstream+'/spatial').replace(release.ROUTING, upstream+'/routing')) for m, p, base in release.FORWARDS]

    @classmethod
    def tearDownClass(cls):
        for server in cls.servers:
            server.shutdown()
            server.server_close()

    def setUp(self):
        raw = tempfile.TemporaryDirectory()
        self.addCleanup(raw.cleanup)
        self.marker = Path(raw.name)/'attached'
        for name, value in (('ATTACHED', self.marker), ('FORWARDS', self.forwards)):
            patcher = patch.object(release, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.seen.clear()

    def ask(self, path, method='GET', body=None, headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.servers[1].server_port, timeout=5)
        try:
            connection.request(method, path, body, headers or {})
            response = connection.getresponse()
            return response.status, response.read(), dict(response.getheaders())
        finally:
            connection.close()

    def test_detached_it_publishes_nothing(self):
        for path in ('/status', release.BASE+'bootstrap', release.BASE+'v1/context', release.SET+'search/search?q=a'):
            self.assertEqual(self.ask(path)[0], 404, path)
        self.assertEqual(self.ask('/healthz')[0], 200)
        self.assertEqual(self.seen, [])

    def test_attached_it_describes_one_synthetic_set(self):
        self.marker.touch()
        context = json.loads(self.ask(release.BASE+'v1/context')[1])
        self.assertEqual((context['release'], context['synthetic']), (release.RELEASE, True))
        self.assertGreater(datetime.fromisoformat(context['expires_at_utc']), datetime.now(timezone.utc))
        self.assertEqual(context['services'], {name: release.SET+name+'/' for name in ('graph', 'tiles', 'search', 'postal')})
        document = json.loads(self.ask(release.BASE+'bootstrap')[1])
        schema = json.loads((Path(__file__).resolve().parents[2]/'contracts/openapi/maps-v1.json').read_text())['components']['schemas']['ReleaseBootstrap']
        self.assertEqual(set(document), set(schema['required']))
        self.assertEqual(set(document['features']), set(schema['properties']['features']['required']))
        self.assertEqual((document['base'], document['context']['services']), (release.BASE, context['services']))
        self.assertEqual(document['route_capabilities'], {'from': 'stack'})
        self.assertEqual(self.seen.pop()[:2], ('GET', '/routing/api/v1/routes/capabilities'))
        self.assertFalse(document['search_options']['production_admitted'])
        self.assertEqual(json.loads(self.ask('/status')[1])['release'], release.RELEASE)

    def test_a_set_request_is_answered_by_the_product_address_and_carries_no_credential(self):
        self.marker.touch()
        person = {'Cookie': 'session=person', 'Authorization': 'Bearer person', 'X-CSRF-Token': 'person'}
        for path, expected in {'search/search?q=Cafe&limit=10': '/spatial/api/v1/search?q=Cafe&limit=10', 'search/features/osm:node:101': '/spatial/api/v1/features/osm:node:101',
                               'postal/123456/geometry': '/spatial/api/v1/countries/IN/postal-codes/123456/geometry', 'postal/at-point?lon=1&lat=2': '/spatial/api/v1/countries/IN/postal-codes/at-point?lon=1&lat=2',
                               'graph/capabilities': '/routing/api/v1/routes/capabilities'}.items():
            status, body, headers = self.ask(release.SET+path, headers=person)
            self.assertEqual((status, body, headers['Content-Type'], headers['X-Maps-Release'], headers['X-Maps-Contract']),
                             (200, b'{"from":"stack"}', 'application/geo+json', release.RELEASE, '1'), path)
            method, target, _, sent = self.seen.pop()
            self.assertEqual((method, target), ('GET', expected))
            self.assertFalse({'cookie', 'authorization', 'x-csrf-token'} & {name.lower() for name in sent}, 'A person\'s credential was forwarded')
        self.ask(release.SET+'graph/directions', 'POST', b'{"stops":[]}')
        self.assertEqual(self.seen.pop()[:3], ('POST', '/routing/api/v1/routes/directions', b'{"stops":[]}'))

    def test_nothing_outside_the_published_paths_reaches_the_stack(self):
        self.marker.touch()
        other = release.BASE+'v1/sets/'+'0'*64+'/search/search?q=a'
        for path in (other, release.SET+'search/search/private', release.SET+'postal/1234567', release.SET+'graph/capabilities/x', release.SET+'search/../areas', release.SET+'search/resources?q=a', release.SET+'postal/12345', release.SET+'graph/matrix',
                     release.SET+'graph/directions', release.SET+'tiles/0/0/0.mvt', '/api/v1/areas'):
            self.assertEqual(self.ask(path)[0], 404, path)
        self.assertEqual(self.ask(release.SET+'search/search', 'POST', b'{}')[0], 404)
        self.assertEqual(self.ask(release.SET+'graph/directions', 'POST', b'x'*(release.BODY_LIMIT+1))[0], 413)
        self.assertEqual(self.seen, [])


class StackCallers(unittest.TestCase):
    def test_every_caller_gives_the_local_stack_all_the_arguments_it_reads(self):
        """isolated_stack.py once missed two new ones, and no recovery drill could start."""
        root = Path(__file__).resolve().parents[2]
        up = next(n for n in ast.parse((root/'scripts/dev/local_identity_stack.py').read_text()).body if isinstance(n, ast.FunctionDef) and n.name == 'up')
        needed = {n.attr for n in ast.walk(up) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'args'}
        self.assertIn('identity_jar', needed)
        callers = 0
        for path in sorted((root/'scripts').rglob('*.py')):
            for call in ast.walk(ast.parse(path.read_text())):
                if isinstance(call, ast.Call) and ast.unparse(call.func) == 'stack.up':
                    callers += 1
                    given = {k.arg for k in call.args[0].keywords}
                    self.assertEqual(needed - given, set(), path.name)
        self.assertEqual(callers, 2)


if __name__ == '__main__':
    unittest.main()

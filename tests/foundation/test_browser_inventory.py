"""Independent planned identities and terminal outcomes, no browser execution."""
import copy
import importlib.util
from pathlib import Path
import unittest
import tempfile

spec = importlib.util.spec_from_file_location('browser_inventory', Path(__file__).resolve().parents[2]/'scripts/testing/browser_inventory.py')
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)


def report():
    return {'suites': [{'specs': [{'file': 'owned.spec.ts', 'id': 'case-1', 'tests': [
        {'projectName': project, 'expectedStatus': 'passed', 'status': 'expected',
         'results': [{'status': 'passed', 'retry': 0, 'errors': []}]}
        for project in ['chromium-desktop', 'webkit-ios-emulated']]}]}], 'errors': []}


class BrowserInventory(unittest.TestCase):
    def test_session_runner_freezes_inputs_before_the_run(self):
        spec=importlib.util.spec_from_file_location('session_runner',Path(__file__).resolve().parents[2]/'scripts/e2e/maps_session.py')
        runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
        with tempfile.TemporaryDirectory(prefix='maps-input-contract-') as directory:
            root=Path(directory);source=root/'owned.ts';source.write_text('before')
            original=runner.fingerprint([source],root)
            self.assertFalse(runner.inputs_changed(original,root))
            source.write_text('changed while running')
            self.assertTrue(runner.inputs_changed(original,root))
            source.unlink()
            self.assertTrue(runner.inputs_changed(original,root))

    def test_live_stack_fixture_bytes_are_frozen(self):
        spec=importlib.util.spec_from_file_location('live_fixture_runner',Path(__file__).resolve().parents[2]/'scripts/e2e/maps_session.py')
        runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
        names=['tests/fixtures/areas/repair-consent.json',*[f'tests/fixtures/local-stack/postal/{role}.json' for role in ['directory','boundaries','coverage']],'.tools/local-identity/private/java-adapter.json','.tools/local-identity/private/areas-config.json','tests/fixtures/discovery/owned.osm','.tools/local-identity/discovery/discovery.json','.tools/local-identity/discovery/candidate/manifest.json','tests/fixtures/local-stack/road-catalog-input.json','.tools/local-identity/private/routing-config.json','.tools/local-identity/routing-graph/manifest.json','.tools/local-identity/routing-fixture/inputs/directions.json','.tools/local-identity/routing-fixture/inputs/analysis-dem.json','deploy/compose.local-analyses.json',*[f'.tools/local-identity/private/terrain/{name}' for name in ['config.json','manifest.json','raster.f32']]]
        names += ['examples/public-map-client/'+name for name in ['index.html','main.ts','style.css','style.d.ts','tsconfig.json']]
        names += ['tests/e2e/independent-vite.config.ts','tests/fixtures/basemap/oracle.json','tests/fixtures/local-stack/private-overlay-procedures.json','.tools/local-identity/public-maps/snapshot/basemap.mbtiles','.tools/local-identity/public-maps/snapshot/manifest.json']
        with tempfile.TemporaryDirectory() as raw:
            root=Path(raw)
            for name in names:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('{}')
            frozen=runner.fingerprint(runner.live_fixture_inputs(root),root)
            self.assertEqual(set(frozen),set(names),'Live fixture/config bytes omitted from frozen browser inputs')
            (root/names[1]).write_text('{"changed":true}')
            self.assertTrue(runner.inputs_changed(frozen,root),'Changed postal fixture escaped input drift guard')
            (root/names[-1]).unlink()
            self.assertTrue(runner.inputs_changed(frozen,root))
            with self.assertRaises(ValueError):runner.live_fixture_inputs(root)

    def test_country_routing_expectation_follows_the_runtime_configuration(self):
        spec = importlib.util.spec_from_file_location('regional_verify_scope', Path(__file__).resolve().parents[2]/'scripts/regional/verify.py')
        runner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(runner)
        for config in [{}, {'regional': None}, {'regional': {}}, {'regional': {'country_routing': None}}, {'regional': {'country_routing': {}}}]:
            self.assertEqual(runner.browser_country_routing(config), '0')
        self.assertEqual(runner.browser_country_routing({'regional': {'country_routing': {'directory': '/owned/verified-country'}}}), '1')

    def test_complete_order_independent_project_inventory(self):
        planned = report()
        actual = copy.deepcopy(planned)
        actual['suites'][0]['specs'][0]['tests'].reverse()
        self.assertEqual(inventory.verify(planned, actual), 2)

    def test_missing_extra_duplicate_and_empty_are_not_complete(self):
        for mutate in [lambda d: d.update(suites=[]),
                       lambda d: d['suites'][0]['specs'][0]['tests'].pop(),
                       lambda d: d['suites'][0]['specs'].append(copy.deepcopy(d['suites'][0]['specs'][0])),
                       lambda d: d['suites'][0]['specs'][0].update(id='different'),
                       lambda d: d['suites'][0]['specs'][0]['tests'][0].update(projectName='other')]:
            actual = report()
            mutate(actual)
            with self.assertRaises(ValueError):
                inventory.verify(report(), actual)

    def test_skip_retry_failure_and_discovery_errors_remain_failures(self):
        for mutate in [lambda t: t.update(expectedStatus='failed'),
                       lambda t: t.update(status='skipped'),
                       lambda t: t.update(results=[]),
                       lambda t: t['results'][0].update(retry=1),
                       lambda t: t['results'][0].update(status='timedOut'),
                       lambda t: t['results'][0].update(errors=[{'message': 'owned failure'}])]:
            actual = report()
            mutate(actual['suites'][0]['specs'][0]['tests'][0])
            with self.assertRaises(ValueError):
                inventory.verify(report(), actual)
        with self.assertRaises(ValueError):
            inventory.verify({**report(), 'errors': ['owned discovery refusal']}, report())

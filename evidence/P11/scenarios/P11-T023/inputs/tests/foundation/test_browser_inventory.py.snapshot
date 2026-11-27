"""Independent planned identities and terminal outcomes, no browser execution."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('browser_inventory', Path(__file__).resolve().parents[2]/'scripts/testing/browser_inventory.py')
inventory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(inventory)


def report():
    return {'suites': [{'specs': [{'file': 'owned.spec.ts', 'id': 'case-1', 'tests': [
        {'projectName': project, 'expectedStatus': 'passed', 'status': 'expected',
         'results': [{'status': 'passed', 'retry': 0, 'errors': []}]}
        for project in ['chromium-desktop', 'webkit-ios-emulated']]}]}], 'errors': []}


class BrowserInventory(unittest.TestCase):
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

"""Staging browser runner (scripts/e2e/staging.py): pinned browsers, recorded inputs and a pass that needs Playwright's
own counts."""
import importlib.util
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('staging_e2e', ROOT/'scripts/e2e/staging.py')
staging = importlib.util.module_from_spec(spec)
spec.loader.exec_module(staging)


class Outcome(unittest.TestCase):
    def test_only_tests_that_ran_and_all_passed_count(self):
        self.assertEqual(staging.outcome({'stats': {'expected': 2}}), (True, dict(expected=2, unexpected=0, flaky=0, skipped=0)))
        for stats in ({'expected': 0}, {'expected': 1, 'unexpected': 1}, {'expected': 1, 'flaky': 1}, {'expected': 1, 'skipped': 1}, {}):
            self.assertFalse(staging.outcome({'stats': stats})[0], stats)


class Runner(unittest.TestCase):
    def test_command_uses_the_staging_config_and_selected_projects(self):
        argv = staging.command(['chromium-desktop'])
        self.assertEqual(argv[-4:], ['--config', str(ROOT/'tests/e2e/staging.config.ts'), '--project', 'chromium-desktop'])
        self.assertTrue(argv[1].endswith('tests/e2e/node_modules/@playwright/test/cli.js'))
        self.assertEqual(staging.command(['webkit-desktop'], 'one café')[-4:], ['--project', 'webkit-desktop', '--grep', 'one café'])

    def test_inputs_cover_the_runner_configs_and_every_staging_spec(self):
        recorded = staging.inputs()
        for name in ('scripts/e2e/staging.py', 'tests/e2e/staging.config.ts', 'tests/e2e/playwright.config.ts',
                     'tests/e2e/package-lock.json', 'tests/e2e/staging/place.spec.ts', 'tests/e2e/staging/route.spec.ts'):
            self.assertIn(name, recorded)

    def test_a_run_passes_only_with_exit_zero_and_passing_counts(self):
        def fake(argv, cwd, env, capture_output, timeout):
            run = Path(env['MAPS_E2E_RUN_DIR'])
            (run/'playwright.json').write_text(json.dumps({'stats': stats}))
            self.assertEqual(env['MAPS_STAGING_ORIGIN'], 'https://maps.example.in')
            self.assertTrue(env['PLAYWRIGHT_BROWSERS_PATH'].endswith('.tools/playwright-browsers'))
            return mock.Mock(returncode=code, stdout=b'', stderr=b'')
        import tempfile
        for stats, code, want in (({'expected': 2}, 0, 0), ({'expected': 1, 'unexpected': 1}, 1, 2), ({'expected': 2}, 1, 2), ({'skipped': 2}, 0, 2)):
            with tempfile.TemporaryDirectory() as folder, mock.patch.object(staging, 'RUNS', Path(folder)), \
                    mock.patch.object(staging.subprocess, 'run', side_effect=fake), mock.patch('builtins.print'), \
                    mock.patch.object(staging, 'browser_package', return_value=('1.64.1', {})):  # CI has no tests/e2e/node_modules
                self.assertEqual(staging.main(['--origin', 'https://maps.example.in']), want)
                report = json.loads(next(Path(folder).glob('*/report.json')).read_text())
                self.assertEqual(report['passed'], want == 0)
                self.assertIn('tests/e2e/staging/route.spec.ts', report['inputs_sha256'])

    def test_an_origin_that_is_not_bare_https_is_refused(self):
        for origin in ('http://maps.example.in', 'https://maps.example.in/path', 'https://user@maps.example.in'):
            with self.assertRaises(SystemExit):
                staging.main(['--origin', origin])


if __name__ == '__main__':
    unittest.main()

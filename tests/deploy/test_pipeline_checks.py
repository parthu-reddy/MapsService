"""scripts/testing/pipeline_checks.py over temporary receipts and the recorded GitHub responses. No network and no
evidence tree are needed."""
import contextlib
import importlib.util
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


checks = load('pipeline_checks', ROOT/'scripts/testing/pipeline_checks.py')
recorded_tests = load('recorded_report_tests', HERE/'test_pipeline_report.py')
report = checks.report
import ship  # noqa: E402  (pipeline_checks put scripts/deploy on the path)

COMMIT = recorded_tests.HEAD
CHECKS, PUBLISH = recorded_tests.CHECKS, recorded_tests.PUBLISH
STAGES = ['fetch', 'foundation_run', 'foundation', 'dispatch', 'publish', 'fetch_pins', 'supply_chain_scan',
          'fast_forward', 'deploy', 'capabilities']
SKIP_STAGES = ['fetch', 'foundation_run', 'foundation', 'fast_forward', 'deploy', 'capabilities']


class GitHub(recorded_tests.GitHub):
    """Also answers the two questions only the checks ask: a run and its jobs, latest attempt."""

    def __init__(self):
        super().__init__(
            checks=[recorded_tests.row(CHECKS, '2026-12-22T09:16:16Z', ['clean_checks'])],
            publish=[recorded_tests.row(PUBLISH, '2026-12-22T09:26:55Z', ['clean_publish'])])
        self.raw, self.down = {}, False
        for run_id, name in ((CHECKS, 'clean_checks'), (PUBLISH, 'clean_publish')):
            held = recorded_tests.recorded(name)
            held['run']['run_attempt'] = 1
            self.raw[run_id] = held

    def __call__(self, argv):
        if self.down:
            raise report.Unknown('gh_unavailable')
        if argv[0] == 'api':
            parts = argv[1].split('?')[0].split('/')[3:]
            if parts[:2] == ['actions', 'runs'] and 'attempts' not in parts:
                return json.dumps(self.raw[int(parts[2])]['jobs' if parts[-1] == 'jobs' else 'run'])
        return super().__call__(argv)


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        self.evidence = self.tmp/'evidence/deploy/oracle-staging'
        (self.evidence/'stack').mkdir(parents=True)
        (self.evidence/'ship').mkdir()
        self.github = GitHub()

    def ship(self, names=STAGES, finished='20261222T093800Z', started='20261222T091600Z', **changes):
        run_ids = {'foundation': CHECKS, 'publish': PUBLISH}
        document = dict(schema_version=1, kind='ship', started=started, finished=finished, elapsed_ms=1320000,
                        commit=COMMIT, skip_publish=False, passed=True, error_kind=None,
                        stages=[dict(name=n, elapsed_ms=1000, run_id=run_ids.get(n), error_kind=None) for n in names])
        document.update(changes)
        path = self.evidence/f'ship/{finished}-ship.json'
        path.write_text(json.dumps(document))
        return path

    def deploy(self, finished='20261222T093738Z', started='20261222T093158Z', **changes):
        document = dict(schema_version=1, kind='deploy', pins_sha256='new', started=started, passed=True,
                        elapsed_ms=340000, stage_ms={'pull': 100000, 'up': 230000})
        document.update(changes)
        path = self.evidence/f'stack/{finished}-deploy.json'
        path.write_text(json.dumps(document))
        return path

    def context(self, *argv, **options):
        import argparse
        parser = argparse.ArgumentParser()
        checks.phase1_arguments(parser)
        args = parser.parse_args(['--evidence', str(self.evidence), '--tree', str(self.tmp), *argv])
        return checks.Context(args, ask=self.github, **options)

    def judge(self, check, *argv, **options):
        return checks.run_check(check, self.context(*argv, **options))

    def refuses(self, check, text, *argv, **options):
        ok, reason = self.judge(check, *argv, **options)
        self.assertFalse(ok, reason)
        self.assertIn(text, reason)
        return reason

    def passes(self, check, *argv, **options):
        ok, reason = self.judge(check, *argv, **options)
        self.assertTrue(ok, reason)
        return reason


class Stages(unittest.TestCase):
    """The list the check expects is what ship() really runs."""
    SOURCE = (ROOT/'scripts/deploy/ship.py').read_text()

    def recorded(self, skip_publish):
        """The receipt stages of a real ship() with everything outside it faked."""
        receipt = ship.Receipt(skip_publish)
        with mock.patch.object(ship, 'run', return_value=''), \
                mock.patch.object(ship.subprocess, 'run', return_value=ship.subprocess.CompletedProcess([], 0)), \
                mock.patch.object(ship, 'full_sha', side_effect=['a' * 40, 'b' * 40]), \
                mock.patch.object(ship, 'tested_base', return_value='c' * 40), \
                mock.patch.object(ship, 'ensure_foundation', return_value='existing'), \
                mock.patch.object(ship, 'wait', return_value=7), \
                mock.patch.object(ship, 'capabilities', return_value={}), \
                contextlib.redirect_stderr(io.StringIO()):
            ship.ship(skip_publish, receipt)
        return [(s['name'], s['run_id'] is not None) for s in receipt.stages]

    def test_the_expected_stages_are_the_ones_ship_runs_in_each_mode(self):
        for skip_publish in (False, True):
            self.assertEqual(checks.ship_stages(self.SOURCE, skip_publish), self.recorded(skip_publish))
        self.assertEqual([n for n, _ in checks.ship_stages(self.SOURCE, False)], STAGES)
        self.assertEqual([n for n, _ in checks.ship_stages(self.SOURCE, True)], SKIP_STAGES)

    def test_a_new_stage_in_ship_is_expected_at_once(self):
        changed = self.SOURCE.replace("    stage(receipt, 'deploy', deploy)\n",
                                      "    stage(receipt, 'preflight', deploy)\n    stage(receipt, 'deploy', deploy)\n")
        self.assertIn(('preflight', False), checks.ship_stages(changed, True))

    def test_a_shape_that_cannot_be_read_refuses(self):
        line = "    stage(receipt, 'deploy', deploy)\n"
        for body in ("    if extra:\n        stage(receipt, 'deploy', deploy)\n",
                     "    for name in ('a',):\n        stage(receipt, name, deploy)\n",
                     "    stage(receipt, NAME, deploy)\n",
                     "    value = skip_publish or stage(receipt, 'deploy', deploy)\n"):
            with self.subTest(body=body), self.assertRaises(checks.Fail):
                checks.ship_stages(self.SOURCE.replace(line, body), False)


class ShipReceipt(Case):
    check = staticmethod(checks.ship_receipt_complete)

    def test_a_complete_receipt_passes_in_both_modes(self):
        self.ship()
        self.assertIn('all 10 stages', self.passes(self.check))
        path = self.ship(SKIP_STAGES, skip_publish=True)
        self.assertIn('all 6 stages', self.passes(self.check, '--ship', str(path)))

    def test_a_missing_stage_is_refused(self):
        self.ship([n for n in STAGES if n != 'fetch_pins'])
        self.refuses(self.check, 'missing [fetch_pins]')

    def test_no_stages_are_refused(self):
        self.ship([])
        self.refuses(self.check, '0 recorded')

    def test_a_missing_run_id_is_refused(self):
        path = self.ship()
        document = json.loads(path.read_text())
        document['stages'][4]['run_id'] = None
        path.write_text(json.dumps(document))
        self.refuses(self.check, 'stage publish has no run ID')

    def test_a_stage_without_seconds_makes_the_receipt_unreadable(self):
        path = self.ship()
        document = json.loads(path.read_text())
        del document['stages'][0]['elapsed_ms']
        path.write_text(json.dumps(document))
        self.refuses(self.check, 'unreadable')

    def test_the_default_is_the_newest_passed_publishing_ship(self):
        self.ship()
        self.ship([], finished='20261222T100000Z', passed=False, error_kind='x')
        self.ship(SKIP_STAGES, finished='20261222T110000Z', skip_publish=True)
        self.assertIn('all 10 stages', self.passes(self.check))
        (self.evidence/'ship/20261222T120000Z-ship.json').write_text('{')
        self.refuses(self.check, 'unreadable')

    def test_no_receipt_and_a_failed_one_are_refused(self):
        self.refuses(self.check, 'no ship receipt')
        path = self.ship(passed=False)
        self.refuses(self.check, 'no passed publishing ship receipt')
        self.refuses(self.check, 'did not pass', '--ship', str(path))

    def test_a_stage_name_from_a_receipt_is_not_printed(self):
        self.ship([*STAGES, '10.0.0.1'])
        self.assertNotIn('10.0.0.1', self.refuses(self.check, '1 unknown'))


class DeployTime(Case):
    check = staticmethod(checks.deploy_time_explained)

    def against(self, parts, elapsed=100000):
        self.ship()
        self.deploy(elapsed_ms=elapsed, stage_ms=parts)

    def test_from_95_to_100_percent_passes(self):
        for total in (95000, 100000):
            self.against({'up': total})
            self.passes(self.check)

    def test_unexplained_time_is_refused(self):
        self.against({'up': 94999})
        self.refuses(self.check, 'under 95%')

    def test_more_than_the_whole_is_refused(self):
        self.against({'up': 60000, 'pull': 40001})
        self.refuses(self.check, 'more than the whole')

    def test_empty_negative_or_absent_times_are_refused(self):
        for parts in ({}, {'up': 110000, 'pull': -10000}):
            self.against(parts)
            self.refuses(self.check, 'no usable stage_ms')
        self.against({'up': 1}, elapsed=None)
        self.refuses(self.check, 'no elapsed_ms')

    def test_a_ship_without_its_deploy_is_refused(self):
        self.ship()
        self.refuses(self.check, '0 passed deploy receipts')
        self.deploy(started='20261222T080000Z', finished='20261222T080500Z')
        self.deploy(passed=False)
        self.refuses(self.check, '0 passed deploy receipts')

    def test_a_named_deploy_must_belong_to_the_ship(self):
        self.ship()
        other = self.deploy(started='20261222T080000Z', finished='20261222T080500Z')
        self.refuses(self.check, 'does not belong', '--deploy', str(other))


class MatchesGitHub(Case):
    check = staticmethod(checks.report_matches_github)

    def setUp(self):
        super().setUp()
        self.ship()
        self.deploy()

    def test_the_report_agrees_with_the_raw_times(self):
        self.assertEqual(self.passes(self.check), 'checks 623 s, publish 296 s equal GitHub')

    def test_a_different_run_time_is_refused(self):
        self.github.raw[PUBLISH]['run']['updated_at'] = '2026-12-22T09:31:52Z'
        self.refuses(self.check, 'publish: report says 296 s')

    def test_a_different_job_time_is_refused(self):
        self.github.raw[CHECKS]['jobs']['jobs'][0]['completed_at'] = '2026-12-22T09:26:39Z'
        self.refuses(self.check, 'job times')

    def test_github_being_unavailable_is_refused(self):
        self.github.down = True
        self.refuses(self.check, 'gh_unavailable')

    def test_a_question_github_does_not_answer_is_refused(self):
        self.github.raw[CHECKS] = {'run': {}, 'jobs': {}}
        self.refuses(self.check, 'could not be checked')

    def test_a_missing_run_id_is_refused(self):
        self.ship([n for n in STAGES if n != 'publish'])
        self.refuses(self.check, 'no run ID for publish')

    def test_a_ship_without_a_deploy_is_refused(self):
        next((self.evidence/'stack').iterdir()).unlink()
        self.refuses(self.check, 'no deployed ship')


class Failures(Case):
    check = staticmethod(checks.failures_are_counted)

    def test_the_recorded_runs_are_counted_exactly(self):
        self.assertIn('3 refused and 1 failed', self.passes(self.check))

    def test_a_wrong_count_is_refused(self):
        folder = self.tmp/'fixtures'
        shutil.copytree(checks.FIXTURES, folder)
        held = json.loads((folder/'refused_checks.json').read_text())
        held['jobs']['jobs'][0].update(runner_id=7, steps=[dict(
            number=3, name='gate', conclusion='failure', started_at='2026-12-22T05:50:27Z')])
        (folder/'refused_checks.json').write_text(json.dumps(held))
        self.refuses(self.check, '2 failed', fixtures=folder)


class Listed(Case):
    check = staticmethod(checks.receipts_listed)

    def setUp(self):
        super().setUp()
        for name, body in ((report.LEDGER, dict(rows=[])), (report.STATE, dict(work_packages={}, scenarios={})),
                           ('evidence/P1/W/manifest.json', dict(inputs_sha256={'scripts/dev/ci.py': 'x'}))):
            (self.tmp/name).parent.mkdir(parents=True, exist_ok=True)
            (self.tmp/name).write_text(json.dumps(body))
        self.held = self.tmp/report.RECEIPTS_FILE
        self.held.parent.mkdir(parents=True)
        self.held.write_text(report.receipts_text(report.scan_receipts(self.tmp, self.tmp)))

    def test_a_current_list_passes(self):
        self.assertIn('1 manifests', self.passes(self.check, root=self.tmp))

    def test_a_stale_list_is_refused(self):
        self.held.write_text(self.held.read_text().replace('P1/W', 'P1/V'))
        self.refuses(self.check, 'differs', root=self.tmp)

    def test_a_missing_list_or_tree_is_refused(self):
        self.held.unlink()
        self.refuses(self.check, 'missing', root=self.tmp)
        self.refuses(self.check, 'evidence tree absent', '--tree', str(self.tmp/'absent'), root=self.tmp)


class Command(Case):
    def run_main(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = checks.main(['phase1', '--evidence', str(self.evidence), '--tree', str(self.tmp)], ask=self.github,
                               root=self.tmp, cache=None)
        return code, out.getvalue().splitlines()

    def test_every_check_is_reported_and_one_failure_fails_the_command(self):
        code, lines = self.run_main()
        self.assertEqual(code, 1)
        self.assertEqual([line.split(':')[0] for line in lines], [
            'FAIL ship_receipt_complete', 'FAIL deploy_time_explained', 'FAIL report_matches_github',
            'PASS failures_are_counted', 'FAIL receipts_listed'])
        self.assertEqual(self.github.calls, [])

    def test_exit_zero_only_when_all_pass(self):
        self.ship()
        self.deploy(public_origin='https://host.example')
        for name, body in ((report.LEDGER, dict(rows=[])), (report.STATE, dict(work_packages={}, scenarios={}))):
            (self.tmp/name).parent.mkdir(parents=True, exist_ok=True)
            (self.tmp/name).write_text(json.dumps(body))
        (self.tmp/report.RECEIPTS_FILE).parent.mkdir(parents=True)
        (self.tmp/report.RECEIPTS_FILE).write_text(report.receipts_text(report.scan_receipts(self.tmp, self.tmp)))
        code, lines = self.run_main()
        self.assertEqual(code, 0, lines)
        self.assertEqual(len(lines), 5)
        self.assertNotIn('host.example', '\n'.join(lines))


if __name__ == '__main__':
    unittest.main()

"""scripts/testing/pipeline_checks.py over temporary receipts, the recorded GitHub responses and job logs built here. No
network and no evidence tree are needed."""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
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
STAGES = ['fetch', 'plan', 'preflight', 'dispatch', 'publish', 'web_build', 'fetch_pins', 'fast_forward', 'deploy', 'capabilities']
SKIP_STAGES = ['fetch', 'plan', 'preflight', 'foundation', 'fast_forward', 'deploy', 'capabilities']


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

    def inside_the_publish_run(self):
        """No foundation-checks run: the publish run lists the checks as its own jobs."""
        listed, attempts = recorded_tests.published_with_checks()
        held = attempts[0]
        held['run']['run_attempt'] = 1
        self.github.lists = {'foundation.yml': [], 'publish-images.yml': [listed]}
        self.github.attempts = {(listed['databaseId'], 1): held}
        self.github.raw = {listed['databaseId']: held}
        self.ship(finished='20261223T101000Z', started='20261223T095900Z', stages=[
            dict(name=n, elapsed_ms=1000, run_id=listed['databaseId'] if n == 'publish' else None, error_kind=None)
            for n in STAGES])
        self.deploy(finished='20261223T100900Z', started='20261223T100352Z')
        return held


class Stages(unittest.TestCase):
    """The list the check expects is what ship() really runs."""
    SOURCE = (ROOT/'scripts/deploy/ship.py').read_text()

    def recorded(self, skip_publish):
        """The receipt stages of a real ship() with everything outside it faked."""
        receipt = ship.Receipt(skip_publish)
        with mock.patch.object(ship, 'run', return_value=''), \
                mock.patch.object(ship.preflight, 'preflight', return_value=True), \
                mock.patch.object(ship, 'stale_pins', return_value=[]), \
                mock.patch.object(ship, 'nothing_to_ship', return_value=None), \
                mock.patch.object(ship, 'refuse_measurement'), \
                mock.patch.object(ship.subprocess, 'run', return_value=ship.subprocess.CompletedProcess([], 0)), \
                mock.patch.object(ship, 'full_sha', side_effect=['a' * 40, 'b' * 40]), \
                mock.patch.object(ship, 'tested_base', return_value='c' * 40), \
                mock.patch.object(ship, 'proven_checks', return_value=7), \
                mock.patch.object(ship, 'dispatch', return_value=7), \
                mock.patch.object(ship, 'follow', return_value=7), \
                mock.patch.object(ship.subprocess, 'Popen', **{'return_value.wait.return_value': 0,
                                                               'return_value.poll.return_value': 0,
                                                               'return_value.returncode': 0}), \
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
                                      "    stage(receipt, 'smoke', deploy)\n    stage(receipt, 'deploy', deploy)\n")
        self.assertIn(('smoke', False), checks.ship_stages(changed, True))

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
        self.assertIn('all 7 stages', self.passes(self.check, '--ship', str(path)))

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
        ended = self.ship(['fetch', 'plan'], finished='20261222T113000Z', nothing_to_ship=True)
        self.assertIn('all 10 stages', self.passes(self.check))
        self.refuses(self.check, 'had nothing to ship', '--ship', str(ended))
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

    def test_a_ship_whose_publish_run_held_no_checks_is_refused(self):
        self.refuses(self.check, 'holds no checks that passed')

    def test_checks_inside_the_publish_run_agree(self):
        self.inside_the_publish_run()
        self.assertEqual(self.passes(self.check), 'checks 209 s, pins 225 s, publish 302 s equal GitHub')

    def test_a_checks_run_started_by_hand_beside_the_ship_changes_nothing(self):
        self.inside_the_publish_run()
        self.github.lists['foundation.yml'] = [recorded_tests.row(CHECKS, '2026-12-23T09:59:30Z', ['clean_checks'])[0]]
        self.github.attempts[(CHECKS, 1)] = recorded_tests.recorded('clean_checks')
        self.assertEqual(self.passes(self.check), 'checks 209 s, pins 225 s, publish 302 s equal GitHub')

    def test_another_time_of_a_job_inside_the_publish_run_is_refused(self):
        for name, text in (('pins', 'job times'), ('checks / verify', 'job times'), ('checks / go', 'job times')):
            with self.subTest(name):
                self.github = GitHub()
                held = self.inside_the_publish_run()
                told = json.loads(json.dumps(held))
                next(j for j in told['jobs']['jobs'] if j['name'] == name)['completed_at'] = '2026-12-23T10:04:00Z'
                self.github.raw = {recorded_tests.PARALLEL: told}
                self.refuses(self.check, text)

    def test_a_ship_without_a_publish_rests_on_a_publish_or_a_checks_run(self):
        self.ship(SKIP_STAGES, skip_publish=True)
        path = self.evidence/'ship/20261222T093800Z-ship.json'
        self.assertEqual(self.passes(self.check, '--ship', str(path)),
                         'checks 623 s equal GitHub (no publish in this ship)')
        self.github = GitHub()
        self.inside_the_publish_run()
        path = self.ship(SKIP_STAGES, finished='20261223T101000Z', started='20261223T095900Z', skip_publish=True, stages=[
            dict(name='foundation', elapsed_ms=1000, run_id=recorded_tests.PARALLEL, error_kind=None)])
        self.assertEqual(self.passes(self.check, '--ship', str(path)),
                         'checks 209 s equal GitHub (no publish in this ship)')

    def test_a_different_run_time_is_refused(self):
        self.github.raw[PUBLISH]['run']['updated_at'] = '2026-12-22T09:31:52Z'
        self.refuses(self.check, 'publish: report says 296 s')

    def test_a_different_job_time_is_refused(self):
        self.github.raw[PUBLISH]['jobs']['jobs'][0]['completed_at'] = '2026-12-22T09:26:39Z'
        self.refuses(self.check, 'job times')

    def test_github_being_unavailable_is_refused(self):
        self.github.down = True
        self.refuses(self.check, 'gh_unavailable')

    def test_a_question_github_does_not_answer_is_refused(self):
        self.github.raw[PUBLISH] = {'run': {}, 'jobs': {}}
        self.refuses(self.check, 'could not be checked')

    def test_a_missing_run_id_is_refused(self):
        self.ship([n for n in STAGES if n != 'publish'])
        self.refuses(self.check, 'no run ID for publish')
        self.github.raw[PUBLISH]['jobs']['jobs'][2]['conclusion'] = 'skipped'
        self.ship()
        self.refuses(self.check, 'no successful pins job')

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
        self.inside_the_publish_run()
        self.deploy(finished='20261223T100900Z', started='20261223T100352Z', public_origin='https://host.example')
        for name, body in ((report.LEDGER, dict(rows=[])), (report.STATE, dict(work_packages={}, scenarios={}))):
            (self.tmp/name).parent.mkdir(parents=True, exist_ok=True)
            (self.tmp/name).write_text(json.dumps(body))
        (self.tmp/report.RECEIPTS_FILE).parent.mkdir(parents=True)
        (self.tmp/report.RECEIPTS_FILE).write_text(report.receipts_text(report.scan_receipts(self.tmp, self.tmp)))
        code, lines = self.run_main()
        self.assertEqual(code, 0, lines)
        self.assertEqual(len(lines), 5)
        self.assertNotIn('host.example', '\n'.join(lines))


# ---------------------------------------------------------------- phase 2

RUN, SECOND = 101, 102
HEAD = 'a' * 40
PLAN2 = 'docs/implementation-plan/FasterPipeline/Phase2_FastChecks'
FAKE_CI = """STAGES=('foundation','maintenance','deploy','performance','map-contracts','go-race','performance-node-1')
UNITTEST_STAGES=STAGES[:4]
TIMED_NODE_STAGES=('map-contracts','performance-node-1')
"""
# A test made in a loop, on the line under it, and a plain one; both moved from the file tests-before.json names.
MAP_SOURCE = """import {test} from 'node:test';
test('one',()=>{});
for(const n of [1,2])
  test(`loop ${n}`,()=>{});
"""
LOAD_SOURCE = "import {test} from 'node:test';\ntest('two',()=>{});\n"
MAP, LOAD = 'tests/map/a.test.mjs', 'tests/performance/b.test.mjs'
SUITES = checks.inventory.PYTHON_SUITES


def only(suite):
    return f'test_{suite}.T.test_a'


def python_line(stage, *tests, skipped=()):
    return dict(stage=stage, test_seconds={test: 0.1 for test in tests}, fixture_seconds={}, skipped=list(skipped))


def node_line(stage, file, *lines, skipped=()):
    return dict(stage=stage, test_seconds=[[file, line, 0.1] for line in lines], file_seconds={},
                skipped=[[file, line] for line in skipped])


class Hosted(unittest.TestCase):
    """A small checkout, its recorded tests and a GitHub whose job logs are built from them."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()/'checkout'
        self.source = self.root.parent/'commit'
        self.write(self.root/'scripts/dev/ci.py', FAKE_CI)
        self.before = dict(
            python={suite: [only(suite)] for suite in SUITES}, go_stages=['go-race'],
            node={'tests/map/old.test.mjs': ['loop 1', 'loop 2', 'one'], LOAD: ['two']},
            skipped={**{suite: [] for suite in SUITES}, 'foundation': [only('foundation')], 'node': []})
        self.write(self.source/MAP, MAP_SOURCE)
        self.write(self.source/LOAD, LOAD_SOURCE)
        for suite in SUITES:
            self.write(self.source/f'tests/{suite}/test_{suite}.py',
                       'import unittest\nclass T(unittest.TestCase):\n    def test_a(self):pass\n'
                       '    def test_new(self):pass\n')
        self.jobs = {
            'quick': [python_line(s, only(s)) for s in ('foundation', 'maintenance', 'deploy')] + [
                node_line('map-contracts', MAP, 2, 4, 4)],
            'go': [dict(stage='go-race')],
            'load': [python_line('performance', only('performance')), node_line('performance-node-1', LOAD, 2)],
            'verify': []}
        self.runs = {RUN: self.run_answer(10, 0), SECOND: self.run_answer(20, 10)}
        self.listed = [RUN, SECOND]
        self.no_logs = False

    def write(self, path, text):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def run_answer(self, minute, first_job):
        stamp = f'2026-12-23T10:{minute:02}'
        return dict(run=dict(status='completed', conclusion='success', head_sha=HEAD, run_attempt=1,
                             run_started_at=f'{stamp}:00Z'),
                    created=f'{stamp}:00Z', start=f'{stamp}:05Z', end=f'2026-12-23T10:{minute + 4:02}:05Z', offset=first_job)

    def records(self, job):
        """Each stage's lines as ci.py prints them: its times, then that it finished."""
        lines = ['2026-12-23T10:00:00.0000000Z ##[group]Run python3 scripts/dev/ci.py', '2026-12-23T10:00:01Z {not json']
        for record in self.jobs[job]:
            printed = [record] if 'test_seconds' in record else []
            printed.append(dict(stage=record['stage'], index=0, exit_code=record.get('exit_code', 0), timed_out=False))
            lines += ['2026-12-23T10:00:02Z ' + json.dumps(dict(operation='foundation_ci', **row)) for row in printed]
        return '\n'.join(lines) + '\n'

    def ask(self, argv):
        if argv[:2] == ['run', 'list']:
            return json.dumps([dict(databaseId=i, status='completed', conclusion='success', headSha=HEAD, attempt=1,
                                    createdAt=self.runs[i]['created'] if i in self.runs else i_created)
                               for i, i_created in ((entry, None) if isinstance(entry, int) else entry
                                                    for entry in self.listed)])
        parts = argv[1].split('?')[0].split('/')[3:]
        if parts[1] == 'jobs':
            if self.no_logs:
                raise report.Unknown('gh_failed')
            return self.records(list(self.jobs)[int(parts[2]) % 100])
        held = self.runs[int(parts[2])]
        if parts[-1] != 'jobs':
            return json.dumps(held['run'])
        return json.dumps(dict(jobs=[dict(id=held['offset'] * 100 + number, name=name, conclusion='success',
                                          started_at=held['end'] if name == 'verify' else held['start'],
                                          completed_at=held['end'] if name == 'verify' else held['start'])
                                     for number, name in enumerate(self.jobs)]))

    def exported(self, commit, folder):
        self.assertEqual(commit, HEAD)
        shutil.copytree(self.source, Path(folder)/'tree')
        return commit

    def judge(self, check, runs=(RUN,)):
        import argparse
        self.write(self.root/PLAN2/'tests-before.json', json.dumps(self.before))
        args = argparse.Namespace(run=list(runs), node_modules=None)
        with mock.patch.object(checks.inventory, 'exported', self.exported):
            return checks.run_check(check, checks.Context(args, ask=self.ask, root=self.root))

    def refuses(self, check, text, runs=(RUN,)):
        ok, reason = self.judge(check, runs)
        self.assertFalse(ok, reason)
        self.assertIn(text, reason)
        return reason

    def passes(self, check, runs=(RUN,)):
        ok, reason = self.judge(check, runs)
        self.assertTrue(ok, reason)
        return reason


class SameTests(Hosted):
    check = staticmethod(checks.same_tests)

    def test_every_recorded_test_ran_once_wherever_it_is_now(self):
        self.assertIn('4 Python and 4 Node tests; added since: 0 Python, 0 Node', self.passes(self.check))
        self.assertIn(f'run {SECOND}: 4 Python', self.passes(self.check, (RUN, SECOND)))

    def test_a_missing_python_test_is_refused(self):
        self.jobs['quick'][2] = python_line('deploy')
        self.refuses(self.check, f'1 recorded deploy tests did not run: {only("deploy")}')

    def test_a_removed_python_test_passes_only_when_its_named_replacements_ran(self):
        gone, new = 'test_deploy.T.test_gone', 'test_deploy.T.test_new'
        self.before['python']['deploy'].append(gone)
        self.before['replaced'] = {'deploy': {gone: [only('deploy'), new]}}
        self.refuses(self.check, f'1 recorded deploy tests did not run: {gone}')  # one of the two did not run
        self.jobs['quick'][2] = python_line('deploy', only('deploy'), new)
        self.assertIn('replaced: 1', self.passes(self.check))
        self.before['replaced'] = {'deploy': {gone: []}}
        self.refuses(self.check, f'1 recorded deploy tests did not run: {gone}')

    def test_a_test_still_in_the_source_cannot_be_called_replaced(self):
        new = 'test_deploy.T.test_new'
        self.before['python']['deploy'].append(new)
        self.before['replaced'] = {'deploy': {new: [only('deploy')]}}
        self.refuses(self.check, f'recorded as replaced, but still in the source: {new}')

    def test_a_missing_node_test_is_refused(self):
        self.before['node'][LOAD].append('gone')
        self.refuses(self.check, f'1 recorded Node tests did not run, from {LOAD}')

    def test_a_loop_line_must_run_as_often_as_the_source_makes_tests_there(self):
        self.jobs['quick'][3] = node_line('map-contracts', MAP, 2, 4)
        self.refuses(self.check, f'{MAP}:4 ran 1 tests and the source there makes 2')

    def test_a_line_without_a_test_in_that_commit_is_refused(self):
        self.jobs['load'][1] = node_line('performance-node-1', LOAD, 2, 3)
        self.refuses(self.check, f'{LOAD}:3 ran 1 tests and the source there makes 0')

    def test_tests_added_since_are_counted_only_when_the_commit_has_them(self):
        self.jobs['quick'][2] = python_line('deploy', only('deploy'), 'test_deploy.T.test_new')
        self.write(self.source/LOAD, LOAD_SOURCE + "test('three',()=>{});\n")
        self.jobs['load'][1] = node_line('performance-node-1', LOAD, 2, 3)
        self.assertIn('added since: 1 Python, 1 Node', self.passes(self.check))
        self.jobs['quick'][2] = python_line('deploy', only('deploy'), 'test_deploy.T.test_invented')
        self.refuses(self.check, 'not in the source of its commit: test_deploy.T.test_invented')

    def test_a_python_test_in_two_jobs_is_refused(self):
        self.jobs['go'].append(python_line('deploy', only('deploy')))
        reason = self.refuses(self.check, 'not finished with exit code 0 in exactly one job: deploy')
        self.assertNotIn('foundation', reason)
        self.jobs['go'].pop()
        self.jobs['load'].append(python_line('deploy', only('deploy')))
        self.jobs['quick'] = [r for r in self.jobs['quick'] if r['stage'] != 'deploy'] + [
            python_line('deploy', only('deploy'))]
        with mock.patch.object(Hosted, 'records', self.without_the_end_of('load', 'deploy')):
            self.refuses(self.check, f'in more than one job: {only("deploy")}')

    def without_the_end_of(self, job, stage):
        """records(), with the line saying `stage` finished left out of one job."""
        records = self.records
        return lambda _, name: '\n'.join(
            line for line in records(name).splitlines()
            if not (name == job and f'"stage": "{stage}", "index"' in line))

    def test_a_node_test_in_two_jobs_is_refused(self):
        self.jobs['go'].append(node_line('performance-node-1', LOAD, 2))
        with mock.patch.object(Hosted, 'records', self.without_the_end_of('go', 'performance-node-1')):
            self.refuses(self.check, f'in more than one job: {LOAD}:2')

    def test_a_stage_that_did_not_finish_in_exactly_one_job_is_refused(self):
        self.jobs['go'] = []
        self.refuses(self.check, 'exactly one job: go-race')
        self.jobs['go'] = [dict(stage='go-race', exit_code=1)]
        self.refuses(self.check, 'exactly one job: go-race')
        self.jobs['go'] = [dict(stage='go-race')]
        self.jobs['load'].append(dict(stage='go-race'))
        self.refuses(self.check, 'exactly one job: go-race')

    def test_a_recorded_go_stage_is_wanted_even_when_ci_dropped_it(self):
        self.before['go_stages'].append('go-vet')
        self.refuses(self.check, 'exactly one job: go-vet')

    def test_what_cannot_be_read_is_refused(self):
        self.no_logs = True
        self.refuses(self.check, 'gh_failed')
        self.no_logs = False
        self.runs[RUN]['run']['conclusion'] = 'failure'
        self.refuses(self.check, 'did not pass')
        self.runs[RUN]['run'].update(conclusion='success', head_sha='main')
        self.refuses(self.check, 'has no commit')
        self.refuses(self.check, 'one run ID', (RUN, SECOND, 3))
        self.refuses(self.check, 'one run ID', (RUN, RUN))
        del self.before['skipped']
        self.refuses(self.check, 'tests-before.json')

    def test_a_private_value_in_a_log_is_not_printed(self):
        self.jobs['quick'][2] = python_line('deploy', only('deploy'), 'host 10.0.0.1')
        self.assertNotIn('10.0.0.1', self.refuses(self.check, 'not a test id'))
        self.jobs['quick'][2] = python_line('deploy', only('deploy'))
        self.jobs['load'][1] = node_line('performance-node-1', '/home/10.0.0.1.mjs', 2)
        self.assertNotIn('10.0.0.1', self.refuses(self.check, 'no repository test'))

    def test_the_lines_the_real_reporter_records_are_the_lines_the_listing_gives(self):
        source = """import {test} from 'node:test';
test(
  'split over lines',
  ()=>{});
  test('indented', {timeout: 5000}, async()=>{});
for(const n of [1,2,3])test(`same line ${n}`,()=>{});
[4].forEach(n=>{
  test(`callback ${n}`,()=>{});
});
"""
        ci = load('ci_times', ROOT/'scripts/dev/ci.py')
        self.write(self.source/MAP, source)
        self.write(self.source/'scripts/dev/node_times_reporter.mjs',
                   (ROOT/'scripts/dev/node_times_reporter.mjs').read_text())
        done = checks.subprocess.run(ci.timed_node(self.source, 'map-contracts', '--test', MAP), cwd=self.source,
                                     capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        ran = sorted(row[1] for row in ci.node_times(self.source/'map-contracts-times.jsonl', self.source)['test_seconds'])
        self.assertEqual(ran, sorted(line for line, _ in checks.inventory.node_places(self.source, MAP)))
        self.assertEqual(len(ran), 6)


class NoNewSkips(Hosted):
    check = staticmethod(checks.no_new_skips)

    def test_recorded_skips_and_fewer_pass(self):
        self.assertIn('0 skipped', self.passes(self.check))
        self.jobs['quick'][0] = python_line('foundation', only('foundation'), skipped=[only('foundation')])
        self.assertIn('1 skipped', self.passes(self.check))

    def test_a_new_skip_is_refused_also_for_a_test_added_since(self):
        for test in (only('deploy'), 'test_deploy.T.test_new'):
            self.jobs['quick'][2] = python_line('deploy', only('deploy'), test, skipped=[test])
            self.refuses(self.check, f'deploy skips tests that ran before: {test}')

    def test_a_skip_recorded_for_another_suite_is_new(self):
        self.jobs['quick'][2] = python_line('deploy', only('deploy'), skipped=[only('foundation')])
        self.refuses(self.check, 'deploy skips')

    def test_a_skipped_node_test_is_refused(self):
        self.jobs['load'][1] = node_line('performance-node-1', LOAD, 2, skipped=[2])
        self.refuses(self.check, f'Node tests skip that ran before: {LOAD}:2')
        self.before['skipped']['node'] = ['two']
        self.passes(self.check)

    def test_a_stage_without_a_list_or_without_its_line_is_refused(self):
        del self.jobs['quick'][3]['skipped']
        self.refuses(self.check, 'map-contracts recorded no list')
        self.jobs['quick'][3] = dict(stage='map-contracts')
        self.refuses(self.check, 'map-contracts recorded no list')
        self.jobs['quick'][3] = node_line('map-contracts', MAP, 2)
        self.no_logs = True
        self.refuses(self.check, 'gh_failed')


class WithinBudget(Hosted):
    check = staticmethod(checks.within_budget)

    def test_two_consecutive_first_attempts_of_240_seconds_pass(self):
        self.assertIn('240 s and 240 s', self.passes(self.check, (RUN, SECOND)))

    def test_one_run_is_not_enough(self):
        self.refuses(self.check, 'needs two runs')

    def test_241_seconds_are_refused(self):
        self.runs[SECOND]['end'] = '2026-12-23T10:24:06Z'
        self.refuses(self.check, f'run {SECOND} took 241 s', (RUN, SECOND))

    def test_a_retried_or_failed_run_is_refused(self):
        self.runs[RUN]['run']['run_attempt'] = 2
        self.refuses(self.check, 'first attempt', (RUN, SECOND))
        self.runs[RUN]['run'].update(run_attempt=1, conclusion='cancelled')
        self.refuses(self.check, 'did not pass', (RUN, SECOND))

    def test_a_run_without_verify_is_refused(self):
        del self.jobs['verify']
        self.refuses(self.check, 'no successful verify job', (RUN, SECOND))

    def test_two_commits_are_refused(self):
        self.runs[SECOND]['run']['head_sha'] = 'b' * 40
        self.refuses(self.check, 'different commits', (RUN, SECOND))

    def test_a_run_between_them_is_refused_and_others_outside_are_not(self):
        self.listed += [(7, '2026-12-23T10:30:00Z'), (8, '2026-12-23T10:09:59Z')]
        self.passes(self.check, (RUN, SECOND))
        self.listed.append((9, '2026-12-23T10:15:00Z'))
        self.refuses(self.check, 'not consecutive: 1 other', (RUN, SECOND))

    def test_a_run_missing_from_the_list_is_refused(self):
        self.listed = [RUN]
        self.refuses(self.check, 'not both in the list', (RUN, SECOND))


class Repository(unittest.TestCase):
    """every_stage_once and verify_is_strict over this repository and over changed copies of it."""
    COPIED = ('scripts/dev/ci.py', 'scripts/lib/files.py', 'scripts/dev/owned_process.py', 'scripts/dev/verify_groups.py',
              '.github/workflows/foundation.yml')

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.copy = Path(folder.name)
        for name in self.COPIED:
            (self.copy/name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT/name, self.copy/name)

    def change(self, name, old, new):
        text = (ROOT/name).read_text()
        self.assertEqual(text.count(old), 1, old)
        (self.copy/name).write_text(text.replace(old, new))

    def refuses(self, check, text):
        ok, reason = checks.run_check(check, checks.Context(None, root=self.copy))
        self.assertFalse(ok, reason)
        self.assertIn(text, reason)

    def test_every_stage_is_in_one_group_and_has_a_job(self):
        ok, reason = checks.run_check(checks.every_stage_once, checks.Context(None))
        self.assertTrue(ok, reason)

    def test_verify_of_this_repository_is_strict(self):
        ok, reason = checks.run_check(checks.verify_is_strict, checks.Context(None))
        self.assertTrue(ok, reason)

    def test_a_stage_in_no_group_or_in_two_is_refused(self):
        for new in ("'web':('api-types',),", "'web':('api-types','web-build','deploy'),"):
            self.change('scripts/dev/ci.py', "'web':('api-types','web-build'),", new)
            self.refuses(checks.every_stage_once, 'not in exactly one group')

    def test_the_http_contract_check_away_from_the_race_tests_is_refused(self):
        text = (ROOT/'scripts/dev/ci.py').read_text()
        (self.copy/'scripts/dev/ci.py').write_text(text.replace(",'proxy-module','http-contract'),", ",'proxy-module'),")
                                                   .replace("'web':('api-types',", "'web':('http-contract','api-types',"))
        self.refuses(checks.every_stage_once, 'http-contract is not in the group of go-race')

    def test_a_group_without_a_job_and_a_run_without_a_group_are_refused(self):
        workflow = '.github/workflows/foundation.yml'
        self.change(workflow, 'shard: [1, 2, 3, 4]', 'shard: [1, 2, 3]')
        self.refuses(checks.every_stage_once, 'each group in exactly one job: performance-node-4')
        self.change(workflow, 'run: python3 scripts/dev/ci.py --group web', 'run: python3 scripts/dev/ci.py')
        self.refuses(checks.every_stage_once, 'without naming one group')

    def test_a_verify_that_accepts_any_other_result_is_refused(self):
        for result in ('failure', 'cancelled', 'skipped'):
            self.change('scripts/dev/verify_groups.py', "if result != 'success':",
                        f"if result not in ('success', '{result}'):")
            self.refuses(checks.verify_is_strict, f'is {result}')
        self.change('scripts/dev/verify_groups.py', "if result != 'success':", "if result not in ('success', None):")
        self.refuses(checks.verify_is_strict, 'is missing')
        self.change('scripts/dev/verify_groups.py', "if result != 'success':", "if result != 'x':")
        self.refuses(checks.verify_is_strict, 'even when every group succeeded')

    def test_a_workflow_that_could_hide_a_group_is_refused(self):
        workflow = '.github/workflows/foundation.yml'
        for old, new, text in (
                ('needs: [quick, go, web, performance, performance-node]', 'needs: [quick, go, web, performance]',
                 'exactly the group jobs'),
                ('if: ${{ always() }}', 'if: ${{ success() }}', 'does not always run'),
                ('  web:\n', '  web:\n    continue-on-error: true\n', 'job web continues on error'),
                ('NEEDS: ${{ toJSON(needs) }}', "NEEDS: '{}'", 'not one unconditional step')):
            with self.subTest(old=old):
                self.change(workflow, old, new)
                self.refuses(checks.verify_is_strict, text)

    def test_a_missing_workflow_or_ci_is_refused(self):
        (self.copy/'.github/workflows/foundation.yml').unlink()
        self.refuses(checks.verify_is_strict, 'missing or unreadable')
        (self.copy/'scripts/dev/ci.py').unlink()
        self.refuses(checks.every_stage_once, 'ci.py is missing')

    def test_the_recorded_skips_are_recorded_tests(self):
        held = checks.recorded_tests(checks.Context(None))
        for suite in SUITES:
            self.assertLessEqual(set(held['skipped'][suite]), set(held['python'][suite]), suite)
        self.assertEqual(held['skipped']['node'], [])


class Phase2Command(Hosted):
    def test_the_five_checks_run_in_order_and_a_missing_input_fails(self):
        self.no_logs = True
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = checks.main(['phase2', '--run', str(RUN)], ask=self.ask, root=self.root, cache=None)
        self.assertEqual(code, 1)
        self.assertEqual([line.split(':')[0] for line in out.getvalue().splitlines()], [
            'FAIL same_tests', 'FAIL every_stage_once', 'FAIL verify_is_strict', 'FAIL no_new_skips',
            'FAIL within_budget'])

    def test_a_run_is_required(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stopped:
            checks.main(['phase2'])
        self.assertEqual(stopped.exception.code, 2)


# ---------------------------------------------------------------- phase 3

PUBLISH_RUN = 700
SYSTEM = {'postgis', 'valhalla', 'gateway'}
OLD, NEW = '1' * 64, '9' * 64


def phase3_config():
    images = {}
    for name in checks.pins.IMAGES:
        entry = dict(platforms=['linux/arm64'], system_packages=name in SYSTEM, dockerfile=f'deploy/Dockerfile.{name}')
        images[name] = entry
    images['valhalla']['platforms'] = ['linux/arm64', 'linux/amd64']
    images['gateway'] = dict(platforms=['linux/arm64'], system_packages=True,
                             commits=dict(file='deploy/java-integration.json', repositories=['ApiGateway']))
    images['martin'] = dict(platforms=['linux/arm64'], system_packages=False,
                            mirror=dict(file='mirror.json', image='martin', platform='linux/arm64'))
    return dict(refresh_days=7, go={}, images=images)


def pin_of(name, commit, inputs=OLD):
    values = dict(TAG=commit, DIGEST='sha256:' + 'b' * 64, SOURCE=f'MapsService@{commit}', COMMIT=commit, INPUTS=inputs,
                  BUILT='2026-12-22T00:00:00Z')
    return ''.join(f'{name.upper()}_{key}={value}\n' for key, value in values.items())


class Published(unittest.TestCase):
    """A git repository holding only what the phase 3 checks read, a publish run over its head, and stubbed fingerprints."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()/'checkout'
        self.root.mkdir()
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.email', 't@example.invalid')
        self.git('config', 'user.name', 't')
        self.config = phase3_config()
        self.write('config/deploy/images.json', json.dumps(self.config))
        self.write('deploy/java-integration.json', json.dumps(dict(ApiGateway='d' * 40)))
        self.base = self.commit('base')
        for name in checks.pins.IMAGES:
            self.write(f'deploy/pins/{name}.env', pin_of(name, self.base))
        self.head = self.commit('pinned')
        self.prints = {}  # commit -> {image: fingerprint} where it is not OLD
        self.jobs = dict(gate='success', pins='success', cleanup='success', build='skipped', gateway='skipped',
                         mirror='skipped', join='skipped', **{'checks / go': 'success', 'checks / verify': 'success'})
        self.gate_done, self.listed, self.run_head = '2026-12-23T00:00:00Z', [], None
        for target, stub in (('fingerprints', self.fingerprints), ('images', self.images)):
            patch = mock.patch.object(checks.image_inputs, target, stub)
            patch.start()
            self.addCleanup(patch.stop)

    def git(self, *args):
        # No background maintenance: it writes into .git while the temporary folder is being removed.
        return subprocess.run(['git', '-c', 'maintenance.auto=false', '-c', 'gc.auto=0', *args], cwd=self.root, env=self.env, check=True, capture_output=True,
                              text=True).stdout.strip()

    def write(self, path, text):
        (self.root/path).parent.mkdir(parents=True, exist_ok=True)
        (self.root/path).write_text(text)

    def commit(self, message):
        self.git('add', '-A')
        self.git('commit', '-q', '--allow-empty', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def fingerprints(self, commit='HEAD', root=None):
        return dict(dict.fromkeys(checks.pins.IMAGES, OLD), **self.prints.get(commit, {}))

    def images(self, commit='HEAD', root=None):
        prints = self.fingerprints(commit)
        return {name: checks.image_inputs.Image(prints[name], entry, None, {})
                for name, entry in self.config['images'].items()}

    def changed(self, *names, built=()):
        """The head's inputs of these images moved, and the run ran the jobs named."""
        self.prints[self.head] = dict.fromkeys(names, NEW)
        self.jobs.update(dict.fromkeys(built, 'success'))

    def pin_commit(self, names, run=PUBLISH_RUN, **texts):
        for name in names:
            self.write(f'deploy/pins/{name}.env', texts.get(name, pin_of(name, self.head, NEW)))
        sha = self.commit(f'Pin Maps images from publish-images run {run}\n\nBuilt from it.')
        self.listed.append(dict(sha=sha, commit=dict(message=f'Pin Maps images from publish-images run {run}\n\nBuilt.')))
        return sha

    def ask(self, argv):
        path = argv[1]
        if '/commits?' in path:
            self.assertIn('sha=main&path=deploy/pins&since=2026-12-22T23:59:00Z&per_page=100', path)
            return json.dumps(self.listed)
        if path.split('?')[0].endswith('/jobs'):
            return json.dumps(dict(jobs=[dict(id=number, name=name, conclusion=conclusion, completed_at=self.gate_done)
                                         for number, (name, conclusion) in enumerate(self.jobs.items())]))
        return json.dumps(dict(status='completed', conclusion='success', head_sha=self.run_head or self.head,
                               created_at='2026-12-22T23:59:00Z', run_started_at='2026-12-23T09:00:00Z'))

    def judge(self, check, runs=(PUBLISH_RUN,)):
        import argparse
        args = argparse.Namespace(run=list(runs))
        return checks.run_check(check, checks.Context(args, ask=self.ask, root=self.root))

    def refuses(self, check, text, runs=(PUBLISH_RUN,)):
        ok, reason = self.judge(check, runs)
        self.assertFalse(ok, reason)
        self.assertIn(text, reason)
        return reason

    def passes(self, check, runs=(PUBLISH_RUN,)):
        ok, reason = self.judge(check, runs)
        self.assertTrue(ok, reason)
        return reason


class FingerprintsCurrent(Published):
    check = staticmethod(checks.fingerprints_current)

    def test_every_pin_holds_the_fingerprint_of_its_own_commit(self):
        self.assertIn('14 pins hold the fingerprint of their own commit (1 commits)', self.passes(self.check))

    def test_each_commit_is_computed_once(self):
        with mock.patch.object(checks.image_inputs, 'fingerprints', wraps=self.fingerprints) as computed:
            self.passes(self.check)
        self.assertEqual(computed.call_count, 1)

    def test_other_inputs_than_the_commit_has_are_refused(self):
        self.write('deploy/pins/app.env', pin_of('app', self.base, NEW))
        self.refuses(self.check, 'own commit: app')

    def test_a_pin_that_cannot_be_read_is_refused(self):
        (self.root/'deploy/pins/redis.env').unlink()
        self.refuses(self.check, 'redis: no pin')

    def test_a_commit_that_is_not_here_is_refused(self):
        self.write('deploy/pins/app.env', pin_of('app', 'e' * 40))
        self.refuses(self.check, 'commit eeeeeeeee is not here; fetch it')

    def test_a_fingerprint_that_cannot_be_computed_is_refused(self):
        error = checks.image_inputs.InputError('cgo', 'x')
        with mock.patch.object(checks.image_inputs, 'fingerprints', side_effect=error):
            self.refuses(self.check, 'cannot be computed (cgo)')


class OnlyChangedBuilt(Published):
    check = staticmethod(checks.only_changed_built)

    def refresh(self):
        self.gate_done = '2026-12-29T00:00:00Z'
        self.jobs.update({'postgis--linux-arm64': 'success', 'valhalla--linux-arm64': 'success',
                          'valhalla--linux-amd64': 'success', 'join': 'success', 'gateway': 'success'})

    def test_a_run_that_built_nothing_passes_with_the_matrix_job_skipped(self):
        self.assertIn('built no image', self.passes(self.check))

    def test_two_platforms_their_join_the_gateway_and_the_mirror_are_expected(self):
        self.changed('valhalla', 'gateway', 'martin',
                     built=('valhalla--linux-arm64', 'valhalla--linux-amd64', 'join', 'gateway', 'mirror'))
        self.assertIn('built gateway, martin, valhalla', self.passes(self.check))

    def test_one_single_platform_image_needs_no_join(self):
        self.changed('app', built=('app--linux-arm64',))
        self.passes(self.check)
        self.jobs['join'] = 'success'
        self.refuses(self.check, 'built more than its inputs and refresh explain: join')

    def test_a_refresh_is_due_by_the_time_the_gate_job_ended(self):
        self.refresh()
        self.assertIn('built gateway, postgis, valhalla', self.passes(self.check))
        self.gate_done = '2026-12-28T23:59:59Z'
        self.refuses(self.check, 'an image asked for by hand or missing from the registry is also built')

    def test_more_than_was_due_is_refused(self):
        self.jobs['mirror'] = 'success'
        self.refuses(self.check, 'built more than its inputs and refresh explain: mirror')

    def test_less_than_was_due_is_refused(self):
        self.changed('app', 'valhalla', built=('app--linux-arm64', 'valhalla--linux-arm64', 'join'))
        self.refuses(self.check, 'did not build: valhalla--linux-amd64')

    def test_a_build_job_that_did_not_succeed_is_refused(self):
        self.changed('app')
        self.jobs['app--linux-arm64'] = 'failure'
        self.refuses(self.check, 'a build job did not succeed')

    def test_gate_pins_and_cleanup_must_have_succeeded(self):
        for name in ('checks / verify', 'pins', 'cleanup'):
            with self.subTest(name):
                self.jobs[name] = 'skipped'
                self.refuses(self.check, f'{name} did not succeed exactly once')
                self.jobs[name] = 'success'
        self.jobs['gate'] = 'skipped'
        self.refuses(self.check, 'no successful gate job')

    def test_the_pins_are_those_at_the_head_of_the_run_not_the_working_copy(self):
        self.write('deploy/pins/app.env', pin_of('app', self.base, NEW))
        self.passes(self.check)

    def test_a_head_that_is_not_here_is_refused(self):
        self.run_head = 'e' * 40
        self.refuses(self.check, 'fetch it')

    def test_a_run_from_before_the_pins_recorded_inputs_is_refused(self):
        self.write('deploy/pins/app.env', 'APP_TAG=old\n')
        self.run_head = self.commit('old pins')
        self.refuses(self.check, 'cannot be read (app: digest missing')
        self.run_head = self.base
        self.refuses(self.check, 'has no deploy/pins/app.env')

    def test_exactly_one_positive_run_is_taken(self):
        for runs in ((PUBLISH_RUN, PUBLISH_RUN + 1), (0,), (-3,)):
            with self.subTest(runs=runs):
                self.refuses(self.check, 'exactly one publish run ID', runs)


class UnchangedPinsUntouched(Published):
    check = staticmethod(checks.unchanged_pins_untouched)

    def setUp(self):
        super().setUp()
        self.changed('app', built=('app--linux-arm64',))

    def test_the_pin_commit_changed_only_what_was_built(self):
        self.pin_commit(['app'])
        self.assertIn('changed only app; the other 13 pins kept every byte', self.passes(self.check))

    def test_nothing_built_has_no_pin_commit(self):
        self.prints.clear()
        self.jobs['app--linux-arm64'] = 'skipped'
        self.pin_commit(['app'], run=PUBLISH_RUN * 10)  # another run whose number starts the same
        self.assertIn('no pin commit', self.passes(self.check))
        self.pin_commit(['app'], tools=pin_of('tools', self.head))
        self.refuses(self.check, 'nothing to build but has 1 pin commits')

    def test_no_pin_commit_and_two_are_refused(self):
        self.refuses(self.check, 'has 0 pin commits')
        self.pin_commit(['app'])
        self.listed *= 2
        self.refuses(self.check, 'has 2 pin commits')

    def test_a_list_that_may_be_cut_is_refused(self):
        self.pin_commit(['app'])
        self.listed += [dict(sha=self.head, commit=dict(message='other'))] * 99
        self.refuses(self.check, 'may be cut')

    def test_a_pin_commit_that_is_not_here_is_refused(self):
        self.pin_commit(['app'])
        self.listed[0]['sha'] = 'e' * 40
        self.refuses(self.check, 'fetch it')

    def test_another_pin_in_the_commit_is_refused(self):
        self.pin_commit(['app', 'tools'])
        self.refuses(self.check, 'changed 2 pin files')

    def test_a_built_image_left_out_of_the_commit_is_refused(self):
        self.pin_commit([])
        self.refuses(self.check, 'changed 0 pin files')

    def test_a_pin_moved_between_the_run_and_its_commit_is_refused(self):
        self.write('deploy/pins/caddy.env', pin_of('caddy', self.head))
        self.commit('someone else')
        self.pin_commit(['app'])
        self.refuses(self.check, 'caddy was not built, but its pin differs')

    def test_a_new_pin_of_another_commit_or_other_inputs_is_refused(self):
        sha = self.pin_commit(['app'], app=pin_of('app', self.base, NEW))
        self.refuses(self.check, 'new pin of app names another commit')
        self.git('reset', '-q', '--hard', f'{sha}^')
        self.listed.clear()
        self.pin_commit(['app'], app=pin_of('app', self.head, OLD))
        self.refuses(self.check, 'new pin of app holds other inputs')

    def test_a_new_pin_that_is_not_valid_is_refused(self):
        self.pin_commit(['app'], app='APP_TAG=x\n')
        self.refuses(self.check, 'cannot be read (app: digest missing')


class PinsFailClosed(Published):
    check = staticmethod(checks.pins_fail_closed)
    WORKFLOW = '.github/workflows/publish-images.yml'
    PLAN = 'scripts/deploy/publish_plan.py'

    def setUp(self):
        super().setUp()
        shutil.copytree(ROOT/'scripts/deploy', self.root/'scripts/deploy', ignore=shutil.ignore_patterns('__pycache__'))
        self.write(self.WORKFLOW, (ROOT/self.WORKFLOW).read_text())

    def change(self, path, old, new):
        text = (ROOT/path).read_text()
        self.assertEqual(text.count(old), 1, old)
        self.write(path, text.replace(old, new))

    def test_this_workflow_and_settle_fail_closed_for_every_image(self):
        self.assertIn('settle refused 32 missing or empty answers over 14 images', self.passes(self.check))

    def test_a_condition_that_lets_the_pins_run_or_stops_them_is_refused(self):
        needs = 'needs: [checks, gate, build, join, gateway, mirror]'
        for old, new, text in (
                (" && !contains(needs.*.result, 'failure')", '', 'runs when build is failure'),
                (" && !contains(needs.*.result, 'cancelled')", '', 'runs when build is cancelled'),
                (" && needs.gate.result == 'success'", '', 'runs when gate is skipped'),
                (" && needs.checks.result == 'success'", '', 'runs when checks is skipped'),
                ("!cancelled() && needs.checks", 'needs.checks', 'does not run when the planned jobs succeed'),
                ("!cancelled() && needs.checks", 'always() && needs.checks', 'cannot evaluate'),
                (needs, 'needs: [gate, build, join, gateway, mirror]', 'does not need checks'),
                (needs, 'needs: [checks, build, join]', 'does not need gate')):
            with self.subTest(old=old, new=new):
                self.change(self.WORKFLOW, old, new)
                self.refuses(self.check, text)

    def test_a_missing_workflow_is_refused(self):
        (self.root/self.WORKFLOW).unlink()
        self.refuses(self.check, 'publish workflow is missing or unreadable')

    def test_a_settle_that_fails_with_every_answer_is_refused(self):
        self.change(self.PLAN, "    build = plan['build']\n", "    raise PlanError('never')\n")
        self.refuses(self.check, 'did not change exactly its pin')

    def test_a_settle_that_accepts_a_missing_answer_is_refused(self):
        self.change(self.PLAN, '    if set(digests) != expected:', '    if set(digests) - expected:')
        self.refuses(self.check, 'settle succeeds with the answer valhalla--linux-arm64 missing')

    def test_a_settle_that_accepts_an_empty_answer_is_refused(self):
        self.change(self.PLAN, '        digest = path.read_text().strip()\n',
                    "        digest = path.read_text().strip() or 'sha256:' + 'e' * 64\n")
        self.refuses(self.check, 'empty')

    def test_a_refusal_that_wrote_a_pin_first_is_refused(self):
        self.change(self.PLAN, "        raise PlanError(f'planned but not built",
                    "        (Path(pins_dir)/'app.env').write_text('x')\n        raise PlanError(f'planned but not built")
        self.refuses(self.check, 'settle wrote a pin')


class RefreshDue(Published):
    check = staticmethod(checks.refresh_due)

    def test_the_refresh_starts_at_the_age_and_not_before(self):
        self.assertIn('3 images with system packages at it', self.passes(self.check))

    def test_an_image_planned_before_the_age_is_refused(self):
        with mock.patch.object(checks.image_inputs, 'images', lambda *a, **k: self.images_with(app=NEW)):
            self.refuses(self.check, 'already planned: app')

    def test_another_set_at_the_age_is_refused(self):
        for name, system in (('postgis', False), ('app', True)):
            with self.subTest(name):
                images = self.images(self.head)
                entry = dict(images[name].entry, system_packages=system)
                images[name] = checks.image_inputs.Image(OLD, entry, None, {})
                with mock.patch.object(checks.image_inputs, 'images', lambda *a, **k: images):
                    self.refuses(self.check, f'not exactly the images with system packages: {name}')

    def images_with(self, **prints):
        self.prints[self.head] = prints
        found = self.images(self.head)
        del self.prints[self.head]
        return found


class Conditions(unittest.TestCase):
    """The evaluator of job conditions, only as far as publish-images writes them."""

    def runs(self, condition, needs=('gate', 'build'), cancelled=False, outputs=None, **results):
        job = dict(needs=list(needs))
        if condition is not None:
            job['if'] = condition
        every = dict(dict.fromkeys(needs, 'success'), **results)
        return checks.runs(job, every, outputs or {}, cancelled)

    def test_without_a_status_function_every_needed_job_must_have_succeeded(self):
        for condition in (None, "needs.gate.outputs.join != 'true'"):
            self.assertTrue(self.runs(condition))
            for result in ('failure', 'cancelled', 'skipped'):
                with self.subTest(condition=condition, result=result):
                    self.assertFalse(self.runs(condition, build=result))

    def test_a_status_function_replaces_the_implicit_success(self):
        self.assertTrue(self.runs('!cancelled()', build='skipped'))
        self.assertFalse(self.runs('!cancelled()', cancelled=True))

    def test_each_supported_part(self):
        outputs = dict(gate=dict(join='True'))
        self.assertTrue(self.runs("needs.gate.outputs.join == 'true'", outputs=outputs))
        self.assertFalse(self.runs("needs.gate.outputs.join != 'true'", outputs=outputs))
        self.assertTrue(self.runs("needs.gate.outputs.other == ''"))
        self.assertTrue(self.runs("${{ !cancelled() && contains(needs.*.result, 'failure') }}", build='failure'))
        self.assertFalse(self.runs("${{ !cancelled() && !contains(needs.*.result, 'failure') }}", build='failure'))
        self.assertFalse(self.runs("!cancelled() && needs.build.result == 'success' && needs.gate.result == 'success'",
                                   build='skipped'))
        self.assertTrue(checks.runs({'needs': 'gate', 'if': "needs.gate.result == 'success'"}, dict(gate='success'), {}))

    def test_anything_else_is_refused(self):
        for condition in ('always()', 'success()', "needs.gate.result == 'x' || cancelled()", '(cancelled())',
                          "needs.mirror.result == 'x'", 'github.ref == 1', "needs.gate.result == 'x", 'cancelled',
                          "needs.gate.result = 'x'", '!cancelled() == \'true\'', '!cancelled() cancelled()',
                          '!cancelled() &&', "contains(needs.*.result, needs.gate.result)", "env.X == 'y'"):
            with self.subTest(condition=condition), self.assertRaises(checks.Fail):
                self.runs(condition)
        with self.assertRaises(checks.Fail):
            checks.runs(dict(needs=['gate']), {}, {})


class Phase3Command(Published):
    def test_the_five_checks_run_in_order(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = checks.main(['phase3', '--run', str(PUBLISH_RUN)], ask=self.ask, root=self.root, cache=None)
        self.assertEqual(code, 1)  # no workflow here, and no pin commit was due
        self.assertEqual([line.split(':')[0] for line in out.getvalue().splitlines()], [
            'PASS fingerprints_current', 'PASS only_changed_built', 'PASS unchanged_pins_untouched', 'FAIL pins_fail_closed',
            'PASS refresh_due'])

    def test_a_run_is_required(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stopped:
            checks.main(['phase3'])
        self.assertEqual(stopped.exception.code, 2)


# ---------------------------------------------------------------- phase 4

PHASE4_NAMES = ['pins_need_everything', 'exact_commit', 'first_failure_stops', 'deploy_after_pins', 'within_budget',
                'private_again']
PINS_ENDED = '2026-12-22T09:30:12Z'  # of the recorded publish run, created at 09:26:55


class Phase4(Case):
    def context(self, *argv, **options):
        import argparse
        parser = argparse.ArgumentParser()
        checks.phase4_arguments(parser)
        given = [] if '--run' in argv else ['--run', str(PUBLISH)]
        args = parser.parse_args([*given, '--evidence', str(self.evidence), *argv])
        return checks.Context(args, ask=self.github, **options)


class Workflow(Phase4):
    PATH = '.github/workflows/publish-images.yml'

    def changed(self, old=None, new=None):
        text = (ROOT/self.PATH).read_text()
        if old is not None:
            self.assertEqual(text.count(old), 1, old)
            text = text.replace(old, new)
        (self.tmp/self.PATH).parent.mkdir(parents=True, exist_ok=True)
        (self.tmp/self.PATH).write_text(text)
        return dict(root=self.tmp)

    def test_this_workflow_needs_everything_and_takes_only_its_commit(self):
        self.assertIn('only pins can write', self.passes(checks.pins_need_everything))
        self.assertIn('only for the commit of its run', self.passes(checks.exact_commit))

    def test_a_job_pins_does_not_wait_for_is_refused(self):
        needs = 'needs: [checks, gate, build, join, gateway, mirror]'
        for old, new, text in (
                (needs, 'needs: [gate, build, join, gateway, mirror]', 'does not need checks'),
                (needs, 'needs: [checks, gate, build, join, mirror]', 'does not need gateway'),
                (" && needs.checks.result == 'success'", '', 'runs when checks is skipped'),
                ('uses: ./.github/workflows/foundation.yml', 'uses: ./.github/workflows/other.yml', 'does not call')):
            with self.subTest(new=new):
                self.refuses(checks.pins_need_everything, text, **self.changed(old, new))

    def test_another_job_that_can_write_is_refused(self):
        for old, new, text in (
                ('permissions:\n  contents: read\nconcurrency', 'concurrency', 'read permissions only'),
                ('permissions:\n  contents: read\nconcurrency', 'permissions: write-all\nconcurrency', 'read permissions'),
                ('  cleanup:\n    needs: pins\n', '  cleanup:\n    permissions:\n      packages: write\n    needs: pins\n',
                 'these have one: cleanup, pins'),
                ('      contents: write\n', '      contents: read\n', 'these have one: none')):
            with self.subTest(new=new):
                self.refuses(checks.pins_need_everything, text, **self.changed(old, new))

    def test_a_gate_that_takes_any_other_commit_or_branch_is_refused(self):
        commit = '[ "${COMMIT}" = "${GITHUB_SHA}" ] ||'
        branch = '[ "${GITHUB_REF}" = refs/heads/main ] ||'
        for old, new, text in (
                (commit, 'true ||', 'passes with another commit'),
                (commit, '[[ "${GITHUB_SHA}" == "${COMMIT}"* ]] ||', 'passes with a short commit'),
                (commit, '[ -z "${COMMIT}" ] || [ "${COMMIT}" = "${GITHUB_SHA}" ] ||', 'passes with an empty commit'),
                (branch, 'true ||', 'passes with another branch'),
                (commit, 'false ||', 'refuses the commit of its own run'),
                ('COMMIT: ${{ inputs.commit }}', 'COMMIT: ${{ github.sha }}', 'no one script'),
                ('      - name: Publish only the commit that was asked for, from main\n',
                 '      - name: Publish only the commit that was asked for, from main\n        if: false\n', 'passed over')):
            with self.subTest(new=new):
                self.refuses(checks.exact_commit, text, **self.changed(old, new))


class Follow(Phase4):
    def changed(self, old, new):
        text = (ROOT/'scripts/deploy/ship.py').read_text()
        self.assertEqual(text.count(old), 1, old)
        (self.tmp/'scripts/deploy').mkdir(parents=True, exist_ok=True)
        (self.tmp/'scripts/deploy/ship.py').write_text(text.replace(old, new))
        return dict(root=self.tmp)

    def test_this_ship_stops_at_the_first_failure_and_goes_on_at_pins(self):
        reason = self.passes(checks.first_failure_stops)
        self.assertIn('named and the run cancelled 5 s after it', reason)
        self.assertIn('goes on 5 s after pins', reason)

    def test_the_recorded_lists_can_tell(self):
        for name in ('follow_passed', 'follow_failed'):
            held = json.loads((checks.FIXTURES/f'{name}.json').read_text())
            self.assertIn('Constructed', held['constructed'])
            jobs = {j['name']: j for j in held['jobs']}
            if name == 'follow_passed':
                self.assertGreater(jobs['cleanup']['completedAt'], '2026-12-23T01:04:00Z')
                self.assertEqual(jobs['pins']['completedAt'], '2026-12-23T01:03:18Z')
            else:
                failed = sorted((j['completedAt'], j['name']) for j in held['jobs'] if j['conclusion'] == 'failure')
                self.assertEqual([n for _, n in failed[:2]], ['checks / go', 'checks / web'])
                self.assertLess(held['jobs'].index(jobs['checks / web']), held['jobs'].index(jobs['checks / go']))

    def test_a_follow_that_is_late_quiet_or_careless_is_refused(self):
        found = '        if pins_passed(jobs):\n'
        cancel = "            cancel(run_id)\n            raise Failed('publish_images_failed'"
        for old, new, text in (
                (found, "        if pins_passed(jobs) and seen['status'] == 'completed':\n", 'went on 105 s after pins succeeded'),
                ("key=lambda j: j['completedAt'])", "key=lambda j: j['name'], reverse=True)", 'does not name'),
                (cancel, "            raise Failed('publish_images_failed'", 'cancelled the run 0 times'),
                ('        jobs = seen[\'jobs\']\n', "        jobs, late = locals().get('late', []), seen['jobs']\n",
                 'over one poll')):
            with self.subTest(new=new):
                self.refuses(checks.first_failure_stops, text, **self.changed(old, new))

    def test_a_missing_ship_is_refused(self):
        self.refuses(checks.first_failure_stops, 'is missing', root=self.tmp)


class Timed(Phase4):
    def setUp(self):
        super().setUp()
        self.github.raw[PUBLISH]['run']['created_at'] = '2026-12-22T09:26:55Z'
        self.ship()

    def job(self, name):
        return next(j for j in self.github.raw[PUBLISH]['jobs']['jobs'] if j['name'] == name)

    def started(self, clock):
        for path in (self.evidence/'stack').iterdir():
            path.unlink()
        self.deploy(started=f'20261222T{clock}Z')

    def test_a_deploy_within_30_s_of_pins_passes(self):
        for clock, said in (('093007', '-5 s'), ('093020', '8 s'), ('093042', '30 s')):
            with self.subTest(clock):
                self.started(clock)
                self.assertIn(f'started {said} after', self.passes(checks.deploy_after_pins))

    def test_a_late_or_early_deploy_is_refused(self):
        for clock, text in (('093043', '31 s after pins ended, over 30 s'), ('093006', '6 s before pins ended')):
            with self.subTest(clock):
                self.started(clock)
                self.refuses(checks.deploy_after_pins, text)

    def test_a_run_still_cleaning_up_is_judged(self):
        self.started('093020')
        self.github.raw[PUBLISH]['run'].update(status='in_progress', conclusion=None)
        self.passes(checks.deploy_after_pins)
        self.passes(checks.within_budget_pins)

    def test_the_run_must_be_the_ships_and_have_pins(self):
        self.started('093020')
        self.refuses(checks.deploy_after_pins, 'not the publish run of that ship', '--run', str(CHECKS))
        self.refuses(checks.deploy_after_pins, 'exactly one', '--run', str(PUBLISH), '--run', str(CHECKS))
        self.job('pins')['conclusion'] = 'skipped'
        self.refuses(checks.deploy_after_pins, 'no successful pins job')
        self.refuses(checks.within_budget_pins, 'no successful pins job')
        path = self.ship(SKIP_STAGES, skip_publish=True)
        self.refuses(checks.deploy_after_pins, 'published nothing', '--ship', str(path))

    def test_300_s_from_creation_to_pins_pass_and_301_do_not(self):
        self.assertEqual(self.job('pins')['completed_at'], PINS_ENDED)
        self.assertIn('197 s', self.passes(checks.within_budget_pins))
        self.job('pins')['completed_at'] = '2026-12-22T09:31:55Z'
        self.assertIn('300 s', self.passes(checks.within_budget_pins))
        self.job('pins')['completed_at'] = '2026-12-22T09:31:56Z'
        self.refuses(checks.within_budget_pins, '301 s to the end of pins, over 300 s')

    def test_a_second_attempt_is_not_within_budget(self):
        self.github.raw[PUBLISH]['run']['run_attempt'] = 2
        self.refuses(checks.within_budget_pins, 'no first attempt')


class Window(Phase4):
    check = staticmethod(checks.private_again)

    def setUp(self):
        super().setUp()
        self.ship()

    def window(self, **changes):
        document = dict(schema_version=1, kind='window', opened='2026-12-22T09:15:30Z', closed='2026-12-22T09:31:00Z',
                        closed_by='cleanup', confirmed_private=True)
        document.update(changes)
        path = self.tmp/'window.json'
        path.write_text(json.dumps(document))
        return ('--window', str(path))

    def test_a_window_read_back_as_private_passes(self):
        self.assertIn('930 s after', self.passes(self.check, *self.window()))

    def test_no_window_receipt_fails(self):
        self.refuses(self.check, 'no window receipt given')
        self.refuses(self.check, 'window receipt not found', '--window', str(self.tmp/'absent.json'))

    def test_a_window_not_read_back_as_private_is_refused(self):
        for changes in (dict(confirmed_private=False), dict(confirmed_private='false'), dict(closed=None)):
            with self.subTest(changes=changes):
                self.refuses(self.check, 'no time read back as private', *self.window(**changes))
        self.refuses(self.check, 'bad_time', *self.window(closed='soon'))
        self.refuses(self.check, 'not a window receipt', *self.window(kind='ship'))

    def test_a_window_of_another_ship_is_refused(self):
        for changes in (dict(opened='2026-12-22T09:16:01Z'),
                        dict(opened='2026-12-22T08:00:00Z', closed='2026-12-22T09:15:59Z')):
            with self.subTest(changes=changes):
                self.refuses(self.check, 'does not belong', *self.window(**changes))


class Phase4Command(Phase4):
    def test_the_six_checks_run_in_order_and_a_missing_window_fails(self):
        self.github.raw[PUBLISH]['run']['created_at'] = '2026-12-22T09:26:55Z'
        self.ship()
        self.deploy(started='20261222T093020Z')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = checks.main(['phase4', '--run', str(PUBLISH), '--evidence', str(self.evidence)], ask=self.github)
        lines = out.getvalue().splitlines()
        self.assertEqual(code, 1)
        self.assertEqual([line.split(':')[0] for line in lines],
                         [f'{"FAIL" if n == "private_again" else "PASS"} {n}' for n in PHASE4_NAMES], lines)

    def test_a_run_is_required(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as stopped:
            checks.main(['phase4'])
        self.assertEqual(stopped.exception.code, 2)


# ---------------------------------------------------------------- phase 5

SERVICES = ('assets', 'database', 'edge', 'gateway', 'martin', 'nominatim', 'proxy', 'public', 'release', 'routing',
            'secrets-init', 'spatial', 'valhalla')
APP = ('edge', 'routing', 'spatial')
# What an application change restarts: the three, the gateway that calls them and the proxy that depends on the gateway.
APP_MOVED = ('edge', 'gateway', 'proxy', 'routing', 'spatial')
BASELINE = json.loads((ROOT/checks.PLAN5/'deploy-before.json').read_text())['checks']


def container(service):
    return f'/maps-staging-{service}-1'


def inputs(service, definition='d1'):
    found = {'definition': definition, '/run/maps': 'm1'}
    return dict(found, **{'after:edge': 'edge-1'}) if service == 'gateway' else found


def deploy_receipt(changes=(), moved=(), reused=False, elapsed=100000):
    '''A passed deploy of the real compose services. `changes` is {service: {input: new value}}; `moved` were replaced.'''
    changes, ran, needs = dict(changes), {}, {}
    for name in SERVICES:
        now = dict(inputs(name), **changes.get(name, {}))
        if name == 'gateway' and 'edge' in moved:
            now['after:edge'] = 'edge-2'
        ran[name], needs[name] = dict(now=inputs(name), started=inputs(name)), dict(now=now, started=dict(now))
    before = {container(n): f'{n}-1' for n in SERVICES}
    after = dict(before, **{container(n): f'{n}-2' for n in moved})
    held = dict.fromkeys([*BASELINE, 'migrations_applied', *(f'inputs:{n}' for n in SERVICES),
                          *(f'mounts:{n}' for n in SERVICES if n != 'secrets-init')], True)
    step = 'reused' if reused else 'done'
    parts = dict(secrets_vault=10000, secrets_certificates=10000, ca_key_search_wait=0, up=elapsed - 20000)
    return dict(schema_version=1, kind='deploy', passed=True, stages=dict(configure=step, pull=step, up=step),
                containers_before=before, containers_after=after, inputs_before=ran, inputs_after=needs,
                recreated=sorted(map(container, moved)), restart_reasons={n: ['definition'] for n in moved},
                mounts_differ={}, secrets_passes=1, ca_key_copies=1, beside_ms=dict(ca_key_search=900), checks=held,
                elapsed_ms=elapsed, stage_ms=parts)


def app_only(elapsed=150000, moved=APP_MOVED):
    return deploy_receipt({n: dict(definition='d2') for n in APP}, moved, elapsed=elapsed)


def no_change(elapsed=60000):
    return deploy_receipt(reused=True, elapsed=elapsed)


def proxy_change(elapsed=200000):
    return deploy_receipt({'proxy': {'/run/maps': 'm2'}}, ('proxy',), elapsed=elapsed)


class Phase5(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)

    def written(self, *documents):
        paths = []
        for number, document in enumerate(documents):
            paths.append(self.tmp/f'{number}-deploy.json')
            paths[-1].write_text(document if isinstance(document, str) else json.dumps(document))
        return paths

    def judge(self, check, *documents, **options):
        import argparse
        args = argparse.Namespace(receipt=self.written(*documents))
        return checks.run_check(check, checks.Context(args, **options))

    def refuses(self, check, text, *documents, **options):
        ok, reason = self.judge(check, *documents, **options)
        self.assertFalse(ok, reason)
        self.assertIn(text, reason)
        return reason

    def passes(self, check, *documents):
        ok, reason = self.judge(check, *documents)
        self.assertTrue(ok, reason)
        return reason


class DeployReceipts(Phase5):
    check = staticmethod(checks.mounts_are_current)

    def test_an_empty_failed_unreadable_or_other_receipt_is_refused_by_name(self):
        for document, text in (({}, 'is not a deploy receipt'), ([], 'is not a deploy receipt'),
                               (dict(app_only(), kind='ship'), 'is not a deploy receipt'),
                               (dict(app_only(), passed=False), 'the deploy did not pass'),
                               (dict(app_only(), passed=1), 'the deploy did not pass'), ('{', 'receipt unreadable')):
            with self.subTest(text=text, document=str(document)[:40]):
                self.assertIn('1-deploy.json', self.refuses(self.check, text, app_only(), document))

    def test_a_missing_receipt_is_refused(self):
        import argparse
        args = argparse.Namespace(receipt=[self.tmp/'absent.json'])
        self.assertEqual(checks.run_check(self.check, checks.Context(args)), (False, 'absent.json receipt not found'))


class RestartsMatch(Phase5):
    check = staticmethod(checks.restarts_match)

    def test_each_kind_passes_and_says_what_restarted(self):
        said = self.passes(self.check, app_only(), no_change(), proxy_change())
        self.assertIn('0-deploy.json restarted edge, gateway, proxy, routing, spatial; 1-deploy.json restarted nothing', said)

    def test_a_service_restarted_without_cause_is_refused(self):
        self.refuses(self.check, 'should not: database;', app_only(moved=(*APP_MOVED, 'database')))

    def test_a_service_that_should_have_restarted_is_refused(self):
        self.refuses(self.check, 'did not: edge', app_only(moved=[n for n in APP_MOVED if n != 'edge']))

    def test_a_missed_follower_is_refused(self):
        self.refuses(self.check, 'did not: proxy', app_only(moved=[n for n in APP_MOVED if n != 'proxy']))

    def test_a_container_replaced_before_the_deploy_restarts_what_follows_it(self):
        # By hand, or by a rollout that stopped there: the gateway still names the old edge, though no own input changed.
        document = deploy_receipt(moved=('gateway', 'proxy'))
        document['containers_before'][container('edge')] = document['containers_after'][container('edge')] = 'edge-9'
        for held in document['inputs_after']['gateway'].values():
            held['after:edge'] = 'edge-9'
        self.passes(self.check, document)
        document['containers_before'] = dict(document['containers_after'])
        self.refuses(self.check, 'did not: gateway, proxy', dict(document, recreated=[], restart_reasons={}))

    def test_no_label_or_no_container_means_a_restart(self):
        unlabelled = no_change()
        unlabelled['inputs_before']['martin']['started'] = None
        self.refuses(self.check, 'did not: gateway, martin, proxy and 1 more', unlabelled)
        absent = no_change()
        del absent['containers_before'][container('assets')]
        absent.update(recreated=[container('assets')], restart_reasons=dict(assets=['no_label']))
        self.refuses(self.check, 'did not: gateway, proxy', absent)

    def test_what_the_receipt_says_was_recreated_must_agree(self):
        self.refuses(self.check, 'recreated differs', dict(app_only(), recreated=[container('edge')]))
        self.refuses(self.check, 'restart_reasons names other', dict(app_only(), restart_reasons=dict(edge=['definition'])))

    def test_a_label_that_is_not_what_is_needed_after_the_deploy_is_refused(self):
        document = app_only()
        document['inputs_after']['martin']['started'] = inputs('martin', 'd0')
        self.refuses(self.check, 'label is not what is needed now: martin', document)

    def test_a_wrong_name_or_a_missing_field_is_refused_without_printing_it(self):
        for name in ('maps-staging-edge-1', '/other-edge-1', '/maps-staging-edge-2', '/maps-staging-10.0.0.1-1'):
            document = app_only()
            document['containers_after'][name] = 'x'
            self.assertNotIn(name, self.refuses(self.check, 'not a container of a compose service', document))
        for name in ('containers_before', 'containers_after', 'inputs_before', 'inputs_after', 'recreated',
                     'restart_reasons'):
            document = app_only()
            del document[name]
            self.refuses(self.check, f'0-deploy.json: no usable {name}', document)
        document = app_only()
        del document['containers_after'][container('edge')]
        self.refuses(self.check, 'containers_after lacks edge', document)
        document = app_only()
        del document['inputs_after']['edge']
        self.refuses(self.check, 'does not hold exactly the compose services', document)
        document = app_only()
        del document['inputs_before']['edge']['started']
        self.refuses(self.check, 'without its inputs', document)


class MountsAreCurrent(Phase5):
    check = staticmethod(checks.mounts_are_current)

    def test_every_service_but_the_installer_has_a_passing_check(self):
        self.assertIn('all 12 services', self.passes(self.check, app_only()))
        for value in (None, False, 1):
            document = app_only()
            document['checks']['mounts:proxy'] = value
            self.refuses(self.check, 'no passing mounts check for proxy', document)
        document = app_only()
        del document['checks']['mounts:martin']
        self.refuses(self.check, 'for martin', document)

    def test_a_differing_mount_is_refused(self):
        self.refuses(self.check, 'mounts_differ is not empty', dict(app_only(), mounts_differ=dict(edge=['/x'])))


class DatabaseKept(Phase5):
    check = staticmethod(checks.database_kept)

    def test_an_app_only_deploy_keeps_the_database_and_migrates(self):
        self.assertIn('app-only 1-deploy.json', self.passes(self.check, no_change(), app_only()))

    def test_a_replaced_database_is_refused_unless_its_own_inputs_changed(self):
        self.refuses(self.check, 'database was replaced', app_only(moved=(*APP_MOVED, 'database')))
        own = deploy_receipt(dict(database=dict(definition='d2')), ('database', 'edge', 'gateway', 'proxy'))
        self.passes(self.check, app_only(), own)

    def test_an_app_only_deploy_without_up_or_migrations_is_refused(self):
        document = app_only()
        document['stages']['up'] = 'reused'
        self.refuses(self.check, 'up stage is not done', document)
        document = app_only()
        document['checks']['migrations_applied'] = False
        self.refuses(self.check, 'without migrations_applied', document)

    def test_only_what_changed_makes_a_deploy_app_only(self):
        mount = deploy_receipt({'edge': {'/run/maps': 'm2'}}, ('edge', 'gateway', 'proxy'))
        other = deploy_receipt({n: dict(definition='d2') for n in (*APP, 'public')}, (*APP_MOVED, 'public'))
        for document in (mount, other, no_change(), proxy_change()):
            self.refuses(self.check, 'no app-only deploy', dict(document, kind_of_deploy='app-only'))


class SameChecks(Phase5):
    check = staticmethod(checks.same_checks)

    def test_every_baseline_check_is_present_and_passing(self):
        self.assertIn(f'all {len(BASELINE)} baseline checks', self.passes(self.check, app_only(), no_change()))

    def test_a_missing_baseline_check_is_named(self):
        document = app_only()
        del document['checks']['map:tile']
        self.refuses(self.check, '1 checks of the baseline deploy are missing: map:tile', document)

    def test_a_failing_check_is_refused_and_an_unknown_name_is_not_printed(self):
        document = app_only()
        document['checks']['inputs:edge'] = False
        self.refuses(self.check, '1 checks did not pass: inputs:edge', document)
        document = app_only()
        document['checks']['10.0.0.1'] = False
        self.assertNotIn('10.0.0.1', self.refuses(self.check, '1 checks did not pass', document))

    def test_an_absent_or_empty_baseline_is_refused(self):
        self.refuses(self.check, 'deploy-before.json', app_only(), root=self.tmp/'absent')


class OneSecretsPass(Phase5):
    check = staticmethod(checks.one_secrets_pass)

    def test_one_pass_and_one_search_beside_the_pull_pass(self):
        self.passes(self.check, app_only(), no_change())

    def test_anything_but_the_number_one_is_refused(self):
        for name in ('secrets_passes', 'ca_key_copies'):
            for value, text in ((2, 'is not 1'), (0, 'is not 1'), (True, 'no usable'), (None, 'no usable')):
                with self.subTest(name=name, value=value):
                    self.refuses(self.check, text, dict(app_only(), **{name: value}))

    def test_the_search_must_have_run_beside_the_pull(self):
        for beside in ({}, dict(ca_key_search=-1), dict(ca_key_search=True)):
            self.refuses(self.check, 'no time beside the pull', dict(app_only(), beside_ms=beside))

    def test_the_parts_show_one_pass(self):
        for name in ('secrets_vault', 'secrets_certificates', 'ca_key_search_wait'):
            document = app_only()
            del document['stage_ms'][name]
            self.refuses(self.check, f'stage_ms lacks {name}', document)
        document = app_only()
        document['stage_ms']['up_secrets'] = 0
        self.refuses(self.check, 'up_secrets', document)


class DeployBudget(Phase5):
    check = staticmethod(checks.within_budget_ms)

    def test_exactly_the_limits_pass_and_other_deploys_are_named(self):
        said = self.passes(self.check, app_only(), no_change(), proxy_change())
        self.assertEqual(said, '0-deploy.json app-only 150000 ms; 1-deploy.json no-change 60000 ms; '
                               '2-deploy.json other 200000 ms')

    def test_one_millisecond_over_is_refused(self):
        self.refuses(self.check, '(app-only) took 150001 ms', app_only(), no_change(), app_only(150001))
        self.refuses(self.check, '(no-change) took 60001 ms', app_only(), no_change(60001))

    def test_a_missing_kind_is_named(self):
        self.refuses(self.check, 'no no-change deploy', app_only())
        self.refuses(self.check, 'no app-only deploy', no_change())
        self.refuses(self.check, 'no app-only and no no-change deploy', proxy_change())

    def test_a_deploy_that_replaced_a_container_is_not_no_change(self):
        document = no_change()
        document['containers_after'][container('assets')] = 'assets-2'
        self.refuses(self.check, 'no no-change deploy', app_only(), document)

    def test_the_parts_must_explain_the_time(self):
        for parts, text in ((dict(up=94999), 'under 95%'), (dict(up=100001), 'more than the whole'), ({}, 'stage_ms')):
            self.refuses(self.check, text, dict(app_only(100000), stage_ms=parts))
        self.refuses(self.check, 'no elapsed_ms', dict(app_only(), elapsed_ms=True))


class Phase5Command(Phase5):
    def test_the_command_reports_each_check_by_name(self):
        app, noop = self.written(app_only(), no_change())
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = checks.main(['phase5', '--receipt', str(app), '--receipt', str(noop)], cache=None)
        self.assertEqual(code, 0, out.getvalue())
        self.assertEqual([line.split(':')[0] for line in out.getvalue().splitlines()], [
            f'PASS {name}' for name in ('restarts_match', 'mounts_are_current', 'database_kept', 'same_checks',
                                        'one_secrets_pass', 'within_budget')])

    def test_a_receipt_is_required(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            checks.main(['phase5'])


def observed_ships():
    ended = dict(ended='nothing', stages=['fetch', 'plan'], dispatched=False, deployed=False)
    return dict(documents=ended, served=dict(ended='command_failed', stages=['fetch', 'plan', 'preflight', 'dispatch'],
                                             dispatched=True, deployed=False))


class Phase6(unittest.TestCase):
    '''The judging of phase 6 over made inputs; the check itself does the slow real runs.'''

    def refused(self, text, judge, *args):
        with self.assertRaises(checks.Fail) as caught:
            judge(*args)
        self.assertIn(text, str(caught.exception))

    def test_a_ship_must_stop_at_its_preflight_with_no_gh_call(self):
        def stopped(check):
            return 'preflight_failed', [], f'preflight failed: {check} (check_failed)'
        good = {'clean': ('publish_images_missing', ['workflow run publish-images.yml'], ''),
                'forbidden file': stopped('repository-guard'), 'failing foundation test': stopped('foundation'),
                'test that reads an ignored file': stopped('foundation')}
        self.assertIn('no gh call', checks.judge_catches(good))
        ignored = 'test that reads an ignored file'
        self.refused('1 gh calls were made', checks.judge_catches,
                     dict(good, **{ignored: ('preflight_failed', ['run list'], stopped('foundation')[2])}))
        self.refused('not stopped by the foundation', checks.judge_catches,
                     dict(good, **{ignored: good['clean']}))
        self.refused('not stopped by the repository-guard', checks.judge_catches,
                     dict(good, **{'forbidden file': stopped('foundation')}))
        self.refused('would show nothing', checks.judge_catches, dict(good, clean=('passed', [], '')))

    def records(self, *times):
        return [dict(kind='preflight', commit=COMMIT, passed=True, finished=f'2026-12-23T00:0{number}:00Z',
                     seconds=dict.fromkeys(checks.preflight.CHECKS, 1.0), elapsed_seconds=whole)
                for number, whole in enumerate(times)]

    def test_the_median_of_five_whole_runs_is_judged(self):
        def known(commit):
            return commit
        self.assertIn('median 75 s, within', checks.judge_records(self.records(90, 60, 75, 61, 99), known))
        self.refused('median 75.1 s, over 75 s', checks.judge_records, self.records(60, 60, 75.1, 80, 80), known)

    def test_records_that_are_not_five_runs_of_one_commit_are_refused(self):
        def judge(records):
            return checks.judge_records(records, lambda commit: commit)
        five = self.records(60, 60, 60, 60, 60)
        self.refused('4 preflight records given', judge, five[:4])
        self.refused('different commits', judge, five[:4] + [dict(five[4], commit='0' * 40)])
        self.refused('same run is given more than once', judge, five[:4] + five[:1])
        self.refused('not one of a passed preflight', judge, five[:4] + [dict(five[4], passed=False)])
        self.refused('no usable elapsed_seconds', judge,
                     five[:4] + [{k: v for k, v in five[4].items() if k != 'elapsed_seconds'}])
        self.refused('no usable elapsed_seconds', judge, five[:4] + [dict(five[4], elapsed_seconds=0.5)])

    def test_every_missing_input_is_a_named_failure(self):
        args = SimpleNamespace(record=None, measure=None, before=None, after=None, allow_missing=[])
        context = SimpleNamespace(args=args, root=ROOT)
        for check, text in ((checks.preflight_quick, 'no --record given'), (checks.same_verdicts, 'no --after given')):
            ok, reason = checks.run_check(check, context)
            self.assertEqual((ok, text in reason), (False, True), reason)
        args.record = [Path('/nowhere/made.json')]
        self.assertEqual(checks.run_check(checks.preflight_quick, context),
                         (False, '--record made.json is missing or unreadable'))

    def test_a_copy_or_a_check_left_behind_is_refused(self):
        clean = dict(ran_in=Path('/made'), outside=True, left=[], running=False, expected=True)
        cases = ('success', 'failure', 'SIGTERM')

        def judge(**changes):
            return checks.judge_cleanup({case: dict(clean, **changes.get(case, {})) for case in cases}, ['SIGTERM'])
        self.assertIn('no copy and no check left', judge())
        for case, change, text in (('success', dict(left=['x']), 'success: left 1 copies'),
                                   ('SIGTERM', dict(running=True), 'and a running check'),
                                   ('failure', dict(ran_in=None), 'nothing shows that one was removed'),
                                   ('failure', dict(outside=False), 'nothing shows that one was removed'),
                                   ('SIGTERM', dict(expected=False), 'did not end as that case ends')):
            with self.subTest(text=text):
                self.refused(text, lambda: judge(**{case: change}))
        self.refused('not every case ran', checks.judge_cleanup, dict(success=clean), ['SIGTERM'])

    def test_a_served_commit_that_ends_with_nothing_is_refused(self):
        good = observed_ships()
        self.assertIn('went on to the dispatch', checks.judge_ships(good))
        self.refused('ended with no dispatch and no deploy', checks.judge_ships, dict(good, served=good['documents']))

    def test_a_documents_commit_that_goes_on_is_refused(self):
        good = observed_ships()
        self.refused('was dispatched or deployed', checks.judge_ships, dict(good, documents=good['served']))
        self.refused('did not end after the plan', checks.judge_ships,
                     dict(good, documents=dict(good['documents'], stages=['fetch', 'plan', 'preflight'])))


class SameVerdicts(unittest.TestCase):
    SPEC = 'tests/made/mutations/made.json'

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        spec = self.tmp/self.SPEC
        spec.parent.mkdir(parents=True)
        spec.write_text(json.dumps([dict(name='one'), dict(name='two')]))
        self.sha = checks.mutation_verdicts.sha(spec.read_bytes())

    def judge(self, after, before=None, allow=(), sha=None):
        paths = []
        for name, verdicts, held in (('before', before or dict(one='killed', two='killed'), 'older'),
                                     ('after', after, sha or self.sha)):
            paths.append(self.tmp/f'{name}.json')
            paths[-1].write_text(json.dumps({self.SPEC: dict(sha256=held, verdicts=verdicts)}))
        args = SimpleNamespace(before=paths[0], after=paths[1], allow_missing=list(allow))
        return checks.run_check(checks.same_verdicts, SimpleNamespace(args=args, root=self.tmp))

    def test_the_same_verdicts_pass_and_a_changed_or_missing_one_does_not(self):
        ok, reason = self.judge(dict(one='killed', two='killed'))
        self.assertEqual((ok, 'not run, by name: none' in reason), (True, True), reason)
        ok, reason = self.judge(dict(one='killed', two='survived'))
        self.assertEqual((ok, 'was killed, now survived' in reason), (False, True), reason)
        ok, reason = self.judge(dict(one='killed'))
        self.assertEqual((ok, 'two: no verdict now' in reason), (False, True), reason)
        ok, reason = self.judge(dict(one='killed', two='killed'), before=dict(gone='killed'))
        self.assertEqual((ok, 'no longer in a spec' in reason), (False, True), reason)

    def test_a_defect_that_was_not_run_is_named_in_the_reason(self):
        ok, reason = self.judge(dict(one='killed'), allow=[f'{self.SPEC}:two'])
        self.assertEqual((ok, f'not run, by name: {self.SPEC}:two' in reason), (True, True), reason)
        ok, reason = self.judge(dict(one='killed'), allow=[f'{self.SPEC}:three'])
        self.assertEqual((ok, 'names no defect' in reason), (False, True), reason)

    def test_a_record_of_another_version_of_a_spec_is_refused(self):
        ok, reason = self.judge(dict(one='killed', two='killed'), sha='0' * 64)
        self.assertEqual((ok, 'another version' in reason), (False, True), reason)


class CheckoutUntouched(unittest.TestCase):
    '''The real check over a tiny repository that holds the real mutate.py, then one that writes into the checkout.'''

    def test_a_file_left_changed_added_or_removed_is_refused(self):
        same = dict(one='1', two='2')
        self.assertIn('2 tracked files held', checks.judge_untouched(same, same, same))
        for held in (dict(same, two='3'), dict(one='1'), dict(same, three='3')):
            for when, args in (('while a defect was planted', (same, held, same)), ('after the run', (same, same, held))):
                with self.subTest(held=held, when=when), self.assertRaises(checks.Fail) as caught:
                    checks.judge_untouched(*args)
                self.assertIn(f'1 tracked files differed {when}', str(caught.exception))

    def test_a_run_that_touches_the_checkout_only_while_a_defect_is_planted_is_refused(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        for name in ('scripts/testing/mutate.py', 'scripts/lib/files.py', checks.WATCHED):
            (root/name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT/name, root/name)
        for argv in (['init', '--quiet'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@t.invalid', '-c',
                                                          'commit.gpgsign=false', 'commit', '--quiet', '-m', 'made']):
            subprocess.run(['git', '-C', str(root), '-c', 'maintenance.auto=false', '-c', 'gc.auto=0', *argv], check=True, capture_output=True)
        context = SimpleNamespace(root=root)
        ok, reason = checks.run_check(checks.checkout_untouched, context)
        self.assertEqual((ok, reason.startswith('3 tracked files held the same bytes')), (True, True), reason)
        source = (root/'scripts/testing/mutate.py').read_text()
        for old, new in (("                path.write_bytes(text.replace(entry['old'], entry['new']).encode())\n",
                          "                (ROOT / entry['file']).write_bytes(b'touched')\n"),
                         ("                if not restore(copy, path, original):\n",
                          "                (ROOT / entry['file']).write_bytes(original)\n")):
            self.assertEqual(source.count(old), 1)
            source = source.replace(old, old + new if 'write_bytes(text' in old else new + old)
        (root/'scripts/testing/mutate.py').write_text(source)
        ok, reason = checks.run_check(checks.checkout_untouched, context)
        self.assertEqual((ok, 'differed while a defect was planted' in reason), (False, True), reason)


if __name__ == '__main__':
    unittest.main()

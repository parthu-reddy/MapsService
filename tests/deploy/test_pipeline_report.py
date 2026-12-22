"""pipeline_report.py over recorded GitHub responses (tests/deploy/fixtures/pipeline, trimmed from real runs of
19-22 December 2026). No network, no evidence tree and no git history are needed."""
import contextlib
import importlib.util
import io
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent/'fixtures/pipeline'
spec = importlib.util.spec_from_file_location('pipeline_report', ROOT/'scripts/deploy/pipeline_report.py')
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)

BASE, HEAD = 'b' * 40, '9440bd33605598fa0ce4d86dbce99710d29877cc'
CHECKS, PUBLISH, REFUSED, FAILED, RETRIED = 51019973941, 51022069134, 50984589262, 51017506342, 50425286535


def recorded(name):
    return json.loads((FIXTURES/f'{name}.json').read_text())


def row(run_id, created, names, sha=HEAD, conclusion=None):
    """A `gh run list` row and the recorded attempts behind it."""
    attempts = [recorded(name) for name in names]
    last = attempts[-1]['run']
    listed = dict(databaseId=run_id, status=last['status'], conclusion=conclusion or last['conclusion'],
                  createdAt=created, headSha=sha, attempt=len(attempts))
    return listed, attempts


class GitHub:
    """Answers the three questions the report asks, from fixtures. Anything else fails the test."""

    def __init__(self, checks=(), publish=()):
        self.lists = {'foundation.yml': [r for r, _ in checks], 'publish-images.yml': [r for r, _ in publish]}
        self.attempts = {(r['databaseId'], n + 1): a for r, many in (*checks, *publish) for n, a in enumerate(many)}
        self.logs = {a['jobs']['jobs'][0]['id']: (FIXTURES/f'{name}.log').read_text()
                     for name, a in ((n, recorded(n)) for n in ('clean_checks', 'failed_checks', 'retried_3'))}
        self.broken, self.calls = set(), []

    def __call__(self, argv):
        self.calls.append(argv)
        if argv[:2] == ['run', 'list']:
            workflow = argv[argv.index('-w') + 1]
            if workflow in self.broken:
                raise report.Unknown('gh_failed')
            return json.dumps(self.lists[workflow])
        assert argv[0] == 'api' and len(argv) == 2, f'only GET is allowed: {argv}'
        parts = argv[1].split('?')[0].split('/')[3:]
        if parts[-1] in self.broken:
            return '<html>bad gateway</html>'
        if parts[0] == 'check-runs':
            return (FIXTURES/'refused_checks.annotations.json').read_text()
        if parts[1] == 'jobs':
            return self.logs[int(parts[2])]
        attempt = self.attempts[int(parts[2]), int(parts[4])]
        return json.dumps(attempt['jobs' if parts[-1] == 'jobs' else 'run'])


def epoch(text):
    return int(datetime.strptime(text, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc).timestamp())


class FakeGit:
    """`git log --format=%x00%H %ct %ae --name-only base..head`."""

    def __init__(self, *commits):
        self.commits, self.asked = commits, []

    def __call__(self, argv):
        self.asked.append(argv[-1])
        return ''.join(f'\x00{sha} {epoch(at)} {author}\n\n' + '\n'.join(paths) + '\n'
                       for sha, at, author, paths in self.commits)


GIT = FakeGit(
    ('p' * 40, '2026-12-22T01:00:00Z', report.PINS_AUTHOR, ['deploy/pins/app.env']),
    ('d' * 40, '2026-12-22T02:00:00Z', 'a@b', ['docs/x.md', 'internal/a/a_test.go', 'deploy/pins/app.env']),
    ('1' * 40, '2026-12-22T06:00:00Z', 'a@b', ['internal/a/a.go']),
    ('2' * 40, '2026-12-22T08:00:00Z', 'a@b', ['scripts/deploy/stack.py']))


class Case(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        self.evidence = self.tmp/'evidence'
        (self.evidence/'stack').mkdir(parents=True)

    def deploy(self, started, finished, pins, passed=True, **extra):
        body = dict(schema_version=1, kind='deploy', pins_sha256=pins, started=started, passed=passed, **extra)
        (self.evidence/f'stack/{finished}-deploy.json').write_text(json.dumps(body))

    def history(self):
        """The publishing deploy before the one under test, at BASE."""
        self.deploy('20261221T000000Z', '20261221T000500Z', 'first')
        self.deploy('20261222T000000Z', '20261222T000500Z', 'old')
        return row(1, '2026-12-21T23:00:00Z', ['clean_publish'], sha=BASE)

    def build(self, github, **options):
        return report.build(self.evidence, ask=github, run_git=options.pop('git', GIT), **options)


class CleanShip(Case):
    def github(self):
        earlier = self.history()
        self.deploy('20261222T093158Z', '20261222T093738Z', 'new', elapsed_ms=339500,
                    stage_ms={'pull': 61000, 'up': 120500}, recreated=['a', 'b'])
        return GitHub(checks=[row(CHECKS, '2026-12-22T09:16:16Z', ['clean_checks'])],
                      publish=[row(PUBLISH, '2026-12-22T09:26:55Z', ['clean_publish']), earlier])

    def test_times_are_githubs_to_the_second(self):
        ship = self.build(self.github(), last=1)['ships'][-1]
        self.assertEqual((ship['checks_seconds'], ship['publish_seconds'], ship['deploy_seconds']), (623, 296, 339.5))
        self.assertEqual(ship['runs'][0]['jobs'], {'verify': 617})
        self.assertEqual(ship['waits'], dict(checks_to_publish_seconds=16, publish_to_deploy_seconds=7))
        self.assertEqual(ship['deploy_stage_seconds'], {'pull': 61, 'up': 120.5})
        self.assertEqual((ship['published'], ship['commit'], ship['refused_runs'], ship['failed_runs']), (True, HEAD, 0, 0))

    def test_stage_seconds_come_from_the_stage_lines(self):
        stages = self.build(self.github(), last=1)['ships'][-1]['runs'][0]['stage_seconds']
        self.assertEqual(len(stages), 20)
        self.assertEqual(stages['performance-node'], 338)

    def test_oldest_served_commit_skips_pins_tests_and_documents(self):
        git = FakeGit(*GIT.commits)
        ship = self.build(self.github(), git=git, last=1)['ships'][-1]
        self.assertEqual(git.asked, [f'{BASE}..{HEAD}'])
        self.assertEqual((ship['oldest_commit'], ship['oldest_commit_status']), ('1' * 40, 'found'))
        self.assertEqual(ship['commit_to_live_seconds'], epoch('2026-12-22T09:37:38Z') - epoch('2026-12-22T06:00:00Z'))

    def test_completed_runs_are_read_once(self):
        cache, first = self.tmp/'cache', self.github()
        before = self.build(first, cache=cache)
        second = GitHub()
        second.lists = first.lists
        self.assertEqual(self.build(second, cache=cache), before)
        self.assertEqual([c[:2] for c in second.calls], [['run', 'list']] * 2)

    def test_table_names_the_ship(self):
        text = report.table(self.build(self.github(), last=1))
        self.assertIn('9440bd336', text)
        self.assertIn('623', text)


class Runs(Case):
    def ship(self, github):
        self.deploy('20261222T093158Z', '20261222T093738Z', 'new')
        return self.build(github, last=1)['ships'][-1]

    def test_a_refused_run_is_not_a_failed_one(self):
        ship = self.ship(GitHub(checks=[row(REFUSED, '2026-12-22T05:50:25Z', ['refused_checks'])]))
        self.assertEqual((ship['refused_runs'], ship['failed_runs']), (1, 0))
        self.assertEqual((ship['runs'][0]['outcome'], ship['runs'][0]['refused_reason']), ('refused', 'billing'))
        self.assertEqual((ship['runs'][0]['failed'], ship['checks_seconds']), ([], None))

    def test_a_short_run_that_ran_a_step_failed(self):
        listed, attempts = row(REFUSED, '2026-12-22T05:50:25Z', ['refused_checks'])
        attempts[0]['jobs']['jobs'][0].update(runner_id=7, steps=[dict(
            number=3, name='gate', conclusion='failure', started_at='2026-12-22T05:50:27Z')])
        ship = self.ship(GitHub(checks=[(listed, attempts)]))
        self.assertEqual((ship['refused_runs'], ship['failed_runs']), (0, 1))
        self.assertEqual(ship['runs'][0]['failed'], [dict(job='verify', step=3)])

    def test_a_failed_check_names_its_stage(self):
        ship = self.ship(GitHub(checks=[row(FAILED, '2026-12-22T09:03:44Z', ['failed_checks'])]))
        self.assertEqual((ship['refused_runs'], ship['failed_runs']), (0, 1))
        self.assertEqual(ship['runs'][0]['stages'], ['foundation'])
        self.assertEqual(ship['runs'][0]['failed'], [dict(job='verify', step=15)])

    def test_every_attempt_of_a_retried_run_is_counted(self):
        github = GitHub(checks=[row(RETRIED, '2026-12-19T01:27:06Z', ['retried_1', 'retried_2', 'retried_3'])])
        ship = self.ship(github)
        self.assertEqual([r['outcome'] for r in ship['runs']], ['refused', 'refused', 'passed'])
        self.assertEqual((ship['refused_runs'], ship['failed_runs']), (2, 0))
        last = recorded('retried_3')['run']
        self.assertEqual(ship['checks_seconds'], epoch(last['updated_at']) - epoch(last['run_started_at']))

    def test_a_failed_deploy_is_an_attempt_of_the_next_ship(self):
        self.deploy('20261222T090000Z', '20261222T090100Z', 'new', passed=False, failed_stage='up', error='x')
        ship = self.ship(GitHub())
        self.assertEqual(ship['failed_deploys'], [dict(started='20261222T090000Z', stage='up', seconds=60)])

    def test_work_after_the_last_deploy_is_shown_as_not_deployed(self):
        self.deploy('20261222T000000Z', '20261222T000500Z', 'old')
        ships = self.build(GitHub(checks=[row(FAILED, '2026-12-22T09:03:44Z', ['failed_checks'])]))['ships']
        self.assertEqual([s['deployed'] for s in ships], [True, False])
        self.assertEqual(ships[-1]['failed_runs'], 1)


class NoPublish(Case):
    def test_a_run_at_the_edge_of_two_ships_belongs_to_exactly_one(self):
        edge = report.when('20261222T093158Z')
        self.assertTrue(report.inside(edge, None, edge))
        self.assertFalse(report.inside(edge, edge, None))

    def test_a_deploy_without_a_publish(self):
        earlier = self.history()
        self.deploy('20261222T093158Z', '20261222T093738Z', 'old')
        ship = self.build(GitHub(checks=[row(CHECKS, '2026-12-22T09:16:16Z', ['clean_checks'])],
                                 publish=[earlier]), last=1)['ships'][-1]
        self.assertEqual((ship['published'], ship['publish_seconds'], ship['commit']), (False, None, HEAD))
        self.assertEqual(ship['oldest_commit'], '2' * 40)  # Go code goes live only with a publish
        self.assertEqual(ship['waits'], dict(checks_to_publish_seconds=None, publish_to_deploy_seconds=None))


class UnknownAnswers(Case):
    def github(self):
        self.deploy('20261222T093158Z', '20261222T093738Z', 'new')
        return GitHub(checks=[row(CHECKS, '2026-12-22T09:16:16Z', ['clean_checks'])])

    def test_a_missing_run_list_is_unknown_not_zero(self):
        github = self.github()
        github.broken = {'foundation.yml'}
        result = self.build(github)
        ship = result['ships'][-1]
        self.assertEqual(result['problems'], ['foundation.yml runs unknown: gh_failed'])
        self.assertEqual((ship['refused_runs'], ship['failed_runs'], ship['checks_seconds'], ship['runs']),
                         (None, None, None, None))
        self.assertIn('?', report.table(result))

    def test_a_malformed_answer_is_unknown_and_not_cached(self):
        github, cache = self.github(), self.tmp/'cache'
        github.broken = {'jobs'}
        ship = self.build(github, cache=cache)['ships'][-1]
        self.assertEqual(ship['runs'][0]['outcome'], 'unknown')
        self.assertEqual((ship['refused_runs'], ship['failed_runs'], ship['checks_seconds']), (None, None, None))
        self.assertEqual(list(cache.glob('*.json')), [])

    def test_a_log_that_is_gone_keeps_the_run_and_loses_only_its_stages(self):
        github = self.github()
        ask = lambda argv: github(argv) if not argv[-1].endswith('/logs') else (_ for _ in ()).throw(report.Unknown('gone'))
        run = self.build(ask)['ships'][-1]['runs'][0]
        self.assertEqual((run['outcome'], run['seconds'], run['stage_seconds']), ('passed', 623, None))

    def test_a_cut_off_run_list_is_unknown(self):
        github = self.github()
        self.deploy('20261201T000000Z', '20261201T000500Z', 'old')
        github.lists['foundation.yml'] *= report.LIST_LIMIT  # as long as `gh` was asked for: older runs may be missing
        first = self.build(github)['ships'][0]
        self.assertEqual((first['runs'], first['failed_runs']), (None, None))


class Receipts(Case):
    def test_an_old_deploy_receipt_has_whole_seconds_and_no_parts(self):
        self.deploy('20261222T093158Z', '20261222T093738Z', 'new')
        ship = self.build(GitHub())['ships'][-1]
        self.assertEqual((ship['deploy_seconds'], ship['deploy_stage_seconds'], ship['ship_receipts']), (340, None, []))

    def test_a_ship_receipt_is_joined_to_its_deploy(self):
        self.deploy('20261222T093158Z', '20261222T093738Z', 'new', public_origin='https://host.example')
        (self.evidence/'ship').mkdir()
        (self.evidence/'ship/20261222T093800Z-ship.json').write_text(json.dumps(dict(
            schema_version=1, kind='ship', started='20261222T091600Z', finished='20261222T093800Z', elapsed_ms=1320000,
            commit=HEAD, skip_publish=False, passed=False, error_kind='not an identifier: 10.0.0.1',
            stages=[dict(name='foundation', elapsed_ms=640000, run_id=CHECKS, error_kind=None)])))
        result = self.build(GitHub())
        self.assertEqual(result['ships'][-1]['ship_receipts'][0]['stages'],
                         [dict(name='foundation', seconds=640, run_id=CHECKS, error_kind=None)])
        self.assertNotIn('10.0.0.1', json.dumps(result))
        self.assertNotIn('host.example', json.dumps(result))

    def test_an_unreadable_receipt_is_named(self):
        self.deploy('20261222T093158Z', '20261222T093738Z', 'new')
        (self.evidence/'stack/20261222T100000Z-deploy.json').write_text('{')
        self.assertEqual(self.build(GitHub())['unreadable_receipts'], ['20261222T100000Z-deploy.json'])


class PinnedManifests(Case):
    COMPOSE, CI = 'deploy/compose.production.json', 'scripts/dev/ci.py'

    def write(self, name, body):
        path = self.tmp/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(body))

    def setUp(self):
        super().setUp()
        self.write(report.LEDGER, dict(rows=[dict(scenario_id='A', status='passed',
                                                  verified_receipt='evidence/P1/deep/er/manifest.json')]))
        self.write(report.STATE, dict(work_packages={'W': dict(evidence_path='evidence/P1/W/manifest.json')},
                                      scenarios={}))
        manifest = lambda inputs, artifacts=(): dict(inputs_sha256=inputs, artifacts=[dict(path=p) for p in artifacts])
        self.write('evidence/P1/deep/er/manifest.json', manifest({self.COMPOSE: 'x'}))
        self.write('evidence/P1/W/manifest.json', manifest({self.CI: 'x'}))
        self.write('evidence/P1/scenarios/S/manifest.json', manifest({}, [self.COMPOSE]))
        self.write('evidence/P1/R/manifest.json', manifest({'evidence/P1/R/inputs/scripts/dev/ci.py.snapshot': 'x'}))
        (self.tmp/report.RECEIPTS_FILE).parent.mkdir(parents=True)

    def run_receipts(self, check):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return report.receipts(self.tmp, self.tmp, check)

    def test_every_pinning_manifest_is_listed_with_its_ledger_row(self):
        document = json.loads(report.receipts_text(report.scan_receipts(self.tmp, self.tmp)))
        self.assertEqual(document['files'][self.COMPOSE]['manifests'],
                         ['evidence/P1/deep/er/manifest.json', 'evidence/P1/scenarios/S/manifest.json'])
        self.assertEqual(document['files'][self.COMPOSE]['current_ledger_rows'], 1)
        self.assertEqual(document['files'][self.CI]['manifests'], ['evidence/P1/W/manifest.json'])
        self.assertEqual(document['manifests']['evidence/P1/W/manifest.json'],
                         dict(ledger_row=None, ledger_status=None, in_state=True))
        self.assertEqual(sorted(document['files']), sorted(report.CHANGED))

    def test_check_fails_when_a_manifest_is_omitted(self):
        self.assertEqual(self.run_receipts(False), 0)
        self.assertEqual(self.run_receipts(True), 0)
        held = self.tmp/report.RECEIPTS_FILE
        document = json.loads(held.read_text())
        document['files'][self.COMPOSE]['manifests'].pop()
        held.write_text(report.receipts_text(document))
        self.assertEqual(self.run_receipts(True), 1)

    def test_a_recorded_manifest_that_cannot_be_read_stops_the_scan(self):
        (self.tmp/'evidence/P1/W/manifest.json').unlink()
        with self.assertRaises(report.Unknown):
            report.scan_receipts(self.tmp, self.tmp)

    def test_no_evidence_tree_is_an_error_not_an_empty_list(self):
        with self.assertRaises(report.Unknown):
            report.scan_receipts(self.tmp, self.tmp/'absent')


if __name__ == '__main__':
    unittest.main()

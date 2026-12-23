"""pipeline_report.py over recorded GitHub responses (tests/deploy/fixtures/pipeline, trimmed from real runs of
19-22 December 2026). No network, no evidence tree and no git history are needed.

The parallel_* fixtures are hand-made (one job per check group and a `verify` job): no such run existed on GitHub when
they were written. Replace them with a recorded run once one exists."""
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
PARALLEL = 990000000000  # a made-up run ID for the hand-made parallel fixtures
GROUPS = ('quick', 'go', 'web', 'performance', *(f'performance-node-{n}' for n in (1, 2, 3, 4)))
STAGES = dict(quick=('repository-guard', 'foundation', 'map-contracts', 'browser-scopes', 'contracts-check',
                     'maintenance', 'deploy'),
              go=('go-modules', 'go-vet', 'integration-compile', 'go-race', 'proxy-module', 'http-contract'),
              web=('api-types', 'web-build'), performance=('performance',),
              **{g: (g,) for g in GROUPS if g.startswith('performance-node-')})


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
        for name in ('parallel_clean', 'parallel_failed', 'parallel_cancelled', 'parallel_skipped'):
            for job in recorded(name)['jobs']['jobs']:
                if job['name'] != 'verify':
                    log = 'go_failed' if (name, job['name']) == ('parallel_failed', 'go') else job['name']
                    self.logs[job['id']] = (FIXTURES/f'parallel_{log}.log').read_text()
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
        # The deploy waits for the pins (09:30:12), not for the end of the run (09:31:51).
        self.assertEqual((ship['pins_seconds'], ship['waits']),
                         (197, dict(checks_to_publish_seconds=16, publish_to_deploy_seconds=106)))
        self.assertEqual((ship['checks_in_publish'], ship['runs'][1]['checks_seconds'], ship['runs'][1]['setup_seconds']),
                         (False, None, {}))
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


class ParallelRuns(Case):
    def read(self, name, edit=None, ask=None, **options):
        listed, attempts = row(PARALLEL, '2026-12-23T10:00:00Z', [name])
        if edit:
            edit({j['name']: j for j in attempts[0]['jobs']['jobs']})
        self.deploy('20261223T110000Z', '20261223T110500Z', 'new')
        self.github = GitHub(checks=[(listed, attempts)])
        return self.build(ask(self.github) if ask else self.github, **options)

    def run_of(self, name, edit=None, **options):
        return self.read(name, edit, **options)['ships'][-1]['runs'][0]

    def log_gone(self, *names):
        ids = {f'/actions/jobs/{j["id"]}/logs' for j in recorded('parallel_clean')['jobs']['jobs'] if j['name'] in names}

        def wrap(github):
            def ask(argv):
                if any(argv[-1].endswith(end) for end in ids):
                    raise report.Unknown('gone')
                return github(argv)
            return ask
        return wrap

    def test_every_groups_stages_are_added_up(self):
        run = self.run_of('parallel_clean')
        self.assertEqual(sorted(run['stage_seconds']), sorted(s for group in GROUPS for s in STAGES[group]))
        self.assertEqual((run['stage_seconds']['repository-guard'], run['stage_seconds']['go-race'],
                          run['stage_seconds']['performance-node-2']), (5, 62, 90))
        self.assertEqual((run['outcome'], run['stages'], run['unreported']), ('passed', [], []))
        self.assertEqual(sorted(run['jobs']), sorted((*GROUPS, 'verify')))

    def test_time_is_wall_time_and_setup_is_per_job(self):
        run = self.run_of('parallel_clean')
        jobs = {j['name']: j for j in recorded('parallel_clean')['jobs']['jobs']}
        self.assertEqual(run['span_seconds'], epoch(jobs['verify']['completed_at']) -
                         min(epoch(j['started_at']) for j in jobs.values()))
        self.assertLess(run['span_seconds'], sum(run['jobs'].values()))
        # go and web set up until their first check, a step of their own before ci.py.
        self.assertEqual(run['setup_seconds'], {'quick': 60, 'go': 40, 'web': 40, 'performance': 20,
                                                **{f'performance-node-{n}': 15 for n in (1, 2, 3, 4)}})

    def test_an_old_single_job_run_has_the_same_fields(self):
        self.deploy('20261222T093158Z', '20261222T093738Z', 'new')
        run = self.build(GitHub(checks=[row(CHECKS, '2026-12-22T09:16:16Z', ['clean_checks'])]))['ships'][-1]['runs'][0]
        self.assertEqual((run['span_seconds'], run['unreported'], list(run['setup_seconds'])), (617, [], ['verify']))

    def test_a_failed_group_names_its_stage_and_job(self):
        ship = self.read('parallel_failed')['ships'][-1]
        run = ship['runs'][0]
        self.assertEqual((ship['failed_runs'], run['stages'], run['unreported']), (1, ['go-race'], []))
        self.assertEqual([f['job'] for f in run['failed']], ['go', 'verify'])
        self.assertIn('failed go-race', report.table(dict(ships=[ship], problems=[], unreadable_receipts=[])))

    def test_a_cancelled_group_is_named_as_not_reported(self):
        result = self.read('parallel_cancelled')
        run = result['ships'][-1]['runs'][0]
        self.assertEqual((run['outcome'], run['unreported']), ('failed', ['performance']))
        self.assertNotIn('performance', run['stage_seconds'])
        self.assertEqual(run['stage_seconds']['performance-node-1'], 87)
        self.assertIn('no stages from performance', report.table(result))

    def test_a_skipped_group_is_named_as_not_reported(self):
        result = self.read('parallel_skipped')
        run = result['ships'][-1]['runs'][0]
        self.assertEqual((run['outcome'], run['unreported'], run['setup_seconds']['web']), ('failed', ['web'], None))
        self.assertNotIn('web', run['jobs'])
        self.assertNotIn('web-build', run['stage_seconds'])
        self.assertIn('no stages from web', report.table(result))

    def test_one_missing_log_leaves_the_stages_unknown_and_uncached(self):
        cache = self.tmp/'cache'
        result = self.read('parallel_clean', ask=self.log_gone('web'), cache=cache)
        run = result['ships'][-1]['runs'][0]
        self.assertEqual((run['outcome'], run['stage_seconds'], run['unreported']), ('passed', None, ['web']))
        self.assertEqual(list(cache.glob('*.json')), [])
        self.assertIn('no stages from web', report.table(result))

    def test_two_jobs_reporting_one_stage_are_not_added_over_each_other(self):
        def twice(github):
            jobs = {j['name']: j['id'] for j in recorded('parallel_clean')['jobs']['jobs']}
            github.logs[jobs['web']] = github.logs[jobs['performance']]
            return github
        run = self.run_of('parallel_clean', ask=twice)
        self.assertIsNone(run['stage_seconds'])
        self.assertEqual(len(run['unreported']), 1)

    def test_a_run_without_a_finished_verify_has_no_wall_time(self):
        run = self.run_of('parallel_clean', lambda jobs: jobs['verify'].update(conclusion='cancelled'))
        self.assertIsNone(run['span_seconds'])

    def test_a_job_kept_from_an_earlier_attempt_does_not_stretch_the_wall_time(self):
        expected = self.run_of('parallel_clean')['span_seconds']
        run = self.run_of('parallel_clean', lambda jobs: jobs['go'].update(started_at='2026-12-23T08:00:00Z'))
        self.assertEqual(run['span_seconds'], expected)


def published_with_checks(edit=None):
    """A publish run whose `checks` job called foundation-checks: the gate, a build, pins and cleanup of the recorded
    publish run moved to the hour of the hand-made parallel checks, whose jobs it lists as `checks / <name>`."""
    held = recorded('clean_publish')
    times = dict(gate=('10:00:04', '10:00:15'), app=('10:00:20', '10:01:48'), pins=('10:03:33', '10:03:45'),
                 cleanup=('10:03:48', '10:05:00'))
    held['run'].update(run_started_at='2026-12-23T10:00:00Z', updated_at='2026-12-23T10:05:02Z')
    for job in held['jobs']['jobs']:
        start, end = (f'2026-12-23T{t}Z' for t in times[job['name']])
        job.update(started_at=start, completed_at=end)
        for step in job['steps']:
            step['started_at'] = start
    held['jobs']['jobs'] += [dict(j, name='checks / ' + j['name']) for j in recorded('parallel_clean')['jobs']['jobs']]
    if edit:
        edit(held['run'], {j['name']: j for j in held['jobs']['jobs']})
    listed = dict(databaseId=PARALLEL, status=held['run']['status'], conclusion=held['run']['conclusion'], headSha=HEAD,
                  createdAt=held['run']['run_started_at'], attempt=1)
    return listed, [held]


class ChecksInsideThePublishRun(Case):
    def ship(self, edit=None, checks=(), **options):
        self.deploy('20261223T100352Z', '20261223T100900Z', 'new')
        self.github = GitHub(checks=checks, publish=[published_with_checks(edit)])
        return self.build(self.github, last=1, **options)['ships'][-1]

    def test_the_checks_of_a_publish_run_are_read_like_a_checks_run(self):
        run = self.ship()['runs'][0]
        self.assertEqual(sorted(run['stage_seconds']), sorted(s for group in GROUPS for s in STAGES[group]))
        self.assertEqual((run['stage_seconds']['go-race'], run['stages'], run['unreported']), (62, [], []))
        self.assertEqual(sorted(run['setup_seconds']), sorted(GROUPS))  # `verify` only judges the groups
        self.assertEqual(run['setup_seconds']['quick'], 60)
        self.assertEqual((run['checks_seconds'], run['pins_seconds'], run['seconds'], run['span_seconds']),
                         (209, 225, 302, 205))
        self.assertEqual((run['jobs']['checks / go'], run['jobs']['pins']), (193, 12))
        self.assertNotIn('unprintable', run['jobs'])

    def test_a_ship_takes_its_checks_time_from_it_and_waits_from_pins(self):
        ship = self.ship()
        self.assertEqual((ship['checks_seconds'], ship['pins_seconds'], ship['publish_seconds'], ship['checks_in_publish']),
                         (209, 225, 302, True))
        self.assertEqual(ship['waits'], dict(checks_to_publish_seconds=None, publish_to_deploy_seconds=7))
        text = report.table(dict(ships=[ship], problems=[], unreadable_receipts=[]))
        head, row = (line.split('  ') for line in text.splitlines()[:2])
        cells = dict(zip(filter(None, map(str.strip, head)), filter(None, map(str.strip, row))))
        self.assertEqual((cells['checks s'], cells['pins s'], cells['wait pub s'], cells['wait dep s']),
                         ('209', '225', '-', '7'))
        self.assertIn('first job to verify 205 s', text)

    def test_a_checks_run_beside_the_ship_does_not_replace_the_checks_it_waited_for(self):
        ship = self.ship(checks=[row(CHECKS, '2026-12-23T09:00:00Z', ['clean_checks'])])
        self.assertEqual((ship['checks_seconds'], ship['checks_in_publish'], ship['pins_seconds']), (209, True, 225))

    def test_a_run_that_failed_after_pins_still_gives_the_times_up_to_them(self):
        def cleanup_failed(run, jobs):
            run['conclusion'] = jobs['cleanup']['conclusion'] = 'failure'
        ship = self.ship(cleanup_failed)
        self.assertEqual((ship['checks_seconds'], ship['pins_seconds'], ship['publish_seconds']), (209, 225, None))
        self.assertEqual(ship['waits']['publish_to_deploy_seconds'], 7)

    def test_a_ship_whose_cleanup_failed_is_a_publish_of_the_commit_in_its_receipt(self):
        def cleanup_failed(run, jobs):
            run['conclusion'] = jobs['cleanup']['conclusion'] = 'failure'
        (self.evidence/'ship').mkdir(exist_ok=True)
        for passed, skipped, early, expected in (
                (True, False, False, (True, HEAD)), (False, False, False, (False, HEAD)),
                (True, True, False, (False, HEAD)), (True, False, True, (False, None))):  # ended early: not published
            with self.subTest(passed=passed, skip_publish=skipped, nothing_to_ship=early):
                (self.evidence/'ship/20261223T101000Z-ship.json').write_text(json.dumps(dict(
                    schema_version=1, kind='ship', started='20261223T095800Z', finished='20261223T101000Z', elapsed_ms=720000,
                    commit=HEAD, skip_publish=skipped, nothing_to_ship=early, passed=passed,
                    error_kind=None if passed else 'deploy_failed', stages=[])))
                ship = self.ship(cleanup_failed)
                self.assertEqual((ship['published'], ship['commit']), expected)

    def test_a_run_still_cleaning_up_has_its_pins_and_is_read_again(self):
        def running(run, jobs):
            run.update(status='in_progress', conclusion=None)
            jobs['cleanup'].update(conclusion=None, completed_at=None)
        cache = self.tmp/'cache'
        ship = self.ship(running, cache=cache)
        self.assertEqual((ship['runs'][0]['outcome'], ship['pins_seconds'], ship['checks_seconds']), ('running', 225, 209))
        self.assertEqual(list(cache.glob('*.json')), [])

    def test_a_failed_check_names_its_job_and_stage_and_there_are_no_pins(self):
        def failed(run, jobs):
            run['conclusion'] = 'failure'
            held = {j['name']: j for j in recorded('parallel_failed')['jobs']['jobs']}
            for name, job in held.items():
                jobs[f'checks / {name}'].update(job, name=f'checks / {name}')
            jobs['pins']['conclusion'] = jobs['cleanup']['conclusion'] = 'skipped'
        ship = self.ship(failed)
        run = ship['runs'][0]
        self.assertEqual((run['outcome'], run['stages'], run['pins_seconds']), ('failed', ['go-race'], None))
        self.assertEqual([f['job'] for f in run['failed']], ['checks / go', 'checks / verify'])
        self.assertEqual((ship['pins_seconds'], ship['checks_seconds']), (None, None))

    def test_pins_carried_over_from_an_earlier_attempt_are_not_this_attempts(self):
        def carried(run, jobs):
            run['run_started_at'] = '2026-12-23T11:00:00Z'
        run = self.ship(carried)['runs'][0]
        self.assertEqual((run['pins_seconds'], run['checks_seconds']), (None, None))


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

    def test_a_ship_with_nothing_to_ship_is_not_a_ship_after_the_last_deploy(self):
        self.deploy('20261222T093158Z', '20261222T093738Z', 'new')
        (self.evidence/'ship').mkdir()
        (self.evidence/'ship/20261222T100100Z-ship.json').write_text(json.dumps(dict(
            schema_version=1, kind='ship', started='20261222T100000Z', finished='20261222T100100Z', elapsed_ms=60000,
            commit=HEAD, skip_publish=False, nothing_to_ship=True, passed=True, error_kind=None, stages=[])))
        self.assertEqual([s['deployed'] for s in self.build(GitHub())['ships']], [True])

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

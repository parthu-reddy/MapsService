"""scripts/deploy/ship.py: every wait is bounded, looks runs up by the full sha, and fails with a named error_kind.

On 5 December 2026 a shell chain asked `gh run list -c <short sha>`, which gh never matches, and waited four hours."""
import contextlib
import io
import json
import os
import signal
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

sys.path[:0] = [str(Path(__file__).resolve().parents[2]/folder) for folder in ('scripts/deploy', 'scripts/testing')]
import ship  # noqa: E402

SHA = 'd291e50cc4ea21c536370541cf11a1a5e934da1a'


def preflight(passed=True):
    return mock.patch.object(ship.preflight, 'preflight', return_value=passed)


def pinned(stale=()):
    return mock.patch.object(ship, 'stale_pins', return_value=list(stale))


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Child:
    """A fake `stack.py web` process. `code` None: it is still running until it is killed."""

    def __init__(self, code=0, order=None):
        self.pid, self.code, self.order, self.killed = 4242, code, [] if order is None else order, False

    def wait(self, timeout=None):
        self.order.append(('web_wait', timeout))
        if self.code is None and not self.killed:
            raise ship.subprocess.TimeoutExpired('web', timeout)
        return -9 if self.killed else self.code


def planned(nothing=None):
    """No test of ship() makes the plan's copy or asks the server, except where it says what the plan found."""
    return mock.patch.object(ship, 'nothing_to_ship', return_value=nothing)


def unmeasured():
    """No staging measurement runs; test_ship_status.py tests the question itself."""
    return mock.patch.object(ship, 'refuse_measurement')


def web_child():
    """No test of ship() starts the real web build."""
    return mock.patch.object(ship.subprocess, 'Popen', return_value=Child())


def gh(sequence):
    """A fake `ship.run` returning each listing in turn (the last one repeats)."""
    calls = []

    def fake(argv, check=True):
        calls.append(argv)
        return json.dumps(sequence[min(len(calls)-1, len(sequence)-1)])
    return fake, calls


class Wait(unittest.TestCase):
    def call(self, sequence, deadline=600):
        clock = Clock()
        fake, calls = gh(sequence)
        with mock.patch.object(ship, 'run', fake):
            return ship.wait('foundation.yml', SHA, deadline, clock.sleep, clock), calls

    def test_a_short_sha_is_refused_before_gh_is_asked(self):
        with self.assertRaises(AssertionError):
            ship.runs('foundation.yml', SHA[:9])

    def test_the_lookup_passes_the_full_sha(self):
        done = [{'databaseId': 7, 'status': 'completed', 'conclusion': 'success', 'createdAt': '2026-12-05T23:47:27Z'}]
        run_id, calls = self.call([done])
        self.assertEqual(run_id, 7)
        self.assertEqual(calls[0][calls[0].index('--commit')+1], SHA)

    def test_no_run_appearing_fails_as_missing_not_forever(self):
        with self.assertRaises(ship.Failed) as caught:
            self.call([[]])
        self.assertEqual(caught.exception.kind, 'foundation_missing')

    def test_a_run_that_never_finishes_times_out(self):
        running = [{'databaseId': 8, 'status': 'in_progress', 'conclusion': '', 'createdAt': '2026-12-05T23:47:27Z'}]
        with self.assertRaises(ship.Failed) as caught:
            self.call([running], deadline=300)
        self.assertEqual(caught.exception.kind, 'foundation_timeout')

    def test_a_failed_run_fails(self):
        failed = [{'databaseId': 9, 'status': 'completed', 'conclusion': 'failure', 'createdAt': '2026-12-05T23:47:27Z'}]
        with self.assertRaises(ship.Failed) as caught:
            self.call([failed])
        self.assertEqual(caught.exception.kind, 'foundation_failed')

    def test_a_failed_poll_is_retried_not_fatal(self):
        # 7 Dec 2026: one failed `gh run list` while publish-images 47765037117 was running ended the ship; the run
        # itself went on to succeed.
        done = [{'databaseId': 5, 'status': 'completed', 'conclusion': 'success', 'createdAt': '2026-12-07T06:35:57Z'}]
        clock, calls = Clock(), []

        def flaky(argv, check=True):
            calls.append(argv)
            if len(calls) <= ship.POLL_FAILURES:
                raise ship.Failed('command_failed', 'gh run list')
            return json.dumps(done)
        with mock.patch.object(ship, 'run', flaky):
            self.assertEqual(ship.wait('foundation.yml', SHA, 600, clock.sleep, clock), 5)
        self.assertEqual(len(calls), ship.POLL_FAILURES+1)

    def test_polls_that_keep_failing_end_as_unobservable(self):
        clock = Clock()

        def broken(argv, check=True):
            raise ship.Failed('command_failed', 'gh run list')
        with mock.patch.object(ship, 'run', broken):
            with self.assertRaises(ship.Failed) as caught:
                ship.wait('foundation.yml', SHA, 600, clock.sleep, clock)
        self.assertEqual(caught.exception.kind, 'foundation_unobservable')
        self.assertEqual(clock.now, ship.POLL*ship.POLL_FAILURES)


class Run(unittest.TestCase):
    def test_a_failed_command_keeps_its_stderr_privately_and_logs_only_the_path(self):
        import tempfile, io, contextlib, os, stat
        failed = ship.subprocess.CompletedProcess(['gh'], 1, stdout='', stderr='HTTP 502: Bad Gateway (api.github.com)\n')
        with tempfile.TemporaryDirectory() as temp, \
                mock.patch.object(ship.remote, 'STDERR_DIR', Path(temp)/'remote-stderr'), \
                mock.patch.object(ship.remote, 'ROOT', Path(temp)), \
                mock.patch.object(ship.subprocess, 'run', return_value=failed):
            err = io.StringIO()
            with contextlib.redirect_stderr(err), self.assertRaises(ship.Failed) as caught:
                ship.run(['gh', 'run', 'list', '--json', 'x'])
            record = json.loads(err.getvalue().strip().splitlines()[-1])
            kept = Path(temp)/record['stderr_path']
            self.assertEqual(kept.read_text(), 'HTTP 502: Bad Gateway (api.github.com)\n')
            self.assertEqual(stat.S_IMODE(os.stat(kept).st_mode), 0o600)
        self.assertEqual((record['operation'], record['stage'], record['error_kind']), ('ship', 'gh_run', 'command_failed'))
        self.assertEqual(caught.exception.kind, 'command_failed')
        # Whole phrases: the logged path holds a random hex run id, in which a bare '502' turns up about once in 200 runs.
        for private in ('HTTP 502', 'Bad Gateway', 'api.github.com'):
            self.assertNotIn(private, str(caught.exception) + err.getvalue())


def history(commits):
    """A fake `ship.run` answering git log/diff-tree for {sha: (author_email, parent, [paths])}."""
    def fake(argv, check=True):
        sha = argv[-1]
        email, parent, paths = commits[sha]
        if argv[:2] == ['git', 'log']:
            return f'{email} {parent}'
        if argv[:2] == ['git', 'diff-tree']:
            return '\n'.join(paths)
        raise AssertionError(argv)
    return fake


BOT, HUMAN = ship.PINS_AUTHOR, 'parthu@example.invalid'
PINS = ['deploy/pins/app.env', 'config/toolchain/stack-images.json', 'internal/nationaltiles/planetiler_pin.go']
A, B, C, D = ('a'*40, 'b'*40, 'c'*40, 'd'*40)


def job(name, conclusion='', status=None, at=''):
    return dict(name=name, conclusion=conclusion, status=status or ('completed' if conclusion else 'in_progress'),
                completedAt=at, steps=[])


def seen(*jobs, status='in_progress', conclusion=''):
    return dict(status=status, conclusion=conclusion, jobs=list(jobs))


RUNNING = seen(job('checks / quick'), job('gate', 'success'), job('pins', status='queued'))
PASSED = seen(job('checks / quick', 'success'), job('join', 'skipped'), job('pins', 'success'), job('cleanup'))
URL = 'https://github.com/o/r/actions/runs/77\n'


class Actions:
    """A fake `ship.run` for one publish run: `views` answer `gh run view` in turn (the last one repeats)."""

    def __init__(self, *views, cancel_fails=False, printed=URL):
        self.views, self.calls, self.cancel_fails, self.printed = list(views), [], cancel_fails, printed

    def __call__(self, argv, check=True):
        self.calls.append(argv)
        if argv[:3] == ['gh', 'run', 'view']:
            answer = self.views.pop(0) if len(self.views) > 1 else self.views[0]
            if isinstance(answer, Exception):
                raise answer
            return json.dumps(answer)
        if argv[:3] == ['gh', 'run', 'cancel'] and self.cancel_fails:
            raise ship.Failed('command_failed', 'gh run cancel')
        if argv[:4] == ['gh', 'workflow', 'run', 'publish-images.yml']:
            return self.printed
        if argv[:3] == ['gh', 'run', 'list']:  # a newer run of the same workflow than the one started here
            return json.dumps([dict(databaseId=99, status='in_progress', conclusion='', createdAt='2026-12-23T12:00:00Z')])
        return ''

    def of(self, *head):
        return [c for c in self.calls if c[:len(head)] == list(head)]


class Follow(unittest.TestCase):
    def follow(self, actions):
        self.clock = Clock()
        with mock.patch.object(ship, 'run', actions):
            return ship.follow(77, self.clock.sleep, self.clock)

    def fails(self, actions):
        with self.assertRaises(ship.Failed) as caught:
            self.follow(actions)
        self.assertEqual(caught.exception.run_id, 77)
        return caught.exception

    def test_the_ship_goes_on_as_soon_as_pins_succeeds(self):
        actions = Actions(RUNNING, PASSED)
        self.assertEqual(self.follow(actions), 77)
        self.assertEqual(self.clock.now, ship.POLL)
        self.assertFalse(actions.of('gh', 'run', 'cancel'))

    def test_a_failed_cleanup_does_not_stop_the_ship(self):
        actions = Actions(seen(job('pins', 'success'), job('cleanup', 'failure'), status='completed', conclusion='failure'))
        self.assertEqual(self.follow(actions), 77)
        self.assertFalse(actions.of('gh', 'run', 'cancel'))

    def test_the_first_failed_job_ends_the_ship_within_one_poll(self):
        failed = seen(job('gateway', 'cancelled', at='2026-12-23T10:03:00Z'),
                      job('checks / web', 'failure', at='2026-12-23T10:02:00Z'), job('checks / verify'))
        actions = Actions(RUNNING, failed)
        caught = self.fails(actions)
        self.assertEqual((caught.kind, str(caught)), ('publish_images_failed', 'publish_images_failed: checks / web in run 77'))
        self.assertEqual(self.clock.now, ship.POLL)
        self.assertEqual(actions.of('gh', 'run', 'cancel'), [['gh', 'run', 'cancel', '77']])

    def test_a_run_that_ends_without_pins_fails(self):
        for ended in (seen(job('pins', 'skipped'), job('cleanup')),
                      seen(job('gate', 'success'), status='completed', conclusion='success')):
            with self.subTest(ended=ended):
                actions = Actions(ended)
                self.assertEqual(self.fails(actions).kind, 'publish_images_failed')
                self.assertEqual(self.clock.now, 0)
                self.assertTrue(actions.of('gh', 'run', 'cancel'))

    def test_the_deadline_cancels_the_run(self):
        actions = Actions(RUNNING)
        self.assertEqual(self.fails(actions).kind, 'publish_images_timeout')
        self.assertEqual(self.clock.now, ship.PUBLISH_DEADLINE+ship.POLL)
        self.assertEqual(len(actions.of('gh', 'run', 'cancel')), 1)

    def test_a_run_that_github_never_starts_is_given_up_early(self):
        lost = seen(status='queued')
        actions = Actions(lost, cancel_fails=True)  # GitHub refuses to cancel such a run
        self.assertEqual(self.fails(actions).kind, 'publish_images_not_started')
        self.assertEqual(self.clock.now, ship.APPEAR_DEADLINE+ship.POLL)
        # One that starts late, or waits behind another publish, is not lost.
        late = [lost]*(ship.APPEAR_DEADLINE//ship.POLL)
        self.assertEqual(self.follow(Actions(*late, RUNNING, PASSED)), 77)
        self.assertEqual(self.follow(Actions(*[seen(status='pending')]*60, RUNNING, PASSED)), 77)

    def test_a_cancel_that_fails_keeps_the_first_failure(self):
        for view, kind in ((seen(job('gate', 'failure')), 'publish_images_failed'), (RUNNING, 'publish_images_timeout')):
            with self.subTest(kind=kind):
                actions = Actions(view, cancel_fails=True)
                self.assertEqual(self.fails(actions).kind, kind)
                self.assertTrue(actions.of('gh', 'run', 'cancel'))

    def test_a_few_failed_polls_are_tolerated(self):
        down = ship.Failed('command_failed', 'gh run view')
        actions = Actions(*[down]*ship.POLL_FAILURES, RUNNING, *[down]*ship.POLL_FAILURES, PASSED)
        self.assertEqual(self.follow(actions), 77)

    def test_too_many_failed_polls_are_unobservable_and_the_run_is_left_alone(self):
        actions = Actions(ship.Failed('command_failed', 'gh run view'))
        self.assertEqual(self.fails(actions).kind, 'publish_images_unobservable')
        self.assertEqual(len(actions.of('gh', 'run', 'view')), ship.POLL_FAILURES+1)
        self.assertEqual(self.clock.now, 60, 'an outage of a minute is tolerated, however often GitHub is asked')
        self.assertFalse(actions.of('gh', 'run', 'cancel'))


class Publishing(unittest.TestCase):
    """ship() as a whole with only GitHub, git and the host faked."""

    def ship(self, actions):
        self.children, clock = [], Clock()

        def child(argv, **_):
            self.children.append(argv)
            return ship.subprocess.CompletedProcess(argv, 0)
        out = io.StringIO()
        with mock.patch.object(ship, 'run', actions), preflight(), pinned(), planned(), web_child(), unmeasured(), \
                mock.patch.object(ship.subprocess, 'run', child), mock.patch.object(ship.time, 'sleep', clock.sleep), \
                mock.patch.object(ship, 'full_sha', return_value=A), mock.patch.object(ship, 'capabilities', return_value={}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            ship.ship(skip_publish=False)
        return out.getvalue()

    def deployed(self):
        return any('scripts/deploy/stack.py' in argv for argv in self.children)

    def test_the_commit_is_passed_and_the_run_is_announced(self):
        actions = Actions(PASSED)
        out = self.ship(actions)
        self.assertEqual(actions.of('gh', 'workflow', 'run', 'publish-images.yml'),
                         [['gh', 'workflow', 'run', 'publish-images.yml', '--ref', 'main', '-f', f'commit={A}']])
        self.assertIn(dict(operation='ship', stage='publish_run', github_run_id=77), [json.loads(x) for x in out.splitlines()])
        self.assertTrue(self.deployed())

    def test_a_whole_ship_starts_only_the_publish_workflow(self):
        actions = Actions(PASSED)
        self.ship(actions)
        self.assertTrue(self.deployed())
        self.assertEqual([c[3] for c in actions.of('gh', 'workflow', 'run')], ['publish-images.yml'])

    def test_the_run_gh_printed_is_followed_although_a_newer_one_exists(self):
        actions = Actions(PASSED)
        self.ship(actions)
        self.assertEqual({c[3] for c in actions.of('gh', 'run', 'view')}, {'77'})

    def test_a_lost_run_is_asked_for_once_more_and_never_a_third_time(self):
        lost = ship.Failed('publish_images_not_started', '77', 77)
        actions = Actions(PASSED)
        with mock.patch.object(ship, 'follow', side_effect=[lost, 77]):
            self.ship(actions)
        self.assertEqual(len(actions.of('gh', 'workflow', 'run')), 2)
        self.assertTrue(self.deployed())
        for failures, dispatched in (([lost, lost], 2), ([ship.Failed('publish_images_failed', 'gate', 77)], 1)):
            with self.subTest(dispatched=dispatched):
                actions = Actions(PASSED)
                with mock.patch.object(ship, 'follow', side_effect=failures), self.assertRaises(ship.Failed) as caught:
                    self.ship(actions)
                self.assertEqual(caught.exception.kind, failures[-1].kind)
                self.assertEqual(len(actions.of('gh', 'workflow', 'run')), dispatched)
                self.assertFalse(self.deployed())

    def test_a_dispatch_that_prints_no_run_fails_by_name(self):
        with self.assertRaises(ship.Failed) as caught:
            self.ship(Actions(PASSED, printed=''))
        self.assertEqual(caught.exception.kind, 'publish_images_missing')
        self.assertFalse(self.deployed())

    def test_skipped_or_cancelled_checks_and_pins_never_deploy(self):
        for jobs in ([job('checks / quick', 'skipped'), job('pins', 'skipped')], [job('checks / quick', 'cancelled')],
                     [job('pins', 'cancelled')], [job('pins', 'skipped')]):
            with self.subTest(jobs=jobs):
                actions = Actions(seen(*jobs, status='completed', conclusion='success'))
                with self.assertRaises(ship.Failed) as caught:
                    self.ship(actions)
                self.assertEqual(caught.exception.kind, 'publish_images_failed')
                self.assertFalse(self.deployed())


class WebBuild(unittest.TestCase):
    """The web app is built beside the publish run; the build never fails a ship and never overlaps the deploy."""

    def ship(self, actions=None, child=None, started=None, refused=()):
        """`self.order`: commands, the child's start and waits, kills and the deploy, in order."""
        order = self.order = []
        actions = actions or Actions(PASSED)
        self.child = child or Child()
        self.child.order = order
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.marker = Path(temp.name)/'web.inputs'
        self.marker.write_text('key\n')

        def run(argv, check=True):
            order.append(argv)
            if argv in list(refused):
                raise ship.Failed('command_failed', 'git merge')
            return actions(argv)

        def popen(argv, **_):
            order.append(('web_start', argv[1:]))
            if started:
                raise started
            return self.child

        def killpg(pid, number):
            order.append(('killpg', pid, number))
            self.child.killed = True

        def deploy(argv, **_):
            if 'scripts/deploy/stack.py' in argv:
                order.append('deploy')
            return ship.subprocess.CompletedProcess(argv, 0)
        err = io.StringIO()
        with mock.patch.object(ship, 'run', run), preflight(), pinned(), planned(), unmeasured(), \
                mock.patch.object(ship.subprocess, 'Popen', popen), mock.patch.object(ship.subprocess, 'run', deploy), \
                mock.patch.object(ship.os, 'killpg', killpg), mock.patch.object(ship.stack, 'RUNTIME', Path(temp.name)), \
                mock.patch.object(ship.time, 'sleep'), mock.patch.object(ship, 'full_sha', return_value=A), \
                mock.patch.object(ship, 'capabilities', return_value={}), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            ship.ship(skip_publish=False)
        return [json.loads(x)['error_kind'] for x in err.getvalue().splitlines() if '"web_build"' in x]

    def at(self, entry):
        return self.order.index(entry)

    def test_the_build_of_the_shipped_commit_starts_after_the_dispatch_and_is_waited_for_before_the_deploy(self):
        self.assertEqual(self.ship(), [None])
        dispatched = self.at(['gh', 'workflow', 'run', 'publish-images.yml', '--ref', 'main', '-f', f'commit={A}'])
        forwarded = self.at(['git', 'merge', '--ff-only', '-q', A])
        started = self.at(('web_start', ['scripts/deploy/stack.py', 'web']))
        watched = self.at(['gh', 'run', 'view', '77', '--json', 'status,conclusion,jobs'])
        waited = self.at(('web_wait', ship.WEB_DEADLINE))
        self.assertTrue(dispatched < forwarded < started < watched < waited < self.at('deploy'), self.order)
        self.assertEqual(ship.WEB_DEADLINE, 300)
        self.assertTrue(self.marker.exists())

    def test_a_failed_web_build_does_not_fail_the_ship(self):
        self.assertEqual(self.ship(child=Child(code=2)), ['web_build_failed'])
        self.assertIn('deploy', self.order)

    def test_a_web_build_that_cannot_start_does_not_fail_the_ship(self):
        for case in (dict(started=OSError('no')), dict(refused=[['git', 'merge', '--ff-only', '-q', A]])):
            with self.subTest(case=case):
                self.assertEqual(self.ship(**case), ['web_build_unstarted'])
                self.assertIn('deploy', self.order)

    def test_a_late_web_build_is_ended_before_the_deploy_and_does_not_look_current(self):
        self.assertEqual(self.ship(child=Child(code=None)), ['web_build_timeout'])
        killed = self.at(('killpg', 4242, signal.SIGKILL))
        self.assertTrue(killed < self.at(('web_wait', None)) < self.at('deploy'), self.order)
        self.assertFalse(self.marker.exists())

    def test_a_failed_publish_neither_waits_for_the_web_build_nor_ends_it(self):
        with self.assertRaises(ship.Failed) as caught:
            self.ship(actions=Actions(seen(job('gate', 'failure'))), child=Child(code=None))
        self.assertEqual(caught.exception.kind, 'publish_images_failed')
        self.assertFalse([x for x in self.order if x[0] in ('web_wait', 'killpg')])
        self.assertTrue(self.marker.exists())


class WebProcess(unittest.TestCase):
    """start_web and finish_web with real processes, over a stand-in stack.py."""

    def start(self, script):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root/'scripts/deploy').mkdir(parents=True)
        (root/'scripts/deploy/stack.py').write_text(script)
        with mock.patch.object(ship, 'ROOT', root), mock.patch.object(ship, 'run', return_value=''):
            child = ship.start_web(A)

        def end():
            with contextlib.suppress(OSError):
                os.killpg(child.pid, signal.SIGKILL)
            child.wait(10)
        self.addCleanup(end)
        return root, child

    def test_the_child_holds_none_of_our_streams(self):
        root, child = self.start('import json, os\n'
                                 'null = os.stat(os.devnull).st_rdev\n'
                                 'open("streams", "w").write(json.dumps([os.fstat(n).st_rdev == null for n in (0, 1, 2)]))\n')
        self.assertEqual(child.wait(30), 0)
        self.assertEqual(json.loads((root/'streams').read_text()), [True, True, True])

    def test_ending_a_late_build_also_ends_what_it_started(self):
        root, child = self.start('import os, subprocess, sys, time\n'
                                 'vite = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])\n'
                                 'open("pid.part", "w").write(str(vite.pid))\n'
                                 'os.rename("pid.part", "pid")\n'
                                 'time.sleep(60)\n')
        deadline = time.monotonic()+30
        while not (root/'pid').exists() and time.monotonic() < deadline:
            time.sleep(0.02)
        grandchild = int((root/'pid').read_text())

        def alive():
            try:
                os.kill(grandchild, 0)
            except ProcessLookupError:
                return False
            return True
        self.addCleanup(lambda: alive() and os.kill(grandchild, signal.SIGKILL))
        with mock.patch.object(ship, 'WEB_DEADLINE', 0.1), mock.patch.object(ship.stack, 'RUNTIME', root), \
                self.assertRaises(ship.Failed) as caught:
            ship.finish_web(child)
        self.assertEqual(caught.exception.kind, 'web_build_timeout')
        self.assertIsNotNone(child.poll())
        deadline = time.monotonic()+10
        while alive() and time.monotonic() < deadline:
            time.sleep(0.02)
        self.assertFalse(alive(), 'what the build started still runs')


class EnsureFoundation(unittest.TestCase):
    """foundation-checks is manual: ship starts it for the commit it ships, but never invents one for an older commit."""

    def ensure(self, listing, sha, tip):
        fake, calls = gh([listing])
        with mock.patch.object(ship, 'run', fake):
            return ship.ensure_foundation(sha, tip), calls

    def test_a_commit_with_a_run_is_left_alone(self):
        got, calls = self.ensure([{'databaseId': 1, 'status': 'completed', 'conclusion': 'success', 'createdAt': 'x'}], SHA, SHA)
        self.assertEqual(got, 'existing')
        self.assertEqual(len(calls), 1, 'only the listing, no dispatch')

    def test_a_failed_run_is_replaced_and_awaited(self):
        """A billing refusal leaves a failed run; on 20 December 2026 ship took it as the verdict and stopped."""
        failed = {'databaseId': 1, 'status': 'completed', 'conclusion': 'failure', 'createdAt': 'a'}
        fresh = {'databaseId': 2, 'status': 'queued', 'conclusion': '', 'createdAt': 'b'}
        fake, calls = gh([[failed], None, [failed], [fresh, failed]])
        with mock.patch.object(ship, 'run', fake):
            got = ship.ensure_foundation(SHA, SHA, sleep=lambda _: None)
        self.assertEqual(got, 'dispatched')
        self.assertEqual(len(calls), 4, 'listing, dispatch, then two polls until the new run shows')

    def test_the_tip_without_a_run_is_dispatched_on_main(self):
        got, calls = self.ensure([], SHA, SHA)
        self.assertEqual(got, 'dispatched')
        self.assertEqual(calls[-1], ['gh', 'workflow', 'run', 'foundation.yml', '--ref', 'main'])

    def test_an_older_commit_without_a_run_fails_by_name(self):
        with self.assertRaises(ship.Failed) as caught:
            self.ensure([], SHA, 'a' * 40)
        self.assertEqual(caught.exception.kind, 'foundation_missing')

    # The exceptions, by the user's decisions of 25 and 29 December 2026 (docs/development/INPUT-DECISIONS.md): one short
    # check a day and one image scan a month.
    SCHEDULED = {'certificate-alert.yml': ['schedule:', "- cron: '17 3 * * *'", 'workflow_dispatch:'],
                 'supply-chain.yml': ['schedule:', "- cron: '47 3 8 * *'", 'workflow_dispatch:']}

    def test_no_workflow_starts_by_itself(self):
        found = set()
        for path in sorted((Path(__file__).resolve().parents[2]/'.github/workflows').glob('*.yml')):
            triggers = [line for line in path.read_text().split('\njobs:')[0].splitlines() if not line.lstrip().startswith('#')]
            block = '\n'.join(triggers).split('\non:', 1)[1]
            lines = [x.strip() for x in block.splitlines() if x.strip()]
            allowed = self.SCHEDULED.get(path.name, ['workflow_dispatch:'])
            self.assertEqual(lines[:len(allowed)], allowed, path.name)
            if path.name in self.SCHEDULED:
                found.add(path.name)
                self.assertTrue(lines[len(allowed)].startswith('permissions'), f'{path.name} has another trigger')
            for automatic in {'push', 'pull_request', 'schedule', 'workflow_run'} - {'schedule' if path.name in self.SCHEDULED else ''}:
                self.assertNotIn(automatic, block, f'{path.name} would start on {automatic}')
        self.assertEqual(found, set(self.SCHEDULED))


class PinsOfTheCommit(unittest.TestCase):
    """After a publish every pin must hold the inputs of the shipped commit, whether main moved or nothing was built."""

    def stale(self, **changed):
        inputs = dict.fromkeys(ship.pins.IMAGES, '1'*64)

        def show(argv, check=True):
            self.assertEqual(argv[:2], ['git', 'show'])
            name = argv[2].removeprefix('origin/main:deploy/pins/').removesuffix('.env')
            values = dict(TAG='t', DIGEST='sha256:'+'2'*64, SOURCE='s', COMMIT='c'*40, INPUTS=changed.get(name, '1'*64),
                          BUILT='2026-12-23T10:00:00Z')
            return ''.join(f'{name.upper()}_{key}={value}\n' for key, value in values.items())
        with mock.patch.object(ship.image_inputs, 'fingerprints', return_value=inputs) as read, \
                mock.patch.object(ship, 'run', show):
            found = ship.stale_pins(A)
        self.assertEqual(read.call_args.args[0], A)
        return found

    def test_only_a_pin_of_other_inputs_or_an_unreadable_one_is_stale(self):
        self.assertEqual(self.stale(), [])
        self.assertEqual(self.stale(valhalla='3'*64, app=''), ['app', 'valhalla'])


class TestedBase(unittest.TestCase):
    """--skip-publish deploys origin/main without foundation-checks unless ship asks for them. Foundation does not run on
    publish-images' own pins commits, so the commit whose CI must pass is the newest one that is not such a commit."""

    def base(self, commits, head):
        with mock.patch.object(ship, 'run', history(commits)):
            return ship.tested_base(head)

    def test_pins_commits_by_the_workflow_are_skipped(self):
        self.assertEqual(self.base({A: (BOT, B, PINS), B: (BOT, C, PINS), C: (HUMAN, D, ['scripts/deploy/ship.py'])}, A), C)

    def test_a_human_commit_is_its_own_base(self):
        self.assertEqual(self.base({A: (HUMAN, B, ['apps/web/src/map-assets/load.ts'])}, A), A)

    def test_a_bot_commit_touching_anything_else_is_not_skipped(self):
        self.assertEqual(self.base({A: (BOT, B, PINS + ['scripts/deploy/stack.py'])}, A), A)

    def test_a_human_commit_touching_only_pins_is_not_skipped(self):
        self.assertEqual(self.base({A: (HUMAN, B, PINS)}, A), A)


class SkipPublish(unittest.TestCase):
    def ship(self, publish_runs=(), wait=None):
        """`publish_runs`: (run ID, jobs) of each publish-images run of the tested commit, oldest first."""
        self.order, self.asked = [], []
        jobs = dict(publish_runs)

        def run(argv, check=True):
            self.order.append(argv[:2])
            if argv[:3] == ['gh', 'run', 'list']:
                self.asked.append((argv[argv.index('-w')+1], argv[argv.index('--commit')+1]))
                return json.dumps([dict(databaseId=n, status='completed', conclusion='failure', createdAt=f'{i}')
                                   for i, (n, _) in enumerate(publish_runs)])
            if argv[:3] == ['gh', 'run', 'view']:
                return json.dumps(seen(*jobs[int(argv[3])], status='completed', conclusion='failure'))
            return ''

        def child(argv, **_):
            self.order.append(list(argv[1:]))
            return ship.subprocess.CompletedProcess(argv, 0)
        with mock.patch.object(ship, 'run', run), preflight(), planned(), unmeasured(), \
                mock.patch.object(ship.subprocess, 'run', child), \
                mock.patch.object(ship, 'full_sha', return_value=A), \
                mock.patch.object(ship, 'tested_base', return_value=C), \
                mock.patch.object(ship, 'ensure_foundation', return_value='existing') as ensure, \
                mock.patch.object(ship, 'wait', side_effect=wait or (lambda w, s, d: self.order.append(('wait', w, s)) or 5)), \
                mock.patch.object(ship, 'capabilities', return_value={}), contextlib.redirect_stderr(io.StringIO()):
            receipt = ship.Receipt(True)
            try:
                ship.ship(skip_publish=True, receipt=receipt)
            finally:
                self.ensured = ensure.called
                self.proof = [s['run_id'] for s in receipt.stages if s['name'] == 'foundation']

    def deployed(self):
        return ['scripts/deploy/stack.py', 'deploy'] in self.order

    def test_skip_publish_waits_for_foundation_on_the_tested_base_before_deploying(self):
        self.ship()
        waited = ('wait', 'foundation.yml', C)
        self.assertEqual(self.order.count(waited), 1)
        self.assertLess(self.order.index(waited), self.order.index(['git', 'merge']))
        self.assertEqual((self.ensured, self.proof, self.asked), (True, [5], [('publish-images.yml', C)]))

    def test_a_failed_foundation_run_stops_the_deploy(self):
        with self.assertRaises(ship.Failed) as caught:
            self.ship(wait=ship.Failed('foundation_failed', '1'))
        self.assertEqual(caught.exception.kind, 'foundation_failed')
        self.assertFalse(self.deployed())

    def test_a_publish_run_whose_pins_passed_proves_the_checks_although_cleanup_failed(self):
        self.ship([(3, [job('pins', 'success'), job('cleanup', 'failure')])])
        self.assertEqual((self.ensured, self.proof), (False, [3]))
        self.assertTrue(self.deployed())

    def test_a_publish_run_whose_pins_did_not_pass_proves_nothing(self):
        for conclusion in ('failure', 'skipped', 'cancelled'):
            with self.subTest(conclusion=conclusion):
                with self.assertRaises(ship.Failed):
                    self.ship([(3, [job('pins', conclusion)])], wait=ship.Failed('foundation_failed', '1'))
                self.assertTrue(self.ensured)
                self.assertFalse(self.deployed())


class Capabilities(unittest.TestCase):
    def test_every_required_capability_must_be_available(self):
        # The live shape of 6 December 2026: capabilities sit under `features`.
        doc = {'api_version': 'v1', 'release': None, 'features': {
            'postal': {'available': True}, 'routing': {'available': True},
            'search': {'available': False, 'reason': 'DATA_RELEASE_UNAVAILABLE'}}}
        with self.assertRaises(ship.Failed) as caught:
            ship.capabilities(lambda url: json.dumps(doc))
        self.assertEqual(caught.exception.kind, 'capability_unavailable')
        self.assertIn('search', str(caught.exception))

    def test_available_capabilities_pass(self):
        features = {name: {'available': True} for name in ship.REQUIRED}
        self.assertEqual(ship.capabilities(lambda url: json.dumps({'features': features})), features)

    def test_the_request_names_a_client_and_http_errors_are_named(self):
        seen = []

        def refuse(request, timeout):
            seen.append(request.get_header('User-agent'))
            raise ship.urllib.error.HTTPError(request.full_url, 403, 'Forbidden', {}, None)
        with mock.patch.object(ship.urllib.request, 'urlopen', refuse):
            with self.assertRaises(ship.Failed) as caught:
                ship.capabilities()
        self.assertEqual(seen, [ship.USER_AGENT])  # never the default Python-urllib agent Cloudflare refuses
        self.assertEqual((caught.exception.kind, str(caught.exception)), ('capabilities_http', 'capabilities_http: 403'))

class ShipReceipt(unittest.TestCase):
    """Every ship leaves a receipt with the seconds of each stage, however it ends."""
    ORDER = ['fetch', 'plan', 'preflight', 'dispatch', 'publish', 'web_build', 'fetch_pins', 'fast_forward', 'deploy', 'capabilities']

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)/'ship'
        self.clock, self.err = Clock(), io.StringIO()

    def ship(self, argv=(), wait=None, deploy_code=0, folder=None, checked=True, stale=(), nothing=None, plan=None):
        self.commands = []

        def run(command, check=True):
            self.commands.append(command)
            self.clock.sleep(1)
            return URL if command[:4] == ['gh', 'workflow', 'run', 'publish-images.yml'] else ''

        def waited(workflow, *args):
            self.clock.sleep(10)
            return {'foundation.yml': 11, 'publish-images.yml': 22}[workflow]

        def child(command, **kwargs):
            if 'deploy' in command:
                self.clock.sleep(100)
                getattr(self, 'on_deploy', lambda: None)()  # stack.py writes its deploy receipt
                return ship.subprocess.CompletedProcess(command, deploy_code)
            return ship.subprocess.CompletedProcess(command, 0)
        with mock.patch.object(ship, 'RECEIPTS', folder or self.folder), \
                mock.patch.object(ship.time, 'monotonic', self.clock), \
                mock.patch.object(ship.sys, 'argv', ['ship.py', *argv]), \
                mock.patch.object(ship, 'run', run), preflight(checked), pinned(stale), web_child(), unmeasured(), \
                mock.patch.object(ship, 'shared_folder', return_value=self.folder.parent/'shared'), \
                (mock.patch.object(ship.ship_plan, 'plan', plan) if plan else planned(nothing)), \
                mock.patch.object(ship.subprocess, 'run', child), \
                mock.patch.object(ship, 'full_sha', side_effect=[A, B]), \
                mock.patch.object(ship, 'tested_base', return_value=C), \
                mock.patch.object(ship, 'ensure_foundation', return_value='existing'), \
                mock.patch.object(ship, 'wait', wait or waited), \
                mock.patch.object(ship, 'follow', lambda run_id: (wait or waited)('publish-images.yml', run_id)), \
                mock.patch.object(ship, 'capabilities', return_value={}), \
                contextlib.redirect_stderr(self.err), contextlib.redirect_stdout(io.StringIO()):
            return ship.main()

    def receipts(self):
        return [json.loads(path.read_text()) for path in sorted(self.folder.iterdir())]

    def only(self):
        found = self.receipts()
        self.assertEqual(len(found), 1)
        return found[0]

    def test_a_successful_ship_lists_every_stage_in_order_with_run_ids(self):
        self.assertEqual(self.ship(), 0)
        doc = self.only()
        self.assertEqual(sorted(doc), ['commit', 'elapsed_ms', 'error_kind', 'finished', 'kind', 'nothing_to_ship', 'passed',
                                       'schema_version', 'skip_publish', 'stages', 'started'])
        self.assertIs(doc['nothing_to_ship'], False)
        self.assertEqual((doc['schema_version'], doc['kind'], doc['commit'], doc['passed'], doc['error_kind'], doc['skip_publish']),
                         (1, 'ship', A, True, None, False))
        for when in ('started', 'finished'):
            self.assertRegex(doc[when], r'^[0-9]{8}T[0-9]{6}Z$')
        self.assertEqual([s['name'] for s in doc['stages']], self.ORDER)
        self.assertEqual({s['name']: s['run_id'] for s in doc['stages'] if s['run_id'] is not None},
                         {'publish': 22})
        times = {s['name']: s['elapsed_ms'] for s in doc['stages']}
        self.assertEqual((times['fetch'], times['publish'], times['deploy']), (1000, 10000, 100000))
        self.assertEqual(doc['elapsed_ms'], sum(times.values()) + 1000)  # plus the fast forward before the web build
        self.assertTrue(all(s['error_kind'] is None for s in doc['stages']))
        self.assertTrue(list(self.folder.iterdir())[0].name.endswith('-ship.json'))

    def test_skip_publish_is_recorded(self):
        self.assertEqual(self.ship(['--skip-publish']), 0)
        doc = self.only()
        self.assertIs(doc['skip_publish'], True)
        self.assertEqual([s['name'] for s in doc['stages']],
                         ['fetch', 'plan', 'preflight', 'foundation', 'fast_forward', 'deploy', 'capabilities'])

    def test_nothing_to_ship_ends_after_the_plan_with_nothing_started_in_either_mode(self):
        for argv in ((), ('--skip-publish',)):
            with self.subTest(argv=argv):
                self.folder = self.folder.parent/f'nothing{len(argv)}'
                # Every one of these fails or records a command if it is reached.
                self.assertEqual(self.ship(argv, nothing={'search': {'available': True}}, checked=False, deploy_code=1), 0)
                doc = self.only()
                self.assertEqual(([s['name'] for s in doc['stages']], doc['passed'], doc['nothing_to_ship']),
                                 (['fetch', 'plan'], True, True))
                self.assertEqual(self.commands, [['git', 'fetch', '-q', 'origin']])

    def test_a_plan_that_fails_or_does_not_prove_nothing_never_ends_or_fails_the_ship(self):
        def broken(sha, full=False):
            raise RuntimeError('a detail that stays out of the log')

        def unsure(sha, full=False):
            return dict(nothing=False, capabilities={}, lines=['a ship goes on'])
        for number, plan in enumerate((broken, unsure)):
            with self.subTest(plan=plan.__name__):
                self.folder = self.folder.parent/f'plan{number}'
                self.assertEqual(self.ship(plan=plan), 0)
                doc = self.only()
                self.assertEqual(([s['name'] for s in doc['stages']], doc['nothing_to_ship']), (self.ORDER, False))
        self.assertIn('"stage": "plan_unanswered"', self.err.getvalue())
        self.assertIn('RuntimeError', self.err.getvalue())
        self.assertNotIn('a detail', self.err.getvalue())

    def test_plan_prints_and_starts_nothing_merges_nothing_and_leaves_no_receipt(self):
        def plan(sha, full=False):
            self.assertEqual((sha, full), (A, True))
            return dict(lines=['the plan'], answered=True)
        self.assertEqual(self.ship(['--plan'], plan=plan, deploy_code=1, checked=False), 0)
        self.assertEqual(self.commands, [['git', 'fetch', '-q', 'origin']])
        self.assertFalse(self.folder.exists())

    def test_a_failed_preflight_is_the_last_stage_in_both_modes(self):
        for argv in ((), ('--skip-publish',)):
            with self.subTest(argv=argv):
                self.folder = self.folder.parent/f'preflight{len(argv)}'
                self.assertEqual(self.ship(argv, checked=False), 1)
                doc = self.only()
                self.assertEqual((doc['error_kind'], doc['commit'], doc['stages'][-1]['name'], doc['stages'][-1]['error_kind']),
                                 ('preflight_failed', A, 'preflight', 'preflight_failed'))
                self.assertEqual([s['name'] for s in doc['stages']], ['fetch', 'plan', 'preflight'])

    def test_a_publish_that_left_an_old_pin_stops_before_the_deploy(self):
        self.assertEqual(self.ship(stale=['app']), 1)
        doc = self.only()
        self.assertEqual((doc['error_kind'], doc['stages'][-1]['name']), ('pins_not_committed', 'fetch_pins'))

    def test_a_failed_foundation_wait_is_the_last_stage(self):
        def fail(*args):
            self.clock.sleep(10)
            raise ship.Failed('foundation_failed', '33', run_id=33)
        self.assertEqual(self.ship(['--skip-publish'], wait=fail), 1)
        doc = self.only()
        self.assertEqual((doc['passed'], doc['error_kind']), (False, 'foundation_failed'))
        self.assertEqual(doc['stages'][-1], dict(name='foundation', elapsed_ms=11000, run_id=33, error_kind='foundation_failed'))

    def test_wait_names_the_run_it_gave_up_on(self):
        for status, deadline, kind in (('completed', 600, 'foundation_failed'), ('in_progress', 60, 'foundation_timeout')):
            clock = Clock()
            fake, _ = gh([[{'databaseId': 9, 'status': status, 'conclusion': 'failure', 'createdAt': 'x'}]])
            with mock.patch.object(ship, 'run', fake), self.assertRaises(ship.Failed) as caught:
                ship.wait('foundation.yml', SHA, deadline, clock.sleep, clock)
            self.assertEqual((caught.exception.kind, caught.exception.run_id), (kind, 9))

    def test_a_failed_deploy_is_recorded(self):
        self.assertEqual(self.ship(deploy_code=2), 1)
        doc = self.only()
        self.assertEqual((doc['error_kind'], doc['stages'][-1]['name'], doc['stages'][-1]['error_kind']),
                         ('deploy_failed', 'deploy', 'deploy_failed'))

    def test_an_unexpected_exception_leaves_only_its_class_name(self):
        def fail(*args):
            raise ValueError('token=abc123')
        with self.assertRaises(ValueError):
            self.ship(wait=fail)
        doc = self.only()
        self.assertEqual((doc['passed'], doc['error_kind'], doc['stages'][-1]['error_kind']), (False, 'ValueError', 'ValueError'))
        self.assertNotIn('abc123', json.dumps(doc))

    def test_an_interruption_leaves_a_receipt(self):
        def interrupt(*args):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.ship(wait=interrupt)
        self.assertEqual((self.only()['error_kind'], self.only()['stages'][-1]['name']), ('KeyboardInterrupt', 'publish'))

    def test_sigterm_leaves_a_receipt_and_still_ends_by_the_signal(self):
        previous, sent = signal.getsignal(signal.SIGTERM), []

        class Killed(BaseException):
            pass

        def kill(pid, number):
            sent.append((number, signal.getsignal(number), len(list(self.folder.iterdir()))))
            raise Killed

        def terminate(*args):
            handler = signal.getsignal(signal.SIGTERM)
            handler(signal.SIGTERM, None)
        with mock.patch.object(ship.os, 'kill', kill), self.assertRaises(Killed):
            self.ship(wait=terminate)
        self.assertEqual(sent, [(signal.SIGTERM, signal.SIG_DFL, 1)])  # written first, then the default kill
        doc = self.only()
        self.assertEqual((doc['passed'], doc['error_kind'], doc['stages'][-1]['name']), (False, 'Terminated', 'publish'))
        self.assertEqual(signal.getsignal(signal.SIGTERM), previous)

    def test_two_ships_in_one_second_keep_both_receipts(self):
        with mock.patch.object(ship, 'utc', return_value='20261222T000000Z'):
            self.ship()
            first = (self.folder/'20261222T000000Z-ship.json').read_bytes()
            self.ship(deploy_code=2)
        self.assertEqual((self.folder/'20261222T000000Z-ship.json').read_bytes(), first)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()),
                         ['20261222T000000Z-2-ship.json', '20261222T000000Z-ship.json'])

    def test_a_receipt_that_cannot_be_written_does_not_change_the_outcome(self):
        blocked = self.folder.parent/'file'
        blocked.write_text('')
        self.assertEqual(self.ship(folder=blocked/'ship'), 0)
        self.assertIn('ship receipt not written', self.err.getvalue())
        self.assertEqual(self.ship(deploy_code=2, folder=blocked/'ship'), 1)
        self.assertIn('ship failed: deploy_failed', self.err.getvalue())


class Budgets(unittest.TestCase):
    """A stage over its budget is printed when the ship ends. It is a warning: the exit code stays what it was.
    The harness gives: dispatch 1 s, publish 10 s, foundation 11 s, deploy 100 s."""
    ship, only, receipts = ShipReceipt.ship, ShipReceipt.only, ShipReceipt.receipts
    PLAN = dict(checks_seconds=240, dispatch_to_pins_seconds=300, app_only_deploy_seconds=150, whole_ship_seconds=480)

    def setUp(self):
        ShipReceipt.setUp(self)
        self.budgets = self.folder.parent/'budgets.json'
        self.deploys = self.folder.parent/'stack'
        self.deploys.mkdir()
        for name, value in (('BUDGETS', self.budgets), ('DEPLOYS', self.deploys)):
            patch = mock.patch.object(ship, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def limits(self, **changed):
        self.budgets.write_text(json.dumps(dict(self.PLAN, **changed)))

    def deployment(self, app_only=True):
        """Make the fake deploy leave a receipt: the app image's services, or the database, got a new definition."""
        import pipeline_checks
        services = pipeline_checks.compose_services(mock.Mock(root=ship.ROOT))
        changed = [n for n, s in services.items() if 'MAPS_APP_IMAGE' in s['image']] if app_only else ['database']
        self.assertTrue(changed and set(changed) <= set(services))
        ids = {name: f'id-{name}' for name in services}
        after = {name: f'new-{name}' if name in changed else ids[name] for name in services}
        rows = lambda of: {n: dict(now=dict(definition=of(n)), started=dict(definition='old')) for n in services}
        document = dict(stages=dict(configure='done', pull='done', up='done'),
                        containers_before={f'/maps-staging-{n}-1': i for n, i in ids.items()},
                        containers_after={f'/maps-staging-{n}-1': i for n, i in after.items()},
                        inputs_before=rows(lambda n: 'old'),
                        inputs_after=rows(lambda n: 'new' if n in changed else 'old'))
        self.on_deploy = lambda: (self.deploys/'20261223T000000Z-deploy.json').write_text(json.dumps(document))

    def warnings(self):
        return [line for line in self.err.getvalue().splitlines() if 'budget' in line]

    def test_the_committed_budgets_are_those_of_the_plan(self):
        committed = Path(__file__).resolve().parents[2]/'config/deploy/pipeline-budgets.json'
        self.assertEqual(json.loads(committed.read_text()), self.PLAN)

    def test_a_ship_under_every_budget_says_nothing_even_at_the_limit(self):
        self.deployment()
        self.limits(dispatch_to_pins_seconds=11, app_only_deploy_seconds=100)
        self.assertEqual(self.ship(), 0)
        self.assertEqual(self.warnings(), [])

    def test_every_stage_over_its_budget_is_printed_and_the_ship_still_succeeds(self):
        self.deployment()
        self.limits(dispatch_to_pins_seconds=10, app_only_deploy_seconds=99, whole_ship_seconds=60)
        self.assertEqual(self.ship(), 0)
        total = round(self.only()['elapsed_ms']/1000)
        self.assertEqual(self.warnings(), ['over budget: dispatch to pins 11 s, budget 10 s',
                                           'over budget: app-only deploy 100 s, budget 99 s',
                                           f'over budget: whole ship {total} s, budget 60 s'])
        self.assertIs(self.only()['passed'], True)

    def test_the_checks_budget_is_judged_on_the_foundation_stage(self):
        self.limits(checks_seconds=10)
        self.assertEqual(self.ship(['--skip-publish']), 0)
        self.assertEqual(self.warnings(), ['over budget: checks 11 s, budget 10 s'])

    def test_the_app_only_budget_leaves_other_deploys_alone(self):
        self.deployment(app_only=False)
        self.limits(app_only_deploy_seconds=1)
        self.assertEqual(self.ship(), 0)
        self.assertEqual(self.warnings(), [])

    def test_a_deploy_whose_kind_cannot_be_read_is_said_to_be_unjudged(self):
        self.limits(app_only_deploy_seconds=1)  # no deploy receipt appears
        self.assertEqual(self.ship(), 0)
        self.assertEqual(self.warnings(), ['app-only deploy budget not checked: LookupError'])

    def test_a_failed_ship_is_judged_too_and_keeps_its_exit_code_and_error(self):
        self.limits(dispatch_to_pins_seconds=10, app_only_deploy_seconds=1)
        self.assertEqual(self.ship(deploy_code=2), 1)
        self.assertEqual(self.warnings(), ['over budget: dispatch to pins 11 s, budget 10 s',
                                           'app-only deploy budget not checked: LookupError'])
        self.assertEqual(self.only()['error_kind'], 'deploy_failed')

    def test_a_missing_or_malformed_budget_file_warns_and_changes_nothing_else(self):
        cases = [None, '{not json', '[]', '{}', json.dumps(dict(self.PLAN, checks_seconds='240')),
                 json.dumps(dict(self.PLAN, whole_ship_seconds=0)), json.dumps(dict(self.PLAN, checks_seconds=True)),
                 json.dumps(dict(self.PLAN, another=1))]
        for number, text in enumerate(cases):
            for code, expected in ((0, 0), (2, 1)):
                with self.subTest(text=text, code=code):
                    self.folder = self.folder.parent/f'bad{number}-{code}'
                    self.budgets.unlink(missing_ok=True)
                    if text is not None:
                        self.budgets.write_text(text)
                    self.err.seek(0)
                    self.err.truncate()
                    self.assertEqual(self.ship(deploy_code=code), expected)
                    self.assertEqual(len(self.warnings()), 1)
                    self.assertRegex(self.warnings()[0], r'^budgets not checked: \w+$')
                    self.assertIs(self.only()['passed'], code == 0)


class PinsPaths(unittest.TestCase):
    def test_a_pins_commit_may_touch_exactly_the_files_pins_syncs(self):
        import pins
        root = Path(__file__).resolve().parents[2]
        self.assertEqual(ship.PINS_PATHS, tuple(str(path.relative_to(root)) for path in pins.SYNCED.values()))


if __name__ == '__main__':
    unittest.main()

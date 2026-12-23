"""The public window always closes: on publish, on failure, on silence, and only when GitHub confirms it."""
import contextlib
import io
import json
import sys
import threading
import subprocess
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts/deploy'))
import ship_public  # noqa: E402


def stage(name, **extra):
    return json.dumps({'operation': 'ship', 'stage': name, **extra})+'\n'


RUN = json.dumps({'operation': 'ship', 'stage': 'publish_run', 'github_run_id': 77})+'\n'
PINNED = stage('fetch_pins', error_kind=None)


def never(run_id, done):
    """A `watch` still waiting for cleanup until something else closes the window."""
    done.wait(5)
    return False


def seen(*jobs, status='in_progress'):
    return dict(status=status, conclusion='', jobs=list(jobs))


def cleanup(status, checkout=''):
    steps = [dict(name='Set up job', status='completed', conclusion='success'),
             dict(name='Run actions/checkout@d23441a', status='completed' if checkout else 'in_progress', conclusion=checkout)]
    return dict(name='cleanup', status=status, conclusion='', steps=steps if status != 'queued' else [])


class Done:
    """The `done` event with a clock of its own: waiting moves it, and after `limit` seconds another closer sets it."""

    def __init__(self, limit=3600):
        self.now, self.limit = 0.0, limit

    def clock(self):
        return self.now

    def is_set(self):
        return self.now >= self.limit

    def wait(self, seconds):
        self.now += seconds


class AwaitCleanup(unittest.TestCase):
    def watch(self, *answers, done=None):
        """(result, seconds waited); each answer is a view of the run, or None for a failed gh call."""
        left, done, calls = list(answers), done or Done(), []

        def call(*argv):
            calls.append(argv)
            answer = left.pop(0) if len(left) > 1 else left[0]
            return SimpleNamespace(stdout='' if answer is None else json.dumps(answer))
        with contextlib.redirect_stdout(io.StringIO()):
            result = ship_public.await_cleanup(77, done, call, done.clock)
        self.assertEqual(set(calls), {('run', 'view', '77', '--json', 'status,conclusion,jobs')} if calls else set())
        return result, done.now

    def test_waits_until_the_checkout_of_cleanup_is_done(self):
        pins = dict(name='pins', status='completed', conclusion='success', steps=[])
        self.assertEqual(self.watch(seen(pins), seen(pins, cleanup('queued')), seen(pins, cleanup('in_progress')),
                                    seen(pins, cleanup('in_progress', 'success'))), (True, 3*ship_public.CLEANUP_POLL))

    def test_an_ended_cleanup_or_run_closes(self):
        for view in (seen(cleanup('completed')), seen(status='completed')):
            with self.subTest(view=view):
                self.assertEqual(self.watch(view), (True, 0.0))

    def test_closes_after_three_minutes_without_an_answer(self):
        self.assertEqual(self.watch(None), (True, ship_public.CLEANUP_PATIENCE))

    def test_an_answer_starts_the_three_minutes_again(self):
        down = [None]*(ship_public.CLEANUP_PATIENCE//ship_public.CLEANUP_POLL)
        self.assertEqual(self.watch(*down, seen(), *down, seen(status='completed'))[0], True)
        self.assertGreater(self.watch(*down, seen(), *down, seen(status='completed'))[1], ship_public.CLEANUP_PATIENCE)

    def test_stops_when_something_else_has_closed_the_window(self):
        self.assertEqual(self.watch(seen(), done=Done(20)), (False, 20.0))

    def test_cleanup_is_the_last_job_and_starts_with_its_checkout(self):
        # await_cleanup reads the job and step by these names, and a job after it would be refused.
        block = (Path(__file__).resolve().parents[2]/'.github/workflows/publish-images.yml').read_text()
        block = block.split('\n  cleanup:\n')[1]
        self.assertNotRegex(block, r'(?m)^  [\w-]+:$')
        self.assertNotRegex(block.split('steps:')[0], r'(?m)^    name:')
        self.assertRegex(block, r'steps:\n      - uses: actions/checkout@')


class Window(unittest.TestCase):
    def closes(self, lines, window=60, watch=never):
        seen, at = [], []

        def feed():
            for line in lines:
                seen.append(line)
                yield line
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertTrue(ship_public.supervise(feed(), lambda: at.append(len(seen)) or True, window, watch))
        self.assertEqual(out.getvalue(), ''.join(lines))
        self.assertEqual(len(at), 1)
        return at[0]

    def test_not_closed_before_cleanup_has_checked_out(self):
        release, closed, watched = threading.Event(), threading.Event(), []

        def watch(run_id, done):
            watched.append(run_id)
            return release.wait(5)

        def lines():
            yield RUN
            yield PINNED
            self.assertFalse(closed.wait(0.05), 'closed while cleanup had not checked out')
            yield 'deploying\n'
            release.set()
            self.assertTrue(closed.wait(5), 'still public after cleanup checked out')
            yield 'deployed\n'
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(ship_public.supervise(lines(), lambda: closed.set() or True, 60, watch))
        self.assertEqual(watched, [77])

    def test_output_is_echoed_while_waiting_and_its_end_closes(self):
        self.assertEqual(self.closes([RUN, PINNED, 'deploying\n', 'deployed\n']), 4)

    def test_cleanup_is_watched_only_after_the_pins_are_fetched(self):
        watched = []
        self.closes([RUN, stage('publish', error_kind=None), stage('fetch_pins', error_kind='pins_not_committed')],
                    watch=lambda *a: watched.append(a))
        self.assertEqual(watched, [])

    def test_pins_without_a_run_to_watch_close_at_once(self):
        self.assertEqual(self.closes([PINNED, 'deploying\n']), 1)

    def test_the_deadline_and_an_interrupt_close_while_waiting_for_cleanup(self):
        closed = threading.Event()

        def silent():
            yield RUN
            yield PINNED
            self.assertTrue(closed.wait(5), 'still public after the deadline')

        def interrupted():
            yield RUN
            yield PINNED
            raise SystemExit(130)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertTrue(ship_public.supervise(silent(), lambda: closed.set() or True, 0.05, never))
            calls = []
            with self.assertRaises(SystemExit):
                ship_public.supervise(interrupted(), lambda: calls.append(1) or True, 60, never)
        self.assertEqual(calls, [1])

    def test_closes_when_ship_stops_early(self):
        self.assertEqual(self.closes([stage('foundation', error_kind='foundation_failed'), 'ship failed\n']), 2)
        self.assertEqual(self.closes([]), 0)

    def test_closes_at_the_deadline_while_ship_is_silent(self):
        closed = threading.Event()

        def silent():
            self.assertTrue(closed.wait(5), 'still public after the deadline')
            yield 'late\n'
        self.assertTrue(ship_public.supervise(silent(), lambda: closed.set() or True, 0.05))

    def test_closes_when_interrupted(self):
        closed = []

        def interrupted():
            yield stage('foundation')
            raise SystemExit(130)
        with self.assertRaises(SystemExit):
            ship_public.supervise(interrupted(), lambda: closed.append(1) or True)
        self.assertEqual(closed, [1])

    def test_private_means_github_says_so(self):
        for answers, expected in ((['PUBLIC', 'PRIVATE'], True), (['PUBLIC']*ship_public.TRIES, False)):
            with self.subTest(answers=answers):
                left = list(answers)

                def call(*argv):
                    return SimpleNamespace(stdout=left.pop(0) if argv[1] == 'view' else '')
                self.assertIs(ship_public.change('private', call, lambda _: None), expected)


class Settling(unittest.TestCase):
    def ask(self, codes, wait=30):
        now, calls = [0.0], []

        def run(argv, **_):
            calls.append(argv)
            return subprocess.CompletedProcess(argv, codes[min(len(calls), len(codes))-1])

        def sleep(seconds):
            now[0] += seconds
        return ship_public.reachable(wait, 5, run, sleep, lambda: now[0]), len(calls)

    def test_shipping_waits_until_git_can_read_the_repository(self):
        self.assertEqual(self.ask([128, 128, 0]), (True, 3))

    def test_a_repository_that_stays_disabled_is_given_up(self):
        self.assertEqual(self.ask([128]), (False, 7))


class Preflight(unittest.TestCase):
    """The repository is opened only after origin/main passed the local checks."""

    def main(self, argv, passed):
        order = []

        def opened(target):
            order.append(target)
            return False  # nothing is started after it
        with mock.patch.object(ship_public.sys, 'argv', ['ship_public.py', '--user-confirmed', *argv]), \
                mock.patch.object(ship_public, 'visibility', return_value='PRIVATE'), \
                mock.patch.object(ship_public, 'change', opened), \
                mock.patch.object(ship_public.ship, 'run', lambda a, check=True: order.append(a[1]) or ''), \
                mock.patch.object(ship_public.ship, 'full_sha', lambda ref: ref), \
                mock.patch.object(ship_public.preflight, 'preflight', lambda sha: order.append(sha) or passed), \
                mock.patch.object(ship_public.subprocess, 'Popen', lambda *a, **k: order.append('process') or mock.Mock()), \
                mock.patch.object(ship_public.signal, 'signal'), \
                contextlib.redirect_stderr(io.StringIO()):
            return ship_public.main(), order

    def test_a_failed_preflight_never_opens_the_repository(self):
        for argv in ((), ('--checks', '2')):
            with self.subTest(argv=argv):
                self.assertEqual(self.main(argv, False), (1, ['fetch', 'origin/main']))

    def test_the_fetched_main_is_checked_before_the_repository_is_opened(self):
        for argv in ((), ('--checks', '1')):
            with self.subTest(argv=argv):
                self.assertEqual(self.main(argv, True)[1][:4], ['fetch', 'origin/main', 'process', 'public'])


class Checks(unittest.TestCase):
    SHA = 'a'*40

    def runs(self, *answers):
        """Two runs, over the listings GitHub gives in turn after the one from before they were started."""
        now, started, left = [0.0], [], [[self.row(1, conclusion='failure')], *answers]

        def start(argv):
            started.append(argv)
            return f'{self.SHA}\trefs/heads/main'

        def listed(workflow, sha):
            self.assertEqual((workflow, sha), ('foundation.yml', self.SHA))
            answer = left.pop(0) if len(left) > 1 else left[0]
            if isinstance(answer, Exception):
                raise answer
            return answer

        def sleep(seconds):
            now[0] += seconds
        with contextlib.redirect_stdout(io.StringIO()):
            passed = ship_public.run_checks(2, start, listed, sleep, lambda: now[0])
        self.assertEqual([a[:3] for a in started[1:]], [['gh', 'workflow', 'run']]*2)
        return passed, now[0]

    def row(self, number, status='completed', conclusion='success'):
        return dict(databaseId=number, status=status, conclusion=conclusion)

    def test_both_new_runs_must_end_and_pass(self):
        old, done = self.row(1, conclusion='failure'), self.row(2)
        self.assertEqual(self.runs([old, done], ship_public.ship.Failed('command_failed'),
                                   [old, done, self.row(3, 'in_progress', None)], [old, done, self.row(3)]), (True, 40.0))

    def test_a_failed_run_fails_them_after_the_other_has_ended(self):
        failed = self.row(2, conclusion='failure')
        self.assertEqual(self.runs([failed, self.row(3, 'queued', None)], [failed, self.row(3)]), (False, 20.0))

    def test_runs_that_never_appear_are_given_up_at_the_deadline(self):
        self.assertEqual(self.runs([self.row(1)]), (False, ship_public.CHECKS_WINDOW))


if __name__ == '__main__':
    unittest.main()

"""The 41-minute Valhalla test (scripts/performance/valhalla_burst.py): every stop rule, the refusal to start and the
clean-up, with made-up readings. No server, no network, no Docker. Planted defects: mutations/valhalla_burst.json."""
import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/performance'), str(ROOT/'scripts/deploy')]
import remote  # noqa: E402
import valhalla_burst as controller  # noqa: E402
import valhalla_burst_vm as vm  # noqa: E402

MIB = 1 << 20
UP = {'valhalla': (0, False, True), 'edge': (0, False, True)}
SPEC = dict(requests=40, connections=2, rate=4000, idle_seconds=0.05, tick_seconds=0.002, probe_seconds=0.002, hard_seconds=5)
SECRET = 'vm-address.invalid'


def reading(**changes):
    return dict(dict(memory=1650*MIB, anon=1600*MIB, limit_hits=0, kills=0, cpu_usec=0, available=20 << 30, disk=30 << 30,
                     serving=UP, heartbeat_age=1.0), **changes)


class World:
    """The server, made up. `bad` replaces the reading once `after` requests were sent (0: from the start)."""
    def __init__(self, bad=None, after=1, locate=None, directions=None):
        self.bad, self.after, self.locate_error, self.directions_error = bad, after, locate, directions
        self.sent, self.opened, self.closed, self.lock = 0, 0, 0, threading.Lock()
        self.readings, self.read = 0, threading.Condition()

    def reading(self, serving=True):
        with self.read:
            self.readings += 1
            self.read.notify_all()
        if self.bad is not None and self.sent >= self.after:
            if isinstance(self.bad, Exception):
                raise self.bad
            return reading(**self.bad)
        return reading()

    def connect(self):
        self.opened += 1
        return object()

    def close(self, connection):
        self.closed += 1

    def locate(self, connection, n):
        with self.lock:
            self.sent += 1
        if self.locate_error and self.sent >= 5:
            raise self.locate_error
        if n == 0:  # sent after closing: hold the answer until one reading since then is kept, however late the watcher is
            with self.read:
                begun = self.readings
                self.read.wait_for(lambda: self.readings >= begun + 2, timeout=5)
        time.sleep(0.001)

    def directions(self):
        if self.directions_error and self.sent >= self.after:
            if isinstance(self.directions_error, Exception):
                raise self.directions_error
            return self.directions_error
        return 0.2


class StopRules(unittest.TestCase):
    def run_vm(self, world, **spec):
        with tempfile.TemporaryDirectory() as folder:
            result = vm.Burst(dict(SPEC, **spec), world, Path(folder)).run()
            self.assertEqual(json.loads((Path(folder)/'status.json').read_text())['state'], 'ended')
            self.assertEqual(json.loads((Path(folder)/'result.json').read_text()), json.loads(json.dumps(result)))
        self.assertEqual(world.opened, world.closed, 'a connection was left open')
        return result

    def stops(self, reason, world, **spec):
        spec = dict(dict(requests=100_000), **spec)
        result = self.run_vm(world, **spec)
        self.assertIn(reason, result['stopped'])
        self.assertLess(result['sent'], spec['requests'])
        self.assertEqual(result['phase'], 'load', 'it went on to the next step')
        return result

    def test_a_quiet_run_sends_everything_and_stops_for_nothing(self):
        result = self.run_vm(World())
        self.assertEqual((result['stopped'], result['sent'], result['phase']), ([], 40, 'done'))
        self.assertEqual(result['jump_mib'], 0)
        self.assertLess(result['first_answer_seconds'], 1)

    def test_memory_above_the_limit_stops_it(self):
        self.stops('memory_above_2304_mib', World(dict(memory=2305*MIB)))
        self.assertEqual(vm.crossed(reading(memory=2304*MIB), reading()), [])

    def test_a_limit_hit_stops_it(self):
        self.stops('limit_hit', World(dict(limit_hits=1)))
        self.stops('limit_hit', World(dict(kills=1)))

    def test_hits_from_before_the_run_do_not_count(self):
        self.assertEqual(vm.crossed(reading(limit_hits=7), reading(limit_hits=7)), [])

    def test_a_restart_or_a_stopped_service_stops_it(self):
        self.stops('serving_restarted:valhalla', World(dict(serving=dict(UP, valhalla=(1, False, True)))))
        self.stops('serving_stopped:edge', World(dict(serving=dict(UP, edge=(0, False, False)))))

    def test_little_memory_left_on_the_server_stops_it(self):
        self.stops('memory_available_below_floor', World(dict(available=4096*MIB - 1)))
        self.assertEqual(vm.crossed(reading(available=4096*MIB), reading()), [])

    def test_one_failed_request_stops_it(self):
        self.stops('request_failed', World(locate=vm.Refused('503')))
        self.stops('request_failed', World(locate=OSError(SECRET)))

    def test_failed_or_slow_directions_stop_it(self):
        self.stops('directions_failed', World(directions=vm.Refused('422')))
        self.stops('directions_slow', World(directions=3.01))
        self.stops('directions_slow', World(directions=TimeoutError()))

    def test_a_lost_controller_stops_it(self):
        self.stops('contact_lost', World(dict(heartbeat_age=61)))
        self.assertEqual(vm.crossed(reading(heartbeat_age=59), reading()), [])

    def test_a_missing_reading_stops_it(self):
        self.stops('reading_failed', World(OSError(SECRET)))

    def test_the_time_limit_stops_it(self):
        self.stops('time_limit', World(), hard_seconds=0.1)

    def test_a_server_already_past_a_limit_gets_no_request(self):
        for world in (World(dict(memory=2400*MIB), after=0), World(directions=vm.Refused('503'), after=0), World(OSError(), after=0)):
            result = self.run_vm(world)
            self.assertTrue(result['stopped'])
            self.assertEqual((world.sent, result['phase']), (0, 'before'))

    def test_a_stop_order_ends_it(self):
        with tempfile.TemporaryDirectory() as folder:
            world, burst = World(), None
            burst = vm.Burst(dict(SPEC, requests=100_000), world, Path(folder))
            threading.Timer(0.05, burst.stop, ['asked_to_stop']).start()
            self.assertEqual(burst.run()['stopped'], ['asked_to_stop'])

    def test_a_jump_after_closing_is_measured(self):
        result = self.run_vm(World(dict(anon=1700*MIB), after=41))  # request 41 is the one sent after closing
        self.assertEqual((result['stopped'], result['jump_mib']), ([], 100))

    def test_nothing_it_writes_holds_an_error_text(self):
        with tempfile.TemporaryDirectory() as folder:
            vm.Burst(dict(SPEC, requests=100_000), World(OSError(SECRET), locate=OSError(SECRET)), Path(folder)).run()
            for path in Path(folder).iterdir():
                self.assertNotIn(SECRET, path.read_text(), path.name)

    def test_a_missing_heartbeat_file_counts_as_lost(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertGreater(vm.heartbeat_age(Path(folder)), vm.CONTACT_SECONDS)
            (Path(folder)/'heartbeat').touch()
            self.assertLess(vm.heartbeat_age(Path(folder)), 5)


class Verdict(unittest.TestCase):
    def judge(self, **changes):
        return controller.judge(dict(dict(stopped=[], phase='done', sent=controller.SPEC['requests'], jump_mib=3, first_answer_seconds=0.01), **changes))['verdict']

    def test_each_result_has_one_meaning(self):
        self.assertEqual(self.judge(), 'fix_holds')
        self.assertEqual(self.judge(jump_mib=80), 'burst_seen')
        self.assertEqual(self.judge(first_answer_seconds=0.5), 'burst_seen')
        self.assertEqual(self.judge(jump_mib=60), 'unclear')
        self.assertEqual(self.judge(first_answer_seconds=0.3), 'unclear')

    def test_a_stop_while_closing_is_the_burst_and_an_earlier_one_answers_nothing(self):
        for reason in ('directions_slow', 'memory_above_2304_mib', 'limit_hit'):
            self.assertEqual(self.judge(stopped=[reason], phase='closing', jump_mib=None, first_answer_seconds=None), 'burst_seen')
            self.assertEqual(self.judge(stopped=[reason], phase='load', jump_mib=None, first_answer_seconds=None), 'stopped_early')
        self.assertEqual(self.judge(stopped=['contact_lost'], phase='closing'), 'stopped_early')

    def test_too_few_requests_never_pass(self):
        self.assertEqual(self.judge(sent=controller.SPEC['requests'] - 1), 'stopped_early')


class FakeRun:
    """oracle_load.Run without a server: answers by stage, and remembers what was asked."""
    def __init__(self, polls, fetch_fails=False, remove_fails=False):
        self.polls, self.fetch_fails, self.remove_fails = list(polls), fetch_fails, remove_fails
        self.dir, self.id, self.calls = '/opt/maps/p14-t007/burst/X', 'X', []

    def sh(self, script, stage, timeout=300, retain_stderr=True):
        self.calls.append(stage)
        if stage == 'heartbeat':
            answer = self.polls.pop(0) if len(self.polls) > 1 else self.polls[0]
            if isinstance(answer, BaseException):
                raise answer
            return json.dumps(answer)
        if stage == 'verify_removed' and self.remove_fails:
            raise remote.RemoteError('remote_failed')
        return ''

    def upload(self, files, stage):
        self.calls.append('upload')
        self.files = files

    def fetch(self, path, stage, missing_ok=False):
        self.calls.append('fetch')
        if self.fetch_fails:
            raise RuntimeError('fetch_failed:burst')
        return b'{}' if path.endswith('.json') else b''

    def remove(self):
        self.calls.append('remove')


RUNNING, ENDED = dict(state='running', alive=True), dict(state='ended', alive=False)


class Controller(unittest.TestCase):
    def drive(self, run):
        self.now = 0.0

        def sleep(seconds):
            self.now += seconds
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stdout(io.StringIO()) as shown:
            result = controller.drive(run, Path(folder), 'yes', sleep=sleep, clock=lambda: self.now)
        self.shown = shown.getvalue()
        return result

    def test_no_approval_means_the_server_is_never_contacted(self):
        for argv in ([], ['--user-approved', ''], ['--user-approved', '  ']):
            with mock.patch.object(controller.load, 'Run', side_effect=AssertionError('contacted')), \
                 mock.patch.object(remote, 'load_target', side_effect=AssertionError('contacted')), \
                 contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(controller.main(argv), 2)

    def test_an_ended_run_is_collected_then_removed(self):
        run = FakeRun([RUNNING, ENDED])
        self.assertIsNone(self.drive(run)['error_kind'])
        self.assertEqual(run.calls[-4:], ['fetch', 'fetch', 'remove', 'verify_removed'])

    def test_the_heartbeat_is_well_inside_the_servers_patience(self):
        self.assertLessEqual(3 * controller.POLL_SECONDS, vm.CONTACT_SECONDS)

    def test_a_short_loss_of_contact_is_ridden_out(self):
        run = FakeRun([remote.RemoteError('ssh_unavailable')] * 3 + [ENDED])
        self.assertIsNone(self.drive(run)['error_kind'])

    def test_a_long_loss_of_contact_gives_up_and_says_how_to_collect(self):
        run = FakeRun([remote.RemoteError('ssh_unavailable')])
        self.assertEqual(self.drive(run)['error_kind'], 'contact_lost')
        self.assertLess(self.now, 2 * controller.GIVE_UP_SECONDS)
        self.assertIn('--collect X', self.shown)
        self.assertNotIn('remove', run.calls)

    def test_a_sender_that_died_is_reported_and_removed(self):
        run = FakeRun([dict(state='running', alive=False)])
        self.assertEqual(self.drive(run)['error_kind'], 'sender_died')
        self.assertIn('remove', run.calls)

    def test_a_sender_that_never_ends_is_not_waited_for_forever(self):
        run = FakeRun([dict(state='starting', alive=True)])
        self.assertEqual(self.drive(run)['error_kind'], 'did_not_end')
        self.assertLess(self.now, 3600)
        self.assertIn('remove', run.calls)

    def test_an_interrupt_stops_collects_and_removes(self):
        run = FakeRun([RUNNING, KeyboardInterrupt(), ENDED])
        self.assertEqual(self.drive(run)['error_kind'], 'interrupted')
        self.assertLess(run.calls.index('stop'), run.calls.index('fetch'))
        self.assertEqual(run.calls[-2:], ['remove', 'verify_removed'])

    def test_results_that_could_not_be_fetched_are_not_deleted(self):
        run = FakeRun([ENDED], fetch_fails=True)
        self.assertEqual(self.drive(run)['error_kind'], 'fetch_failed')
        self.assertNotIn('remove', run.calls)
        self.assertIn('--collect X', self.shown)

    def test_a_removal_that_failed_is_said(self):
        run = FakeRun([ENDED], remove_fails=True)
        self.assertEqual(self.drive(run)['cleanup'], 'not_confirmed')

    def test_no_error_shows_the_server_address(self):
        error = subprocess.TimeoutExpired(['ssh', f'user@{SECRET}'], 5)
        shown = io.StringIO()
        with mock.patch.object(controller.load, 'Run', side_effect=error), contextlib.redirect_stdout(shown), contextlib.redirect_stderr(shown):
            self.assertEqual(controller.main(['--user-approved', 'yes, 25 December 2026']), 1)
        run = FakeRun([error, ENDED])
        self.drive(run)
        self.assertNotIn(SECRET, shown.getvalue() + self.shown)

    def test_the_files_name_no_address(self):
        for name in ('valhalla_burst.py', 'valhalla_burst_vm.py'):
            found = set(re.findall(r'\b\d{1,3}(?:\.\d{1,3}){3}\b', (ROOT/'scripts/performance'/name).read_text()))
            self.assertLessEqual(found, {'127.0.0.1'}, name)

    def test_the_shell_it_sends_parses_and_the_folder_removes_itself(self):
        for script in (controller.WRAPPER, controller.launch('/d'), controller.heartbeat('/d'), controller.verify('/d')):
            subprocess.run(['bash', '-n'], input=script.encode(), check=True)
        with tempfile.TemporaryDirectory() as parent:
            folder = Path(parent)/'run'
            folder.mkdir()
            (folder/'valhalla_burst_vm.py').write_text('')
            (folder/'run.sh').write_text(controller.WRAPPER)
            subprocess.run(['sh', str(folder/'run.sh'), str(folder), '0'], check=True, timeout=20)
            self.assertFalse(folder.exists())

    def test_the_shell_follows_a_sender_from_start_to_removal(self):
        def shell(script):
            return subprocess.run(['bash'], input=script.encode(), capture_output=True, timeout=30)

        def state():
            lines = shell(controller.heartbeat(folder)).stdout.decode().split('\n')
            return {k: v for line in lines if line for k, v in json.loads(line).items()}
        with tempfile.TemporaryDirectory() as parent:
            folder = Path(parent)/'run'
            folder.mkdir()
            self.assertEqual(state(), dict(state='starting', alive=True))
            (folder/'valhalla_burst_vm.py').write_text('import pathlib, sys, time\nd = pathlib.Path(sys.argv[1])\nwhile not (d/"stop").exists(): time.sleep(0.02)\n')
            (folder/'run.sh').write_text(controller.WRAPPER)
            with subprocess.Popen(['sh', str(folder/'run.sh'), str(folder)]) as sender:
                while not (folder/'pid').exists() or not (folder/'pid').read_text().strip():
                    time.sleep(0.02)
                self.assertTrue(state()['alive'])
                self.assertTrue((folder/'heartbeat').exists())
                (folder/'stop').touch()
                deadline = time.monotonic() + 10
                while state()['alive'] and time.monotonic() < deadline:
                    time.sleep(0.05)
                self.assertFalse(state()['alive'])
                self.assertTrue(folder.exists(), 'removed before it was collected')
                subprocess.run(['rm', '-rf', str(folder)], check=True)
                self.assertEqual(shell(controller.verify(folder)).returncode, 0)
                self.assertNotEqual(shell(controller.heartbeat(folder)).returncode, 0)
                self.assertEqual(sender.wait(timeout=15), 0)

    def test_the_plan_is_the_one_the_user_reads(self):
        spec = controller.SPEC
        self.assertEqual((spec['requests'], spec['connections'], spec['rate'], spec['idle_seconds']), (115_000, 2, 50, 120))
        self.assertEqual((vm.MEMORY_LIMIT, vm.AVAILABLE_FLOOR, vm.DIRECTIONS_SECONDS, spec['hard_seconds']), (2304*MIB, 4096*MIB, 3, 2700))


if __name__ == '__main__':
    unittest.main()

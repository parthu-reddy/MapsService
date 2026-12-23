"""One ship at a time on this Mac, none while a staging measurement runs, and `ship.py --status`. Locks are real flocks,
held where it matters by a second process; folders are temporary; GitHub, git's remote and the server are faked."""
import calendar
import contextlib
import fcntl
import io
import json
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
sys.path.append(str(ROOT/'scripts/performance'))
import build_drill  # noqa: E402
import p13_oracle  # noqa: E402
import p14_oracle  # noqa: E402
import ship  # noqa: E402

SHIPS = ship.RECEIPTS.relative_to(ship.ROOT)
A = 'a'*40
PRELUDE = f'import sys\nfrom pathlib import Path\nsys.path.insert(0, {str(ROOT/"scripts/deploy")!r})\n' \
          f'sys.path.append({str(ROOT/"scripts/performance")!r})\n'


class Scratch(unittest.TestCase):
    """`main` is the main checkout and `other` a second worktree, both made up."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name).resolve()
        self.main, self.other = self.tmp/'main', self.tmp/'other'
        self.folder = self.main/SHIPS
        self.folder.mkdir(parents=True)
        self.other.mkdir()
        self.patch(ship, 'shared_folder', return_value=self.folder)
        self.patch(ship, 'worktrees', return_value=[self.main, self.other])
        # Nothing here may reach the server: a test that asks it fakes these again.
        self.patch(ship.remote, 'load_target', side_effect=AssertionError('the target was read'))
        self.patch(ship.remote, 'run', side_effect=AssertionError('the server was asked'))
        self.out, self.err = io.StringIO(), io.StringIO()

    def patch(self, owner, name, *args, **kwargs):
        patcher = mock.patch.object(owner, name, *args, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def process(self, script, *argv):
        """A second Python process that prints a line once it holds what `script` takes, then waits."""
        child = subprocess.Popen([sys.executable, '-c', PRELUDE + script + '\nprint("held", flush=True)\nsys.stdin.read()',
                                  *map(str, argv)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)

        def end():
            child.kill()
            child.wait()
            child.stdin.close()
            child.stdout.close()
        self.addCleanup(end)
        self.assertEqual(child.stdout.readline(), 'held\n')
        return child

    def holder(self):
        return self.process('import ship\nfd = ship.take_lock(Path(sys.argv[1]))', self.folder)

    def run_main(self, *argv):
        with mock.patch.object(ship.sys, 'argv', ['ship.py', *argv]), contextlib.redirect_stdout(self.out), \
                contextlib.redirect_stderr(self.err):
            return ship.main()


class OneLock(Scratch):
    def test_a_second_ship_is_refused_before_it_does_anything(self):
        self.holder()
        (self.folder/'progress.json').write_text('the running ship\'s')
        with mock.patch.object(ship, 'ship') as shipped:
            self.assertEqual(self.run_main(), 1)
        self.assertFalse(shipped.called)
        self.assertIn('ship failed: ship_running', self.err.getvalue())
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ['progress.json', 'ship.lock'])
        self.assertEqual((self.folder/'progress.json').read_text(), 'the running ship\'s')

    def test_the_lock_is_held_for_the_whole_ship_and_free_after_it(self):
        seen = []

        def shipped(skip_publish, receipt):
            seen.append((ship.held(self.folder/'ship.lock'), ship.LOCK is not None))
            return {}
        with mock.patch.object(ship, 'ship', shipped), mock.patch.object(ship, 'RECEIPTS', self.folder):
            self.assertEqual(self.run_main(), 0)
        self.assertEqual(seen, [(True, True)])
        self.assertEqual((ship.held(self.folder/'ship.lock'), ship.LOCK), (False, None))

    def test_a_lock_that_cannot_be_opened_stops_the_ship(self):
        (self.folder/'ship.lock').mkdir()
        with mock.patch.object(ship, 'ship') as shipped:
            self.assertEqual(self.run_main(), 1)
        self.assertFalse(shipped.called)
        self.assertIn('ship_lock_unreadable', self.err.getvalue())

    def test_the_lock_lives_as_long_as_the_deploy_a_stopped_ship_leaves_behind(self):
        checkout, pid = self.tmp/'checkout', self.tmp/'deploy.pid'
        (checkout/'scripts/deploy').mkdir(parents=True)
        (checkout/'scripts/deploy/stack.py').write_text(
            f'import os, time\nfrom pathlib import Path\nPath({str(pid)!r}+".new").write_text(str(os.getpid()))\n'
            f'os.replace({str(pid)!r}+".new", {str(pid)!r})\ntime.sleep(60)\n')
        script = PRELUDE + ('import ship\nship.ROOT = Path(sys.argv[1])\nship.refuse_measurement = lambda: None\n'
                            'ship.LOCK = ship.take_lock(Path(sys.argv[2]))\nship.deploy()\n')
        parent = subprocess.Popen([sys.executable, '-c', script, str(checkout), str(self.folder)])

        def end():
            parent.kill()
            parent.wait()
            if pid.exists():
                with contextlib.suppress(ProcessLookupError):
                    os.kill(int(pid.read_text()), signal.SIGKILL)
        self.addCleanup(end)
        self.wait_until(pid.exists)
        parent.send_signal(signal.SIGTERM)
        parent.wait(10)
        self.assertTrue(ship.held(self.folder/'ship.lock'), 'the deploy still runs')
        os.kill(int(pid.read_text()), signal.SIGKILL)
        self.wait_until(lambda: not ship.held(self.folder/'ship.lock'))

    def wait_until(self, done):
        deadline = time.monotonic() + 10
        while not done():
            self.assertLess(time.monotonic(), deadline)
            time.sleep(0.02)

    def test_every_checkout_locks_in_the_main_one(self):
        mock.patch.stopall()  # the real shared_folder and worktrees, on a made repository
        main, second = self.tmp/'repo', self.tmp/'a worktree'
        main.mkdir()
        for argv in (['init', '--quiet'], ['commit', '--quiet', '--allow-empty', '-m', 'made'],
                     ['worktree', 'add', '--quiet', '--detach', str(second)]):
            subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c', 'commit.gpgsign=false',
                            *argv], cwd=main, check=True, capture_output=True)
        for checkout in (main, second):
            with self.subTest(checkout=checkout.name), mock.patch.object(ship, 'ROOT', checkout), \
                    mock.patch.object(ship, 'RECEIPTS', checkout/SHIPS):
                self.assertEqual(ship.shared_folder(), main/SHIPS)
                self.assertEqual(ship.worktrees(), [main, second])


class Mac(Scratch):
    def lock_file(self, procedure, checkout):
        folder = checkout/p14_oracle.PROCEDURES[procedure]['runs'].relative_to(p14_oracle.ROOT)/'20261223T000000Z'
        folder.mkdir(parents=True)
        return folder/'controller.lock'

    def test_a_live_controller_is_seen_and_a_killed_one_frees_it(self):
        run = self.lock_file('P14-T007', self.other).parent
        controller = self.process('import p14_oracle\nlock = p14_oracle.controller_lock(Path(sys.argv[1]))', run)
        self.assertTrue(ship.measuring_here())
        controller.kill()
        controller.wait()
        self.assertFalse(ship.measuring_here())

    def test_the_run_folders_of_every_procedure_are_looked_at(self):
        self.assertFalse(ship.measuring_here(), 'no run folder is not unreadable')
        for procedure in p14_oracle.PROCEDURES:
            with self.subTest(procedure=procedure), open(self.lock_file(procedure, self.other), 'a') as handle:
                self.assertFalse(ship.measuring_here(), 'a finished run keeps its file')
                fcntl.flock(handle, fcntl.LOCK_EX)
                self.assertTrue(ship.measuring_here())

    def unknown(self):
        with self.assertRaises(ship.Failed) as caught:
            ship.refuse_measurement()
        self.assertEqual(caught.exception.kind, 'measurement_unknown')
        return str(caught.exception)

    def test_a_run_folder_that_cannot_be_read_is_not_quiet(self):
        runs = self.lock_file('P14-T005', self.main).parent.parent
        runs.chmod(0)
        self.addCleanup(runs.chmod, 0o700)
        self.assertIn('mac: PermissionError', self.unknown())

    def test_a_lock_file_that_cannot_be_read_is_not_quiet(self):
        path = self.lock_file('P14-T005', self.main)
        path.write_text('')
        path.chmod(0)
        self.assertIn('mac: PermissionError', self.unknown())

    def test_worktrees_that_cannot_be_listed_are_not_quiet(self):
        for answer in (dict(side_effect=ship.Failed('command_failed')), dict(return_value=[])):
            with self.subTest(answer=answer), mock.patch.object(ship, 'worktrees', **answer):
                self.assertIn('mac: command_failed', self.unknown())


class Server(Scratch):
    """The script really runs, in bash, against a made `docker`."""
    LABELS = (p14_oracle.LABEL, p13_oracle.LABEL, build_drill.LABEL)

    def server(self, running=(), docker_code=0, cut=False):
        tools, self.asked = self.tmp/'tools', self.tmp/'asked'
        tools.mkdir(exist_ok=True)
        self.asked.write_text('')
        cases = ''.join(f'*label={label}) echo abc123;;' for label in running)
        (tools/'docker').write_text(f'#!/bin/sh\necho "$*" >> "{self.asked}"\ncase "$*" in {cases} esac\nexit {docker_code}\n')
        (tools/'docker').chmod(0o700)

        def remote_run(target, script, operation, stage, **options):
            self.options = options
            done = subprocess.run(['bash', '-c', script], env=dict(os.environ, PATH=f'{tools}:{os.environ["PATH"]}'),
                                  capture_output=True, text=True)
            if done.returncode:
                raise ship.remote.RemoteError('remote_failed')
            return '' if cut else done.stdout
        self.patch(ship.remote, 'load_target', return_value={})
        self.patch(ship.remote, 'run', remote_run)

    def refused(self):
        with self.assertRaises(ship.Failed) as caught:
            ship.refuse_measurement()
        return caught.exception.kind, str(caught.exception)

    def test_a_quiet_server_lets_a_ship_through_and_every_label_is_asked(self):
        self.server()
        ship.refuse_measurement()
        self.assertEqual(self.asked.read_text().splitlines(),
                         [f'ps -q --filter label={label}' for label in self.LABELS])
        self.assertEqual((self.options['root'], self.options['timeout']), (True, 60))

    def test_a_running_container_of_any_measurement_refuses(self):
        for label in self.LABELS:
            with self.subTest(label=label):
                self.server(running=[label])
                self.assertEqual(self.refused(), ('measurement_running', 'measurement_running: server'))

    def test_a_server_that_does_not_answer_in_full_is_unknown(self):
        unknown = 'measurement_unknown: server: '
        for answer, kind in ((dict(docker_code=1), 'remote_failed'), (dict(cut=True), 'ValueError')):
            with self.subTest(answer=answer):
                self.server(**answer)
                self.assertEqual(self.refused(), ('measurement_unknown', unknown + kind))
        self.patch(ship.remote, 'load_target', side_effect=ship.remote.RemoteError('target_missing'))
        self.assertEqual(self.refused()[1], unknown + 'target_missing')

    def test_the_server_is_not_asked_while_this_mac_measures(self):
        with mock.patch.object(ship, 'measuring_here', return_value=True):
            self.assertEqual(self.refused()[1], 'measurement_running: mac')  # setUp fails a server call


class Refusal(Scratch):
    """main() with the measurement question itself faked: when it is asked and what a yes stops."""

    def ship(self, *argv, answers):
        self.order = []

        def run(command, check=True):
            self.order.append(command[1])
            return 'https://github.com/o/r/actions/runs/7' if command[:3] == ['gh', 'workflow', 'run'] else ''

        def child(command, **kwargs):
            self.order.append(command[-1])
            return subprocess.CompletedProcess(command, 0)

        def asked():
            self.order.append('asked')
            if answers.pop(0):
                raise ship.Failed('measurement_running', 'mac')
        with mock.patch.object(ship, 'run', run), mock.patch.object(ship, 'refuse_measurement', asked), \
                mock.patch.object(ship, 'RECEIPTS', self.folder), mock.patch.object(ship.subprocess, 'run', child), \
                mock.patch.object(ship.subprocess, 'Popen'), mock.patch.object(ship, 'full_sha', return_value=A), \
                mock.patch.object(ship, 'nothing_to_ship', return_value=None), \
                mock.patch.object(ship.preflight, 'preflight', return_value=True), \
                mock.patch.object(ship, 'follow', return_value=7), mock.patch.object(ship, 'stale_pins', return_value=[]), \
                mock.patch.object(ship, 'proven_checks', return_value=7), mock.patch.object(ship, 'tested_base'), \
                mock.patch.object(ship, 'capabilities', return_value={}):
            return self.run_main(*argv)

    def receipt(self):
        found = list(self.folder.glob('*-ship.json'))
        self.assertEqual(len(found), 1)
        document = json.loads(found[0].read_text())
        found[0].unlink()
        return document

    def test_a_measurement_refuses_before_anything_starts_in_both_modes(self):
        for argv in ((), ('--skip-publish',)):
            with self.subTest(argv=argv):
                self.assertEqual(self.ship(*argv, answers=[True]), 1)
                self.assertEqual(self.order, ['asked'])
                document = self.receipt()
                self.assertEqual((document['error_kind'], document['stages']), ('measurement_running', []))

    def test_a_measurement_started_during_the_publish_stops_the_deploy(self):
        self.assertEqual(self.ship(answers=[False, True]), 1)
        self.assertEqual(self.order[-1], 'asked')
        self.assertIn('workflow', self.order)
        self.assertNotIn('deploy', self.order)
        last = self.receipt()['stages'][-1]
        self.assertEqual((last['name'], last['error_kind']), ('deploy', 'measurement_running'))

    def test_the_second_question_is_asked_right_before_the_deploy(self):
        self.assertEqual(self.ship(answers=[False, False]), 0)
        self.assertEqual(self.order[-2:], ['asked', 'deploy'])


class Progress(Scratch):
    def progress(self):
        return json.loads((self.folder/'progress.json').read_text())

    def test_each_stage_and_the_end_are_reported(self):
        receipt = ship.Receipt(False, progress=self.folder)
        self.assertEqual((self.progress()['running'], self.progress()['ended']), (None, None))
        receipt.commit = A
        receipt.run_id = 7
        receipt.open('publish')
        now = self.progress()
        self.assertEqual((now['running']['name'], now['commit'], now['run_id'], now['stages']), ('publish', A, 7, []))
        self.assertRegex(now['running']['started'], r'^[0-9]{8}T[0-9]{6}Z$')
        receipt.close(7)
        self.assertEqual((self.progress()['running'], [s['name'] for s in self.progress()['stages']]), (None, ['publish']))
        with mock.patch.object(ship, 'RECEIPTS', self.folder):
            receipt.write('deploy_failed')
        ended = self.progress()['ended']
        self.assertEqual((ended['passed'], ended['error_kind']), (False, 'deploy_failed'))

    def test_ship_reports_the_publish_run_it_follows(self):
        seen = []

        def follow(run_id, *args):
            seen.append((self.progress()['run_id'], self.progress()['running']['name']))
            raise ship.Failed('publish_images_failed')
        with mock.patch.object(ship, 'run', return_value=''), mock.patch.object(ship, 'refuse_measurement'), \
                mock.patch.object(ship.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0)), \
                mock.patch.object(ship.subprocess, 'Popen'), mock.patch.object(ship, 'full_sha', return_value=A), \
                mock.patch.object(ship, 'nothing_to_ship', return_value=None), \
                mock.patch.object(ship.preflight, 'preflight', return_value=True), \
                mock.patch.object(ship, 'dispatch', return_value=7), mock.patch.object(ship, 'follow', follow), \
                contextlib.redirect_stderr(self.err), self.assertRaises(ship.Failed):
            ship.ship(False, ship.Receipt(False, progress=self.folder))
        self.assertEqual(seen, [(7, 'publish')])

    def test_progress_is_replaced_whole_never_rewritten_in_place(self):
        receipt = ship.Receipt(False, progress=self.folder)
        with open(self.folder/'progress.json') as reader:  # a reader that opened it before the next change
            receipt.open('a stage with a long name')
            self.assertIsNone(json.loads(reader.read())['running'])
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ['progress.json'])

    def test_progress_that_cannot_be_written_changes_nothing(self):
        receipt = ship.Receipt(False, progress=self.folder)
        before = (self.folder/'progress.json').read_bytes()
        with mock.patch.object(ship.os, 'replace', side_effect=OSError('a detail')), contextlib.redirect_stderr(self.err):
            receipt.open('fetch')
            receipt.close()
        self.assertEqual([s['name'] for s in receipt.stages], ['fetch'])
        self.assertIn('ship progress not written: OSError', self.err.getvalue())
        self.assertNotIn('a detail', self.err.getvalue())
        self.assertEqual((self.folder/'progress.json').read_bytes(), before)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()), ['progress.json'])


class Status(Scratch):
    STARTED = '20261223T100000Z'
    DONE = [dict(name='fetch', elapsed_ms=1000, run_id=None, error_kind=None),
            dict(name='plan', elapsed_ms=12000, run_id=None, error_kind=None)]

    def progress(self, running='publish', ended=None, **changed):
        document = dict(schema_version=1, started=self.STARTED, commit=A, skip_publish=False, run_id=7, stages=self.DONE,
                        running=running and dict(name=running, started='20261223T100020Z'), ended=ended)
        (self.folder/'progress.json').write_text(json.dumps(document | changed))

    def receipt(self, checkout, started, **changed):
        document = dict(schema_version=1, kind='ship', started=started, finished=started, elapsed_ms=90000, commit='b'*40,
                        skip_publish=False, nothing_to_ship=False, passed=True, error_kind=None, stages=self.DONE)
        (checkout/SHIPS).mkdir(parents=True, exist_ok=True)
        (checkout/SHIPS/f'{started}-ship.json').write_text(json.dumps(document | changed))

    def files(self):
        return {str(p.relative_to(self.tmp)): p.read_bytes() for p in self.tmp.rglob('*') if p.is_file()}

    def status(self):
        """The lines, with proof that asking changed no file (setUp fails a server call)."""
        before, self.out = self.files(), io.StringIO()
        self.assertEqual(self.run_main('--status'), 0)
        self.assertEqual(self.files(), before)
        return self.out.getvalue().splitlines()

    def test_a_running_ship_shows_its_stage_seconds_run_and_finished_stages(self):
        self.holder()
        self.progress()
        now = calendar.timegm((2026, 12, 23, 10, 1, 2))
        with mock.patch.object(ship.time, 'time', return_value=now):
            self.assertEqual(self.status(), [f'a ship of {A[:12]} is running', 'stage: publish, 42 s in it', 'run ID: 7',
                                             'finished stages: fetch 1 s, plan 12 s'])
        self.progress(running=None, skip_publish=True, run_id=None)
        self.assertEqual(self.status()[:2], [f'a ship of {A[:12]} is running (skip publish)', 'between stages, after plan'])

    def test_a_deploy_left_behind_is_told_from_a_running_ship(self):
        self.holder()
        self.progress(running=None, ended=dict(finished=self.STARTED, passed=False, error_kind='Terminated'))
        self.assertIn('ended (Terminated) in stage plan, but a process it started still holds the lock', self.status()[0])

    def test_a_ship_that_left_no_receipt_names_its_stage(self):
        self.receipt(self.main, '20261223T090000Z')  # an earlier ship's
        self.progress()
        self.assertEqual(self.status()[0], f'the ship of {A[:12]} ended without a receipt in stage publish')

    def test_the_newest_receipt_of_any_checkout_is_the_last_result(self):
        self.progress(running=None, ended=dict(finished=self.STARTED, passed=True, error_kind=None))
        self.receipt(self.main, '20261223T090000Z')
        self.receipt(self.other, self.STARTED, passed=False, error_kind='deploy_failed')
        self.assertEqual(self.status(), [f'last ship: {"b"*12}, deploy_failed, started {self.STARTED}, 90 s',
                                         'stages: fetch 1 s, plan 12 s'])
        self.receipt(self.main, '20261223T110000Z', nothing_to_ship=True)
        self.assertIn(', nothing to ship, started 20261223T110000Z', self.status()[0])

    def test_a_receipt_removed_with_its_checkout_is_still_told(self):
        self.progress(running=None, ended=dict(finished='20261223T100500Z', passed=True, error_kind=None))
        self.assertEqual(self.status()[0], f'last ship: {A[:12]}, passed, finished 20261223T100500Z')

    def test_no_ship_and_an_unreadable_progress_are_said(self):
        self.assertEqual(self.status(), ['no ship is recorded'])
        (self.folder/'progress.json').write_text('{"schema')
        self.assertEqual(self.status(), ['progress.json cannot be read', 'no ship is recorded'])
        self.holder()
        self.assertEqual(self.status(), ['a ship is running; its progress cannot be read'])

    def test_status_and_plan_work_while_a_ship_holds_the_lock(self):
        self.holder()
        self.assertEqual(self.status(), ['a ship is running; it has not reported progress'])
        with mock.patch.object(ship, 'run', return_value=''), mock.patch.object(ship, 'full_sha', return_value=A), \
                mock.patch.object(ship.ship_plan, 'plan', return_value=dict(lines=['the plan'], answered=True)):
            self.assertEqual(self.run_main('--plan'), 0)
        self.assertIn('the plan', self.out.getvalue())


if __name__ == '__main__':
    unittest.main()

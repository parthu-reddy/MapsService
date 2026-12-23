"""One SSH connection for one deploy (remote.shared_connection). A stub `ssh` on PATH stands in for OpenSSH and records
every invocation; one class drives the real ssh against a throwaway sshd on 127.0.0.1. Nothing here contacts a host."""
import getpass
import io
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import remote  # noqa: E402
import stack  # noqa: E402

TARGET = dict(host='192.0.2.1', user='u', ssh_key_path='/nowhere/key')
TODAY = ['ssh', '-i', '/nowhere/key', '-o', 'BatchMode=yes', '-o', 'IdentitiesOnly=yes', '-o', 'ConnectTimeout=15',
         '-o', 'StrictHostKeyChecking=yes', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=4', 'u@192.0.2.1']

# The master does what OpenSSH's does here: makes the socket, lives as long as its remote command (`cat` ends with the
# pipe; anything else does not), and removes the socket when it ends. STUB picks the fault.
STUB = '''#!%s
import json, os, sys, time
args, fault = sys.argv[1:], os.environ.get('STUB', '')
with open(os.environ['STUB_CALLS'], 'a') as calls:
    calls.write(json.dumps(args) + '\\n')
path = next((a.split('=', 1)[1] for a in args if a.startswith('ControlPath=')), None)
if '-O' in args:
    sys.exit(0 if os.path.exists(path) else 255)
if '-M' in args:
    with open(os.environ['STUB_PID'], 'w') as file:
        file.write(str(os.getpid()))
    if fault == 'refused':
        sys.exit(255)
    if fault != 'silent':
        open(path, 'w').close()
    if args[-1] == 'cat >/dev/null':
        sys.stdin.buffer.read()
    if args[-1] != 'cat >/dev/null' or fault == 'stubborn':  # stubborn: an abandoned call still holds a channel
        time.sleep(30)
    if os.path.exists(path):
        os.unlink(path)
    sys.exit(0)
sys.stdin.buffer.read()
if fault == 'drop':
    sys.exit(255)
print('done')
''' % sys.executable


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def socket_folder(argv):
    return Path(next(a for a in argv if a.startswith('ControlPath=')).split('=', 1)[1]).parent


class Stubbed(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        (self.dir/'ssh').write_text(STUB)
        (self.dir/'ssh').chmod(0o755)
        environment = mock.patch.dict(os.environ, {'PATH': f"{self.dir}{os.pathsep}{os.environ['PATH']}", 'STUB': '',
                                                   'STUB_CALLS': str(self.dir/'calls'), 'STUB_PID': str(self.dir/'pid')})
        environment.start()
        self.addCleanup(environment.stop)
        self.assertEqual(shutil.which('ssh'), str(self.dir/'ssh'))  # never the real one
        logged = mock.patch('sys.stderr', new_callable=io.StringIO)
        self.stderr = logged.start()
        self.addCleanup(logged.stop)

    def calls(self):
        path = self.dir/'calls'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def masters(self):
        return [argv for argv in self.calls() if '-M' in argv]

    def executions(self):
        return [argv for argv in self.calls() if '-M' not in argv and '-O' not in argv]

    def shared_records(self):
        records = [json.loads(line) for line in self.stderr.getvalue().splitlines()]
        return [(r['stage'], r['error_kind']) for r in records if r['operation'] == 'remote_share']

    def assert_master_gone(self):
        self.assertFalse(alive(int((self.dir/'pid').read_text())), 'the master is still running')
        self.assertFalse(socket_folder(self.masters()[0]).exists(), 'the socket folder is left behind')

    def call(self):
        return remote.run(TARGET, 'true', 'op', 'stage', retain_stderr=False)


class Argv(Stubbed):
    def test_without_sharing_the_argv_is_todays(self):
        self.assertEqual(remote.ssh_argv(TARGET), TODAY)

    def test_only_the_shared_target_gets_the_socket(self):
        with remote.shared_connection(TARGET):
            argv = remote.ssh_argv(TARGET)
            folder = socket_folder(argv)
            self.assertEqual(argv, [*TODAY[:-1], '-o', 'ControlMaster=no', '-o', f'ControlPath={folder}/s', TODAY[-1]])
            for key, value in (('host', '192.0.2.2'), ('user', 'v'), ('ssh_key_path', '/nowhere/other')):
                other = dict(TARGET, **{key: value})
                self.assertNotIn('ControlPath', ' '.join(remote.ssh_argv(other)), key)
            with remote.shared_connection(dict(TARGET, host='192.0.2.2')):  # a use inside a use changes nothing
                self.assertEqual(remote.ssh_argv(TARGET), argv)
            self.assertEqual(remote.ssh_argv(TARGET), argv)  # and leaving it closes nothing
        self.assertEqual(remote.ssh_argv(TARGET), TODAY)
        self.assertEqual(len(self.masters()), 1)


class Lifetime(Stubbed):
    def test_several_calls_use_one_master_and_it_is_closed_after_them(self):
        with remote.shared_connection(TARGET):
            self.assertEqual([self.call(), self.call()], ['done\n', 'done\n'])
            folder = socket_folder(self.masters()[0])
            self.assertEqual(stat.S_IMODE(folder.stat().st_mode), 0o700)
        self.assertEqual((len(self.masters()), len(self.executions())), (1, 2))
        self.assertEqual({socket_folder(argv) for argv in self.executions()}, {folder})
        self.assert_master_gone()
        self.assertEqual(self.shared_records(), [('start', None), ('close', None)])
        for private in ('192.0.2.1', '/nowhere/key', str(folder)):
            self.assertNotIn(private, self.stderr.getvalue())

    def test_a_second_deploy_in_the_same_process_shares_again(self):
        for _ in range(2):
            with remote.shared_connection(TARGET):
                self.call()
        self.assertEqual(len({socket_folder(argv) for argv in self.masters()}), 2)
        self.assertTrue(all('ControlMaster=no' in argv for argv in self.executions()))

    def test_nothing_is_started_until_a_call_needs_it(self):
        with remote.shared_connection(TARGET):
            pass
        self.assertEqual(self.calls(), [])

    def test_a_server_that_will_not_share_is_asked_once_and_the_calls_go_on(self):
        for fault in ('refused', 'silent'):  # the master exits; the master lives and never listens
            with self.subTest(fault), mock.patch.dict(os.environ, {'STUB': fault}), \
                    mock.patch.object(remote, 'SHARE_READY_SECONDS', 0.5), mock.patch.object(remote, 'SHARE_CLOSE_SECONDS', 0.2):
                (self.dir/'calls').unlink(missing_ok=True)
                with remote.shared_connection(TARGET):
                    self.assertEqual([self.call(), self.call()], ['done\n', 'done\n'])
                    self.assert_master_gone()  # at once, not at the end of the deploy
                self.assertEqual(len(self.masters()), 1)
                self.assertEqual(self.executions(), [[*TODAY[1:], remote.wrapper()]] * 2)
        self.assertEqual(self.shared_records(), [('start', 'share_unavailable')] * 2)

    def test_a_dropped_call_is_ssh_unavailable_and_runs_once(self):
        os.environ['STUB'] = 'drop'
        with self.assertRaises(remote.RemoteError) as caught, remote.shared_connection(TARGET):
            self.call()
        self.assertEqual(caught.exception.kind, 'ssh_unavailable')
        self.assertEqual(len(self.executions()), 1)

    def test_an_exception_still_closes_and_is_the_one_that_comes_out(self):
        failure = ValueError('the deploy itself')
        with self.assertRaises(ValueError) as caught, remote.shared_connection(TARGET):
            self.call()
            raise failure
        self.assertIs(caught.exception, failure)
        self.assert_master_gone()

    def test_a_failure_while_closing_hides_neither_the_result_nor_the_exception(self):
        stop = remote._Share.stop

        def broken(share):
            stop(share)
            raise RuntimeError('closing')
        with mock.patch.object(remote._Share, 'stop', broken):
            with remote.shared_connection(TARGET):
                result = self.call()
            with self.assertRaisesRegex(ValueError, 'deploy'), remote.shared_connection(TARGET):
                self.call()
                raise ValueError('deploy')
        self.assertEqual(result, 'done\n')
        self.assertEqual(self.shared_records().count(('close', 'close_failed')), 2)

    def test_a_master_that_will_not_end_is_terminated(self):
        os.environ['STUB'] = 'stubborn'
        with mock.patch.object(remote, 'SHARE_CLOSE_SECONDS', 0.3):
            started = time.monotonic()
            with remote.shared_connection(TARGET):
                self.call()
        self.assertLess(time.monotonic()-started, 10)
        self.assert_master_gone()
        self.assertEqual(self.shared_records()[-1], ('close', 'master_terminated'))

    def test_the_master_ends_when_its_parent_is_killed(self):
        script = (f'import sys, time; sys.path.insert(0, {str(ROOT/"scripts/deploy")!r}); import remote\n'
                  f'with remote.shared_connection({TARGET!r}):\n'
                  f'    remote.ssh_argv({TARGET!r}); print("ready", flush=True); time.sleep(30)\n')
        parent = subprocess.Popen([sys.executable, '-c', script], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(parent.wait)
        self.addCleanup(parent.stdout.close)
        self.addCleanup(parent.kill)
        self.assertEqual(parent.stdout.readline(), 'ready\n')
        pid = int((self.dir/'pid').read_text())
        self.assertTrue(alive(pid))
        parent.kill()  # SIGKILL: no `finally` runs
        parent.wait()
        deadline = time.monotonic() + 10
        while alive(pid) and time.monotonic() < deadline:
            time.sleep(0.02)
        gone = not alive(pid)
        if not gone:
            os.kill(pid, 9)
        shutil.rmtree(socket_folder(self.masters()[0]), ignore_errors=True)  # a killed parent leaves the empty folder
        self.assertTrue(gone, 'the master outlived its killed parent')


class Deploy(Stubbed):
    CONFIG = stack.load_config()

    def test_the_calls_of_a_deploy_share_and_its_record_is_unchanged(self):
        def run_deploy(config, target, *args):
            return dict(passed=True, checks={target['host']: [self.call(), self.call()]})
        with mock.patch.object(stack, 'run_deploy', side_effect=run_deploy):
            outcome = stack.deploy(self.CONFIG, TARGET, {})
        self.assertEqual((len(self.masters()), len(self.executions())), (1, 2))
        self.assertTrue(all('ControlMaster=no' in argv for argv in self.executions()))
        self.assert_master_gone()
        self.assertEqual({k: v for k, v in outcome.items() if k not in stack.Timings().record()},
                         dict(passed=True, checks={'192.0.2.1': ['done\n', 'done\n']}, secrets_passes=0))

    def test_a_refusing_gate_starts_no_ssh(self):
        with mock.patch.object(stack.operate, 'gates', return_value=['published_port:database']), \
                mock.patch.object(stack.pins, 'load', return_value=({}, [])), \
                mock.patch.object(stack, 'environment', return_value='A=1'):
            with self.assertRaisesRegex(stack.CheckFailed, 'published_port:database'):
                stack.deploy(self.CONFIG, TARGET, {})
        self.assertEqual(self.calls(), [])


class RealOpenSSH(unittest.TestCase):
    """The behaviour the stub assumes, from the installed ssh against a throwaway sshd run as this user."""

    @classmethod
    def setUpClass(cls):
        sshd = shutil.which('sshd') or shutil.which('sshd', path='/usr/sbin')
        if not sshd or not shutil.which('ssh-keygen'):
            raise unittest.SkipTest('sshd_unavailable')
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        d = cls.dir = Path(folder.name).resolve()
        for name in ('host', 'id'):
            subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(d/name)], check=True)
        with socket.socket() as free:
            free.bind(('127.0.0.1', 0))
            cls.port = free.getsockname()[1]
        (d/'known').write_text(f'[127.0.0.1]:{cls.port} ' + (d/'host.pub').read_text())
        (d/'config').write_text(f'Port {cls.port}\nListenAddress 127.0.0.1\nHostKey {d}/host\nPidFile none\n'
                                f'AuthorizedKeysFile {d}/id.pub\nUsePAM no\nStrictModes no\nPasswordAuthentication no\n')
        server = subprocess.Popen([sshd, '-D', '-f', str(d/'config'), '-E', str(d/'log')], stdin=subprocess.DEVNULL)
        cls.addClassCleanup(server.wait)
        cls.addClassCleanup(server.terminate)
        cls.target = dict(host='127.0.0.1', user=getpass.getuser(), ssh_key_path=str(d/'id'))
        argv = remote._direct_argv

        def here(target):  # the same argv, pointed at this sshd and away from the user's ssh files
            base = argv(target)
            return [base[0], '-F', '/dev/null', '-p', str(cls.port), '-o', f'UserKnownHostsFile={d}/known', *base[1:]]
        patch = mock.patch.object(remote, '_direct_argv', here)
        patch.start()
        cls.addClassCleanup(patch.stop)
        deadline = time.monotonic() + 5
        while subprocess.run([*remote.ssh_argv(cls.target), 'true'], capture_output=True, timeout=30).returncode:
            if server.poll() is not None or time.monotonic() > deadline:
                raise unittest.SkipTest('sshd_unavailable')
            time.sleep(0.05)

    def connections(self):
        return (self.dir/'log').read_text().count('Accepted publickey')

    def execute(self, argv, command):
        result = subprocess.run([*argv, command], capture_output=True, timeout=30)
        return result.returncode, result.stdout

    def test_one_connection_and_a_direct_one_when_the_socket_is_gone_or_dead(self):
        before = self.connections()
        with mock.patch('sys.stderr', new_callable=io.StringIO), remote.shared_connection(self.target):
            argv = remote.ssh_argv(self.target)
            self.assertEqual(self.execute(argv, 'echo a; exit 7'), (7, b'a\n'))
            self.assertEqual(self.execute(argv, 'echo b'), (0, b'b\n'))
            self.assertEqual(self.connections()-before, 1)
            remote._share.master.kill()  # leaves a socket nothing listens on
            remote._share.master.wait()
            self.assertTrue((socket_folder(argv)/'s').exists())
            self.assertEqual(self.execute(argv, 'echo c'), (0, b'c\n'))
            (socket_folder(argv)/'s').unlink()
            self.assertEqual(self.execute(argv, 'echo d'), (0, b'd\n'))
            self.assertEqual(self.connections()-before, 3)

    def test_a_master_dying_in_mid_call_gives_255_and_the_command_ran_once(self):
        marks, started = self.dir/'marks', self.dir/'started'
        with mock.patch('sys.stderr', new_callable=io.StringIO), remote.shared_connection(self.target):
            call = subprocess.Popen([*remote.ssh_argv(self.target), f'echo x >> {marks}; touch {started}; sleep 2'],
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            deadline = time.monotonic() + 20
            while not started.exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            remote._share.master.kill()
            call.communicate(timeout=30)
        self.assertEqual((call.returncode, marks.read_text()), (255, 'x\n'))


if __name__ == '__main__':
    unittest.main()

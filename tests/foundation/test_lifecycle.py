"""Independent adverse boundaries for the development command supervisor."""
from pathlib import Path
import importlib.util
import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('lifecycle', ROOT/'scripts/dev/lifecycle.py')
lifecycle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lifecycle)


class LifecycleTests(unittest.TestCase):
    def test_runtime_filesystem_budget_is_inclusive_and_does_not_create_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp)/'not-created'/'runtime'
            for available, expected in [(4999999999,False),(5000000000,True),(5000000001,True)]:
                with self.subTest(available=available), patch.object(lifecycle.shutil,'disk_usage') as usage:
                    usage.return_value.free = available
                    result = lifecycle.disk_check(target,5000000000)
                    self.assertEqual(result['ok'],expected)
                    self.assertEqual(result['required_bytes'],5000000000)
                    usage.assert_called_once_with(Path(temp).resolve())
                    self.assertFalse(target.parent.exists())

    def test_names_cannot_select_existing_preview_or_escape_runtime(self):
        for name in ['../P02', '/tmp/state', 'a/b', 'Local', 'a\n', 'x'*33]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                lifecycle.runtime_path(name)
        self.assertEqual(lifecycle.runtime_path('local'), ROOT/'.tools/dev/local')

    def test_supervisor_stops_child_process_group_and_preserves_output(self):
        # Real child and grandchild; no Docker mock can establish process cancellation.
        with tempfile.TemporaryDirectory() as temp:
            marker = Path(temp)/'child.pid'
            runner = lifecycle.Runner('bounded-child-regression')
            stopped = Path(temp)/'stopped'
            child = "import signal,time,sys;from pathlib import Path;signal.signal(signal.SIGTERM,lambda *_:(Path(sys.argv[1]).write_text('terminated'),sys.exit(0)));print('child-ready',flush=True);time.sleep(60)"
            script = "import subprocess,sys,time;from pathlib import Path;p=subprocess.Popen([sys.executable,'-c',sys.argv[2],sys.argv[3]]);Path(sys.argv[1]).write_text(str(p.pid));print('started',flush=True);time.sleep(60)"
            before = time.monotonic()
            with self.assertRaises(subprocess.TimeoutExpired):
                runner.call('long-child',[sys.executable,'-c',script,str(marker),child,str(stopped)],timeout=.8)
            self.assertLess(time.monotonic()-before,5)
            self.assertEqual(runner.report['commands'][0]['exit_code'],124)
            self.assertIn('started',(runner.path/'0.stdout').read_text())
            self.assertEqual(stopped.read_text(),'terminated')
            self.assertIn('child-ready',(runner.path/'0.stdout').read_text())
            runner.finish('expected_timeout')

    def test_output_redacts_known_secret_and_error_does_not_echo_it(self):
        runner = lifecycle.Runner('redaction-regression')
        value = 'synthetic-private-value-0123456789'
        runner.redactions.append(value)
        # Secret arrives over environment; never in command arguments.
        output, _ = runner.call('redact',[sys.executable,'-c',"import os;print(os.environ['FIXTURE_SECRET'])"],
                                env=dict(runner.env,FIXTURE_SECRET=value))
        self.assertEqual(output,'[REDACTED]')
        self.assertNotIn(value,(runner.path/'0.stdout').read_text())
        runner.finish('passed')

    def test_owned_supervision_accepts_private_stdin_without_arguments(self):
        import inspect
        sys.path.insert(0,str(ROOT/'scripts/dev'))
        from owned_process import run
        self.assertIn('input',inspect.signature(run).parameters,'Owned supervision must accept private stdin')
        result=run([sys.executable,'-c',"import sys;print(len(sys.stdin.read()))"],cwd=ROOT,timeout=3,input='synthetic fixture input')
        self.assertEqual(result.returncode,0)
        self.assertEqual(result.stdout.strip(),'23')
        self.assertNotIn('synthetic fixture input',str(result.args)+result.stdout+result.stderr)

    def test_sigterm_runs_fixture_finally_after_stopping_owned_command(self):
        # Distinct from a command timeout: OS cancellation must reach fixture teardown.
        with tempfile.TemporaryDirectory() as folder:
            ready=Path(folder)/'ready';finished=Path(folder)/'finally'
            child="import sys,time;from pathlib import Path;Path(sys.argv[1]).write_text(str(__import__('os').getpid()));print('owned-ready',flush=True);time.sleep(60)"
            script="""import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from owned_process import install_cancellation,run
install_cancellation()
try:
    run([sys.executable,'-c',sys.argv[2],sys.argv[3]],cwd=sys.argv[1],timeout=60,grace=.5)
except RuntimeError:
    pass
finally:
    Path(sys.argv[4]).write_text('cleaned')
"""
            parent=subprocess.Popen([sys.executable,'-c',script,str(ROOT/'scripts/dev'),child,str(ready),str(finished)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
            try:
                deadline=time.monotonic()+8
                while not ready.exists() and time.monotonic()<deadline and parent.poll() is None:time.sleep(.02)
                self.assertTrue(ready.exists())
                pid=int(ready.read_text());parent.send_signal(signal.SIGTERM);out,err=parent.communicate(timeout=5)
                self.assertEqual(parent.returncode,0,err);self.assertEqual(finished.read_text(),'cleaned')
                with self.assertRaises(ProcessLookupError):os.kill(pid,0)
            finally:
                if parent.poll() is None:os.killpg(parent.pid,signal.SIGKILL);parent.communicate(timeout=5)

    def test_sigterm_stops_a_command_a_worker_thread_owns(self):
        self.stop_worker_command('')

    def test_sigterm_between_a_workers_start_and_its_record_still_stops_the_command(self):
        self.stop_worker_command('gap')

    def stop_worker_command(self,mode):
        # A signal reaches only the main thread; ci_scan.py runs scanners from worker threads, whose own session the
        # terminal's or the runner's signal never reaches. Cancellation must end them too.
        with tempfile.TemporaryDirectory() as folder:
            ready=Path(folder)/'ready';finished=Path(folder)/'finally'
            # The pid is written whole before ready appears: run 49331861205 could otherwise read an empty file.
            child="import os,sys,time;from pathlib import Path;Path(sys.argv[1]+'.tmp').write_text(str(os.getpid()));os.replace(sys.argv[1]+'.tmp',sys.argv[1]);time.sleep(60)"
            script="""import os,signal,subprocess,sys,threading,time
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from owned_process import install_cancellation,run
install_cancellation()
if sys.argv[5]=='gap':
    # The signal lands after the child starts and before run() records it.
    real=subprocess.Popen
    def popen(*args,**kwargs):
        child=real(*args,**kwargs);os.kill(os.getpid(),signal.SIGTERM);time.sleep(.5);return child
    subprocess.Popen=popen
# Waits on an event, not Thread.join: on Python 3.12 the handler's exception interrupting join() can mark a running
# thread stopped, so the interpreter exited mid-communicate and left the command a zombie (foundation-checks 49456164365).
done=threading.Event()
def work():
    try:run([sys.executable,'-c',sys.argv[2],sys.argv[3]],cwd=sys.argv[1],timeout=60,grace=.5)
    finally:done.set()
worker=threading.Thread(target=work)
try:
    # Started inside the try: in gap mode the signal can land before the next statement runs.
    worker.start()
    while not done.wait(.05):pass
except RuntimeError:
    Path(sys.argv[4]).write_text('stopped' if done.wait(10) else 'still running')
"""
            parent=subprocess.Popen([sys.executable,'-c',script,str(ROOT/'scripts/dev'),child,str(ready),str(finished),mode],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
            try:
                deadline=time.monotonic()+8
                while not ready.exists() and time.monotonic()<deadline and parent.poll() is None:time.sleep(.02)
                self.assertTrue(ready.exists())
                pid=int(ready.read_text())
                if mode!='gap':parent.send_signal(signal.SIGTERM)
                out,err=parent.communicate(timeout=15)
                self.assertEqual(parent.returncode,0,err);self.assertEqual(finished.read_text(),'stopped')
                with self.assertRaises(ProcessLookupError):os.kill(pid,0)
            finally:
                if parent.poll() is None:os.killpg(parent.pid,signal.SIGKILL);parent.communicate(timeout=5)


if __name__ == '__main__':
    unittest.main()

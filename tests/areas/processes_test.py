"""Actual owned child/grandchild cleanup and retained failure output."""
from pathlib import Path
import importlib.util, subprocess, sys, tempfile, time, unittest
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('owned',ROOT/'scripts/dev/owned_process.py');owned=importlib.util.module_from_spec(spec);spec.loader.exec_module(owned)

class OwnedProcessTests(unittest.TestCase):
 def test_timeout_closes_group_and_keeps_output(self):
  with tempfile.TemporaryDirectory() as temp:
   stopped=Path(temp)/'stopped'
   child="import signal,sys,time;from pathlib import Path;signal.signal(signal.SIGTERM,lambda *_:(Path(sys.argv[1]).write_text('closed'),sys.exit(0)));print('child ready',flush=True);time.sleep(60)"
   parent="import subprocess,sys,time;subprocess.Popen([sys.executable,'-c',sys.argv[1],sys.argv[2]]);print('parent ready',flush=True);time.sleep(60)"
   started=time.monotonic()
   with self.assertRaises(subprocess.TimeoutExpired) as result:owned.run([sys.executable,'-c',parent,child,str(stopped)],cwd=ROOT,timeout=.8,grace=1)
   self.assertLess(time.monotonic()-started,4);self.assertIn('child ready',result.exception.stdout);self.assertEqual(stopped.read_text(),'closed')
 def test_unresponsive_child_is_killed_and_reaped(self):
  started=time.monotonic()
  with self.assertRaises(subprocess.TimeoutExpired):owned.run([sys.executable,'-c',"import signal,time;signal.signal(signal.SIGTERM,signal.SIG_IGN);time.sleep(60)"],cwd=ROOT,timeout=.3,grace=.2)
  self.assertLess(time.monotonic()-started,3)
 def test_success_keeps_result(self):
  result=owned.run([sys.executable,'-c',"print('owned complete')"],cwd=ROOT,timeout=2);self.assertEqual(result.returncode,0);self.assertEqual(result.stdout,'owned complete\n')

if __name__=='__main__':unittest.main()

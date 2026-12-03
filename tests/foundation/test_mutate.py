import importlib.util
import json
import os
import signal
import subprocess
import time
from pathlib import Path
import sys
import tempfile
import unittest
import unittest.mock

MUTATE = Path(__file__).resolve().parents[2] / 'scripts/testing/mutate.py'
spec = importlib.util.spec_from_file_location('mutate', MUTATE)
mutate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mutate)

CHECK = "import sys; v=open('guarded.py').read(); print('FAIL: test_guard' if 'GOOD' not in v else 'ok'); sys.exit('GOOD' not in v)"
OTHER = "import sys; v=open('guarded.py').read(); print('FAIL: test_other'); sys.exit('GOOD' not in v)"


class MutateTests(unittest.TestCase):
    def test_outcomes_restore_and_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / 'guarded.py'
            target.write_text('x = "GOOD"\n')
            entries = [
                {'name': 'killed', 'file': str(target), 'old': 'GOOD', 'new': 'BAD', 'cwd': tmp,
                 'command': [sys.executable, '-c', CHECK], 'expect': 'test_guard'},
                {'name': 'elsewhere', 'file': str(target), 'old': 'GOOD', 'new': 'BAD', 'cwd': tmp,
                 'command': [sys.executable, '-c', OTHER], 'expect': 'test_guard'},
                {'name': 'survived', 'file': str(target), 'old': 'x =', 'new': 'y =', 'cwd': tmp,
                 'command': [sys.executable, '-c', CHECK], 'expect': 'test_guard'},
            ]
            spec_path = root / 'spec.json'
            spec_path.write_text(json.dumps(entries))
            self.assertEqual(mutate.main([str(spec_path), 'killed', '--out', str(root / 'a')]), 0)
            self.assertEqual(mutate.main([str(spec_path), '--out', str(root / 'b')]), 1)
            outcomes = {r['mutation']: r['outcome'] for r in json.loads((root / 'b/mutations.json').read_text())['results']}
            self.assertEqual(outcomes, {'killed': 'killed', 'elsewhere': 'killed_elsewhere', 'survived': 'survived'})
            self.assertEqual(target.read_text(), 'x = "GOOD"\n')
            target.write_text('x = "BROKEN"\n')  # a suite failing unmutated proves nothing
            self.assertEqual(mutate.main([str(spec_path), 'killed', '--out', str(root / 'c')]), 1)
            self.assertFalse((root / 'c/mutations.json').exists())
            self.assertTrue((root / 'c/baseline.log').is_file())
            target.write_text('x = "GOOD"\n')
            with self.assertRaises(SystemExit):  # an ambiguous snippet is refused before anything runs
                mutate.run_one(dict(entries[0], old='"'), root / 'a', root)


    def start(self, root, journal):
        """Run mutate.py in its own process on a command that waits until the file is mutated."""
        target = root / 'guarded.py'
        target.write_text('x = "GOOD"\n')
        wait = "import time,sys; v=open('guarded.py').read(); print('BAD' in v, flush=True); time.sleep(0 if 'GOOD' in v else 60)"
        spec_path = root / 'spec.json'
        spec_path.write_text(json.dumps([{'name': 'slow', 'file': str(target), 'old': 'GOOD', 'new': 'BAD', 'cwd': str(root),
                                          'command': [sys.executable, '-c', wait], 'expect': 'x'}]))
        process = subprocess.Popen([sys.executable, str(MUTATE), str(spec_path), '--out', str(root / 'out')],
                                   env=dict(os.environ, MAPS_MUTATE_JOURNAL=str(journal)))
        deadline = time.monotonic() + 30
        while 'BAD' not in target.read_text():
            self.assertLess(time.monotonic(), deadline, 'never mutated')
            time.sleep(0.05)
        return process, target

    def test_sigterm_and_sighup_restore_the_file(self):
        # 3 Dec 2026: a run stopped by a tool timeout left scripts/deploy/stack.py mutated.
        for signum in (signal.SIGTERM, signal.SIGHUP):
            with self.subTest(signum), tempfile.TemporaryDirectory() as tmp:
                root, journal = Path(tmp), Path(tmp) / 'journal'
                process, target = self.start(root, journal)
                process.send_signal(signum)
                self.assertEqual(process.wait(timeout=30), 128 + signum)
                self.assertEqual(target.read_text(), 'x = "GOOD"\n')
                self.assertEqual(list(journal.glob('*.json')), [])

    def test_the_next_run_restores_a_file_left_by_sigkill(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, journal = Path(tmp), Path(tmp) / 'journal'
            process, target = self.start(root, journal)
            process.kill()
            process.wait(timeout=30)
            self.assertIn('BAD', target.read_text())  # nothing can run on SIGKILL
            self.assertEqual(len(list(journal.glob('*.json'))), 1)
            other = root / 'other.json'
            other.write_text(json.dumps([{'name': 'noop', 'file': str(root / 'other.py'), 'old': 'A', 'new': 'B',
                                          'cwd': str(root), 'command': [sys.executable, '-c', 'pass'], 'expect': 'x'}]))
            (root / 'other.py').write_text('A\n')
            with unittest.mock.patch.object(mutate, 'JOURNAL', journal):
                mutate.main([str(other), '--out', str(root / 'next')])  # the noop survives; recovery is what matters
            self.assertEqual(target.read_text(), 'x = "GOOD"\n')
            self.assertEqual(list(journal.glob('*.json')), [])


if __name__ == '__main__':
    unittest.main()

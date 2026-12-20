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
    def setUp(self):
        # Never the checkout's journal: these tests also run under an outer mutate.py, which holds its lock.
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        patch = unittest.mock.patch.object(mutate, 'JOURNAL', Path(tmp.name) / 'journal')
        patch.start()
        self.addCleanup(patch.stop)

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


    def test_commands_write_no_bytecode_a_mutant_could_be_mistaken_for(self):
        check = "import sys, guarded; print('FAIL: test_guard'); sys.exit(guarded.x != 1)"
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.dict(os.environ):
            for name in ('PYTHONDONTWRITEBYTECODE', 'PYTHONPYCACHEPREFIX'):  # whatever this suite was started with
                os.environ.pop(name, None)
            root = Path(tmp)
            (root / 'guarded.py').write_text('x = 1\n')
            (root / 'spec.json').write_text(json.dumps([{'name': 'same-size', 'file': str(root / 'guarded.py'), 'old': 'x = 1', 'new': 'x = 2',
                                                         'cwd': tmp, 'command': [sys.executable, '-c', check], 'expect': 'test_guard'}]))
            self.assertEqual(mutate.main([str(root / 'spec.json'), '--out', str(root / 'out')]), 0)
            self.assertEqual(list(root.rglob('*.pyc')), [])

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

    def second_run(self, root, journal):
        """A run of another spec over the same file and journal."""
        (root / 'second.json').write_text(json.dumps([{'name': 'second', 'file': str(root / 'guarded.py'), 'old': 'x =',
                                                        'new': 'y =', 'cwd': str(root),
                                                        'command': [sys.executable, '-c', 'pass'], 'expect': 'x'}]))
        return subprocess.run([sys.executable, str(MUTATE), str(root / 'second.json'), '--out', str(root / 'second')],
                              env=dict(os.environ, MAPS_MUTATE_JOURNAL=str(journal)), capture_output=True, text=True,
                              timeout=30)

    def test_a_second_run_leaves_a_live_runs_mutation_alone(self):
        # 16 Dec 2026: a second run's recovery restored a live run's mutant and deleted its journal.
        with tempfile.TemporaryDirectory() as tmp:
            root, journal = Path(tmp), Path(tmp) / 'journal'
            process, target = self.start(root, journal)
            try:
                records = {p.name: p.read_bytes() for p in journal.glob('*.json')}
                self.assertEqual(len(records), 1)
                second = self.second_run(root, journal)
                self.assertEqual(second.returncode, 1)
                self.assertIn(f'another run (pid {process.pid}) is active', second.stderr)
                self.assertEqual(target.read_text(), 'x = "BAD"\n')
                self.assertEqual({p.name: p.read_bytes() for p in journal.glob('*.json')}, records)
                self.assertFalse((root / 'second').exists())
            finally:
                process.terminate()
                process.wait(timeout=30)

    def test_a_second_run_is_refused_before_the_first_mutates(self):
        # No journal exists during the baseline or between mutants, so the lock must cover the whole run.
        with tempfile.TemporaryDirectory() as tmp:
            root, journal = Path(tmp), Path(tmp) / 'journal'
            (root / 'guarded.py').write_text('x = "GOOD"\n')
            wait = "import time; open('started','w'); time.sleep(60)"
            (root / 'first.json').write_text(json.dumps([{'name': 'slow', 'file': str(root / 'guarded.py'), 'old': 'GOOD',
                                                          'new': 'BAD', 'cwd': str(root),
                                                          'command': [sys.executable, '-c', wait], 'expect': 'x'}]))
            process = subprocess.Popen([sys.executable, str(MUTATE), str(root / 'first.json'), '--out', str(root / 'out')],
                                       env=dict(os.environ, MAPS_MUTATE_JOURNAL=str(journal)))
            try:
                deadline = time.monotonic() + 30
                while not (root / 'started').exists():
                    self.assertLess(time.monotonic(), deadline, 'baseline never started')
                    time.sleep(0.05)
                self.assertEqual(list(journal.glob('*.json')), [])
                self.assertIn('is active', self.second_run(root, journal).stderr)
            finally:
                process.terminate()
                process.wait(timeout=30)

    def test_a_journal_removed_mid_run_is_tolerated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'guarded.py').write_text('x = "GOOD"\n')
            remove = f"import pathlib; [p.unlink() for p in pathlib.Path({str(mutate.JOURNAL)!r}).glob('*.json')]"
            result = mutate.run_one({'name': 'gone', 'file': 'guarded.py', 'old': 'GOOD', 'new': 'BAD', 'cwd': tmp,
                                     'command': [sys.executable, '-c', remove], 'expect': 'x'}, root, root)
            self.assertEqual(result['outcome'], 'survived')
            self.assertEqual((root / 'guarded.py').read_text(), 'x = "GOOD"\n')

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
            # The killed run's command is still sleeping here; it must not have inherited the lock.
            with unittest.mock.patch.object(mutate, 'JOURNAL', journal):
                mutate.main([str(other), '--out', str(root / 'next')])  # the noop survives; recovery is what matters
            self.assertEqual(target.read_text(), 'x = "GOOD"\n')
            self.assertEqual(list(journal.glob('*.json')), [])


if __name__ == '__main__':
    unittest.main()

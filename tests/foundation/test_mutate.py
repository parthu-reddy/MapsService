import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('mutate', Path(__file__).resolve().parents[2] / 'scripts/testing/mutate.py')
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


if __name__ == '__main__':
    unittest.main()

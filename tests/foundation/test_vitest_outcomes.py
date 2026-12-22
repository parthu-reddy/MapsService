"""vitest_outcomes.py decides that a move of tests lost nothing, so each way of losing one must fail it."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('vitest_outcomes', ROOT / 'scripts/testing/vitest_outcomes.py')
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class Outcomes(unittest.TestCase):
    def compare(self, before, after, *options):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'package.json').write_text('{}')
            for name, files in (('before', before), ('after', after)):
                (root / f'{name}.json').write_text(json.dumps({'testResults': [
                    {'name': str(root / file), 'assertionResults': [{'fullName': t, 'status': s} for t, s in tests.items()]}
                    for file, tests in files.items()]}))
            argv = ['x', str(root / 'before.json'), str(root / 'after.json'), *options]
            with mock.patch.object(sys, 'argv', argv), contextlib.redirect_stdout(io.StringIO()) as out:
                code = tool.main()
        return code, json.loads(out.getvalue())

    BEFORE = {'src/a.test.ts': {'one': 'passed', 'two': 'passed'}, 'src/b.test.ts': {'three': 'passed'}}

    def test_a_missing_skipped_or_new_failing_test_fails(self):
        same = self.BEFORE['src/a.test.ts']
        self.assertEqual(self.compare(self.BEFORE, self.BEFORE)[0], 0)
        code, said = self.compare(self.BEFORE, {'src/a.test.ts': same, 'src/c.test.ts': {}})
        self.assertEqual((code, said['missing_in_after']), (1, ['src/b.test.ts :: three']))
        code, said = self.compare(self.BEFORE, {'src/a.test.ts': same, 'src/b.test.ts': {'three': 'skipped'}})
        self.assertEqual((code, said['no_longer_passing']), (1, ['src/b.test.ts :: three (skipped)']))
        code, said = self.compare(self.BEFORE, {**self.BEFORE, 'src/c.test.ts': {'four': 'failed'}})
        self.assertEqual((code, said['new_in_after']), (1, ['src/c.test.ts :: four (failed)']))

    def test_a_moved_file_is_followed_only_when_named(self):
        after = {'src/a.test.ts': self.BEFORE['src/a.test.ts'], 'pkg/b.test.ts': {'three': 'passed'}}
        self.assertEqual(self.compare(self.BEFORE, after)[0], 1)
        self.assertEqual(self.compare(self.BEFORE, after, '--moved', 'src/b.test.ts=pkg/b.test.ts')[0], 0)

    def test_a_split_file_has_each_test_in_exactly_one_half(self):
        split = ('--split', 'src/a.test.ts=pkg/a.test.ts')
        rest = {'src/b.test.ts': {'three': 'passed'}}
        self.assertEqual(self.compare(self.BEFORE, {'src/a.test.ts': {'one': 'passed'}, 'pkg/a.test.ts': {'two': 'passed'}, **rest}, *split)[0], 0)
        code, said = self.compare(self.BEFORE, {'src/a.test.ts': {'one': 'passed'}, 'pkg/a.test.ts': {}, **rest}, *split)
        self.assertEqual((code, said['missing_in_after']), (1, ['src/a.test.ts :: two']))
        both = {'src/a.test.ts': {'one': 'passed', 'two': 'passed'}, 'pkg/a.test.ts': {'two': 'passed'}, **rest}
        code, said = self.compare(self.BEFORE, both, *split)
        self.assertEqual((code, said['missing_in_after']), (1, ['src/a.test.ts :: two (still in both files of a split)']))


if __name__ == '__main__':
    unittest.main()

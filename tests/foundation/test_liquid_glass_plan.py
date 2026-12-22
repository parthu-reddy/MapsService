"""The Liquid Glass plan checker reports each kind of broken plan. Fixtures only: the live plan is checked by the script."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('liquid_glass_plan', ROOT / 'scripts/testing/liquid_glass_plan.py')
plan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plan)

GOOD = {1: '- [ ] **P1.1 · Sonnet** (ready): Write a\n      long line.\n- [ ] **P1.2 · Opus** (after P1.1): Review.\n'}
TABLE = '**Sonnet does 1 of the 2 work packages. Opus does 1**\n| 1 | P1.1 | P1.2 |\n'


class Packages(unittest.TestCase):
    def errors(self, text):
        found, errors = plan.packages({1: text})
        return errors + plan.order_errors(found)

    def test_accepts_wrapped_lines_in_order(self):
        self.assertEqual(self.errors(GOOD[1]), [])

    def test_reports_each_broken_line(self):
        for old, new, expected in (
                ('**P1.1 · Sonnet** (ready): ', '', 'not a work package'),
                ('P1.2 ·', 'P2.2 ·', 'not a work package'),
                ('P1.2 ·', 'P1.1 ·', 'defined twice'),
                ('P1.2 ·', 'P1.3 ·', 'not 1..2'),
                ('· Sonnet', '· Gemini', 'unknown model'),
                ('· Opus', '· Sonnet', 'not an Opus review'),
                ('after P1.1', 'after P9.9', 'unknown package P9.9'),
                ('(ready)', '(after P1.2)', 'wait for each other'),
                ('- [ ] **P1.2', '- [x] **P1.2', 'ticked before P1.1')):
            with self.subTest(expected=expected, new=new):
                self.assertIn(old, GOOD[1])
                self.assertTrue(any(expected in e for e in self.errors(GOOD[1].replace(old, new))))

    def test_execution_table_and_counts_follow_the_checklists(self):
        found, _ = plan.packages(GOOD)
        self.assertEqual(plan.table_errors(found, TABLE), [])
        self.assertEqual(len(plan.table_errors(found, TABLE.replace('| P1.1 | P1.2 |', '| P1.2 | P1.1 |'))), 2)
        self.assertEqual(len(plan.table_errors(found, TABLE.replace('does 1 of', 'does 2 of'))), 1)


class Citations(unittest.TestCase):
    def cite(self, text, done=False):
        found = {'P1.1': (done, 1, 1, 'Sonnet', [])}
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'scripts').mkdir()
            (root / 'scripts/a.py').write_text('one\ntwo\n')
            return plan.citation_errors({'plan.md': text}, found, root, {'scripts/new.py': 'P1.1'}, {'scripts/old.py': 'P1.1'})

    def test_existing_file_and_line(self):
        self.assertEqual(self.cite('`scripts/a.py:1-2`'), [])
        self.assertIn('no line 3', self.cite('`scripts/a.py:3`')[0])
        self.assertIn('does not exist', self.cite('`scripts/b.py`')[0])
        self.assertIn('scripts/b.tsx does not exist', self.cite('`scripts/b.tsx:3`')[0])

    def test_created_and_deleted_files_follow_their_package(self):
        self.assertEqual(self.cite('`scripts/new.py`'), [])
        self.assertTrue(self.cite('`scripts/new.py`', done=True))
        self.assertTrue(self.cite('`scripts/old.py`'))
        self.assertEqual(self.cite('`scripts/old.py`', done=True), [])


if __name__ == '__main__':
    unittest.main()

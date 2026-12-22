"""The list of tests taken before the suites are split names every test, and notices one that is gone."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts/dev'))
import test_inventory


class TestInventory(unittest.TestCase):
    def tree(self, folder):
        root = Path(folder)
        for suite in test_inventory.PYTHON_SUITES:
            (root/'tests'/suite).mkdir(parents=True)
            (root/'tests'/suite/f'test_{suite}.py').write_text(
                'import unittest\nclass C(unittest.TestCase):\n    def test_a(self): raise SystemExit("never run")\n    def test_b(self): pass\n')
        (root/'tests/map').mkdir()
        (root/'scripts/testing').mkdir(parents=True)
        (root/'tests/map/a.test.mjs').write_text(
            "import test,{beforeEach} from 'node:test';\nbeforeEach(()=>{});\nfor(const n of [2,1])test(`looped ${n}`,()=>{throw Error('never run')});\n"
            "test('twice',()=>{});test('twice',()=>{});\n")
        (root/'tests/performance/b.test.mjs').write_text("import {test} from 'node:test';\ntest.skip('skipped one',()=>{});\n")
        (root/'scripts/testing/browser_scopes.mjs').write_text("import {test} from 'node:test';\ntest('scope',()=>{});\n")
        return root

    def test_it_lists_every_test_without_running_one(self):
        with tempfile.TemporaryDirectory() as folder:
            found = test_inventory.inventory(self.tree(folder))
        self.assertEqual(found['python'], {suite: [f'test_{suite}.C.test_a', f'test_{suite}.C.test_b']
                                           for suite in test_inventory.PYTHON_SUITES})
        self.assertEqual(found['node'], {'scripts/testing/browser_scopes.mjs': ['scope'],
                                         'tests/map/a.test.mjs': ['looped 1', 'looped 2', 'twice', 'twice'],
                                         'tests/performance/b.test.mjs': ['skipped one']})

    def test_a_missing_test_is_noticed_and_a_moved_or_added_one_is_not(self):
        with tempfile.TemporaryDirectory() as folder:
            recorded = test_inventory.inventory(self.tree(folder))
        current = copy.deepcopy(recorded)
        current['node']['tests/performance/moved.test.mjs'] = current['node'].pop('tests/performance/b.test.mjs')
        current['python']['deploy'].append('test_deploy.C.test_new')
        self.assertEqual(test_inventory.missing(recorded, current), [])
        current['node']['tests/map/a.test.mjs'].remove('twice')
        current['python']['foundation'].remove('test_foundation.C.test_b')
        current['go_stages'].remove('go-race')
        self.assertEqual(test_inventory.missing(recorded, current),
                         ['go go-race', 'node twice', 'python test_foundation.C.test_b'])

    def test_a_file_it_cannot_list_fully_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.tree(folder)
            for source in ("import {test} from 'node:test';\ntest('a',async t=>{await t.test('b',()=>{});});\n",
                           "import {describe} from 'node:test';\ndescribe('group',()=>{});\n",
                           "import './absent.mjs';\n", "export const nothing=1;\n"):
                (root/'tests/map/a.test.mjs').write_text(source)
                with self.assertRaises(SystemExit):
                    test_inventory.inventory(root)


if __name__ == '__main__':
    unittest.main()

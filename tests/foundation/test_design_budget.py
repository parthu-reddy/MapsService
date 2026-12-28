"""The design budget may only fall: what counts as worse, what counts as a gain, and that the counts are right."""
import ast
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
GO = shutil.which('go') or str(ROOT/'.tools/go/go1.27.5-darwin-arm64/go/bin/go')
NOTHING = {'go_complexity': {}, 'go_identical': [], 'python_copies': [], 'silent_5xx': {}}


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT/f'scripts/dev/{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


budget, audit = load('design_budget'), load('design_audit')


def compare(held, now):
    return budget.compare({**NOTHING, **held}, {**NOTHING, **now})


class Compare(unittest.TestCase):
    def test_a_new_or_grown_function_is_worse(self):
        worse, better = compare({'go_complexity': {'a F': 40, 'a G': 40}}, {'go_complexity': {'a F': 41, 'a G': 40, 'b H': 31}})
        self.assertEqual([line.split(':')[1] for line in worse], [' a F is 41, the budget is 40', ' b H is 31, and not in the budget'])
        self.assertEqual(better, [])

    def test_a_simpler_or_removed_function_is_a_gain_to_record(self):
        worse, better = compare({'go_complexity': {'a F': 40, 'a G': 40}, 'silent_5xx': {'x.go': 2}}, {'go_complexity': {'a F': 35}, 'silent_5xx': {'x.go': 1}})
        self.assertEqual(worse, [])
        self.assertEqual(better, ['go_complexity: a F fell from 40 to 35', 'go_complexity: a G fell from 40 to 0', 'silent_5xx: x.go fell from 2 to 1'])

    def test_a_new_or_grown_group_is_worse(self):
        for now in ([['a F', 'b F', 'c F']], [['a F', 'b F'], ['a X', 'b X']], [['a F', 'a F', 'b F']]):
            with self.subTest(now=now):
                self.assertEqual(len(compare({'go_identical': [['a F', 'b F']]}, {'go_identical': now})[0]), 1)
                self.assertEqual(len(compare({'python_copies': [['a F', 'b F']]}, {'python_copies': now})[0]), 1)

    def test_a_group_that_shrinks_or_falls_apart_is_a_gain(self):
        for now in ([], [['a F', 'b F']], [['a F', 'b F'], ['c F', 'd F']]):
            with self.subTest(now=now):
                worse, better = compare({'go_identical': [['a F', 'b F', 'c F', 'd F']]}, {'go_identical': now})
                self.assertEqual((worse, len(better)), ([], 1))

    def test_a_new_silent_handler_is_worse(self):
        self.assertEqual(len(compare({'silent_5xx': {'x.go': 1}}, {'silent_5xx': {'x.go': 2}})[0]), 1)


class Main(unittest.TestCase):
    def main(self, held, now, *argv):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'budget.json'
            path.write_text(json.dumps({**NOTHING, 'kept_large': {'F': 'a reason'}, **held}))
            with mock.patch.object(budget, 'BUDGET', path), mock.patch.object(budget, 'count', return_value={**NOTHING, **now}), contextlib.redirect_stdout(io.StringIO()):
                return budget.main(list(argv)), json.loads(path.read_text())

    def test_a_gain_fails_until_it_is_recorded(self):
        held, now = {'go_complexity': {'a F': 40}}, {'go_complexity': {'a F': 35}}
        self.assertEqual(self.main(held, held)[0], 0)
        code, left = self.main(held, now)
        self.assertEqual((code, left['go_complexity']), (1, {'a F': 40}))
        code, left = self.main(held, now, '--record')
        self.assertEqual((code, left['go_complexity'], left['kept_large']), (0, {'a F': 35}, {'F': 'a reason'}))

    def test_nothing_is_recorded_while_anything_is_worse(self):
        code, left = self.main({'go_complexity': {'a F': 40, 'a G': 40}}, {'go_complexity': {'a F': 35, 'a G': 41}}, '--record')
        self.assertEqual((code, left['go_complexity']), (1, {'a F': 40, 'a G': 40}))


class Audit(unittest.TestCase):
    def test_go_functions_are_counted_and_named_without_lines(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)/'unit'
            source.mkdir()
            tests = ''.join(f'\tif n == {i} && n > 0 {{\n\t\treturn {i}\n\t}}\n' for i in range(15))
            small = '\tn++\n\tn++\n\tn++\n\treturn n\n'
            (source/'a.go').write_text('package unit\n\ntype T struct{}\n\n'
                                       f'func (t *T) Large(n int) int {{\n{tests}\tfor n < 0 {{\n\t\tn++\n\t}}\n\treturn 0\n}}\n'
                                       f'func (t T) JustUnder(n int) int {{\n{tests}\treturn 0\n}}\n'.replace('n == 14 && n > 0', 'n == 14')
                                       + f'func One(n int) int {{\n{small}}}\nfunc Two(n int) int {{\n\t// a remark\n{small}}}\n')
            (source/'a_test.go').write_text(f'package unit\n\nfunc three(n int) int {{\n{small}}}\n')
            done = subprocess.run([GO, 'run', 'scripts/dev/design_audit.go', folder], cwd=ROOT, capture_output=True, text=True, timeout=110,
                                  env=dict(os.environ, GOTOOLCHAIN='local', GOFLAGS='-mod=readonly'))
        self.assertEqual(done.returncode, 0, done.stderr)
        found = json.loads(done.stdout)
        self.assertEqual(found['complex'], {f'{source} T.Large': 31})
        self.assertEqual(found['identical'], [[f'{source} One', f'{source} Two']])

    def test_the_size_of_a_python_function_is_the_same_in_every_python_version(self):
        # Python 3.14 found 58 copies where 3.15 found 54, because the limit was the length of ast.dump.
        for source, size in (('def f(a): return a', 4), ('def f(*, a=1):\n    x = [a]\n    return x.y', 10)):
            node = ast.parse(source).body[0]
            with self.subTest(source=source), mock.patch.object(audit.ast, 'dump', side_effect=AssertionError('the dump is not a size')):
                self.assertEqual(audit.parts(node), size)

    def test_python_copies_and_silent_go_handlers(self):
        body = 'def {}(a):\n    total = 0\n    for item in a:\n        total += item * 2 + len(str(item))\n    return total\n'
        with tempfile.TemporaryDirectory() as folder:
            files = {'a.py': body.format('one'), 'b.py': '\n\n' + body.format('two') + 'def small(): pass\n',
                     'quiet.go': 'func fail(w W, status int) {\n\tif x { send(w, status) }\n}\nfunc serve() {\n\tfail(w, 503)\n}\n',
                     'before.go': 'func fail(w W, status int) {\n\tsend(w, status)\n}\nfunc serve() {\n\thttpapi.ServerFault(c, s, t, 503, err)\n\tfail(w, 503)\n}\n',
                     'only4xx.go': 'func fail(w W, status int) {\n\tsend(w, status)\n}\nfunc serve() {\n\tfail(w, 404)\n}\n', 'loud.go': 'func fail(w W, status int) {\n\tlogger.Warn("x")\n}\n',
                     'refusal.go': 'func fail(w W) {\n\tsend(w, 404)\n}\n'}
            for name, text in files.items():
                (Path(folder)/name).write_text(text)
            paths = [str(Path(folder)/name) for name in files]
            with mock.patch.object(audit, 'files', return_value=paths):
                self.assertEqual(audit.duplicates(), [[f'{folder}/a.py one', f'{folder}/b.py two']])
                self.assertEqual(audit.silent(), [f'{folder}/quiet.go:1'])


if __name__ == '__main__':
    unittest.main()

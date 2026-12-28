"""Test coverage of a Go package may not fall more than a point below its recorded floor."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('coverage_floor', ROOT/'scripts/dev/coverage_floor.py')
floor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(floor)


def output(**shares):
    return ''.join(json.dumps({'Action': 'output', 'Package': f'mapsservice.local/maps/internal/{name}', 'Output': f'ok\t0.1s\tcoverage: {share}% of statements\n'}) + '\n'
                   for name, share in shares.items())


class CoverageFloor(unittest.TestCase):
    def run_with(self, floors, text, *argv):
        with tempfile.TemporaryDirectory() as folder:
            budget, given = Path(folder)/'budget.json', Path(folder)/'output'
            budget.write_text(json.dumps({'go_complexity': {'a F': 40}, 'go_coverage': floors}))
            given.write_text(text)
            said = io.StringIO()
            with mock.patch.object(floor, 'BUDGET', budget), contextlib.redirect_stdout(said):
                code = floor.main([str(given), *argv])
            left = json.loads(budget.read_text())
            self.assertEqual(left['go_complexity'], {'a F': 40})
            return code, said.getvalue(), left['go_coverage']

    def test_a_point_of_slack_and_no_more(self):
        self.assertEqual(self.run_with({'internal/a': 60}, output(a='59.0'))[0], 0)
        code, said, _ = self.run_with({'internal/a': 60}, output(a='58.9', b='0.0'))
        self.assertEqual((code, said), (1, 'internal/a: 58.9 % of statements tested, the floor is 60 %\n'))

    def test_a_package_that_was_not_measured_fails(self):
        self.assertEqual(self.run_with({'internal/a': 60, 'internal/b': 60}, output(a=60))[0], 1)

    def test_a_new_package_needs_a_floor(self):
        code, said, _ = self.run_with({}, output(a='71.9'))
        self.assertEqual(code, 1)
        self.assertIn('--record', said)

    def test_record_raises_and_adds_but_never_lowers(self):
        code, _, left = self.run_with({'internal/a': 60, 'internal/b': 60}, output(a='65.9', b='59.5', c='12.3'), '--record')
        self.assertEqual((code, left), (0, {'internal/a': 65, 'internal/b': 60, 'internal/c': 12}))
        self.assertEqual(self.run_with({'internal/a': 60}, output(a='10.0'), '--record')[0::2], (1, {'internal/a': 60}))

    def test_an_output_without_coverage_is_refused(self):
        with self.assertRaises(SystemExit):
            self.run_with({'internal/a': 60}, json.dumps({'Action': 'pass', 'Package': 'x'}) + '\n')


if __name__ == '__main__':
    unittest.main()

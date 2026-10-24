"""Independent tiny cases for actual-source diagnostics; no source admission proof."""
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / 'scripts/sources/inspect_postal_directory.py'
spec = importlib.util.spec_from_file_location('directory_inspector', SCRIPT)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class DirectoryInspectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'directory.csv'

    def write(self, rows, header=tool.FIELDS):
        with self.path.open('w', newline='') as out:
            writer = csv.writer(out)
            writer.writerow(header)
            writer.writerows(rows)

    def row(self, name='Office A', pin='560001', lat='12.98', lon='77.6'):
        return ['Circle', 'Region', 'Division', name, pin, 'SO', 'Delivery',
                'District', 'State', lat, lon]

    def test_multiple_offices_duplicates_and_pin_set_mismatch_stay_distinct(self):
        self.write([self.row(), self.row(name='Office B'), self.row(name='Office B'),
                    self.row(name='Office C', pin='560002')])
        index = Path(self.temp.name) / 'pins.json'
        index.write_text(json.dumps([{'pin': '560001'}, {'pin': '560003'}]))
        r = tool.inspect(self.path, boundary_index=index)
        self.assertEqual((r['counts']['data_records'], r['unique_valid_pins'], r['candidate_keys']), (4, 2, 3))
        self.assertEqual(r['exact_duplicate_extra_records'], 1)
        self.assertEqual(r['pins_with_multiple_records'], 1)
        self.assertEqual(r['boundary_pin_comparison']['directory_only_pins'], ['560002'])
        self.assertEqual(r['boundary_pin_comparison']['boundary_only_pins'], ['560003'])
        self.assertFalse(r['production_admitted'])

    def test_missing_nonfinite_invalid_and_zero_coordinates_are_not_repaired(self):
        self.write([self.row(lat='NA', lon='NA'), self.row(lat='', lon='77'),
                    self.row(lat='oops'), self.row(lat='nan'), self.row(lat='91'),
                    self.row(lat='0'), self.row(lat='-12'), self.row()])
        before = self.path.read_bytes()
        d = tool.inspect(self.path)['coordinate_diagnostics']
        self.assertEqual(d, {'missing_pair': 1, 'missing_one': 1, 'non_numeric': 1,
                            'non_finite': 1, 'outside_world_range': 1, 'finite_world_range_pair': 3,
                            'zero_axis_pair': 1, 'outside_coarse_diagnostic_box': 2})
        self.assertEqual(self.path.read_bytes(), before)

    def test_identifiers_remain_strings_and_bad_width_is_counted(self):
        self.write([self.row(pin='056001'), self.row(pin='560001 '), ['short']])
        r = tool.inspect(self.path)
        self.assertEqual(r['counts']['invalid_pin_records'], 1)
        self.assertEqual(r['counts']['malformed_width_records'], 1)
        self.assertEqual(r['unique_valid_pins'], 1)
        self.assertEqual(r['fields_with_outer_whitespace']['pincode'], 1)

    def test_duplicate_and_missing_headers_rejected(self):
        for header in (tool.FIELDS[:-1], tool.FIELDS[:-1] + ('pincode',)):
            with self.subTest(header=header):
                self.write([], header=header)
                with self.assertRaisesRegex(ValueError, 'fields'):
                    tool.inspect(self.path)

    def test_budgets_rejected_without_changing_input(self):
        self.write([self.row(), self.row()])
        for limits in ({'max_bytes': 1}, {'max_rows': 1}):
            with self.subTest(limits=limits), self.assertRaisesRegex(ValueError, 'budget'):
                tool.inspect(self.path, **limits)

    def test_broken_csv_quoting_rejected(self):
        self.path.write_text(','.join(tool.FIELDS) + '\n"unfinished')
        with self.assertRaises(csv.Error):
            tool.inspect(self.path)


if __name__ == '__main__':
    unittest.main()

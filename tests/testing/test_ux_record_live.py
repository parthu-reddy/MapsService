"""P11-T017 is recorded only from a passed run in five browsers whose own records name one source object."""
import copy
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('ux_record_live', ROOT/'execution/maps-priority/ux-out-of-date/record_live.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)

PLACE = {'id': 'osm:node:1', 'osm_type': 'node', 'osm_id': '1', 'name': 'Café', 'geometry': {'type': 'Point', 'coordinates': [77.6, 12.9]}}
LISTED = {'id': PLACE['id'], 'label': 'Café', 'category': 'amenity:cafe', 'group': 'food', 'point': [77.6, 12.9]}
LINK = {'id': PLACE['id'], 'listed': LISTED, 'detail': PLACE,
        'tile': {'properties': {'feature_ref': PLACE['id'], 'osm_type': 'node', 'osm_id': '1', 'name': 'Café'}, 'at': [10, 20], 'expected': [10.4, 19.3]}}


def given():
    return ({'passed': True, 'exit_code': 0, 'inputs_sha256': {record.SPEC: 'a'}}, {b: ('passed', copy.deepcopy(LINK)) for b in record.BROWSERS})


class RecordLive(unittest.TestCase):
    def test_one_source_object_in_five_browsers_holds(self):
        self.assertEqual(record.judge(*given(), 'a'), [])

    def test_every_gap_refuses(self):
        def tile(found, **change):
            found['webkit-desktop'][1]['tile'].update(change)
        for name, change in {
                'run failed': lambda r, f: r.update(passed=False), 'browser missing': lambda r, f: f.pop('firefox-desktop'),
                'browser failed': lambda r, f: f.update({'webkit-desktop': ('failed', LINK)}), 'no record': lambda r, f: f.update({'webkit-desktop': ('passed', None)}),
                'other object on the tile': lambda r, f: tile(f, properties={**LINK['tile']['properties'], 'feature_ref': 'osm:node:2'}),
                'other place in the list': lambda r, f: f['webkit-desktop'][1]['listed'].update(point=[77.6001, 12.9]),
                'other name in the list': lambda r, f: f['webkit-desktop'][1]['listed'].update(label='Bar'),
                'other place on the tile': lambda r, f: tile(f, at=[12, 20])}.items():
            with self.subTest(name):
                report, found = given()
                change(report, found)
                self.assertTrue(record.judge(report, found, 'a'))
        self.assertTrue(record.judge(*given(), 'b'))


if __name__ == '__main__':
    unittest.main()

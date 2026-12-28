"""The gate on a national basemap build (scripts/national/basemap_audit.py): every limit of config/basemap-audit.json."""
import copy
import gzip
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/national'))
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import basemap_audit  # noqa: E402
import national_basemap  # noqa: E402

LIMITS = basemap_audit.load()
GOOD = dict(largest_kb={'0': 150, '3': 150, '4': 700, '12': 700, '13': 300, '14': 550}, states_missing=[],
            seams=dict(crossing=5000, absent=0), sea_tiles_water=5, inland_sea=[], sea_slivers=[], rejected=LIMITS['rejected_shapes'], open_outlines=dict(LIMITS['open_outlines']),
            open_states={ref: known['gap'] for ref, known in LIMITS['open_states'].items()}, log_problems=[],
            build_errors=dict(LIMITS['build_errors']))


def number(value):
    out = bytearray()
    while value > 127:
        out.append(value & 127 | 128)
        value >>= 7
    return bytes(out + bytes([value]))


def field(n, value):
    if isinstance(value, int):
        return number(n << 3) + number(value)
    return number(n << 3 | 2) + number(len(value)) + value


def layer(name, *shapes):
    """One MVT layer of (attributes, points) polygons."""
    keys, values, body = [], [], b''
    for tags, line in shapes:
        pairs = []
        for key, value in tags.items():
            keys.append(key)
            values.append(value)
            pairs += [len(keys) - 1, len(values) - 1]
        commands, x, y = [], 0, 0
        for i, (px, py) in enumerate(line):
            if i < 2:
                commands.append(9 if i == 0 else (len(line) - 1) << 3 | 2)
            commands += [(px - x) << 1 ^ (px - x) >> 63, (py - y) << 1 ^ (py - y) >> 63]
            x, y = px, py
        body += field(2, field(2, b''.join(map(number, pairs))) + field(3, 3) + field(4, b''.join(map(number, commands))))
    body += b''.join(field(3, key.encode()) for key in keys) + b''.join(field(4, field(1, v.encode())) for v in values)
    return field(3, field(1, name.encode()) + body)


def archive(folder, tiles):
    """{(z, x, y): encoded tile} as an MBTiles file."""
    path = Path(folder)/'basemap.mbtiles'
    connection = sqlite3.connect(path)
    connection.execute('create table tiles (zoom_level integer, tile_column integer, tile_row integer, tile_data blob)')
    for (z, x, y), data in tiles.items():
        connection.execute('insert into tiles values (?, ?, ?, ?)', (z, x, (1 << z) - 1 - y, gzip.compress(data)))
    connection.commit()
    connection.close()
    return path


SQUARE = [(100, 100), (900, 100), (900, 900)]
OCEAN, LAKE = (80.0, 10.0), (77.0, 20.0)
SMALL = dict(LIMITS, states=['Goa', 'Bihar'], sea_points=[OCEAN, LAKE], inland_points={'Inland': OCEAN, 'Dry': LAKE, 'Not in the archive': (90.0, 25.0)})


def small_archive(folder):
    return archive(folder, {
        (5, 0, 0): layer('boundaries', ({'admin_level': '4', 'name': 'Goa'}, SQUARE)),
        basemap_audit.address(*OCEAN, 12): layer('water', ({'class': 'sea'}, SQUARE)),
        basemap_audit.address(*LAKE, 12): layer('water', ({'class': 'water', 'feature_ref': 'osm:way:1'}, SQUARE)),
        basemap_audit.address(*OCEAN, 8): layer('water', ({'class': 'sea'}, SQUARE)),
        basemap_audit.address(*LAKE, 8): layer('water', ({'class': 'water', 'feature_ref': 'osm:way:1'}, SQUARE))})


class Slivers(unittest.TestCase):
    # As in the build of 28 December 2026: the shore runs along the top, and at one corner the two pieces of sea part.
    SEA = [(0, 0), (4096, 0), (4096, 512), (4101, 0), (4224, 0), (4224, 3584), (0, 3584)]

    def found(self, tags, line, z=4):
        with tempfile.TemporaryDirectory() as folder:
            basemap_audit.connect(archive(folder, {(z, 1, 2): layer('water', (tags, line))}))
            return basemap_audit.sea_slivers()

    def test_a_gap_between_two_pieces_of_the_sea_is_found(self):
        self.assertEqual(self.found({'class': 'sea'}, self.SEA), ['4/1/2 at 4096,512'])

    def test_shores_lakes_and_near_zooms_are_left_alone(self):
        self.assertEqual(self.found({'class': 'sea'}, [p for p in self.SEA if p != (4096, 512)]), [])
        self.assertEqual(self.found({'class': 'sea'}, [(0, 0), (4096, 0), (4096, 60), (4097, 0), (4224, 0), (4224, 3584), (0, 3584)]), [])
        self.assertEqual(self.found({'class': 'water', 'feature_ref': 'osm:way:1'}, self.SEA), [])
        self.assertEqual(self.found({'class': 'sea'}, self.SEA, z=6), [])


class Limits(unittest.TestCase):
    def test_a_build_at_every_limit_passes(self):
        self.assertEqual(basemap_audit.broken(GOOD, LIMITS), [])

    def test_each_limit_is_broken_by_itself(self):
        cases = [(dict(largest_kb={zoom: GOOD['largest_kb'][zoom] + 1}), f'zoom {zoom} is') for zoom in GOOD['largest_kb']]
        cases += [(dict(largest_kb={'15': 1}), 'no size limit'), (dict(states_missing=['Goa']), 'boundary: Goa'),
                  (dict(seams=dict(crossing=5000, absent=1)), 'edge of a tile'),
                  (dict(seams=dict(crossing=4999, absent=0)), 'Only 4999'), (dict(sea_tiles_water=4), '4 of 5'),
                  (dict(inland_sea=['Delhi']), 'missing, at Delhi'), (dict(sea_slivers=['4/11/7 at 4096,512']), 'slivers of land show in the sea, the first in 4/11/7'), (dict(build_errors=dict(bad_ring=1)), '1 of bad_ring; the reviewed number is 0'),
                  (dict(build_errors=None), 'data-errors.ndjson'), (dict(rejected=LIMITS['rejected_shapes'] + 1), 'shapes; the reviewed'),
                  (dict(rejected=None), 'geometry-rejections.ndjson'), (dict(open_outlines=None), 'open-outlines.ndjson'),
                  (dict(open_outlines={'land': LIMITS['open_outlines'].get('land', 0) + 1}), 'outlines of land'),
                  (dict(log_problems=['ERR lost']), 'ERR lost'), (dict(log_problems=None), 'native.log')]
        for change, words in cases:
            with self.subTest(change):
                wrong = basemap_audit.broken(dict(GOOD, **change), LIMITS)
                self.assertEqual(len(wrong), 1, wrong)
                self.assertIn(words, wrong[0])

    def test_a_state_with_a_gap_needs_a_reason_that_is_still_true(self):
        found = dict(GOOD, open_states={'osm:relation:1': [1, 2]})
        for reason, words in ((None, 'no reason'), (' ', 'no reason'), ('One line is not in the extract.', None)):
            wrong = basemap_audit.broken(found, dict(LIMITS, open_states={} if reason is None else {'osm:relation:1': dict(gap=[1, 2], reason=reason)}))
            self.assertEqual(len(wrong), 1 if words else 0, wrong)
            self.assertIn(words or '', ' '.join(wrong))
        self.assertIn('no gap any more', ' '.join(basemap_audit.broken(dict(GOOD, open_states={}), dict(LIMITS, open_states={'osm:relation:1': dict(gap=[1, 2], reason='x')}))))
        for gap in ([50, 2], [1, 4]):  # a known gap that grew is a new one
            wrong = basemap_audit.broken(dict(GOOD, open_states={'osm:relation:1': gap}), dict(LIMITS, open_states={'osm:relation:1': dict(gap=[1, 2], reason='x')}))
            self.assertEqual(len(wrong), 1, wrong)
            self.assertIn('the reviewed gap is [1, 2]', wrong[0])

    def test_the_builder_and_the_gate_hold_the_same_reviewed_number(self):
        policy = json.loads((ROOT/'config/operator/national-basemap.local.split.policy.json').read_text())
        self.assertEqual(policy['max_rejected_geometries'], LIMITS['rejected_shapes'])


class Archive(unittest.TestCase):
    def test_states_sea_and_the_files_beside_the_archive_are_read(self):
        with tempfile.TemporaryDirectory() as folder:
            path = small_archive(folder)
            found = basemap_audit.audit(path, SMALL)
            self.assertEqual((found['states_missing'], found['sea_tiles_water'], found['inland_sea']), (['Bihar'], 1, ['Inland', 'Not in the archive']))
            self.assertEqual([found[name] for name in ('rejected', 'open_outlines', 'open_states', 'build_errors', 'log_problems')], [None] * 5)
            (Path(folder)/'geometry-rejections.ndjson').write_text('{"feature_ref":"osm:way:9"}\n')
            (Path(folder)/'open-outlines.ndjson').write_text(''.join(json.dumps(row) + '\n' for row in (
                dict(feature_ref='osm:relation:1', layers=['boundaries'], admin_level='4', missing=3, open_ends=2),
                dict(feature_ref='osm:relation:2', layers=['boundaries', 'land'], admin_level='6'), dict(feature_ref='osm:relation:3', layers=['water']))))
            (Path(folder)/'native.log').write_text(
                'main ERROR Could not determine local host name\n0:00:01 INF [osm_pass1] Error count: 0\n'
                '0:00:03 WAR [archive:encode] {x=1 y=2 z=3} 1271kb uncompressed\n'
                '0:00:04 ERR [osm_pass2] Error processing OSM Way 7\n0:00:05 WAR [sea] Stopping at byte 9 of 10\n')
            counts = Path(folder)/'data-errors.ndjson'
            counts.write_text('{"process":"prepare","counts":{"bad_ring":3}}\n')
            self.assertIsNone(basemap_audit.audit(path, SMALL)['build_errors'])  # the second process never reported
            counts.write_text(counts.read_text() + '{"process":"encode","counts":{"bad_ring":1,"lost":2}}\n')
            found = basemap_audit.audit(path, SMALL)
            self.assertEqual((found['rejected'], found['open_outlines'], found['open_states']), (1, dict(boundaries=2, land=1, water=1), {'osm:relation:1': [3, 2]}))
            self.assertEqual([line[8:11] for line in found['log_problems']], ['ERR', 'WAR'])
            self.assertEqual(found['build_errors'], dict(bad_ring=4, lost=2))

    def test_a_seam_is_judged_by_identity_and_the_sea_has_none(self):
        over = [(3000, 1000), (4200, 1000), (4200, 3000)]
        here = layer('land', ({'feature_ref': 'osm:way:2'}, over)) + layer('water', ({'class': 'sea'}, over))
        with tempfile.TemporaryDirectory() as folder:
            basemap_audit.connect(archive(folder, {(8, 10, 10): here}))
            self.assertEqual(basemap_audit.seams((8, 10, 10)), (1, 1))

    def test_the_command_prints_what_is_broken_and_fails(self):
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([sys.executable, str(ROOT/'scripts/national/basemap_audit.py'), str(small_archive(folder))],
                                  capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 1, done.stderr)
            self.assertIn('data-errors.ndjson', ' '.join(json.loads(done.stdout)['broken']))

    def test_prepare_refuses_a_broken_build_before_writing_anything(self):
        with tempfile.TemporaryDirectory() as build, tempfile.TemporaryDirectory() as out:
            path = small_archive(build)
            source = next(iter(national_basemap.stack_build.H6_ADMITTED_SOURCES))
            (Path(build)/'build.json').write_text(json.dumps(dict(
                source_sha256=source, water_sha256=min(national_basemap.stack_build.WATER_ADMITTED_SOURCES), archive_bytes=path.stat().st_size, archive_sha256=national_basemap.sha256_file(path))))
            (Path(build)/'verified.json').write_text(json.dumps(dict(archive_sha256=national_basemap.sha256_file(path))))
            with mock.patch.object(national_basemap, 'RECEIPTS', Path(out)/'receipts'), \
                    self.assertRaisesRegex(national_basemap.Refused, 'States with no boundary.*open-sea'):
                national_basemap.prepare(build, Path(out)/'national')
            self.assertEqual(list(Path(out).iterdir()), [])


if __name__ == '__main__':
    unittest.main()

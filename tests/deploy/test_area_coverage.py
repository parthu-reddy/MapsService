"""scripts/deploy/area_coverage.py: quadtree cell boxes, snapping, the source conversion, cell parsing, the manifest's
proofs, the one-transaction load and the check verdicts. The build SQL itself runs on the pinned PostGIS image through
`area_coverage.py selftest` (VM only: the image is pulled from the registry there); these tests need no database."""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import area_coverage as ac  # noqa: E402

GO_UUID = re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$')  # internal/areas coverageUUID


def box(level, ix, iy):
    """Evaluate cell_box_sql exactly, with Fractions: (xmin, ymin, xmax, ymax)."""
    sql = ac.cell_box_sql(level, ix, iy)
    inner = sql[sql.index('(') + 1:sql.rindex(',4326)')]
    args = inner.split(',')
    assert len(args) == 4, sql
    return tuple(eval(re.sub(r'(\d+(?:\.\d+)?)', r'Fraction("\1")', a.replace('^', '**')), {'Fraction': Fraction}) for a in args)


def overlay_last_arguments(sql):
    """[(function, last top-level argument)] for every ST_Intersection/ST_Union/ST_SymDifference call in sql."""
    found = []
    for match in re.finditer(r'ST_(Intersection|Union|SymDifference)\(', sql):
        depth, start, last = 1, match.end(), match.end()
        i = start
        while depth:
            ch = sql[i]
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
            elif ch == ',' and depth == 1:
                last = i + 1
            i += 1
        found.append((match.group(1), sql[last:i - 1].strip()))
    return found


class Cells(unittest.TestCase):
    def test_children_tile_their_parent_exactly_on_exact_binary_edges(self):
        for level, ix, iy in ((0, 0, 0), (5, 13, 9), (6, 14, 20), (12, 900, 1300)):
            parent = box(level, ix, iy)
            children = [box(level + 1, ix * 2 + dx, iy * 2 + dy) for dy in (0, 1) for dx in (0, 1)]
            self.assertEqual(min(c[0] for c in children), parent[0])
            self.assertEqual(max(c[2] for c in children), parent[2])
            self.assertEqual(min(c[1] for c in children), parent[1])
            self.assertEqual(max(c[3] for c in children), parent[3])
            self.assertEqual(sum((c[2] - c[0]) * (c[3] - c[1]) for c in children), (parent[2] - parent[0]) * (parent[3] - parent[1]))
            # Neighbours share an edge value; every edge is a dyadic rational, so float8 holds it exactly and both
            # neighbours' cuts are along the very same line.
            self.assertEqual(children[0][2], children[1][0])
            self.assertEqual(children[0][3], children[2][1])
            for value in parent + sum(children, ()):
                self.assertEqual(Fraction(float(value)), value)

    def test_minimum_level_is_one_degree_and_the_root_holds_india(self):
        x0, y0, x1, y1 = box(ac.MIN_LEVEL, 0, 0)
        self.assertEqual((x1 - x0, y1 - y0), (1, 1))
        self.assertEqual(box(0, 0, 0), (64, 0, 128, 64))
        # The source's extent (68-98 E, 6-38 N) sits inside the root; build also proves it per feature (source_in_root).

    def test_build_sql_snaps_every_overlay_and_simplifies_nothing(self):
        sql = ac.build_sql()
        calls = overlay_last_arguments(sql)
        self.assertGreaterEqual(len(calls), 7)
        self.assertEqual({last for _, last in calls}, {ac.GRID}, 'an overlay without the 1e-9 grid would move seam vertices')
        for banned in ('Simplify', 'SnapToGrid', 'MakeValid', 'Buffer', 'ReducePrecision', 'ChaikinSmoothing'):
            self.assertNotIn(banned, sql)
        self.assertIn(f'<={ac.MAX_POINTS}', sql)
        self.assertIn(f'l>={ac.MIN_LEVEL}', sql)
        self.assertIn('cells_unsplit_at_max_level', sql)
        self.assertEqual(ac.MAX_POINTS, 10000)  # the spatial.postal_coverage CHECK, read from the migration below
        migration = (ROOT/'internal/platform/database/sql/migrations/0009_postal_read_models.sql').read_text()
        coverage = migration[migration.index('CREATE TABLE spatial.postal_coverage'):]
        self.assertIn('public.ST_NPoints(canonical)<=10000', coverage[:coverage.index(');')])
        self.assertEqual(ac.MAX_CELLS, 4096)  # areas.CoverageCells
        self.assertIn('const CoverageCells = 4096', (ROOT/'internal/areas/validation.go').read_text())

    def test_build_limits_are_bounded(self):
        for bad in ((3, 6), (10001, 6), (100, -1), (100, ac.MAX_LEVEL + 1), ('8', 6)):
            with self.assertRaises(ValueError):
                ac.build_sql(*bad)
        self.assertIn('<=8', ac.build_sql(8, 5))

    def test_conversion_writes_code_and_geometry_and_refuses_odd_text(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'source.geojson'
            path.write_bytes(ac.fixture_geojson())
            out = subprocess.run([sys.executable, '-I', '-c', ac.CONVERT, str(path)], capture_output=True, text=True, check=True).stdout
            lines = out.splitlines()
            self.assertEqual([line.split('\t')[0] for line in lines], ['560001', '560002', '560003', '560004'])
            self.assertEqual(json.loads(lines[3].split('\t')[1])['type'], 'MultiPolygon')
            for bad in (dict(Pincode='56000A'), dict(Pincode='560001', note='x')):
                feature = dict(type='Feature', properties=bad, geometry=dict(type='Polygon', coordinates=[[[0, 0], [1, 0], [1, 1], [0, 0]]]))
                if 'note' in bad:
                    feature['geometry']['crs\t'] = 1  # a tab survives json.dumps only as \\t: refused either way
                path.write_text(json.dumps(dict(type='FeatureCollection', features=[feature])))
                self.assertNotEqual(subprocess.run([sys.executable, '-I', '-c', ac.CONVERT, str(path)], capture_output=True).returncode, 0)


def cell_line(cell_id, points=5, bbox=(77.0, 12.0, 78.0, 13.0), payload=b'\x01\x06\x00\x00\x20'):
    return '\t'.join([cell_id, str(points), *map(str, bbox), hashlib.sha256(payload).hexdigest(), payload.hex()])


class Manifest(unittest.TestCase):
    REPORT = dict(source_in_root='true', union_valid='true', cells_valid='true', cells_polygonal='true', union_equal='true',
                  cells_overlap_area='0', cells='2', source_features='19312', source_points='3340177', source_invalid='0',
                  union_points='10', union_polygons='1', seconds='5', postgis='3.6.4', geos='3.14.1')

    def rows(self):
        return ac.parse_cells(cell_line('z6/13/12') + '\n' + cell_line('z6/14/12', payload=b'\x01\x06\x00\x00\x21') + '\n')

    def test_cells_are_parsed_with_hashes_bounds_and_order(self):
        rows = self.rows()
        self.assertEqual([r['id'] for r in rows], ['z6/13/12', 'z6/14/12'])
        cases = {'hash': cell_line('z6/13/12').replace(hashlib.sha256(b'\x01\x06\x00\x00\x20').hexdigest(), '0' * 64),
                 'points': cell_line('z6/13/12', points=10001),
                 'bounds': cell_line('z6/13/12', bbox=(63.9, 12.0, 78.0, 13.0))}
        for name, line in cases.items():
            with self.subTest(name), self.assertRaises(ValueError):
                ac.parse_cells(line + '\n')
        with self.assertRaises(ValueError):
            ac.parse_cells(cell_line('z6/14/12') + '\n' + cell_line('z6/13/12') + '\n')  # not ordered
        with self.assertRaises(ValueError):
            ac.parse_cells(''.join(cell_line(f'z7/{i:05d}/0') + '\n' for i in range(ac.MAX_CELLS + 1)))

    def test_release_id_is_stable_and_valid_for_the_validator(self):
        digest = hashlib.sha256(b'cells').hexdigest()
        self.assertEqual(ac.release_id(digest), ac.release_id(digest))
        self.assertNotEqual(ac.release_id(digest), ac.release_id(hashlib.sha256(b'other').hexdigest()))
        for d in (digest, 'f' * 64, '0' * 64):
            self.assertRegex(ac.release_id(d), GO_UUID)
            self.assertEqual(ac.release_id(d)[14], '5')

    def test_manifest_refuses_any_failed_proof(self):
        rows = self.rows()
        document = ac.manifest(rows, self.REPORT, 'a' * 64, 'run', 'image', 'b' * 64)
        self.assertEqual(document['cells_list_sha256'], ac.cells_list_sha256(rows))
        self.assertEqual((document['source_kind'], document['cells']), ('admitted', 2))
        for key, bad in (('union_equal', 'false'), ('cells_overlap_area', '1e-20'), ('cells', '3'), ('cells_valid', 'false'),
                         ('source_in_root', 'false'), ('union_valid', 'f')):
            with self.subTest(key), self.assertRaises(ValueError):
                ac.manifest(rows, {**self.REPORT, key: bad}, 'a' * 64, 'run', 'image', 'b' * 64)


class LoadAndCheck(unittest.TestCase):
    DOCUMENT = dict(release_id='4e6a1f1c-0d2b-5a3e-9f00-0123456789ab', source_kind='admitted', source_id=ac.SOURCE_ID,
                    source_sha256='b' * 64, cells=2, cells_list_sha256='c' * 64, cells_sha256='d' * 64,
                    server_cells='/opt/maps/data/area-coverage/run/cells.tsv')
    POINTS = [(f'{560000 + i}', 77.5 + i / 100, 12.9) for i in range(36)]

    def test_load_is_one_transaction_as_the_owner_role(self):
        script = ac.LOAD_SCRIPT
        sql = script[script.index("cat <<'SQL'"):]
        self.assertEqual(sql.count('BEGIN;'), 1)
        self.assertEqual(sql.count('COMMIT;'), 1)
        self.assertIn('\\set ON_ERROR_STOP 1', sql)
        role = sql.index('SET LOCAL ROLE maps_migrator;')
        for insert in ('INSERT INTO spatial.postal_releases', 'INSERT INTO spatial.postal_sources', 'INSERT INTO spatial.postal_coverage'):
            self.assertLess(sql.index('BEGIN;'), sql.index(insert))
            self.assertLess(role, sql.index(insert))
            self.assertLess(sql.index(insert), sql.index('COMMIT;'))
        self.assertIn("'admitted'", sql)
        self.assertIn("'coverage'", sql)
        self.assertIn("'product_supported'", sql)
        self.assertIn('load=cells_mismatch', script)  # the VM copy is hashed before anything is loaded

    def values(self, **override):
        return {'release': '1', 'kind': 'admitted', 'coverage_release': self.DOCUMENT['release_id'], 'source': '1', 'sources': '1',
                'cells': '2', 'purposes': '1', 'cells_list_sha256': 'c' * 64, 'max_cell_points': '9999', 'uncovered': '',
                'sample_total': '36', 'startup_cells': '2', 'startup_hash_bytes': '64', 'startup_bounds': 'true',
                'startup_ms': '41.2', **override}

    def test_check_passes_only_on_the_manifest_values(self):
        self.assertTrue(all(ac.check_results(self.values(), self.DOCUMENT, self.POINTS).values()))
        cases = {'release': dict(kind='synthetic'), 'cells': dict(cells='3'), 'cell_hashes': dict(cells_list_sha256='e' * 64),
                 'pin_sample': dict(uncovered='560016'), 'cell_points': dict(max_cell_points='10001'), 'source': dict(source='0'),
                 'startup_within_budget': dict(startup_ms='750.0')}
        for name, override in cases.items():
            with self.subTest(name):
                results = ac.check_results(self.values(**override), self.DOCUMENT, self.POINTS)
                self.assertFalse(results[name])
                self.assertEqual([k for k, v in results.items() if not v], [name])
        self.assertFalse(ac.check_results(self.values(), self.DOCUMENT, self.POINTS[:35])['pin_sample'])
        self.assertFalse(ac.check_results(self.values(startup_cells='1'), self.DOCUMENT, self.POINTS)['startup_within_budget'])
        self.assertFalse(ac.check_results({**self.values(), 'startup_ms': 'inf'}, self.DOCUMENT, self.POINTS)['startup_within_budget'])

    def test_startup_timing_uses_the_validators_query_and_limits(self):
        validator = (ROOT/'internal/areas/validation.go').read_text()
        query = ac.STARTUP_SQL[ac.STARTUP_SQL.index('(SELECT region_id') + 1:ac.STARTUP_SQL.index(') q(id,h,x0,y0,x1,y1);')]
        self.assertIn(query.replace("'__RELEASE__'", '$1').replace('4097', '$2'), validator)
        # Every column is consumed: PostgreSQL drops unused subquery outputs, which made a count(*) skip the hashing.
        self.assertIn('sum(length(h))', ac.STARTUP_SQL)
        self.assertFalse(ac.check_results(self.values(startup_hash_bytes='0'), self.DOCUMENT, self.POINTS)['startup_within_budget'])
        self.assertIn("SET LOCAL statement_timeout='750ms'", ac.STARTUP_SQL)
        self.assertIn("SET LOCAL statement_timeout='750ms'", validator)
        self.assertIn('SET LOCAL ROLE maps_spatial', ac.STARTUP_SQL)

    def test_check_sql_lists_every_sample_point(self):
        sql = ac.check_sql(self.DOCUMENT, self.POINTS)
        self.assertEqual(sql.count("('5600"), 2 * len(self.POINTS))
        self.assertNotIn('__', sql)
        with self.assertRaises(ValueError):
            ac.check_sql(self.DOCUMENT, [("5'; DROP", 1.0, 2.0)])

    def test_report_values_reads_key_value_tokens(self):
        self.assertEqual(ac.report_values('cells=3 cell_points=12\nuncovered= sampled=36\n'),
                         dict(cells='3', cell_points='12', uncovered='', sampled='36'))


class TrackedManifest(unittest.TestCase):
    def test_the_tracked_manifest_is_a_proven_admitted_build(self):
        document = json.loads(ac.MANIFEST.read_text())
        self.assertRegex(document['release_id'], GO_UUID)
        self.assertEqual(document['release_id'], ac.release_id(document['cells_sha256']))
        self.assertEqual(document['source_kind'], 'admitted')
        national = json.loads(ac.NATIONAL.read_text())['postal']
        self.assertEqual(document['source_sha256'], national['source_sha256'])
        self.assertTrue(all(document['proofs'].values()))
        self.assertLessEqual(document['cells'], ac.MAX_CELLS)
        self.assertLessEqual(document['max_cell_points'], ac.MAX_POINTS)
        self.assertEqual(document['source']['features'], 19312)


if __name__ == '__main__':
    unittest.main()

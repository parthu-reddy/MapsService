"""Phase 9, national OSM basemap: snapshot preparation and rebuild preflight (scripts/deploy/national_basemap.py, national_rebuild.py)."""
import gzip
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import national_basemap  # noqa: E402
import national_rebuild  # noqa: E402
import stack_build  # noqa: E402

H6 = 'ac4a79b54db8f4b1e8fe61ba04b5f176d4067f6ef648fea4bed17121f09b6c06'
LAYERS = [{'id': name, 'fields': {'feature_ref': 'String'}, 'minzoom': 0, 'maxzoom': 14}
          for name in ('boundaries', 'buildings', 'labels', 'land', 'pois', 'roads', 'water')]


def build_dir(folder, source=H6, tile_at=(0, 0, 0)):
    """A tiny build directory shaped like .tools/national/india-basemap/<run>/ with one gzip tile."""
    folder = Path(folder)
    archive = folder/'basemap.mbtiles'
    connection = sqlite3.connect(archive)
    connection.execute('create table metadata (name text, value text)')
    connection.execute('create table tiles (zoom_level integer, tile_column integer, tile_row integer, tile_data blob)')
    for name, value in (('bounds', '67,5,99,38'), ('minzoom', '0'), ('maxzoom', '14'), ('json', json.dumps({'vector_layers': LAYERS}))):
        connection.execute('insert into metadata values (?, ?)', (name, value))
    z, x, y = tile_at
    connection.execute('insert into tiles values (?, ?, ?, ?)', (z, x, (1 << z) - 1 - y, gzip.compress(b'tile bytes')))
    connection.commit()
    connection.close()
    digest = national_basemap.sha256_file(archive)
    (folder/'build.json').write_text(json.dumps(dict(source_sha256=source, archive_sha256=digest, archive_bytes=archive.stat().st_size)))
    return digest


needs_glyphs = unittest.skipUnless(national_basemap.mapassets_build.glyphs.available(),
                                   'the locked glyph ranges (.tools/mapassets/glyphs, not in git) are only on the operator '
                                   'machine; scripts/mapassets/glyphs.py generate recreates them')


# The synthetic bundle with every glyph range the pinned fonts cover (glyph-lock.json, ten fonts since 23 Dec 2026) and the place icons of
# scripts/mapassets/icons.py (23 Dec 2026). The P15-T005 fixture
# (fd65d9d8..., three ranges) predates that and is no longer what the builder makes.
SYNTHETIC_BUNDLE_MANIFEST_SHA256 = '4456a69aca3d4872f7c57fa2d7dfeb3016a0b942c9e90ebc874e4e386c5da2be'


class Prepare(unittest.TestCase):
    def test_tile_addresses(self):
        self.assertEqual(national_basemap.tile_of(0, 0, 0), (0, 0, 0))
        self.assertEqual(national_basemap.tile_of(77.5946, 12.9716, 12), (12, 2930, 1899))
        self.assertEqual(national_basemap.tile_of(180, -85.05, 3), (3, 7, 7))

    @needs_glyphs
    def test_prepare_writes_an_admitted_snapshot_and_bundle(self):
        with tempfile.TemporaryDirectory() as build, tempfile.TemporaryDirectory() as out:
            digest = build_dir(build, tile_at=(0, 0, 0))
            out = Path(out)/'national'
            with mock.patch.object(national_basemap, 'RECEIPTS', out.parent/'receipts'):
                record = national_basemap.prepare(build, out)
            manifest = json.loads((out/'public-maps/snapshot/manifest.json').read_text())
            self.assertIs(stack_build.is_real(manifest), True)
            self.assertEqual((manifest['archive_sha256'], manifest['mbtiles_sha256'], manifest['source_sha256']), (digest, digest, H6))
            self.assertEqual(manifest['tiles'], [dict(z=0, x=0, y=0, sha256=stack_build.sha256(b'tile bytes'))])
            self.assertEqual(manifest['tilejson']['bounds'], [67.0, 5.0, 99.0, 38.0])
            bundle = json.loads((out/'map-assets/bundle/manifest.json').read_text())
            self.assertIs(stack_build.is_real(bundle), True)
            self.assertIn('OpenStreetMap', (out/'map-assets/bundle/ATTRIBUTION.txt').read_text())
            self.assertIn('ODbL', (out/'map-assets/bundle/styles/streets.json').read_text())
            self.assertNotIn('synthetic fixture', (out/'map-assets/bundle/styles/streets.json').read_text())
            self.assertFalse((out/'public-maps/snapshot/basemap.mbtiles').exists())  # the archive never joins a managed tree
            self.assertEqual(record['snapshot_manifest_sha256'], stack_build.sha256((out/'public-maps/snapshot/manifest.json').read_bytes()))
            with self.assertRaises(national_basemap.Refused):  # a second prepare never overwrites
                national_basemap.prepare(build, out)
            self.assertEqual(len(list((out.parent/'receipts').glob('*-prepare.json'))), 1)

    def test_a_build_of_another_source_is_refused_before_any_output(self):
        with tempfile.TemporaryDirectory() as build, tempfile.TemporaryDirectory() as out:
            build_dir(build, source='0' * 64)
            with self.assertRaises(national_basemap.Refused):
                national_basemap.prepare(build, Path(out)/'national')
            self.assertFalse((Path(out)/'national').exists())

    def test_an_archive_that_differs_from_its_receipt_is_refused(self):
        with tempfile.TemporaryDirectory() as build, tempfile.TemporaryDirectory() as out:
            build_dir(build)
            info = json.loads((Path(build)/'build.json').read_text())
            info['archive_sha256'] = '1' * 64
            (Path(build)/'build.json').write_text(json.dumps(info))
            with self.assertRaises(national_basemap.Refused):
                national_basemap.prepare(build, Path(out)/'national')

    @needs_glyphs
    def test_the_synthetic_bundle_is_unchanged(self):
        # scripts/mapassets/build.py without a source must keep producing the retained synthetic fixture. Its manifest hash
        # is pinned here: config map_data now names the admitted national bundle (H6, 3 Dec 2026), not this one.
        import build as mapassets
        with tempfile.TemporaryDirectory() as out:
            manifest = mapassets.build(Path(out)/'bundle')
            self.assertEqual((manifest['synthetic'], manifest['production_admitted'], 'source_sha256' in manifest), (True, False, False))
            self.assertEqual(stack_build.sha256((Path(out)/'bundle/manifest.json').read_bytes()),
                             SYNTHETIC_BUNDLE_MANIFEST_SHA256)


class Rebuild(unittest.TestCase):
    def test_sizing_never_falls_below_the_measured_build(self):
        m = national_rebuild.MEASURED
        sizing = national_rebuild.need(m['pbf'])
        self.assertEqual(sizing['planetiler_upper'], 10 ** 9 + 10 * m['pbf'])  # Planetiler 0.10.2: 1 GB + 10x
        self.assertGreaterEqual(sizing['required_free'], m['cache'] + m['archive'] + sizing['reserve'])
        self.assertGreater(national_rebuild.need(2 * m['pbf'])['required_free'], sizing['required_free'])

    def test_a_newer_extract_needs_its_own_h6_decision(self):
        with tempfile.TemporaryDirectory() as folder:
            pbf = Path(folder)/'newer.osm.pbf'
            pbf.write_bytes(b'a different extract')
            result = national_rebuild.check(pbf, 'local')
            self.assertFalse(result['h6_admitted'])
            self.assertIn('H6', result['next'][0])


if __name__ == '__main__':
    unittest.main()

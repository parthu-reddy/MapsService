"""Phase 9, national OSM basemap: snapshot preparation and rebuild preflight (scripts/deploy/national_basemap.py, national_rebuild.py)."""
import getpass
import gzip
import hashlib
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import national_basemap  # noqa: E402
import national_rebuild  # noqa: E402
import remote  # noqa: E402
import stack_build  # noqa: E402

H6 = 'ac4a79b54db8f4b1e8fe61ba04b5f176d4067f6ef648fea4bed17121f09b6c06'
SEA = 'eca8a62c73d7022c134af56447f851bc6115fddb4b37d97febca3753dd98f9a1'
LAYERS = [{'id': name, 'fields': {'feature_ref': 'String'}, 'minzoom': 0, 'maxzoom': 14}
          for name in ('boundaries', 'buildings', 'labels', 'land', 'pois', 'roads', 'water')]


AUDITED = dict(largest_kb={0: 1}, states_missing=[], seams=dict(crossing=9000, absent=0), sea_tiles_water=5, inland_sea=[],
               rejected=0, open_outlines={}, open_states={ref: known['gap'] for ref, known in national_basemap.basemap_audit.load()['open_states'].items()}, sea_slivers=[], log_problems=[], build_errors={})


def build_dir(folder, source=H6, tile_at=(0, 0, 0), sea=SEA):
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
    (folder/'build.json').write_text(json.dumps(dict(source_sha256=source, water_sha256=sea, archive_sha256=digest, archive_bytes=archive.stat().st_size)))
    (folder/'verified.json').write_text(json.dumps(dict(archive_sha256=digest)))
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
            # The one-tile archive cannot pass the audit of a national build; tests/foundation/test_basemap_audit.py covers it.
            with mock.patch.object(national_basemap, 'RECEIPTS', out.parent/'receipts'), \
                    mock.patch.object(national_basemap.basemap_audit, 'audit', return_value=dict(AUDITED, archive='x')):
                record = national_basemap.prepare(build, out)
                with self.assertRaisesRegex(national_basemap.Refused, 'exists'):  # a second prepare never overwrites
                    national_basemap.prepare(build, out)
            self.assertEqual(record['audit'], AUDITED)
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
            self.assertEqual(len(list((out.parent/'receipts').glob('*-prepare.json'))), 1)

    def test_a_build_of_another_source_is_refused_before_any_output(self):
        with tempfile.TemporaryDirectory() as build, tempfile.TemporaryDirectory() as out:
            build_dir(build, source='0' * 64)
            with self.assertRaises(national_basemap.Refused):
                national_basemap.prepare(build, Path(out)/'national')
            self.assertFalse((Path(out)/'national').exists())

    def test_a_build_with_another_sea_or_none_is_refused_before_any_output(self):
        for sea in ('0' * 64, None):
            with self.subTest(sea=sea), tempfile.TemporaryDirectory() as build, tempfile.TemporaryDirectory() as out:
                build_dir(build, sea=sea)
                with self.assertRaisesRegex(national_basemap.Refused, 'the sea of this build'):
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

    def test_a_build_whose_tiles_were_not_all_decoded_is_refused(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as work:
            build_dir(folder)
            verified = Path(folder)/'verified.json'
            for change in (lambda: verified.write_text(json.dumps(dict(archive_sha256='0' * 64))), verified.unlink):
                change()
                with self.assertRaisesRegex(national_basemap.Refused, 'verified.json does not cover'):
                    national_basemap.prepare(folder, Path(work)/'national')
            self.assertEqual(list(Path(work).iterdir()), [])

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


class Push(unittest.TestCase):
    """The real shell commands of push, run in a folder of this computer in place of the server's."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.server, self.new = self.root/'data/basemap', b'the new and smaller archive'
        self.name = hashlib.sha256(self.new).hexdigest()
        self.served = self.server/('a' * 64)/'basemap.mbtiles'
        for path in (self.served, self.server/'basemap.mbtiles'):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'the archive that is being served, which is larger')
        (self.root/'new.mbtiles').write_bytes(self.new)
        (self.root/'national.json').write_text(json.dumps(dict(archive_sha256=self.name, archive_bytes=len(self.new), archive_path=str(self.root/'new.mbtiles'))))
        self.stages = []

    def push(self, spare=0):
        def run(target, script, operation, stage, timeout=300, root=False):
            self.stages.append(stage)
            script = script.replace('chown root ', 'true ')  # only root can give a file away
            return subprocess.run(['bash', '-s'], input=script, capture_output=True, text=True, check=True, timeout=timeout).stdout
        with mock.patch.object(national_basemap, 'SERVER_DATA', str(self.server)), mock.patch.object(national_basemap, 'SPARE_BYTES', spare), \
                mock.patch.object(remote, 'load_target', return_value=dict(user=getpass.getuser())), mock.patch.object(remote, 'run', run), \
                mock.patch.object(remote, 'ssh_argv', return_value=['bash', '-c']):
            try:
                return national_basemap.push(self.root)
            finally:
                for path in (self.served, self.server/'basemap.mbtiles'):
                    self.assertEqual(path.read_bytes(), b'the archive that is being served, which is larger')

    def sent(self):
        return sorted((path.name, path.read_bytes()) for path in (self.server/self.name).glob('*'))

    def test_an_archive_gets_its_own_folder_and_is_sent_once(self):
        self.assertEqual(self.push(), dict(sent=True, archive_sha256=self.name))
        self.assertEqual(self.sent(), [('basemap.mbtiles', self.new)])
        self.assertEqual((self.server/self.name/'basemap.mbtiles').stat().st_mode & 0o777, 0o444)
        self.stages.clear()
        self.assertEqual(self.push(), dict(sent=False, archive_sha256=self.name))
        self.assertEqual(self.stages, ['probe'])

    def test_a_broken_off_copy_is_continued(self):
        (self.server/self.name).mkdir()
        (self.server/self.name/'basemap.mbtiles.part').write_bytes(self.new[:9])
        self.assertTrue(self.push()['sent'])
        self.assertEqual(self.sent(), [('basemap.mbtiles', self.new)])

    def test_a_wrong_copy_never_gets_the_name(self):
        (self.server/self.name).mkdir()
        (self.server/self.name/'basemap.mbtiles.part').write_bytes(b'damaged')
        with self.assertRaisesRegex(national_basemap.Refused, 'was discarded'):
            self.push()
        self.assertEqual(self.sent(), [('basemap.mbtiles.part', b'')])
        self.assertTrue(self.push()['sent'])

    def test_a_copy_that_cannot_be_right_is_left_for_a_person(self):
        for name, words in (('basemap.mbtiles.part', 'larger than the archive'), ('basemap.mbtiles', 'does not match its name')):
            with self.subTest(name):
                (self.server/self.name).mkdir(exist_ok=True)
                (self.server/self.name/name).write_bytes(self.new + b'!')
                with self.assertRaisesRegex(national_basemap.Refused, words):
                    self.push()
                self.assertEqual((self.server/self.name/name).read_bytes(), self.new + b'!')

    def test_nothing_is_sent_to_a_full_disk(self):
        with self.assertRaisesRegex(national_basemap.Refused, 'bytes free'):
            self.push(spare=1 << 60)
        self.assertEqual(self.sent(), [])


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

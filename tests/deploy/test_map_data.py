"""Phase 9: map-data fixture admission, release binding and transfer reuse (scripts/deploy/stack_build.py)."""
import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import stack  # noqa: E402
import stack_build  # noqa: E402

ORIGIN = 'https://maps.example.test'


def fixtures(folder, snapshot=None, bundle=None):
    """A minimal source tree shaped like the retained fixture set (public-maps/snapshot, map-assets/bundle)."""
    folder = Path(folder)
    manifests = {
        'public-maps/snapshot/manifest.json': snapshot if snapshot is not None else {'version': 1, 'synthetic': True, 'production_admitted': False},
        'map-assets/bundle/manifest.json': bundle if bundle is not None else {'version': 1, 'synthetic': True, 'production_admitted': False},
    }
    for relative, value in manifests.items():
        (folder/relative).parent.mkdir(parents=True, exist_ok=True)
        (folder/relative).write_text(json.dumps(value))
    (folder/'public-maps/snapshot/basemap.pmtiles').write_bytes(b'PMTiles\x03')
    (folder/'map-assets/bundle/styles').mkdir()
    (folder/'map-assets/bundle/styles/streets.json').write_text('{}')
    return folder


H6 = 'ac4a79b54db8f4b1e8fe61ba04b5f176d4067f6ef648fea4bed17121f09b6c06'
REAL = {'synthetic': False, 'production_admitted': True, 'source_sha256': H6}


class Admission(unittest.TestCase):
    def test_only_the_two_admitted_shapes_pass(self):
        refused = {
            'fixture claiming admission': {'synthetic': True, 'production_admitted': True},
            'admission absent': {'synthetic': True},
            'not synthetic, not admitted': {'synthetic': False, 'production_admitted': False},
            'synthetic absent': {'production_admitted': False},
            'string flags': {'synthetic': 'true', 'production_admitted': 'false'},
            'not an object': [],
            'fixture naming the real source': {'synthetic': True, 'production_admitted': False, 'source_sha256': H6},
            'real source but not admitted': dict(REAL, production_admitted=False),
            'admitted naming no source': {'synthetic': False, 'production_admitted': True},
            'admitted naming another source': dict(REAL, source_sha256='0' * 64),
            'source of the wrong case': dict(REAL, source_sha256=H6.upper()),
            'source not a string': dict(REAL, source_sha256=[H6]),
            'both flags set with the real source': dict(REAL, synthetic=True),
        }
        for label, value in refused.items():
            with self.subTest(label), self.assertRaises(stack_build.AdmissionRefused):
                stack_build.admit(json.dumps(value).encode(), 'snapshot')
        with self.assertRaises(stack_build.AdmissionRefused):
            stack_build.admit(b'not json', 'snapshot')
        self.assertEqual(stack_build.admit(b'{"synthetic": true, "production_admitted": false}', 'snapshot')['synthetic'], True)
        self.assertIs(stack_build.is_real(REAL), True)
        self.assertIs(stack_build.is_real({'synthetic': True, 'production_admitted': False}), False)

    def test_h6_admits_exactly_the_osm_india_extract(self):
        self.assertEqual(stack_build.H6_ADMITTED_SOURCES, frozenset({H6}))
        go = (ROOT/'internal/mapsource/mapsource.go').read_text()
        self.assertIn(f'const OSMIndiaSHA256 = "{H6}"', go)
        record = (ROOT/'docs/development/INPUT-DECISIONS.md').read_text()
        self.assertIn('H6, OSM India basemap: "Yes, OSM India"', record)

    def test_a_refused_fixture_never_reaches_the_runtime_directory(self):
        for side in ('snapshot', 'bundle'):
            with self.subTest(side), tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as runtime:
                bad = {'synthetic': True, 'production_admitted': True}
                fixtures(source, **{side: bad})
                with self.assertRaises(stack_build.AdmissionRefused):
                    stack_build.prepare(source, runtime, ORIGIN)
                self.assertEqual(list(Path(runtime).iterdir()), [])

    def test_configure_refuses_before_building_or_sending(self):
        with tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as runtime:
            fixtures(source, snapshot={'synthetic': True, 'production_admitted': True})
            with mock.patch.object(stack, 'RUNTIME', Path(runtime)), mock.patch.object(stack, 'build_web') as build, \
                    mock.patch.object(stack, 'remote_listing') as listing, mock.patch.object(stack, 'place') as place:
                with self.assertRaises(stack_build.AdmissionRefused):
                    stack.configure(stack.load_config(), {}, {}, Path(source))
            build.assert_not_called()
            listing.assert_not_called()
            place.assert_not_called()

    def test_the_default_fixture_must_match_its_pinned_hashes(self):
        with tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as runtime:
            fixtures(source)
            config = dict(stack.load_config(), map_data=dict(fixtures=source, snapshot_manifest_sha256='0' * 64,
                                                            bundle_manifest_sha256='0' * 64))
            with mock.patch.object(stack, 'RUNTIME', Path(runtime)):
                with self.assertRaises(stack.CheckFailed):
                    stack.map_data(config)
                stack.map_data(config, Path(source))  # an explicit, admitted fixture set needs no pinned hash

    def test_symbolic_links_in_a_fixture_are_refused(self):
        with tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as runtime:
            fixtures(source)
            (Path(source)/'public-maps/snapshot/escape').symlink_to('/etc/hosts')
            with self.assertRaises(stack_build.AdmissionRefused):
                stack_build.prepare(source, runtime, ORIGIN)


class ReleaseBinding(unittest.TestCase):
    def test_release_matches_the_assets_server_formula(self):
        # internal/mapassets/assets.go: sha256(manifest || "\n" || tilejson || "\n" || publicURL)
        snapshot, bundle = b'{"s":1}', b'{"b":2}'
        tile = f'{ORIGIN}/public/{hashlib.sha256(snapshot).hexdigest()}/basemap.json'
        expected = hashlib.sha256(bundle + b'\n' + tile.encode() + b'\n' + ORIGIN.encode() + b'/').hexdigest()
        revision, url = stack_build.release(ORIGIN, snapshot, bundle)
        self.assertEqual(revision, expected)
        self.assertEqual(url, f'{ORIGIN}/assets/{expected}/release.json')
        go = (ROOT/'internal/mapassets/assets.go').read_text()
        self.assertIn('revision := hash(append(append(append([]byte{}, raw...), []byte("\\n"+c.TileJSON)...), []byte("\\n"+publicURL)...))', go)

    def test_prepared_documents_bind_the_origin_and_pass_the_web_check(self):
        with tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as runtime:
            fixtures(source)
            prepared = stack_build.prepare(source, runtime, ORIGIN)
            self.assertEqual(stack_build.check_prepared(runtime, ORIGIN), prepared['release_url'])
            assets = json.loads((Path(runtime)/'map-assets/assets.json').read_text())
            self.assertEqual(assets['tilejson'], prepared['tile_url'])
            self.assertEqual(json.loads((Path(runtime)/'public-maps/public.json').read_text())['martin_url'], 'http://martin:3000')
            with self.assertRaises(stack_build.AdmissionRefused):
                stack_build.check_prepared(runtime, 'https://other.example.test')

    def test_the_local_web_build_uses_the_shared_binding(self):
        source = (ROOT/'scripts/dev/local_identity_stack.py').read_text()
        self.assertIn('stack_build.check_prepared(', source)
        self.assertNotIn("hashlib.sha256(bundle.read_bytes()", source)

    def test_the_local_stack_sets_every_variable_the_compose_files_require(self):
        # Compose resolves variables of profiles it does not start, so one missing name stops the local stack.
        source = (ROOT/'scripts/dev/local_identity_stack.py').read_text()
        written = set(re.findall(r'\b(MAPS_[A-Z_]+)=', source))
        for name in ('compose.production.json', 'compose.local-identity.json'):
            required = set(re.findall(r'\$\{(MAPS_[A-Z_]+):?\?', (ROOT/'deploy'/name).read_text()))
            self.assertEqual(sorted(required - written), [], name)


class TransferReuse(unittest.TestCase):
    def test_unchanged_fixtures_are_not_sent_again(self):
        with tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as runtime:
            fixtures(source)
            stack_build.prepare(source, runtime, ORIGIN)
            (Path(runtime)/'web').mkdir()
            (Path(runtime)/'web/index.html').write_text('<html>')
            with mock.patch.object(stack, 'RUNTIME', Path(runtime)), \
                    mock.patch.object(stack, 'release_config', return_value='{}'):  # its own test: test_national_services
                files = stack.managed(stack.load_config(), None, {})
            snapshot = f'{stack.SERVER_RUNTIME}/public-maps/snapshot/manifest.json'
            self.assertIn(snapshot, files)
            self.assertIn(f'{stack.SERVER_RUNTIME}/map-assets/assets.json', files)
            expected = stack.expected_listing(files)
            self.assertEqual(stack.differences(expected, dict(expected)), [])
            changed = dict(expected, **{snapshot: (0, 0o644, 'other')})
            self.assertEqual(stack.differences(expected, changed), [snapshot])

    def test_tree_digest_changes_with_any_file(self):
        with tempfile.TemporaryDirectory() as source:
            fixtures(source)
            first = stack_build.tree_digest(Path(source)/'public-maps', Path(source)/'map-assets')
            (Path(source)/'map-assets/bundle/styles/streets.json').write_text('{"changed": true}')
            self.assertNotEqual(first, stack_build.tree_digest(Path(source)/'public-maps', Path(source)/'map-assets'))

    def test_map_data_trees_are_managed_and_in_the_recreate_generation(self):
        for tree in ('public-maps', 'map-assets'):
            self.assertIn(f'{stack.SERVER_RUNTIME}/{tree}', stack.MANAGED_TREES)
            self.assertIn(f'{stack.SERVER_RUNTIME}/{tree}', stack.up_script('tools@sha256:' + '0' * 64))
            self.assertIn(f'__RUNTIME__/{tree}', stack.GENERATION)


class Martin(unittest.TestCase):
    def test_martin_reads_the_national_archive_and_has_its_own_vault_role(self):
        compose = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']['martin']
        self.assertIn('${MAPS_BASEMAP_DIR:?basemap archive directory required}:/basemap:ro', compose['volumes'])
        self.assertIn('${MAPS_REPO_ROOT}/deploy/publicmaps/martin.national.yaml:/martin.yaml:ro', compose['volumes'])
        # The archive is outside every managed tree and the rollout generation, which would hash 3.3 GB.
        self.assertEqual(stack.SERVER_BASEMAP, '/opt/maps/data/basemap')
        self.assertNotIn(stack.SERVER_BASEMAP, ' '.join(stack.MANAGED_TREES + stack.MANAGED_FILES))
        up = stack.up_script('tools@sha256:' + '0' * 64)
        self.assertIn('basemap_archive_missing', up)
        self.assertIn(stack.SERVER_BASEMAP + '/basemap.mbtiles', up)
        self.assertIn('MAPS_BASEMAP_DIR=' + stack.SERVER_BASEMAP, stack.environment(None, stack.load_config(), {}))
        national = (ROOT/'deploy/publicmaps/martin.national.yaml').read_text()
        self.assertIn('basemap: /basemap/basemap.mbtiles', national)
        self.assertNotIn('pmtiles', national.replace('PMTiles', ''))
        # Martin 2.0 substitutes ${VAR} only in plain YAML scalars (its test substitution_only_in_plain_scalars); a quoted
        # '${MAPS_MARTIN_DSN}' reached the pool literally on 5 Dec 2026 and Martin never became healthy.
        for name in ('martin.yaml', 'martin.national.yaml'):
            text = (ROOT/'deploy/publicmaps'/name).read_text()
            self.assertIn('  connection_string: ${MAPS_MARTIN_DSN}\n', text, name)
            self.assertNotRegex(text, r'[\'"]\$\{', name)
        # maps-public fetches every tile from Martin at startup and refuses to start otherwise (observed live on
        # 3 Dec: one restart), so it waits for Martin's own /health; Martin runs unprivileged.
        services = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']
        self.assertEqual(services['public']['depends_on']['martin']['condition'], 'service_healthy')
        self.assertIn('/health', ' '.join(compose['healthcheck']['test']))
        self.assertEqual(compose['user'], '65532:65532')
        # Martin is started on its own before the final up, which therefore never recreates it (3 Dec failures).
        self.assertIn('martin', stack.STARTED_FIRST)
        rendered = stack.up_script('tools@sha256:' + '0' * 64)
        self.assertLess(rendered.index('$R martin'), rendered.index('$R $rest'))
        script = stack.up_script('tools@sha256:' + '0' * 64)
        self.assertIn('hex64 "$martin"', script)
        self.assertIn('GRANT maps_martin TO martin_runtime;', script)
        self.assertIn('maps-martin-password:martin_password', (ROOT/'scripts/deploy/vault_secrets.sh').read_text())


class MapVerify(unittest.TestCase):
    def test_public_starts_only_after_martin_is_healthy(self):
        # maps-public verifies its snapshot through Martin within 30 s and exits if Martin is not answering. With
        # `service_started` the first Phase 9 deploy (3 Dec 2026) logged "public snapshot unavailable" and restarted.
        services = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']
        self.assertEqual(services['public']['depends_on']['martin']['condition'], 'service_healthy')

    def test_profile_health_names_restarts(self):
        healthy = {name: dict(state='running', health='none', exit_code=0, restarts=0) for name in ('public', 'assets', 'martin')}
        with tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as runtime:
            fixtures(source)
            stack_build.prepare(source, runtime, ORIGIN)
            config = dict(stack.load_config(), public_hostname='maps.example.test')
            with mock.patch.object(stack, 'RUNTIME', Path(runtime)), \
                    mock.patch('http.client.HTTPSConnection', side_effect=OSError('offline')):
                ok = stack.map_verify(config, healthy)
                restarted = stack.map_verify(config, dict(healthy, martin=dict(healthy['martin'], restarts=2)))
        self.assertTrue(ok['map:profile_health'] and ok['map:admission'])
        self.assertFalse(ok['map:tile'])  # offline: every network check is a named False, never a crash
        self.assertFalse(restarted['map:profile_health'])
        self.assertEqual(set(ok), {f'map:{name}' for name in stack.MAP_CHECKS})


if __name__ == '__main__':
    unittest.main()

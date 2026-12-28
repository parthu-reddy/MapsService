"""Phase 9: map-data fixture admission, release binding and transfer reuse (scripts/deploy/stack_build.py)."""
import gzip
import hashlib
import http.server
import json
import re
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
sys.path.insert(0, str(ROOT/'tests/deploy'))
from local_site import LocalSite  # noqa: E402
import origin_probe  # noqa: E402
import stack  # noqa: E402
import stack_build  # noqa: E402

ORIGIN = 'https://maps.example.test'


def fixtures(folder, snapshot=None, bundle=None):
    """A minimal source tree shaped like the retained fixture set (public-maps/snapshot, map-assets/bundle)."""
    folder = Path(folder)
    manifests = {
        'public-maps/snapshot/manifest.json': snapshot if snapshot is not None else {'version': 1, 'synthetic': True, 'production_admitted': False, 'archive_sha256': 'b' * 64},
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

    def test_the_pinned_bundle_must_hold_exactly_the_files_the_page_requires(self):
        required = sorted(stack.page_map_files())
        self.assertIn('fonts/NotoSansTamil-Regular.ttf', required)
        for label, names, accepted in (('exact', required, True), ('one missing', required[1:], False),
                                       ('one more', [*required, 'fonts/Other.ttf'], False)):
            with self.subTest(label), tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as runtime:
                fixtures(source, bundle=dict(synthetic=True, production_admitted=False, files={name: {} for name in names}))
                pinned = {key: hashlib.sha256((Path(source)/path).read_bytes()).hexdigest() for key, path in (
                    ('snapshot_manifest_sha256', stack_build.SNAPSHOT), ('bundle_manifest_sha256', stack_build.BUNDLE))}
                config = dict(stack.load_config(), map_data=dict(fixtures=source, archive_sha256='b' * 64, **pinned))
                with mock.patch.object(stack, 'RUNTIME', Path(runtime)):
                    if accepted:
                        stack.map_data(config)
                        config['map_data']['archive_sha256'] = 'a' * 64  # the tile server would read another archive
                        with self.assertRaisesRegex(stack.CheckFailed, 'map_data_archive_differs_from_snapshot'):
                            stack.map_data(config)
                    else:
                        with self.assertRaisesRegex(stack.CheckFailed, 'map_data_bundle_differs_from_page'):
                            stack.map_data(config)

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
        self.assertIn('revision := digest.Hex(append(append(append([]byte{}, raw...), []byte("\\n"+c.TileJSON)...), []byte("\\n"+publicURL)...))', go)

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

    def test_map_data_trees_are_managed_and_swapped_whole(self):
        # Their readers mount the folder: test_service_inputs.py holds that a change in one restarts them.
        for tree in ('public-maps', 'map-assets'):
            self.assertIn(f'{stack.SERVER_RUNTIME}/{tree}', stack.SWAPPED_TREES)
            self.assertIn(f'{stack.SERVER_RUNTIME}/{tree}', stack.MANAGED_TREES)


class Martin(unittest.TestCase):
    def test_martin_reads_the_national_archive_and_has_its_own_vault_role(self):
        compose = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']['martin']
        self.assertIn('${MAPS_BASEMAP_DIR:?basemap archive directory required}:/basemap:ro', compose['volumes'])
        self.assertIn('${MAPS_REPO_ROOT}/deploy/publicmaps/martin.national.yaml:/martin.yaml:ro', compose['volumes'])
        # The archive is outside every managed tree, which place() builds in memory.
        self.assertEqual(stack.SERVER_BASEMAP, '/opt/maps/data/basemap')
        self.assertNotIn(stack.SERVER_BASEMAP, ' '.join(stack.MANAGED_TREES + stack.MANAGED_FILES))
        up = stack.up_script('tools@sha256:' + '0' * 64)
        self.assertIn('basemap_archive_missing', up)
        # Each archive has its own folder, so the map being served is never written to.
        folder = f"{stack.SERVER_BASEMAP}/{stack.load_config()['map_data']['archive_sha256']}"
        self.assertRegex(folder, r'/[0-9a-f]{64}$')
        self.assertIn(f'MAPS_BASEMAP_DIR={folder}\n', stack.environment(None, stack.load_config(), {}))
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
        # Martin is started on its own before anything that waits on it (3 Dec failures).
        self.assertIn('martin', stack.STARTED_FIRST)
        rendered = stack.up_script('tools@sha256:' + '0' * 64)
        self.assertLess(rendered.index('start 240 martin'), rendered.index('start 300 $wave'))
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
                    mock.patch('http.client.HTTPSConnection', side_effect=OSError('offline')), \
                    mock.patch.object(stack.remote, 'run', side_effect=stack.remote.RemoteError('ssh_unavailable')):
                ok = stack.map_verify(config, {}, healthy)
                restarted = stack.map_verify(config, {}, dict(healthy, martin=dict(healthy['martin'], restarts=2)))
        self.assertTrue(ok['map:profile_health'] and ok['map:admission'])
        self.assertFalse(ok['map:tile'])  # offline: every network check is a named False, never a crash
        self.assertFalse(restarted['map:profile_health'])
        self.assertEqual(set(ok), {f'map:{name}' for name in stack.MAP_CHECKS})


class MapReads(unittest.TestCase):
    """map_verify against a local keep-alive site that serves a whole synthetic map, with one thing wrong at a time."""
    HOST = 'maps.example.test'
    TILE, GLYPH, ARCHIVE = b'bengaluru tile', b'glyph range', b'PMTiles'

    def verify(self, fault=lambda path, headers, answer: answer):
        tiles = [dict(z=12, x=2926, y=1707, sha256=hashlib.sha256(self.TILE).hexdigest())]
        ranges = [f'{n * 256}-{n * 256 + 255}' for n in range(6)]
        bundle = dict(version=1, synthetic=True, production_admitted=False,
                      files={f'glyphs/{r}.pbf': dict(sha256=hashlib.sha256(self.GLYPH).hexdigest()) for r in ranges})
        snapshot = dict(version=1, synthetic=True, production_admitted=False, tiles=tiles)
        with tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as runtime:
            fixtures(source, snapshot=snapshot, bundle=bundle)
            prepared = stack_build.prepare(source, runtime, f'https://{self.HOST}')
            revision, snapshot_revision = prepared['release'], prepared['snapshot_sha256']
            (Path(runtime)/'web').mkdir()
            (Path(runtime)/'web/app.js').write_text(prepared['release_url'])
            lock = Path(runtime)/'glyph-lock.json'
            lock.write_text(json.dumps(dict(stack=['Noto Sans Regular', 'Noto Sans Tamil Regular'], ranges=ranges)))
            document = json.dumps(dict(attribution='synthetic map', tiles=[
                f'https://{self.HOST}/public/{snapshot_revision}/tiles/{{z}}/{{x}}/{{y}}.mvt'])).encode()

            def answer(handler):
                path, headers = handler.path, handler.headers
                if path.endswith('.mvt') and headers.get('If-None-Match') == '"e"':
                    normal = 304, {}, b''
                elif path.endswith('.mvt'):
                    normal = 200, {'Content-Type': stack.VECTOR_TILE, 'ETag': '"e"'}, self.TILE
                elif path.endswith('.json') and '/public/' in path:
                    normal = 200, {'Content-Type': 'application/json'}, document
                elif path.endswith('.pmtiles'):
                    normal = 206, {}, self.ARCHIVE
                elif '/glyphs/Noto%20Sans%20Regular,Noto%20Sans%20Tamil%20Regular/' in path:
                    normal = 200, {'Content-Type': 'application/x-protobuf'}, self.GLYPH
                else:
                    release = dict(revision=revision, synthetic=True, production_admitted=False)
                    normal = 200, {}, json.dumps(release).encode()
                return fault(path, headers, normal)

            healthy = {name: dict(state='running', restarts=0) for name in ('public', 'assets', 'martin')}
            with LocalSite(answer) as site, mock.patch.object(stack, 'RUNTIME', Path(runtime)), \
                    mock.patch.object(stack, 'GLYPH_LOCK', lock), mock.patch.object(stack, 'origin_tiles', return_value=True), \
                    mock.patch('http.client.HTTPSConnection', site.connect):
                results = stack.map_verify(dict(stack.load_config(), public_hostname=self.HOST), {}, healthy)
        self.assertEqual(set(results), {f'map:{name}' for name in stack.MAP_CHECKS})
        self.assertEqual([c.sock for c in site.made], [None] * len(site.made))
        return results, site

    def false(self, results):
        return sorted(name.removeprefix('map:') for name, ok in results.items() if not ok)

    def test_a_whole_map_passes_over_a_few_kept_connections(self):
        results, site = self.verify()
        self.assertEqual(self.false(results), [])
        self.assertEqual(len(site.asked), 12)  # TileJSON, tile, sample, conditional, archive, release and six ranges
        self.assertLessEqual(site.accepted, stack.WEB_CONNECTIONS)

    def test_one_wrong_answer_fails_exactly_its_check_and_is_not_asked_again(self):
        def only(part, change, conditional=False):
            return lambda path, headers, answer: change(answer) \
                if part in path and ('If-None-Match' in headers) is conditional else answer
        faults = {
            'glyphs': ('256-511', lambda a: (200, a[1], a[2] + b'!'), False),
            'glyphs ': ('1280-1535', lambda a: (404, a[1], a[2]), False),
            'tile_conditional': ('.mvt', lambda a: (200, {}, self.TILE), True),
            'tile_range': ('.pmtiles', lambda a: (503, a[1], a[2]), False),
            'release': ('/release.json', lambda a: (200, {}, a[2].replace(b'"revision": "', b'"revision": "x')), False),
        }
        for name, (part, change, conditional) in faults.items():
            with self.subTest(name):
                results, site = self.verify(only(part, change, conditional))
                self.assertEqual(self.false(results), [name.strip()])
                self.assertEqual(len(site.asked), 12)

    def test_a_request_that_fails_midway_leaves_the_same_checks_unmade_however_many_run_at_once(self):
        def drop(path, headers, answer):
            return None if 'If-None-Match' in headers else answer

        def drop_release(path, headers, answer):  # asked with the two before it, and judged after them
            return None if path.endswith('/release.json') else answer
        for at_once in (1, stack.WEB_CONNECTIONS):
            for fault, unmade in ((drop, ['glyphs', 'release', 'tile_conditional', 'tile_range']), (drop_release, ['glyphs', 'release'])):
                with self.subTest(at_once=at_once, fault=fault.__name__), mock.patch.object(stack, 'WEB_CONNECTIONS', at_once):
                    results, _ = self.verify(fault)
                    self.assertEqual(self.false(results), unmade)

    def test_a_glyph_range_that_never_answers_fails_the_glyphs_check(self):
        # Before 23 December 2026 the check was already true when the read broke off, and nothing turned it back.
        results, _ = self.verify(lambda path, headers, answer: None if '1280-1535' in path else answer)
        self.assertEqual(self.false(results), ['glyphs'])


class OriginTiles(unittest.TestCase):
    """Cloudflare caches public tiles (Phase 8 H8d), so the reads through the hostname can pass while the VM serves
    none. The probe the VM runs is executed here against a real TLS server standing in for the proxy."""
    HOST = 'maps.example.test'
    TILES = {(12, 2926, 1707): b'delhi tile', (14, 11723, 7596): b'bengaluru tile'}

    def verify(self, origin):
        """map_verify with every public read answered correctly, as from a cache; origin(path) -> (status, body)."""
        rows = [dict(z=z, x=x, y=y, sha256=hashlib.sha256(body).hexdigest()) for (z, x, y), body in self.TILES.items()]
        snapshot = dict(REAL, version=1, tiles=rows)
        revision = stack_build.sha256(json.dumps(snapshot).encode())
        paths = {f'/public/{revision}/tiles/{z}/{x}/{y}.mvt': body for (z, x, y), body in self.TILES.items()}
        document = json.dumps(dict(tiles=[f'https://{self.HOST}/public/{revision}/tiles/{{z}}/{{x}}/{{y}}.mvt'])).encode()
        asked = []

        class Cached:
            def __init__(self, *_, **__):
                pass

            def request(self, _, path, headers=None):
                self.path = path

            def getresponse(self):
                body = paths.get(self.path, document if self.path.endswith('/basemap.json') else b'{}')
                kind = 'application/json' if self.path.endswith('.json') else stack.VECTOR_TILE
                return mock.Mock(status=200, headers={'Content-Type': kind, 'ETag': '"e"'}, read=lambda _=None: body)

            def close(self):
                pass

        class Proxy(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                asked.append((self.headers['Host'], self.path))
                status, body = origin(paths.get(self.path))
                body = gzip.compress(body)
                self.send_response(status)
                self.send_header('Content-Encoding', 'gzip')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_):
                pass

        with tempfile.TemporaryDirectory() as source, tempfile.TemporaryDirectory() as runtime, tempfile.TemporaryDirectory() as vm:
            fixtures(source, snapshot=snapshot, bundle=dict(REAL, version=1))
            stack_build.prepare(source, runtime, f'https://{self.HOST}')
            private = Path(vm)/'private'
            private.mkdir()
            subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1', '-subj', f'/CN={self.HOST}',
                            '-addext', f'subjectAltName=DNS:{self.HOST}', '-keyout', private/'origin.key', '-out', private/'origin.crt'],
                           check=True, capture_output=True)
            server = http.server.HTTPServer(('127.0.0.1', 0), Proxy)
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain(private/'origin.crt', private/'origin.key')
            server.socket = context.wrap_socket(server.socket, server_side=True)
            threading.Thread(target=server.serve_forever, daemon=True).start()

            def on_vm(_, script, *__, **___):
                return subprocess.run(['bash', '-c', script], capture_output=True, text=True, timeout=60, check=True).stdout
            try:
                with mock.patch.object(stack, 'RUNTIME', Path(runtime)), mock.patch.object(stack, 'SERVER_RUNTIME', vm), \
                        mock.patch.object(origin_probe, 'PORT', server.server_address[1]), \
                        mock.patch('http.client.HTTPSConnection', Cached), mock.patch.object(stack.remote, 'run', side_effect=on_vm):
                    results = stack.map_verify(dict(stack.load_config(), public_hostname=self.HOST), {}, {})
            finally:
                server.shutdown()
                server.server_close()
        return results, asked, paths

    def test_a_cached_tile_cannot_hide_a_server_that_serves_none(self):
        broken = {'refused': lambda body: (503, b''), 'other bytes': lambda body: (200, body + b'!'), 'empty': lambda body: (200, b''),
                  'right bytes, error status, last tile': lambda body: (200 if body == b'delhi tile' else 502, body)}
        for label, origin in broken.items():
            with self.subTest(label):
                results, asked, _ = self.verify(origin)
                self.assertTrue(results['map:tile'] and results['map:coverage'])  # what users still get from the cache
                self.assertIs(results['map:origin_tiles'], False)
                self.assertTrue(asked)

    def test_every_pinned_tile_is_read_from_the_server_itself(self):
        results, asked, paths = self.verify(lambda body: (200, body))
        self.assertIs(results['map:origin_tiles'], True)
        self.assertEqual(sorted(asked), sorted((self.HOST, path) for path in paths))

    def test_an_incomplete_probe_answer_is_a_failure(self):
        row = 'tile=' + json.dumps(['/a', 200, 'x', None])
        self.assertIsNone(origin_probe.tile_failure('noise\n' + row + '\n', {'/a': 'x'}))
        for output, expected in (('', {'/a': 'x'}), (row, {'/a': 'x', '/b': 'y'}), ('', {})):
            with self.subTest(output=output, expected=expected):
                self.assertEqual(origin_probe.tile_failure(output, expected), 'tiles_missing')


if __name__ == '__main__':
    unittest.main()

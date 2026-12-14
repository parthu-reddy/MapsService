"""Non-secret configuration, public origin and drift checks for the Vault-backed deployment."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import stack  # noqa: E402

CONFIG = stack.load_config()
IMAGES = {variable: f'ref-{variable.lower()}' for variable in stack.pins.IMAGES.values() if variable}


class Contracts(unittest.TestCase):
    def test_sent_private_files_are_exactly_what_install_secrets_places(self):
        script = (ROOT/'deploy/install-secrets.sh').read_text().replace('\\\n', ' ')
        placed = set()
        for line in script.splitlines():
            # /identity is mounted only by compose.local-identity.json, which the Maps server no longer runs.
            match = re.match(r'\s*place \S+ /(?!identity\b)\S+ (.+)', line)
            if match:
                placed |= set(match.group(1).split())
        optional = {'areas-config.json', 'areas-dsn', 'routing-config.json', 'routing-dsn', 'routing-source-manifest.json',
                    'release-admin-config.json', 'release-admin-dsn', 'terrain/config.json', 'terrain/manifest.json', 'terrain/raster.f32'}
        self.assertEqual(set(stack.SENT_PRIVATE) - {'database_password'}, placed - optional)

    def test_environment_separates_public_config_from_vault_values(self):
        env = dict(line.split('=', 1) for line in stack.environment(None, CONFIG, IMAGES).splitlines())
        required = stack.required_variables()
        self.assertEqual([n for n, needed in required.items() if needed and n not in stack.SECRET_ENV and not env.get(n)], [])
        self.assertEqual(set(env) - set(required), set())
        self.assertFalse(stack.SECRET_ENV & set(env))
        self.assertEqual(env['MAPS_PROXY_HTTPS_BIND'], '0.0.0.0:443')
        self.assertEqual(env['MAPS_PROXY_HTTP_BIND'], '0.0.0.0:80')
        self.assertEqual(env['MAPS_CLOUDFLARE_RANGES'].split(), CONFIG['cloudflare_ipv4'])
        # The map-data profile runs pinned images; its database password reaches only the VM's secrets.env.
        for variable in ('MAPS_PUBLIC_IMAGE', 'MAPS_ASSETS_IMAGE', 'MAPS_MARTIN_IMAGE'):
            self.assertEqual(env[variable], IMAGES[variable])
        self.assertNotIn('MAPS_MARTIN_DSN', env)
        self.assertIn('MAPS_MARTIN_DSN=postgres://martin_runtime:%s@database:5432/maps?sslmode=verify-full',
                      (ROOT/'scripts/deploy/vault_secrets.sh').read_text())

    def test_public_origin_is_the_canonical_hostname(self):
        self.assertEqual(stack.origin(CONFIG), 'https://maps.labouffe.in')
        adapter = json.loads(stack.adapter(None, CONFIG))
        self.assertEqual(adapter['public_origin'], stack.origin(CONFIG))


class LabouffeIdentity(unittest.TestCase):
    """Phase 10: the edge signs in through labouffe's identity-maps listener, rendered from the `identity` block."""
    PUBLIC = Path('/Users/parthureddy/Documents/Food Delivery.nosync/Deployment/maps-identity/public')

    def test_edge_adapter_is_rendered_from_the_identity_block(self):
        settings = CONFIG['identity']
        adapter = json.loads(stack.adapter(None, CONFIG))['identity']
        self.assertEqual(adapter, {'url': settings['url'], 'authority': settings['authority'], 'audience': settings['audience'],
                                   'ca_file': '/run/maps/identity-ca.pem', 'certificate_file': '/run/maps/edge-client.pem',
                                   'key_file': '/run/maps/edge-client-key.pem'})
        self.assertEqual((adapter['url'], adapter['authority'], adapter['audience']),
                         ('https://140.245.234.137:8446', 'https://labouffe.in/identity/maps', 'maps.labouffe.in'))

    def test_the_labouffe_ca_is_sent_and_the_stand_in_is_not(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as runtime, mock.patch.object(stack, 'RUNTIME', Path(runtime)), \
                mock.patch.object(stack, 'release_config', return_value='{}'):
            files = stack.managed(CONFIG, None, IMAGES)
        ca = files[f'{stack.SERVER_RUNTIME}/private/identity-ca.pem']
        self.assertEqual(ca, ((ROOT/CONFIG['identity']['ca_file']).read_bytes(), 0, 0o644))
        self.assertIn(f'{stack.SERVER_RUNTIME}/private/identity-ca.pem', stack.MANAGED_FILES)
        self.assertEqual(json.loads(files[f'{stack.SERVER_RUNTIME}/private/java-adapter.json'][0])['identity']['url'],
                         CONFIG['identity']['url'])
        self.assertFalse([path for path in files if 'local-identity' in path or '/Deployment/' in path])
        env = files[f'{stack.SERVER_RUNTIME}/compose.env'][0].decode()
        self.assertNotIn('MAPS_LOCAL_', env)

    def test_the_ca_hash_is_the_recorded_one_and_a_changed_copy_is_refused(self):
        import hashlib
        import tempfile
        settings = CONFIG['identity']
        self.assertEqual(hashlib.sha256((ROOT/settings['ca_file']).read_bytes()).hexdigest(), settings['ca_sha256'])
        with tempfile.NamedTemporaryFile(suffix='.pem') as other:
            other.write(b'-----BEGIN CERTIFICATE-----\nnot it\n-----END CERTIFICATE-----\n')
            other.flush()
            with self.assertRaisesRegex(stack.CheckFailed, 'identity_ca_hash_differs'):
                stack.identity({'identity': {**settings, 'ca_file': other.name}})
        for url in ('http://140.245.234.137:8446', 'https://140.245.234.137', 'https://140.245.234.137:8446/x',
                    'https://u@140.245.234.137:8446'):
            with self.subTest(url), self.assertRaisesRegex(stack.CheckFailed, 'identity_url_invalid'):
                stack.identity({'identity': {**settings, 'url': url}})

    def test_the_repository_copy_matches_labouffe_public_material(self):
        if not self.PUBLIC.is_dir():
            self.skipTest('the Food Delivery Deployment checkout is not on this machine')
        public = json.loads((self.PUBLIC/'maps.json').read_text())
        settings = CONFIG['identity']
        self.assertEqual((ROOT/settings['ca_file']).read_bytes(), (self.PUBLIC/public['ca_file']).read_bytes())
        for key in ('url', 'authority', 'audience', 'signing_key_id', 'allowed_peer'):
            self.assertEqual(settings[key], public[key], key)
        import hashlib
        self.assertEqual(hashlib.sha256((self.PUBLIC/public['verify_key_file']).read_bytes()).hexdigest(), settings['verify_key_sha256'])

    def test_the_ca_is_public_tracked_and_passes_the_repository_guard(self):
        # An ignored CA would be missing from a fresh checkout and fail identity(). The repository guard refuses every
        # *.pem path (foundation run 47763002756 failed on the first name), so the public certificate is a .crt.
        import importlib.util, subprocess
        path = CONFIG['identity']['ca_file']
        self.assertEqual(subprocess.run(['git', '-C', str(ROOT), 'check-ignore', '-q', '--no-index', path]).returncode, 1)
        text = (ROOT/path).read_text()
        self.assertEqual(re.findall(r'-----BEGIN ([A-Z ]+)-----', text), ['CERTIFICATE'])
        spec = importlib.util.spec_from_file_location('repository_guard', ROOT/'scripts/dev/repository_guard.py')
        guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(guard)
        self.assertEqual(guard.scan_paths(ROOT, [path]), [])

    def test_the_edge_client_certificate_names_the_peer_labouffe_trusts(self):
        script = (ROOT/'scripts/deploy/internal_ca.sh').read_text()
        self.assertIn(f"leaf edge-client URI:{CONFIG['identity']['allowed_peer']}", script)
        # identity-ca.pem is labouffe's CA from configure; the VM CA must never overwrite it.
        commands = '\n'.join(line for line in script.splitlines() if not line.lstrip().startswith('#'))
        self.assertNotRegex(commands, r'identity-ca|identity-server|identity-trust|identity-signing|keytool')

    def test_database_password_is_readable_by_the_postgres_user_only(self):
        self.assertEqual(stack.PRIVATE_OWNER['database_password'], (stack.POSTGRES_UID, 0o400))

    def test_every_database_owner_is_the_alpine_postgres_uid(self):
        # 5 December 2026: the Alpine PostGIS image runs postgres as uid 70; the Debian uid 999 left the database unable
        # to read its TLS key on the VM (FATAL: could not load server certificate file ... Permission denied).
        root = stack.ROOT
        base = [line for line in (root/'deploy/Dockerfile.postgis').read_text().splitlines() if line.startswith('FROM ')][-1]
        self.assertRegex(base, r'^FROM docker\.io/library/postgres:[0-9.]+-alpine')
        self.assertEqual(stack.POSTGRES_UID, 70)
        self.assertIn(f'place {stack.POSTGRES_UID} /database database-server.pem database-server-key.pem',
                      (root/'deploy/install-secrets.sh').read_text())
        self.assertIn(f'chown {stack.POSTGRES_UID}:0 "$ROOT/database_password"',
                      (root/'scripts/deploy/vault_secrets.sh').read_text())


class Drift(unittest.TestCase):
    def test_missing_stale_and_extra_paths_are_reported_by_name(self):
        expected = {'/a': (0, 0o600, 'x'), '/b': (0, 0o600, 'y'), '/c': (999, 0o400, 'z')}
        actual = {'/a': (0, 0o600, 'x'), '/b': (0, 0o600, 'stale'), '/d': (0, 0o600, 'q')}
        self.assertEqual(stack.differences(expected, actual), ['/b', '/c', '/d'])
        self.assertEqual(stack.differences(expected, dict(expected)), [])


if __name__ == '__main__':
    unittest.main()

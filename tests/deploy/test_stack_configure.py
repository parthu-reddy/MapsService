"""Phase 4 configuration in scripts/deploy/stack.py: secrets generated once, certificates, compose.env coverage, the
exact set of private files sent, and drift detection. Uses real openssl/keytool in a temporary directory; no host."""
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import stack  # noqa: E402

CONFIG = stack.load_config()
IMAGES = {name: f'ref-{name.lower()}' for name in
          ('MAPS_APP_IMAGE', 'MAPS_GATEWAY_IMAGE', 'MAPS_LOCAL_IDENTITY_IMAGE', 'MAPS_POSTGIS_IMAGE', 'MAPS_PROXY_IMAGE',
           'MAPS_LOCAL_IDENTITY_CACHE_IMAGE')}
STATE = {name: f'{name}-value' for name in stack.SECRET_NAMES}


class Secrets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        private = Path(cls.dir.name)/'private'
        cls.patches = [mock.patch.object(stack, 'PRIVATE', private), mock.patch.object(stack, 'STATE', private/'state.json')]
        for patcher in cls.patches:
            patcher.start()
        cls.first, cls.generated = stack.secrets_state(CONFIG)
        cls.private = private

    @classmethod
    def tearDownClass(cls):
        for patcher in cls.patches:
            patcher.stop()
        cls.dir.cleanup()

    def test_secrets_are_generated_once_then_reused_byte_for_byte(self):
        self.assertTrue(self.generated)
        before = {p.name: p.read_bytes() for p in self.private.iterdir()}
        state, generated = stack.secrets_state(CONFIG)
        self.assertFalse(generated)
        self.assertEqual(state, self.first)
        self.assertEqual({p.name: p.read_bytes() for p in self.private.iterdir()}, before)

    def test_every_private_file_is_owner_only(self):
        self.assertEqual(self.private.stat().st_mode & 0o777, 0o700)
        self.assertEqual({p.name for p in self.private.iterdir() if p.stat().st_mode & 0o077}, set())

    def test_certificates_chain_to_the_ca_and_last_the_configured_days(self):
        for name in (*stack.LEAVES, *stack.STORES):
            verified = subprocess.run(['openssl', 'verify', '-CAfile', str(self.private/'ca.pem'), str(self.private/f'{name}.pem')],
                                      capture_output=True)
            self.assertEqual(verified.returncode, 0, name)
            self.assertIn(stack.certificate_days_left(self.private/f'{name}.pem'), (CONFIG['certificate_days'] - 1, CONFIG['certificate_days']))

    def test_subject_alternative_names_match_what_the_services_expect(self):
        for name, san in {**stack.LEAVES, **stack.STORES}.items():
            text = subprocess.run(['openssl', 'x509', '-noout', '-ext', 'subjectAltName', '-in', str(self.private/f'{name}.pem')],
                                  capture_output=True, text=True, check=True).stdout
            for part in san.split(','):
                self.assertIn(part.replace('URI:', 'URI:').replace('DNS:', 'DNS:'), text, name)

    def test_every_sent_private_file_exists_and_no_ca_key_is_sent(self):
        files = {name for name in stack.SENT_PRIVATE}
        self.assertNotIn('ca-key.pem', files)
        generated_in_memory = {'java-adapter.json', 'relay-dsn', 'database_password'}
        self.assertEqual({n for n in files - generated_in_memory if not (self.private/n).is_file()}, set())


class Contracts(unittest.TestCase):
    def test_sent_private_files_are_exactly_what_install_secrets_places(self):
        script = (ROOT/'deploy/install-secrets.sh').read_text().replace('\\\n', ' ')
        placed = set()
        for line in script.splitlines():
            match = re.match(r'\s*place \S+ /\S+ (.+)', line)
            if match:
                placed |= set(match.group(1).split())
        optional = {'areas-config.json', 'areas-dsn', 'routing-config.json', 'routing-dsn', 'routing-source-manifest.json',
                    'release-admin-config.json', 'release-admin-dsn', 'terrain/config.json', 'terrain/manifest.json', 'terrain/raster.f32'}
        self.assertEqual(set(stack.SENT_PRIVATE) - {'database_password'}, placed - optional)

    def test_environment_supplies_every_required_variable_and_nothing_unknown(self):
        env = dict(line.split('=', 1) for line in stack.environment(STATE, CONFIG, IMAGES).splitlines())
        required = stack.required_variables()
        self.assertEqual([n for n, needed in required.items() if needed and not env.get(n)], [])
        self.assertEqual(set(env) - set(required), set())
        self.assertEqual(env['MAPS_PROXY_HTTPS_BIND'], f"127.0.0.1:{CONFIG['tunnel_port']}")
        self.assertTrue(env['MAPS_PROXY_HTTP_BIND'].startswith('127.0.0.1:'))

    def test_tunnel_origin_and_https_needs_the_users_hostname(self):
        self.assertEqual(stack.origin(CONFIG), f"https://localhost:{CONFIG['tunnel_port']}")
        adapter = json.loads(stack.adapter(STATE, CONFIG))
        self.assertEqual(adapter['public_origin'], stack.origin(CONFIG))
        with self.assertRaisesRegex(stack.CheckFailed, 'H5'):
            stack.origin({**CONFIG, 'access_mode': 'https'})

    def test_database_password_is_readable_by_the_postgres_user_only(self):
        self.assertEqual(stack.PRIVATE_OWNER['database_password'], (999, 0o400))


class Drift(unittest.TestCase):
    def test_missing_stale_and_extra_paths_are_reported_by_name(self):
        expected = {'/a': (0, 0o600, 'x'), '/b': (0, 0o600, 'y'), '/c': (999, 0o400, 'z')}
        actual = {'/a': (0, 0o600, 'x'), '/b': (0, 0o644, 'y'), '/d': (0, 0o600, 'q')}
        self.assertEqual(stack.differences(expected, actual), ['/b', '/c', '/d'])
        self.assertEqual(stack.differences(expected, dict(expected)), [])


if __name__ == '__main__':
    unittest.main()

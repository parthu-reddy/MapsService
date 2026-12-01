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
IMAGES = {name: f'ref-{name.lower()}' for name in
          ('MAPS_APP_IMAGE', 'MAPS_GATEWAY_IMAGE', 'MAPS_LOCAL_IDENTITY_IMAGE', 'MAPS_POSTGIS_IMAGE', 'MAPS_PROXY_IMAGE',
           'MAPS_LOCAL_IDENTITY_CACHE_IMAGE')}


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

    def test_environment_separates_public_config_from_vault_values(self):
        env = dict(line.split('=', 1) for line in stack.environment(None, CONFIG, IMAGES).splitlines())
        required = stack.required_variables()
        self.assertEqual([n for n, needed in required.items() if needed and n not in stack.SECRET_ENV and not env.get(n)], [])
        self.assertEqual(set(env) - set(required), set())
        self.assertFalse(stack.SECRET_ENV & set(env))
        self.assertEqual(env['MAPS_PROXY_HTTPS_BIND'], '0.0.0.0:443')
        self.assertEqual(env['MAPS_PROXY_HTTP_BIND'], '0.0.0.0:80')
        self.assertEqual(env['MAPS_CLOUDFLARE_RANGES'].split(), CONFIG['cloudflare_ipv4'])

    def test_public_origin_is_the_canonical_hostname(self):
        self.assertEqual(stack.origin(CONFIG), 'https://maps.labouffe.in')
        adapter = json.loads(stack.adapter(None, CONFIG))
        self.assertEqual(adapter['public_origin'], stack.origin(CONFIG))
        tunnel = {**CONFIG, 'access_mode': 'tunnel'}
        self.assertEqual(stack.origin(tunnel), f"https://localhost:{CONFIG['tunnel_port']}")

    def test_database_password_is_readable_by_the_postgres_user_only(self):
        self.assertEqual(stack.PRIVATE_OWNER['database_password'], (999, 0o400))


class Drift(unittest.TestCase):
    def test_missing_stale_and_extra_paths_are_reported_by_name(self):
        expected = {'/a': (0, 0o600, 'x'), '/b': (0, 0o600, 'y'), '/c': (999, 0o400, 'z')}
        actual = {'/a': (0, 0o600, 'x'), '/b': (0, 0o600, 'stale'), '/d': (0, 0o600, 'q')}
        self.assertEqual(stack.differences(expected, actual), ['/b', '/c', '/d'])
        self.assertEqual(stack.differences(expected, dict(expected)), [])


if __name__ == '__main__':
    unittest.main()

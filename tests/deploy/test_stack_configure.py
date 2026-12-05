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
        # The map-data profile runs pinned images; its database password reaches only the VM's secrets.env.
        for variable in ('MAPS_PUBLIC_IMAGE', 'MAPS_ASSETS_IMAGE', 'MAPS_MARTIN_IMAGE'):
            self.assertEqual(env[variable], IMAGES[variable])
        self.assertNotIn('MAPS_MARTIN_DSN', env)
        self.assertIn('MAPS_MARTIN_DSN=postgres://martin_runtime:%s@database:5432/maps?sslmode=require',
                      (ROOT/'scripts/deploy/vault_secrets.sh').read_text())

    def test_public_origin_is_the_canonical_hostname(self):
        self.assertEqual(stack.origin(CONFIG), 'https://maps.labouffe.in')
        adapter = json.loads(stack.adapter(None, CONFIG))
        self.assertEqual(adapter['public_origin'], stack.origin(CONFIG))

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

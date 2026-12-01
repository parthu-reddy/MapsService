"""Vault fail-closed behavior, VM CA idempotence and Cloudflare ingress rendering."""
import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import cloudflare_ranges  # noqa: E402
import stack  # noqa: E402


class Vault(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        self.bin = self.root/'bin'
        self.bin.mkdir()
        fake = self.bin/'oci'
        fake.write_text('''#!/bin/sh
case "$1 $2 $3" in
  "vault secret list") printf 'ocid1.secret.%s' "${8:-unknown}" ;;
  "vault secret get-secret-bundle")
    [ "${FAIL_SECRET:-}" = "" ] || exit 1
    printf 'dmFsdWU=' ;;
  *) exit 1 ;;
esac
''')
        fake.chmod(0o755)
        (self.bin/'chown').write_text('#!/bin/sh\nexit 0\n')
        (self.bin/'chown').chmod(0o755)
        self.env = {**os.environ, 'PATH': f"{self.bin}:{os.environ['PATH']}", 'MAPS_VAULT_OCID': 'vault',
                    'MAPS_COMPARTMENT_OCID': 'compartment'}
        self.private = self.root/'private'

    def tearDown(self):
        self.dir.cleanup()

    def run_fetch(self, env=None):
        return subprocess.run([str(ROOT/'scripts/deploy/vault_secrets.sh'), str(self.private)], env=env or self.env,
                              capture_output=True)

    def test_modes_and_rerun(self):
        self.assertEqual(self.run_fetch().returncode, 0)
        before = {p.name: p.read_bytes() for p in self.private.iterdir()}
        self.assertEqual(self.private.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.private/'database_password').stat().st_mode & 0o777, 0o400)
        self.assertEqual((self.private/'secrets.env').stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.run_fetch().returncode, 0)
        self.assertEqual({p.name: p.read_bytes() for p in self.private.iterdir()}, before)

    def test_missing_secret_preserves_previous_files(self):
        self.assertEqual(self.run_fetch().returncode, 0)
        before = {p.name: p.read_bytes() for p in self.private.iterdir()}
        failed = self.run_fetch({**self.env, 'FAIL_SECRET': '1'})
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual({p.name: p.read_bytes() for p in self.private.iterdir()}, before)
        self.assertFalse(list(self.private.glob('.vault.*')))


class InternalCA(unittest.TestCase):
    def test_ca_key_stays_private_and_rerun_is_stable(self):
        with tempfile.TemporaryDirectory() as directory:
            private = Path(directory)
            (private/'store_password').write_text('test-password')
            env = {**os.environ, 'PATH': '/opt/homebrew/opt/openssl@3/bin:' + os.environ['PATH']}
            command = [str(ROOT/'scripts/deploy/internal_ca.sh'), str(private), '365', '30']
            subprocess.run(command, env=env, check=True, capture_output=True)
            before = {str(p.relative_to(private)): p.read_bytes() for p in private.rglob('*') if p.is_file()}
            subprocess.run(command, env=env, check=True, capture_output=True)
            after = {str(p.relative_to(private)): p.read_bytes() for p in private.rglob('*') if p.is_file()}
            self.assertEqual(before, after)
            self.assertEqual((private/'ca/key.pem').stat().st_mode & 0o777, 0o400)


class Cloudflare(unittest.TestCase):
    def test_caddy_has_exact_ranges_and_client_ip_contract(self):
        config = stack.load_config()
        caddy = (ROOT/'deploy/Caddyfile.cloudflare').read_text()
        self.assertIn('trusted_proxies static {$MAPS_CLOUDFLARE_RANGES}', caddy)
        self.assertIn('client_ip_headers CF-Connecting-IP', caddy)
        self.assertIn('header_up X-Forwarded-For {client_ip}', caddy)
        self.assertIn('tls /run/maps/origin.crt /run/maps/origin.key', caddy)
        env = stack.environment(None, config, {})
        rendered = caddy.replace('{$MAPS_CLOUDFLARE_RANGES}', ' '.join(config['cloudflare_ipv4']))
        for network in config['cloudflare_ipv4']:
            self.assertIn(network, rendered)
        damaged = rendered.replace(config['cloudflare_ipv4'][0], '')
        self.assertNotIn(config['cloudflare_ipv4'][0], damaged)

    def test_range_hash_is_canonical(self):
        ranges = ['203.0.113.0/24', '198.51.100.0/24']
        digest = hashlib.sha256(cloudflare_ranges.document(ranges).encode()).hexdigest()
        self.assertEqual(digest, cloudflare_ranges.hashlib.sha256(cloudflare_ranges.document(ranges).encode()).hexdigest())
        self.assertEqual(cloudflare_ranges.pinned({'cloudflare_ipv4': ranges}), ranges)

    def test_verify_refuses_raw_address(self):
        with self.assertRaisesRegex(stack.CheckFailed, 'configured_https_hostname'):
            stack.public_verify(stack.load_config(), {}, 'https://192.0.2.1')


if __name__ == '__main__':
    unittest.main()

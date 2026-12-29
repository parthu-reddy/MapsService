"""Vault fail-closed behavior, VM CA lifecycle, Cloudflare ingress rendering, origin certificate checks and the public
verify. Nothing here contacts a host: OCI is a fake binary, the CA runs on scratch directories and network calls are
replaced."""
import base64
import hashlib
import http.client
import json
import os
import re
import socket
import struct
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from email.message import Message
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
sys.path.insert(0, str(ROOT/'tests/deploy'))
from local_site import LocalSite  # noqa: E402
import caddy_contract  # noqa: E402
import cloudflare_ranges  # noqa: E402
import host_setup  # noqa: E402
import origin_certificate  # noqa: E402
import stack  # noqa: E402

HEX = 'ab' * 32
RELAY_BYTES = bytes(range(32))


def openssl3():
    """The directory of an OpenSSL 3 binary, as the VM runs: Homebrew's openssl@3 on macOS, whose system openssl is
    LibreSSL, otherwise the first one on PATH (the Linux CI runner). None when there is none."""
    for directory in ('/opt/homebrew/opt/openssl@3/bin', *os.environ.get('PATH', '').split(os.pathsep)):
        candidate = Path(directory or '.', 'openssl')
        if directory and candidate.is_file() and os.access(candidate, os.X_OK):
            if subprocess.run([str(candidate), 'version'], capture_output=True, text=True).stdout.startswith('OpenSSL 3.'):
                return directory
    return None


OPENSSL = openssl3()
NO_OPENSSL3 = 'these tests need OpenSSL 3, as the VM runs; on macOS install Homebrew openssl@3'


AREAS_RELEASE = 'ae97d9b4-0c04-563a-80b4-0577c8c7e061'


def b64(text):
    return base64.b64encode(text.encode()).decode()


class Vault(unittest.TestCase):
    """vault_secrets.sh against a fake `oci`. Behaviour is selected through the fake's environment:
    PASSWORD_VALUE / RELAY_VALUE: the decoded Vault content; FAIL_SECRET: bundle fetch fails;
    ABSENT: names that `secret list` reports as None until `create-base64` records them in $STATE."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        self.bin = self.root/'bin'
        self.bin.mkdir()
        fake = self.bin/'oci'
        fake.write_text(r'''#!/bin/bash
name=""; secret=""; content=""
args=("$@")
for ((i=0; i<${#args[@]}; i++)); do
  case "${args[$i]}" in
    --name|--secret-name) name="${args[$((i+1))]}" ;;
    --secret-id) secret="${args[$((i+1))]}" ;;
    --secret-content-content) content="${args[$((i+1))]}" ;;
  esac
done
case "$1 $2 $3" in
  "vault secret list")
    if [[ " $ABSENT " == *" $name "* ]] && ! grep -qx "$name" "$STATE" 2>/dev/null; then echo None; else printf 'ocid1.vaultsecret.oc1.ap-hyderabad-1.%s' "$name"; fi ;;
  "vault secret create-base64")
    printf '%s\n' "$name" >> "$STATE"; printf '%s' "$content" > "$STATE.$name"; echo ocid1.vaultsecret.oc1.ap-hyderabad-1.new ;;
  "secrets secret-bundle get")
    [ -z "${FAIL_SECRET:-}" ] || exit 1
    short=${secret#ocid1.vaultsecret.oc1.ap-hyderabad-1.}
    printf '%s\n' "$short" >> "$STATE.fetched"
    if [ -n "${BARRIER:-}" ]; then  # hold each fetch until four are in flight (or 2 s), then note how many there are
      : > "$BARRIER/$short"
      for ((n=0; n<40; n++)); do [ "$(ls "$BARRIER" | wc -l)" -ge 4 ] && break; sleep 0.05; done
      sleep 0.3; echo $(ls "$BARRIER" | wc -l) >> "$STATE.inflight"; rm "$BARRIER/$short"
    fi
    if [ "$short" = "${BROKEN:-}" ]; then
      case "$BREAK" in fail) exit 7 ;; empty) echo null ;; format) printf 'x' | base64 ;; esac
      exit 0
    fi
    if [ -n "${BROKEN:-}" ]; then  # a slow job notes its end, and whether the stage it feeds was still there
      sleep 0.5; [ -n "$(ls -d "$ROOT_UNDER_TEST"/.vault.* 2>/dev/null)" ] && echo "$short" >> "$STATE.finished"
    fi
    if [ -f "$STATE.$short" ]; then cat "$STATE.$short"
    elif [ "$short" = maps-relay-aes-key ]; then printf '%s' "$RELAY_VALUE" | base64
    elif [ "$short" = maps-security-journal-key ]; then printf 'am91cm5hbA=='
    else printf '%s' "$PASSWORD_VALUE" | base64; fi ;;
  *) exit 1 ;;
esac
''')
        fake.chmod(0o755)
        (self.bin/'chown').write_text('#!/bin/sh\nprintf "%s\\n" "$*" >> "$CHOWN_LOG"\n')
        (self.bin/'chown').chmod(0o755)
        self.env = {**os.environ, 'PATH': f"{self.bin}:{OPENSSL}:{os.environ['PATH']}", 'MAPS_VAULT_OCID': 'vault',
                    'MAPS_COMPARTMENT_OCID': 'compartment', 'MAPS_KEY_OCID': 'key', 'STATE': str(self.root/'created'),
                    'PASSWORD_VALUE': HEX, 'RELAY_VALUE': base64.b64encode(RELAY_BYTES).decode(), 'ABSENT': '', 'CHOWN_LOG': str(self.root/'chown.log'),
                    'MAPS_AREAS_COVERAGE_RELEASE': AREAS_RELEASE, 'MAPS_AREAS_COVERAGE_KIND': 'admitted',
                    'ROOT_UNDER_TEST': str(self.root/'private')}
        self.private = self.root/'private'

    def tearDown(self):
        self.dir.cleanup()

    def run_fetch(self, **env):
        return subprocess.run([str(ROOT/'scripts/deploy/vault_secrets.sh'), str(self.private)], env={**self.env, **env},
                              capture_output=True, text=True)

    def files(self):
        return {p.name: p.read_bytes() for p in self.private.iterdir()}

    def relay_key(self):
        return (self.private/'relay-aes-key').read_text()

    def test_modes_and_rerun(self):
        self.assertEqual(self.run_fetch().returncode, 0)
        before = self.files()
        self.assertEqual(self.private.stat().st_mode & 0o777, 0o700)
        self.assertEqual((self.private/'database_password').stat().st_mode & 0o777, 0o400)
        self.assertEqual((self.private/'secrets.env').stat().st_mode & 0o777, 0o600)
        self.assertEqual(base64.urlsafe_b64decode(self.relay_key() + '='), RELAY_BYTES)
        (self.root/'chown.log').write_text('')
        self.assertEqual(self.run_fetch().returncode, 0)
        self.assertEqual(self.files(), before)
        # An unchanged value is not moved, yet the installed file still gets the database image's postgres owner.
        self.assertIn(f"70:0 {self.private/'database_password'}", (self.root/'chown.log').read_text().splitlines())

    def test_every_relay_key_encoding_becomes_unpadded_base64url(self):
        standard = base64.b64encode(RELAY_BYTES).decode()
        url = base64.urlsafe_b64encode(RELAY_BYTES).decode()
        for value in (standard, standard.rstrip('='), url, url.rstrip('=')):
            with self.subTest(value=value):
                self.assertEqual(self.run_fetch(RELAY_VALUE=value).returncode, 0)
                self.assertEqual(self.relay_key(), url.rstrip('='))
        # A key whose standard encoding uses + and / in its 43 significant characters.
        awkward = bytes([0xfb, 0xff, 0xbf] * 10 + [0xfb, 0xff])
        for value in (base64.b64encode(awkward).decode().rstrip('='), base64.b64encode(awkward).decode()):
            with self.subTest(value=value):
                self.assertEqual(self.run_fetch(RELAY_VALUE=value).returncode, 0)
                self.assertEqual(self.relay_key(), base64.urlsafe_b64encode(awkward).decode().rstrip('='))

    def test_bad_relay_key_and_password_formats_are_refused_without_touching_files(self):
        self.assertEqual(self.run_fetch().returncode, 0)
        before = self.files()
        cases = {'invalid_relay_key_length': {'RELAY_VALUE': base64.b64encode(RELAY_BYTES[:31]).decode()},
                 'invalid_relay_key_encoding': {'RELAY_VALUE': 'not base64 at all!'},
                 'bad secret format: store_password': {'PASSWORD_VALUE': 'value'}}
        cases['bad secret format: store_password ' + 'upper'] = {'PASSWORD_VALUE': HEX.upper()}
        cases['bad secret format: store_password ' + 'quote'] = {'PASSWORD_VALUE': "ab'" + 'a' * 61}
        for message, env in cases.items():
            with self.subTest(message):
                failed = self.run_fetch(**env)
                self.assertNotEqual(failed.returncode, 0)
                self.assertIn(message.rsplit(' ', 1)[0] if message.endswith(('upper', 'quote')) else message, failed.stderr)
                self.assertEqual(self.files(), before)
                self.assertFalse(list(self.private.glob('.vault.*')))

    def test_values_are_fetched_four_at_a_time(self):
        (self.root/'barrier').mkdir()
        result = self.run_fetch(BARRIER=str(self.root/'barrier'))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len((self.root/'created.fetched').read_text().split()), 8)
        self.assertEqual(max(map(int, (self.root/'created.inflight').read_text().split())), 4)

    def test_one_failing_value_fails_the_run_after_the_others_finish_and_moves_nothing(self):
        self.assertEqual(self.run_fetch().returncode, 0)
        before = self.files()
        cases = [(name, how, message) for name, file in (('maps-store-password', 'store_password'),
                                                         ('maps-client-key-secret', 'client_key_secret'),
                                                         ('maps-areas-password', 'areas_password'))
                 for how, message in (('fail', ''), ('empty', f'empty secret: {file}'), ('format', f'bad secret format: {file}'))]
        cases.append(('maps-security-journal-key', 'fail', ''))
        for name, how, message in cases:
            with self.subTest(name=name, how=how):
                (self.root/'created.finished').write_text('')
                (self.root/'created.fetched').write_text('')
                # Another password, so anything moved into place would show. Output goes to a file, not a pipe: a pipe would
                # make this wait for a job the script had abandoned.
                with (self.root/'stderr').open('w') as stderr:
                    code = subprocess.run([str(ROOT/'scripts/deploy/vault_secrets.sh'), str(self.private)], stderr=stderr,
                                          env={**self.env, 'PASSWORD_VALUE': 'f' * 64, 'BROKEN': name, 'BREAK': how}).returncode
                finished = (self.root/'created.finished').read_text().split()
                fetched = (self.root/'created.fetched').read_text().split()
                self.assertEqual(code, 7 if how == 'fail' else 1)
                self.assertIn(message, (self.root/'stderr').read_text())
                self.assertEqual(sorted(finished), sorted(set(fetched) - {name}))
                self.assertEqual(self.files(), before)
                self.assertFalse(list(self.private.glob('.vault.*')))

    def test_a_signal_removes_the_stage_only_after_every_fetch_job_has_ended(self):
        process = subprocess.Popen([str(ROOT/'scripts/deploy/vault_secrets.sh'), str(self.private)], stderr=subprocess.DEVNULL,
                                   env={**self.env, 'BROKEN': 'none'})  # every fetch takes 0.5 s and notes its end
        fetched, deadline = self.root/'created.fetched', time.monotonic() + 10
        while not (fetched.exists() and len(fetched.read_text().split()) == 4) and time.monotonic() < deadline:
            time.sleep(0.01)
        process.terminate()
        self.assertNotEqual(process.wait(10), 0)
        self.assertEqual(sorted((self.root/'created.finished').read_text().split()), sorted(fetched.read_text().split()))
        self.assertFalse(list(self.private.glob('.vault.*')))

    def test_a_check_names_what_a_run_would_replace_and_changes_nothing(self):
        self.assertEqual(self.run_fetch().returncode, 0)
        before = self.files()
        same = self.run_fetch(MAPS_SECRETS_CHECK='1')
        self.assertEqual((same.returncode, same.stdout), (0, ''))
        key = self.run_fetch(MAPS_SECRETS_CHECK='1', RELAY_VALUE=base64.b64encode(RELAY_BYTES[::-1]).decode())
        self.assertEqual((key.returncode, key.stdout), (0, 'differs:relay-aes-key\n'))
        passwords = self.run_fetch(MAPS_SECRETS_CHECK='1', PASSWORD_VALUE='f' * 64)
        self.assertEqual(passwords.returncode, 0)
        self.assertEqual({line.removeprefix('differs:') for line in passwords.stdout.split()},
                         {'store_password', 'database_password', 'relay_password', 'client_key_secret', 'martin_password',
                          'areas_password', 'relay-dsn', 'areas-dsn', 'secrets.env'})
        self.assertNotIn('f' * 64, passwords.stdout + passwords.stderr)
        self.assertEqual(self.files(), before)
        (self.private/'secrets.env').unlink()
        self.assertEqual(self.run_fetch(MAPS_SECRETS_CHECK='1').stdout, 'differs:secrets.env\n')

    def test_a_check_fails_on_an_absent_or_unreadable_value_and_creates_none(self):
        self.assertEqual(self.run_fetch().returncode, 0)
        absent = self.run_fetch(MAPS_SECRETS_CHECK='1', ABSENT='maps-client-key-secret')
        self.assertNotEqual(absent.returncode, 0)
        self.assertIn('absent secret: maps-client-key-secret', absent.stderr)
        self.assertFalse((self.root/'created').exists())
        self.assertNotEqual(self.run_fetch(MAPS_SECRETS_CHECK='1', FAIL_SECRET='1').returncode, 0)

    def test_missing_secret_preserves_previous_files(self):
        self.assertEqual(self.run_fetch().returncode, 0)
        before = self.files()
        failed = self.run_fetch(FAIL_SECRET='1')
        self.assertNotEqual(failed.returncode, 0)
        self.assertEqual(self.files(), before)
        self.assertFalse(list(self.private.glob('.vault.*')))

    def test_absent_secrets_are_created_on_the_vm_then_fetched(self):
        absent = 'maps-client-key-secret maps-relay-aes-key'
        result = self.run_fetch(ABSENT=absent)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root/'created').read_text().split(), absent.split())
        self.assertRegex((self.private/'client_key_secret').read_text(), r'^[0-9a-f]{64}$')
        self.assertNotEqual((self.private/'client_key_secret').read_text(), HEX)
        # A new relay key is stored in Vault already in the contract form.
        stored = base64.b64decode((self.root/'created.maps-relay-aes-key').read_text()).decode()
        self.assertRegex(stored, r'^[A-Za-z0-9_-]{43}$')
        self.assertEqual(self.relay_key(), stored)

    def test_no_stand_in_identity_secret_is_fetched_or_exported(self):
        # Phase 10: the Maps server signs in through labouffe, so the stand-in's database, HMAC and auction secrets
        # are neither fetched from Vault nor written to secrets.env.
        self.assertEqual(self.run_fetch().returncode, 0)
        fetched = set((self.root/'created.fetched').read_text().split())
        self.assertEqual(fetched, {'maps-store-password', 'maps-database-password', 'maps-relay-password', 'maps-client-key-secret',
                                   'maps-martin-password', 'maps-areas-password', 'maps-relay-aes-key', 'maps-security-journal-key'})
        names = {p.name for p in self.private.iterdir()}
        self.assertFalse(names & {'identity_db_password', 'hmac_secret', 'auction_secret'})
        exported = {line.split('=', 1)[0] for line in (self.private/'secrets.env').read_text().splitlines()}
        self.assertEqual(exported, {'MAPS_GATEWAY_TLS_KEY_STORE_PASSWORD', 'MAPS_GATEWAY_CLIENT_KEY_SECRET', 'MAPS_MARTIN_DSN'})
        self.assertEqual(exported, stack.SECRET_ENV)

    def test_areas_dsn_and_config_name_the_coverage_release(self):
        self.assertEqual(self.run_fetch().returncode, 0)
        self.assertEqual((self.private/'areas-dsn').read_text(),
                         f'postgres://areas_runtime:{HEX}@database:5432/maps?sslmode=verify-full&sslrootcert=/run/maps/database-ca.pem')
        self.assertEqual(json.loads((self.private/'areas-config.json').read_text()),
                         dict(version=1, mode='admitted', database_file='/run/maps/areas-dsn', coverage_release=AREAS_RELEASE))
        for name in ('areas-dsn', 'areas-config.json', 'areas_password'):
            self.assertEqual((self.private/name).stat().st_mode & 0o777, 0o600, name)
        before = self.files()
        for env, message in ((dict(MAPS_AREAS_COVERAGE_RELEASE=AREAS_RELEASE + "'"), 'invalid_areas_coverage_release'),
                             (dict(MAPS_AREAS_COVERAGE_RELEASE=AREAS_RELEASE.upper()), 'invalid_areas_coverage_release'),
                             (dict(MAPS_AREAS_COVERAGE_KIND='production'), 'invalid_areas_coverage_kind')):
            with self.subTest(env=env):
                failed = self.run_fetch(**env)
                self.assertNotEqual(failed.returncode, 0)
                self.assertIn(message, failed.stderr)
                self.assertEqual(self.files(), before)

    def test_initial_lookup_lists_all_pages(self):
        script = (ROOT/'scripts/deploy/vault_secrets.sh').read_text()
        lists = [line for line in script.splitlines() if 'oci vault secret list' in line]
        self.assertEqual(len(lists), 2)
        self.assertTrue(all('--all' in line for line in lists))


class InternalCA(unittest.TestCase):
    ENV = {**os.environ, 'PATH': f"{OPENSSL}:{os.environ['PATH']}"}
    LEAVES = ('edge-client', 'edge-server', 'database-server', 'gateway-client')

    def setUp(self):
        self.assertTrue(OPENSSL, NO_OPENSSL3)
        self.dir = tempfile.TemporaryDirectory()
        self.private = Path(self.dir.name)
        (self.private/'store_password').write_text('test-password')

    def tearDown(self):
        self.dir.cleanup()

    def run_ca(self, days=365, renew=30, ca_days=3650, check=True, env=None):
        return subprocess.run([str(ROOT/'scripts/deploy/internal_ca.sh'), str(self.private), str(days), str(renew), str(ca_days)],
                              env=env or self.ENV, check=check, capture_output=True, text=True)

    def snapshot(self):
        return {str(p.relative_to(self.private)): p.read_bytes() for p in self.private.rglob('*') if p.is_file()}

    def end(self, name):
        return subprocess.run([f'{OPENSSL}/openssl', 'x509', '-noout', '-enddate', '-in', str(self.private/name)],
                              capture_output=True, text=True, check=True).stdout

    def verified(self):
        return all(subprocess.run([f'{OPENSSL}/openssl', 'verify', '-CAfile', str(self.private/'ca.pem'),
                                   str(self.private/f'{leaf}.pem')], capture_output=True).returncode == 0 for leaf in self.LEAVES)

    def test_ca_key_stays_private_and_rerun_is_stable(self):
        self.run_ca()
        before = self.snapshot()
        self.assertEqual(self.run_ca().stdout, '')
        self.assertEqual(self.snapshot(), before)
        self.assertEqual((self.private/'ca/key.pem').stat().st_mode & 0o777, 0o400)
        self.assertTrue(self.verified())

    def test_ca_outlives_its_leaves(self):
        self.run_ca()
        import datetime
        parse = lambda text: datetime.datetime.strptime(text.strip().split('=', 1)[1], '%b %d %H:%M:%S %Y %Z')
        self.assertGreater(parse(self.end('ca.pem')) - parse(self.end('edge-server.pem')), datetime.timedelta(days=3000))
        self.assertNotEqual(self.run_ca(ca_days=380, check=False).returncode, 0)  # must exceed leaf days plus renew

    def test_ca_near_expiry_is_rotated_and_every_leaf_reissued(self):
        self.run_ca(days=10, renew=1, ca_days=20)
        old_ca, old_key = (self.private/'ca.pem').read_bytes(), (self.private/'ca/key.pem').read_bytes()
        old_store = (self.private/'gateway-client.p12').read_bytes()
        self.assertEqual(self.run_ca().stdout.strip(), 'renewed')  # 20-day CA cannot cover a 365+30 day leaf
        self.assertNotEqual((self.private/'ca.pem').read_bytes(), old_ca)
        self.assertNotEqual((self.private/'ca/key.pem').read_bytes(), old_key)
        self.assertNotEqual((self.private/'gateway-client.p12').read_bytes(), old_store)
        self.assertTrue(self.verified())
        for copy in ('gateway-ca', 'edge-ca', 'database-ca'):
            self.assertEqual((self.private/f'{copy}.pem').read_bytes(), (self.private/'ca.pem').read_bytes())

    def test_a_check_says_when_a_run_would_issue_and_changes_nothing(self):
        def check(**days):
            before = self.snapshot()
            answer = self.run_ca(**days, env=dict(self.ENV, MAPS_SECRETS_CHECK='1')).stdout.strip()
            self.assertEqual(self.snapshot(), before)
            return answer
        self.assertEqual(check(), 'due')  # no CA yet
        self.run_ca()
        self.assertEqual(check(), '')
        self.assertEqual(check(renew=366), 'due')  # every leaf is inside the renewal window, the CA is not
        (self.private/'edge-ca.pem').write_text('another')
        self.assertEqual(check(), 'due')

    def test_labouffe_identity_ca_is_never_touched(self):
        # identity-ca.pem is labouffe's server CA (stack.py configure); the VM CA must neither replace it nor renew
        # everything because it differs.
        (self.private/'identity-ca.pem').write_text('labouffe ca')
        self.run_ca()
        before = self.snapshot()
        self.assertEqual(self.run_ca().stdout, '')
        self.assertEqual(self.snapshot(), before)
        self.assertEqual((self.private/'identity-ca.pem').read_text(), 'labouffe ca')
        self.assertFalse([name for name in before if name.startswith('identity-') and name != 'identity-ca.pem'])

    def test_ca_certificate_without_its_key_pair_is_replaced(self):
        self.run_ca()
        (self.private/'ca.pem').unlink()
        self.assertEqual(self.run_ca().stdout.strip(), 'renewed')
        self.assertTrue(self.verified())

    def test_rotated_store_password_rebuilds_the_stores(self):
        self.run_ca()
        (self.private/'store_password').write_text('rotated-password')
        self.assertEqual(self.run_ca().stdout.strip(), 'renewed')
        for store in ('gateway-client',):
            opened = subprocess.run([f'{OPENSSL}/openssl', 'pkcs12', '-in', str(self.private/f'{store}.p12'), '-noout',
                                     '-passin', 'pass:rotated-password'], capture_output=True)
            self.assertEqual(opened.returncode, 0, store)

    def test_store_password_is_never_a_command_argument(self):
        script = (ROOT/'scripts/deploy/internal_ca.sh').read_text()
        self.assertNotRegex(script, r'-storepass|pass:\$STORE_PASSWORD')
        self.assertIn('-passout env:STORE_PASSWORD', script)


class Cloudflare(unittest.TestCase):
    CADDY = (ROOT/'deploy/Caddyfile.cloudflare').read_text()

    def test_configured_ranges_match_their_pinned_hash(self):
        config = stack.load_config()
        self.assertEqual(len(cloudflare_ranges.pinned(config)), 15)
        self.assertEqual(hashlib.sha256(''.join(f'{r}\n' for r in config['cloudflare_ipv4']).encode()).hexdigest(),
                         config['cloudflare_ipv4_sha256'])

    def test_edited_or_invalid_ranges_are_refused_by_every_consumer(self):
        config = stack.load_config()
        cases = {'cloudflare_ipv4_sha256_mismatch': [*config['cloudflare_ipv4'][:-1], '0.0.0.0/0'],
                 'cloudflare_ipv4_invalid': [*config['cloudflare_ipv4'][:-1], '172.64.0.1/13']}
        cases['cloudflare_ipv4_invalid '] = []
        for message, ranges in cases.items():
            with self.subTest(message):
                broken = {**config, 'cloudflare_ipv4': ranges}
                with self.assertRaisesRegex(ValueError, message.strip()):
                    cloudflare_ranges.pinned(broken)
                with self.assertRaisesRegex(ValueError, message.strip()):
                    stack.environment(None, broken, {})
        with mock.patch.object(host_setup, 'load_config', return_value={**config, 'cloudflare_ipv4_sha256': '0' * 64}), \
                mock.patch.object(sys, 'argv', ['host_setup.py', '--check']), \
                mock.patch.object(host_setup.remote, 'load_target') as target:
            self.assertEqual(host_setup.main(), 1)
            target.assert_not_called()

    def test_host_firewall_admits_exactly_the_pinned_ranges_on_https_ports(self):
        config = stack.load_config()
        rules = host_setup.docker_user_rules(config, cloudflare_ranges.pinned(config))
        admitted = [re.match(r'-A DOCKER-USER -s (\S+) -i enp0s6 -p tcp -m multiport --dports 80,443 -j RETURN$', r) for r in rules[2:-1]]
        self.assertTrue(all(admitted))
        self.assertEqual([m.group(1) for m in admitted], config['cloudflare_ipv4'])
        self.assertEqual(rules[-1], '-A DOCKER-USER -i enp0s6 -j DROP')

    def test_caddyfile_ingress_invariants(self):
        caddy = self.CADDY
        for directive in ('auto_https off', 'strict_sni_host on', 'trusted_proxies static {$MAPS_CLOUDFLARE_RANGES}',
                          'client_ip_headers CF-Connecting-IP', 'trusted_proxies_strict',
                          'tls /run/maps/origin.crt /run/maps/origin.key', 'header_up X-Forwarded-For {client_ip}',
                          'redir https://{$MAPS_PUBLIC_HOST}{uri} permanent', 'header X-Content-Type-Options nosniff'):
            self.assertIn(directive, caddy)
        self.assertNotIn('acme', caddy.lower())
        # API and map data are routed before the HTML fallback, and operator paths are closed before it too.
        fallback = caddy.index(' handle {\n')
        self.assertLess(caddy.index('handle @gateway'), fallback)
        self.assertLess(caddy.index('handle @closed'), fallback)
        closed = re.search(r'@closed \{\n\s+path (.+)\n', caddy).group(1).split()
        for path in stack.CLOSED_PATHS:
            self.assertTrue(any(path == p or (p.endswith('/*') and path.startswith(p[:-1])) for p in closed), path)
        gateway = re.compile(re.search(r'path_regexp (\S+)', caddy).group(1))
        for path, routed in (('/api/v1/x', True), ('/terrain/1/2/3', True), ('/assets/' + 'a' * 64 + '/x.pbf', True),
                             ('/assets/index-abc.js', False), ('/public/x', False), ('/', False)):
            self.assertEqual(bool(gateway.match(path)), routed, path)

    def test_contract_fixture_runs_the_production_client_ip_directives(self):
        fixture = caddy_contract.fixture_caddyfile('192.0.2.7/32')
        options = re.search(r'^\{\n.*?^\}\n', self.CADDY, re.S | re.M).group(0)
        self.assertTrue(fixture.startswith(options.replace('{$MAPS_CLOUDFLARE_RANGES}', '192.0.2.7/32')))
        # The block may sit inside the admission route, so its indentation is not fixed.
        self.assertRegex(fixture, r'reverse_proxy backend:8080 \{\n +header_up X-Forwarded-For \{client_ip\}\n +\}')
        with self.assertRaisesRegex(ValueError, 'lacks'):
            caddy_contract.fixture_caddyfile('x', self.CADDY.replace('reverse_proxy gateway:8080', 'reverse_proxy other:1'))
        script = caddy_contract.script('caddy@sha256:' + 'a' * 64)
        subprocess.run(['bash', '-n'], input=script.encode(), check=True)
        self.assertIn('exit $rc', script)
        # The cleanup trap keeps a failing status and turns an interrupt into a non-zero one.
        trap = script[script.index('finish() {'):script.index("trap 'finish 143' TERM") + len("trap 'finish 143' TERM")]
        trap = trap.replace('docker ', ': docker ').replace('rm -rf', ': rm -rf')
        for body, code in (('true', 0), ('false', 1), ('kill -INT $$; sleep 1', 130), ('kill -TERM $$; sleep 1', 143)):
            with self.subTest(body=body):
                probe = f'n=x; work=/nonexistent; cleanup() {{ :; }}\n{trap}\n{body}\n'
                # A suite started with `&` ignores SIGINT, its children inherit that, and bash cannot trap an ignored signal.
                done = subprocess.run(['bash', '-c', probe], capture_output=True,
                                      preexec_fn=lambda: signal.signal(signal.SIGINT, signal.SIG_DFL))
                self.assertEqual(done.returncode, code)
        for name in caddy_contract.CHECKS:
            self.assertIn(f'check {name} ', script)

    def test_https_exposure_allows_only_cloudflare_ingress_bindings(self):
        bindings = ('0.0.0.0:80->80/tcp, [::]:80->80/tcp '
                    '0.0.0.0:443->443/tcp, [::]:443->443/tcp')
        config = stack.load_config()
        with mock.patch('socket.create_connection', side_effect=OSError), \
                mock.patch.object(stack.remote, 'run', return_value=bindings):
            closed, opened, _ = stack.exposure({'host': '192.0.2.1'}, config)
            self.assertTrue(closed)
            self.assertEqual(opened, [])
        with mock.patch('socket.create_connection', side_effect=OSError), \
                mock.patch.object(stack.remote, 'run', return_value=bindings + ' 0.0.0.0:5432->5432/tcp'):
            self.assertFalse(stack.exposure({'host': '192.0.2.1'}, config)[0])


class OriginCertificate(unittest.TestCase):
    """origin_certificate.check against locally generated certificates whose issuer imitates Cloudflare's Origin CA."""
    ISSUER = '/O=CloudFlare, Inc./OU=CloudFlare Origin SSL Certificate Authority/L=San Francisco/ST=California/C=US'

    def certificate(self, san, issuer=ISSUER, days=365):
        with tempfile.TemporaryDirectory() as directory:
            key, cert = Path(directory, 'k'), Path(directory, 'c')
            subprocess.run([f'{OPENSSL}/openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', str(key),
                            '-out', str(cert), '-subj', issuer, '-days', str(days), '-addext', f'subjectAltName={san}'],
                           check=True, capture_output=True)
            return cert.read_bytes(), key.read_bytes()

    def setUp(self):
        self.assertTrue(OPENSSL, NO_OPENSSL3)
        patcher = mock.patch.object(origin_certificate, 'openssl',
                                    lambda *a, input=None: subprocess.run([f'{OPENSSL}/openssl', *a], input=input,
                                                                          capture_output=True, check=True).stdout)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_accepts_the_exact_host(self):
        origin_certificate.check(*self.certificate('DNS:maps.labouffe.in,DNS:*.maps.labouffe.in'), 'maps.labouffe.in')

    def test_refusals(self):
        good_cert, good_key = self.certificate('DNS:maps.labouffe.in')
        cases = {
            'does not name': self.certificate('DNS:maps.labouffe.in.attacker.example'),
            'does not name ': self.certificate('DNS:xmaps.labouffe.in'),
            'Cloudflare Origin CA': self.certificate('DNS:maps.labouffe.in', issuer='/O=Example/CN=cloudflare-ish'),
            'within 30 days': self.certificate('DNS:maps.labouffe.in', days=10),
            'does not match': (good_cert, self.certificate('DNS:maps.labouffe.in')[1]),
        }
        for message, (cert, key) in cases.items():
            with self.subTest(message), self.assertRaisesRegex(ValueError, message.strip()):
                origin_certificate.check(cert, key, 'maps.labouffe.in')

    def test_installed_files_are_written_under_a_private_umask(self):
        cert, key = self.certificate('DNS:maps.labouffe.in')
        with mock.patch.object(origin_certificate.remote, 'run') as run:
            origin_certificate.install({}, cert, key, 'maps.labouffe.in')
        script = run.call_args.args[1]
        self.assertLess(script.index('umask 077'), script.index('origin.key.new'))

    def test_subject_names_are_parsed_exactly(self):
        text = 'issuer=x\nX509v3 Subject Alternative Name: \n    DNS:maps.labouffe.in.evil.example, DNS:a.example\n'
        self.assertEqual(origin_certificate.subject_names(text), {'DNS:maps.labouffe.in.evil.example', 'DNS:a.example'})
        served = ('issuer=O = "CloudFlare, Inc.", OU = CloudFlare Origin SSL Certificate Authority\n'
                  'X509v3 Subject Alternative Name: \n    DNS:maps.labouffe.in\nlifetime=ok\ninstalled=served\n')
        self.assertTrue(stack.origin_checks(served, 'maps.labouffe.in'))
        for broken in (served.replace('installed=served', 'installed=stale'), served.replace('lifetime=ok', 'lifetime=short'),
                       served.replace('DNS:maps.labouffe.in', 'DNS:maps.labouffe.in.evil.example'),
                       served.replace('CloudFlare Origin', 'Example')):
            self.assertFalse(stack.origin_checks(broken, 'maps.labouffe.in'))


class FakeConnection:
    """http.client connection stand-in: answers from ROUTES by (scheme, path)."""
    ROUTES = {}

    def __init__(self, host, port, context=None, timeout=None):
        self.scheme = 'https' if port == 443 else 'http'

    def request(self, method, path, body=None, headers=None):
        self.path = path

    def getresponse(self):
        route = self.ROUTES.get((self.scheme, self.path), (404, {'content-type': 'application/json'}, b'{}'))
        if isinstance(route, Exception):
            raise route
        status, headers, body = route
        message = Message()
        for key, value in headers.items():
            message[key] = value
        response = mock.Mock(status=status, headers=message)
        response.read.return_value = body
        return response

    def close(self):
        pass


class PublicVerify(unittest.TestCase):
    HOST = 'maps.labouffe.in'
    SESSION = json.dumps({'available': True, 'authenticated': False}).encode()
    # Shaped from the live bundle (10 Dec 2026): Vite lists the lazy sign-in chunk's files in __vite__mapDeps, and the
    # minified stylesheet writes the scope without a space.
    APP = (b'const __vite__mapDeps=(i,m=__vite__mapDeps,d=(m.f||(m.f=["assets/Sheet-vLV60kkC.js",'
           b'"assets/Sheet-0-VJSSk0.css"])))=>i.map(i=>d[i]);')
    SHEET = b'(0,x.jsx)(m.div,{"data-lb-ui":``,children:"Send One-Time OTP"})'
    SHEET_CSS = (b'@font-face{font-family:Plus Jakarta Sans;font-style:normal;font-display:swap;font-weight:400;'
                 b'src:url(/assets/plus-jakarta-sans-latin-400-normal-Dhut76fR.woff2)format("woff2"),'
                 b'url(/assets/plus-jakarta-sans-latin-400-normal-BDKaGhyp.woff)format("woff")}'
                 b'@layer base{@scope([data-lb-ui]){:scope{line-height:1.5}}}')
    FONT = '/assets/plus-jakarta-sans-latin-400-normal-Dhut76fR.woff2'

    def routes(self, override=None):
        routes = {('https', '/api/v1/maps-session/session'): (200, {'content-type': 'application/json', 'cf-cache-status': 'DYNAMIC'}, self.SESSION),
                  ('https', '/'): (200, {'content-type': 'text/html'}, b'<script src="/assets/app-1.js"></script>'),
                  ('https', '/assets/app-1.js'): (200, {'content-type': 'text/javascript'}, self.APP),
                  ('https', '/assets/Sheet-vLV60kkC.js'): (200, {'content-type': 'text/javascript'}, self.SHEET),
                  ('https', '/assets/Sheet-0-VJSSk0.css'): (200, {'content-type': 'text/css'}, self.SHEET_CSS),
                  ('https', self.FONT): (200, {'content-type': 'font/woff2'}, b'wOF2\x00\x01'),
                  ('http', '/'): (301, {'location': f'https://{self.HOST}/'}, b'')}
        routes.update(override or {})
        return routes

    def verify(self, routes, phone=None, sent=True, detail=False):
        certificate = ('issuer=O = "CloudFlare, Inc.", OU = CloudFlare Origin SSL Certificate Authority\n'
                       f'X509v3 Subject Alternative Name: \n    DNS:{self.HOST}\nlifetime=ok\ninstalled=served\n')
        self.client = mock.MagicMock()
        self.client.session.return_value = {'available': True, 'authenticated': False, 'csrf': 'c'}
        self.client.mutation.return_value = (200, {'sent': sent})
        with mock.patch.object(FakeConnection, 'ROUTES', routes), \
                mock.patch.object(http.client, 'HTTPSConnection', FakeConnection), \
                mock.patch.object(http.client, 'HTTPConnection', FakeConnection), \
                mock.patch('local_identity_client.LocalIdentityClient', return_value=self.client), \
                mock.patch.object(stack, 'exposure', return_value=(True, [], [])), \
                mock.patch.object(stack.remote, 'run', return_value=certificate):
            outcome = stack.public_verify(stack.load_config(), {}, phone)
        return outcome if detail else outcome[0]

    def test_healthy_public_origin_passes_with_lowercase_headers(self):
        results = self.verify(self.routes())
        self.assertEqual([name for name, ok in results.items() if not ok], [])
        self.assertEqual(set(results), {*stack.PUBLIC_CHECKS, 'origin_strict', 'origin_closed'})

    def test_each_fault_names_its_check(self):
        faults = {
            'unknown_api_404': {('https', '/api/does-not-exist'): (200, {'content-type': 'application/json'}, b'{}')},
            'private_not_cached': {('https', '/api/v1/maps-session/session'): (200, {'content-type': 'application/json', 'cf-cache-status': 'HIT'}, self.SESSION)},
            'http_redirect': {('http', '/'): (302, {'location': f'https://{self.HOST}/'}, b'')},
            'closed:/healthz': {('https', '/healthz'): (200, {'content-type': 'text/plain'}, b'ok')},
            'web_assets': {('https', '/assets/app-1.js'): (200, {'content-type': 'text/html'}, self.APP)},
        }
        for name, override in faults.items():
            with self.subTest(name):
                results = self.verify(self.routes(override))
                self.assertEqual([n for n, ok in results.items() if not ok], [name])

    def test_the_sign_in_is_found_through_the_scripts_that_name_it(self):
        """The live page of 23 December 2026: the entry names the shell, and the shell names the sign-in and the styles."""
        script, style = {'content-type': 'text/javascript'}, {'content-type': 'text/css'}
        split = self.SHEET_CSS.index(b'@layer')
        routes = {('https', '/assets/app-1.js'): (200, script, b'm.f=["assets/Shell-a.js","assets/Shell-b.css"]'),
                  ('https', '/assets/Shell-a.js'): (200, script, b'm.f=["assets/app-1.js","assets/Sheet-vLV60kkC.js","assets/own-c.css"]'),
                  ('https', '/assets/Shell-b.css'): (200, style, self.SHEET_CSS[:split]),
                  ('https', '/assets/own-c.css'): (200, style, self.SHEET_CSS[split:])}
        self.assertEqual([n for n, ok in self.verify(self.routes(routes)).items() if not ok], [])
        routes['https', '/assets/Shell-a.js'] = (200, script, b'm.f=["assets/own-c.css"]')
        self.assertEqual([n for n, ok in self.verify(self.routes(routes)).items() if not ok], ['web_sign_in'])

    def test_each_shared_sign_in_fault_fails_only_web_sign_in(self):
        sheet, css = ('https', '/assets/Sheet-vLV60kkC.js'), ('https', '/assets/Sheet-0-VJSSk0.css')
        faults = {
            'the bundle has no lazy sign-in chunk (old inline form)': {('https', '/assets/app-1.js'): (200, {'content-type': 'text/javascript'}, b'const a=1;')},
            'the chunk names only its script': {('https', '/assets/app-1.js'): (200, {'content-type': 'text/javascript'}, b'm.f=["assets/Sheet-vLV60kkC.js"]')},
            'the chunk is missing': {sheet: (404, {'content-type': 'text/html'}, b'')},
            'the chunk is served as HTML (SPA fallback)': {sheet: (200, {'content-type': 'text/html'}, self.SHEET)},
            'the chunk lacks the shared root': {sheet: (200, {'content-type': 'text/javascript'}, b'"Send One-Time OTP"')},
            'the chunk lacks the shared copy': {sheet: (200, {'content-type': 'text/javascript'}, b'{"data-lb-ui":``,children:"Send code"}')},
            'the stylesheet is missing': {css: (404, {'content-type': 'text/html'}, b'')},
            'the reset is not scoped to the screen': {css: (200, {'content-type': 'text/css'}, self.SHEET_CSS.replace(b'@scope([data-lb-ui])', b'*'))},
            'the stylesheet links no bundled font': {css: (200, {'content-type': 'text/css'}, self.SHEET_CSS.replace(b'.woff2)', b'.ttf)'))},
            'the font is served with the wrong type': {('https', self.FONT): (200, {'content-type': 'application/octet-stream'}, b'wOF2\x00\x01')},
            'the font is missing': {('https', self.FONT): (404, {'content-type': 'font/woff2'}, b'wOF2\x00\x01')},
            'the font is not woff2': {('https', self.FONT): (200, {'content-type': 'font/woff2'}, b'<!doctype html>')},
        }
        for name, override in faults.items():
            with self.subTest(name):
                results = self.verify(self.routes(override))
                self.assertEqual([n for n, ok in results.items() if not ok], ['web_sign_in'])

    def test_unreachable_edge_and_origin_are_named_failures_not_a_crash(self):
        # On 1 December a stopped gateway made verify die with a TLS-handshake traceback and no receipt.
        with mock.patch.object(http.client, 'HTTPSConnection', side_effect=OSError('down')), \
                mock.patch.object(stack.remote, 'run', side_effect=stack.remote.RemoteError('unreachable')), \
                mock.patch('socket.create_connection', side_effect=OSError):
            results, _ = stack.public_verify(stack.load_config(), {'host': '192.0.2.1'})
        self.assertEqual(set(results), {*stack.PUBLIC_CHECKS, 'origin_strict', 'origin_closed'})
        self.assertFalse(any(results.values()))

    def test_a_request_that_fails_midway_leaves_the_same_checks_unmade_however_many_run_at_once(self):
        closed = [f'closed:{path}' for path in stack.CLOSED_PATHS]
        early = ['tls_edge', 'session', 'private_not_cached', 'origin_strict', 'origin_closed']
        cases = {  # the request that fails -> the checks judged before it, in the fixed order
            ('https', '/api/v1/maps-session/session'): ['origin_strict', 'origin_closed'],
            ('https', '/api/does-not-exist'): early + closed,
            ('https', '/'): early + closed + ['unknown_api_404'],
            ('https', '/assets/Sheet-vLV60kkC.js'): early + closed + ['unknown_api_404', 'web_index', 'web_assets'],
        }
        for failing, expected in cases.items():
            for at_once in (1, stack.WEB_CONNECTIONS):
                with self.subTest(failing=failing, at_once=at_once), mock.patch.object(stack, 'WEB_CONNECTIONS', at_once):
                    results = self.verify(self.routes({failing: http.client.RemoteDisconnected('gone')}))
                    self.assertEqual(sorted(name for name, ok in results.items() if ok), sorted(expected))
                    self.assertEqual(set(results), {*stack.PUBLIC_CHECKS, 'origin_strict', 'origin_closed'})

    def test_the_second_session_read_starts_after_the_first_has_answered(self):
        second, overlapped, reads = threading.Event(), [], []

        class Ordered(FakeConnection):
            def getresponse(self):
                if self.path == '/api/v1/maps-session/session':
                    reads.append(self.path)
                    if len(reads) == 1:
                        overlapped.append(second.wait(0.5))  # a read started beside this one would set it
                    else:
                        second.set()
                return super().getresponse()

        with mock.patch.dict(globals(), FakeConnection=Ordered):
            results = self.verify(self.routes())
        self.assertEqual((len(reads), overlapped, results['private_not_cached']), (2, [False], True))

    def test_without_a_phone_sign_in_shape_is_pending_and_no_otp_is_requested(self):
        results, detail = self.verify(self.routes(), detail=True)
        self.assertNotIn('sign_in_shape', results)
        self.assertEqual(detail['pending'], ['sign_in_shape'])
        self.client.mutation.assert_not_called()

    def test_sign_in_shape_requests_an_otp_with_session_and_csrf(self):
        results, detail = self.verify(self.routes(), phone='9876543210', detail=True)
        self.assertTrue(results['sign_in_shape'])
        self.assertEqual(detail['pending'], [])
        self.client.mutation.assert_called_once_with('POST', '/api/v1/maps-session/otp', {'phone_number': '9876543210'})
        self.assertEqual(self.client.csrf, 'c')
        self.assertNotIn('9876543210', json.dumps(detail))  # the number never reaches a receipt

    def test_refused_otp_request_fails_only_sign_in_shape(self):
        results = self.verify(self.routes(), phone='9876543210', sent=False)
        self.assertEqual([n for n, ok in results.items() if not ok], ['sign_in_shape'])

    def test_a_malformed_phone_is_refused_before_any_request(self):
        for bad in ('', '987654321', '98765432101', '98765abcde', '9876543210; reboot'):
            with self.subTest(bad), mock.patch.object(http.client, 'HTTPSConnection') as connection:
                with self.assertRaisesRegex(stack.CheckFailed, 'sign_in_phone_invalid'):
                    stack.public_verify(stack.load_config(), {}, bad)
                connection.assert_not_called()


class WebReader(unittest.TestCase):
    """stack.web_reader against a real keep-alive server: how many at once, which connections are reused and the one case
    in which a GET is repeated."""

    def reader(self, answer, limit=1 << 20, timeout=10):
        site = LocalSite(answer, timeout)
        site.__enter__()
        self.addCleanup(site.__exit__)
        patcher = mock.patch.object(http.client, 'HTTPSConnection', site.connect)
        patcher.start()
        self.addCleanup(patcher.stop)
        return site, stack.web_reader('maps.example.test', None, limit)

    def test_four_at_a_time_each_on_one_kept_connection_closed_at_the_end(self):
        together = threading.Barrier(4, timeout=5)  # fewer than four at once breaks it; each round waits for all four

        def answer(handler):
            together.wait()
            return 200, {}, handler.path.encode()

        site, reader = self.reader(answer)
        with reader as get:
            answers = [get(f'/{n}') for n in range(12)]
            self.assertEqual([a.result()[2] for a in answers], [f'/{n}'.encode() for n in range(12)])
        self.assertEqual((stack.WEB_CONNECTIONS, site.accepted), (4, 4))
        self.assertEqual([c.sock for c in site.made], [None] * len(site.made))

    def test_a_kept_connection_closed_while_idle_is_replaced_and_the_get_repeated(self):
        def answer(handler):
            handler.close_connection = True  # closed after the answer, without saying so
            return 200, {}, b'ok'

        site, reader = self.reader(answer)
        with reader as get:
            answers = [get('/a') for _ in range(12)]
            self.assertEqual({a.result()[::2] for a in answers}, {(200, b'ok')})
        self.assertEqual((len(site.asked), site.accepted), (12, 12))

    def test_a_first_connection_that_is_dropped_is_not_tried_again(self):
        site, reader = self.reader(lambda handler: None)
        with reader as get, self.assertRaises(http.client.RemoteDisconnected):
            get('/a').result()
        self.assertEqual(site.asked, ['/a'])

    def test_a_dropped_get_is_repeated_at_most_once_and_only_on_a_kept_connection(self):
        site, reader = self.reader(lambda handler: None if handler.path == '/drop' else (200, {}, b'ok'))
        with mock.patch.object(stack, 'WEB_CONNECTIONS', 1), \
                stack.web_reader('maps.example.test', None, 100) as get:
            get('/a').result()
            with self.assertRaises(http.client.RemoteDisconnected):
                get('/drop').result()
        self.assertEqual(site.asked, ['/a', '/drop', '/drop'])

    def test_a_connection_the_server_said_it_would_close_is_not_kept(self):
        site, _ = self.reader(lambda handler: None if handler.path == '/drop' else (200, {'Connection': 'close'}, b'ok'))
        with mock.patch.object(stack, 'WEB_CONNECTIONS', 1), \
                stack.web_reader('maps.example.test', None, 100) as get:
            get('/a').result()
            with self.assertRaises(http.client.RemoteDisconnected):
                get('/drop').result()
        self.assertEqual(site.asked, ['/a', '/drop'])  # /drop had a first connection: no repeat

    def test_an_unread_rest_of_a_body_never_answers_the_next_request(self):
        site, _ = self.reader(lambda handler: (200, {}, handler.path.encode() * 10))
        with mock.patch.object(stack, 'WEB_CONNECTIONS', 1), \
                stack.web_reader('maps.example.test', None, 4) as get:
            self.assertEqual([get(path).result()[2] for path in ('/abc', '/xyz')], [b'/abc', b'/xyz'])
        self.assertEqual(site.accepted, 2)

    def test_a_status_or_a_timeout_on_a_kept_connection_is_the_answer(self):
        held = threading.Event()
        self.addCleanup(held.set)

        def answer(handler):
            if handler.path == '/held':
                held.wait(5)
            return (503 if handler.path == '/refused' else 200), {}, b''

        site, _ = self.reader(answer, timeout=0.3)
        with mock.patch.object(stack, 'WEB_CONNECTIONS', 1), \
                stack.web_reader('maps.example.test', None, 100) as get:
            get('/a').result()
            self.assertEqual(get('/refused').result()[0], 503)
            with self.assertRaises(TimeoutError):
                get('/held').result()
        self.assertEqual(site.asked, ['/a', '/refused', '/held'])

    def test_a_reset_after_part_of_the_answer_is_not_tried_again(self):
        reading = threading.Event()
        begin = http.client.HTTPResponse.begin

        def heard(response):
            if len(site.asked) > 1:
                reading.set()  # the client holds the first bytes
            begin(response)

        def answer(handler):
            if handler.path == '/a':
                return 200, {}, b'ok'
            handler.wfile.write(b'HTTP/1.1 200 OK\r\n')
            reading.wait(5)
            handler.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0))
            handler.rfile.close()
            handler.wfile.close()
            handler.connection.close()
            raise ConnectionAbortedError  # the socket is gone; the server's handle_error stays quiet

        site, _ = self.reader(answer)
        with mock.patch.object(stack, 'WEB_CONNECTIONS', 1), mock.patch.object(http.client.HTTPResponse, 'begin', heard), \
                stack.web_reader('maps.example.test', None, 100) as get:
            get('/a').result()
            with self.assertRaises(ConnectionResetError):
                get('/part').result()
        self.assertEqual(site.asked, ['/a', '/part'])

    def test_leaving_early_cancels_what_waits_and_leaves_no_thread_or_connection(self):
        started, release = threading.Barrier(5, timeout=5), threading.Event()

        def answer(handler):
            started.wait()
            release.wait(5)
            return 200, {}, b''

        site, reader = self.reader(answer)
        before = set(threading.enumerate())
        with self.assertRaisesRegex(KeyError, 'midway'), reader as get:
            for n in range(20):
                get(f'/{n}')
            started.wait()
            threading.Timer(0.2, release.set).start()  # the four in flight answer while the block is being left
            raise KeyError('midway')
        self.assertEqual(len(site.asked), 4)
        self.assertEqual([c.sock for c in site.made], [None] * 4)
        left = [t for t in set(threading.enumerate()) - before if t.name.startswith('ThreadPoolExecutor')]
        self.assertEqual(left, [])


class LabouffeIdentityChecks(unittest.TestCase):
    """identity_reachable, identity_refuses_strangers and no_standin, run as the VM runs them against fake docker,
    nsenter, timeout and openssl binaries. The fake listener answers only on the configured port, only with the edge's
    client certificate, and only to a client that trusts the configured CA file."""
    CONFIG = stack.load_config()

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        root = Path(self.dir.name)
        self.bin, self.volume = root/'bin', root/'edge_secrets'
        self.bin.mkdir()
        self.volume.mkdir()
        (self.volume/'identity-ca.pem').write_bytes((ROOT/self.CONFIG['identity']['ca_file']).read_bytes())
        fakes = {
            'docker': '''#!/bin/sh
case "$*" in
  *" ps -q edge") [ -n "${EDGE_ID:-}" ] && echo "$EDGE_ID" ;;
  "inspect --format {{.State.Pid}} edge1") echo 4242 ;;
  "volume inspect --format {{.Mountpoint}} maps-staging_edge_secrets") echo "$VOLUME" ;;
  "ps -a --format "*" {{.ID}}") printf '%s' "$CONTAINERS" ;;
  "volume inspect "*) case " $VOLUMES " in *" $3 "*) exit 0 ;; esac; exit 1 ;;
  *) exit 9 ;;
esac''',
            'timeout': '#!/bin/sh\nshift\nexec "$@"\n',
            'nsenter': '#!/bin/sh\n[ "$1 $2 $3" = "-t 4242 -n" ] || exit 9\nshift 3\nexec "$@"\n',
            'openssl': '''#!/bin/sh
connect=""; ca=""; cert=""; name=""
while [ $# -gt 0 ]; do
  case "$1" in -connect) connect=$2; shift ;; -CAfile) ca=$2; shift ;; -cert) cert=$2; shift ;; -verify_ip) name=$2; shift ;; esac
  shift
done
cat > /dev/null
[ "$connect" = "$LISTENER" ] || { echo "connect:errno=111"; exit 1; }
echo "CONNECTED(00000003)"
echo "-----BEGIN CERTIFICATE-----"; echo "c2VydmVy"; echo "-----END CERTIFICATE-----"
if cmp -s "$ca" "$TRUSTED" && [ "$name" = "${LISTENER%:*}" ]; then echo "Verify return code: 0 (ok)"
else echo "verify error:num=19"; [ -n "${VERIFY_LAX:-}" ] && echo "Verify return code: 19 (self-signed certificate in certificate chain)" || exit 1; fi
[ "$cert" = "$VOLUME/edge-client.pem" ] && [ -z "${UNTRUSTED_PEER:-}" ] || { echo "error:0A00045C:SSL routines::tlsv13 alert certificate required"; exit 1; }
# As OpenSSL 3 prints it on the VM (7 Dec 2026, labouffe identity-maps): the TLS 1.3 session ticket's hex dump ends
# without a newline, so the response's status line starts mid-line.
printf '    0070 - 1a 2b 3c 4d                                       ...,-n'
printf 'HTTP/1.1 404 \r\nContent-Type: application/json\r\nConnection: close\r\n\r\n{"version":1,"active":false,"code":"NOT_FOUND"}'
''',
        }
        for name, text in fakes.items():
            (self.bin/name).write_text(text)
            (self.bin/name).chmod(0o755)
        settings = stack.identity(self.CONFIG)
        self.env = {**os.environ, 'PATH': f"{self.bin}:{os.environ['PATH']}", 'VOLUME': str(self.volume), 'EDGE_ID': 'edge1',
                    'LISTENER': f"{settings['host']}:{settings['port']}", 'TRUSTED': str(ROOT/self.CONFIG['identity']['ca_file']),
                    'CONTAINERS': 'edge e1\ngateway g1\n', 'VOLUMES': 'maps-staging_edge_secrets'}

    def tearDown(self):
        self.dir.cleanup()

    def run_probe(self, config=None, **env):
        result = subprocess.run(['bash', '-s'], input=stack.identity_probe_script(config or self.CONFIG), capture_output=True,
                                text=True, env={**self.env, **env}, timeout=30)
        self.assertNotIn('BEGIN CERTIFICATE', result.stdout + result.stderr)  # only marker lines leave the VM
        return result.stdout

    def run_standin(self, **env):
        runtime, repo = Path(self.dir.name, 'runtime'), Path(self.dir.name, 'repo')
        (runtime/'private').mkdir(parents=True, exist_ok=True)
        repo.mkdir(exist_ok=True)
        script = stack.standin_script().replace(stack.SERVER_RUNTIME, str(runtime)).replace(stack.SERVER_REPO, str(repo))
        return subprocess.run(['bash', '-s'], input=script, capture_output=True, text=True, env={**self.env, **env}).stdout, runtime, repo

    def checks(self, probe='', standin=''):
        return stack.identity_checks(probe, standin)[0]

    def test_a_healthy_listener_passes_and_refuses_strangers(self):
        probe = self.run_probe()
        self.assertEqual(self.checks(probe), {'identity_reachable': True, 'identity_refuses_strangers': True, 'no_standin': True})

    def test_a_wrong_identity_port_fails_reachable_with_a_named_cause(self):
        # The Phase 10 guard proof, in a scratch render: the edge pointed at a port nothing listens on.
        settings = self.CONFIG['identity']
        wrong = {**self.CONFIG, 'identity': {**settings, 'url': settings['url'].replace(':8446', ':8447')}}
        probe = self.run_probe(wrong)
        results, detail = stack.identity_checks(probe, '')
        self.assertFalse(results['identity_reachable'])
        self.assertFalse(results['identity_refuses_strangers'])
        self.assertEqual(detail['identity_probe']['client']['connected'], 'no')

    def test_a_server_the_configured_ca_does_not_sign_fails_reachable(self):
        other = Path(self.dir.name, 'other-ca.pem')
        other.write_text('another ca')
        self.assertFalse(self.checks(self.run_probe(TRUSTED=str(other)))['identity_reachable'])
        # Even if the TLS client went on after the failed verification and the listener answered, it is not reachable.
        probe = self.run_probe(TRUSTED=str(other), VERIFY_LAX='1')
        self.assertIn('probe client connected=yes verified=no answered=yes', probe)
        self.assertFalse(self.checks(probe)['identity_reachable'])

    def test_a_listener_that_refuses_the_edge_certificate_fails_reachable(self):
        # labouffe no longer trusting maps-internal-ca (a rotated CA) or the edge's URI: handshake and trust are fine,
        # but the listener answers nothing.
        probe = self.run_probe(UNTRUSTED_PEER='1')
        results, detail = stack.identity_checks(probe, '')
        self.assertEqual(detail['identity_probe']['client'], {'connected': 'yes', 'verified': 'yes', 'answered': 'no', 'rc': '1'})
        self.assertEqual([n for n, ok in results.items() if not ok], ['identity_reachable'])

    def test_a_listener_that_answers_strangers_fails_refuses_strangers(self):
        probe = self.run_probe().replace('probe stranger connected=yes verified=yes answered=no',
                                         'probe stranger connected=yes verified=yes answered=yes')
        self.assertEqual([n for n, ok in self.checks(probe).items() if not ok], ['identity_refuses_strangers'])

    def test_a_stopped_edge_fails_both_identity_checks(self):
        probe = self.run_probe(EDGE_ID='')
        self.assertEqual(probe.strip(), 'probe edge_not_running')
        self.assertEqual([n for n, ok in self.checks(probe).items() if not ok], ['identity_reachable', 'identity_refuses_strangers'])

    def test_every_stand_in_leftover_is_named(self):
        text, runtime, repo = self.run_standin()
        self.assertEqual(text, '')
        self.assertTrue(self.checks('', text)['no_standin'] is True)
        (runtime/'private/hmac_secret').write_text('x')
        (repo/'Deployment').mkdir()
        text, _, _ = self.run_standin(CONTAINERS='identity-cache c1\nedge e1\nidentity i1\n',
                                      VOLUMES='maps-staging_identity_database')
        results, detail = stack.identity_checks('', text)
        self.assertFalse(results['no_standin'])
        self.assertEqual(detail['standin_leftovers'], ['container identity-cache c1', 'container identity i1',
                                                      'volume maps-staging_identity_database',
                                                      f"path {runtime/'private/hmac_secret'}", f"path {repo/'Deployment'}"])

    def test_unreachable_vm_is_a_named_failure_not_a_crash(self):
        with mock.patch.object(stack.remote, 'run', side_effect=stack.remote.RemoteError('ssh_unavailable')):
            results, _ = stack.identity_verify(self.CONFIG, {})
        self.assertEqual(results, {'identity_reachable': False, 'identity_refuses_strangers': False, 'no_standin': False})


class PublicIdentityClient(unittest.TestCase):
    def test_public_origin_uses_its_host_and_system_trust(self):
        sys.path.insert(0, str(ROOT/'scripts/dev'))
        from local_identity_client import LocalIdentityClient
        client = LocalIdentityClient(otp=None, origin='https://maps.labouffe.in')
        self.assertEqual((client.host, client.port), ('maps.labouffe.in', 443))
        for bad in ('http://maps.labouffe.in', 'https://maps.labouffe.in:8443', 'https://maps.labouffe.in/x', 'https://192.0.2.1'):
            with self.subTest(bad), self.assertRaises(ValueError):
                LocalIdentityClient(otp=None, origin=bad)
        with self.assertRaisesRegex(ValueError, 'system trust'):
            LocalIdentityClient(cafile='/tmp/x.pem', otp=None, origin='https://maps.labouffe.in')


if __name__ == '__main__':
    unittest.main()

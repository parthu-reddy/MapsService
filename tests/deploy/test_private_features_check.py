"""scripts/deploy/private_features_check.py: the redactor, the VM-side checks run against a fake `docker` (CP-101), the
anonymous verdict, and that `stack.py verify` carries the checks. A DSN password is never printed or kept."""
import contextlib
import io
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
import private_features_check as pfc  # noqa: E402
import stack  # noqa: E402

SECRET = '9f' * 32
MANIFEST = dict(release_id='4e6a1f1c-0d2b-5a3e-9f00-0123456789ab', source_kind='admitted', cells=812, cells_list_sha256='c' * 64)
CONFIG = ('{"version":1,"mode":"admitted","database_file":"/run/maps/areas-dsn",'
          '"coverage_release":"4e6a1f1c-0d2b-5a3e-9f00-0123456789ab"}')
DSN = f'postgres://areas_runtime:{SECRET}@database:5432/maps?sslmode=verify-full&sslrootcert=/run/maps/database-ca.pem'

# Shaped from the real commands' output forms: `compose ps -q` prints an id, `inspect --format {{range .Config.Env}}`
# prints one VAR=value per line, `stat -c %u:%a` prints uid:mode, psql -At prints the one row.
FAKE_DOCKER = r'''#!/bin/bash
args="$*"
case "$args" in
  *"ps -q edge"*) [ -n "${NO_EDGE:-}" ] || echo edge123 ;;
  *"ps -q martin"*) echo martin123 ;;
  *"inspect --format {{range .Config.Env}}{{println .}}{{end}} edge123"*) printf 'MAPS_LISTEN_ADDR=0.0.0.0:8780\n%s\n' "${EDGE_ENV-MAPS_PRIVATE_AREAS_CONFIG=/run/maps/areas-config.json}" ;;
  *"inspect --format {{range .Config.Env}}{{println .}}{{end}} martin123"*) printf 'MAPS_MARTIN_DSN=postgres://martin_runtime:%s@database:5432/maps?sslmode=%s\n' "$SECRET" "${MARTIN_MODE:-verify-full}" ;;
  *"inspect --format {{.State.Health.Status}} martin123"*) echo "${MARTIN_HEALTH:-healthy}" ;;
  *"cat /e/areas-config.json"*) printf '%s' "$CONFIG_TEXT" ;;
  *"cat /e/areas-dsn"*) printf '%s' "$DSN_TEXT" ;;
  *"stat -c %u:%a /e/"*) echo "${FILE_META:-65532:400}" ;;
  *"exec -T database psql"*) cat > /dev/null; echo "${DB_ROW:-admitted 812 cccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccccc}" ;;
  *"logs edge123"*) printf 'msg=edge_ready\n%s' "${EDGE_LOG:-}" ;;
  *) echo "unexpected docker $args" >&2; exit 9 ;;
esac
'''


class Redactor(unittest.TestCase):
    def test_passwords_are_removed_and_hashes_kept(self):
        text = (f'{DSN}\npostgresql://u:{SECRET}@h/db\nMAPS_MARTIN_DSN=postgres://martin_runtime:{SECRET}@database:5432/maps\n'
                f"host=database password='{SECRET}' dbname=maps\nMAPS_GATEWAY_CLIENT_KEY_SECRET={SECRET}\n"
                f'cells_list_sha256={"c" * 64}')
        out = pfc.redact(text)
        self.assertNotIn(SECRET, out)
        self.assertIn('postgres://areas_runtime:[REDACTED]@database:5432', out)
        self.assertIn('c' * 64, out)


class VMChecks(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        fake = Path(self.dir.name)/'docker'
        fake.write_text(FAKE_DOCKER)
        fake.chmod(0o755)
        self.env = {**os.environ, 'PATH': f'{self.dir.name}:{os.environ["PATH"]}', 'SECRET': SECRET, 'CONFIG_TEXT': CONFIG,
                    'DSN_TEXT': DSN}

    def tearDown(self):
        self.dir.cleanup()

    def run_vm(self, **env):
        script = pfc.vm_script(MANIFEST, stack.COMPOSE, stack.PROJECT, 'reader@sha256:' + '0' * 64)
        self.assertNotIn('__', script.replace('__RUNTIME__', ''))
        done = subprocess.run(['bash', '-c', script], env={**self.env, **env}, capture_output=True, text=True, timeout=30)
        self.assertNotIn('unexpected docker', done.stderr)
        self.assertNotIn(SECRET, done.stdout)
        return pfc.parse_checks(done.stdout)

    def test_healthy_staging_passes_every_vm_check(self):
        found = self.run_vm()
        self.assertEqual(found, {name: True for name in ('areas_config', 'areas_dsn', 'coverage_release', 'no_startup_refusal', 'martin_tls')})

    def test_each_fault_fails_its_own_check(self):
        cases = {
            'areas_config': [dict(EDGE_ENV='MAPS_PRIVATE_AREAS_CONFIG='), dict(CONFIG_TEXT=CONFIG.replace('admitted', 'synthetic')),
                             dict(CONFIG_TEXT=CONFIG.replace('0123456789ab', '0123456789ac'))],
            'areas_dsn': [dict(DSN_TEXT=DSN.replace('verify-full', 'require')), dict(DSN_TEXT=DSN.replace('areas_runtime', 'maps_bootstrap'))],
            'coverage_release': [dict(DB_ROW='admitted 811 ' + 'c' * 64), dict(DB_ROW='admitted 812 ' + 'd' * 64), dict(DB_ROW='none 0 x')],
            'no_startup_refusal': [dict(EDGE_LOG='{"msg":"private_area_startup_refused","stage":"coverage"}')],
            'martin_tls': [dict(MARTIN_MODE='require'), dict(MARTIN_HEALTH='unhealthy')],
        }
        for name, variants in cases.items():
            for env in variants:
                with self.subTest(name=name, env=env):
                    found = self.run_vm(**env)
                    self.assertEqual([k for k, ok in found.items() if not ok], [name])
        # A file readable by others fails both file checks.
        found = self.run_vm(FILE_META='65532:444')
        self.assertEqual(sorted(k for k, ok in found.items() if not ok), ['areas_config', 'areas_dsn'])
        # No edge at all: every edge check fails, none passes by default.
        found = self.run_vm(NO_EDGE='1')
        self.assertEqual(sorted(k for k, ok in found.items() if not ok), ['areas_config', 'areas_dsn', 'no_startup_refusal'])


class Anonymous(unittest.TestCase):
    def test_only_a_guarded_json_answer_counts(self):
        self.assertTrue(pfc.anonymous_closed(401, 'application/problem+json', b'{"code":"UNAUTHENTICATED"}'))
        for status, kind, body in ((404, 'application/json', b'{}'), (200, 'text/html', b'<!doctype html>'),
                                   (401, 'text/html', b'<html>'), (503, 'application/json', b'{}')):
            self.assertFalse(pfc.anonymous_closed(status, kind, body), (status, kind))


class NeverPrinted(unittest.TestCase):
    def test_dsn_password_never_reaches_stdout_or_the_receipt(self):
        leak = f'check areas_config yes\nerror: could not connect to {DSN}\ncheck martin_tls no\n'
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.object(pfc, 'EVIDENCE', Path(folder)), \
                mock.patch.object(pfc, 'ROOT', Path(folder)), \
                mock.patch.object(pfc.remote, 'load_target', return_value={}), \
                mock.patch.object(pfc.remote, 'run', return_value=leak), \
                mock.patch.object(pfc, 'anonymous_status', return_value=(401, 'application/json', f'{{"dsn":"{DSN}"}}'.encode())), \
                mock.patch.object(stack, 'area_coverage', return_value=MANIFEST):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = pfc.main([])
            kept = ''.join(p.read_text() for p in Path(folder).rglob('*.json'))
        self.assertEqual(code, 1)
        self.assertNotIn(SECRET, out.getvalue())
        self.assertTrue(kept)
        self.assertNotIn(SECRET, kept)
        self.assertIn('[REDACTED]', kept)


class StackWiring(unittest.TestCase):
    def test_verify_carries_every_private_check(self):
        with mock.patch.object(stack, 'public_verify', return_value=({}, {})), mock.patch.object(stack, 'map_data'), \
                mock.patch.object(stack, 'features_live', return_value=({}, {})), \
                mock.patch.object(stack, 'map_verify', return_value={}), mock.patch.object(stack, 'services', return_value={}), \
                mock.patch.object(stack, 'identity_verify', return_value=({}, {})), \
                mock.patch.object(stack, 'area_coverage', return_value=MANIFEST), \
                mock.patch.object(pfc, 'run_checks', return_value=(dict.fromkeys(pfc.CHECKS, True), {})) as checks:
            results, detail = stack.verify({}, {})
        checks.assert_called_once()
        self.assertEqual({k for k in results if k.startswith('private:')}, {f'private:{n}' for n in pfc.CHECKS})
        self.assertIn('private_features', detail)

    def test_staging_environment_turns_areas_on_and_compose_passes_it_to_the_edge(self):
        env = dict(line.split('=', 1) for line in stack.environment(None, stack.load_config(), {}).splitlines())
        self.assertEqual(env['MAPS_PRIVATE_AREAS_CONFIG'], '/run/maps/areas-config.json')
        compose = json.loads((ROOT/'deploy/compose.production.json').read_text())
        self.assertEqual(compose['services']['edge']['environment']['MAPS_PRIVATE_AREAS_CONFIG'], '${MAPS_PRIVATE_AREAS_CONFIG:-}')
        self.assertIn('edge_secrets:/run/maps:ro', compose['services']['edge']['volumes'])

    def test_areas_login_is_created_like_the_relay_login(self):
        script = stack.up_script('tools@sha256:' + '0' * 64)
        block = script[script.index('areas=$(cat'):script.index('unset areas')]
        self.assertIn('hex64 "$areas"', block)
        self.assertIn("IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'areas_runtime')", block)
        self.assertIn('CREATE ROLE areas_runtime LOGIN NOINHERIT;', block)
        self.assertIn('GRANT maps_spatial TO areas_runtime;', block)
        self.assertIn('GRANT CONNECT ON DATABASE maps TO areas_runtime;', block)
        self.assertIn("SET log_statement = 'none';", block)
        self.assertNotRegex(block, r'GRANT maps_(relay|migrator|routing|martin|ingest)')
        # After migrate (maps_spatial exists) and before any service that connects starts.
        self.assertLess(script.index('bootstrap migrate'), script.index('areas=$(cat'))
        self.assertLess(script.index('unset areas'), script.index('start 240 martin'))

    def test_secrets_step_passes_the_coverage_release_and_checks_the_new_files(self):
        sent = {}

        def run(target, script, operation, stage, **kwargs):
            sent[stage] = script
            return 'ca_key_copies=1\nsecrets_ok'
        config = {'certificate_days': 1, 'certificate_renew_days': 1, 'certificate_ca_days': 1}
        target = dict(maps_vault_ocid='v', maps_compartment_ocid='c', maps_key_ocid='k')
        with mock.patch.object(stack.remote, 'run', side_effect=run), mock.patch.object(stack, 'area_coverage', return_value=MANIFEST):
            stack.maintain_secrets(config, target)
            self.assertEqual(list(sent), ['vault', 'certificates', 'ca_key_search'])
            self.assertIn(f"export MAPS_AREAS_COVERAGE_RELEASE={MANIFEST['release_id']}\n", sent['vault'])
            self.assertIn('export MAPS_AREAS_COVERAGE_KIND=admitted\n', sent['vault'])
            self.assertIn('internal_ca.sh', sent['certificates'])
            for name in ('areas_password', 'areas-dsn', 'areas-config.json'):
                self.assertIn(f' {name} ', sent['certificates'])
            # `secrets --check` changes nothing: the file checks and the search only.
            checks, sent = sent['certificates'], {}
            with mock.patch.object(stack, 'RUNTIME', Path('/nonexistent')):
                stack.maintain_secrets(config, target, check=True)
        self.assertEqual(list(sent), ['certificates', 'ca_key_search'])
        self.assertNotIn('internal_ca.sh', sent['certificates'])
        self.assertNotIn('vault_secrets.sh', ''.join(sent.values()))
        self.assertIn(sent['certificates'].split('bad=""')[1], checks)

    def test_martin_verifies_the_database_name_with_its_ca(self):
        vault = (ROOT/'scripts/deploy/vault_secrets.sh').read_text()
        self.assertIn('MAPS_MARTIN_DSN=postgres://martin_runtime:%s@database:5432/maps?sslmode=verify-full\\n', vault)
        self.assertNotIn('sslmode=require', vault)
        self.assertIn('  ssl_root_cert: /run/martin/database-ca.pem\n', (ROOT/'deploy/publicmaps/martin.national.yaml').read_text())
        compose = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']
        self.assertIn('martin_secrets:/run/martin:ro', compose['martin']['volumes'])
        self.assertIn('martin_secrets:/martin', compose['secrets-init']['volumes'])
        self.assertEqual(compose['martin']['depends_on']['secrets-init']['condition'], 'service_completed_successfully')
        self.assertIn('place 65532 /martin database-ca.pem', (ROOT/'deploy/install-secrets.sh').read_text())


if __name__ == '__main__':
    unittest.main()

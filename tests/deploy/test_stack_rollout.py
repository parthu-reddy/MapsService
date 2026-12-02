"""Phase 5 rollout decisions in scripts/deploy/stack.py: the up script, service status, OTP input and the tunnel.
No host or Docker daemon is contacted."""
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import stack  # noqa: E402

TOOLS_IMAGE = 'hyd.ocir.io/axboggo7hxqm/maps/tools:abc@sha256:' + 'ab' * 32
STATE = {name: f'{index:02x}' * 32 for index, name in enumerate(stack.SECRET_NAMES)}  # distinct, hex like the real ones


def healthy():
    lines = []
    for name in stack.expected_services():
        if name == 'secrets-init':
            lines.append(f'{name} exited none 0 0')
        else:
            lines.append(f'{name} running healthy 0 0')
    return '\n'.join(lines)


class UpScript(unittest.TestCase):
    def test_up_script_is_valid_bash_and_orders_database_before_everything(self):
        script = stack.up_script(TOOLS_IMAGE)
        subprocess.run(['bash', '-n'], input=script.encode(), check=True)
        first = script.index('up --detach --pull never --wait --wait-timeout 240 $R database')
        self.assertLess(first, script.index('bootstrap migrate'))
        self.assertLess(script.index('bootstrap migrate'), script.rindex('up --detach --pull never --wait --wait-timeout 300'))
        self.assertNotIn('__', script)  # every placeholder substituted

    def test_secrets_never_appear_as_command_arguments(self):
        script = stack.up_script(TOOLS_IMAGE)
        for line in script.splitlines():
            if STATE['database_password'] in line:
                self.assertTrue(line.startswith("printf '%s'"), line)
            if STATE['relay_password'] in line:
                self.assertTrue(line.startswith('ALTER ROLE'), line)

    def test_changed_mounted_configuration_recreates_services(self):
        # Compose ignores changes to mounted files; the script must force recreation when the placed configuration
        # differs from the last applied one, and only then. Run its generation logic against a scratch runtime tree.
        import tempfile
        script = stack.up_script(TOOLS_IMAGE)
        head = script[:script.index('$C pull')]
        with tempfile.TemporaryDirectory() as runtime:
            Path(runtime, 'private').mkdir()
            Path(runtime, 'private/java-adapter.json').write_text('{"public_origin": "https://localhost:8443"}')
            Path(runtime, 'compose.env').write_text('A=1\n')
            probe = head.replace(stack.SERVER_RUNTIME, runtime) + 'echo "R=$R"; printf "%s\\n" "$generation" > ' + runtime + '/applied-generation\n'
            run = lambda: subprocess.run(['bash', '-c', probe], capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(run(), 'R=--force-recreate')  # never applied
            self.assertEqual(run(), 'R=')  # unchanged
            Path(runtime, 'private/java-adapter.json').write_text('{"public_origin": "https://localhost:9443"}')
            self.assertEqual(run(), 'R=--force-recreate')  # a mounted file changed
            self.assertEqual(run(), 'R=')

    def test_relay_login_creation_is_idempotent(self):
        script = stack.up_script(TOOLS_IMAGE)
        self.assertIn("IF NOT EXISTS (SELECT FROM pg_catalog.pg_roles WHERE rolname = 'relay_runtime')", script)

    def test_identity_password_is_reconciled_before_identity_starts(self):
        script = stack.up_script(TOOLS_IMAGE)
        database = script.index('up --detach --pull never --wait --wait-timeout 240 $R identity-database identity-cache')
        password = script.index("ALTER ROLE identity_local PASSWORD '$identity_password'")
        self.assertLess(database, password)
        self.assertLess(password, script.rindex('up --detach --pull never --wait --wait-timeout 300'))
        self.assertIn('identity_password=$(cat /opt/maps/runtime/private/identity_db_password)', script)
        self.assertIn('unset identity_password', script)


class Status(unittest.TestCase):
    def test_healthy_stack_passes(self):
        results = stack.status_checks(stack.parse_services(healthy()))
        self.assertEqual([n for n, ok in results.items() if not ok], [])
        self.assertEqual(len(results), len(stack.expected_services()) + 1)

    def test_each_fault_names_its_service(self):
        faults = {
            'service:gateway': healthy().replace('gateway running healthy 0 0', 'gateway running unhealthy 0 0'),
            'service:edge': healthy().replace('edge running healthy 0 0', 'edge running healthy 0 3'),
            'service:secrets-init': healthy().replace('secrets-init exited none 0 0', 'secrets-init exited none 1 0'),
            'service:identity': '\n'.join(l for l in healthy().splitlines() if not l.startswith('identity ')),
            'no_unexpected_services': healthy() + '\nstray running none 0 0',
        }
        for name, text in faults.items():
            with self.subTest(name):
                results = stack.status_checks(stack.parse_services(text))
                self.assertEqual([n for n, ok in results.items() if not ok], [name])

    def test_map_data_services_are_not_expected_before_phase_six(self):
        self.assertFalse({'public', 'assets', 'martin'} & stack.expected_services())
        self.assertEqual(len(stack.expected_services()), 10)


class Access(unittest.TestCase):
    def test_otp_refuses_anything_but_a_synthetic_number(self):
        for bad in ('', '9876543210', '9000000000; reboot', '9000$(id)00', None):
            with self.subTest(bad), mock.patch.object(stack.remote, 'run') as run:
                with self.assertRaises(ValueError):
                    stack.otp_for({}, bad)
                run.assert_not_called()

    def test_tunnel_forwards_only_loopback_on_the_configured_port(self):
        target = {'user': 'u', 'host': '192.0.2.1', 'ssh_key_path': '/k'}
        argv = stack.tunnel_argv(target, {'tunnel_port': 8443})
        self.assertEqual(argv[-1], 'u@192.0.2.1')
        self.assertIn('-L', argv)
        self.assertEqual(argv[argv.index('-L') + 1], '8443:127.0.0.1:8443')
        self.assertIn('ExitOnForwardFailure=yes', argv)

    def test_unreachable_proxy_is_a_failed_check_not_a_crash(self):
        # On 1 December a stopped gateway made verify die with a TLS-handshake traceback and no receipt.
        import socket
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            free = probe.getsockname()[1]
        import ssl
        with mock.patch('ssl.create_default_context', return_value=ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)):
            self.assertEqual(stack.https('/', {'tunnel_port': free}), (0, '', b''))

    def test_public_bindings_are_detected(self):
        target = {'host': '192.0.2.1'}
        with mock.patch.object(stack.remote, 'run', return_value='127.0.0.1:8443->443/tcp, 0.0.0.0:5432->5432/tcp\n'), \
                mock.patch('socket.create_connection', side_effect=OSError):
            closed, opened, public = stack.exposure(target, {})
        self.assertFalse(closed)
        self.assertEqual(public, ['0.0.0.0:5432->5432/tcp'])


if __name__ == '__main__':
    unittest.main()

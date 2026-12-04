"""Rollout decisions in scripts/deploy/stack.py: the up script, service status, OTP input and exposure.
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
        # Compose ignores changes to bind-mounted files, and a bind mount pins the source inode. The script must force
        # recreation when any mounted source's content or inode differs from the last applied generation, and only
        # then. Run its generation logic against scratch runtime and repo trees.
        import os
        import tempfile
        script = stack.up_script(TOOLS_IMAGE)
        head = 'set -euo pipefail\n' + script[script.index('C="'):script.index('$C pull')]  # without the VM lock
        with tempfile.TemporaryDirectory() as runtime, tempfile.TemporaryDirectory() as repo:
            for directory in ('private', 'web/assets'):
                Path(runtime, directory).mkdir(parents=True)
            for directory in ('deploy', 'Deployment'):
                Path(repo, directory).mkdir()
            files = {Path(runtime, 'private/java-adapter.json'): '{}', Path(runtime, 'private/origin.crt'): 'cert',
                     Path(runtime, 'compose.env'): 'A=1\n', Path(runtime, 'Caddyfile'): 'caddy', Path(runtime, 'web/index.html'): 'x',
                     Path(repo, 'deploy/install-secrets.sh'): 'sh', Path(repo, 'Deployment/identity-service.yml'): 'a: 1'}
            for path, text in files.items():
                path.write_text(text)
            probe = (head.replace(stack.SERVER_RUNTIME, runtime).replace(stack.SERVER_REPO, repo)
                     + 'echo "R=$R"; printf "%s\\n" "$generation" > ' + runtime + '/applied-generation\n')
            run = lambda: subprocess.run(['bash', '-c', probe], capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(run(), 'R=--force-recreate')  # never applied
            self.assertEqual(run(), 'R=')  # unchanged
            for path in files:
                with self.subTest(content=path.name):
                    path.write_text(path.read_text() + 'changed')
                    self.assertEqual(run(), 'R=--force-recreate')
                    self.assertEqual(run(), 'R=')
                with self.subTest(inode=path.name):  # same bytes, replaced by rename the way place() and the cert install do
                    replacement = path.with_name(path.name + '.new')
                    replacement.write_text(path.read_text())
                    os.replace(replacement, path)
                    self.assertEqual(run(), 'R=--force-recreate')
                    self.assertEqual(run(), 'R=')

    def test_final_up_starts_only_services_not_already_started(self):
        script = stack.up_script(TOOLS_IMAGE)
        final = script[script.index('rest=$($C config --services'):]
        services = 'database\nsecrets-init\nidentity-database\nidentity-cache\nedge\ngateway\nidentity\nproxy\n'
        rest = subprocess.run(['bash', '-c', final.split('\n', 1)[0].replace('$C config --services', f"printf '{services}'")
                               + '; echo $rest'], capture_output=True, text=True, check=True).stdout.split()
        self.assertEqual(rest, ['edge', 'gateway', 'identity', 'proxy'])
        for name in stack.STARTED_FIRST:
            if name != 'secrets-init':  # started as database's dependency
                self.assertIn(f' {name}', script[:script.index('rest=$(')])

    def test_overlapping_rollouts_are_refused(self):
        import shutil
        import tempfile
        if sys.platform != 'linux':
            self.skipTest('flock is util-linux: this runs on Linux (the VM and the foundation-checks runner), not macOS')
        self.assertTrue(shutil.which('flock'), 'util-linux flock is missing on this Linux host')
        script = stack.up_script(TOOLS_IMAGE)
        head = script[:script.index('C="')]
        with tempfile.TemporaryDirectory() as runtime:
            probe = head.replace(stack.SERVER_RUNTIME, runtime) + 'echo locked\n'
            holder = subprocess.Popen(['bash', '-c', probe + 'sleep 5'], stdout=subprocess.PIPE)
            self.assertEqual(holder.stdout.readline().strip(), b'locked')
            second = subprocess.run(['bash', '-c', probe], capture_output=True, text=True)
            holder.kill()
            holder.wait()
        self.assertEqual(second.returncode, 3)
        self.assertIn('rollout_in_progress', second.stderr)

    def test_the_boot_start_does_not_wait_for_a_rollout_holding_the_lock(self):
        # A deploy activates the boot unit while it holds the lock: the unit's start must return 0 at once, not run
        # compose and not deadlock; with the lock free (at boot) it runs compose.
        import shutil
        import tempfile
        if sys.platform != 'linux':
            self.skipTest('flock is util-linux: this runs on Linux (the VM and the foundation-checks runner), not macOS')
        self.assertTrue(shutil.which('flock'), 'util-linux flock is missing on this Linux host')
        start = next(line for line in stack.BOOT_UNIT.splitlines() if line.startswith('ExecStart='))[len('ExecStart='):]
        script = stack.up_script(TOOLS_IMAGE)
        with tempfile.TemporaryDirectory() as runtime:
            lock = script[:script.index('C="')].replace(stack.SERVER_RUNTIME, runtime)
            command = start.replace(stack.SERVER_RUNTIME, runtime).replace('/usr/bin/flock', shutil.which('flock'))
            command = command[:command.index("/usr/bin/sh -c")] + "sh -c 'echo ran'"
            holder = subprocess.Popen(['bash', '-c', lock + 'echo locked; sleep 5'], stdout=subprocess.PIPE)
            self.assertEqual(holder.stdout.readline().strip(), b'locked')
            held = subprocess.run(['bash', '-c', command], capture_output=True, text=True, timeout=3)
            holder.kill()
            holder.wait()
            free = subprocess.run(['bash', '-c', command], capture_output=True, text=True, timeout=3)
        self.assertEqual((held.returncode, held.stdout), (0, ''))
        self.assertEqual((free.returncode, free.stdout.strip()), (0, 'ran'))

    def test_bootstrap_password_is_reconciled_before_it_is_used(self):
        script = stack.up_script(TOOLS_IMAGE)
        database = script.index('up --detach --pull never --wait --wait-timeout 240 $R database')
        altered = script.index("ALTER ROLE maps_bootstrap PASSWORD '$database_password'")
        self.assertLess(database, altered)
        self.assertLess(altered, script.index('operator="postgres://maps_bootstrap'))

    def test_secret_values_must_be_64_hex_before_sql_interpolation(self):
        script = stack.up_script(TOOLS_IMAGE)
        guard = script[script.index('hex64() {'):].split('\n', 1)[0]
        for value, ok in (('ab' * 32, True), ('AB' * 32, False), ('ab' * 31, False), ("ab' OR '1'='1" + 'a' * 51, False),
                          ('', False), ('ab' * 32 + 'a', False)):
            with self.subTest(value=value):
                code = subprocess.run(['bash', '-c', guard + '\nhex64 "$1"', '-', value]).returncode
                self.assertEqual(code == 0, ok)
        for name in ('database_password', 'relay_password', 'identity_password'):
            self.assertIn(f'hex64 "${name if name != "relay_password" else "relay"}"', script)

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

    def test_production_runs_the_map_data_profile(self):
        self.assertLessEqual({'public', 'assets', 'martin', 'release', 'valhalla', 'nominatim'}, stack.expected_services())
        self.assertEqual(len(stack.expected_services()), 16)
        self.assertTrue(stack.COMPOSE.endswith('--profile map-data'))


class Access(unittest.TestCase):
    def test_otp_refuses_anything_but_a_synthetic_number(self):
        for bad in ('', '9876543210', '9000000000; reboot', '9000$(id)00', None):
            with self.subTest(bad), mock.patch.object(stack.remote, 'run') as run:
                with self.assertRaises(ValueError):
                    stack.otp_for({}, bad)
                run.assert_not_called()

    def test_public_bindings_are_detected(self):
        target = {'host': '192.0.2.1'}
        with mock.patch.object(stack.remote, 'run', return_value='127.0.0.1:8443->443/tcp, 0.0.0.0:5432->5432/tcp\n'), \
                mock.patch('socket.create_connection', side_effect=OSError):
            closed, opened, public = stack.exposure(target, {})
        self.assertFalse(closed)
        self.assertEqual(public, ['0.0.0.0:5432->5432/tcp'])


class BootOrder(unittest.TestCase):
    """reboot-check 20261203T050311Z: the daemon restarted every container at once, ignoring depends_on."""

    def unit(self):
        return dict(line.split('=', 1) for line in stack.BOOT_UNIT.splitlines() if '=' in line)

    def test_the_unit_stops_with_compose_and_starts_in_dependency_order(self):
        unit = self.unit()
        self.assertIn(f"{stack.COMPOSE} stop", unit['ExecStop'])
        self.assertIn(f"{stack.COMPOSE} up --detach --no-recreate --pull never --wait", unit['ExecStart'])
        self.assertIn(f'flock -n -E 0 {stack.SERVER_RUNTIME}/.up.lock', unit['ExecStart'])
        self.assertIn('exec 9>__RUNTIME__/.up.lock', stack.UP_SCRIPT)  # the same lock the up script holds
        self.assertEqual((unit['Type'], unit['RemainAfterExit']), ('oneshot', 'yes'))  # active, so shutdown runs ExecStop
        self.assertIn('docker.service', unit['After'])
        self.assertNotIn('Requires', unit)  # live-restore: a daemon restart must not stop the stack
        self.assertEqual(unit['WantedBy'], 'multi-user.target')
        self.assertNotIn('%', stack.BOOT_UNIT)  # systemd specifiers

    def test_up_installs_enables_and_activates_the_unit_after_the_rollout(self):
        import base64
        import re
        script = stack.up_script(TOOLS_IMAGE)
        encoded = re.search(r'echo ([A-Za-z0-9+/=]+) \| base64 -d \| cmp', script).group(1)
        self.assertEqual(base64.b64decode(encoded).decode(), stack.BOOT_UNIT)
        written = script.index('> __RUNTIME__/applied-generation'.replace('__RUNTIME__', stack.SERVER_RUNTIME))
        for step in ('systemctl daemon-reload', f'systemctl enable --quiet {stack.BOOT_NAME}',
                     f'systemctl start {stack.BOOT_NAME}'):
            self.assertLess(written, script.index(step), step)
        self.assertEqual(subprocess.run(['bash', '-n'], input=script, text=True).returncode, 0)

    def test_boot_checks(self):
        self.assertEqual(stack.boot_checks('enabled\nactive\n'), {'boot_unit': True})
        for text in ('disabled\ninactive\n', 'enabled\ninactive\n', '', 'not-found\n'):
            self.assertEqual(stack.boot_checks(text), {'boot_unit': False}, text)

    def test_reboot_check_refuses_without_an_active_unit(self):
        def run(target, script, operation, stage, **_):
            if stage != 'boot_unit':
                raise AssertionError(f'{stage} was sent without an active boot unit')
            return 'enabled\ninactive\n'
        with mock.patch.object(stack.remote, 'run', side_effect=run):
            with self.assertRaises(stack.CheckFailed):
                stack.reboot_check({}, {})

    def test_deploy_checks_the_unit(self):
        source = (ROOT/'scripts/deploy/stack.py').read_text()
        body = source[source.index('def run_deploy('):source.index('def reconcile(')]
        self.assertIn('boot_checks(remote.run(target, BOOT_CHECK', body)


if __name__ == '__main__':
    unittest.main()

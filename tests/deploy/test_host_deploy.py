"""Deploy-target tooling (scripts/deploy): target guards, inventory parsing and the host baseline's rendering and checks.
Nothing here contacts a host; recorded host states are fed to the pure functions."""
import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import cloudflare_ranges  # noqa: E402
import host_setup  # noqa: E402
import inventory  # noqa: E402
import remote  # noqa: E402

CONFIG = host_setup.load_config()
CIDRS = cloudflare_ranges.pinned(CONFIG)


def b(text):
    return base64.b64encode(text.encode()).decode()


def healthy_facts(config=CONFIG, cidrs=CIDRS):
    """The state a converged host reports, written the way STATE prints it."""
    packages = ''.join(f'{n}={v}\n' for n, v in config['packages'].items())
    forward = '-P FORWARD DROP\n-A FORWARD -j DOCKER-USER\n-A FORWARD -j DOCKER-FORWARD\n'
    return {
        'docker_version': config['docker_server_version'], 'compose_version': config['compose_version'],
        'package_versions': b(packages), 'held': b('\n'.join(config['packages'])), 'daemon_json': b(host_setup.daemon_json(config)),
        'data_mount': f"/dev/sdb,{config['data_volume']['fstype']},{config['data_volume']['mount']}", 'data_wwn': config['data_volume']['wwn'],
        'data_fstab': '1', 'docker_root': config['daemon']['data-root'], 'containerd_root': config['data_volume']['containerd_root'],
        'swap_kib': str(config['swap_mib'] * 1024 - 4), 'swapfile_mode': '600', 'swap_fstab': '1', 'swappiness': str(config['swappiness']),
        'forward': b(forward), 'docker_user': b('-N DOCKER-USER\n' + '\n'.join(host_setup.docker_user_rules(config, list(cidrs)))),
        'input': b('-P INPUT ACCEPT\n' + '\n'.join(host_setup.INPUT_RULES)), 'rules_v4': b(host_setup.rules_v4(config, list(cidrs))),
        'default_interface': config['external_interface'], 'ipv6_global': '0', 'private_mode': '700:root:root',
        'layout_dirs': 'runtime,repo,backups,',
        'journald_max': config['journald_system_max_use'], 'core_pattern': '|/bin/false', 'apport': 'enabled=0',
    }


NETWORK_OK = {'inter_container': 'ok', 'egress': 'ok'}


class HostChecks(unittest.TestCase):
    def test_converged_host_passes_every_check(self):
        results = host_setup.checks(CONFIG, CIDRS, healthy_facts(), NETWORK_OK)
        self.assertEqual([name for name, ok in results.items() if not ok], [])
        self.assertEqual(len(results), 19)  # keytool left with the stand-in identity's trust store (Phase 10)

    def test_each_defect_fails_its_named_check(self):
        oracle_forward = b('-P FORWARD ACCEPT\n-A FORWARD -j DOCKER-USER\n-A FORWARD -j REJECT --reject-with icmp-host-prohibited\n')
        defects = {
            'forward_reject_absent': {'forward': oracle_forward},
            'docker_version': {'docker_version': '29.9.3'},
            'packages_pinned': {'package_versions': b('docker-ce=5:29.9.3-1~ubuntu.22.04~jammy\n')},
            'packages_held': {'held': b('docker-ce\n')},
            'daemon_json': {'daemon_json': b('{"log-driver": "json-file"}')},
            'swap': {'swapfile_mode': '644'},
            'data_volume': {'data_mount': '/dev/sda1,ext4,/'},
            'data_roots': {'docker_root': '/var/lib/docker'},
            'docker_user_policy': {'docker_user': b('-N DOCKER-USER\n')},
            'input_ports': {'input': b('-A INPUT -j ACCEPT')},
            'rules_persisted': {'rules_v4': b('*filter\nCOMMIT\n')},
            'external_interface': {'default_interface': 'eth0'},
            'no_global_ipv6': {'ipv6_global': '1'},
            'layout': {'private_mode': '755:root:root'},
            'layout ': {'layout_dirs': 'runtime,repo,backups,stray-private,'},
            'journald': {'journald_max': ''},
            'no_crash_reports': {'core_pattern': '|/usr/share/apport/apport -p%p'},
            'no_crash_reports ': {'core_pattern': 'core'},
            'no_crash_reports  ': {'apport': 'enabled=1'},
            'no_crash_reports   ': {'apport': ''},
        }
        for name, change in defects.items():
            with self.subTest(name):
                results = host_setup.checks(CONFIG, CIDRS, {**healthy_facts(), **change}, NETWORK_OK)
                self.assertEqual([n for n, ok in results.items() if not ok], [name.strip()])
        results = host_setup.checks(CONFIG, CIDRS, healthy_facts(), {'inter_container': 'ok'})
        self.assertEqual([n for n, ok in results.items() if not ok], ['container_network'])

    def test_interface_scoped_forward_reject_is_not_the_oracle_rule(self):
        forward = b('-A FORWARD -i docker0 -o docker0 -j REJECT\n')
        self.assertTrue(host_setup.checks(CONFIG, CIDRS, {**healthy_facts(), 'forward': forward}, NETWORK_OK)['forward_reject_absent'])


class Firewall(unittest.TestCase):
    def test_only_allowed_sources_reach_https_ports(self):
        rules = host_setup.docker_user_rules(CONFIG, ['203.0.113.0/24'])
        self.assertEqual(rules, [
            '-A DOCKER-USER -m conntrack --ctstate RELATED,ESTABLISHED -j RETURN',
            '-A DOCKER-USER ! -i enp0s6 -j RETURN',
            '-A DOCKER-USER -s 203.0.113.0/24 -i enp0s6 -p tcp -m multiport --dports 80,443 -j RETURN',
            '-A DOCKER-USER -i enp0s6 -j DROP'])
        with self.assertRaisesRegex(ValueError, 'allowed_cidrs'):
            host_setup.docker_user_rules(CONFIG, [])

    def test_rules_keep_oracle_rules_and_drop_only_the_forward_reject(self):
        rules = host_setup.rules_v4(CONFIG, CIDRS)
        self.assertNotIn('-A FORWARD', rules)
        self.assertEqual(rules.count('-A InstanceServices'), 15)
        self.assertIn('-A OUTPUT -d 169.254.0.0/16 -j InstanceServices', rules)
        for rule in host_setup.INPUT_RULES:
            self.assertIn(rule + '\n', rules)
        self.assertTrue(rules.rstrip().endswith('COMMIT'))
        self.assertNotIn('--dport 443', rules)  # INPUT never opens https: published ports go through DOCKER-USER


class Rendering(unittest.TestCase):
    def test_converge_script_is_valid_bash_and_carries_every_pin(self):
        script = host_setup.converge_script(CONFIG, CIDRS)
        subprocess.run(['bash', '-n'], input=script.encode(), check=True)
        for name, version in CONFIG['packages'].items():
            self.assertIn(f'{name}={version}', script)
        self.assertIn(CONFIG['docker_apt']['key_fingerprint'], script)
        subprocess.run(['bash', '-n'], input=host_setup.STATE.encode(), check=True)
        subprocess.run(['bash', '-n'], input=host_setup.network_check_script(CONFIG).encode(), check=True)

    def test_data_volume_move_stops_every_container_before_copying(self):
        # live-restore keeps containers running through `systemctl stop docker`; copying then takes a running database.
        # No host is contacted in this suite, so the guard is the order of the rendered steps.
        script = host_setup.converge_script(CONFIG, CIDRS)
        stop_containers = script.index('docker ps -q | xargs -r docker stop')
        still_running = script.index('error=data_volume_containers_running')
        stop_daemons = script.index('systemctl stop docker.socket docker containerd')
        no_shims = script.index('error=data_volume_shims_running')
        first_copy = script.index('cp -a $mnt/. $tmp/')
        self.assertLess(stop_containers, still_running)
        self.assertLess(still_running, stop_daemons)
        self.assertLess(stop_daemons, no_shims)
        self.assertLess(no_shims, first_copy)

    def test_server_version_matches_package_pin(self):
        self.assertIn(':' + CONFIG['docker_server_version'] + '-', CONFIG['packages']['docker-ce'])
        self.assertTrue(CONFIG['packages']['docker-compose-plugin'].startswith(CONFIG['compose_version'] + '-'))

    def test_config_holds_no_target_address_or_key(self):
        text = (ROOT/'config/deploy/oracle-staging.json').read_text()
        self.assertNotIn('ssh_key_path', text)
        self.assertNotIn('"host"', text)


class TargetGuards(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.key = Path(self.dir.name)/'k'
        self.key.write_text('x')
        self.key.chmod(0o600)
        self.target = Path(self.dir.name)/'t.json'
        self.target.write_text(json.dumps(dict(schema_version=1, name='t', host='192.0.2.1', user='u', ssh_key_path=str(self.key))))
        os.environ['MAPS_DEPLOY_TARGET'] = str(self.target)
        self.addCleanup(os.environ.pop, 'MAPS_DEPLOY_TARGET')

    def kind(self):
        with self.assertRaises(remote.RemoteError) as caught:
            remote.load_target()
        return caught.exception.kind

    def test_valid_target_loads(self):
        self.assertEqual(remote.load_target()['host'], '192.0.2.1')

    def test_open_key_is_refused(self):
        self.key.chmod(0o644)
        self.assertEqual(self.kind(), 'key_permissions_open')

    def test_missing_key_and_fields_are_refused(self):
        self.key.unlink()
        self.assertEqual(self.kind(), 'key_missing')
        self.target.write_text('{"schema_version": 1}')
        self.assertEqual(self.kind(), 'target_invalid')


class Inventory(unittest.TestCase):
    def test_parse_and_needs(self):
        facts = inventory.files.facts('arch=aarch64\ncpus=4\nmem_kib=24000000\nroot_avail_kib=45000000\n'
                                'sudo_noninteractive=yes\nssh_password_auth=no\nnoise line\n')
        self.assertEqual(inventory.check(facts), [])
        self.assertEqual(inventory.check({**facts, 'arch': 'x86_64', 'cpus': 'x'}), ['arch', 'cpus>=4'])


class RemoteScripts(unittest.TestCase):
    SCRIPT = 'echo before\ncat > /dev/null\necho after\nexit 7\n'

    def test_wrapper_keeps_inner_stdin_readers_from_swallowing_the_script(self):
        """`cat` stands in for `docker compose exec`: under `bash -s` it eats the rest of the script."""
        swallowed = subprocess.run(['bash', '-s'], input=self.SCRIPT.encode(), capture_output=True)
        self.assertEqual((swallowed.stdout, swallowed.returncode), (b'before\n', 0))
        wrapped = subprocess.run(['sh', '-c', remote.wrapper(root=False)], input=self.SCRIPT.encode(), capture_output=True)
        self.assertEqual((wrapped.stdout, wrapped.returncode), (b'before\nafter\n', 7))

    def test_root_wrapper_uses_non_interactive_sudo(self):
        self.assertTrue(remote.wrapper(root=True).startswith('sudo -n bash -c '))

    def failing_run(self, **kwargs):
        """remote.run against a local shell standing in for ssh; the script fails with a known stderr line."""
        from unittest import mock
        import io
        with tempfile.TemporaryDirectory() as root, mock.patch.object(remote, 'ROOT', Path(root)), \
                mock.patch.object(remote, 'STDERR_DIR', Path(root)/'evidence/deploy/remote-stderr'), \
                mock.patch.object(remote, 'ssh_argv', return_value=['sh', '-c']), \
                mock.patch('sys.stderr', new_callable=io.StringIO) as logged:
            with self.assertRaises(remote.RemoteError) as caught:
                remote.run({}, 'echo out\necho "docker: no such service: relase" >&2\nexit 3\n', 'op', 'stage', **kwargs)
            kept = sorted((Path(root)/'evidence/deploy/remote-stderr').glob('*.stderr')) \
                if (Path(root)/'evidence/deploy/remote-stderr').is_dir() else []
            files = [(f.read_text(), oct(f.stat().st_mode & 0o777)) for f in kept]
            return caught.exception.kind, json.loads(logged.getvalue().strip().splitlines()[-1]), files

    def test_a_failed_call_keeps_its_stderr_privately_and_logs_only_the_path(self):
        kind, record, files = self.failing_run()
        self.assertEqual(kind, 'remote_failed')
        self.assertEqual(files, [('docker: no such service: relase\n', '0o600')])
        self.assertTrue(record['stderr_path'].startswith('evidence/deploy/remote-stderr/'))
        self.assertNotIn('relase', json.dumps(record))  # the log line never carries the text itself

    def test_a_call_that_may_echo_secrets_keeps_nothing(self):
        kind, record, files = self.failing_run(retain_stderr=False)
        self.assertEqual((kind, files, 'stderr_path' in record), ('remote_failed', [], False))

    def test_every_secret_bearing_call_opts_out(self):
        """Calls whose remote stderr could echo a password, OTP or upload credential never keep it."""
        import ast
        secret = {('stack_up', 'compose_up'), ('stack_secrets', None), ('stack_backup', 'dump_upload'),
                  ('stack_restore_check', 'restore'), ('origin_certificate', 'install')}
        found = set()
        for path in (ROOT/'scripts/deploy').glob('*.py'):
            for node in ast.walk(ast.parse(path.read_text())):
                if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == 'run'
                        and isinstance(node.func.value, ast.Name) and node.func.value.id == 'remote' and len(node.args) >= 4):
                    continue
                operation = node.args[2].value if isinstance(node.args[2], ast.Constant) else None
                stage = node.args[3].value if isinstance(node.args[3], ast.Constant) else None
                key = next((k for k in secret if k[0] == operation and k[1] in (stage, None)), None)
                if key:
                    found.add(key)
                    opted = [k for k in node.keywords if k.arg == 'retain_stderr']
                    self.assertTrue(opted and isinstance(opted[0].value, ast.Constant) and opted[0].value.value is False,
                                    f'{path.name}:{node.lineno} {operation}/{stage} keeps stderr')
        self.assertEqual(found, secret)  # every listed call still exists, so the list cannot go stale silently


class PlanStructure(unittest.TestCase):
    def test_ten_or_more_phases_are_ordered_by_number(self):
        # As text, Phase10 sorts before Phase2; the guard once rejected a valid 11-phase plan for that reason.
        import validate_plan
        from unittest import mock
        with tempfile.TemporaryDirectory() as plan:
            Path(plan, 'README.md').write_text('x')
            for number in range(1, 12):
                phase = Path(plan, f'Phase{number}_X')
                phase.mkdir()
                for name in validate_plan.PHASE_FILES:
                    (phase/name).write_text('x')
            with mock.patch.object(validate_plan, 'PLAN', Path(plan)):
                self.assertEqual(validate_plan.structure(), [])
                Path(plan, 'Phase7_X').rename(Path(plan, 'Phase12_X'))
                self.assertEqual(len(validate_plan.structure()), 1)


if __name__ == '__main__':
    unittest.main()

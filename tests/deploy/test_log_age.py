"""The 14-day limit on the services' logs on the server (docs/development/TELEMETRY-RETENTION-POLICY-DRAFT.md, section 2)."""
import datetime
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
import log_age  # noqa: E402
import operate  # noqa: E402
import stack  # noqa: E402

NOW = datetime.datetime(2027, 1, 20, 12, tzinfo=datetime.timezone.utc)
CONFIG = json.loads((ROOT/'config/deploy/oracle-staging.json').read_text())
IDS = {'edge': 'a' * 64, 'valhalla': 'b' * 64}


def line(days_old, text):
    at = NOW - datetime.timedelta(days=days_old)
    return json.dumps({'log': text + '\n', 'stream': 'stderr', 'time': at.strftime('%Y-%m-%dT%H:%M:%S.123456789Z')}) + '\n'


class Server(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root, self.driver = Path(folder.name), 'json-file'
        self.logs = {}
        for name, one in IDS.items():
            self.logs[name] = self.root/one/f'{one}-json.log'
            self.logs[name].parent.mkdir()
            self.logs[name].write_text(line(1, name + ' new'))

    def docker(self, *args):
        if args[0] == 'ps':
            self.assertIn('label=com.docker.compose.project=maps-staging', args)
            self.assertIn('--all', args)  # a stopped container keeps its log
            return '\n'.join(IDS.values()) + '\n'
        return ''.join(f'/{name} {self.driver} {path}\n' for name, path in self.logs.items())

    def run_it(self, *args):
        with mock.patch.object(log_age, 'docker', self.docker), mock.patch.object(log_age, 'now', lambda: NOW), \
                mock.patch('builtins.print') as said:
            code = log_age.main(['maps-staging', '14', *args])
        return code, dict(part.split('=') for part in ' '.join(c.args[0] for c in said.call_args_list).split() if '=' in part)

    def test_only_lines_older_than_the_limit_go(self):
        self.logs['edge'].write_text(line(30, 'a') + line(14.01, 'b') + line(13.99, 'c') + line(0, 'd'))
        inode, mode = self.logs['edge'].stat().st_ino, self.logs['edge'].stat().st_mode
        code, said = self.run_it()
        self.assertEqual((code, said['late'], said['containers']), (0, '0', '2'))
        self.assertEqual(self.logs['edge'].read_text(), line(13.99, 'c') + line(0, 'd'))
        self.assertEqual(self.logs['valhalla'].read_text(), line(1, 'valhalla new'))
        # The Docker daemon holds this file open, so it must stay the same file.
        self.assertEqual((self.logs['edge'].stat().st_ino, self.logs['edge'].stat().st_mode), (inode, mode))

    def test_the_rotated_file_is_limited_too(self):
        rotated = Path(str(self.logs['edge']) + '.1')
        rotated.write_text(line(40, 'x') + line(20, 'y'))
        self.assertEqual(self.run_it()[0], 0)
        self.assertEqual(rotated.read_text(), '')

    def test_a_line_written_meanwhile_is_kept(self):
        self.logs['edge'].write_text(line(30, 'a') + line(1, 'b'))
        real = log_age.first_kept

        def slow(handle, cutoff):
            found = real(handle, cutoff)
            if handle.name == str(self.logs['edge']):
                with self.logs['edge'].open('a') as daemon:
                    daemon.write(line(0, 'late arrival'))
            return found
        with mock.patch.object(log_age, 'first_kept', slow):
            self.run_it()
        self.assertEqual(self.logs['edge'].read_text(), line(1, 'b') + line(0, 'late arrival'))

    def test_the_daemon_goes_on_writing_after_a_trim(self):
        self.logs['edge'].write_text(line(30, 'a') * 50 + line(1, 'b'))
        with self.logs['edge'].open('a') as daemon:
            self.run_it()
            daemon.write(line(0, 'c'))
        self.assertEqual(self.logs['edge'].read_text(), line(1, 'b') + line(0, 'c'))

    def test_the_check_reports_and_changes_nothing(self):
        for days, late in ((14.9, '0'), (15.1, '1')):  # up to a day over: the job runs once a day
            self.logs['edge'].write_text(line(days, 'a') + line(1, 'b'))
            before = self.logs['edge'].read_text()
            code, said = self.run_it('--check')
            self.assertEqual((code, said['late'], said['oldest_days'], self.logs['edge'].read_text()), (0, late, str(int(days)), before))

    def test_a_log_it_cannot_limit_is_refused_by_name(self):
        self.driver = 'local'
        self.assertEqual(self.run_it()[0], 1)
        self.driver, self.logs['edge'] = 'json-file', self.root/'passwd'
        (self.root/'passwd').write_text(line(30, 'not a container log'))
        self.assertEqual(self.run_it()[0], 1)
        self.assertEqual((self.root/'passwd').read_text(), line(30, 'not a container log'))


class Schedule(unittest.TestCase):
    def test_every_service_writes_a_log_the_job_can_limit(self):
        """The server's Docker writes another kind of log by default, which the job refuses: one service without the setting
        stops it for all. On 25 December 2026 that was secrets-init, seen on the server before the first ship of the job."""
        services = json.loads((ROOT/'deploy/compose.production.json').read_text())['services']
        self.assertEqual(set(services), stack.expected_services())
        self.assertEqual({name: s.get('logging') for name, s in services.items()},
                         dict.fromkeys(services, {'driver': 'json-file', 'options': {'max-size': '5m', 'max-file': '2'}}))

    def test_the_limit_is_the_adopted_one_and_reaches_the_server(self):
        self.assertEqual(CONFIG['service_log_days'], 14)
        files = stack.log_files(CONFIG)
        self.assertEqual(files['/opt/maps/logs/log_age.py'], (ROOT/'scripts/deploy/log_age.py').read_text())
        self.assertIn('/opt/maps/logs/log_age.py maps-staging 14\n', files['/etc/systemd/system/maps-log-age.service'])
        self.assertIn('OnCalendar=daily\nPersistent=true\n', files['/etc/systemd/system/maps-log-age.timer'])

    def test_installing_runs_it_once_and_starts_the_timer(self):
        with tempfile.TemporaryDirectory() as folder:
            log, stub = Path(folder)/'log', Path(folder)/'systemctl'
            stub.write_text(f'#!/bin/sh\necho "$*" >> "{log}"\n')
            stub.chmod(0o755)
            script = stack.log_schedule_script(CONFIG).replace('/opt/maps/logs', folder + '/logs').replace('/etc/systemd/system', folder)
            subprocess.run(['bash', '-c', script], check=True, env={**os.environ, 'PATH': f'{folder}:{os.environ["PATH"]}'})
            self.assertEqual((Path(folder)/'logs/log_age.py').read_text(), (ROOT/'scripts/deploy/log_age.py').read_text())
            self.assertEqual(log.read_text().splitlines(), ['daemon-reload', 'enable --quiet maps-log-age.timer',
                                                            'restart maps-log-age.timer', 'start maps-log-age.service'])

    def test_the_check_needs_the_timer_and_no_late_line(self):
        good = 'timer=active\nenabled=enabled\noldest_days=3 late=0 containers=13\n'
        self.assertEqual(operate.log_checks(good), {'log_timer': True, 'log_age': True})
        for old, new, name in (('timer=active', 'timer=inactive', 'log_timer'), ('enabled=enabled', 'enabled=disabled', 'log_timer'),
                               ('late=0', 'late=1', 'log_age'), ('containers=13', 'containers=0', 'log_age'),
                               ('oldest_days=3 late=0 containers=13\n', '', 'log_age')):
            with self.subTest(new=new):
                self.assertFalse(operate.log_checks(good.replace(old, new))[name])


if __name__ == '__main__':
    unittest.main()

"""scripts/deploy/preflight.py over tiny repositories made here, with the real ci.py, repository guard and outcome runner.

Of 13 failed hosted checks, 11 were in the guard or these two suites, some because a test read an ignored file (CP-110)."""
import contextlib
import io
import json
import os
import signal
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import preflight  # noqa: E402  (puts scripts/dev on the path)
import labouffe_ui  # noqa: E402
import ship  # noqa: E402

HOST = 'preflight-made-up.invalid'
PLAN = 'docs/deployment/OracleStagingDeployment'
PIN = 'apps/web/labouffe-ui.pin.json'
PACKAGES = ('apps/web/.labouffe-ui', 'apps/web/node_modules/@labouffe/ui')  # built, and installed from that build


def test_file(body='pass'):
    lines = ''.join(f'        {line}\n' for line in body.split('\n'))
    return ('import os, signal, time, unittest\nfrom pathlib import Path\n\n\nclass Made(unittest.TestCase):\n'
            '    def test_made(self):\n' + lines)


SLEEPS = test_file("Path(os.environ['PREFLIGHT_MARKER']).write_text(str(os.getpid()))\ntime.sleep(60)")
# A driver for runs that are signalled: the real module over the scratch repository.
DRIVER = '''import signal, sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, sys.argv[1])
import preflight
repo, sha = Path(sys.argv[2]), sys.argv[3]
preflight.ROOT, preflight.RECORDS = repo, repo/'evidence/preflight'
signal.signal(signal.SIGINT, signal.default_int_handler)
if sys.argv[4] == 'preflight':
    sys.exit(0 if preflight.preflight(sha) else 1)
import ship
ship.RECEIPTS = repo/'evidence/ship'
ship.nothing_to_ship = lambda sha: None
ship.refuse_measurement = lambda: None
ship.shared_folder = lambda: repo/'evidence/shared'
ship.run = lambda argv, check=True: ''
ship.full_sha = lambda ref: sha
ship.subprocess = SimpleNamespace(run=lambda *a, **k: SimpleNamespace(returncode=0))
sys.argv = ['ship.py']
sys.exit(ship.main())
'''


def gone(pid):
    """Ended within 10 s, far less than the check sleeps. A killed process answers until launchd has cleared it, some 20 ms."""
    end = time.monotonic()+10
    while time.monotonic() < end:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


class Scratch(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name).resolve()
        self.repo, self.work, self.marker = self.tmp/'repo', self.tmp/'work', self.tmp/'marker'
        self.work.mkdir()
        key = self.tmp/'key'
        key.write_text('')
        key.chmod(0o600)
        target = self.tmp/'target.json'
        target.write_text(json.dumps(dict(schema_version=1, name='made', host=HOST, user='u', ssh_key_path=str(key))))
        for patch in (mock.patch.object(preflight, 'ROOT', self.repo),
                      mock.patch.object(preflight, 'RECORDS', self.repo/'evidence/preflight'),
                      mock.patch.object(tempfile, 'tempdir', str(self.work)),
                      mock.patch.dict(os.environ, MAPS_DEPLOY_TARGET=str(target), PREFLIGHT_MARKER=str(self.marker))):
            patch.start()
            self.addCleanup(patch.stop)

    def git(self, *args):
        return subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c',
                               'commit.gpgsign=false', *args], cwd=self.repo, capture_output=True, text=True,
                              check=True).stdout.strip()

    def install(self, text='package\n', only=PACKAGES):
        """Put a package in the checkout's ignored folders; return the pin that names it."""
        for name in only:
            (self.repo/name).mkdir(parents=True, exist_ok=True)
            (self.repo/name/'index.js').write_text(text)
        return json.dumps({**labouffe_ui.SOURCE, 'commit': 'c'*40, 'version': '1.0.0',
                           'tree_sha256': labouffe_ui.tree_sha256(self.repo/only[0])})

    def commit(self, files=()):
        made = {'scripts/dev/'+name: (ROOT/'scripts/dev'/name).read_text()
                for name in ('ci.py', 'repository_guard.py', 'unittest_outcomes.py')}
        made.update({'.gitignore': 'evidence/\n__pycache__/\nignored.json\n*.pem\n.labouffe-ui/\nnode_modules/\n', PIN: self.install(), f'{PLAN}/README.md': 'plan\n',
                     'Makefile': 'contracts-check:\n\tpython3 tools/check.py\n', 'tools/check.py': '',
                     'tests/foundation/test_made.py': test_file(), 'tests/deploy/test_made.py': test_file()})
        made.update(files)
        self.repo.mkdir(exist_ok=True)
        if not (self.repo/'.git').exists():
            self.git('init', '--quiet')
        for name, text in made.items():
            (self.repo/name).parent.mkdir(parents=True, exist_ok=True)
            (self.repo/name).write_text(text)
        self.git('add', '-f', *made)
        self.git('commit', '--quiet', '-m', 'made')
        return self.git('rev-parse', 'HEAD')

    def preflight(self, sha):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            passed = preflight.preflight(sha)
        self.assertEqual(self.copies(), [])
        return passed, err.getvalue()

    def copies(self):
        return [p.name for p in self.work.glob('maps-preflight-*/*')]


class Checks(Scratch):
    def stops_a_ship(self, files):
        sha, asked = self.commit(files), []

        def github(*args, **kwargs):
            asked.append('github')
        with mock.patch.object(ship, 'run', lambda argv, check=True: asked.append(argv) or ''), \
                mock.patch.object(ship, 'subprocess', SimpleNamespace(run=lambda *a, **k: SimpleNamespace(returncode=0))), \
                mock.patch.object(ship, 'full_sha', return_value=sha), \
                mock.patch.object(ship, 'nothing_to_ship', return_value=None), \
                mock.patch.object(ship, 'refuse_measurement'), \
                mock.patch.object(ship, 'ensure_foundation', github), mock.patch.object(ship, 'wait', github), \
                contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(ship.Failed) as caught:
            ship.ship(skip_publish=False)
        self.assertEqual((caught.exception.kind, asked), ('preflight_failed', [['git', 'fetch', '-q', 'origin']]))
        return err.getvalue()

    def test_a_forbidden_file_stops_a_ship_before_any_github_call(self):
        self.assertIn('repository-guard (check_failed)', self.stops_a_ship({'deploy/made.pem': 'x'}))

    def test_a_failing_foundation_test_stops_a_ship_before_any_github_call(self):
        out = self.stops_a_ship({'tests/foundation/test_made.py': test_file('self.fail()')})
        self.assertIn('foundation (check_failed) test_made.Made.test_made', out)

    def test_a_check_finds_the_pinned_go_of_the_checkout_first(self):
        tool = self.repo/'.tools/go'/f"{preflight.ci.VERSIONS['go']}-darwin-arm64"/'go/bin/go'
        tool.parent.mkdir(parents=True)
        tool.write_text('')
        tool.chmod(0o755)
        sha = self.commit({'tests/foundation/test_made.py': test_file(f"import shutil\nself.assertEqual(shutil.which('go'), {str(tool)!r})")})
        self.assertIs(self.preflight(sha)[0], True)

    def test_a_test_that_reads_an_ignored_file_stops_a_ship(self):
        self.repo.mkdir()
        (self.repo/'ignored.json').write_text('{}')
        out = self.stops_a_ship({'tests/foundation/test_made.py': test_file("Path('ignored.json').read_text()")})
        self.assertIn('foundation (check_failed)', out)

    def test_the_working_folder_does_not_change_the_result(self):
        sha = self.commit()
        (self.repo/'tests/foundation/test_made.py').write_text(test_file('self.fail()'))
        (self.repo/'scripts/dev/repository_guard.py').write_text('raise SystemExit(1)\n')
        (self.repo/'made.key').write_text('')
        self.assertIs(self.preflight(sha)[0], True)

    def test_every_failed_check_is_reported_and_keeps_a_private_log(self):
        sha = self.commit({'tests/foundation/test_made.py': test_file('self.fail()'),
                           'tests/deploy/test_made.py': test_file('self.fail()'), 'tools/check.py': 'raise SystemExit(2)'})
        passed, out = self.preflight(sha)
        self.assertIs(passed, False)
        for name in ('foundation', 'deploy', 'contracts-check'):
            self.assertIn(f'preflight failed: {name} (check_failed)', out)
        logs = sorted((self.repo/'evidence/preflight/logs').glob('*/*.log'))
        self.assertEqual([p.stem for p in logs], sorted(preflight.CHECKS))
        self.assertEqual({stat.S_IMODE(p.stat().st_mode) for p in logs}, {0o600})

    def test_the_address_is_found_and_never_shown(self):
        sha = self.commit({'docs/notes.md': f'server {HOST}\n'})
        passed, out = self.preflight(sha)
        self.assertIs(passed, False)
        self.assertIn('plan-scan (check_failed)', out)
        kept = [p.read_text() for p in (self.repo/'evidence/preflight').rglob('*') if p.is_file()]
        self.assertIn('secret or target address in docs/notes.md', ''.join(kept))
        self.assertNotIn(HOST, out + ''.join(kept))

    def test_a_missing_target_file_is_a_named_failure(self):
        sha = self.commit()
        with mock.patch.dict(os.environ, MAPS_DEPLOY_TARGET=str(self.tmp/'absent.json')):
            passed, out = self.preflight(sha)
        self.assertIs(passed, False)
        self.assertIn('preflight failed: plan-scan (target_missing)', out)
        self.assertEqual(len(list((self.repo/'evidence/preflight/logs').glob('*/*.log'))), len(preflight.HOSTED))

    def test_a_check_over_its_time_limit_is_a_named_failure(self):
        sha = self.commit({'tests/foundation/test_made.py': SLEEPS})
        with mock.patch.object(preflight, 'CHECK_LIMIT', 3):
            passed, out = self.preflight(sha)
        self.assertIs(passed, False)
        self.assertIn('preflight failed: foundation (check_timeout)', out)
        self.assertEqual(out.count('preflight failed'), 1)
        self.assertTrue(gone(int(self.marker.read_text())))

    def test_checks_get_sigint_even_when_the_preflight_started_with_it_ignored(self):
        sha = self.commit({'tests/foundation/test_made.py':
                           test_file('self.assertNotEqual(signal.getsignal(signal.SIGINT), signal.SIG_IGN)')})
        previous = signal.signal(signal.SIGINT, signal.SIG_IGN)
        try:
            self.assertIs(self.preflight(sha)[0], True)
            self.assertEqual(signal.getsignal(signal.SIGINT), signal.SIG_IGN)
        finally:
            signal.signal(signal.SIGINT, previous)

    def test_the_commands_are_the_ones_ci_runs(self):
        commands = preflight.hosted_commands(ROOT, Path('/logs'))
        self.assertEqual(commands, {
            'repository-guard': ['python3', 'scripts/dev/repository_guard.py'],
            'foundation': ['python3', 'scripts/dev/unittest_outcomes.py', '--jobs=4', 'tests/foundation',
                           '/logs/foundation-outcomes.json'],
            'deploy': ['python3', 'scripts/dev/unittest_outcomes.py', '--jobs=4', 'tests/deploy', '/logs/deploy-outcomes.json'],
            'contracts-check': ['make', 'contracts-check']})

    def test_the_records_and_logs_are_ignored_by_git(self):
        path = 'evidence/deploy/oracle-staging/preflight/logs/x/foundation.log'
        self.assertEqual(subprocess.run(['git', 'check-ignore', '-q', path], cwd=ROOT).returncode, 0)


class Records(Scratch):
    def test_a_pass_is_recorded_and_reused(self):
        sha = self.commit()
        self.assertIs(self.preflight(sha)[0], True)
        record = json.loads((self.repo/f'evidence/preflight/{sha}.json').read_text())
        self.assertEqual((record['commit'], sorted(record['seconds'])), (sha, sorted(preflight.CHECKS)))
        # What pipeline_checks.py phase6 judges: the whole run, at least as long as its longest check.
        self.assertGreaterEqual(record['elapsed_seconds'], max(record['seconds'].values()))
        self.assertEqual(list((self.repo/'evidence/preflight/logs').iterdir()), [])
        with mock.patch.object(preflight, 'check', side_effect=AssertionError('ran again')):
            self.assertIs(self.preflight(sha)[0], True)

    def test_only_a_pass_record_of_the_same_commit_counts(self):
        sha = 'a'*40
        preflight.RECORDS.mkdir(parents=True)
        good = dict(kind='preflight', commit=sha, passed=True, seconds=dict.fromkeys(preflight.CHECKS, 1.0))
        cases = {'another commit': dict(good, commit='b'*40), 'corrupt': '{"kind": "pre', 'not an object': [good],
                 'foreign': dict(good, kind='ship'), 'failed': dict(good, passed=False),
                 'a check short': dict(good, seconds={'foundation': 1.0})}
        for name, record in {'good': good, **cases}.items():
            with self.subTest(name):
                preflight.record_path(sha).write_text(record if isinstance(record, str) else json.dumps(record))
                self.assertIs(preflight.passed_before(sha), name == 'good')

    def test_an_outdated_interface_package_stops_a_ship_even_after_a_recorded_pass(self):
        # 24 Dec 2026: the pin had changed, this Mac still held the old package, and the ship found out only after it had
        # published the images. The package is an ignored file, so it can change while the commit does not.
        sha = self.commit()
        self.assertIs(self.preflight(sha)[0], True)
        built, installed = PACKAGES
        for folders, kind in (((built,), 'build_differs_from_pin'), ((installed,), 'installed_differs_from_pin')):
            with self.subTest(kind):
                self.install()
                self.install('older\n', only=folders)
                with mock.patch.object(preflight, 'check', side_effect=AssertionError('went on')):
                    passed, said = self.preflight(sha)
                self.assertIs(passed, False)
                self.assertIn(kind, said)
                self.assertIn('python3 scripts/dev/labouffe_ui.py build && npm --prefix apps/web ci', said)
        self.install()
        self.assertIs(self.preflight(sha)[0], True)

    def test_the_package_is_compared_with_the_pin_of_the_commit_that_ships(self):
        # ship.py moves the checkout to that commit only later, so the working folder's pin can still be the old one.
        older = self.commit()
        newer = self.commit({PIN: self.install('newer\n')})
        self.git('checkout', '--quiet', older)
        self.install('newer\n')
        self.assertIs(self.preflight(newer)[0], True)
        self.install()
        self.assertIn('build_differs_from_pin', self.preflight(newer)[1])

    def test_a_missing_package_or_an_unreadable_pin_is_a_named_failure(self):
        sha = self.commit()
        (self.repo/PACKAGES[1]/'index.js').unlink()
        (self.repo/PACKAGES[1]).rmdir()
        self.assertIn('installed_absent', self.preflight(sha)[1])
        self.install()
        self.assertIn('pin_unreadable', self.preflight(self.commit({PIN: 'not a pin'}))[1])

    def test_a_failure_leaves_no_record(self):
        sha = self.commit({'tools/check.py': 'raise SystemExit(1)'})
        self.assertIs(self.preflight(sha)[0], False)
        self.assertFalse(preflight.record_path(sha).exists())

    def test_a_commit_that_cannot_be_copied_fails_by_name(self):
        self.commit()
        passed, out = self.preflight('0'*40)
        self.assertIs(passed, False)
        self.assertIn('copy_failed', out)

    def test_a_dead_owners_copy_is_removed_and_a_live_ones_kept(self):
        sha = self.commit()
        dead = subprocess.Popen(['true'])
        dead.wait()
        folder = preflight.copies_folder()
        for pid in (dead.pid, os.getppid()):
            (folder/f'{pid}-left').mkdir(parents=True)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertIs(preflight.preflight(sha), True)
        self.assertEqual(self.copies(), [f'{os.getppid()}-left'])


class Interrupted(Scratch):
    def interrupt(self, number, mode='preflight'):
        sha = self.commit({'tests/foundation/test_made.py': SLEEPS})
        self.marker.unlink(missing_ok=True)
        process = subprocess.Popen([sys.executable, '-c', DRIVER, str(ROOT/'scripts/deploy'), str(self.repo), sha, mode],
                                   env=dict(os.environ, TMPDIR=str(self.work)), stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
        self.addCleanup(process.kill)
        end = time.monotonic()+20
        while not (self.marker.exists() and self.marker.read_text()):
            self.assertIsNone(process.poll(), 'ended before its check ran')
            self.assertLess(time.monotonic(), end, 'the check never started')
            time.sleep(0.05)
        self.assertEqual(len(self.copies()), 1)
        process.send_signal(number)
        self.assertEqual(process.wait(timeout=30), -number)
        self.assertEqual(self.copies(), [])
        self.assertTrue(gone(int(self.marker.read_text())), 'a check is still running')
        self.assertFalse(list((self.repo/'evidence/preflight').glob('*.json')))

    def test_sigint_leaves_no_copy_and_no_check(self):
        self.interrupt(signal.SIGINT)

    def test_sighup_leaves_no_copy_and_no_check(self):
        self.interrupt(signal.SIGHUP)

    def test_sigterm_leaves_no_copy_and_no_check(self):
        self.interrupt(signal.SIGTERM)

    def test_sigterm_to_a_ship_cleans_up_and_still_writes_the_receipt(self):
        self.interrupt(signal.SIGTERM, 'ship')
        receipt = json.loads(next((self.repo/'evidence/ship').glob('*-ship.json')).read_text())
        self.assertEqual((receipt['error_kind'], receipt['stages'][-1]['name']), ('Terminated', 'preflight'))


if __name__ == '__main__':
    unittest.main()

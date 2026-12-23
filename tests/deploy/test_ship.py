"""scripts/deploy/ship.py: every wait is bounded, looks runs up by the full sha, and fails with a named error_kind.

On 5 December 2026 a shell chain asked `gh run list -c <short sha>`, which gh never matches, and waited four hours."""
import contextlib
import io
import json
import signal
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts/deploy'))
import ship  # noqa: E402

SHA = 'd291e50cc4ea21c536370541cf11a1a5e934da1a'


def preflight(passed=True):
    return mock.patch.object(ship.preflight, 'preflight', return_value=passed)


def pinned(stale=()):
    return mock.patch.object(ship, 'stale_pins', return_value=list(stale))


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


def gh(sequence):
    """A fake `ship.run` returning each listing in turn (the last one repeats)."""
    calls = []

    def fake(argv, check=True):
        calls.append(argv)
        return json.dumps(sequence[min(len(calls)-1, len(sequence)-1)])
    return fake, calls


class Wait(unittest.TestCase):
    def call(self, sequence, deadline=600, after=None):
        clock = Clock()
        fake, calls = gh(sequence)
        with mock.patch.object(ship, 'run', fake):
            return ship.wait('foundation.yml', SHA, deadline, after, clock.sleep, clock), calls

    def test_a_short_sha_is_refused_before_gh_is_asked(self):
        with self.assertRaises(AssertionError):
            ship.runs('foundation.yml', SHA[:9])

    def test_the_lookup_passes_the_full_sha(self):
        done = [{'databaseId': 7, 'status': 'completed', 'conclusion': 'success', 'createdAt': '2026-12-05T23:47:27Z'}]
        run_id, calls = self.call([done])
        self.assertEqual(run_id, 7)
        self.assertEqual(calls[0][calls[0].index('--commit')+1], SHA)

    def test_no_run_appearing_fails_as_missing_not_forever(self):
        with self.assertRaises(ship.Failed) as caught:
            self.call([[]])
        self.assertEqual(caught.exception.kind, 'foundation_missing')

    def test_a_run_that_never_finishes_times_out(self):
        running = [{'databaseId': 8, 'status': 'in_progress', 'conclusion': '', 'createdAt': '2026-12-05T23:47:27Z'}]
        with self.assertRaises(ship.Failed) as caught:
            self.call([running], deadline=300)
        self.assertEqual(caught.exception.kind, 'foundation_timeout')

    def test_a_failed_run_fails(self):
        failed = [{'databaseId': 9, 'status': 'completed', 'conclusion': 'failure', 'createdAt': '2026-12-05T23:47:27Z'}]
        with self.assertRaises(ship.Failed) as caught:
            self.call([failed])
        self.assertEqual(caught.exception.kind, 'foundation_failed')

    def test_runs_before_the_dispatch_are_ignored(self):
        old = {'databaseId': 1, 'status': 'completed', 'conclusion': 'success', 'createdAt': '2026-12-05T23:18:16Z'}
        new = {'databaseId': 2, 'status': 'completed', 'conclusion': 'success', 'createdAt': '2026-12-06T04:00:00Z'}
        run_id, _ = self.call([[old], [old, new]], after='2026-12-06T03:59:00Z')
        self.assertEqual(run_id, 2)

    def test_a_failed_poll_is_retried_not_fatal(self):
        # 7 Dec 2026: one failed `gh run list` while publish-images 47765037117 was running ended the ship; the run
        # itself went on to succeed.
        done = [{'databaseId': 5, 'status': 'completed', 'conclusion': 'success', 'createdAt': '2026-12-07T06:35:57Z'}]
        clock, calls = Clock(), []

        def flaky(argv, check=True):
            calls.append(argv)
            if len(calls) <= ship.POLL_FAILURES:
                raise ship.Failed('command_failed', 'gh run list')
            return json.dumps(done)
        with mock.patch.object(ship, 'run', flaky):
            self.assertEqual(ship.wait('publish-images.yml', SHA, 600, None, clock.sleep, clock), 5)
        self.assertEqual(len(calls), ship.POLL_FAILURES+1)

    def test_polls_that_keep_failing_end_as_unobservable(self):
        clock = Clock()

        def broken(argv, check=True):
            raise ship.Failed('command_failed', 'gh run list')
        with mock.patch.object(ship, 'run', broken):
            with self.assertRaises(ship.Failed) as caught:
                ship.wait('publish-images.yml', SHA, 600, None, clock.sleep, clock)
        self.assertEqual(caught.exception.kind, 'publish_images_unobservable')
        self.assertEqual(clock.now, ship.POLL*ship.POLL_FAILURES)


class Run(unittest.TestCase):
    def test_a_failed_command_keeps_its_stderr_privately_and_logs_only_the_path(self):
        import tempfile, io, contextlib, os, stat
        failed = ship.subprocess.CompletedProcess(['gh'], 1, stdout='', stderr='HTTP 502: Bad Gateway (api.github.com)\n')
        with tempfile.TemporaryDirectory() as temp, \
                mock.patch.object(ship.remote, 'STDERR_DIR', Path(temp)/'remote-stderr'), \
                mock.patch.object(ship.remote, 'ROOT', Path(temp)), \
                mock.patch.object(ship.subprocess, 'run', return_value=failed):
            err = io.StringIO()
            with contextlib.redirect_stderr(err), self.assertRaises(ship.Failed) as caught:
                ship.run(['gh', 'run', 'list', '--json', 'x'])
            record = json.loads(err.getvalue().strip().splitlines()[-1])
            kept = Path(temp)/record['stderr_path']
            self.assertEqual(kept.read_text(), 'HTTP 502: Bad Gateway (api.github.com)\n')
            self.assertEqual(stat.S_IMODE(os.stat(kept).st_mode), 0o600)
        self.assertEqual((record['operation'], record['stage'], record['error_kind']), ('ship', 'gh_run', 'command_failed'))
        self.assertEqual(caught.exception.kind, 'command_failed')
        # Whole phrases: the logged path holds a random hex run id, in which a bare '502' turns up about once in 200 runs.
        for private in ('HTTP 502', 'Bad Gateway', 'api.github.com'):
            self.assertNotIn(private, str(caught.exception) + err.getvalue())


def history(commits):
    """A fake `ship.run` answering git log/diff-tree for {sha: (author_email, parent, [paths])}."""
    def fake(argv, check=True):
        sha = argv[-1]
        email, parent, paths = commits[sha]
        if argv[:2] == ['git', 'log']:
            return f'{email} {parent}'
        if argv[:2] == ['git', 'diff-tree']:
            return '\n'.join(paths)
        raise AssertionError(argv)
    return fake


BOT, HUMAN = ship.PINS_AUTHOR, 'parthu@example.invalid'
PINS = ['deploy/pins/app.env', 'config/toolchain/stack-images.json', 'internal/nationaltiles/planetiler_pin.go']
A, B, C, D = ('a'*40, 'b'*40, 'c'*40, 'd'*40)


class EnsureFoundation(unittest.TestCase):
    """foundation-checks is manual: ship starts it for the commit it ships, but never invents one for an older commit."""

    def ensure(self, listing, sha, tip):
        fake, calls = gh([listing])
        with mock.patch.object(ship, 'run', fake):
            return ship.ensure_foundation(sha, tip), calls

    def test_a_commit_with_a_run_is_left_alone(self):
        got, calls = self.ensure([{'databaseId': 1, 'status': 'completed', 'conclusion': 'success', 'createdAt': 'x'}], SHA, SHA)
        self.assertEqual(got, 'existing')
        self.assertEqual(len(calls), 1, 'only the listing, no dispatch')

    def test_a_failed_run_is_replaced_and_awaited(self):
        """A billing refusal leaves a failed run; on 20 December 2026 ship took it as the verdict and stopped."""
        failed = {'databaseId': 1, 'status': 'completed', 'conclusion': 'failure', 'createdAt': 'a'}
        fresh = {'databaseId': 2, 'status': 'queued', 'conclusion': '', 'createdAt': 'b'}
        fake, calls = gh([[failed], None, [failed], [fresh, failed]])
        with mock.patch.object(ship, 'run', fake):
            got = ship.ensure_foundation(SHA, SHA, sleep=lambda _: None)
        self.assertEqual(got, 'dispatched')
        self.assertEqual(len(calls), 4, 'listing, dispatch, then two polls until the new run shows')

    def test_the_tip_without_a_run_is_dispatched_on_main(self):
        got, calls = self.ensure([], SHA, SHA)
        self.assertEqual(got, 'dispatched')
        self.assertEqual(calls[-1], ['gh', 'workflow', 'run', 'foundation.yml', '--ref', 'main'])

    def test_an_older_commit_without_a_run_fails_by_name(self):
        with self.assertRaises(ship.Failed) as caught:
            self.ensure([], SHA, 'a' * 40)
        self.assertEqual(caught.exception.kind, 'foundation_missing')

    def test_no_workflow_starts_by_itself(self):
        for path in sorted((Path(__file__).resolve().parents[2]/'.github/workflows').glob('*.yml')):
            triggers = [line for line in path.read_text().split('\njobs:')[0].splitlines() if not line.lstrip().startswith('#')]
            block = '\n'.join(triggers).split('\non:', 1)[1]
            self.assertEqual([x.strip() for x in block.splitlines() if x.strip() and not x.startswith(('permissions', 'concurrency', 'env'))][:1], ['workflow_dispatch:'], path.name)
            for automatic in ('push', 'pull_request', 'schedule', 'workflow_run'):
                self.assertNotIn(automatic, block, f'{path.name} would start on {automatic}')


class SupplyChainAfterPublish(unittest.TestCase):
    def ship(self, scan_fails):
        order = []

        def run(argv, check=True):
            order.append(argv[:3])
            if scan_fails and argv[:3] == ['gh', 'workflow', 'run'] and argv[3] == 'supply-chain.yml':
                raise ship.Failed('command_failed', 'gh')
            return ''
        with mock.patch.object(ship, 'run', run), preflight(), pinned(), \
                mock.patch.object(ship.subprocess, 'run', return_value=ship.subprocess.CompletedProcess([], 0)), \
                mock.patch.object(ship, 'full_sha', side_effect=[A, B]), \
                mock.patch.object(ship, 'ensure_foundation', return_value='existing'), \
                mock.patch.object(ship, 'wait', return_value=1), \
                mock.patch.object(ship, 'capabilities', return_value={}):
            ship.ship(skip_publish=False)
        return order

    def test_the_scan_starts_after_a_publish_and_before_the_deploy(self):
        calls = [c for c in self.ship(False) if c[:2] == ['gh', 'workflow']]
        self.assertEqual(len(calls), 2)

    def test_a_scan_that_cannot_start_does_not_stop_the_deploy(self):
        self.assertTrue(self.ship(True))


class PinsOfTheCommit(unittest.TestCase):
    """After a publish every pin must hold the inputs of the shipped commit, whether main moved or nothing was built."""

    def stale(self, **changed):
        inputs = dict.fromkeys(ship.pins.IMAGES, '1'*64)

        def show(argv, check=True):
            self.assertEqual(argv[:2], ['git', 'show'])
            name = argv[2].removeprefix('origin/main:deploy/pins/').removesuffix('.env')
            values = dict(TAG='t', DIGEST='sha256:'+'2'*64, SOURCE='s', COMMIT='c'*40, INPUTS=changed.get(name, '1'*64),
                          BUILT='2026-12-23T10:00:00Z')
            return ''.join(f'{name.upper()}_{key}={value}\n' for key, value in values.items())
        with mock.patch.object(ship.image_inputs, 'fingerprints', return_value=inputs) as read, \
                mock.patch.object(ship, 'run', show):
            found = ship.stale_pins(A)
        self.assertEqual(read.call_args.args[0], A)
        return found

    def test_only_a_pin_of_other_inputs_or_an_unreadable_one_is_stale(self):
        self.assertEqual(self.stale(), [])
        self.assertEqual(self.stale(valhalla='3'*64, app=''), ['app', 'valhalla'])


class TestedBase(unittest.TestCase):
    """--skip-publish deploys origin/main without foundation-checks unless ship asks for them. Foundation does not run on
    publish-images' own pins commits, so the commit whose CI must pass is the newest one that is not such a commit."""

    def base(self, commits, head):
        with mock.patch.object(ship, 'run', history(commits)):
            return ship.tested_base(head)

    def test_pins_commits_by_the_workflow_are_skipped(self):
        self.assertEqual(self.base({A: (BOT, B, PINS), B: (BOT, C, PINS), C: (HUMAN, D, ['scripts/deploy/ship.py'])}, A), C)

    def test_a_human_commit_is_its_own_base(self):
        self.assertEqual(self.base({A: (HUMAN, B, ['apps/web/src/map-assets/load.ts'])}, A), A)

    def test_a_bot_commit_touching_anything_else_is_not_skipped(self):
        self.assertEqual(self.base({A: (BOT, B, PINS + ['scripts/deploy/stack.py'])}, A), A)

    def test_a_human_commit_touching_only_pins_is_not_skipped(self):
        self.assertEqual(self.base({A: (HUMAN, B, PINS)}, A), A)


class SkipPublish(unittest.TestCase):
    def test_skip_publish_waits_for_foundation_on_the_tested_base_before_deploying(self):
        order = []
        with mock.patch.object(ship, 'run', lambda argv, check=True: order.append(argv[:2]) or ''), preflight(), \
                mock.patch.object(ship.subprocess, 'run', return_value=ship.subprocess.CompletedProcess([], 0)), \
                mock.patch.object(ship, 'full_sha', return_value=A), \
                mock.patch.object(ship, 'tested_base', return_value=C), \
                mock.patch.object(ship, 'ensure_foundation', return_value='existing'), \
                mock.patch.object(ship, 'wait', side_effect=lambda w, s, d: order.append(('wait', w, s))) as waited, \
                mock.patch.object(ship, 'capabilities', return_value={}):
            ship.ship(skip_publish=True)
        self.assertIn(('wait', 'foundation.yml', C), order)
        self.assertLess(order.index(('wait', 'foundation.yml', C)), order.index(['git', 'merge']))
        waited.assert_called_once()

    def test_a_failed_foundation_run_stops_the_deploy(self):
        deploys = []
        with mock.patch.object(ship, 'run', lambda argv, check=True: ''), preflight(), \
                mock.patch.object(ship.subprocess, 'run', side_effect=lambda argv, **k: deploys.append(argv) or
                                  ship.subprocess.CompletedProcess(argv, 0)), \
                mock.patch.object(ship, 'full_sha', return_value=A), \
                mock.patch.object(ship, 'tested_base', return_value=C), \
                mock.patch.object(ship, 'ensure_foundation', return_value='existing'), \
                mock.patch.object(ship, 'wait', side_effect=ship.Failed('foundation_failed', '1')):
            with self.assertRaises(ship.Failed) as caught:
                ship.ship(skip_publish=True)
        self.assertEqual(caught.exception.kind, 'foundation_failed')
        self.assertFalse([argv for argv in deploys if 'stack.py' in ' '.join(map(str, argv))])


class Capabilities(unittest.TestCase):
    def test_every_required_capability_must_be_available(self):
        # The live shape of 6 December 2026: capabilities sit under `features`.
        doc = {'api_version': 'v1', 'release': None, 'features': {
            'postal': {'available': True}, 'routing': {'available': True},
            'search': {'available': False, 'reason': 'DATA_RELEASE_UNAVAILABLE'}}}
        with self.assertRaises(ship.Failed) as caught:
            ship.capabilities(lambda url: json.dumps(doc))
        self.assertEqual(caught.exception.kind, 'capability_unavailable')
        self.assertIn('search', str(caught.exception))

    def test_available_capabilities_pass(self):
        features = {name: {'available': True} for name in ship.REQUIRED}
        self.assertEqual(ship.capabilities(lambda url: json.dumps({'features': features})), features)

    def test_the_request_names_a_client_and_http_errors_are_named(self):
        seen = []

        def refuse(request, timeout):
            seen.append(request.get_header('User-agent'))
            raise ship.urllib.error.HTTPError(request.full_url, 403, 'Forbidden', {}, None)
        with mock.patch.object(ship.urllib.request, 'urlopen', refuse):
            with self.assertRaises(ship.Failed) as caught:
                ship.capabilities()
        self.assertEqual(seen, [ship.USER_AGENT])  # never the default Python-urllib agent Cloudflare refuses
        self.assertEqual((caught.exception.kind, str(caught.exception)), ('capabilities_http', 'capabilities_http: 403'))

class ShipReceipt(unittest.TestCase):
    """Every ship leaves a receipt with the seconds of each stage, however it ends."""
    ORDER = ['fetch', 'preflight', 'foundation_run', 'foundation', 'dispatch', 'publish', 'fetch_pins', 'supply_chain_scan',
             'fast_forward', 'deploy', 'capabilities']

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)/'ship'
        self.clock, self.err = Clock(), io.StringIO()

    def ship(self, argv=(), wait=None, deploy_code=0, folder=None, checked=True, stale=()):
        def run(command, check=True):
            self.clock.sleep(1)
            return ''

        def waited(workflow, *args):
            self.clock.sleep(10)
            return {'foundation.yml': 11, 'publish-images.yml': 22}[workflow]

        def child(command, **kwargs):
            if 'deploy' in command:
                self.clock.sleep(100)
                return ship.subprocess.CompletedProcess(command, deploy_code)
            return ship.subprocess.CompletedProcess(command, 0)
        with mock.patch.object(ship, 'RECEIPTS', folder or self.folder), \
                mock.patch.object(ship.time, 'monotonic', self.clock), \
                mock.patch.object(ship.sys, 'argv', ['ship.py', *argv]), \
                mock.patch.object(ship, 'run', run), preflight(checked), pinned(stale), \
                mock.patch.object(ship.subprocess, 'run', child), \
                mock.patch.object(ship, 'full_sha', side_effect=[A, B]), \
                mock.patch.object(ship, 'tested_base', return_value=C), \
                mock.patch.object(ship, 'ensure_foundation', return_value='existing'), \
                mock.patch.object(ship, 'wait', wait or waited), \
                mock.patch.object(ship, 'capabilities', return_value={}), \
                contextlib.redirect_stderr(self.err), contextlib.redirect_stdout(io.StringIO()):
            return ship.main()

    def receipts(self):
        return [json.loads(path.read_text()) for path in sorted(self.folder.iterdir())]

    def only(self):
        found = self.receipts()
        self.assertEqual(len(found), 1)
        return found[0]

    def test_a_successful_ship_lists_every_stage_in_order_with_run_ids(self):
        self.assertEqual(self.ship(), 0)
        doc = self.only()
        self.assertEqual(sorted(doc), ['commit', 'elapsed_ms', 'error_kind', 'finished', 'kind', 'passed', 'schema_version',
                                       'skip_publish', 'stages', 'started'])
        self.assertEqual((doc['schema_version'], doc['kind'], doc['commit'], doc['passed'], doc['error_kind'], doc['skip_publish']),
                         (1, 'ship', A, True, None, False))
        for when in ('started', 'finished'):
            self.assertRegex(doc[when], r'^[0-9]{8}T[0-9]{6}Z$')
        self.assertEqual([s['name'] for s in doc['stages']], self.ORDER)
        self.assertEqual({s['name']: s['run_id'] for s in doc['stages'] if s['run_id'] is not None},
                         {'foundation': 11, 'publish': 22})
        times = {s['name']: s['elapsed_ms'] for s in doc['stages']}
        self.assertEqual((times['fetch'], times['foundation'], times['publish'], times['deploy']), (1000, 10000, 10000, 100000))
        self.assertEqual(doc['elapsed_ms'], sum(times.values()))
        self.assertTrue(all(s['error_kind'] is None for s in doc['stages']))
        self.assertTrue(list(self.folder.iterdir())[0].name.endswith('-ship.json'))

    def test_skip_publish_is_recorded(self):
        self.assertEqual(self.ship(['--skip-publish']), 0)
        doc = self.only()
        self.assertIs(doc['skip_publish'], True)
        self.assertEqual([s['name'] for s in doc['stages']],
                         ['fetch', 'preflight', 'foundation_run', 'foundation', 'fast_forward', 'deploy', 'capabilities'])

    def test_a_failed_preflight_is_the_last_stage_in_both_modes(self):
        for argv in ((), ('--skip-publish',)):
            with self.subTest(argv=argv):
                self.folder = self.folder.parent/f'preflight{len(argv)}'
                self.assertEqual(self.ship(argv, checked=False), 1)
                doc = self.only()
                self.assertEqual((doc['error_kind'], doc['commit'], doc['stages'][-1]['name'], doc['stages'][-1]['error_kind']),
                                 ('preflight_failed', A, 'preflight', 'preflight_failed'))
                self.assertEqual([s['name'] for s in doc['stages']], ['fetch', 'preflight'])

    def test_a_publish_that_left_an_old_pin_stops_before_the_deploy(self):
        self.assertEqual(self.ship(stale=['app']), 1)
        doc = self.only()
        self.assertEqual((doc['error_kind'], doc['stages'][-1]['name']), ('pins_not_committed', 'fetch_pins'))

    def test_a_failed_foundation_wait_is_the_last_stage(self):
        def fail(*args):
            self.clock.sleep(10)
            raise ship.Failed('foundation_failed', '33', run_id=33)
        self.assertEqual(self.ship(wait=fail), 1)
        doc = self.only()
        self.assertEqual((doc['passed'], doc['error_kind']), (False, 'foundation_failed'))
        self.assertEqual(doc['stages'][-1], dict(name='foundation', elapsed_ms=10000, run_id=33, error_kind='foundation_failed'))

    def test_wait_names_the_run_it_gave_up_on(self):
        for status, deadline, kind in (('completed', 600, 'foundation_failed'), ('in_progress', 60, 'foundation_timeout')):
            clock = Clock()
            fake, _ = gh([[{'databaseId': 9, 'status': status, 'conclusion': 'failure', 'createdAt': 'x'}]])
            with mock.patch.object(ship, 'run', fake), self.assertRaises(ship.Failed) as caught:
                ship.wait('foundation.yml', SHA, deadline, None, clock.sleep, clock)
            self.assertEqual((caught.exception.kind, caught.exception.run_id), (kind, 9))

    def test_a_failed_deploy_is_recorded(self):
        self.assertEqual(self.ship(deploy_code=2), 1)
        doc = self.only()
        self.assertEqual((doc['error_kind'], doc['stages'][-1]['name'], doc['stages'][-1]['error_kind']),
                         ('deploy_failed', 'deploy', 'deploy_failed'))

    def test_an_unexpected_exception_leaves_only_its_class_name(self):
        def fail(*args):
            raise ValueError('token=abc123')
        with self.assertRaises(ValueError):
            self.ship(wait=fail)
        doc = self.only()
        self.assertEqual((doc['passed'], doc['error_kind'], doc['stages'][-1]['error_kind']), (False, 'ValueError', 'ValueError'))
        self.assertNotIn('abc123', json.dumps(doc))

    def test_an_interruption_leaves_a_receipt(self):
        def interrupt(*args):
            raise KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            self.ship(wait=interrupt)
        self.assertEqual((self.only()['error_kind'], self.only()['stages'][-1]['name']), ('KeyboardInterrupt', 'foundation'))

    def test_sigterm_leaves_a_receipt_and_still_ends_by_the_signal(self):
        previous, sent = signal.getsignal(signal.SIGTERM), []

        class Killed(BaseException):
            pass

        def kill(pid, number):
            sent.append((number, signal.getsignal(number), len(list(self.folder.iterdir()))))
            raise Killed

        def terminate(*args):
            handler = signal.getsignal(signal.SIGTERM)
            handler(signal.SIGTERM, None)
        with mock.patch.object(ship.os, 'kill', kill), self.assertRaises(Killed):
            self.ship(wait=terminate)
        self.assertEqual(sent, [(signal.SIGTERM, signal.SIG_DFL, 1)])  # written first, then the default kill
        doc = self.only()
        self.assertEqual((doc['passed'], doc['error_kind'], doc['stages'][-1]['name']), (False, 'Terminated', 'foundation'))
        self.assertEqual(signal.getsignal(signal.SIGTERM), previous)

    def test_two_ships_in_one_second_keep_both_receipts(self):
        with mock.patch.object(ship, 'utc', return_value='20261222T000000Z'):
            self.ship()
            first = (self.folder/'20261222T000000Z-ship.json').read_bytes()
            self.ship(deploy_code=2)
        self.assertEqual((self.folder/'20261222T000000Z-ship.json').read_bytes(), first)
        self.assertEqual(sorted(p.name for p in self.folder.iterdir()),
                         ['20261222T000000Z-2-ship.json', '20261222T000000Z-ship.json'])

    def test_a_receipt_that_cannot_be_written_does_not_change_the_outcome(self):
        blocked = self.folder.parent/'file'
        blocked.write_text('')
        self.assertEqual(self.ship(folder=blocked/'ship'), 0)
        self.assertIn('ship receipt not written', self.err.getvalue())
        self.assertEqual(self.ship(deploy_code=2, folder=blocked/'ship'), 1)
        self.assertIn('ship failed: deploy_failed', self.err.getvalue())


class PinsPaths(unittest.TestCase):
    def test_a_pins_commit_may_touch_exactly_the_files_pins_syncs(self):
        import pins
        root = Path(__file__).resolve().parents[2]
        self.assertEqual(ship.PINS_PATHS, tuple(str(path.relative_to(root)) for path in pins.SYNCED.values()))


if __name__ == '__main__':
    unittest.main()

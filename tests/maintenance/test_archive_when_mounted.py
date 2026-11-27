import hashlib
import importlib.util
import json
from pathlib import Path
import plistlib
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parents[2] / 'scripts/maintenance'
spec = importlib.util.spec_from_file_location('archive_when_mounted', HERE / 'archive_when_mounted.py')
awm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(awm)

NOW = 2_000_000_000.0


class FakeRunner:
    """Stands in for the planner and mover; records what ran."""

    calls = []
    plan_files = 2
    plan_exit = 0
    move_result = {'status': 'passed', 'files_moved': 2, 'logical_bytes': 600, 'receipt': 'r.jsonl'}
    move_exit = 0
    tamper_plan = False

    def __init__(self, root, out):
        self.root, self.out = root, out

    def __call__(self, name, argv, timeout):
        type(self).calls.append((name, argv))
        if name == 'plan':
            if self.plan_exit:
                return self.plan_exit, '{\n  "operation": "archive_plan",\n  "stage": "probe",\n  "error": "docker_unavailable"\n}\n'
            plan = self.root / 'evidence/maintenance/external-archive/S/plan.json'
            plan.parent.mkdir(parents=True, exist_ok=True)
            plan.write_text(json.dumps({'files': ['x'] * self.plan_files}))
            sha = hashlib.sha256(plan.read_bytes()).hexdigest()
            if self.tamper_plan:
                plan.write_text('{}')
            body = {'operation': 'archive_plan', 'plan': str(plan), 'files': self.plan_files,
                    'logical_bytes': 300 * self.plan_files, 'kept_on_ssd': {'x': {'files': 1}}, 'plan_sha256': sha}
            return 0, json.dumps(body, indent=2) + '\n'
        progress = json.dumps({'stage': 'verified_archive', 'files': 10}) + '\n'
        return self.move_exit, progress + json.dumps(self.move_result) + '\n'


class ArchiveWhenMountedTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name).resolve()
        self.state = self.root / '.tools/maintenance/archive-when-mounted/state.json'
        FakeRunner.calls = []
        FakeRunner.plan_files, FakeRunner.plan_exit, FakeRunner.move_exit, FakeRunner.tamper_plan = 2, 0, 0, False
        FakeRunner.move_result = {'status': 'passed', 'files_moved': 2, 'logical_bytes': 600, 'receipt': 'r.jsonl'}

    def tearDown(self):
        self.tmp.cleanup()

    def once(self, cause=None, now=NOW, force=False):
        return awm.archive_once(self.root, self.state, force=force, volume=lambda: cause,
                                runner_for=FakeRunner, now_epoch=now)

    def read_state(self):
        return json.loads(self.state.read_text())

    def test_unmounted_drive_queues_the_run_and_moves_nothing(self):
        first = self.once('volume_not_mounted')
        second = self.once('volume_not_registered')
        self.assertEqual((first['status'], second['status']), ('deferred', 'deferred'))
        self.assertEqual(FakeRunner.calls, [])
        pending = self.read_state()['pending']
        self.assertEqual(pending['deferrals'], 2)
        self.assertEqual(pending['last_cause'], 'volume_not_registered')
        self.assertLess(pending['first_deferred_at_utc'], pending['last_deferred_at_utc'])
        self.assertFalse((self.root / 'evidence/maintenance/archive-when-mounted').exists())

    def test_reconnect_runs_the_queued_archive_and_clears_the_queue(self):
        self.once('volume_not_mounted')
        result = self.once(None)
        self.assertEqual(result['status'], 'passed')
        self.assertEqual([c[0] for c in FakeRunner.calls], ['plan', 'move'])
        move = FakeRunner.calls[1][1]
        report = json.loads((self.root / result['report']).read_text())
        self.assertEqual(move[move.index('--plan-sha256') + 1], report['plan_sha256'])
        self.assertEqual(move[move.index('--plan') + 1], report['plan'])
        self.assertEqual(report['pending_before']['deferrals'], 1)
        self.assertEqual((report['files_moved'], report['moved_bytes']), (2, 600))
        state = self.read_state()
        self.assertNotIn('pending', state)
        self.assertEqual(state['last_passed_epoch'], NOW)
        # Within the 24-hour window only the queued deferral makes the run owed.
        FakeRunner.calls = []
        self.once('volume_not_mounted', now=NOW + 60)
        self.assertEqual(self.once(None, now=NOW + 120)['status'], 'passed')
        self.assertEqual([c[0] for c in FakeRunner.calls], ['plan', 'move'])

    def test_nothing_owed_does_not_rerun_the_planner(self):
        self.once(None)
        FakeRunner.calls = []
        self.assertEqual(self.once(None, now=NOW + 3600)['status'], 'not_due')
        self.assertEqual(FakeRunner.calls, [])
        self.assertEqual(self.once(None, now=NOW + 3600, force=True)['status'], 'passed')
        self.assertEqual(self.once(None, now=NOW + 3600 + awm.RUN_EVERY_SECONDS)['status'], 'passed')

    def test_planner_probe_failure_stays_queued(self):
        FakeRunner.plan_exit = 1
        result = self.once(None)
        self.assertEqual((result['status'], result['cause']), ('deferred', 'planner_failed'))
        self.assertEqual([c[0] for c in FakeRunner.calls], ['plan'])
        report = json.loads((self.root / result['report']).read_text())
        self.assertEqual(report['planner_error'], 'docker_unavailable')
        self.assertEqual(self.read_state()['pending']['last_cause'], 'planner_failed')
        FakeRunner.plan_exit = 0
        self.assertEqual(self.once(None, now=NOW + 60)['status'], 'passed')

    def test_empty_plan_is_not_moved(self):
        FakeRunner.plan_files = 0
        result = self.once(None)
        self.assertEqual(result['status'], 'passed')
        self.assertEqual([c[0] for c in FakeRunner.calls], ['plan'])

    def test_failed_or_unverified_move_keeps_the_run_owed(self):
        for exit_code, result in ((1, {'status': 'passed', 'files_moved': 2, 'logical_bytes': 1, 'receipt': 'r'}),
                                  (0, {'stage': 'verified_archive', 'files': 10})):
            FakeRunner.move_exit, FakeRunner.move_result = exit_code, result
            out = self.once(None, force=True)
            self.assertEqual((out['status'], out['cause']), ('failed', 'mover_failed'))
            self.assertEqual(self.read_state()['pending']['last_cause'], 'mover_failed')

    def test_plan_changed_after_planning_is_never_moved(self):
        FakeRunner.tamper_plan = True
        result = self.once(None)
        self.assertEqual((result['status'], result['cause']), ('failed', 'plan_digest_mismatch'))
        self.assertEqual([c[0] for c in FakeRunner.calls], ['plan'])

    def test_volume_identity_is_checked_beyond_the_mount_point(self):
        def probe(info, code=0):
            done = mock.Mock(returncode=code, stdout=plistlib.dumps(info))
            with mock.patch.object(awm.os.path, 'ismount', return_value=True), \
                    mock.patch.object(awm.subprocess, 'run', return_value=done):
                return awm.volume_state()
        good = {'VolumeUUID': awm.VOLUME_UUID, 'MountPoint': awm.VOLUME, 'Writable': True}
        self.assertIsNone(probe(good))
        self.assertEqual(probe(dict(good, VolumeUUID='OTHER')), 'volume_not_registered')
        self.assertEqual(probe(dict(good, MountPoint='/Volumes/Parthu 1')), 'volume_not_registered')
        self.assertEqual(probe(dict(good, Writable=False)), 'volume_read_only')
        self.assertEqual(probe(good, code=1), 'volume_probe_failed')
        with mock.patch.object(awm.os.path, 'ismount', return_value=False):
            self.assertEqual(awm.volume_state(), 'volume_not_mounted')

    def test_cancelled_run_logs_a_structured_line(self):
        cancelled = RuntimeError('Owned fixture cancelled by signal 15')
        with mock.patch.object(awm, 'archive_once', side_effect=cancelled), \
                mock.patch.object(awm, 'install_cancellation'), \
                mock.patch('builtins.print') as printed:
            self.assertEqual(awm.main(['run'], root=self.root), 1)
        line = json.loads(printed.call_args.args[0])
        self.assertEqual((line['stage'], line['cause']), ('cancelled', 'signal'))
        with mock.patch.object(awm, 'archive_once', side_effect=RuntimeError('other')), \
                mock.patch.object(awm, 'install_cancellation'), self.assertRaises(RuntimeError):
            awm.main(['run'], root=self.root)

    def test_launch_agent_fires_on_mount_and_retries_hourly(self):
        plist = awm.agent_plist(self.root, self.root / 'rt')
        self.assertTrue(plist['StartOnMount'])
        self.assertTrue(plist['RunAtLoad'])
        self.assertEqual(plist['StartInterval'], 3600)
        self.assertEqual(plist['ProgramArguments'][1:], [str(self.root / 'scripts/maintenance/archive_when_mounted.py'), 'run'])
        self.assertIn('/usr/sbin', plist['EnvironmentVariables']['PATH'].split(':'))  # diskutil, lsof
        self.assertNotIn('/Cellar/', plist['ProgramArguments'][0])  # survives interpreter upgrades


if __name__ == '__main__':
    unittest.main()

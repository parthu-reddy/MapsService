"""Developer selection cannot silently claim full acceptance; retain real faults."""
from pathlib import Path
import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('fast_runner', ROOT / 'scripts/testing/run.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerTests(unittest.TestCase):
    def test_browser_defaults_are_explicit_and_matrix_has_no_project_filter(self):
        for suite in runner.BROWSER_RUNNERS:
            selected = runner.commands(runner.parse_args(['--suite', suite]), 'go')[0][1]
            self.assertIn('--project', selected)
            self.assertEqual(selected[selected.index('--project') + 1], 'chromium-desktop')
            full = runner.commands(runner.parse_args(['--suite', suite, '--matrix']), 'go')[0][1]
            self.assertNotIn('--project', full)

    def test_ambiguous_and_outside_repository_selections_are_rejected(self):
        for argv in [['--project', 'firefox-desktop'], ['--suite', 'map', '--matrix', '--project', 'chromium-desktop'],
                     ['--package', './internal/../../private'], ['--package', '-vet=off'],
                     ['--suite', 'editor', '--base', '/maps-service/'], ['--suite', 'map', '--package', './...']]:
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                runner.parse_args(argv)

    def test_go_scope_keeps_race_detector_and_forces_fresh_execution(self):
        argv = runner.commands(runner.parse_args(['--package', './internal/postal']), 'go')[0][1]
        self.assertIn('-race', argv)
        self.assertIn('-count=1', argv)
        self.assertEqual(argv[-1], './internal/postal')

    def test_failed_process_and_missing_executable_retain_nonzero_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            row = runner.execute(('failure', [sys.executable, '-c', 'import sys; print("first failure"); sys.exit(7)'], 3), run, os.environ)
            self.assertEqual(row['exit_code'], 7)
            self.assertIn('first failure', (run / 'failure.stdout').read_text())
            missing = runner.execute(('missing', [str(run / 'absent')], 3), run, os.environ)
            self.assertEqual(missing['exit_code'], 127)

    def test_timeout_terminates_owned_descendant_even_when_parent_exits_on_term(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            heartbeat = run / 'heartbeat'
            descendant = ('import signal,time; from pathlib import Path; '
                          'signal.signal(signal.SIGTERM,signal.SIG_IGN); '
                          f'p=Path({str(heartbeat)!r}); '
                          '\nwhile True: p.write_text(str(time.monotonic_ns())); time.sleep(.02)')
            code = ('import subprocess,sys,time; '
                    f'subprocess.Popen([sys.executable,"-c",{descendant!r}]); time.sleep(30)')
            # Allow both interpreters to start before exercising descendant cleanup.
            # The 0.5-second fixture deadline could precede its first heartbeat.
            row = runner.execute(('timeout', [sys.executable, '-c', code], 2), run, os.environ)
            self.assertEqual(row['exit_code'], 124)
            self.assertTrue(row['timed_out'])
            first = heartbeat.read_text()
            time.sleep(.1)
            self.assertEqual(heartbeat.read_text(), first, 'Owned descendant still executing after timeout')

    def test_browser_report_reference_accepts_both_runner_shapes_and_rejects_empty_results(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / 'evidence/fixture'
            folder.mkdir(parents=True)
            path = folder / 'report.json'
            path.write_text(json.dumps(dict(errors=[], stats=dict(expected=12, skipped=0, unexpected=0, flaky=0))))
            for reference in ['evidence/fixture', 'evidence/fixture/report.json']:
                result = runner.browser_evidence(json.dumps(dict(evidence=reference)), root)
                self.assertEqual(result['stats']['expected'], 12)
            for stats in [dict(expected=0), dict(expected=1, skipped=1), dict(expected=1, unexpected=1), dict(expected=1, flaky=1)]:
                path.write_text(json.dumps(dict(errors=[], stats=stats)))
                with self.subTest(stats=stats), self.assertRaises(ValueError):
                    runner.browser_evidence('{"evidence":"evidence/fixture"}', root)


reuse_spec = importlib.util.spec_from_file_location('saved_selection_reuse_tests', ROOT / 'scripts/savedselection/regress.py')
reuse = importlib.util.module_from_spec(reuse_spec)
reuse_spec.loader.exec_module(reuse)


class SavedSelectionReuseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        patcher = mock.patch.object(reuse, 'ROOT', self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        if hasattr(reuse, 'proof_current'):
            verifier = sys.modules[reuse.proof_current.__module__]
            patcher = mock.patch.object(verifier, 'ROOT', self.root)
            patcher.start()
            self.addCleanup(patcher.stop)
        (self.root / 'parent.source').write_bytes(b'unchanged parent input')
        (self.root / 'browser.source').write_bytes(b'exact browser assertion source')
        self.child = self.root / 'evidence/child/report.json'
        self.child.parent.mkdir(parents=True)
        (self.child.parent / 'observed.stdout').write_bytes(b'actual browser observations')
        child = dict(status='passed', errors=[], inputs_sha256={'browser.source': reuse.sha(self.root / 'browser.source')},
                     artifacts_sha256={'observed.stdout': reuse.sha(self.child.parent / 'observed.stdout')})
        self.child.write_text(json.dumps(child))
        self.parent = self.root / 'evidence/parent/report.json'
        self.parent.parent.mkdir(parents=True)
        self.report = dict(status='passed', errors=[], inputs_sha256={'parent.source': reuse.sha(self.root / 'parent.source')},
                           artifacts_sha256={}, browser_report='evidence/child/report.json')
        self.parent.write_text(json.dumps(self.report))

    def test_changed_browser_source_invalidates_unchanged_parent(self):
        self.assertTrue(reuse.current(self.parent))
        before = self.parent.read_bytes()
        (self.root / 'browser.source').write_bytes(b'changed browser assertion source')
        self.assertFalse(reuse.current(self.parent))
        self.assertEqual(self.parent.read_bytes(), before)

    def test_changed_browser_artifact_invalidates_unchanged_parent(self):
        self.assertTrue(reuse.current(self.parent))
        (self.child.parent / 'observed.stdout').write_bytes(b'changed browser observations')
        self.assertFalse(reuse.current(self.parent))

    def test_recursive_source_check_preserves_native_binary_hash_requirement(self):
        self.parent = self.root / 'evidence/P10/road-runs/native-fixture/report.json'
        self.parent.parent.mkdir(parents=True)
        binary = self.root / '.tools/P10/roads/native-fixture/roads.test'
        binary.parent.mkdir(parents=True)
        binary.write_bytes(b'original native binary')
        self.report.update(run_id='native-fixture', binary_sha256={'roads.test': reuse.sha(binary)})
        self.parent.write_text(json.dumps(self.report))
        self.assertTrue(reuse.current(self.parent))
        binary.write_bytes(b'changed native binary')
        self.assertFalse(reuse.current(self.parent))


if __name__ == '__main__':
    unittest.main()

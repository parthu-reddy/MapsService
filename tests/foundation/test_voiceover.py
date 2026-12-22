"""The VoiceOver runner's guards: opt-in, never over a VoiceOver in use, always off afterwards, never "passed" unapproved."""
import contextlib, importlib.util, io, json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('voiceover_runner', ROOT/'scripts/compatibility/voiceover.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
SPECS = ROOT/'tests/e2e/voiceover'


class VoiceOverRunner(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.runs = Path(folder.name)
        self.stop = mock.Mock(return_value=True)
        self.running = mock.Mock(return_value=False)
        for patch in (mock.patch.object(runner, 'RUNS', self.runs), mock.patch.object(runner, 'stop', self.stop), mock.patch.object(runner, 'running', self.running), mock.patch.object(runner, 'keys_allowed', return_value=True), mock.patch.object(runner.archive_run, 'resolve', return_value=Path('archive')),
                      mock.patch.object(runner.signal, 'signal'), mock.patch.object(runner.owned_process, 'install_cancellation'), mock.patch.object(runner.subprocess, 'run', return_value=mock.Mock(returncode=0)), mock.patch.dict(os.environ)):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop('CI', None)

    def attempt(self, outcome='awaiting approval', ended=True, skip=None, journeys=runner.JOURNEYS):
        """One run whose fixture writes a result per journey instead of speaking."""
        def fixture(mode, projects, folder, wanted):
            self.assertEqual(wanted, journeys)
            self.assertEqual(mode, 'agreed')
            for browser in projects:
                for name in wanted:
                    if name != skip:
                        (folder/f'{browser}-{name}.json').write_text(json.dumps(dict(outcome=outcome, failure=None, phrases=[dict(step='Title', spoken='Atlas · Maps')])))
            if isinstance(ended, BaseException):
                raise ended
            return ended
        said = io.StringIO()
        with mock.patch.object(runner, 'fixture', fixture), contextlib.redirect_stdout(said):
            try:
                code = runner.run(runner.BROWSERS, journeys)
            except BaseException as failure:
                code = failure
        return code, json.loads(next(self.runs.glob('*/report.json')).read_text()), said.getvalue()

    def test_a_voiceover_in_use_is_left_alone(self):
        self.running.return_value = True
        with mock.patch.object(runner, 'fixture') as fixture, self.assertRaisesRegex(SystemExit, 'already on. Nothing was started'):
            runner.run(runner.BROWSERS)
        fixture.assert_not_called()
        self.stop.assert_not_called()

    def test_without_the_right_to_press_keys_nothing_is_started(self):
        with mock.patch.object(runner, 'keys_allowed', return_value=False), mock.patch.object(runner, 'fixture') as fixture, self.assertRaisesRegex(SystemExit, 'Nothing was started: .*Accessibility'):
            runner.run(runner.BROWSERS)
        fixture.assert_not_called()
        self.stop.assert_not_called()

    def test_it_never_runs_in_ci_or_without_the_users_agreement(self):
        with mock.patch.dict(os.environ, CI='true'), mock.patch.object(runner, 'fixture') as fixture, self.assertRaisesRegex(SystemExit, 'never run in CI'):
            runner.run(runner.BROWSERS)
        fixture.assert_not_called()
        with mock.patch.object(sys, 'argv', ['voiceover.py', 'run']), mock.patch.object(runner, 'run') as run, contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            runner.main()
        run.assert_not_called()

    def test_a_stale_test_map_stops_the_run_before_it_starts(self):
        runner.archive_run.resolve.side_effect = ValueError('no current W01 archive; run python3 scripts/basemap/probe.py')
        with mock.patch.object(runner, 'fixture') as fixture, self.assertRaisesRegex(SystemExit, 'Nothing was started: .*basemap/probe.py'):
            runner.run(runner.BROWSERS)
        fixture.assert_not_called()

    def test_a_missing_image_stops_the_run_instead_of_being_downloaded(self):
        with mock.patch.object(runner.subprocess, 'run', return_value=mock.Mock(returncode=1)) as asked, self.assertRaisesRegex(SystemExit, 'Nothing was started: .*must be pulled first'):
            runner.archive()
        self.assertEqual([call.args[0][:3] for call in asked.call_args_list], [['docker', 'image', 'inspect']]*3)

    def test_voiceover_is_stopped_after_success_failure_and_ctrl_c(self):
        for ended in (True, False, RuntimeError('Owned fixture cancelled by signal 2'), KeyboardInterrupt()):
            with self.subTest(ended=repr(ended)), tempfile.TemporaryDirectory() as folder, mock.patch.object(runner, 'RUNS', Path(folder)):
                self.runs = Path(folder)
                self.stop.reset_mock()
                _, report, _ = self.attempt(ended=ended)
                self.stop.assert_called_once_with()
                self.assertEqual(report['status'], 'awaiting approval' if ended is True else 'failed')

    def test_a_voiceover_that_stays_on_is_a_failure_the_user_is_told_about(self):
        self.stop.return_value = False
        code, report, said = self.attempt('matches approval')
        self.assertEqual((code, report['status']), (1, 'failed'))
        self.assertIn('STILL ON', said)

    def test_unapproved_wording_is_never_reported_as_passed(self):
        code, report, said = self.attempt()
        self.assertEqual((code, report['status'], report['nvda']), (3, 'awaiting approval', 'not tested'))
        self.assertNotIn('passed', said)

    def test_only_a_complete_approved_run_passes(self):
        self.assertEqual(self.attempt('matches approval')[:1], (0,))

    def test_a_short_test_is_neither_passed_nor_approvable(self):
        for outcome in ('awaiting approval', 'matches approval'):
            code, report, _ = self.attempt(outcome, journeys=['page-load'])
            self.assertEqual((code, report['status'], len(report['journeys'])), (0, 'short test', len(runner.BROWSERS)))
            with self.assertRaisesRegex(SystemExit, 'Not approved'):
                runner.approve(next(self.runs.glob('*')).name, self.runs)
            __import__('shutil').rmtree(next(self.runs.glob('*')))
        self.assertEqual(self.attempt(journeys=['page-load'], skip='page-load')[1]['status'], 'failed')

    def test_a_journey_without_a_result_fails_the_run(self):
        code, report, _ = self.attempt('matches approval', skip='search')
        self.assertEqual((code, report['status']), (1, 'failed'))

    def test_approval_takes_a_finished_run_and_refuses_a_failed_one(self):
        approved = self.runs/'approved.json'
        approved.write_text('{}')
        self.attempt()
        name = next(self.runs.glob('*/report.json')).parent.name
        self.assertEqual(len(runner.approve(name, self.runs, approved)), 8)
        self.assertEqual(json.loads(approved.read_text())['safari/search'], [dict(step='Title', spoken='Atlas · Maps')])
        before = approved.read_text()
        path = self.runs/name/'report.json'
        for change in (lambda r: r.update(status='failed'), lambda r: r['journeys'][0].update(outcome='failed'), lambda r: r['journeys'][0].update(phrases=[])):
            report = json.loads(path.read_text())
            change(report)
            (self.runs/'bad').mkdir(exist_ok=True)
            (self.runs/'bad/report.json').write_text(json.dumps(report))
            with self.assertRaisesRegex(SystemExit, 'Not approved'):
                runner.approve('bad', self.runs, approved)
        self.assertEqual(approved.read_text(), before)


class VoiceOverSpecs(unittest.TestCase):
    def test_the_runner_knows_every_journey(self):
        text = (SPECS/'journeys.spec.ts').read_text()
        self.assertEqual([name.split(':')[0] for name in re.findall(r"^test\('([^']+)'", text, re.M)], runner.JOURNEYS)

    def test_the_specs_refuse_to_load_unless_the_runner_starts_them(self):
        config = (ROOT/'tests/e2e/voiceover.config.ts').read_text()
        self.assertIn("if(!silent&&(process.env.CI||mode!=='agreed'))throw Error(", config)
        callers = subprocess.run(['git', 'grep', '-lE', r'voiceover\.py run|user-agreed-to-this-time|MAPS_VOICEOVER=agreed', '--', '.github', 'Makefile', 'scripts', '.agents'], cwd=ROOT, capture_output=True, text=True).stdout.split()
        self.assertLessEqual(set(callers), {'scripts/compatibility/voiceover.py'})

    def test_the_driver_never_uses_guidepups_own_start(self):
        # It would mount a downloaded image and edit the user's VoiceOver preference files.
        driver = (SPECS/'driver.ts').read_text()
        self.assertEqual(re.findall(r"from '(@guidepup/guidepup(?:/lib/macOS/VoiceOver/(?:VoiceOver|index|preferences)[^']*)?)'", driver), [])


if __name__ == '__main__':
    unittest.main()

"""Filming browser suites: off unless asked for, only on local stacks, never in git, and nothing missing from the page."""
import importlib.util
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('videos', ROOT/'scripts/e2e/videos.py')
videos = importlib.util.module_from_spec(spec)
spec.loader.exec_module(videos)
OWNED = {'MAPS_LIVE_COMPOSE_PROJECT': 'maps-review-unit', 'MAPS_SESSION_ORIGIN': 'https://localhost:8444'}


READ = """import {registerHooks} from 'node:module';
registerHooks({resolve(name,context,next){try{return next(name,context);}catch(error){if(name.startsWith('.'))return next(name+'.ts',context);throw error;}}});
const {default:config}=await import(process.argv[1]);
console.log(JSON.stringify(config.projects.map(({name,use})=>({name,video:use.video??config.use.video,trace:use.trace??config.use.trace,shot:use.screenshot??config.use.screenshot,others:use.contextOptions?.recordVideo}))));"""


@unittest.skipUnless((ROOT/'tests/e2e/node_modules/@playwright/test').is_dir(), 'browser packages are not installed')
class Filming(unittest.TestCase):
    def settings(self, config, **env):
        """What the real config file gives each profile, or the error it stops with."""
        base = {k: v for k, v in os.environ.items() if k not in ('MAPS_E2E_VIDEO', *OWNED)}
        done = subprocess.run(['node', '--input-type=module', '-e', READ, str(ROOT/f'tests/e2e/{config}.config.ts')], cwd=ROOT/'tests/e2e',
                              env={**base, 'MAPS_E2E_RUN_DIR': '/unused', **env}, capture_output=True, text=True, timeout=30)
        return json.loads(done.stdout) if done.returncode == 0 else done.stderr

    def test_real_accounts_are_not_filmed_unless_asked(self):
        for env in ({}, OWNED):
            for row in self.settings('maps-live', **env):
                self.assertEqual((row['video'], row['trace'], row['shot'], row.get('others')), ('off', 'off', 'off', None), row['name'])

    def test_an_owned_loopback_stack_is_filmed_in_every_window_and_nothing_else_is_turned_on(self):
        rows = self.settings('maps-live', MAPS_E2E_VIDEO='on', **OWNED)
        self.assertEqual([row['name'] for row in rows], list(videos.PROFILES))
        for row in rows:
            self.assertEqual((row['video']['mode'], row['others']['dir'], row['trace'], row['shot']), ('on', '/unused/videos', 'off', 'off'), row['name'])

    def test_filming_a_real_site_or_a_stack_that_is_not_ours_stops_the_run(self):
        for change in ({'MAPS_SESSION_ORIGIN': 'https://maps.example.test'}, {'MAPS_SESSION_ORIGIN': 'https://localhost:8444.example.test'},
                       {'MAPS_SESSION_ORIGIN': 'https://localhost:8444/path'}, {'MAPS_SESSION_ORIGIN': ''},
                       {'MAPS_LIVE_COMPOSE_PROJECT': 'maps-local-identity'}, {'MAPS_LIVE_COMPOSE_PROJECT': ''}):
            answer = self.settings('maps-live', **{**OWNED, 'MAPS_E2E_VIDEO': 'on', **change})
            self.assertIsInstance(answer, str, change)
            self.assertIn('Video is only for an owned maps-review-* stack', answer)

    def test_suites_nobody_listed_ignore_the_setting(self):
        for config in ('staging', 'maps-session', 'identity'):
            self.assertEqual(self.settings(config, MAPS_E2E_VIDEO='on'), self.settings(config), config)

    def test_local_suites_change_nothing_but_video(self):
        for config in videos.FIXTURES:
            plain, filmed = self.settings(config), self.settings(config, MAPS_E2E_VIDEO='on')
            self.assertEqual({row['video'] for row in plain}, {'retain-on-failure'})
            self.assertEqual([(row['name'], row['trace'], row['shot']) for row in plain], [(row['name'], row['trace'], row['shot']) for row in filmed])
            self.assertEqual({row['video']['mode'] for row in filmed}, {'on'})
            self.assertIsInstance(self.settings(config, MAPS_E2E_VIDEO='yes'), str)


class Folder(unittest.TestCase):
    def test_videos_go_only_to_the_ignored_evidence_folder(self):
        with tempfile.TemporaryDirectory() as raw:
            main = Path(raw).resolve()
            subprocess.run(['git', 'init', '-q', str(main)], check=True)
            place = main/'evidence/P15/P15-T025/videos'
            with patch.object(videos, 'main_checkout', return_value=main):
                with self.assertRaisesRegex(SystemExit, 'not git-ignored'):
                    videos.destination(place/'run')
                (main/'.gitignore').write_text('evidence/\n')
                self.assertEqual(videos.destination(place/'run'), place/'run')
                for other in (main/'docs/run', place, place/'../../run', place/'run/deeper'):
                    with self.assertRaisesRegex(SystemExit, 'videos go directly under'):
                        videos.destination(other)


class Page(unittest.TestCase):
    def setUp(self):
        raw = tempfile.TemporaryDirectory()
        self.addCleanup(raw.cleanup)
        self.root = Path(raw.name).resolve()
        patcher = patch.object(videos, 'ROOT', self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.run_folder = self.root/'evidence/run'
        (self.run_folder/'videos').mkdir(parents=True)

    def report(self, *tests):
        rows = [{'title': title, 'tests': [{'status': status, 'results': [] if seconds is None else [
            {'status': 'passed' if status == 'expected' else 'failed', 'startTime': '2026-12-22T06:00:00.000Z', 'duration': seconds*1000,
             'error': {'message': '\x1b[31mwanted <b>\x1b[0m'}, 'attachments': [{'name': 'video', 'path': str(video)}] if video else []}]}]} for title, status, seconds, video in tests]
        (self.run_folder/'playwright.json').write_text(json.dumps({'suites': [{'specs': rows}]}))

    def test_every_planned_test_has_a_video_or_a_reason_and_second_windows_are_kept(self):
        own, second = self.run_folder/'video.webm', self.run_folder/'videos/abc.webm'
        own.write_bytes(b'one')
        second.write_bytes(b'two!')
        begin = videos.instant('2026-12-22T06:00:00.000Z')
        os.utime(second, (begin+2, begin+2))
        self.report(('original P06-T018 a/b?', 'expected', 5, own), ('original P07-T034 x', 'unexpected', 0, None), ('original P15-T004 y', 'skipped', None, None))
        with patch.object(Path, 'stat', autospec=True, side_effect=_born(begin+2)):
            rows = videos.collect(self.run_folder, 'maps-live', self.root/'out')
        self.assertEqual([(row['result'], len(row['videos'])) for row in rows], [('passed', 2), ('failed', 0), ('not run', 0)])
        self.assertEqual([video['file'] for video in rows[0]['videos']], ['P06-T018 a b.webm', 'P06-T018 a b - window 2.webm'])
        self.assertEqual((self.root/'out/P06-T018 a b - window 2.webm').read_bytes(), b'two!')
        self.assertIn('opened no browser window', rows[1]['why_no_video'])
        self.assertIn('stops at its first failure', rows[2]['why_no_video'])
        self.assertEqual(rows[1]['error'], 'wanted <b>')

    def test_a_window_that_belongs_to_no_test_is_an_error(self):
        (self.run_folder/'videos/stray.webm').write_bytes(b'?')
        self.report(('original P06-T018 a', 'expected', 5, None))
        with self.assertRaisesRegex(SystemExit, 'belong to no test'):
            videos.collect(self.run_folder, 'maps-live', self.root/'out')

    def test_the_page_names_result_duration_and_what_to_look_for_and_escapes_text(self):
        run = {'suite': 'maps-live', 'base': '/', 'profile': 'firefox-desktop', 'attempt': 2, 'folder': 'maps-live/root/firefox-desktop/attempt 2', 'tests': [
            {'title': 'original <T>', 'look_for': 'the map', 'result': 'failed', 'seconds': 4.5, 'error': 'wanted <b>', 'videos': [{'file': 'a.webm', 'seconds': 4, 'width': 1280, 'height': 1000}]},
            {'title': 'never', 'look_for': 'x', 'result': 'not run', 'why_no_video': 'not run', 'videos': []}]}
        text = videos.page([run], 'one')
        for part in ('&lt;T&gt;', 'wanted &lt;b&gt;', '(4.5 s)', 'Look for: the map', 'src="maps-live/root/firefox-desktop/attempt 2/a.webm"', 'No video: not run.', 'attempt 2', '1 failed'):
            self.assertIn(part, text)
        self.assertNotRegex(text, r'https?://')  # plays offline
        self.assertNotIn('<b>', text.replace('<b class', ''))

    def test_the_table_counts_the_latest_attempt_that_ran_each_test(self):
        def run(attempt, **results):
            return {'suite': 'workflows', 'base': '/', 'profile': 'firefox-desktop', 'attempt': attempt, 'folder': 'f', 'tests': [
                {'title': title, 'look_for': 'x', 'result': result, 'why_no_video': 'none', 'videos': []} for title, result in results.items()]}
        first = run(1, a='passed', b='failed', c='passed')
        self.assertIn('<td>2 of 3 passed', videos.page([first], 'one'))
        self.assertIn('<td>3 of 3 passed', videos.page([first, run(2, b='passed')], 'one'))
        self.assertIn('<td>1 of 3 passed', videos.page([first, run(2, a='failed', b='not run', c='not run')], 'one'))

    def test_index_refuses_a_missing_file_and_a_video_that_does_not_play(self):
        out = self.root/'out'
        (out/'f').mkdir(parents=True)
        (out/'runs.json').write_text(json.dumps([{'suite': 'maps-live', 'base': '/', 'profile': 'firefox-desktop', 'attempt': 1, 'folder': 'f', 'tests': [
            {'title': 't', 'look_for': 'x', 'result': 'passed', 'seconds': 1, 'videos': [{'file': 'a.webm', 'bytes': 1}]}]}]))
        args = type('Args', (), {'out': out})
        with patch.object(videos, 'destination', side_effect=Path):
            with self.assertRaisesRegex(SystemExit, 'not the videos that were recorded'):
                videos.index(args)
            (out/'f/a.webm').write_bytes(b'not a video')
            with patch.object(videos.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, json.dumps({'f/a.webm': {'error': 'x'}}), '')):
                with self.assertRaisesRegex(SystemExit, 'do not play: f/a.webm'):
                    videos.index(args)
        self.assertFalse((out/'index.html').exists())


class Advice(unittest.TestCase):
    def test_every_filmed_test_says_what_to_look_for(self):
        live = __import__('ast').literal_eval(re.search(r"^TAGS = (\{.*?^\})", (ROOT/'scripts/e2e/review_stack.py').read_text(), re.M | re.S)[1])
        specs = {name: list((ROOT/'tests/e2e'/name).glob('*.spec.ts')) for name in videos.FIXTURES}
        specs['maps-live'] = [ROOT/f'tests/e2e/maps-live/{spec}.spec.ts' for spec in {spec for spec, _ in live.values()}]
        for suite, paths in specs.items():
            for path in paths:
                for title in re.findall(r"(?:^|\))test\('([^']+)'", path.read_text(), re.M):
                    for full in [title+word for word in re.findall(r"'([a-z]+)'", _loop(path.read_text(), title))] or [title]:
                        self.assertTrue(videos.look_for(suite, full))


def _loop(text, title):
    """The words of `for(const x of [...])test('title '+x...` that complete a title."""
    found = re.search(r"for\(const \w+ of \[([^\]]+)\]\)test\('"+re.escape(title)+"'", text)
    return found[1] if found else ''


def _born(when):
    """st_birthtime cannot be set, so give the files a chosen birth."""
    real = os.stat

    class Stat:
        def __init__(self, inner):
            self.inner = inner

        def __getattr__(self, name):
            return when if name == 'st_birthtime' else getattr(self.inner, name)
    return lambda path, **options: Stat(real(path, **options))


if __name__ == '__main__':
    unittest.main()

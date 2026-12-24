"""The reviewers of recorded runs accept what the browser tests allow, and nothing more."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/testing'))
import keep_default_build
import review_cache_session
import review_parts as parts

SESSION = 'https://localhost/api/v1/auth/session'
ROUTE = 'https://localhost/api/v1/saved-routes/one'
LONG = 'long session retains saved route and draft through style remount and native context recovery'
SAVED = 'private saved path uses current native store and survives style and reload without entering a link'
REPEATED = 'repeated saved route selection releases prior state with one request per action'


def ci_report(**over):
    return dict(passed=True, errors=[], group=None, inputs_sha256={'scripts/dev/maplibre-assets.mjs': 'same'}, artifacts_sha256={},
                commands=[dict(stage=s, exit_code=0, timed_out=False) for s in parts.ci.STAGES], **over)


def request(url, cycle=1, method='GET'):
    return dict(url=url, cycle=cycle, method=method)


def dump(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


class FullRun(unittest.TestCase):
    def test_every_stage_must_have_passed_in_order(self):
        parts.full_ci(ci_report())
        for change in (lambda d: d.update(group='quick'), lambda d: d['commands'].pop(), lambda d: d['commands'].reverse(),
                       lambda d: d['commands'][3].update(exit_code=1), lambda d: d['commands'][3].update(timed_out=True)):
            data = ci_report()
            change(data)
            with self.assertRaises(AssertionError):
                parts.full_ci(data)

    def test_go_passes_come_from_the_race_stage_wherever_it_stands(self):
        with tempfile.TemporaryDirectory() as folder:
            report, data = Path(folder) / 'report.json', ci_report()
            row = '{"Action":"%s","Test":"%s"}\n'
            (report.parent / f"{parts.ci.STAGES.index('go-race')}.stdout").write_text(row % ('pass', 'TestA') + row % ('fail', 'TestB') + '{"Action":"pass"}\n')
            self.assertEqual(parts.go_passes(report, data), {'TestA'})


class OneTestOfARun(unittest.TestCase):
    def test_one_pass_in_the_named_browser(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / 'report.json'

            def run(*tests):
                dump(report.with_name('playwright.json'), dict(suites=[dict(suites=[dict(specs=[dict(title='one', tests=[dict(projectName=p, results=[dict(status=s) for s in r]) for p, r in tests])])])]))
            run(('chromium-desktop', ['passed']), ('webkit-desktop', ['failed']))
            parts.passed_test(report, 'chromium-desktop', 'one')
            for bad in ([('webkit-desktop', ['passed'])], [('chromium-desktop', ['failed'])], [('chromium-desktop', ['failed', 'passed'])],
                        [('chromium-desktop', ['passed'])] * 2):
                run(*bad)
                with self.assertRaises(AssertionError):
                    parts.passed_test(report, 'chromium-desktop', 'one')

    def test_the_file_of_the_named_browser(self):
        with tempfile.TemporaryDirectory() as folder:
            report = Path(folder) / 'report.json'
            for project in ('chromium-desktop', 'webkit-desktop'):
                dump(report.parent / 'artifacts' / f'case-{project}' / 'x.json', project)
            self.assertEqual(parts.written(report, 'webkit-desktop', 'x.json'), 'webkit-desktop')
            with self.assertRaises(AssertionError):
                parts.written(report, 'firefox-desktop', 'x.json')


class Traffic(unittest.TestCase):
    def test_a_route_read_needs_its_own_poll(self):
        poll, read = request(SESSION), request(ROUTE)
        parts.session_requests([request(ROUTE, -1), poll, read, poll, poll, read, read, request('https://localhost/api/v1/area-editor/import', method='POST')])
        for bad in ([read], [poll, read, read], [poll, poll, poll, read, read, read], [request(ROUTE, method='DELETE')],
                    [request('https://localhost/api/v1/areas', method='POST')]):
            with self.assertRaises(AssertionError):
                parts.session_requests(bad)

    def test_a_selection_reads_once_beyond_the_polls(self):
        def packet(polls, *rows):
            return dict(polls=polls, reads=[{}] * sum(r for r, _ in rows), rows=[dict(reads=r, polls=p) for r, p in rows])
        parts.selection_reads(packet(2, (1, 0), (2, 1), (1, 0), (2, 1)))
        for bad in (packet(0, (1, 0), (2, 0), (1, 0), (1, 0)), packet(9, (1, 0), (4, 1), (1, 0), (1, 0)), packet(9, (1, 0), (0, 0), (2, 1), (1, 0))):
            with self.assertRaises(AssertionError):
                parts.selection_reads(bad)

    def test_graphics_growth_is_the_median_rate_over_the_run(self):
        def rows(values):
            return [dict(cycle=3 + 4 * i, gpu_process_footprint_bytes=v) for i, v in enumerate(values)]
        self.assertEqual(parts.graphics_growth(rows([100, 104, 108, 112, 116, 120])), 20)
        self.assertEqual(parts.graphics_growth(rows([100, 100, 900, 100, 100, 100])), 0)
        for bad in ([100] * 5, [100] * 5 + [0]):
            with self.assertRaises(AssertionError):
                parts.graphics_growth(rows(bad))


class DefaultBuild(unittest.TestCase):
    def test_only_files_written_by_that_web_build(self):
        with tempfile.TemporaryDirectory() as folder:
            report, data, dist = Path(folder) / 'run/report.json', ci_report(), Path(folder) / 'dist'
            number = parts.ci.STAGES.index('web-build')
            dump(report, data)
            for n, at in ((number - 1, 100), (number, 200)):
                path = report.with_name(f'{n}.stdout')
                path.write_text('')
                os.utime(path, (at, at))
            for name in ('index.html', 'assets/app.js'):
                dump(dist / name, '')
                os.utime(dist / name, (150, 150))
            self.assertEqual(len(keep_default_build.built_files(report, data, dist)), 2)
            for at in (50, 250):
                os.utime(dist / 'assets/app.js', (at, at))
                with self.assertRaisesRegex(AssertionError, 'not_of_this_ci_run'):
                    keep_default_build.built_files(report, data, dist)


class SessionReview(unittest.TestCase):
    """The whole reviewer over small reports, without the cache measurements only P14-T003 needs."""

    def review(self, change=lambda kind, packet: None, bundle='app'):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            script = root / 'scripts/testing/review_cache_session.py'
            script.parent.mkdir(parents=True)
            script.write_text('')
            dump(root / 'evidence/ci/report.json', ci_report())
            (root / 'evidence/build').mkdir(parents=True)
            (root / 'evidence/build/app.js').write_text(bundle)
            dump(root / 'evidence/build/report.json', dict(status='passed', errors=[], ci_report='evidence/ci/report.json', inputs_sha256={}, artifacts_sha256={'app.js': 'same'}))
            gpu = dict(Buffer=1, Texture=1, Program=1)
            counts = dict(workers=1, keydown=0, blobURLs=0, webgl=1, canvases=1, gpu=gpu)
            size = dict(heap=1, dom=dict(jsEventListeners=1, nodes=1), maps=[dict(sources=2, layers=1, listeners=1)])
            runs = []
            for name, base in (('root', '/'), ('path', '/maps-service/')):
                child = root / 'evidence' / name / 'browser'
                dump(child.parent / 'report.json', dict(status='passed', errors=[], browser_report=f'evidence/{name}/browser/report.json', inputs_sha256={}, artifacts_sha256={}))
                dump(child / 'report.json', dict(status='passed', errors=[], selection=dict(base=base, resource_observer='owned-test', projects=['chromium-desktop']),
                                                 stats=dict(expected=3, unexpected=0, skipped=0, flaky=0), inputs_sha256={}, artifacts_sha256={}))
                dump(child / 'playwright.json', dict(suites=[dict(specs=[dict(title=t, tests=[dict(projectName='chromium-desktop', results=[dict(status='passed')])]) for t in (LONG, SAVED, REPEATED)])]))
                long = dict(cycles=24, native_context_losses=3, browser_gpu_process_retained_growth_bytes=0, requests=[request(SESSION), request(ROUTE)],
                            budgets=dict(retained_heap_growth_bytes=12582912, dom_listener_growth=20, dom_node_growth=100, map_listener_growth=4,
                                         gpu_object_growth_per_kind=8, browser_gpu_process_footprint_growth_bytes=67108864),
                            samples=[dict(cycle=c, gpu_process_footprint_bytes=100, **copy.deepcopy({**counts, **size})) for c in (3, 7, 11, 15, 19, 23)])
                repeated = dict(polls=0, mutations=[], errors=[], reads=[dict(status=200)] * 4,
                                rows=[dict(cycle=c, reads=1, polls=0, resources=copy.deepcopy(counts), **copy.deepcopy(size)) for c in range(4)])
                for kind, packet, file in (('long', long, 'long-session-resources.json'), ('repeated', repeated, 'route-selection-resources.json')):
                    change(kind, packet)
                    dump(child / f'artifacts/{kind}-chromium-desktop' / file, packet)
                runs.append(f'evidence/{name}/report.json')
            argv = ['review', '--ci', 'evidence/ci/report.json', '--default-build', 'evidence/build/report.json', '--output', str(root / 'evidence/out'),
                    *[x for r in runs for x in ('--browser', r, '--selection-browser', r)]]
            with mock.patch.object(review_cache_session, 'ROOT', root), mock.patch.object(review_cache_session, '__file__', str(script)), \
                    mock.patch.object(review_cache_session.ObservedFiles, 'sha', lambda self, name: 'same'), \
                    mock.patch.object(sys, 'argv', argv), mock.patch('builtins.print'):
                review_cache_session.main()
            return json.loads((root / 'evidence/out/report.json').read_text()), sorted(p.name for p in (root / 'evidence/out').iterdir())

    def test_one_run_an_address_proves_only_the_session_check(self):
        result, written = self.review()
        self.assertEqual((result['status'], result['errors'], result['scenario_ids']), ('passed', [], ['P14-T016']))
        self.assertEqual(written, ['P14-T016.json', 'report.json'])

    def test_a_leak_a_stray_request_or_a_test_hook_is_refused(self):
        def sample(**over):
            return lambda kind, p: kind == 'long' and p['samples'][-1].update(over)
        cases = dict(
            old_maps=sample(dom=dict(jsEventListeners=1, nodes=102)), heap=sample(heap=12582914), workers=sample(workers=2),
            graphics=lambda kind, p: kind == 'long' and [s.update(gpu_process_footprint_bytes=100 + 4 * 1024 * 1024 * s['cycle']) for s in p['samples']],
            stated_growth=lambda kind, p: kind == 'long' and p.update(browser_gpu_process_retained_growth_bytes=1),
            write=lambda kind, p: kind == 'long' and p['requests'].append(request(ROUTE, method='PUT')),
            read=lambda kind, p: kind == 'long' and p['requests'].append(request(ROUTE)),
            selection=lambda kind, p: kind == 'repeated' and p['reads'].append(dict(status=200)))
        for name, change in cases.items():
            result, _ = self.review(change)
            self.assertEqual((name, result['status'], result.get('stage')), (name, 'failed', 'session_criteria'))
        self.assertIn('default_build_exposes_observer', self.review(bundle='__mapsResourceSnapshot')[0]['errors'][0])


if __name__ == '__main__':
    unittest.main()

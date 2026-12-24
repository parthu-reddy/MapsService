"""A check from another worktree's runs counts only on its newest result, in every browser, from a run that passed as a whole."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('ux_record_signed_in', ROOT/'execution/maps-priority/ux-out-of-date/record_signed_in.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)


def run(name, result='passed', whole=True, browser='webkit', kind='session', base='/', names=()):
    return {'kind': kind, 'run': Path(name), 'base': base, 'whole': whole, 'tests': [(browser, 'original A does a thing', result, set(names), 'why' if result == 'failed' else '')]}


class RecordSignedIn(unittest.TestCase):
    needs = (('session', 'original A'),)

    def judge(self, *runs, needs=None, browsers=('webkit',), attached=None):
        return record.judge(needs or self.needs, browsers, list(runs), attached)

    def test_an_older_failure_is_kept_and_a_newer_one_refuses(self):
        missing, chosen, earlier = self.judge(run('1', 'failed', False), run('2'))
        self.assertEqual((missing, [r['run'].name for r in chosen.values()], [e['run'] for e in earlier]), ([], ['2'], ['1']))
        missing, chosen, _ = self.judge(run('1'), run('2', 'failed', False))
        self.assertIn('failed last, in 2: why', missing[0])
        self.assertEqual(chosen, {})

    def test_a_run_that_failed_elsewhere_or_lacks_a_browser_an_address_or_its_report_does_not_count(self):
        self.assertTrue(self.judge(run('1', whole=False))[0])
        self.assertEqual(len(self.judge(run('1'), browsers=('webkit', 'firefox'))[0]), 1)
        two = (('pool', 'original A', '/'), ('pool', 'original A', '/maps-service/'))
        self.assertEqual(len(self.judge(run('1', kind='pool'), needs=two)[0]), 1)
        self.assertEqual(self.judge(run('1', kind='pool'), run('2', kind='pool', base='/maps-service/'), needs=two)[0], [])
        self.assertTrue(self.judge(run('1'), attached='report')[0])
        self.assertEqual(self.judge(run('1', names=['report']), attached='report')[0], [])

    def test_a_run_counts_when_its_only_failures_passed_later(self):
        def runs(later='passed', whole=True, errors=('ValueError: browser inventory failed',), kind='workflow'):
            first = {**run('1', whole=False, kind=kind), 'errors': list(errors)}
            first['tests'] = [*first['tests'], ('webkit', 'original B', 'failed', set(), 'why')]
            second = {**run('2', whole=whole, kind=kind), 'errors': [], 'tests': [('webkit', 'original B', later, set(), '')]}
            return record.mended([first, second])[0]['whole']
        self.assertTrue(runs())
        self.assertFalse(runs(later='failed', whole=False))
        self.assertFalse(runs(errors=['inputs changed during run']))
        self.assertFalse(runs(kind='session'))

    def test_a_half_made_change_is_rebuilt_only_when_its_hash_proves_it(self):
        old, new = ['a\n', 'b\n', 'c\n', 'd\n'], ['A\n', 'b\n', 'C\n', 'd\n']
        self.assertEqual(record.between(old, new, record.hashlib.sha256(b'A\nb\nc\nd\n').hexdigest()), b'A\nb\nc\nd\n')
        self.assertIsNone(record.between(old, new, record.hashlib.sha256(b'other').hexdigest()))

    def test_a_native_step_needs_its_line_in_the_log(self):
        with tempfile.TemporaryDirectory() as folder:
            row = {**run('1'), 'run': Path(folder)}
            judge = lambda: record.judge(self.needs, ('webkit',), [row], native='rolled back')[0]
            self.assertTrue(judge())
            (Path(folder)/'native-composition.stdout').write_text('rolled back')
            self.assertEqual(judge(), [])

    def test_a_second_try_is_not_a_pass(self):
        test = {'projectName': 'webkit', 'results': [{'status': 'failed', 'errors': [{'message': 'first'}]}, {'status': 'passed'}]}
        self.assertEqual([r[2] for r in record.results({'specs': [{'title': 'original A', 'tests': [test]}]})], ['failed'])

    def test_a_secret_in_an_attachment_is_seen(self):
        with tempfile.TemporaryDirectory() as folder:
            path, body = Path(folder)/'report.json', record.base64.b64encode(b'{"password":"x"}').decode()
            path.write_text(json.dumps({'body': body}))
            self.assertTrue(record.SECRET.search(record.readable(path)))
            path.write_text(json.dumps({'body': record.base64.b64encode(b'{"status":200}').decode()}))
            self.assertFalse(record.SECRET.search(record.readable(path)))

    def test_every_named_title_exists(self):
        text = ''.join(p.read_text() for folder in ('maps-live', 'releasepool', 'workflows', 'compatibility') for p in (ROOT/'tests/e2e'/folder).glob('*.spec.ts'))
        # A loop that makes one test for each value, with the value at the end of what is named here.
        for values, start in record.re.findall(r"for\(const \w+ of \[([^\]]+)\]\)test\('([^']+)'\+", text):
            text += ''.join(f"\ntest('{start}{value}" for value in record.re.findall(r"'([^']+)'", values))
        for check, (needs, _) in record.CHECKS.items():
            for need in needs:
                # A title stands in its test, or in the list that makes several tests.
                self.assertTrue(record.re.search(r"(test\(|\[|, )[`']" + record.re.escape(need[1]), text), f'{check}: {need[1]}')


if __name__ == '__main__':
    unittest.main()

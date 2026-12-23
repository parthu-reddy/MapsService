"""scripts/testing/mutation_verdicts.py over a small repository, with a stand-in for mutate.py."""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/testing'))
import mutation_verdicts as mv  # noqa: E402

RUNNER = '''import json, sys
from pathlib import Path
spec, out = Path(sys.argv[1]), Path(sys.argv[3])
names = sys.argv[4:] or [e['name'] for e in json.loads(spec.read_text())]
out.mkdir(parents=True, exist_ok=True)
with open(ROOT_LOG, 'a') as log:
    log.write(spec.name + ' ' + ' '.join(names) + '\\n')
results = [dict(mutation=n, outcome='survived' if n == 'weak' else 'killed') for n in names]
(out/'mutations.json').write_text(json.dumps(dict(spec=str(spec), results=results)))
sys.exit(int('weak' in names))
'''
A, B = 'tests/deploy/mutations/a.json', 'internal/x/b_mutations.json'


class Verdicts(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.tmp = Path(temp.name).resolve()
        self.root, self.out, self.log = self.tmp/'repo', self.tmp/'out', self.tmp/'log'
        self.write(A, ['one', 'two'])
        self.write(B, ['three'])
        runner = self.root/'scripts/testing/mutate.py'
        runner.parent.mkdir(parents=True)
        runner.write_text(RUNNER.replace('ROOT_LOG', repr(str(self.log))))
        for args in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@example.invalid', '-c',
                                                   'commit.gpgsign=false', 'commit', '-qm', 'made']):
            subprocess.run(['git', *args], cwd=self.root, check=True)

    def write(self, name, defects):
        path = self.root/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps([dict(name=d, file='f', old='o', new='n', command=['true'], expect='e') for d in defects]))

    def run_all(self, **options):
        with contextlib.redirect_stdout(io.StringIO()):
            return mv.run(self.out, root=self.root, **options)

    def runs(self):
        lines = self.log.read_text().splitlines()
        self.log.unlink()
        return lines

    def record(self):
        return mv.collect(list(self.out.glob('*/mutations.json')), self.root)

    def test_a_second_run_repeats_nothing_until_a_file_changes(self):
        self.assertTrue(self.run_all())
        self.assertEqual(self.runs(), ['b_mutations.json three', 'a.json one two'])
        self.assertTrue(self.run_all())
        self.assertFalse(self.log.exists())
        (self.root/'new.txt').write_text('untracked')
        self.assertTrue(self.run_all())
        self.assertEqual(len(self.runs()), 2)

    def test_a_survivor_fails_the_run_also_when_its_report_is_kept(self):
        self.write(A, ['one', 'weak'])
        self.assertFalse(self.run_all())
        self.assertFalse(self.run_all())

    def test_a_skipped_defect_is_named_and_stays_a_difference(self):
        with self.assertRaises(mv.Refused):
            self.run_all(skip=[f'{A}:three'])
        self.assertTrue(self.run_all(skip=[f'{A}:two']))
        self.assertIn('a.json one', self.runs())
        after = self.record()
        self.assertEqual(mv.compare(after, after, root=self.root)[0], [f'{A}:two: no verdict now'])
        self.assertEqual(mv.compare(after, after, [f'{A}:two'], self.root)[0], [])

    def test_a_changed_missing_or_weak_new_verdict_is_a_difference(self):
        self.run_all()
        before = self.record()
        self.assertEqual(before[A]['verdicts'], {'one': 'killed', 'two': 'killed'})
        self.assertEqual(mv.compare(before, before, root=self.root), ([], []))
        after = json.loads(json.dumps(before))
        after[A]['verdicts']['one'] = 'killed_elsewhere'
        del after[B]
        self.assertEqual(mv.compare(before, after, root=self.root)[0],
                         [f'{B}:three: no verdict now', f'{A}:one: was killed, now killed_elsewhere'])
        self.write(A, ['one', 'two', 'weak'])
        self.run_all()
        self.assertEqual(mv.compare(before, self.record(), root=self.root),
                         ([f'{A}:weak: new, and survived'], [f'{A}:weak']))

    def test_the_later_report_wins_and_an_unknown_spec_is_refused(self):
        reports = []
        for number, outcome in enumerate(('survived', 'killed')):
            path = self.tmp/f'{number}.json'
            path.write_text(json.dumps(dict(spec=f'/elsewhere/{A}', results=[dict(mutation='one', outcome=outcome)])))
            os.utime(path, (1000 + number,) * 2)
            reports.insert(0, path)
        self.assertEqual(mv.collect(reports, self.root)[A]['verdicts'], {'one': 'killed'})
        path.write_text(json.dumps(dict(spec='tests/other.json', results=[])))
        with self.assertRaises(mv.Refused):
            mv.collect([path], self.root)


if __name__ == '__main__':
    unittest.main()

"""The rerun record counts a check only when every named test passed in every browser."""
import importlib.util
import json
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('ux_rerun', ROOT/'execution/maps-priority/ux-out-of-date/rerun.py')
rerun = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rerun)


class Rerun(unittest.TestCase):
    needs = {'map': (('one', 'two'), ('chromium', 'webkit'))}
    full = [(b, t + ' does a thing', 'passed') for b in ('chromium', 'webkit') for t in ('one', 'two')]

    def test_every_test_in_every_browser(self):
        self.assertEqual(rerun.judge(self.needs, {'map': self.full}), [])
        for i in range(4):
            absent, failed = list(self.full), list(self.full)
            del absent[i]
            failed[i] = (*failed[i][:2], 'failed')
            self.assertIn('did not run', rerun.judge(self.needs, {'map': absent})[0])
            self.assertIn('failed', rerun.judge(self.needs, {'map': failed})[0])

    def test_a_later_pass_does_not_hide_a_failure(self):
        self.assertTrue(rerun.judge(self.needs, {'map': [('webkit', 'two does a thing', 'failed'), *self.full]}))

    def test_a_named_retry_replaces_only_its_own_failure_and_is_listed(self):
        failed = ('webkit', 'two does a thing', 'failed')
        def rows(): return {'map': [*self.full[:3], failed]}
        again = rows()
        listed = rerun.retried(again, [('map', 'run-2', 'load', [(*failed[:2], 'passed')])])
        self.assertEqual(rerun.judge(self.needs, again), [])
        self.assertEqual([(r['browser'], r['test'], r['retry'], r['why_the_first_run_failed']) for r in listed], [('webkit', 'two does a thing', 'run-2', 'load')])
        again = rows()
        self.assertEqual(rerun.retried(again, [('map', 'run-2', 'load', [failed])]), [])
        self.assertTrue(rerun.judge(self.needs, again))
        with self.assertRaises(SystemExit):
            rerun.retried(rows(), [('map', 'run-2', 'load', [self.full[0]])])

    def test_a_run_whose_inputs_changed_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder)
            self.assertFalse(rerun.unclean(run))
            for errors, refused in (([], False), (['unrelated resources missing'], False), (['inputs changed during run'], True), (['Inputs changed during execution; proof invalid'], True)):
                (run/'report.json').write_text(json.dumps({'errors': errors}))
                self.assertEqual(rerun.unclean(run), refused, errors)

    def test_a_suite_that_was_not_given_is_missing(self):
        self.assertEqual(len(rerun.judge(self.needs, {})), 4)

    def test_every_named_title_exists_in_its_suite(self):
        for check, needs in rerun.CHECKS.items():
            for suite, (titles, _) in needs.items():
                text = (ROOT/rerun.SPECS[suite][0]).read_text() + (ROOT/'tests/e2e/savedareas/acceptance.spec.ts').read_text()*(suite == 'saved')
                found = re.findall(r"test\([`']([^'`]*)", text)
                for title in titles:
                    # A title made in a loop is only known up to its first variable part.
                    self.assertTrue(any(f.startswith(title) or f and title.startswith(f) for f in found), f'{check}: {title}')


if __name__ == '__main__':
    unittest.main()

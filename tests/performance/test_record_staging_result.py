"""The shared recorder of judged P14 runs: counts, single verdict and input binding."""
import importlib.util
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('record_staging_result', ROOT/'execution/maps-priority/record_staging_result.py')
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)


def ledger(status='environment_procedure_review_pending', receipt=None):
    rows = [dict(scenario_id='A', status='passed', verified_receipt='a'), dict(scenario_id='B', status=status, verified_receipt=receipt)]
    done = sum(r['status'] == 'passed' for r in rows)
    return dict(baseline_passed=10, current_passed=10 + done, new_passed=done, remaining=2 - done, rows=rows)


class RecordStagingResult(unittest.TestCase):
    def test_only_a_pass_moves_the_counts(self):
        for passed, status, counts in ((True, 'passed', (12, 2, 0)), (False, 'failed_on_staging', (11, 1, 1))):
            book = ledger()
            row = R.update_ledger(book, 'B', passed, 'receipt', 'why', dict(next_action='x'))
            self.assertEqual((row['status'], row['verified_receipt'], row['next_action']), (status, 'receipt', 'x'))
            self.assertEqual((book['current_passed'], book['new_passed'], book['remaining']), counts)

    def test_a_recorded_verdict_and_wrong_counts_are_refused(self):
        for book in (ledger('passed', 'r'), ledger('failed_on_staging', 'r'), dict(ledger(), current_passed=12)):
            with self.assertRaises(AssertionError):
                R.update_ledger(book, 'B', True, 'receipt', 'why', {})

    def test_every_run_is_bound_and_a_pass_with_a_missing_variant_is_refused(self):
        self.assertEqual(R.run_ids(dict(verdict='passed', run_id='d')), ['d'])
        with self.assertRaises(AssertionError):
            R.run_ids(dict(verdict='passed', run_id='d', variants_not_executed=['in_flight_write_replay']))

    def test_a_variant_is_not_applicable_only_with_one_engine_replica_everywhere(self):
        one = dict(derived=1, compose=1, sampled_in_run=1)

        def judged(counts):
            return dict(verdict='passed', run_id='d', variants_not_executed=[], variants_not_applicable=dict(autoscale_oscillation=dict(engine_replicas=counts)))
        self.assertEqual(R.run_ids(judged(one)), ['d'])
        self.assertIn('autoscale_oscillation is not applicable', R.not_applicable(judged(one))[0])
        self.assertEqual(R.not_applicable(dict(verdict='passed')), [])
        for bad in (dict(one, derived=2), dict(one, compose=2), dict(one, compose=None), dict(one, sampled_in_run=2), dict(derived=1), {}):
            with self.assertRaises(AssertionError):
                R.run_ids(judged(bad))

    def test_an_input_changed_since_the_run_is_named_not_bound(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'same').write_text('1')
            (root/'moved').write_text('1')
            for argv in (['init', '-q'], ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'x']):
                subprocess.run(['git', *argv], cwd=root, check=True)
            (root/'moved').write_text('2')
            bound, changed = R.bind_inputs(root, 'HEAD', ['same', 'moved'])
            self.assertEqual((bound, changed), ({'same': R.sha(root, 'same')}, ['moved']))


if __name__ == '__main__':
    unittest.main()

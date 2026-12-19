"""record_envelope.py: records only a passed, unchanged envelope, with an audited receipt and the ledger counts."""
import contextlib
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location('record_envelope', ROOT/'execution/maps-priority/p14-t021-capacity/record_envelope.py')
R = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(R)
SID = 'P14-T021'
COST = dict(monthly_total_upper_bound=0.0, egress_cap_tb=10, share_of_rated_load_within_cap=0.152, egress_tb_upper_bound=65.7, free_egress_tb=10,
            free_compute=dict(ocpu=4, memory_gb=24))


def tree(root, gates=True, drift=False, stale_input=False):
    write = lambda p, v: (root/p).parent.mkdir(parents=True, exist_ok=True) or (root/p).write_text(v if isinstance(v, str) else json.dumps(v))
    write('src/input.txt', 'input')
    envelope = dict(cost=COST, gates={'g1': gates})
    write(R.ENVELOPE, envelope)
    digest = hashlib.sha256((root/R.ENVELOPE).read_bytes()).hexdigest()
    write(R.JUDGEMENT, dict(scenario_id=SID, verdict='passed', files={'capacity-cost-envelope.json': 'x' * 64 if drift else digest},
                            sources={'src/input.txt': hashlib.sha256(b'other' if stale_input else b'input').hexdigest()}))
    rows = [dict(scenario_id='A', status='passed', verified_receipt='a'),
            dict(scenario_id=SID, status='environment_procedure_review_pending', verified_receipt=None, checklist_path='c.md', validation_path='v.md')]
    write('ledger.json', dict(baseline_passed=10, current_passed=11, new_passed=1, remaining=1, rows=rows))
    write('state.json', dict(scenarios={}))
    write('c.md', f'- [ ] `{SID}` — Measured capacity.\n')
    write('v.md', f'### {SID} — Measured\n\n**Status:** planned / not run. **Category:** x.\n')


class RecordEnvelope(unittest.TestCase):
    def run_in(self, flags=(), prerecorded=False, **kw):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            tree(root, **kw)
            if prerecorded:
                book = json.loads((root/'ledger.json').read_text())
                book['rows'][1].update(status='passed', verified_receipt=str(R.EVIDENCE/'manifest.json'), decision='old')
                book.update(current_passed=12, new_passed=2, remaining=0)
                (root/'ledger.json').write_text(json.dumps(book))
            R.ROOT, R.shared.LEDGER, R.shared.STATE = root, 'ledger.json', 'state.json'
            R.shared.ROOT = root
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    R.main(*flags)
                except AssertionError as error:
                    return error, None
            return None, dict(ledger=json.loads((root/'ledger.json').read_text()), checklist=(root/'c.md').read_text(),
                              receipt=json.loads((root/R.EVIDENCE/'manifest.json').read_text()), state=json.loads((root/'state.json').read_text()))

    def tearDown(self):
        R.ROOT = R.shared.ROOT = ROOT

    def test_a_passed_envelope_is_recorded_with_an_audited_receipt_and_the_counts(self):
        error, got = self.run_in()
        self.assertIsNone(error)
        self.assertEqual((got['ledger']['current_passed'], got['ledger']['new_passed'], got['ledger']['remaining']), (12, 2, 0))
        self.assertEqual(got['state']['scenarios'][SID]['status'], 'passed')
        self.assertIn('- [x]', got['checklist'])
        self.assertEqual(got['receipt']['status'], 'passed')
        self.assertIn('egress stays within the 10 TB', ' '.join(got['receipt']['limitations']).replace('a month free allowance', ''))

    def test_refresh_rewrites_only_the_receipt_and_the_decision_of_a_recorded_pass(self):
        error, got = self.run_in(flags=('--refresh',), prerecorded=True)
        self.assertIsNone(error)
        row = got['ledger']['rows'][1]
        self.assertEqual((got['ledger']['current_passed'], got['ledger']['remaining'], got['state']['scenarios']), (12, 0, {}))
        self.assertIn('nothing in the stack enforces', row['decision'])
        self.assertIn('about 15% of a month', row['decision'])

    def test_refresh_refuses_a_row_that_was_never_recorded(self):
        error, _ = self.run_in(flags=('--refresh',))
        self.assertIn('refresh needs', str(error))

    def test_an_envelope_with_a_failing_gate_is_not_recorded(self):
        error, got = self.run_in(gates=False)
        self.assertIn('not passed', str(error))
        self.assertIsNone(got)

    def test_an_input_whose_bytes_changed_fails_the_audit(self):
        error, got = self.run_in(stale_input=True)
        self.assertIn('Digest mismatch', str(error))

    def test_an_envelope_changed_since_it_was_judged_is_not_recorded(self):
        error, got = self.run_in(drift=True)
        self.assertIn('changed since', str(error))


if __name__ == '__main__':
    unittest.main()

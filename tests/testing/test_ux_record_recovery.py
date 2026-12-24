"""XC-T020 is recorded only when its failing case, its database run and both drills say what the check asks for."""
import copy
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('ux_record_recovery', ROOT/'execution/maps-priority/ux-out-of-date/record_recovery.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)

CASE, CLOSED = f'TestNativeMutationControls/{record.CASE}', {'cause': 'journal_coverage', 'refusals': 24, 'protected_paths': 14}
APPROVAL = {'incomplete_list': 'refused: approval_incomplete', 'closed': 3, 'opened': {'scopes_opened': 8},
            'answers': {'viewer_area': 404, 'viewer_export': 404, 'viewer_job': 404, 'public_area_note': 404, 'owner_area': 200}}
LIMITS = {'rpo_s': 3900, 'rto_s': 14400}


def given():
    return copy.deepcopy([({'status': 'failed'}, f'--- FAIL: {CASE}'),
                          ({'status': 'passed', 'errors': [], 'cases_passed': ['one case'] * 12, 'inputs_sha256': {'internal/securityjournal/journal.go': 'a'}}, f'--- PASS: {CASE}'),
                          {'drill': 'fence', 'passed': True, 'variant_b': CLOSED, 'lost_file_restart': CLOSED, 'reapproval': APPROVAL, 'journal': {'whole': 'yes'},
                           'timeline': {'data_loss_window_s': 2, 'useful_recovery_s': 39}, 'objectives': LIMITS},
                          {'drill': 'rebuild', 'passed': True, 'backup_alone': CLOSED, 'reapproval': APPROVAL, 'journal': {'whole': 'no'},
                           'data_loss_window_s': 6, 'rto_s': 150, 'objectives': LIMITS}])


class RecordRecovery(unittest.TestCase):
    def test_complete_evidence_holds(self):
        self.assertEqual(record.judge(*given(), lambda name: 'a'), [])

    def test_every_gap_refuses(self):
        def change(at, *path, value):
            runs = given()
            target = runs[at]
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            return record.judge(*runs, lambda name: 'a')
        for case in (dict(at=0, path=(0, 'status'), value='passed'), dict(at=1, path=(0, 'cases_passed'), value=['one case'] * 11), dict(at=2, path=('variant_b', 'refusals'), value=0),
                     dict(at=2, path=('passed',), value=False), dict(at=3, path=('backup_alone',), value=None), dict(at=3, path=('journal', 'whole'), value='yes'),
                     dict(at=3, path=('reapproval', 'answers', 'viewer_area'), value=200), dict(at=3, path=('rto_s',), value=20000)):
            with self.subTest(case):
                self.assertTrue(change(case['at'], *case['path'], value=case['value']))
        self.assertTrue(record.judge(*given(), lambda name: 'b'))


if __name__ == '__main__':
    unittest.main()

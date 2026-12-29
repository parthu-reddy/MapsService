"""The list of outdated checks is marked without losing a receipt, and the queue runs the tests those checks name."""
import copy
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'execution/maps-priority/ux-out-of-date'))
import outdate  # noqa: E402
import rerun  # noqa: E402
import run_queue  # noqa: E402


class Outdate(unittest.TestCase):
    row = {'scenario_id': 'P06-T015', 'status': 'passed', 'verified_receipt': 'evidence/old.json', 'decision': '', 'blocked_by': None, 'next_action': None}

    def setUp(self):
        other = dict(self.row, scenario_id='P06-T001')
        self.ledger = {'rows': [dict(self.row), other], 'baseline_passed': 5, 'delivery_target': 3, 'new_passed': 2, 'current_passed': 7, 'remaining': 1}
        self.state = {'scenarios': {'P06-T015': {'status': 'passed', 'evidence_path': 'evidence/old.json'}}}

    def test_only_the_named_pass_goes_and_its_receipt_stays(self):
        outdate.outdate(self.ledger, self.state, ['P06-T015'], 'now')
        marked, other = self.ledger['rows']
        self.assertEqual((marked['status'], marked['out_of_date_receipt'], marked['verified_receipt']), ('out_of_date', 'evidence/old.json', None))
        self.assertEqual(other['status'], 'passed')
        self.assertEqual((self.ledger['current_passed'], self.ledger['remaining']), (6, 2))
        self.assertEqual(self.state['scenarios']['P06-T015'], {'status': 'out_of_date', 'evidence_path': 'evidence/old.json'})

    def test_a_check_is_not_marked_twice(self):
        outdate.outdate(self.ledger, self.state, ['P06-T015'], 'now')
        before = copy.deepcopy(self.ledger)
        with self.assertRaises(ValueError):
            outdate.outdate(self.ledger, self.state, ['P06-T015'], 'now')
        self.assertEqual(self.ledger, before)
        for wrong in ([], ['P06-T001', 'P06-T001']):
            with self.assertRaises(ValueError):
                outdate.outdate(self.ledger, self.state, wrong, 'now')

    def test_the_list_is_read_whole(self):
        self.assertEqual(outdate.listed('text T001\n- P05: T004, T024\n- XC: T001\n'), ['P05-T004', 'P05-T024', 'XC-T001'])
        named = outdate.listed((ROOT/'docs/implementation-plan/MapExperience/Phase5_TestsAndOneShip/out-of-date.md').read_text())
        self.assertEqual((len(named), len(set(named))), (84, 84))
        self.assertLessEqual(set(rerun.CHECKS), set(named))


class Queue(unittest.TestCase):
    def test_every_title_a_check_needs_is_selected_in_a_run_of_its_suite(self):
        for check, needs in rerun.CHECKS.items():
            for suite, (titles, _) in needs.items():
                for title in titles:
                    name = 'extension' if title.startswith('unadmitted extension') else suite
                    command = run_queue.RUNS[name]
                    self.assertIn(rerun.SPECS['studio' if name == 'extension' else suite][1].split()[0], command)
                    if '--grep' in command:
                        self.assertRegex(title, command[command.index('--grep') + 1], check)
                    else:
                        self.assertEqual(suite, 'publication')

    def test_the_editor_runs_apart_for_the_extension_test(self):
        self.assertFalse(re.search(run_queue.RUNS['studio'][-1], 'unadmitted extension'))
        self.assertIn('--unadmitted-extension', run_queue.RUNS['extension'])


if __name__ == '__main__':
    unittest.main()

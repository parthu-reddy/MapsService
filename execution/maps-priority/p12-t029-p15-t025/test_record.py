"""python3 -m unittest discover -s execution/maps-priority/p12-t029-p15-t025 -p 'test_*.py'"""
import copy
import unittest

import record


def good():
    accounts = [('r1', [{'profile': p, 'journey': j, 'result': 'passed'} for p in record.PROFILES for j in record.JOURNEYS])]
    suites = {'workflows': (2, {p: ('r', [(p, 'expected', 'a'), (p, 'expected', 'b')]) for p in record.PROFILES})}
    return accounts, suites, {'chromium-desktop': ('r', [('chromium-desktop', 'expected', 'long session x')])}


class Judge(unittest.TestCase):
    def problems(self, change):
        value = copy.deepcopy(good())
        change(*value)
        return record.judge(*value)[1]

    def test_complete_runs_pass(self):
        self.assertEqual(self.problems(lambda a, s, m: None), [])

    def test_a_missing_or_last_failed_journey_is_refused(self):
        self.assertTrue(self.problems(lambda a, s, m: a[0][1].pop()))
        self.assertTrue(self.problems(lambda a, s, m: a.append(('r2', [dict(a[0][1][0], result='failed')]))))

    def test_an_earlier_failure_is_kept_but_does_not_decide(self):
        accounts, suites, memory = good()
        first = accounts[0][1][0]
        matrix, problems = record.judge([('r0', [dict(first, result='failed')])] + accounts, suites, memory)
        self.assertEqual(problems, [])
        self.assertEqual([x['result'] for x in matrix[first['profile']]['real_accounts'][first['journey']]], ['failed', 'passed'])

    def test_skipped_failed_missing_or_different_tests_are_refused(self):
        p = 'firefox-desktop'
        for rows in ([(p, 'expected', 'a')], [(p, 'expected', 'a'), (p, 'skipped', 'b')], [(p, 'expected', 'a'), (p, 'unexpected', 'b')],
                     [(p, 'expected', 'a'), (p, 'expected', 'c')], [('webkit-desktop', 'expected', 'a'), (p, 'expected', 'b')]):
            self.assertTrue(self.problems(lambda a, s, m: s['workflows'][1].update({p: ('r', rows)})), rows)

    def test_a_failed_or_wrong_memory_journey_is_refused(self):
        for row in (('chromium-desktop', 'unexpected', 'long session x'), ('chromium-desktop', 'expected', 'other')):
            self.assertTrue(self.problems(lambda a, s, m: m.update({'chromium-desktop': ('r', [row])})), row)


if __name__ == '__main__':
    unittest.main()

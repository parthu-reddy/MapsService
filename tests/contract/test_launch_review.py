"""Distinct launch-state evidence separation, without deploying anything."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('launch_review', ROOT/'scripts/releasecomposition/review_launch.py')
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class LaunchReview(unittest.TestCase):
    def test_missing_authority_blocks_even_with_staging_and_other_gates(self):
        value = review.launch_state({'source':'passed'}, True, False, None)
        self.assertEqual(value['state'], 'blocked-launch')
        self.assertIn('deployment_authority_missing', value['blockers'])
        self.assertFalse(value['activation_performed'])

    def test_each_unresolved_gate_and_missing_staging_remains_visible(self):
        for gate in ['source','identity','workload','retention']:
            value = review.launch_state({gate:'open'}, False, True, None)
            self.assertEqual(value['state'], 'blocked-launch')
            self.assertEqual(set(value['blockers']), {gate,'staging_acceptance_missing'})
        for unknown in ['passed ', True, None, 'locally_verified']:
            self.assertEqual(review.launch_state({'source':unknown},True,True,None)['state'], 'blocked-launch')

    def test_staging_plus_authority_only_allows_canary_review_never_production(self):
        value = review.launch_state({'source':'passed'}, True, True, None)
        self.assertEqual(value['state'], 'ready-for-authorised-canary-review')
        self.assertFalse(value['production_validated'])
        self.assertFalse(value['production_ready'])
        self.assertFalse(value['activation_performed'])

    def test_http200_or_claimed_production_observation_needs_separate_actual_review(self):
        for observation in [{'http_status':200}, {'staging':'passed'}, {'production_validated':True}]:
            value = review.launch_state({'source':'passed'}, True, True, observation)
            self.assertEqual(value['state'], 'blocked-launch')
            self.assertFalse(value['production_validated'])


if __name__=='__main__':
    unittest.main()

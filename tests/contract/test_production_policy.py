"""Distinct target-adoption and relative-plus-absolute isolation contract."""
from pathlib import Path
import copy
import importlib.util
import json
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('production_policy', ROOT/'scripts/performance/production_policy.py')
policy_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(policy_tool)


class ProductionPolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads((ROOT/policy_tool.POLICY).read_text())
        self.workloads = json.loads((ROOT/policy_tool.WORKLOAD).read_text())
        self.target = json.loads((ROOT/policy_tool.TARGET).read_text())

    def test_adopted_targets_never_become_measured_capacity_or_provisioning(self):
        self.assertEqual(policy_tool.validate_policy(self.policy, self.workloads, self.target), [])
        for container, key in [('validation', 'capacity_rated'), ('validation', 'production_ready'), (None, 'provisioning_authorized'), (None, 'budget_approved')]:
            data = copy.deepcopy(self.policy)
            (data[container] if container else data)[key] = True
            self.assertTrue(policy_tool.validate_policy(data, self.workloads, self.target))

    def test_mixture_target_environment_and_reserves_cannot_silently_drift(self):
        mutations = [lambda d: d['workload'].update(dynamic_rps=100),
                     lambda d: d['workload']['dynamic_operation_rps'].update(routes=6),
                     lambda d: d['environment'].update(ram_gb=32),
                     lambda d: d['build_isolation'].update(p95_increase_fraction_max=1),
                     lambda d: d['build_isolation']['same_host_eligibility'].update(free_disk_fraction_min=.1),
                     lambda d: d['validation'].update(soak_hours=1),
                     lambda d: d['build_isolation'].update(correctness_acl_errors_max=1)]
        for mutate in mutations:
            data = copy.deepcopy(self.policy); mutate(data)
            self.assertTrue(policy_tool.validate_policy(data, self.workloads, self.target))

    def test_twenty_percent_boundary_and_absolute_budget_are_both_required(self):
        decide = policy_tool.interference_decision
        self.assertTrue(decide({'route':100}, {'route':120}, {'route':300})['eligible'])
        self.assertEqual(decide({'route':100}, {'route':120.001}, {'route':300})['reasons'], ['relative_interference_exceeded'])
        # A slow baseline cannot authorize an endpoint latency violation.
        self.assertEqual(decide({'route':290}, {'route':301}, {'route':300})['reasons'], ['absolute_latency_exceeded'])
        self.assertIn('correctness_or_acl_failure', decide({'route':100}, {'route':100}, {'route':300}, correct=False)['reasons'])

    def test_missing_zero_nan_and_infinite_populations_refuse(self):
        decide = policy_tool.interference_decision
        for value in [0, -1, float('nan'), float('inf'), True]:
            self.assertFalse(decide({'route':value}, {'route':100}, {'route':300})['eligible'])
        self.assertFalse(decide({'route':100}, {}, {'route':300})['eligible'])
        self.assertFalse(decide({}, {}, {})['eligible'])
        decision = decide({'route':100}, {'route':110}, {'route':300})
        self.assertFalse(decision['capacity_rated']); self.assertFalse(decision['production_ready'])

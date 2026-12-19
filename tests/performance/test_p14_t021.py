"""P14-T021: the envelope is re-derived from recorded runs, and each gate fails alone."""
import copy
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('p14_t021_envelope', ROOT/'execution/maps-priority/p14-t021-capacity/envelope.py')
envelope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(envelope)

COSTS = dict(schema_version=1, provided_by='operator', provided_on='2026-12-18', currency='USD', monthly_host_price=0, monthly_egress_price_per_tb=1,
             monthly_budget=1000, monthly_free_egress_tb=0)


def built():
    env, manifests, rated, seconds, workload = envelope.build(ROOT)
    env['cost'] = envelope.cost(COSTS, env['egress']['body_bytes_per_second'])
    return env, manifests, rated, seconds, workload


def failed(env, manifests, rated, seconds, workload):
    return sorted(k for k, v in envelope.gates(env, manifests, rated, seconds, workload).items() if not v)


class Envelope(unittest.TestCase):
    def test_the_rating_is_the_passed_rated_mix_and_never_the_failed_smoke(self):
        env = built()[0]
        self.assertEqual((env['rating']['offers_per_second'], env['rating']['seconds']), (220, 1800))
        self.assertEqual((env['tested_above_rating']['offers_per_second'], env['tested_above_rating']['verdict']), (500, 'failed'))
        self.assertFalse(env['availability']['funded_high_availability'])

    def test_egress_is_body_bytes_times_offers(self):
        self.assertEqual(envelope.egress(dict(a=dict(mean_bytes=100, offered=20), b=dict(mean_bytes=10, offered=10)), 10), 210)

    def test_the_month_is_host_plus_upper_bound_egress_against_the_budget(self):
        got = envelope.cost(dict(COSTS, monthly_host_price=5, monthly_egress_price_per_tb=2, monthly_budget=100), 1_000_000)
        self.assertEqual(got['egress_tb_upper_bound'], 2.6)
        self.assertEqual(got['monthly_total_upper_bound'], round(5 + 2.592 * 2, 2))
        self.assertTrue(got['within_budget'])

    def test_with_provided_costs_every_gate_holds(self):
        self.assertEqual(failed(*built()), [])

    def test_unprovided_costs_block_the_real_envelope(self):
        env, manifests, rated, seconds, workload = envelope.build(ROOT)
        env['cost'] = envelope.cost(dict(COSTS, monthly_budget=None), env['egress']['body_bytes_per_second'])  # whatever the file now says
        self.assertEqual(failed(env, manifests, rated, seconds, workload), ['g6_operator_price_and_budget_provided', 'g7_within_budget'])

    def test_only_egress_above_the_free_allowance_is_priced(self):
        bps = 1e12 / (86400 * 30) * 65.7   # 65.7 TB a month
        cost = envelope.cost(dict(COSTS, monthly_free_egress_tb=10, monthly_egress_price_per_tb=2, monthly_budget=1000), bps)
        self.assertEqual((cost['billable_egress_tb'], cost['monthly_total_upper_bound']), (55.7, 111.4))
        within = envelope.cost(dict(COSTS, monthly_free_egress_tb=100, monthly_egress_price_per_tb=2, monthly_budget=0), bps)
        self.assertEqual((within['billable_egress_tb'], within['within_budget']), (0.0, True))
        over = envelope.cost(dict(COSTS, monthly_free_egress_tb=10, monthly_egress_price_per_tb=2, monthly_budget=100), bps)
        self.assertFalse(over['within_budget'])

    def test_the_real_operator_file_names_the_allowance_and_leaves_the_overage_price_to_the_operator(self):
        costs = json.loads((ROOT/envelope.COSTS).read_text())
        self.assertEqual(costs['monthly_free_egress_tb'], 10)
        self.assertIsNone(costs['monthly_egress_price_per_tb'])
        self.assertIsNone(envelope.cost(costs, 1e6), 'a missing price must block, not default to zero')

    def test_each_missing_cost_field_blocks(self):
        for key in ('provided_by', 'provided_on', 'currency', 'monthly_host_price', 'monthly_egress_price_per_tb', 'monthly_budget', 'monthly_free_egress_tb'):
            self.assertIsNone(envelope.cost(dict(COSTS, **{key: None}), 1), key)

    def alone(self, gate, change):
        env, manifests, rated, seconds, workload = built()
        env, manifests, rated = copy.deepcopy((env, manifests, rated))
        changed = change(env, manifests, rated)
        seconds = changed if isinstance(changed, int) else seconds
        self.assertEqual(failed(env, manifests, rated, seconds, workload), [gate])

    def test_g1_a_failed_rated_run(self):
        self.alone('g1_rating_from_a_passed_full_run', lambda e, m, r: m['P14-T005'].update(status='failed'))

    def test_g1_a_short_run(self):
        self.alone('g1_rating_from_a_passed_full_run', lambda e, m, r: 60)

    def test_g1_a_changed_workload(self):
        self.alone('g1_rating_from_a_passed_full_run', lambda e, m, r: r.update(workload_sha256='x'))

    def test_g2_a_rating_above_the_passed_mix(self):
        self.alone('g2_rating_is_not_above_the_passed_mix', lambda e, m, r: e['rating'].update(offers_per_second=500))

    def test_g3_unnamed_regions(self):
        self.alone('g3_names_hardware_regions_data_mix_availability_limits', lambda e, m, r: e.update(regions={}))

    def test_g4_a_missing_browser_record(self):
        self.alone('g4_browser_measurements_present', lambda e, m, r: e['browser'].update({'P14-T014': False}))

    def test_g5_no_measured_dataset(self):
        self.alone('g5_storage_measurements_present', lambda e, m, r: [d.update(bytes=None) for d in e['data']])

    def test_g7_over_budget(self):
        self.alone('g7_within_budget', lambda e, m, r: e['cost'].update(within_budget=False))

    def test_g8_a_funded_ha_claim(self):
        self.alone('g8_no_funded_ha_claim', lambda e, m, r: e['availability'].update(funded_high_availability=True))

    def test_record_writes_nothing_while_blocked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = envelope.build(ROOT)[0]
            for path in [*env['sources']]:
                (root/path).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT/path, root/path)
            (root/envelope.COSTS).write_text(json.dumps(dict(COSTS, monthly_budget=None)))
            with redirect_stdout(io.StringIO()):
                self.assertEqual(envelope.main(['--record'], root), 2)
            self.assertFalse((root/envelope.EVIDENCE/'capacity-cost-envelope.json').exists())
            (root/envelope.COSTS).write_text(json.dumps(COSTS))
            with redirect_stdout(io.StringIO()):
                self.assertEqual(envelope.main(['--record'], root), 0)
            self.assertTrue((root/envelope.EVIDENCE/'manifest.json').exists())


if __name__ == '__main__':
    unittest.main()

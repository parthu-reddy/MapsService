"""Delivery closure controls; these do not execute or establish product acceptance."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('acceptance_batch', ROOT/'scripts/testing/acceptance_batch.py')
batch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(batch)


class AcceptanceBatch(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.original = dict(id='T001', work_package_ids=['W01'], preconditions=['active/prior references'],
                             steps=['dry/actual collection at cutoff and rollback'], expected=['protect references', 'refuse unsafe capacity'])
        self.row = dict(scenario_id='T001', owner='OG07', status='partial_implementation_verified',
                        original_procedure=self.original, dependencies={'W01': ['W00']})
        self.ledger = dict(baseline_passed=3, delivery_target=1, new_passed=0, current_passed=3, remaining=1, rows=[self.row])
        self.write('ledger.json', self.ledger)
        self.write('baseline.json.snapshot', self.ledger)
        self.write('tracker.json', {'work_packages': [dict(id='W01', dependencies=['W00'])]})
        self.plan = dict(schema_version=1, batch_id='closure', ledger_path='ledger.json', tracker_path='tracker.json',
                         baseline_ledger=dict(path='baseline.json.snapshot', sha256=self.sha('baseline.json.snapshot')),
                         baseline_counts=dict(current_passed=3, new_passed=0, remaining=1),
                         verification=dict(heavy_concurrency=1, shared_gates='once_after_related_changes'),
                         targets=[dict(scenario_id='T001', owner='OG07', original_procedure=copy.deepcopy(self.original),
                                       original_procedure_sha256=batch.procedure_hash(self.original), dependencies={'W01': ['W00']},
                                       implementation_scope='owned tiny collector fixture', remaining_work=['collector and full procedure'],
                                       acceptance_mapping={key: {'remaining_checks': ['distinct original observation']} for key in ['preconditions:0', 'steps:0', 'expected:0', 'expected:1']})])

    def write(self, name, value):
        (self.root/name).write_text(json.dumps(value))

    def sha(self, name):
        return hashlib.sha256((self.root/name).read_bytes()).hexdigest()

    def test_preflight_keeps_complete_procedure_and_does_not_mutate_counts(self):
        before = (self.root/'ledger.json').read_bytes()
        result, code = batch.check(self.root, self.plan)
        self.assertEqual((code, result['status'], result['batch_complete']), (0, 'preflight_valid', False))
        self.assertEqual((self.root/'ledger.json').read_bytes(), before)

    def test_omitted_original_criteria_and_changed_dependencies_refuse(self):
        for mutate in [lambda t: t['original_procedure']['expected'].pop(),
                       lambda t: t['acceptance_mapping'].pop('expected:1'),
                       lambda t: t.update(dependencies={'W01': []}),
                       lambda t: t.update(remaining_work=[]),
                       lambda t: t.update(owner='OTHER')]:
            plan = copy.deepcopy(self.plan)
            mutate(plan['targets'][0])
            with self.assertRaises(batch.InvalidBatch):
                batch.check(self.root, plan)

    def test_ci_or_component_success_cannot_complete_an_open_target(self):
        self.row['ci_gates_passed'] = 14
        self.row['engineering_verified'] = True
        self.write('ledger.json', self.ledger)
        result, code = batch.check(self.root, self.plan, finish=True)
        self.assertEqual((code, result['batch_complete'], result['acceptance_passes_added']), (2, False, 0))
        self.assertEqual(result['targets'][0]['status'], 'unfinished')

    def test_missing_or_corrupt_acceptance_evidence_cannot_complete(self):
        self.row.update(status='passed', verified_receipt='proof.json')
        self.ledger.update(current_passed=4, new_passed=1, remaining=0)
        self.write('ledger.json', self.ledger)
        with self.assertRaises(batch.InvalidBatch):
            batch.check(self.root, self.plan, finish=True)
        self.make_proof()
        (self.root/'source.txt').write_text('changed')
        with self.assertRaises(batch.InvalidBatch):
            batch.check(self.root, self.plan, finish=True)

    def make_proof(self):
        (self.root/'source.txt').write_text('owned input')
        self.write('observation.json', {'actual': 'owned control test only'})
        proof = dict(schema_version=1, id='T001', status='passed', scope='Synthetic delivery-control unit fixture',
                     command=['owned-test'], started_at_utc='2026-10-29T00:00:00Z', finished_at_utc='2026-10-29T00:00:01Z',
                     inputs_sha256={'source.txt': self.sha('source.txt')},
                     artifacts=[dict(path='observation.json', sha256=self.sha('observation.json'))], limitations=['not a product pass'])
        self.write('proof.json', proof)

    def test_current_passed_target_requires_full_existing_manifest_hash_audit(self):
        self.make_proof()
        self.row.update(status='passed', verified_receipt='proof.json')
        self.ledger.update(current_passed=4, new_passed=1, remaining=0)
        self.write('ledger.json', self.ledger)
        result, code = batch.check(self.root, self.plan, finish=True)
        self.assertEqual((code, result['batch_complete'], result['acceptance_passes_added']), (0, True, 1))
        self.assertEqual(result['targets'][0]['remaining_work'], [])
        with self.assertRaises(batch.InvalidBatch):
            batch.check(self.root, self.plan)

    def test_blocker_stays_unfinished_and_requires_existing_evidence(self):
        target = self.plan['targets'][0]
        target['blocker'] = dict(reason='missing approved fixture resource', affected_criteria=['preconditions:0'], evidence_path='blocker.json')
        with self.assertRaises(ValueError):
            batch.check(self.root, self.plan, finish=True)
        self.write('blocker.json', {'provided': False})
        result, code = batch.check(self.root, self.plan, finish=True)
        self.assertEqual((code, result['batch_complete'], result['targets'][0]['status']), (2, False, 'blocked_unfinished'))

    def test_duplicate_targets_and_changed_baseline_bytes_refuse(self):
        plan = copy.deepcopy(self.plan)
        plan['targets'].append(copy.deepcopy(plan['targets'][0]))
        with self.assertRaises(batch.InvalidBatch):
            batch.check(self.root, plan)
        (self.root/'baseline.json.snapshot').write_text('{}')
        with self.assertRaises(batch.InvalidBatch):
            batch.check(self.root, self.plan)

    def test_claimed_pass_with_unchanged_counts_refuses(self):
        self.make_proof()
        self.row.update(status='passed', verified_receipt='proof.json')
        self.write('ledger.json', self.ledger)
        with self.assertRaises(batch.InvalidBatch):
            batch.check(self.root, self.plan, finish=True)

    def test_campaign_requires_delivery_plan_or_explicit_engineering_reason(self):
        spec = importlib.util.spec_from_file_location('maps93_batch_test', ROOT/'scripts/testing/maps93.py')
        campaign = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(campaign)
        self.write('plan.json', self.plan)
        self.assertEqual(campaign.delivery_preflight(self.root, 'plan.json')['status'], 'preflight_valid')
        with self.assertRaises(ValueError):
            campaign.delivery_preflight(self.root, 'missing.json')
        with self.assertRaises(ValueError):
            campaign.delivery_preflight(self.root, 'plan.json', '  ')
        result = campaign.delivery_preflight(self.root, 'missing.json', 'isolate a retained failure')
        self.assertEqual((result['status'], result['batch_complete']), ('engineering_only', False))
        self.assertEqual(campaign.campaign_selection(['releases', 'ci'], None, True), ['releases', 'ci'])
        with self.assertRaises(ValueError):
            campaign.campaign_selection(None, None, True)
        with self.assertRaises(ValueError):
            campaign.campaign_selection(None, ' ', True)
        self.assertEqual(set(campaign.campaign_selection(None, 'required complete browser/path regression', True)), set(campaign.SUITES))

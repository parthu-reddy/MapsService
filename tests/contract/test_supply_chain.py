"""Distinct launch-gate faults absent from secret/hygiene/native-input suites."""
from pathlib import Path
import copy
import importlib.util
import unittest

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('supply_chain',ROOT/'scripts/security/supply_chain.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class SupplyChainGate(unittest.TestCase):
    def setUp(self):
        self.subjects=[dict(id='image:engine',kind='image',reference='registry/engine:1@sha256:'+'a'*64,sha256='sha256:'+'a'*64,architecture='arm64',packages=1)]
        self.scans=[dict(subject='image:engine',subject_sha256='sha256:'+'a'*64,status='complete',evidence_sha256='b'*64,vulnerabilities=[])]

    def test_unavailable_empty_duplicate_and_wrong_subject_scans_never_clear(self):
        for scans in [[],self.scans*2,[{**self.scans[0],'status':'unavailable'}],[{**self.scans[0],'subject_sha256':'different'}],[{**self.scans[0],'evidence_sha256':None}]]:
            self.assertFalse(module.evaluate(self.subjects,scans)['launch_eligible'])
        self.assertFalse(module.evaluate([],[])['launch_eligible'])

    def test_critical_high_unknown_and_case_variants_block_without_implicit_exception(self):
        for severity in ['critical','high','High','unknown','']:
            scans=copy.deepcopy(self.scans);scans[0]['vulnerabilities']=[dict(id='CVE-owned-fixture',severity=severity)]
            decision=module.evaluate(self.subjects,scans)
            self.assertFalse(decision['launch_eligible']);self.assertEqual(decision['exceptions_applied'],[])

    def test_immutable_reference_and_observed_architecture_are_required(self):
        for mutate in [dict(reference='registry/engine:latest'),dict(architecture=None),dict(reference='registry/engine:1@sha256:short'),dict(sha256=None),dict(packages=0)]:
            subjects=[{**self.subjects[0],**mutate}]
            self.assertFalse(module.evaluate(subjects,self.scans)['launch_eligible'])

    def test_nonmandatory_findings_remain_reported_without_production_claim(self):
        scans=copy.deepcopy(self.scans);scans[0]['vulnerabilities']=[dict(id='CVE-owned-low',severity='low')]
        decision=module.evaluate(self.subjects,scans)
        self.assertTrue(decision['launch_eligible']);self.assertEqual(len(decision['findings']),1);self.assertFalse(decision['production_ready'])
        scans[0]['vulnerabilities'].append(dict(id='CVE-owned-high',severity='high'))
        self.assertFalse(module.evaluate(self.subjects,scans)['launch_eligible'])

"""Distinct candidate/quarantine integrity contract; geometry oracles are reused."""
from pathlib import Path
import copy
import hashlib
import json
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/sources'))
import postal_quality_policy as quality


class PostalQualityPolicy(unittest.TestCase):
    def setUp(self):
        self.index = dict(scope='unadmitted_original_postal_feature_ranges',
                          source_sha256='a'*64, source_bytes=100, production_admitted=False,
                          rows=[dict(postal_code=code, offset=i*10, bytes=9, feature_sha256=h*64)
                                for i,(code,h) in enumerate([('110001','b'),('110002','c'),('110003','d')])])
        self.overlaps = [dict(left='110001',right='110002',relation='AREA_OVERLAP',
                              source_feature_sha256=['b'*64,'c'*64])]
        self.policy = dict(schema_version=1, action='quarantine_entire_affected_pin',
                           geometry_repair=False, source_admitted=False, source_sha256='a'*64,
                           quarantined_codes=['110001','110002'])

    def candidate(self):
        allowed, excluded = quality.partition(self.index,self.overlaps,self.policy)
        return dict(scope='inactive_unadmitted_postal_ranges_with_quality_exclusions',
                    source_sha256='a'*64,source_bytes=100,rows=allowed,quarantined_rows=excluded,
                    source_admitted=False,production_ready=False,coverage_complete=False)

    def test_complete_exact_partition_preserves_original_rows_and_source(self):
        before = copy.deepcopy((self.index,self.overlaps,self.policy))
        candidate = self.candidate()
        self.assertEqual(quality.verify_candidate(candidate,self.index,self.overlaps,self.policy),(1,2))
        self.assertEqual(candidate['rows'],[self.index['rows'][2]])
        self.assertEqual((self.index,self.overlaps,self.policy),before)
        for row in candidate['quarantined_rows']:
            self.assertEqual(row['reason'],'SOURCE_INTERIOR_OVERLAP')

    def test_missing_extra_or_duplicate_quarantine_codes_refuse(self):
        for codes in [['110001'],['110001','110002','110003'],['110001','110001','110002']]:
            with self.subTest(codes=codes), self.assertRaisesRegex(quality.Refusal,'QUARANTINE'):
                quality.partition(self.index,self.overlaps,dict(self.policy,quarantined_codes=codes))

    def test_changed_source_feature_or_duplicate_defect_refuses(self):
        for mutation in ['source','feature','duplicate','unknown']:
            index,overlaps,policy = copy.deepcopy((self.index,self.overlaps,self.policy))
            if mutation=='source':policy['source_sha256']='e'*64
            elif mutation=='feature':overlaps[0]['source_feature_sha256'][0]='e'*64
            elif mutation=='duplicate':overlaps.append(copy.deepcopy(overlaps[0]))
            else:overlaps[0]['right']='999999'
            with self.subTest(mutation=mutation), self.assertRaises(quality.Refusal):
                quality.partition(index,overlaps,policy)

    def test_duplicate_pin_overlapping_ranges_and_bool_offsets_refuse(self):
        for mutation in ['duplicate','range','bool']:
            index=copy.deepcopy(self.index)
            if mutation=='duplicate':index['rows'][1]['postal_code']='110001'
            elif mutation=='range':index['rows'][1]['offset']=1
            else:index['rows'][0]['offset']=True
            with self.subTest(mutation=mutation), self.assertRaises(quality.Refusal):
                quality.partition(index,self.overlaps,self.policy)

    def test_reinclusion_changed_allowed_bytes_or_admission_claim_refuses(self):
        for mutation in ['reinclusion','changed','admitted','complete']:
            candidate=self.candidate()
            if mutation=='reinclusion':candidate['rows'].append(self.index['rows'][0])
            elif mutation=='changed':candidate['rows'][0]=dict(candidate['rows'][0],offset=21)
            elif mutation=='admitted':candidate['source_admitted']=True
            else:candidate['coverage_complete']=True
            with self.subTest(mutation=mutation), self.assertRaises(quality.Refusal):
                quality.verify_candidate(candidate,self.index,self.overlaps,self.policy)

    def test_reference_hash_symlink_and_traversal_are_refused(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name).resolve(); path=root/'review.json';path.write_text('{}')
            digest=hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(quality.read_reference(root,dict(path='review.json',sha256=digest)),path)
            (root/'link.json').symlink_to(path)
            for reference in [dict(path='review.json',sha256='e'*64),
                              dict(path='../review.json',sha256=digest),dict(path='link.json',sha256=digest)]:
                with self.subTest(reference=reference), self.assertRaises(quality.Refusal):
                    quality.read_reference(root,reference)


if __name__ == '__main__':
    unittest.main()

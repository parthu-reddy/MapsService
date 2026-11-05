"""Distinct original-procedure audit: raw runtime facts override green summaries."""
from pathlib import Path
import copy,gzip,hashlib,importlib.util,json,unittest
from recorded_fixtures import document,read
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('failed_import_review',ROOT/'scripts/testing/review_failed_import.py');review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)
class FailedImportReview(unittest.TestCase):
 def setUp(self):
  self.r=document('failed-import-report.json');self.rows=[json.loads(x) for x in read('failed-import-responses.jsonl').splitlines()]
 def test_complete_actual_runtime_witnesses(self):
  got=review.audit_observations(self.r,self.rows);self.assertEqual((got['requests'],got['same_candidate_attempts'],got['explicit_refused_retry'],got['user_tables']),(102,8,9,55))
 def test_green_summary_cannot_hide_corrupt_http200(self):
  self.r['status']='passed';self.rows[0]['body_sha256']='0'*64
  with self.assertRaises(AssertionError):review.audit_observations(self.r,self.rows)
 def test_stale_release_refused(self):
  self.rows[4]['release']='1'*64
  with self.assertRaises(AssertionError):review.audit_observations(self.r,self.rows)
 def test_user_data_change_refused(self):
  self.r['user_tables_after'][next(iter(self.r['user_tables_after']))]='2'*64
  with self.assertRaises(AssertionError):review.audit_observations(self.r,self.rows)
 def test_candidate_success_or_source_swap_refused(self):
  for field,value in [('status','succeeded'),('source_sha256','3'*64)]:
   r=copy.deepcopy(self.r);r['candidate_history']['events'][0][field]=value
   with self.assertRaises(AssertionError):review.audit_observations(r,self.rows)
 def test_retry_counter_change_and_slow_cancel_refused(self):
  r=copy.deepcopy(self.r);r['candidate_attempts'][-1]['reply']['state']['attempts']=9
  with self.assertRaises(AssertionError):review.audit_observations(r,self.rows)
  self.r['cancel_elapsed_seconds']=3
  with self.assertRaises(AssertionError):review.audit_observations(self.r,self.rows)
 def test_missing_actual_map_during_fault_refused(self):
  self.rows=[x for x in self.rows if not(x['stage']=='scratch_exhaustion' and x['kind']=='mvt')]
  for i,x in enumerate(self.rows):x['sequence']=i
  with self.assertRaises(AssertionError):review.audit_observations(self.r,self.rows)
 def test_unknown_runtime_failure_never_waived(self):
  parent=document('failed-import-parent.json');review.audit_terminal_outcome(parent,self.r)
  self.r['errors']=['unknown_native_failure']
  with self.assertRaises(AssertionError):review.audit_terminal_outcome(parent,self.r)
 def test_original_candidate_bytes_reconstruct_only_to_native_hashes(self):
  m=document('candidate-manifest.json');source=gzip.decompress(read('candidate.geojson.gz.snapshot'));self.assertEqual(hashlib.sha256(source).hexdigest(),self.r['candidate_oracle']['source_sha256']);got=review.recover_exact_candidate(self.r,source,m);self.assertEqual(len(got),22)
  self.r['candidate_history']['files']['parsed.json']='4'*64
  with self.assertRaises(AssertionError):review.recover_exact_candidate(self.r,source,m)
if __name__=='__main__':unittest.main()

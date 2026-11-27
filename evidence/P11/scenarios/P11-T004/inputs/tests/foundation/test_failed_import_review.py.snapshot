"""Distinct original-procedure audit: raw runtime facts override green summaries."""
from pathlib import Path
import copy,importlib.util,json,unittest
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('failed_import_review',ROOT/'scripts/testing/review_failed_import.py');review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)
CHILD=ROOT/'evidence/P15/failed-import-runs/20261101T153524.301525Z'
class FailedImportReview(unittest.TestCase):
 def setUp(self):
  self.r=json.loads((CHILD/'report.json').read_text());self.rows=[json.loads(x) for x in (CHILD/'responses.jsonl').read_text().splitlines()]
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
  parent=json.loads((ROOT/'evidence/P13/release-composition-runs/20261101T153322.281589Z/report.json').read_text());review.audit_terminal_outcome(parent,self.r)
  self.r['errors']=['unknown_native_failure']
  with self.assertRaises(AssertionError):review.audit_terminal_outcome(parent,self.r)
 def test_original_candidate_bytes_reconstruct_only_to_native_hashes(self):
  n=next(x for x in self.r['inputs_sha256'] if x.endswith('/import-fixtures/candidate-manifest.json'));m=json.loads((ROOT/n).read_text());source=(ROOT/n).parent/m['original_object_uri'];got=review.recover_exact_candidate(self.r,source.read_bytes(),m);self.assertEqual(len(got),22)
  self.r['candidate_history']['files']['parsed.json']='4'*64
  with self.assertRaises(AssertionError):review.recover_exact_candidate(self.r,source.read_bytes(),m)
if __name__=='__main__':unittest.main()

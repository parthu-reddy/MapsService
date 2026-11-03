"""Distinct evidence-loss faults for owned Linux generator export/retirement."""
from pathlib import Path
import hashlib,importlib.util,sys,tempfile,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'scripts/dev'),str(ROOT/'scripts/implementation')]
spec=importlib.util.spec_from_file_location('generator_io',ROOT/'scripts/releasecomposition/generator_io.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class GeneratorExports(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.source=self.root/'rows.export';self.target=self.root/'responses.jsonl';self.raw=b'{"stage":"baseline","correct":true}\n';self.source.write_bytes(self.raw);self.digest=hashlib.sha256(self.raw).hexdigest()
 def test_verified_append_preserves_prior_stage_and_retires_only_export(self):
  prior=b'owned earlier raw response\n';self.target.write_bytes(prior);receipt=module.verified_append(self.source,self.target,self.digest)
  self.assertEqual(receipt,dict(offset=len(prior),bytes=len(self.raw),sha256=self.digest));self.assertEqual(self.target.read_bytes(),prior+self.raw);self.assertFalse(self.source.exists())
 def test_digest_fault_retains_first_failure_and_prior_stage(self):
  self.target.write_bytes(b'prior\n')
  with self.assertRaisesRegex(ValueError,'generator_export_integrity_failed'):module.verified_append(self.source,self.target,'0'*64)
  self.assertEqual(self.source.read_bytes(),self.raw);self.assertEqual(self.target.read_bytes(),b'prior\n')
 def test_symlink_source_or_target_and_oversize_are_refused(self):
  link=self.root/'source-link';link.symlink_to(self.source)
  with self.assertRaises(ValueError):module.verified_append(link,self.target,self.digest)
  target_link=self.root/'target-link';target_link.symlink_to(self.source)
  with self.assertRaises(ValueError):module.verified_append(self.source,target_link,self.digest)
  self.assertEqual(self.source.read_bytes(),self.raw)
  with self.source.open('wb')as stream:stream.truncate((512<<20)+1)
  with self.assertRaises(ValueError):module.verified_append(self.source,self.target,self.digest)
  self.assertTrue(self.source.exists())
 def test_unexported_volume_is_preserved_without_any_delete_call(self):
  owner=module.LinuxGeneratorIO.__new__(module.LinuxGeneratorIO);owner.stop_monitor=lambda:None;owner.created=True;owner.unexported=True;owner.volume='owned-failed-volume';owner.exports=[];owner.seed_hashes={'/data/node':'1'*64};calls=[];owner.call=lambda *a,**k:calls.append(a)
  receipt=owner.close();self.assertEqual(receipt['status'],'preserved_unexported');self.assertEqual(receipt['volume'],owner.volume);self.assertEqual(calls,[])
if __name__=='__main__':unittest.main()

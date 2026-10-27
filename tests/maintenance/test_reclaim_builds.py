"""APFS replacement/rollback/isolation contracts, distinct from cache deletion."""
from pathlib import Path
import importlib.util,os,sys,tempfile,unittest,subprocess
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('reclaim_builds',ROOT/'scripts/maintenance/reclaim_builds.py');reclaim=importlib.util.module_from_spec(spec);spec.loader.exec_module(reclaim)

@unittest.skipUnless(sys.platform=='darwin','APFS native contract')
class BuildReclaimSafety(unittest.TestCase):
 def fixture(self,root):
  a=root/'.tools/mapexperience/20261020T000000.000000Z/maps-public';b=root/'.tools/mapexperience/20261020T010000.000000Z/maps-public'
  for p in [a,b]:p.parent.mkdir(parents=True);p.write_bytes(b'independent known fixture\n'*1024);p.chmod(0o755)
  os.utime(b,ns=(1_700_000_000_000_000_000,1_700_000_000_000_000_000));return a,b
 def test_exact_contents_metadata_paths_and_future_writes_remain_independent(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'.tools') as folder:
   root=Path(folder);a,b=self.fixture(root);raw=a.read_bytes();old=b.stat();digest=reclaim.sha(a)
   for p in [a,b]:
    subprocess.run(['xattr','-w','com.mapsservice.reclaim-fixture','owned-fixture',str(p)],check=True)
    subprocess.run(['chmod','+a','everyone allow read',str(p)],check=True)
    os.chflags(p,0x40)
   self.assertEqual(reclaim.reclaim_one(root,a,b,digest),len(raw));self.assertEqual(b.read_bytes(),raw);self.assertEqual(a.read_bytes(),raw)
   self.assertEqual(b.stat().st_mtime_ns,old.st_mtime_ns);self.assertEqual(b.stat().st_mode,old.st_mode);self.assertNotEqual(a.stat().st_ino,b.stat().st_ino)
   self.assertEqual(subprocess.check_output(['xattr','-p','com.mapsservice.reclaim-fixture',str(b)],text=True).strip(),'owned-fixture')
   self.assertIn('everyone allow read',subprocess.check_output(['ls','-le',str(b)],text=True))
   b.write_bytes(b'changed clone');self.assertEqual(a.read_bytes(),raw)
   self.assertFalse(list(b.parent.glob('.maps-reclaim-*')))
 def test_wrong_hash_path_traversal_and_symlinks_preserve_originals(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'.tools') as folder:
   root=Path(folder);a,b=self.fixture(root);raw=b.read_bytes();inode=b.stat().st_ino
   with self.assertRaisesRegex(reclaim.Refusal,'hash_disagreement'):reclaim.reclaim_one(root,a,b,'0'*64)
   self.assertEqual(b.stat().st_ino,inode);self.assertEqual(b.read_bytes(),raw)
   self.assertFalse(reclaim.allowed(root,root/'.tools/mapexperience/../../evidence/maps-public'))
   for n in ['.tools/dev/test-123456789a/image/maps-edge','.tools/dev/test-123456789a/operator-image/maps-db','.tools/P10/editor-browser/20261020T000000.000000Z/maps-db']:
    p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);p.chmod(0o755)
    self.assertTrue(reclaim.allowed(root,p),n)
   for n in ['.tools/dev/current/image/maps-edge','.tools/P10/editor-browser/current/maps-db','.tools/P02/actual-map-preview/maps-edge','data/originals/maps-db','evidence/maps-db']:
    p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    self.assertFalse(reclaim.allowed(root,p),n)
   b.unlink();b.symlink_to(a);self.assertFalse(reclaim.allowed(root,b))
   self.assertEqual(a.read_bytes(),raw)
 def test_corrupt_clone_and_source_race_refuse_before_atomic_swap(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'.tools') as folder:
   root=Path(folder);a,b=self.fixture(root);raw=b.read_bytes();inode=b.stat().st_ino;digest=reclaim.sha(a)
   def corrupt(source,temp):reclaim.clone(source,temp);temp.write_bytes(b'bad copy')
   with self.assertRaisesRegex(reclaim.Refusal,'replacement_verification_failed'):reclaim.reclaim_one(root,a,b,digest,corrupt)
   self.assertEqual(b.stat().st_ino,inode);self.assertEqual(b.read_bytes(),raw);self.assertFalse(list(b.parent.glob('.maps-reclaim-*')))
   def race(source,temp):reclaim.clone(source,temp);source.write_bytes(b'changed during clone')
   with self.assertRaisesRegex(reclaim.Refusal,'file_changed_before_commit'):reclaim.reclaim_one(root,a,b,digest,race)
   self.assertEqual(b.stat().st_ino,inode);self.assertEqual(b.read_bytes(),raw);self.assertFalse(list(b.parent.glob('.maps-reclaim-*')))
 def test_provider_runtime_is_excluded_and_project_node_job_stays_busy(self):
  from unittest.mock import patch
  root=Path('/owned/MapsService')
  listing='999991 node /Applications/ChatGPT.app/Contents/Resources/cua_node/lib/node_modules/@oai/cua-repl/bin/cua-repl.mjs\n999992 node scripts/build.mjs\n'
  with patch.object(reclaim.subprocess,'check_output',return_value=listing),patch.object(reclaim.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'n/owned/MapsService\n','')):
   self.assertEqual(reclaim.busy(root),[999992])
 def test_retained_artifact_sharing_preserves_failure_bytes_and_independent_writes(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'.tools') as folder:
   root=Path(folder);a=root/'evidence/P13/phone-preview-checks/20261026T000000.000000Z/browser/workspace-network.json';b=a.parent/'attachments/network.json'
   for p in [a,b]:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b'{"owned_failure_evidence":"unchanged"}\n'*4096);p.chmod(0o644)
   raw=a.read_bytes();before=b.stat();digest=reclaim.sha(a)
   self.assertTrue(reclaim.allowed(root,a));self.assertEqual(reclaim.reclaim_one(root,a,b,digest),len(raw));self.assertEqual(b.read_bytes(),raw);self.assertEqual(b.stat().st_mtime_ns,before.st_mtime_ns);self.assertNotEqual(a.stat().st_ino,b.stat().st_ino)
   b.write_bytes(b'future independent bytes');self.assertEqual(a.read_bytes(),raw)
   for n in ['evidence/P13/P13-W01/manifest.json','evidence/P13/phone-preview-checks/current/network.json','phased-plan/01/HumanResponsibility/resources/upload.json','data/originals/original.json']:
    p=root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);self.assertFalse(reclaim.allowed(root,p),n)
 def test_post_swap_fault_rolls_back_exact_original(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'.tools') as folder:
   root=Path(folder);a,b=self.fixture(root);raw=b.read_bytes();inode=b.stat().st_ino;digest=reclaim.sha(a);real_sha=reclaim.sha;swapped=False;real_swap=reclaim.swap
   def observed_swap(x,y):
    nonlocal swapped
    real_swap(x,y);swapped=not swapped
   def damaged_read(p):return '0'*64 if p==b and swapped else real_sha(p)
   from unittest.mock import patch
   with patch.object(reclaim,'swap',observed_swap),patch.object(reclaim,'sha',damaged_read):
    with self.assertRaisesRegex(reclaim.Refusal,'post_swap_verification_failed'):reclaim.reclaim_one(root,a,b,digest)
   self.assertEqual(b.stat().st_ino,inode);self.assertEqual(b.read_bytes(),raw);self.assertFalse(list(b.parent.glob('.maps-reclaim-*')))
if __name__=='__main__':unittest.main()

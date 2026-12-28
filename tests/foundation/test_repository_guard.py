from pathlib import Path
import importlib.util,random,tempfile,unittest,sys
ROOT=Path(__file__).resolve().parents[2];spec=importlib.util.spec_from_file_location('guard',ROOT/'scripts/dev/repository_guard.py');guard=importlib.util.module_from_spec(spec);sys.modules[spec.name]=guard;spec.loader.exec_module(guard)
class GuardTests(unittest.TestCase):
 def test_fast_scan_matches_original_rules_on_binary_and_boundary_cases(self):
  # Independent exhaustive regex oracle includes all supported key/token kinds,
  # malformed prefixes, word boundaries and multiple findings in one file.
  values=[b'-----BEGIN '+kind+b'PRIVATE KEY-----' for kind in [b'',b'RSA ',b'EC ',b'OPENSSH ',b'DSA ',b'ENCRYPTED ']]
  values += [b'AKIA'+b'Z'*16,b'AKIA'+b'z'*16,b'AKIA'+b'Z'*15,b'AKIA'+b'Z'*17]
  values += [b'gh'+bytes([kind])+b'_'+b'a'*count for kind in b'pousrx' for count in [35,36,255,256]]
  values += [b'github'+b'_pat_'+b'a'*count for count in [59,60]]+[b'xo'+b'xb-'+b'1'*count for count in [9,10]]+[b'AI'+b'za'+b'b'*count for count in [34,35,36]]
  values += [b'.'.join([b'ey'+b'J'+b'a'*10,b'ey'+b'J'+b'b'*10,b'c'*count]) for count in [19,20]]
  rng=random.Random(401);bodies=[rng.randbytes(65536),b'ordinary source',b'\x00'.join(values)]
  bodies += [left+value+right for value in values for left,right in [(b'',b''),(b'\x00',b'\xff'),(b'x',b' '),(b' ',b'_')]]
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp)
   for index,body in enumerate(bodies):
    name=str(index)+'.bin';(root/name).write_bytes(body)
    expected=[{'path':name,'code':code} for code,pattern in guard.SIGNATURES if pattern.search(body)]
    self.assertEqual(guard.scan_paths(root,[name]),expected)
 def test_secret_canary_rejected_without_echoing_value(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);value='gh'+'p_'+'a'*36;(root/'canary.txt').write_text(value);findings=guard.scan_paths(root,['canary.txt']);self.assertEqual(findings,[{'path':'canary.txt','code':'github_classic_token'}]);self.assertNotIn(value,str(findings))
 def test_every_kind_of_key_is_found(self):
  kinds={'private_key':b'-----BEGIN '+b'ENCRYPTED PRIVATE KEY-----','aws_access_id':b'AKIA'+b'Z'*16,'github_classic_token':b'gh'+b'p_'+b'a'*36,'github_fine_token':b'github'+b'_pat_'+b'a'*60,
   'slack_token':b'xo'+b'xb-'+b'1'*12,'google_api_key':b'AI'+b'za'+b'b'*35,'signed_token':b'.'.join([b'ey'+b'J'+b'a'*10,b'ey'+b'J'+b'b'*10,b'c'*20])}
  self.assertEqual(set(kinds),{code for code,_ in guard.SIGNATURES})
  with tempfile.TemporaryDirectory() as temp:
   for code,value in kinds.items():
    (Path(temp)/code).write_bytes(b'x = "'+value+b'"');self.assertEqual(guard.scan_paths(Path(temp),[code]),[{'path':code,'code':code}])
 def test_raw_and_large_inputs_rejected(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);(root/'.env').write_text('dummy=synthetic');(root/'large.dat').write_bytes(b'x'*10_000_001);(root/'fine.txt').write_text('ordinary source');self.assertEqual([r['code'] for r in guard.scan_paths(root,['.env','large.dat','fine.txt'])],['PRIVATE_OR_RAW_INPUT_CANDIDATE','LARGE_SOURCE_ARTIFACT'])
 def test_forced_small_raw_and_local_configuration_rejected(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp)
   paths=['.env.dev.local','data/derived/tiny.geojson','data/runtime/value.json','config/local/settings.json','tiny.pbf','tiny.pmtiles','private.key']
   for relative in paths:
    path=root/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('synthetic fixture')
   self.assertEqual(guard.scan_paths(root,paths),[{'path':path,'code':'PRIVATE_OR_RAW_INPUT_CANDIDATE'} for path in paths])
 def test_bounded_parallel_scan_preserves_complete_ordered_policy(self):
  with tempfile.TemporaryDirectory() as temp:
   root=Path(temp);paths=[];expected=[]
   for index in range(260):
    name=str(index)+'.txt';body=b'ordinary source'
    if index in [63,64,255,256]:
     body=b'gh'+b'p_'+b'a'*36;expected.append({'path':name,'code':'github_classic_token'})
    (root/name).write_bytes(body);paths.append(name)
   (root/'.env').write_text('synthetic');paths.append('.env');expected.append({'path':'.env','code':'PRIVATE_OR_RAW_INPUT_CANDIDATE'})
   (root/'large.dat').write_bytes(b'x'*10_000_001);paths.append('large.dat');expected.append({'path':'large.dat','code':'LARGE_SOURCE_ARTIFACT'})
   (root/'link.txt').symlink_to(root/'64.txt');paths.extend(['link.txt','missing.txt'])
   paths.append('64.txt');expected.append({'path':'64.txt','code':'github_classic_token'})
   self.assertEqual(guard.scan_candidates(root,paths),expected)
   self.assertEqual(guard.scan_candidates(root,paths),guard.scan_paths(root,paths))
if __name__=='__main__':unittest.main()

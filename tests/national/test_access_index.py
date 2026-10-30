"""Independent binary-format/source precedence oracles on tiny actual OSM XML."""
from pathlib import Path
import importlib.util,sys,tempfile,struct,hashlib,subprocess,json,unittest
ROOT=Path(__file__).resolve().parents[2]
class AccessIndexContract(unittest.TestCase):
 def test_actual_source_flags_order_and_mode_override(self):
  with tempfile.TemporaryDirectory(dir='/private/tmp') as folder:
   p=Path(folder);source=p/'source.osm';source.write_text('<osm version="0.6"><way id="41"><tag k="access" v="private"/><tag k="foot" v="yes"/></way><way id="50"><tag k="access" v="destination"/></way><way id="9007199254740993"><tag k="access:conditional" v="yes @ (Mo-Fr)"/></way></osm>');dest=p/'index.bin';h=hashlib.sha256(source.read_bytes()).hexdigest()
   r=subprocess.run([sys.executable,str(ROOT/'scripts/national/access_index.py'),'--source',str(source),'--source-sha256',h,'--output',str(dest)],capture_output=True,text=True,timeout=10);self.assertEqual(r.returncode,0,r.stdout+r.stderr)
   raw=dest.read_bytes();self.assertEqual(raw[:72],b'MAPSA001'+h.encode());self.assertEqual([struct.unpack('>QI',raw[i:i+12]) for i in range(72,len(raw),12)],[(41,21),(50,170),(9007199254740993,255)])
   original=dest.read_bytes();receipt=dest.with_suffix('.report.json').read_bytes();r=subprocess.run([sys.executable,str(ROOT/'scripts/national/access_index.py'),'--source',str(source),'--source-sha256',h,'--output',str(dest)],capture_output=True,text=True,timeout=10);self.assertNotEqual(r.returncode,0);self.assertEqual(dest.read_bytes(),original);self.assertEqual(dest.with_suffix('.report.json').read_bytes(),receipt)
 def test_conditionals_apply_only_to_the_affected_modes(self):
  import importlib.util
  spec=importlib.util.spec_from_file_location('refine_access_index',ROOT/'scripts/national/refine_access_index.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  for tags,want in [({'hgv:conditional':'no @ (Mo-Fr)'},12),({'access:conditional':'no @ (Mo-Fr)'},255),({'access':'private','foot':'yes'},21),({'oneway:conditional':'yes @ (Mo-Fr)'},63),({'maxheight:conditional':'3 @ (Mo-Fr)'},12),({'motorcycle:conditional':'no @ (22:00-05:00)'},0)]:self.assertEqual(module.mode_flags(tags),want)
 def test_wrong_source_hash_never_creates_index(self):
  with tempfile.TemporaryDirectory(dir='/private/tmp') as folder:
   p=Path(folder);source=p/'source.osm';source.write_text('<osm version="0.6"/>');dest=p/'index.bin';r=subprocess.run([sys.executable,str(ROOT/'scripts/national/access_index.py'),'--source',str(source),'--source-sha256','0'*64,'--output',str(dest)],capture_output=True,text=True,timeout=10);self.assertNotEqual(r.returncode,0);self.assertFalse(dest.exists())

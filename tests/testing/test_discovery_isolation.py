from pathlib import Path
import importlib.util
import json
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('discovery_frozen',ROOT/'scripts/discovery/frozen_regressions.py')
frozen=importlib.util.module_from_spec(spec)
spec.loader.exec_module(frozen)

class DiscoveryIsolationTests(unittest.TestCase):
    def test_real_npm_ci_cleans_only_the_private_dependency_copy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);shared=root/'shared';copy=root/'fixture';shared.mkdir();copy.mkdir()
            (shared/'node_modules').mkdir();(shared/'node_modules/sentinel').write_text('preserve shared dependency bytes')
            frozen.copy_dependencies(shared/'node_modules',copy/'node_modules')
            (copy/'package.json').write_text(json.dumps(dict(name='owned-dependency-isolation',version='1.0.0')))
            (copy/'package-lock.json').write_text(json.dumps(dict(name='owned-dependency-isolation',version='1.0.0',lockfileVersion=3,requires=True,packages={'':dict(name='owned-dependency-isolation',version='1.0.0')})))
            p=subprocess.run(['npm','ci','--ignore-scripts','--no-audit','--no-fund','--cache',str(root/'cache')],cwd=copy,capture_output=True,text=True,timeout=20)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertFalse((copy/'node_modules/sentinel').exists())
            self.assertEqual((shared/'node_modules/sentinel').read_text(),'preserve shared dependency bytes')

    def test_shared_root_dependency_symlinks_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'actual').mkdir();(root/'shared').symlink_to(root/'actual',target_is_directory=True)
            with self.assertRaises(ValueError):frozen.copy_dependencies(root/'shared',root/'copy')

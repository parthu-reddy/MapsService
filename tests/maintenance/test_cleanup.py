"""Independent cleanup refusal cases; no real workspace/Docker deletion."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import subprocess

spec=importlib.util.spec_from_file_location('cleanup',Path(__file__).resolve().parents[2]/'scripts/maintenance/cleanup.py')
cleanup=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cleanup)


class CleanupSafety(unittest.TestCase):
    def test_only_explicit_disposable_paths(self):
        with tempfile.TemporaryDirectory(dir='/private/tmp') as folder:
            root=Path(folder)
            for rel in ['.tools/go-cache','.tools/npm-cache','.tools/pip-cache','.tools/go','.tools/P09/graph','evidence','data/originals']:
                (root/rel).mkdir(parents=True)
                self.assertEqual(cleanup.allowed(root,rel,set()),rel in cleanup.CACHES)
            self.assertFalse(cleanup.allowed(root,'../go-cache',set()))
            self.assertFalse(cleanup.allowed(root,'.tools/../evidence',set()))

    def test_references_and_symlinks_refuse(self):
        with tempfile.TemporaryDirectory(dir='/private/tmp') as folder:
            root=Path(folder);(root/'.tools/go-cache').mkdir(parents=True)
            self.assertFalse(cleanup.allowed(root,'.tools/go-cache',{'.tools/go-cache/aa/proof'}))
            (root/'.tools/npm-cache').symlink_to(root/'.tools/go-cache',target_is_directory=True)
            self.assertFalse(cleanup.allowed(root,'.tools/npm-cache',set()))

    def test_schema_install_requires_both_retained_package_files(self):
        with tempfile.TemporaryDirectory(dir='/private/tmp') as folder:
            root=Path(folder);rel='.tools/P13/releases/20261022T133430.326609Z/schema/node_modules';p=root/rel;p.mkdir(parents=True)
            self.assertFalse(cleanup.allowed(root,rel,set()))
            (p.parent/'package.json').write_text('{}');(p.parent/'package-lock.json').write_text('{}')
            self.assertTrue(cleanup.allowed(root,rel,set()))
            self.assertFalse(cleanup.allowed(root,rel,{rel+'/ajv/proof.js'}))

    def test_docker_labels_and_protection_are_required(self):
        owned={'mapsservice.p03.hygiene':'retained-run'}
        self.assertTrue(cleanup.disposable(owned,'maps-hygiene-old',set()))
        self.assertFalse(cleanup.disposable(owned,'maps-hygiene-old',{'maps-hygiene-old'}))
        self.assertFalse(cleanup.disposable({},'maps-hygiene-old',set()))
        self.assertFalse(cleanup.disposable({'com.docker.compose.project':'deployment'},'deployment_shared_pgdata',set()))
        self.assertFalse(cleanup.disposable({'mapsservice.environment':'production'},'maps-production',set()))

    def test_relative_runner_is_detected_from_working_directory(self):
        root=Path('/owned/MapsService')
        listing='999999 /usr/bin/Python Python scripts/roadnative/probe.py\n'
        with patch.object(cleanup.subprocess,'check_output',return_value=listing), patch.object(cleanup.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'p999999\nn/owned/MapsService\n','')):
            self.assertEqual(cleanup.busy_processes(root),[999999])
        with patch.object(cleanup.subprocess,'check_output',return_value=listing), patch.object(cleanup.subprocess,'run',return_value=subprocess.CompletedProcess([],0,'p999999\nn/another/project\n','')):
            self.assertEqual(cleanup.busy_processes(root),[])

    def test_docker_inspection_does_not_capture_environment_or_driver_secrets(self):
        calls=[]
        def call(argv):
            calls.append(argv)
            return '"maps-fixture"\n"2026-10-20T00:00:00Z"\n{"mapsservice.fixture.run":"owned"}\n"exited"\n'
        d=cleanup.inspect_resource('container','id',call)
        self.assertEqual(d['State']['Status'],'exited')
        self.assertIn('--format',calls[0])
        self.assertNotIn('.Config.Env',' '.join(calls[0]))
        self.assertNotIn('.Options',' '.join(calls[0]))


if __name__=='__main__':unittest.main()

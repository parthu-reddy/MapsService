"""Adverse input checks for actual SDK verification and captured SQL framing."""
from pathlib import Path
import hashlib
import importlib.util
import io
import json
import tarfile
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    result=importlib.util.module_from_spec(spec); spec.loader.exec_module(result)
    return result


bootstrap=module('go_bootstrap','scripts/technology/bootstrap_go.py')
probe=module('postgis_probe','scripts/technology/run_postgis_probe.py')


class ArchiveChecks(unittest.TestCase):
    def archive(self,folder,member='go/bin/go',kind=tarfile.REGTYPE):
        path=Path(folder)/'sdk.tar.gz'
        with tarfile.open(path,'w:gz') as archive:
            item=tarfile.TarInfo(member);item.type=kind
            if kind==tarfile.REGTYPE:
                item.size=3;archive.addfile(item,io.BytesIO(b'go!'))
            else:
                item.linkname='/tmp/outside';archive.addfile(item)
        return path,{'size':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

    def test_valid_archive(self):
        with tempfile.TemporaryDirectory() as folder:
            path,spec=self.archive(folder);bootstrap.verify_archive(path,spec)

    def test_size_hash_and_tampering_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path,spec=self.archive(folder)
            for wrong in ({**spec,'size':spec['size']+1},{**spec,'sha256':'0'*64}):
                with self.subTest(wrong=wrong),self.assertRaises(ValueError):
                    bootstrap.verify_archive(path,wrong)
            path.write_bytes(path.read_bytes()+b'x')
            with self.assertRaises(ValueError):bootstrap.verify_archive(path,spec)

    def test_archive_paths_links_and_devices_rejected(self):
        for member,kind in [('/absolute',tarfile.REGTYPE),('go/../escape',tarfile.REGTYPE),
                            ('other/bin/go',tarfile.REGTYPE),('go/bin/go',tarfile.SYMTYPE),
                            ('go/bin/go',tarfile.LNKTYPE),('go/bin/go',tarfile.CHRTYPE)]:
            with self.subTest(member=member,kind=kind),tempfile.TemporaryDirectory() as folder:
                path,spec=self.archive(folder,member,kind)
                with self.assertRaises(ValueError):bootstrap.verify_archive(path,spec)


class SQLFramingChecks(unittest.TestCase):
    def test_result_survives_noise_and_embedded_newlines(self):
        expected={'feature_count':4,'postgres':'example\nversion','scope':'fixture'}
        value='CREATE VIEW\n'+json.dumps({'other':'diagnostic'})+'\nP02_RESULT:'+json.dumps(expected)+'\nNOTICE\n'
        self.assertEqual(probe.parse_probe_output(value),expected)

    def test_missing_duplicate_invalid_or_wrong_shape_rejected(self):
        for value in ('', '{}', 'P02_RESULT:{}\nP02_RESULT:{}', 'P02_RESULT:not-json',
                      'P02_RESULT:null','P02_RESULT:{"feature_count":3}'):
            with self.subTest(value=value),self.assertRaises(ValueError):
                probe.parse_probe_output(value)


if __name__=='__main__':unittest.main()

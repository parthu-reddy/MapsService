import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[2] / 'scripts/maintenance'
sys.path.insert(0, str(HERE))
SPEC = importlib.util.spec_from_file_location('offload_to_drive', HERE / 'offload_to_drive.py')
offload = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(offload)


class OffloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()
        self.root = self.base / 'drive'

    def tearDown(self):
        self.tmp.cleanup()

    def test_folder_moves_with_hashes_including_read_only_tree(self):
        src = self.base / 'home/cache'
        (src / 'mod').mkdir(parents=True)
        (src / 'a.bin').write_bytes(b'a')
        (src / 'mod/b.go').write_bytes(b'b')
        os.chmod(src / 'mod', 0o555)
        result = offload.offload(src, self.root)
        self.assertFalse(src.exists())
        dest = self.root / src.relative_to('/')
        self.assertEqual((dest / 'mod/b.go').read_bytes(), b'b')
        self.assertEqual(result['files'], 2)

    def test_links_inside_a_folder_are_kept_even_when_broken(self):
        src = self.base / 'home/tools'
        (src / 'real').mkdir(parents=True)
        (src / 'real/a').write_bytes(b'a')
        os.symlink('real', src / 'current')
        os.symlink('/nowhere/file', src / 'broken')
        result = offload.offload(src, self.root)
        dest = self.root / src.relative_to('/')
        self.assertEqual(os.readlink(dest / 'current'), 'real')
        self.assertEqual(os.readlink(dest / 'broken'), '/nowhere/file')
        self.assertEqual((result['files'], len(result['links'])), (1, 2))
        self.assertFalse(src.exists())

    def test_existing_destination_keeps_the_source(self):
        src = self.base / 'f.bin'
        src.write_bytes(b'x')
        (self.root / src.relative_to('/')).mkdir(parents=True)
        with self.assertRaises(SystemExit):
            offload.offload(src, self.root)
        self.assertTrue(src.exists())


if __name__ == '__main__':
    unittest.main()

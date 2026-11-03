import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location('evidence_archive', Path(__file__).resolve().parents[2] / 'scripts/maintenance/evidence_archive.py')
archive = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(archive)


class EvidenceArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()
        self.root = self.base / 'project'
        self.root.mkdir()
        self.external = self.base / 'external'
        self.store = archive.Catalogue(self.root, self.external, create=True)

    def tearDown(self):
        self.store.db.close()
        self.tmp.cleanup()

    def file(self, name='evidence/P13/old/trace.bin', body=b'original proof\x00' * 100):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        path.chmod(0o744)
        return path

    def test_verified_move_restore_preserves_bytes_mode_and_timestamp(self):
        p = self.file()
        before = p.stat()
        expected = archive.digest(p)
        self.store.archive(str(p.relative_to(self.root)), archive.fingerprint(p))
        self.assertFalse(p.exists())
        cold = self.store.resolve('evidence/P13/old/trace.bin')
        self.assertEqual(archive.digest(cold), expected)
        self.store.restore('evidence/P13/old/trace.bin')
        self.assertEqual(archive.digest(p), expected)
        self.assertEqual(p.stat().st_mode, before.st_mode)
        self.assertEqual(p.stat().st_mtime_ns, before.st_mtime_ns)

    def test_changed_source_is_never_removed(self):
        p = self.file()
        frozen = archive.fingerprint(p)
        p.write_bytes(b'new evidence')
        with self.assertRaisesRegex(ValueError, 'source_changed_since_plan'):
            self.store.archive(str(p.relative_to(self.root)), frozen)
        self.assertEqual(p.read_bytes(), b'new evidence')

    def test_corrupt_existing_object_preserves_local_evidence(self):
        p = self.file()
        h = archive.digest(p)
        target = self.external / 'objects' / h[:2] / h
        target.parent.mkdir(parents=True)
        target.write_bytes(b'corrupt')
        with self.assertRaisesRegex(ValueError, 'object_corrupt'):
            self.store.archive(str(p.relative_to(self.root)), archive.fingerprint(p))
        self.assertTrue(p.exists())

    def test_duplicate_bytes_have_one_verified_object_and_named_paths(self):
        a, b = self.file(), self.file('evidence/P09/prior/proof.bin')
        self.store.archive(str(a.relative_to(self.root)), archive.fingerprint(a))
        self.store.archive(str(b.relative_to(self.root)), archive.fingerprint(b))
        self.assertTrue(os.path.samefile(self.external / a.relative_to(self.root), self.external / b.relative_to(self.root)))
        self.assertEqual(len(list((self.external / 'objects').glob('*/*'))), 1)

    def test_different_local_restore_target_is_preserved(self):
        p = self.file()
        name = str(p.relative_to(self.root))
        self.store.archive(name, archive.fingerprint(p))
        p.write_bytes(b'new local result')
        with self.assertRaisesRegex(ValueError, 'different_local_evidence'):
            self.store.restore(name)
        self.assertEqual(p.read_bytes(), b'new local result')

    def test_wrong_external_identity_blocks_moves_and_reads(self):
        p = self.file()
        self.store.archive(str(p.relative_to(self.root)), archive.fingerprint(p))
        marker = self.external / 'ARCHIVE-IDENTITY.json'
        marker.write_text(json.dumps({'identity': 'another disk', 'project': str(self.root)}))
        with self.assertRaisesRegex(ValueError, 'identity_changed'):
            self.store.resolve('evidence/P13/old/trace.bin')
        q = self.file('evidence/P09/other.bin')
        with self.assertRaises(ValueError):
            self.store.archive(str(q.relative_to(self.root)), archive.fingerprint(q))
        self.assertTrue(q.exists())

    def test_path_traversal_and_source_symlinks_are_refused(self):
        p = self.file()
        for name in ['../secret', '/etc/passwd', 'config/source.json', 'evidence/../../secret',
                     '.tools/evidence-archive/index.sqlite', '.tools/go/bin/go',
                     '.tools/regional/live.db', 'data/originals/source.pbf']:
            with self.assertRaises(ValueError):
                self.store.resolve(name)
        link = p.parent / 'link.bin'
        link.symlink_to(p)
        with self.assertRaises(ValueError):
            self.store.archive(str(link.relative_to(self.root)), archive.fingerprint(link))
        self.assertTrue(p.exists())

    def test_cold_build_restore_keeps_executable_without_rebuilding(self):
        p = self.file('.tools/P13/old-run/maps-release', b'original compiled runtime')
        before = p.stat()
        name = str(p.relative_to(self.root))
        expected = archive.digest(p)
        self.store.archive(name, archive.fingerprint(p))
        self.assertFalse(p.exists())
        self.assertEqual(archive.digest(self.store.resolve(name)), expected)
        self.store.restore(name)
        self.assertEqual(archive.digest(p), expected)
        self.assertEqual(p.stat().st_mode, before.st_mode)
        self.assertEqual(p.stat().st_mtime_ns, before.st_mtime_ns)

    def test_external_mirror_symlink_is_not_followed(self):
        p = self.file()
        name = str(p.relative_to(self.root))
        self.store.archive(name, archive.fingerprint(p))
        mirror = self.external / name
        mirror.unlink()
        mirror.symlink_to(self.base / 'unrelated')
        with self.assertRaises(ValueError):
            self.store.resolve(name)

    def test_canonical_verifier_reads_registered_archive_and_rejects_corruption(self):
        spec = importlib.util.spec_from_file_location('archive_core_verifier', Path(__file__).resolve().parents[2] / 'scripts/implementation/review_maps_core.py')
        core = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(core)
        p = self.file()
        name, expected = str(p.relative_to(self.root)), archive.digest(p)
        self.store.archive(name, archive.fingerprint(p))
        self.assertEqual(core.Files(self.root).sha(name), expected)
        manifest = dict(schema_version=1, id='fixture', status='passed', scope='owned fixture', command=['fixture'], started_at_utc='2026-11-03T00:00:00Z', finished_at_utc='2026-11-03T00:00:01Z', inputs_sha256={name: expected}, artifacts=[dict(path=name, sha256=expected)], limitations=[])
        self.assertEqual(core.audit_manifest(core.Files(self.root), manifest), [])
        cold = self.store.resolve(name)
        cold.chmod(0o644)
        cold.write_bytes(b'x' * cold.stat().st_size)
        self.assertTrue(core.audit_manifest(core.Files(self.root), manifest))
        with self.assertRaises(ValueError):
            core.Files(self.root).sha('evidence/not-registered.bin')


if __name__ == '__main__':
    unittest.main()

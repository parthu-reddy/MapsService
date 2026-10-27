"""Destructive-operation admission tests on isolated temporary fixtures only."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts/maintenance'))
spec = importlib.util.spec_from_file_location('retire_builds', Path(sys.path[0])/'retire_builds.py')
retire = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retire)


class RetireBuildsSafety(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(dir='/private/tmp')
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        self.name = '.tools/mapexperience/20261020T010203.123456Z/maps-assets'
        self.path = self.root/self.name
        self.path.parent.mkdir(parents=True)
        self.path.write_bytes(b'disposable generated executable')
        self.path.chmod(0o755)
        os.utime(self.path, (time.time()-172800,)*2)
        self.digest = hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.receipt = self.root/'evidence/P06/map-runs/20261020T010203.123456Z/report.json'
        self.receipt.parent.mkdir(parents=True)
        self.report = dict(status='passed', errors=[], finished_at_utc='2026-10-20T02:00:00Z', build_sha256={self.name:self.digest})
        self.save_report()

    def save_report(self):
        self.receipt.write_text(json.dumps(self.report))

    def item(self):
        return dict(relative_path=self.name, sha256=self.digest,
                    fingerprint=retire.reclaim.fingerprint(self.path),
                    receipt=str(self.receipt.relative_to(self.root)),
                    receipt_sha256=retire.reclaim.sha(self.receipt))

    def test_real_unlink_only_successful_recorded_executable_preserves_receipt(self):
        original = self.receipt.read_bytes()
        retire.remove_one(self.root, self.item(), set())
        self.assertFalse(self.path.exists())
        self.assertEqual(self.receipt.read_bytes(), original)

    def test_canonical_file_and_active_parent_both_refuse(self):
        for refs in ({self.name}, {str(self.path.parent.relative_to(self.root))}):
            with self.assertRaisesRegex(ValueError, 'disposable'):
                retire.remove_one(self.root, self.item(), refs)
        self.assertTrue(self.path.exists())

    def test_failed_unfinished_and_missing_finish_refuse(self):
        for value in ({'status':'failed'}, {'errors':['retained first failure']}, {'finished_at_utc':None}):
            prior = self.report.copy()
            self.report.update(value)
            self.save_report()
            with self.assertRaisesRegex(ValueError, 'successful_receipt'):
                retire.remove_one(self.root, self.item(), set())
            self.report = prior
        self.assertTrue(self.path.exists())

    def test_changed_receipt_or_binary_refuses(self):
        item = self.item()
        self.receipt.write_text('{}')
        with self.assertRaisesRegex(ValueError, 'receipt_changed'):
            retire.remove_one(self.root, item, set())
        self.save_report()
        item = self.item()
        self.path.write_bytes(b'changed')
        os.utime(self.path, (time.time()-172800,)*2)
        with self.assertRaisesRegex(ValueError, 'binary_changed'):
            retire.remove_one(self.root, item, set())

    def test_recent_symlink_hardlink_and_nonexecutable_refuse(self):
        os.utime(self.path, None)
        self.assertFalse(retire.eligible(self.root, self.name))
        os.utime(self.path, (time.time()-172800,)*2)
        self.path.chmod(0o644)
        self.assertFalse(retire.eligible(self.root, self.name))
        self.path.chmod(0o755)
        other = self.path.with_name('other')
        os.link(self.path, other)
        self.assertFalse(retire.eligible(self.root, self.name))
        other.unlink()
        self.path.unlink()
        self.path.symlink_to(self.receipt)
        self.assertFalse(retire.eligible(self.root, self.name))

    def test_sources_evidence_toolchains_and_unknown_roots_never_eligible(self):
        for name in ('../outside/maps-assets', '.tools/go/maps-assets', '.tools/regional/maps-assets',
                     'evidence/P06/map-runs/20261020T010203.123456Z/maps-assets',
                     'data/originals/maps-assets', '.tools/dev/test-ab12345678/image/maps-edge',
                     self.name.replace('maps-assets','source.go')):
            self.assertFalse(retire.eligible(self.root, name), name)

    def test_candidate_selection_keeps_latest_failed_and_referenced(self):
        latest = self.root/self.name.replace('20261020T010203.123456Z','20261021T010203.123456Z')
        latest.parent.mkdir(parents=True)
        latest.write_bytes(b'new run')
        latest.chmod(0o755)
        os.utime(latest, (time.time()-172800,)*2)
        items, _ = retire.candidates(self.root, set())
        self.assertEqual([i['relative_path'] for i in items], [self.name])
        self.assertEqual(retire.candidates(self.root, {self.name})[0], [])
        self.report['status'] = 'failed'
        self.save_report()
        self.assertEqual(retire.candidates(self.root, set())[0], [])

    def test_hygiene_owner_group_is_shared_across_timestamps(self):
        a = '.tools/P03/repository-hygiene/20261020T010203.123456Z/native/image/maps-edge'
        b = a.replace('20261020T010203.123456Z','20261021T010203.123456Z')
        self.assertEqual(retire.run_key(a)[0], retire.run_key(b)[0])
        self.assertNotEqual(retire.run_key(a)[1], retire.run_key(b)[1])

    def test_nonmapping_historical_hash_fields_are_not_deletion_authority(self):
        for key in ('build_sha256', 'binary_sha256', 'actual_build_context'):
            self.assertIsNone(retire.recorded_hash({key:'historical scalar digest'}, self.name))
            self.assertIsNone(retire.recorded_hash({key:[]}, self.name))
        self.assertFalse(retire.success([]))


if __name__ == '__main__':
    unittest.main()

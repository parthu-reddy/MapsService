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
from unittest.mock import patch

# Resolved, so paths have no symlinked prefix (macOS /var -> /private/var) on any platform.
REAL_TMP = os.path.realpath(tempfile.gettempdir())
# reclaim_builds checks BSD file flags (st_flags), which exist only on macOS.
BSD_FLAGS = unittest.skipUnless(sys.platform == 'darwin', 'reclaim_builds BSD st_flags contract')

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'scripts/maintenance'))
spec = importlib.util.spec_from_file_location('retire_builds', Path(sys.path[0])/'retire_builds.py')
retire = importlib.util.module_from_spec(spec)
spec.loader.exec_module(retire)


class RetireBuildsSafety(unittest.TestCase):
    def test_rolling_source_trees_prevalidate_every_tree_before_removal(self):
        module_spec=importlib.util.spec_from_file_location('rolling_upgrade_retire',Path(__file__).resolve().parents[2]/'scripts/dbupgrade/retire.py')
        upgrade=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(upgrade)
        runtime=self.root/'.tools/P13/upgrade/20261030T010204.123456Z';runtime.mkdir(parents=True)
        binary=runtime/'rolling.test';binary.write_bytes(b'owned compiled rolling fixture')
        trees={}
        for phase in ['baseline','candidate','contract']:
            folder=runtime/(phase+'-source');folder.mkdir();source=folder/'go.mod';source.write_text('module '+phase+'\n')
            trees[phase]=dict(directory=folder.name,source_sha256={'go.mod':hashlib.sha256(source.read_bytes()).hexdigest()})
        report=dict(run_id=runtime.name,runtime_directory=str(runtime.relative_to(self.root)),outcome='passed_database_upgrade_rehearsal',errors=[],binary_sha256={},rolling_binaries_sha256={'rolling.test':hashlib.sha256(binary.read_bytes()).hexdigest()},rolling_recipe={'trees':trees})
        changed=runtime/'contract-source/go.mod';changed.write_text('changed')
        with patch.object(upgrade.subprocess,'check_output',return_value=''):
            with self.assertRaisesRegex(ValueError,'upgrade_output_identity_changed'):
                upgrade.retire(self.root,report)
        self.assertTrue(binary.exists());self.assertTrue((runtime/'baseline-source/go.mod').exists())
        changed.write_text('module contract\n')
        with patch.object(upgrade.subprocess,'check_output',return_value=''):
            result=upgrade.retire(self.root,report)
        self.assertEqual(len(result['removed']),4);self.assertFalse(binary.exists())
        self.assertTrue(self.path.exists());self.assertTrue(self.receipt.exists())

    def test_upgrade_candidate_source_inventory_and_retained_next_fixture(self):
        # Distinct boundary: unlike old-build retirement, the current owned
        # upgrade fixture also disposes exact copied source, retaining only two
        # application executables when a subsequent native fixture needs them.
        module_spec=importlib.util.spec_from_file_location('owned_upgrade_retire',Path(__file__).resolve().parents[2]/'scripts/dbupgrade/retire.py')
        upgrade=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(upgrade)
        runtime=self.root/'.tools/P13/upgrade/20261030T010203.123456Z';runtime.mkdir(parents=True)
        binaries={}
        for name in ['maps-db','baseline-maps-db','candidate-maps-db','candidate-maps-release']:
            p=runtime/name;p.write_bytes(name.encode());binaries[name]=hashlib.sha256(p.read_bytes()).hexdigest()
        source=runtime/'candidate-source';source.mkdir();(source/'go.mod').write_text('module owned\n')
        source_sha=hashlib.sha256((source/'go.mod').read_bytes()).hexdigest()
        report=dict(run_id=runtime.name,runtime_directory=str(runtime.relative_to(self.root)),outcome='passed_database_upgrade_rehearsal',errors=[],binary_sha256={'maps-db':binaries['maps-db']},candidate_binaries_sha256={n:binaries[n] for n in ['candidate-maps-db','candidate-maps-release']},candidate_recipe={'source_sha256':{'go.mod':source_sha}})
        # An unexpected source file refuses before any executable is removed.
        (source/'unrecorded').write_text('preserve')
        with patch.object(upgrade.subprocess,'check_output',return_value=''):
            with self.assertRaisesRegex(ValueError,'unexpected_candidate_source_files'):
                upgrade.retire(self.root,report,True)
        self.assertTrue((runtime/'maps-db').exists());(source/'unrecorded').unlink()
        # Candidate alias must be an exact copy of the recorded baseline CLI.
        (runtime/'baseline-maps-db').write_bytes((runtime/'maps-db').read_bytes())
        with patch.object(upgrade.subprocess,'check_output',return_value=''):
            result=upgrade.retire(self.root,report,True)
        self.assertEqual(result['retained_candidate'],['candidate-maps-db','candidate-maps-release'])
        self.assertEqual(len(result['removed']),3)
        self.assertFalse(source.exists());self.assertFalse((runtime/'maps-db').exists())
        self.assertTrue((runtime/'candidate-maps-db').exists());self.assertTrue(self.path.exists());self.assertTrue(self.receipt.exists())
        report['successful_scratch_cleanup']=result
        with patch.object(upgrade.subprocess,'check_output',return_value=''):
            final=upgrade.retire(self.root,report,False)
        self.assertEqual(len(final['removed']),2)
        self.assertFalse((runtime/'candidate-maps-release').exists());self.assertTrue(self.path.exists())

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(dir=REAL_TMP)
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

    @BSD_FLAGS
    def test_real_unlink_only_successful_recorded_executable_preserves_receipt(self):
        original = self.receipt.read_bytes()
        retire.remove_one(self.root, self.item(), set())
        self.assertFalse(self.path.exists())
        self.assertEqual(self.receipt.read_bytes(), original)

    @BSD_FLAGS
    def test_canonical_file_and_active_parent_both_refuse(self):
        for refs in ({self.name}, {str(self.path.parent.relative_to(self.root))}):
            with self.assertRaisesRegex(ValueError, 'disposable'):
                retire.remove_one(self.root, self.item(), refs)
        self.assertTrue(self.path.exists())

    @BSD_FLAGS
    def test_failed_unfinished_and_missing_finish_refuse(self):
        for value in ({'status':'failed'}, {'errors':['retained first failure']}, {'finished_at_utc':None}):
            prior = self.report.copy()
            self.report.update(value)
            self.save_report()
            with self.assertRaisesRegex(ValueError, 'successful_receipt'):
                retire.remove_one(self.root, self.item(), set())
            self.report = prior
        self.assertTrue(self.path.exists())

    @BSD_FLAGS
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

    @BSD_FLAGS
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

    def replacement(self, status='passed'):
        name = self.name.replace('20261020T010203.123456Z','20261021T010203.123456Z')
        path = self.root/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b'new verified executable')
        path.chmod(0o755)
        receipt = self.root/'evidence/P06/map-runs/20261021T010203.123456Z/report.json'
        receipt.parent.mkdir(parents=True, exist_ok=True)
        receipt.write_text(json.dumps(dict(status=status, finished_at_utc='2026-10-21T02:00:00Z', errors=[], build_sha256={name:retire.reclaim.sha(path)})))
        return path, receipt

    @BSD_FLAGS
    def test_completion_mode_retires_recent_verified_superseded_binary_and_keeps_replacement(self):
        os.utime(self.path, None)
        newer, receipt = self.replacement()
        original = self.receipt.read_bytes()
        self.assertEqual(retire.candidates(self.root, set())[0], [])
        items, _ = retire.candidates(self.root, set(), after_build=True)
        self.assertEqual([x['relative_path'] for x in items], [self.name])
        retire.remove_one(self.root, items[0], set(), after_build=True)
        self.assertFalse(self.path.exists())
        self.assertTrue(newer.is_file())
        self.assertTrue(receipt.is_file())
        self.assertEqual(self.receipt.read_bytes(), original)

    @BSD_FLAGS
    def test_completion_mode_failed_or_changed_successor_cannot_retire_last_success(self):
        newer, receipt = self.replacement(status='failed')
        self.assertEqual(retire.candidates(self.root, set(), after_build=True)[0], [])
        newer, receipt = self.replacement()
        item = retire.candidates(self.root, set(), after_build=True)[0][0]
        newer.write_bytes(b'changed after audit')
        with self.assertRaisesRegex(ValueError, 'verified_successor'):
            retire.remove_one(self.root, item, set(), after_build=True)
        self.assertTrue(self.path.exists())

    def test_completion_mode_preserves_protected_binary_and_requires_same_executable_name(self):
        newer, receipt = self.replacement()
        self.assertEqual(retire.candidates(self.root, {self.name}, after_build=True)[0], [])
        renamed = newer.with_name('maps-public')
        newer.rename(renamed)
        data = json.loads(receipt.read_text())
        data['build_sha256'] = {str(renamed.relative_to(self.root)):retire.reclaim.sha(renamed)}
        receipt.write_text(json.dumps(data))
        self.assertIsNone(retire.successful_successor(self.root, self.name))
        self.assertTrue(self.path.exists())


if __name__ == '__main__':
    unittest.main()

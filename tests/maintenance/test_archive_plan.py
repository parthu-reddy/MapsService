import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

HERE = Path(__file__).resolve().parents[2] / 'scripts/maintenance'


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / (name + '.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


planner = load('archive_plan')
spec = importlib.util.spec_from_file_location('review_maps_core', HERE.parent / 'implementation/review_maps_core.py')
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)
archive = planner.evidence_archive

OLD = time.time() - 30 * 86400
BIG = b'\x01' * (300 * 1024)
HUGE = b'\x02' * (1024 * 1024 + 1)


class ArchivePlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()
        self.root = self.base / 'project'
        self.root.mkdir()
        subprocess.run(['git', 'init', '-q'], cwd=self.root, check=True)
        bin_dir = self.base / 'bin'
        bin_dir.mkdir()
        self.inspect = self.base / 'inspect.json'
        self.inspect.write_text('[]')
        self.held = self.base / 'held.txt'
        self.held.write_text('')
        self.docker = self.script(bin_dir / 'docker', f'''
if [ "$1" = ps ]; then echo abc; exit 0; fi
cat {self.inspect}''')
        self.lsof = self.script(bin_dir / 'lsof', f'echo p1; sed "s/^/n/" {self.held}; exit 1')
        self.state({})

    def tearDown(self):
        self.tmp.cleanup()

    def script(self, path, body):
        path.write_text('#!/bin/sh\n' + body + '\n')
        path.chmod(0o755)
        return str(path)

    def state(self, scenarios):
        path = self.root / 'execution/STATE.json'
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({'work_packages': {}, 'scenarios': scenarios}))

    def file(self, rel, body=BIG, age=OLD):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
        os.utime(path, (age, age))
        return rel

    def newest(self, family):
        """Create a newer sibling run so the run under test is not the newest generation."""
        return self.file(f'{family}/20261124T000000Z/report.json', b'{}', time.time())

    def plan(self, consumers=()):
        plan, summary, _ = planner.build(self.root, time.time(), 48, consumers, docker=self.docker, lsof=self.lsof,
                                         volume_uuid='test')
        return {f['path'] for f in plan['files']}, summary, plan

    def test_only_cold_unprotected_files_are_planned(self):
        family = 'evidence/P13/runs'
        self.newest(family)
        cold = self.file(f'{family}/20261001T000000Z/trace.bin')
        tool = self.file('.tools/P10/build/20261001T000000Z/binary', HUGE)
        self.newest('.tools/P10/build')
        small = self.file(f'{family}/20261001T000000Z/small.json', b'{}')
        recent = self.file(f'{family}/20261001T000000Z/recent.bin', age=time.time())
        secret = self.file(f'{family}/20261001T000000Z/api-token.bin')
        projection = self.file('evidence/P12/private-projections/20261001T000000Z/rows.bin')
        self.newest('evidence/P12/private-projections')
        toolchain = self.file('.tools/go/old/20261001T000000Z/go', HUGE)
        planned, summary, _ = self.plan()
        self.assertEqual(planned, {cold, tool})
        for rel in (small, recent, secret, projection, toolchain):
            self.assertNotIn(rel, planned)
        self.assertEqual(summary['kept_on_ssd']['recent']['files'], 1)
        self.assertEqual(summary['kept_on_ssd']['sensitive_name']['files'], 2)

    def test_every_in_use_source_is_kept(self):
        family = 'evidence/P13/runs'
        self.newest(family)
        run = f'{family}/20261001T000000Z'
        tracked = self.file(run + '/tracked.bin')
        subprocess.run(['git', 'add', '-f', tracked], cwd=self.root, check=True)
        manifest = self.file(run + '/manifest.json', json.dumps({'inputs_sha256': {'.tools/P10/build/20261001T000000Z/input.bin': 'x'}}).encode() + b' ' * BIG.__len__())
        tool_input = self.file('.tools/P10/build/20261001T000000Z/input.bin', HUGE)
        self.newest('.tools/P10/build')
        self.state({'S-1': {'status': 'passed', 'evidence_path': manifest}})
        mounted = self.file(run + '/mounted.bin')
        self.inspect.write_text(json.dumps([{'Name': '/db', 'Mounts': [{'Source': str(self.root / mounted)}]}]))
        held = self.file(run + '/held.bin')
        self.held.write_text(str(self.root / held) + '\n')
        linked = self.file(run + '/linked.bin')
        consumer = self.base / 'clone'
        consumer.mkdir()
        (consumer / 'link').symlink_to(self.root / linked)
        pointed = self.file(run + '/pointed.bin')
        (self.root / '.tools').mkdir(exist_ok=True)
        (self.root / '.tools/current.txt').write_text(str(self.root / pointed) + '\n')
        newest = self.file(f'{family}/20261124T000000Z/trace.bin')
        os.utime(self.root / family / '20261124T000000Z', None)
        planned, summary, _ = self.plan([consumer])
        self.assertEqual(planned, set())
        for reason in ('git_tracked', 'canonical', 'docker_mount', 'open_by_process', 'consumer_link',
                       'newest_run_generation', 'pointer'):
            self.assertIn(reason, summary['kept_on_ssd'], reason)
        self.assertNotIn(newest, planned)

    def test_receipt_inputs_move_and_still_audit(self):
        family = 'evidence/P12/runs'
        self.newest(family)
        run = f'{family}/20261001T000000Z'
        data = self.file(run + '/input.bin')
        expected = archive.digest(self.root / data)
        manifest = self.file(run + '/manifest.json', json.dumps({'inputs_sha256': {data: expected}}).encode() + b' ' * len(BIG))
        self.state({'S-1': {'status': 'passed', 'evidence_path': manifest}})
        planned, _, plan = self.plan()
        self.assertEqual(planned, {data})
        store = archive.Catalogue(self.root, self.base / 'external', create=True)
        try:
            for item in plan['files']:
                store.archive(item['path'], item['fingerprint'])
        finally:
            store.db.close()
        self.assertFalse((self.root / data).exists())
        self.assertEqual(review.Files(self.root).sha(data), expected)

    def test_failed_probe_produces_no_plan(self):
        self.docker = self.script(self.base / 'bin/docker', 'exit 1')
        with self.assertRaisesRegex(planner.PlanError, 'probe_failed:.*docker'):
            self.plan()
        self.docker = self.script(self.base / 'bin/docker', 'exit 0')
        self.lsof = self.script(self.base / 'bin/lsof', 'exit 2')
        with self.assertRaisesRegex(planner.PlanError, 'probe_failed:lsof'):
            self.plan()

    def test_plan_is_accepted_by_the_verified_mover(self):
        family = 'evidence/P04/runs'
        self.newest(family)
        cold = self.file(f'{family}/20261001T000000Z/trace.bin')
        expected = archive.digest(self.root / cold)
        _, _, plan = self.plan()
        store = archive.Catalogue(self.root, self.base / 'external', create=True)
        try:
            for item in plan['files']:
                store.archive(item['path'], item['fingerprint'])
            self.assertFalse((self.root / cold).exists())
            self.assertEqual(archive.digest(store.resolve(cold)), expected)
        finally:
            store.db.close()


if __name__ == '__main__':
    unittest.main()

"""bind_receipt_inputs keeps receipts auditable after pinned inputs change, finding each input's recorded bytes in
git history, and refuses bytes that were never committed."""
import contextlib
import hashlib
import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('bind_receipt_inputs', ROOT / 'scripts/testing/bind_receipt_inputs.py')
bind = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bind)


def sha(data):
    return hashlib.sha256(data).hexdigest()


class BindReceiptInputs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'src').mkdir()
        self.git('init', '-q')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.git('config', 'user.name', 'fixture')
        # a.go is pinned at its first version, b.go at its second: no single revision holds both.
        self.a1, self.b1, self.b2 = b'package src // a recorded\n', b'package src // b first\n', b'package src // b recorded\n'
        self.commit({'src/a.go': self.a1, 'src/b.go': self.b1, 'src/c.go': b'unchanged\n'})
        self.first = self.head()
        self.commit({'src/a.go': b'package src // a later\n', 'src/b.go': self.b2})
        self.second = self.head()
        self.commit({'src/a.go': b'package src // a now\n', 'src/b.go': b'package src // b now\n'})
        self.manifest = self.receipt('X', {'src/a.go': sha(self.a1), 'src/b.go': sha(self.b2), 'src/c.go': sha(b'unchanged\n')})
        self.plan = self.root / 'plan.json'
        self.plan.write_text(json.dumps({'targets': [{'supporting_reports': [{'path': 'evidence/X/manifest.json', 'sha256': sha((self.root / 'evidence/X/manifest.json').read_bytes())}]}]}))

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args, check=True):
        return subprocess.run(['git', *args], cwd=self.root, check=check, capture_output=True, text=True).stdout

    def head(self):
        return self.git('rev-parse', 'HEAD').strip()

    def commit(self, files):
        for name, data in files.items():
            (self.root / name).parent.mkdir(parents=True, exist_ok=True)
            (self.root / name).write_bytes(data)
        self.git('add', '-A')
        self.git('commit', '-q', '-m', 'change')

    def receipt(self, name, inputs):
        receipt = self.root / f'evidence/{name}/manifest.json'
        receipt.parent.mkdir(parents=True)
        (receipt.parent / 'obs.json').write_text('{}\n')
        manifest = {
            'schema_version': 1, 'id': name + '-T001', 'status': 'passed', 'scope': 'fixture', 'command': ['run'],
            'started_at_utc': '2026-11-25T00:00:00+00:00', 'finished_at_utc': '2026-11-25T00:01:00+00:00',
            'inputs_sha256': inputs, 'artifacts': [{'path': f'evidence/{name}/obs.json', 'sha256': sha(b'{}\n')}], 'limitations': ['fixture'],
        }
        receipt.write_text(json.dumps(manifest, indent=2) + '\n')
        return manifest

    def run_tool(self, *receipts, paths=()):
        argv = [x for r in receipts for x in ('--receipt', f'evidence/{r}/manifest.json')] + [x for p in paths for x in ('--path', p)]
        return bind.main(argv + ['--reason', 'fixture change', '--plan', 'plan.json'], root=self.root)

    def test_rebinds_each_changed_input_from_its_own_revision_and_passes_audit(self):
        self.assertTrue(bind.audit_manifest(bind.Files(self.root), self.manifest))
        self.assertEqual(self.run_tool('X'), 0)
        rebound = json.loads((self.root / 'evidence/X/manifest.json').read_text())
        self.assertEqual(bind.audit_manifest(bind.Files(self.root), rebound), [])
        self.assertEqual(list(rebound['inputs_sha256']), ['evidence/X/inputs/src/a.go.snapshot', 'evidence/X/inputs/src/b.go.snapshot', 'src/c.go'])
        self.assertEqual((self.root / 'evidence/X/inputs/src/a.go.snapshot').read_bytes(), self.a1)
        self.assertEqual((self.root / 'evidence/X/inputs/src/b.go.snapshot').read_bytes(), self.b2)
        self.assertEqual({k: v for k, v in rebound.items() if k not in ('inputs_sha256', 'limitations')},
                         {k: v for k, v in self.manifest.items() if k not in ('inputs_sha256', 'limitations')})
        added = rebound['limitations'][1:]
        self.assertEqual(len(added), 2)
        self.assertIn(f'src/a.go changed after this run (fixture change)', added[0])
        self.assertIn(self.first, added[0])
        self.assertIn(self.second, added[1])
        previous = list((self.root / 'evidence/X').glob('manifest.*.previous.json'))
        self.assertEqual(len(previous), 1)
        self.assertEqual(json.loads(previous[0].read_text()), self.manifest)
        plan = json.loads(self.plan.read_text())
        self.assertEqual(plan['targets'][0]['supporting_reports'][0]['sha256'], sha((self.root / 'evidence/X/manifest.json').read_bytes()))
        # Running again finds nothing to change.
        before = (self.root / 'evidence/X/manifest.json').read_bytes()
        self.assertEqual(self.run_tool('X'), 0)
        self.assertEqual((self.root / 'evidence/X/manifest.json').read_bytes(), before)

    def test_refuses_bytes_never_committed_and_writes_nothing(self):
        self.receipt('Y', {'src/a.go': sha(b'uncommitted at run time\n'), 'src/b.go': sha(self.b2)})
        self.assertEqual(self.run_tool('Y'), 1)
        self.assertEqual(json.loads((self.root / 'evidence/Y/manifest.json').read_text())['inputs_sha256']['src/a.go'], sha(b'uncommitted at run time\n'))
        self.assertFalse((self.root / 'evidence/Y/inputs').exists())
        self.assertFalse(list((self.root / 'evidence/Y').glob('manifest.*.previous.json')))

    def test_each_receipt_is_decided_on_its_own(self):
        self.receipt('Y', {'src/a.go': sha(b'uncommitted at run time\n')})
        self.assertEqual(self.run_tool('Y', 'X'), 1)
        self.assertFalse((self.root / 'evidence/Y/inputs').exists())
        self.assertEqual(bind.audit_manifest(bind.Files(self.root), json.loads((self.root / 'evidence/X/manifest.json').read_text())), [])

    def test_a_failed_audit_removes_the_snapshots_it_created(self):
        (self.root / 'evidence/X/obs.json').write_text('changed\n')  # an artifact cannot be rebound
        self.assertEqual(self.run_tool('X'), 1)
        self.assertFalse((self.root / 'evidence/X/inputs/src/a.go.snapshot').exists())
        self.assertEqual(json.loads((self.root / 'evidence/X/manifest.json').read_text()), self.manifest)

    def test_path_limits_the_rebinding_and_a_partial_rebind_is_refused(self):
        # Rebinding only b.go leaves a.go mismatched: the receipt still fails audit and is left as it was.
        self.assertEqual(self.run_tool('X', paths=['src/b.go']), 1)
        self.assertEqual(json.loads((self.root / 'evidence/X/manifest.json').read_text()), self.manifest)
        self.assertFalse((self.root / 'evidence/X/inputs').exists())
        self.assertEqual(self.run_tool('X', paths=['src/a.go', 'src/b.go']), 0)
        rebound = json.loads((self.root / 'evidence/X/manifest.json').read_text())
        self.assertEqual(list(rebound['inputs_sha256']), ['evidence/X/inputs/src/a.go.snapshot', 'evidence/X/inputs/src/b.go.snapshot', 'src/c.go'])

    def test_finds_a_version_first_written_by_a_merge(self):
        # A conflict resolution writes bytes no parent has; git log hides merge diffs by default.
        base = self.head()
        self.git('checkout', '-q', '-b', 'side')
        self.commit({'src/c.go': b'side\n'})
        self.git('checkout', '-q', '-')
        self.commit({'src/c.go': b'main\n'})
        self.git('merge', '-q', '--no-commit', 'side', check=False)
        resolved = b'resolved by the merge\n'
        (self.root / 'src/c.go').write_bytes(resolved)
        self.git('add', 'src/c.go')
        self.git('commit', '-q', '-m', 'merge')
        merge = self.head()
        self.commit({'src/c.go': b'later\n'})
        self.receipt('M', {'src/c.go': sha(resolved)})
        self.assertNotEqual(base, merge)
        self.assertEqual(self.run_tool('M'), 0)
        rebound = json.loads((self.root / 'evidence/M/manifest.json').read_text())
        self.assertEqual((self.root / 'evidence/M/inputs/src/c.go.snapshot').read_bytes(), resolved)
        self.assertIn(merge, rebound['limitations'][-1])
        self.assertEqual(bind.audit_manifest(bind.Files(self.root), rebound), [])

    def test_receipts_sharing_a_folder_keep_their_own_snapshots_and_previous_bytes(self):
        shared = self.root / 'evidence/S'
        shared.mkdir(parents=True)
        (shared / 'obs.json').write_text('{}\n')
        made = {}
        for name, digest in (('A', sha(self.a1)), ('B', sha(b'package src // a later\n'))):
            manifest = dict(self.manifest, id=name + '-T001', inputs_sha256={'src/a.go': digest},
                            artifacts=[{'path': 'evidence/S/obs.json', 'sha256': sha(b'{}\n')}])
            (shared / f'{name}.json').write_text(json.dumps(manifest, indent=2) + '\n')
            made[name] = manifest
        argv = ['--receipt', 'evidence/S/A.json', '--receipt', 'evidence/S/B.json', '--reason', 'fixture change']
        self.assertEqual(bind.main(argv, root=self.root), 0)
        self.assertEqual((shared / 'A.inputs/src/a.go.snapshot').read_bytes(), self.a1)
        self.assertEqual((shared / 'B.inputs/src/a.go.snapshot').read_bytes(), b'package src // a later\n')
        for name in ('A', 'B'):
            previous = list(shared.glob(f'{name}.*.previous.json'))
            self.assertEqual(len(previous), 1)
            self.assertEqual(json.loads(previous[0].read_text()), made[name])
            self.assertEqual(bind.audit_manifest(bind.Files(self.root), json.loads((shared / f'{name}.json').read_text())), [])

    def test_an_uncommitted_input_is_bound_from_the_receipts_own_kept_snapshot(self):
        # A build-cache file is never committed; the run kept a copy as an artifact with the same digest.
        cache = b'compiled output\n'
        (self.root / '.tools/cache').mkdir(parents=True)
        (self.root / 'evidence/K/sources').mkdir(parents=True)
        (self.root / 'evidence/K/sources/out-d.snapshot').write_bytes(cache)
        manifest = dict(self.manifest, id='K-T001', inputs_sha256={'.tools/cache/out-d': sha(cache)},
                        artifacts=[{'path': 'evidence/K/sources/out-d.snapshot', 'sha256': sha(cache)}])
        (self.root / 'evidence/K/manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        self.assertEqual(self.run_tool('K'), 0)  # the cache file itself is gone
        rebound = json.loads((self.root / 'evidence/K/manifest.json').read_text())
        self.assertEqual(list(rebound['inputs_sha256']), ['evidence/K/inputs/.tools/cache/out-d.snapshot'])
        self.assertEqual((self.root / 'evidence/K/inputs/.tools/cache/out-d.snapshot').read_bytes(), cache)
        self.assertIn("this receipt's own artifact evidence/K/sources/out-d.snapshot", rebound['limitations'][-1])
        self.assertEqual(bind.audit_manifest(bind.Files(self.root), rebound), [])
        # A kept copy whose bytes changed is not used.
        (self.root / 'evidence/L/sources').mkdir(parents=True)
        (self.root / 'evidence/L/sources/out-d.snapshot').write_bytes(b'tampered\n')
        manifest = dict(manifest, id='L-T001', artifacts=[{'path': 'evidence/L/sources/out-d.snapshot', 'sha256': sha(cache)}])
        (self.root / 'evidence/L/manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(self.run_tool('L'), 1)
        # Refused because no source holds the bytes, not only by the final audit.
        self.assertEqual([r['error'] for r in json.loads(out.getvalue())['refused']],
                         ['no commit on HEAD holds .tools/cache/out-d with the recorded digest'])
        self.assertFalse((self.root / 'evidence/L/inputs').exists())

    def test_a_source_artifact_is_rebound_and_a_run_output_never_is(self):
        manifest = dict(self.manifest, id='D-T001', inputs_sha256={'src/c.go': sha(b'unchanged\n')},
                        artifacts=[{'path': 'src/a.go', 'sha256': sha(self.a1)}])
        (self.root / 'evidence/D').mkdir(parents=True)
        (self.root / 'evidence/D/manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        self.assertEqual(self.run_tool('D'), 0)
        rebound = json.loads((self.root / 'evidence/D/manifest.json').read_text())
        self.assertEqual(rebound['artifacts'], [{'path': 'evidence/D/inputs/src/a.go.snapshot', 'sha256': sha(self.a1)}])
        self.assertIn('Artifact src/a.go changed after this run', rebound['limitations'][-1])
        self.assertIn(self.first, rebound['limitations'][-1])
        self.assertEqual(bind.audit_manifest(bind.Files(self.root), rebound), [])
        # A changed run output under evidence/ stays refused even when git holds the recorded bytes.
        (self.root / 'evidence/R').mkdir(parents=True)
        self.commit({'evidence/R/out.json': b'recorded\n'})
        self.commit({'evidence/R/out.json': b'rewritten\n'})
        manifest = dict(manifest, id='R-T001', artifacts=[{'path': 'evidence/R/out.json', 'sha256': sha(b'recorded\n')}])
        (self.root / 'evidence/R/manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        self.assertEqual(self.run_tool('R'), 1)
        self.assertEqual(json.loads((self.root / 'evidence/R/manifest.json').read_text()), manifest)

    def test_another_receipts_manifest_is_rebound_but_not_one_this_run_wrote(self):
        cases = {'evidence/T/manifest.json': 0, 'evidence/T/out.json': 1, 'evidence/U/run/manifest.json': 1, 'execution/T/manifest.json': 1}
        for read, status in cases.items():
            with self.subTest(read):
                self.commit({read: b'read\n'})
                self.commit({read: b'rebound later\n'})
                before = dict(self.manifest, id='U-T001', inputs_sha256={'src/c.go': sha(b'unchanged\n')},
                              artifacts=[{'path': read, 'sha256': sha(b'read\n')}])
                active = self.root / 'evidence/U/manifest.json'
                active.parent.mkdir(parents=True, exist_ok=True)
                active.write_text(json.dumps(before, indent=2) + '\n')
                self.assertEqual(self.run_tool('U'), status)
                after = json.loads(active.read_text())
                if status:
                    self.assertEqual(after, before)
                else:
                    self.assertEqual(after['artifacts'], [{'path': f'evidence/U/inputs/{read}.snapshot', 'sha256': sha(b'read\n')}])
                    self.assertEqual(bind.audit_manifest(bind.Files(self.root), after), [])


if __name__ == '__main__':
    unittest.main()

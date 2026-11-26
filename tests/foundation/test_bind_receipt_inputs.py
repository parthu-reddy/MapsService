"""bind_receipt_inputs keeps receipts auditable after pinned inputs change, finding each input's recorded bytes in
git history, and refuses bytes that were never committed."""
import hashlib
import importlib.util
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

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.root, check=True, capture_output=True, text=True).stdout

    def head(self):
        return self.git('rev-parse', 'HEAD').strip()

    def commit(self, files):
        for name, data in files.items():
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


if __name__ == '__main__':
    unittest.main()

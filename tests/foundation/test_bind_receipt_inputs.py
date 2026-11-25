"""bind_receipt_inputs keeps a receipt auditable after a pinned input changes, and refuses wrong bytes."""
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
        git = lambda *a: subprocess.run(['git', *a], cwd=self.root, check=True, capture_output=True)
        git('init', '-q')
        git('config', 'user.email', 'fixture@example.invalid')
        git('config', 'user.name', 'fixture')
        (self.root / 'src').mkdir()
        self.old = b'package src // recorded\n'
        (self.root / 'src/a.go').write_bytes(self.old)
        (self.root / 'src/b.go').write_bytes(b'unchanged\n')
        git('add', '-A')
        git('commit', '-q', '-m', 'recorded')
        self.rev = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=self.root, check=True, capture_output=True, text=True).stdout.strip()
        receipt = self.root / 'evidence/X/manifest.json'
        receipt.parent.mkdir(parents=True)
        (receipt.parent / 'obs.json').write_text('{}\n')
        self.manifest = {
            'schema_version': 1, 'id': 'X-T001', 'status': 'passed', 'scope': 'fixture', 'command': ['run'],
            'started_at_utc': '2026-11-25T00:00:00+00:00', 'finished_at_utc': '2026-11-25T00:01:00+00:00',
            'inputs_sha256': {'src/a.go': sha(self.old), 'src/b.go': sha(b'unchanged\n')},
            'artifacts': [{'path': 'evidence/X/obs.json', 'sha256': sha(b'{}\n')}], 'limitations': ['fixture'],
        }
        receipt.write_text(json.dumps(self.manifest, indent=2) + '\n')
        self.plan = self.root / 'plan.json'
        self.plan.write_text(json.dumps({'targets': [{'supporting_reports': [{'path': 'evidence/X/manifest.json', 'sha256': sha(receipt.read_bytes())}]}]}))
        (self.root / 'src/a.go').write_bytes(b'package src // changed later\n')

    def tearDown(self):
        self.tmp.cleanup()

    def run_tool(self, revision=None):
        return bind.main(['--receipt', 'evidence/X/manifest.json', '--path', 'src/a.go', '--path', 'src/b.go',
                          '--revision', revision or self.rev, '--reason', 'fixture change', '--plan', 'plan.json'], root=self.root)

    def test_rebinds_only_the_changed_input_and_passes_audit(self):
        files = bind.Files(self.root)
        self.assertTrue(bind.audit_manifest(files, self.manifest))
        self.assertEqual(self.run_tool(), 0)
        rebound = json.loads((self.root / 'evidence/X/manifest.json').read_text())
        self.assertEqual(bind.audit_manifest(bind.Files(self.root), rebound), [])
        self.assertEqual(list(rebound['inputs_sha256']), ['evidence/X/inputs/src/a.go.snapshot', 'src/b.go'])
        self.assertEqual((self.root / 'evidence/X/inputs/src/a.go.snapshot').read_bytes(), self.old)
        self.assertEqual({k: v for k, v in rebound.items() if k not in ('inputs_sha256', 'limitations')},
                         {k: v for k, v in self.manifest.items() if k not in ('inputs_sha256', 'limitations')})
        self.assertIn('src/a.go changed after this run (fixture change)', rebound['limitations'][-1])
        previous = list((self.root / 'evidence/X').glob('manifest.*.previous.json'))
        self.assertEqual(len(previous), 1)
        self.assertEqual(json.loads(previous[0].read_text()), self.manifest)
        plan = json.loads(self.plan.read_text())
        self.assertEqual(plan['targets'][0]['supporting_reports'][0]['sha256'], sha((self.root / 'evidence/X/manifest.json').read_bytes()))

    def test_refuses_bytes_that_do_not_match_the_recorded_digest(self):
        subprocess.run(['git', 'commit', '-q', '-am', 'later'], cwd=self.root, check=True, capture_output=True)
        before = (self.root / 'evidence/X/manifest.json').read_bytes()
        self.assertEqual(self.run_tool('HEAD'), 1)
        self.assertEqual((self.root / 'evidence/X/manifest.json').read_bytes(), before)
        self.assertFalse((self.root / 'evidence/X/inputs').exists())


if __name__ == '__main__':
    unittest.main()

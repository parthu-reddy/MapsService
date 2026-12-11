"""scripts/dev/bump_go.py: one step moves every live Go SDK pin; history is never rewritten."""
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
# Sample versions are built at runtime so this tracked file never names an SDK version itself.
OLD, NEW, OTHER = 'go' + '1.9.8', 'go' + '1.9.9', 'go' + '1.9.7'
sys.path.insert(0, str(ROOT/'scripts/dev'))
import bump_go  # noqa: E402

METADATA = {'version': NEW, 'stable': True, 'files': [
    {'filename': f'{NEW}.{s}-{a}.tar.gz', 'os': s, 'arch': a, 'kind': 'archive', 'sha256': 'ab' * 32, 'size': 7}
    for s, a in [('darwin', 'arm64'), ('linux', 'amd64'), ('linux', 'arm64')]]}


class BumpGo(unittest.TestCase):
    def repo(self):
        root = Path(tempfile.mkdtemp())
        files = {
            'config/technology/P02-candidates.json': json.dumps({'images': {}, 'go': {'version': OLD, 'archives': {}}}),
            'go.mod': 'module m\n\ngo ' + OLD[2:] + '\n',
            'nested/go.mod': 'module n\n\ngo 1.9.1\n',
            '.github/workflows/ci.yml': "      with:\n          go-version: '" + OLD[2:] + "'\n",
            'scripts/probe.py': f"GO = '.tools/go/{OLD}-darwin-arm64/go/bin/go'\n",
            'execution/old/harness.py': f"GO = '.tools/go/{OLD}-darwin-arm64/go/bin/go'\n",
            'evidence/run.json': '{"go": "' + OLD + '"}\n',
        }
        for name, text in files.items():
            (root/name).parent.mkdir(parents=True, exist_ok=True)
            (root/name).write_text(text)
        subprocess.run(['git', 'init', '-q'], cwd=root, check=True)
        subprocess.run(['git', 'add', '.'], cwd=root, check=True)
        return root

    def test_bump_moves_every_live_pin_and_keeps_history(self):
        root = self.repo()
        old, changed = bump_go.bump(root, NEW, METADATA)
        self.assertEqual(old, OLD)
        self.assertEqual(set(changed), {'config/technology/P02-candidates.json', 'go.mod', '.github/workflows/ci.yml', 'scripts/probe.py'})
        go = json.loads((root/'config/technology/P02-candidates.json').read_text())['go']
        self.assertEqual(go['version'], NEW)
        self.assertEqual(set(go['archives']), set(bump_go.PLATFORMS))
        self.assertEqual(json.loads((root/go['metadata_evidence']).read_text()), METADATA)
        self.assertIn('go ' + NEW[2:] + '\n', (root/'go.mod').read_text())
        self.assertEqual((root/'nested/go.mod').read_text(), 'module n\n\ngo 1.9.1\n')  # a language minimum, not the SDK
        self.assertIn(OLD, (root/'execution/old/harness.py').read_text())
        self.assertIn(OLD, (root/'evidence/run.json').read_text())
        subprocess.run(['git', 'add', '.'], cwd=root, check=True)
        self.assertEqual(bump_go.stale_references(root, NEW), [])

    def test_a_live_reference_to_another_version_is_stale(self):
        root = self.repo()
        bump_go.bump(root, NEW, METADATA)
        (root/'scripts/probe.py').write_text(f"GO = '.tools/go/{OLD}-darwin-arm64/go/bin/go'\n")
        (root/'.github/workflows/ci.yml').write_text("          go-version: '" + OTHER[2:] + "'\n")
        subprocess.run(['git', 'add', '.'], cwd=root, check=True)
        self.assertEqual(bump_go.stale_references(root, NEW),
                         [('.github/workflows/ci.yml', OTHER[2:]), ('scripts/probe.py', OLD)])

    def test_the_repository_names_only_the_pinned_sdk(self):
        self.assertEqual(bump_go.stale_references(ROOT, bump_go.pinned(ROOT)), [])


if __name__ == '__main__':
    unittest.main()

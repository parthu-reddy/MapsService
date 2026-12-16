import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest

SPEC = importlib.util.spec_from_file_location('clone_retire', Path(__file__).resolve().parents[2] / 'scripts/maintenance/clone_retire.py')
retire = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(retire)

OLD = time.time() - 7 * 86400


def sh(cwd, *args):
    subprocess.run(args, cwd=cwd, check=True, capture_output=True)


class CloneRetireTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()
        remote = self.base / 'remote.git'
        sh(self.base, 'git', 'init', '-q', '--bare', str(remote))
        self.repo = self.base / 'clones/Service'
        self.repo.parent.mkdir()
        sh(self.base, 'git', 'clone', '-q', str(remote), str(self.repo))
        for k, v in (('user.email', 't@example.invalid'), ('user.name', 't')):
            sh(self.repo, 'git', 'config', k, v)
        (self.repo / '.gitignore').write_text('evidence/\n.tools/\nlocal.env\n')
        (self.repo / 'README').write_text('x')
        sh(self.repo, 'git', 'add', '.')
        sh(self.repo, 'git', 'commit', '-qm', 'init')
        sh(self.repo, 'git', 'push', '-q', 'origin', 'HEAD')
        self.write('evidence/P01/run/report.json', b'proof')
        self.write('.tools/P01/run/binary', b'rebuildable')
        self.write('local.env', b'LOCAL=1')
        self.age()
        self.archive = self.base / 'archive'

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, body):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)

    def age(self):
        for parent, dirs, files in os.walk(self.repo):
            for name in files:
                os.utime(os.path.join(parent, name), (OLD, OLD))

    def check(self, held=()):
        return retire.check(self.repo, list(held), time.time(), 24, fetch=False)

    def test_clean_pushed_idle_clone_is_retirable(self):
        self.assertEqual(self.check(), (True, []))

    def test_unique_work_blocks_retirement(self):
        cases = []
        self.write('new.txt', b'x')
        cases.append(('uncommitted_changes', self.check()))
        (self.repo / 'new.txt').unlink()
        self.write('README', b'changed')
        sh(self.repo, 'git', 'commit', '-qam', 'local')
        cases.append(('unpushed:', self.check()))
        sh(self.repo, 'git', 'reset', '-q', '--hard', 'HEAD~1')
        self.write('README', b'stashed')
        sh(self.repo, 'git', 'stash', '-q')
        self.age()
        cases.append(('stash_present', self.check()))
        sh(self.repo, 'git', 'stash', 'drop', '-q')
        cases.append(('in_use_by_process', self.check([str(self.repo / 'README')])))
        self.write('evidence/P01/run/new.json', b'fresh')
        cases.append(('recently_modified', self.check()))
        for expected, (ok, reasons) in cases:
            self.assertFalse(ok, expected)
            self.assertTrue(any(r.startswith(expected) for r in reasons), (expected, reasons))

    def test_worktree_and_plain_directory_are_kept(self):
        plain = self.base / 'clones/notes'
        plain.mkdir()
        self.assertEqual(retire.check(plain, [], time.time(), 24, fetch=False), (False, ['not_a_git_repository']))
        tree = self.base / 'clones/tree'
        sh(self.repo, 'git', 'worktree', 'add', '-q', str(tree))
        self.assertEqual(retire.check(tree, [], time.time(), 24, fetch=False), (False, ['git_worktree']))
        ok, reasons = self.check()
        self.assertFalse(ok)
        self.assertIn('has_linked_worktrees', reasons)

    def test_repository_whose_objects_are_borrowed_is_kept(self):
        borrower = self.base / 'clones/Borrower'
        sh(self.base, 'git', 'clone', '-q', '--reference', str(self.repo), str(self.repo), str(borrower))
        alternates = (borrower / '.git/objects/info/alternates').read_text()
        (borrower / '.git/objects/info/alternates').write_text(alternates.strip() + '/./\n')
        siblings = retire.siblings(self.repo.parent)
        ok, reasons = retire.check(self.repo, [], time.time(), 24, fetch=False, siblings=siblings)
        self.assertFalse(ok)
        self.assertIn('alternates_source_for:Borrower', reasons)
        with self.assertRaisesRegex(retire.RetireError, 'alternates_source_for'):
            retire.retire(self.repo, self.archive, 'S', [], time.time(), 24, fetch=False, siblings=siblings)
        self.assertTrue((self.repo / '.git/objects').is_dir())

    def test_partial_run_keeps_a_receipt(self):
        receipt = self.base / 'receipt.json'
        for name, value in (('ARCHIVE', self.archive), ('volume_ok', lambda: True), ('held_paths', lambda: [])):
            self.addCleanup(setattr, retire, name, getattr(retire, name))
            setattr(retire, name, value)
        second = self.base / 'clones/Second'
        sh(self.base, 'git', 'clone', '-q', str(self.base / 'remote.git'), str(second))
        (second / 'dirty.txt').write_text('x')
        code = retire.main(['--clones', str(self.repo.parent), '--min-idle-hours', '0',
                            '--apply', 'Service', '--apply', 'Second', '--receipt', str(receipt)])
        self.assertEqual(code, 1)
        report = json.loads(receipt.read_text())
        self.assertEqual([c['clone'] for c in report['clones']], ['Service'])
        self.assertIn('Second: not retirable', report['error'])
        self.assertTrue(second.exists())

    def test_retire_archives_unique_ignored_files_then_deletes(self):
        # Go writes its module cache read-only; retirement must still delete it.
        self.write('.tools/go-path/pkg/mod/example.com/m@v1/m.go', b'package m')
        self.age()
        module = self.repo / '.tools/go-path/pkg/mod/example.com/m@v1'
        os.chmod(module / 'm.go', 0o444)
        os.chmod(module, 0o555)
        os.chmod(module.parent, 0o555)
        result = retire.retire(self.repo, self.archive, 'S', [], time.time(), 24, fetch=False)
        self.assertFalse(self.repo.exists())
        destination = self.archive / 'Service/S'
        manifest = json.loads((destination / 'manifest.json').read_text())
        paths = {row['path']: row['sha256'] for row in manifest['files']}
        self.assertEqual(set(paths), {'evidence/P01/run/report.json', 'local.env'})
        self.assertEqual(paths['evidence/P01/run/report.json'], hashlib.sha256(b'proof').hexdigest())
        self.assertEqual((destination / 'local.env').read_bytes(), b'LOCAL=1')
        self.assertFalse((destination / '.tools').exists())
        self.assertEqual(result['archived_files'], 2)

    def test_failed_copy_verification_keeps_the_clone(self):
        original = retire.digest
        calls = []

        def corrupt(path):
            calls.append(path)
            return original(path) if len(calls) % 2 else '0' * 64
        retire.digest = corrupt
        try:
            with self.assertRaisesRegex(retire.RetireError, 'copy_digest_mismatch'):
                retire.retire(self.repo, self.archive, 'S', [], time.time(), 24, fetch=False)
        finally:
            retire.digest = original
        self.assertTrue((self.repo / 'evidence/P01/run/report.json').exists())

    def test_unretirable_clone_is_never_touched(self):
        self.write('new.txt', b'x')
        with self.assertRaisesRegex(retire.RetireError, 'not retirable'):
            retire.retire(self.repo, self.archive, 'S', [], time.time(), 24, fetch=False)
        self.assertTrue(self.repo.exists())
        self.assertFalse(self.archive.exists())


if __name__ == '__main__':
    unittest.main()

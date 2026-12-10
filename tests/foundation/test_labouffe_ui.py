"""scripts/dev/labouffe_ui.py: the pin, digest, assembly and check that keep Maps on the exact @labouffe/ui build.

The real fetch-and-build runs against FoodDeliveryAppUI (foundation CI and `labouffe_ui.py build`); these cover the
decisions around it without a network or npm.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts/dev'))
import labouffe_ui  # noqa: E402

COMMIT = 'a' * 40


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class TreeDigest(unittest.TestCase):
    def test_depends_on_paths_and_bytes_only(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            for base in (a, b):
                write(Path(base, 'dist/index.js'), 'x')
                write(Path(base, 'package.json'), '{}')
            os.utime(Path(b, 'dist/index.js'), (1, 1))
            self.assertEqual(labouffe_ui.tree_sha256(Path(a)), labouffe_ui.tree_sha256(Path(b)))
            write(Path(b, 'dist/index.js'), 'y')
            self.assertNotEqual(labouffe_ui.tree_sha256(Path(a)), labouffe_ui.tree_sha256(Path(b)))
            write(Path(b, 'dist/index.js'), 'x')
            Path(b, 'dist/index.js').rename(Path(b, 'dist/other.js'))
            self.assertNotEqual(labouffe_ui.tree_sha256(Path(a)), labouffe_ui.tree_sha256(Path(b)))


class PinValidation(unittest.TestCase):
    def test_accepts_a_full_commit_from_the_fixed_source(self):
        self.assertEqual(labouffe_ui.valid({**labouffe_ui.SOURCE, 'commit': COMMIT})['commit'], COMMIT)

    def test_refuses_a_short_or_non_hex_commit(self):
        for commit in ('abc1234', 'g' * 40, COMMIT.upper()):
            with self.assertRaises(labouffe_ui.Refusal) as caught:
                labouffe_ui.valid({**labouffe_ui.SOURCE, 'commit': commit})
            self.assertEqual(caught.exception.kind, 'commit_not_full_sha')

    def test_refuses_another_repository_or_package_directory(self):
        for change in ({'repository': 'someone/FoodDeliveryAppUI'}, {'package_dir': 'packages/other'}):
            with self.assertRaises(labouffe_ui.Refusal) as caught:
                labouffe_ui.valid({**labouffe_ui.SOURCE, 'commit': COMMIT, **change})
            self.assertEqual(caught.exception.kind, 'source_differs')


class Assemble(unittest.TestCase):
    def package(self, base: Path) -> Path:
        package = base / 'packages/labouffe-ui'
        write(package / 'package.json', json.dumps({
            'name': '@labouffe/ui', 'version': '1.0.0', 'files': ['dist', 'src/theme.css'],
            'scripts': {'build': 'tsc'}, 'devDependencies': {'x': '1'}, 'peerDependencies': {'react': '^19.2.0'}}))
        write(package / 'dist/index.js', 'export {};')
        write(package / 'src/theme.css', ':root{}')
        write(package / 'src/index.ts', 'source, not published')
        return package

    def test_copies_only_published_files_and_stamps_the_commit(self):
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch) / 'out'
            labouffe_ui.assemble(self.package(Path(scratch)), COMMIT, out)
            files = sorted(p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file())
            self.assertEqual(files, ['dist/index.js', 'package.json', 'src/theme.css'])
            meta = json.loads((out / 'package.json').read_text())
            self.assertEqual(meta['labouffeUiCommit'], COMMIT)
            self.assertNotIn('scripts', meta)
            self.assertNotIn('devDependencies', meta)
            self.assertEqual(meta['peerDependencies'], {'react': '^19.2.0'})

    def test_refuses_a_declared_file_the_build_did_not_produce(self):
        with tempfile.TemporaryDirectory() as scratch:
            package = self.package(Path(scratch))
            (package / 'src/theme.css').unlink()
            with self.assertRaises(labouffe_ui.Refusal) as caught:
                labouffe_ui.assemble(package, COMMIT, Path(scratch) / 'out')
            self.assertEqual(caught.exception.kind, 'declared_file_missing')


class Check(unittest.TestCase):
    """`check` gates every web build: both the verified build and npm's installed copy must match the pin."""

    def run_check(self, scratch: Path) -> tuple[int, dict]:
        err = io.StringIO()
        with mock.patch.multiple(labouffe_ui, PIN=scratch / 'pin.json', TARGET=scratch / 'build',
                                 INSTALLED=scratch / 'installed'), \
                mock.patch.object(sys, 'argv', ['labouffe_ui.py', 'check']), contextlib.redirect_stderr(err):
            code = labouffe_ui.main()
        return code, json.loads(err.getvalue().strip().splitlines()[-1])

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.scratch = Path(self.tmp.name)
        for tree in ('build', 'installed'):
            write(self.scratch / tree / 'dist/index.js', 'export {};')
        digest = labouffe_ui.tree_sha256(self.scratch / 'build')
        write(self.scratch / 'pin.json', json.dumps({**labouffe_ui.SOURCE, 'commit': COMMIT, 'version': '1.0.0',
                                                      'tree_sha256': digest}))

    def tearDown(self):
        self.tmp.cleanup()

    def test_passes_when_both_trees_match_the_pin(self):
        code, record = self.run_check(self.scratch)
        self.assertEqual((code, record['outcome']), (0, 'verified'))

    def test_refuses_a_missing_build(self):
        import shutil
        shutil.rmtree(self.scratch / 'build')
        code, record = self.run_check(self.scratch)
        self.assertEqual((code, record['error_kind']), (1, 'build_absent'))

    def test_refuses_an_installed_copy_that_drifted(self):
        write(self.scratch / 'installed/dist/index.js', 'export const stale = 1;')
        code, record = self.run_check(self.scratch)
        self.assertEqual((code, record['error_kind']), (1, 'installed_differs_from_pin'))

    def test_refuses_an_installed_link_instead_of_a_copy(self):
        import shutil
        shutil.rmtree(self.scratch / 'installed')
        (self.scratch / 'installed').symlink_to(self.scratch / 'build')
        code, record = self.run_check(self.scratch)
        self.assertEqual((code, record['error_kind']), (1, 'installed_absent'))

    def test_records_carry_fixed_fields_only(self):
        write(self.scratch / 'installed/dist/index.js', 'drift')
        _, record = self.run_check(self.scratch)
        self.assertEqual(set(record), {'operation', 'stage', 'outcome', 'run_id', 'elapsed_ms', 'error_kind'})


if __name__ == '__main__':
    unittest.main()

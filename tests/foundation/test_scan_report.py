"""The image scan's report leaves a public repository's workflow encrypted: only the key on the operator's Mac opens it."""
from pathlib import Path
import contextlib
import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('scan_report', ROOT/'scripts/security/scan_report.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
REPORT = dict(status='passed', errors=[], summary=dict(subjects=1), gate=dict(reasons=['finding:CVE-2026-99999']))


class Sealed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = tempfile.TemporaryDirectory()
        cls.addClassCleanup(raw.cleanup)
        cls.root = Path(raw.name)
        for name in ('mine', 'other'):
            module.keygen(cls.root/name/'key.pem', cls.root/name/'cert.pem')
        cls.folder = cls.root/'report'/'7-1'
        cls.folder.mkdir(parents=True)
        (cls.folder/'report.json').write_text(json.dumps(REPORT))
        module.seal(cls.root/'report', cls.root/'out'/'report.cms', cls.root/'mine'/'cert.pem')
        cls.sealed = (cls.root/'out'/'report.cms').read_bytes()

    def refused(self, sealed, key):
        target = self.root/'refused'
        with self.assertRaises(SystemExit):
            module.unseal(sealed, target, self.root/key/'key.pem')
        self.assertFalse(target.exists(), 'nothing may be written')

    def test_only_the_right_key_opens_it_and_the_report_is_whole(self):
        for text in (b'CVE', b'report.json', b'finding'):
            self.assertNotIn(text, self.sealed)
        module.unseal(self.sealed, self.root/'opened', self.root/'mine'/'key.pem')
        self.assertEqual(json.loads((self.root/'opened/7-1/report.json').read_text()), REPORT)
        self.refused(self.sealed, 'other')

    def test_a_changed_or_cut_file_is_refused(self):
        # In the middle lies the wrapped key; 60 bytes before the end, the report itself.
        for place in (len(self.sealed)//2, len(self.sealed)-60):
            self.refused(self.sealed[:place] + bytes([self.sealed[place] ^ 1]) + self.sealed[place+1:], 'mine')
        self.refused(self.sealed[:-20], 'mine')

    def test_no_report_or_no_certificate_seals_nothing(self):
        (self.root/'empty').mkdir()
        for folder, certificate in ((self.root/'empty', 'mine/cert.pem'), (self.root/'report', 'missing.pem')):
            with self.assertRaises(SystemExit):
                module.seal(folder, self.root/'none.cms', self.root/certificate)
            self.assertFalse((self.root/'none.cms').exists())

    def test_a_key_is_private_and_never_replaced(self):
        key = self.root/'mine'/'key.pem'
        self.assertEqual(key.stat().st_mode & 0o777, 0o600)
        before = key.read_bytes()
        with self.assertRaises(SystemExit):
            module.keygen(key, self.root/'mine'/'cert.pem')
        self.assertEqual(key.read_bytes(), before)

    def test_open_downloads_one_run_and_prints_its_findings(self):
        def download(argv, cwd, check):
            self.assertEqual(argv[:4], ['gh', 'run', 'download', '7'])
            (Path(argv[-1])/'supply-chain-scan-7-1').mkdir()
            (Path(argv[-1])/'supply-chain-scan-7-1'/'report.cms').write_bytes(self.sealed)
        with mock.patch.object(module.subprocess, 'run', download):
            self.assertEqual(module.fetch(7), self.sealed)
        with mock.patch.object(module, 'fetch', return_value=self.sealed), mock.patch.object(module, 'ROOT', self.root), \
                mock.patch.object(module, 'OPENED', self.root/'evidence'), contextlib.redirect_stdout(io.StringIO()) as said, \
                mock.patch.object(module.unseal, '__defaults__', (self.root/'mine'/'key.pem',)):
            module.main(['open', '7'])
        self.assertIn('CVE-2026-99999', said.getvalue())

    def test_the_committed_certificate_seals_and_holds_no_key(self):
        text = module.CERTIFICATE.read_text()
        self.assertNotIn('PRIVATE', text)
        shown = subprocess.run([module.openssl(), 'x509', '-in', str(module.CERTIFICATE), '-noout', '-text'], capture_output=True, text=True).stdout
        self.assertIn('(4096 bit)', shown)
        module.seal(self.root/'report', self.root/'real.cms')
        self.refused((self.root/'real.cms').read_bytes(), 'mine')


class Workflow(unittest.TestCase):
    def test_only_the_encrypted_report_leaves_the_runner(self):
        text = (ROOT/'.github/workflows/supply-chain.yml').read_text()
        upload = text.index('actions/upload-artifact@')
        # Also after a failed gate, and under the name that scan_report.py looks for.
        self.assertEqual(text.count('actions/upload-artifact@'), 1)
        self.assertEqual([line.split('path:', 1)[1].strip() for line in text[upload:].splitlines() if ' path:' in line],
                         ['${{ runner.temp }}/sealed/report.cms'])
        self.assertIn('if-no-files-found: error', text[upload:])
        sealing = text[text.index('- name: Encrypt the report'):upload]
        self.assertIn('if: always()\n        run: python3 scripts/security/scan_report.py seal evidence/ci-security '
                      '--output "${RUNNER_TEMP}/sealed/report.cms"\n', sealing)
        self.assertNotIn('GITHUB_STEP_SUMMARY', text)


if __name__ == '__main__':
    unittest.main()

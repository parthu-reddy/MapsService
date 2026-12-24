"""The certificate expiry alert (P15-T020): it fires on time, for either certificate, and never passes on one it could not read."""
import contextlib
import io
import json
import ssl
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import certificate_alert as alert  # noqa: E402

HOST, EXPIRY, DAY = 'maps.labouffe.in', 1_830_297_600, 86400  # 1 January 2028


def certificate(not_after='Jan  1 00:00:00 2028 GMT'):
    return dict(subjectAltName=(('DNS', '*.labouffe.in'),), notBefore='Jan  1 00:00:00 2026 GMT', notAfter=not_after)


class Alert(unittest.TestCase):
    def run_at(self, now, reader):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = alert.main(['--host', HOST], reader, now)
        return code, {row['kind']: row['findings'] for row in json.loads(out.getvalue())['certificates']}

    def test_quiet_until_the_window(self):
        self.assertEqual(self.run_at(EXPIRY - 15 * DAY, lambda *_: certificate()), (0, {'ecdsa': [], 'rsa': []}))

    def test_fires_inside_the_window(self):
        code, found = self.run_at(EXPIRY - 14 * DAY, lambda *_: certificate())
        self.assertEqual((code, found['ecdsa']), (1, ['inside_renewal_window']))

    def test_one_of_the_two_is_enough(self):
        code, found = self.run_at(EXPIRY - 100 * DAY, lambda _, kind: certificate('Oct  1 00:00:00 2027 GMT') if kind == 'aRSA' else certificate())
        self.assertEqual((code, found), (1, {'ecdsa': [], 'rsa': ['inside_renewal_window']}))

    def test_an_unreadable_certificate_is_a_finding(self):
        def refuse(*_):
            raise ssl.SSLCertVerificationError('expired')
        self.assertEqual(self.run_at(EXPIRY - 100 * DAY, refuse)[0], 1)

    def test_it_runs_every_day_and_its_failure_is_not_hidden(self):
        text = (ROOT/'.github/workflows/certificate-alert.yml').read_text()
        self.assertRegex(text, r"\non:\n  schedule:\n    - cron: '\d+ \d+ \* \* \*'\n")
        self.assertIn('- run: python3 scripts/deploy/certificate_alert.py\n', text)
        self.assertNotIn('continue-on-error', text)


if __name__ == '__main__':
    unittest.main()

"""P15-T020's judges (scripts/deploy/edge_drill.py): each finding is raised by its own defect and not by a correct answer."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/deploy'))
import edge_drill as d  # noqa: E402

HOST = 'maps.labouffe.in'


def meta(status, body=b'', **headers):
    return dict(status=status, headers=headers, set_cookies=[], bytes=len(body), sha256=hashlib.sha256(body).hexdigest())


class Judges(unittest.TestCase):
    def test_generated_urls(self):
        good = '{"tiles":["https://maps.labouffe.in/assets/x/{z}.mvt"],"attribution":"<a href=\\"https://www.openstreetmap.org/copyright\\">"}'
        self.assertEqual(d.url_findings(good + '<svg xmlns="http://www.w3.org/2000/svg">', HOST), [])
        self.assertEqual(d.url_findings('"http://maps.labouffe.in/x"', HOST), ['mixed_content:maps.labouffe.in'])
        self.assertEqual(d.url_findings('"https://origin.internal:8443/x"', HOST), ['foreign_host:origin.internal'])
        self.assertEqual(d.url_findings('src="//cdn.example/x.js"', HOST), ['foreign_host:cdn.example'])

    def test_https_redirect(self):
        self.assertIsNone(d.https_redirect_finding(308, f'https://{HOST}/a?b=1', HOST, '/a?b=1'))
        self.assertEqual(d.https_redirect_finding(302, f'https://{HOST}/a?b=1', HOST, '/a?b=1'), 'not_permanent:302')
        self.assertEqual(d.https_redirect_finding(301, f'https://{HOST}/a', HOST, '/a?b=1'), 'wrong_location')
        self.assertEqual(d.https_redirect_finding(301, f'http://{HOST}/a?b=1', HOST, '/a?b=1'), 'wrong_location')

    def test_open_redirect(self):
        for location in ('//evil.example/', '/\\evil.example/', 'https://evil.example/', f'http://{HOST}/x'):
            with self.subTest(location=location):
                self.assertEqual(d.open_redirect_finding(302, location, HOST), 'open_redirect')
        for status, location in ((302, '/sign-in'), (301, f'https://{HOST}/x'), (200, None), (404, '//evil.example/')):
            with self.subTest(location=location):
                self.assertIsNone(d.open_redirect_finding(status, location, HOST))
        self.assertTrue(all('evil.example' in p for p in d.OPEN_REDIRECT_PATHS))

    def test_conditional(self):
        self.assertEqual(d.conditional_findings(meta(200, b'x', etag='"abc"'), meta(304)), [])
        self.assertEqual(d.conditional_findings(meta(200, b'x', etag='W/"abc"'), meta(304)), ['no_strong_validator'])
        self.assertEqual(d.conditional_findings(meta(200, b'x'), meta(200, b'x')), ['no_strong_validator', 'not_304'])
        self.assertEqual(d.conditional_findings(meta(200, b'x', etag='"abc"'), meta(304, b'x')), ['not_304'])

    def test_range(self):
        body = bytes(range(200))
        full = meta(200, body)
        self.assertIsNone(d.range_finding(full, meta(206, body[:100], **{'content-range': 'bytes 0-99/200'}), 0, 99))
        self.assertIsNone(d.range_finding(full, meta(200, body), 0, 99))
        self.assertEqual(d.range_finding(full, meta(206, body[:100], **{'content-range': 'bytes 0-99/201'}), 0, 99), 'wrong_range')
        self.assertEqual(d.range_finding(full, meta(206, body[:99], **{'content-range': 'bytes 0-99/200'}), 0, 99), 'wrong_range')
        self.assertEqual(d.range_finding(full, meta(200, body[:5]), 0, 99), 'bad_full_answer')
        self.assertEqual(d.range_finding(full, meta(416), 0, 99), 'unexpected_status:416')
        short = meta(200, body[:50])
        self.assertIsNone(d.range_finding(short, meta(206, body[:50], **{'content-range': 'bytes 0-49/50'}), 0, 99))

    def test_cookies(self):
        self.assertEqual(d.cookie_findings(['__Secure-maps_login=x; Path=/; Max-Age=600; HttpOnly; Secure; SameSite=Lax']), [])
        self.assertEqual(d.cookie_findings(['a=x; Path=/maps; HttpOnly; Secure; SameSite=Lax']), ['a:path'])
        self.assertEqual(sorted(d.cookie_findings(['a=x; Path=/'])), ['a:no_httponly', 'a:no_samesite', 'a:no_secure'])

    def test_tls(self):
        now = 1_800_000_000
        certificate = dict(subjectAltName=(('DNS', HOST),), notBefore='Jan  1 00:00:00 2026 GMT', notAfter='Jan  1 00:00:00 2028 GMT')
        self.assertEqual(d.tls_findings(certificate, HOST, now), [])
        self.assertEqual(d.tls_findings(dict(certificate, subjectAltName=(('DNS', '*.labouffe.in'),)), HOST, now), [])
        self.assertEqual(d.tls_findings(dict(certificate, subjectAltName=(('DNS', '*.in'),)), HOST, now), ['host_not_named'])
        expiry = 1_830_297_600  # Jan 1 2028
        self.assertEqual(d.tls_findings(certificate, HOST, expiry + 1), ['not_valid_now'])
        self.assertEqual(d.tls_findings(certificate, HOST, expiry - 10 * 86400), ['inside_renewal_window'])
        self.assertEqual(d.tls_findings(certificate, HOST, expiry - 31 * 86400), [])

    def test_the_immutable_asset_is_content_addressed(self):
        docs = {'bootstrap': (meta(200), b'{"style":"https://maps.labouffe.in/assets/' + b'a' * 64 + b'/styles/streets.json"}'),
                'capabilities': (meta(200), b'{}'), 'index': (meta(200), b'')}
        self.assertEqual(d.immutable_asset(docs, HOST), '/assets/' + 'a' * 64 + '/styles/streets.json')
        docs['bootstrap'] = (meta(404), docs['bootstrap'][1])
        self.assertIsNone(d.immutable_asset(docs, HOST))

    def test_the_asset_address_and_file_list_name_one_asset(self):
        # The live bootstrap's shape since the all-India release: an address without a file, and the files beside it.
        def docs(address):
            body = json.dumps({'assets': {'asset_url': address, 'files': {'styles/x.json': {}, 'ATTRIBUTION.txt': {}}}}).encode()
            return {'bootstrap': (meta(200), body), 'capabilities': (meta(200), b'{}'), 'index': (meta(200), b'')}
        self.assertEqual(d.immutable_asset(docs(f'https://{HOST}/assets/' + 'b' * 64), HOST), '/assets/' + 'b' * 64 + '/ATTRIBUTION.txt')
        self.assertIsNone(d.immutable_asset(docs('https://cdn.example/assets/' + 'b' * 64), HOST))


if __name__ == '__main__':
    unittest.main()

"""The security headers of the site, in both proxy files. proxy/cmd/caddy/caddyfile_test.go sends requests through Caddy itself."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FILES = ('Caddyfile.cloudflare', 'Caddyfile.production.example')
SOURCES = {'default-src': "'self'", 'script-src': "'self'", 'style-src': "'self'", 'img-src': "'self' blob: data:", 'font-src': "'self'",
           'connect-src': "'self' https://labouffe.in",  # the page asks the app for the pass of the sign-in
           'worker-src': "'self'", 'object-src': "'none'", 'base-uri': "'none'", 'form-action': "'self'",
           'frame-ancestors': "'none'"}


def header(text, name):
    found = re.findall(rf'^ +header (?:@public )?\??{name} (?:"([^"]+)"|(\S+))$', text, re.M)
    assert len(found) == 1, f'{name}: set {len(found)} times'
    return found[0][0] or found[0][1]


class SecurityHeaders(unittest.TestCase):
    def setUp(self):
        self.files = {name: (ROOT/'deploy'/name).read_text() for name in FILES}

    def test_the_page_loads_from_its_own_address_and_asks_the_app_only(self):
        """The whole policy, so that a wider rule is a change of this table with its reason, never a side effect."""
        for name, text in self.files.items():
            with self.subTest(name):
                policy = [rule.strip().split(None, 1) for rule in header(text, 'Content-Security-Policy').split(';')]
                self.assertEqual(dict(policy), SOURCES)
                self.assertEqual(len(policy), len(SOURCES), 'a browser ignores the second rule of one name')

    def test_https_is_kept_for_a_year_and_binds_this_host_only(self):
        for name, text in self.files.items():
            with self.subTest(name):
                self.assertEqual(header(text, 'Strict-Transport-Security'), 'max-age=31536000')
        self.assertIn('@public not host localhost\n', self.files['Caddyfile.production.example'])  # the local stack uses that file

    def test_the_page_may_ask_for_the_location_and_nothing_else(self):
        for name, text in self.files.items():
            with self.subTest(name):
                self.assertEqual(header(text, 'Permissions-Policy'), 'geolocation=(self), camera=(), microphone=(), payment=(), usb=()')
                self.assertEqual(header(text, 'Referrer-Policy'), 'strict-origin-when-cross-origin')

    def test_the_page_holds_nothing_that_the_policy_refuses(self):
        """An inline script or style, or another site, in the page itself would be refused in every browser."""
        page = (ROOT/'apps/web/index.html').read_text()
        self.assertNotRegex(page, r'<style|\sstyle=|\son\w+=|https?://|<base')
        self.assertEqual(re.findall(r'<script(.*?)>(.*?)</script>', page), [(' type="module" src="/src/main.tsx"', '')])


if __name__ == '__main__':
    unittest.main()

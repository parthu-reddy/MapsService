"""The static analysis of the Go modules (scripts/dev/static_check.py) and the pins of both Go scanners, without the network."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/dev'))
import static_check  # noqa: E402

UNUSED = 'a.go:3:6: func idle is unused (U1000)\n'


class StaticCheck(unittest.TestCase):
    def test_every_finding_is_a_reason_to_fail(self):
        self.assertEqual(static_check.findings('proxy', 1, UNUSED, ''), ['proxy: a.go:3:6: func idle is unused (U1000)'])
        self.assertEqual(static_check.findings('.', 0, '', ''), [])

    def test_no_answer_is_never_a_pass(self):
        for code, err in ((1, 'go: missing go.sum entry'), (2, 'panic'), (-9, ''), (0, 'warning: "./..." matched no packages')):
            with self.subTest(code=code, err=err):
                self.assertIn('gave no answer', static_check.findings('.', code, '', err)[0])

    def test_the_checks_are_on_and_an_exception_beside_code_has_a_reason(self):
        self.assertIn('checks = ["SA*", "S1*", "U1000"]', (ROOT/'staticcheck.conf').read_text().splitlines())
        for folder in ('internal', 'cmd', 'proxy'):
            for conf in (ROOT/folder).rglob('staticcheck.conf'):
                text = conf.read_text()
                self.assertTrue(text.startswith('# '), conf)
                self.assertIn('"inherit"', text, conf)

    def test_both_served_modules_are_scanned_with_pinned_tools(self):
        self.assertEqual(static_check.go_scanners.MODULES, ('.', 'proxy'))
        pins = static_check.go_scanners.PINS
        for module, tool in (('golang.org/x/vuln', 'golang.org/x/vuln/cmd/govulncheck'), ('honnef.co/go/tools', 'honnef.co/go/tools/cmd/staticcheck')):
            self.assertRegex((pins/'go.mod').read_text(), rf'(?m)^\t{re.escape(tool)}$')
            version = re.search(rf'(?m)^\t{re.escape(module)} (v\S+)', (pins/'go.mod').read_text())[1]
            self.assertIn(f'{module} {version} h1:', (pins/'go.sum').read_text())
            self.assertNotIn(module, (ROOT/'go.mod').read_text())


if __name__ == '__main__':
    unittest.main()

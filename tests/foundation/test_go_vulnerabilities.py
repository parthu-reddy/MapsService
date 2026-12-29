"""The check of Go code for known faults (scripts/security/go_vulnerabilities.py), without the network."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/security'))
import go_vulnerabilities as check  # noqa: E402

NAME = 'GO-2026-0001'
USE = NAME + ' example.test/lib/parse.Reader.Next in .'
CONFIG = dict(config=dict(scanner_name='govulncheck', scan_level='symbol'))
SBOM = dict(SBOM=dict(modules=[dict(path='example.test/app')]))


def answer(*messages):
    return '\n'.join(json.dumps(m, indent=1) for m in messages)  # govulncheck writes one indented object after another


def finding(**frame):
    return dict(finding=dict(osv=NAME, fixed_version='v1.2.3', trace=[dict(dict(module='example.test/lib', version='v1.0.0'), **frame)]))


CALLED = finding(package='example.test/lib/parse', receiver='*Reader', function='Next')


class GoVulnerabilities(unittest.TestCase):
    def test_a_called_fault_fails_and_names_package_and_fix(self):
        found = {'.': check.called(answer(CONFIG, SBOM, CALLED))}
        self.assertEqual(check.problems(found, {}, '2026-12-29'),
                         [f'.: example.test/lib/parse.Reader.Next is called and has {NAME} (example.test/lib v1.0.0); fixed by example.test/lib v1.2.3'])

    def test_a_fault_that_is_only_imported_or_required_passes(self):
        self.assertEqual(check.called(answer(CONFIG, SBOM, finding(), finding(package='example.test/lib/parse'))), {})

    def test_an_accepted_fault_passes_until_its_day_and_must_leave_the_list_afterwards(self):
        found, accepted = {'.': check.called(answer(CONFIG, SBOM, CALLED))}, {USE: dict(reason='x', until='2026-12-29')}
        self.assertEqual(check.problems(found, accepted, '2026-12-29'), [])
        self.assertIn('was accepted until', check.problems(found, accepted, '2026-12-30')[0])
        self.assertIn('no longer reported', check.problems({'.': {}}, accepted, '2026-12-29')[0])

    def test_an_accepted_fault_covers_one_function_in_one_module(self):
        accepted = {USE: dict(reason='x', until='2027-01-01')}
        other = finding(package='example.test/lib/parse', function='Open')
        both = check.called(answer(CONFIG, SBOM, other, CALLED))
        self.assertEqual(len(both), 2)
        self.assertIn('parse.Open is called', check.problems({'.': both}, accepted, '2026-12-29')[0])
        one = check.called(answer(CONFIG, SBOM, CALLED))
        wrong = check.problems({'.': one, 'proxy': one}, accepted, '2026-12-29')
        self.assertEqual([line.split(':')[0] for line in wrong], ['proxy'])

    def test_no_answer_is_never_a_pass(self):
        package_scan = dict(config=dict(scanner_name='govulncheck', scan_level='package'))
        for text in ('', answer(CONFIG), answer(SBOM), answer(package_scan, SBOM), 'no such host', answer(CONFIG, SBOM)[:-5]):
            with self.subTest(text=text[:40]), self.assertRaises(ValueError):
                check.called(text)

    def test_the_accepted_list_is_well_formed(self):
        check.npm_audit.read_accepted(check.ACCEPTED, check.ENTRY)
        for name, entry in ((USE, dict(reason='x')), (NAME, dict(reason='x', until='2027-01-01')), (USE, dict(reason='x', until='20270101')), ('GHSA-p4f5-76q4-ffq7', dict(reason='x', until='2027-01-01'))):
            with tempfile.NamedTemporaryFile('w', suffix='.json') as file:
                file.write(json.dumps({name: entry}))
                file.flush()
                with self.assertRaises(ValueError):
                    check.npm_audit.read_accepted(file.name, check.ENTRY)


if __name__ == '__main__':
    unittest.main()

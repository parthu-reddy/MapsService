"""The check of npm packages for known faults (scripts/security/npm_audit.py), without the network."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/security'))
import npm_audit  # noqa: E402

NAME, URL = 'GHSA-p4f5-76q4-ffq7', 'https://github.com/advisories/GHSA-p4f5-76q4-ffq7'


def report(severity='critical', **entry):
    counts = dict.fromkeys(('info', 'low', 'moderate', 'high', 'critical'), 0)
    counts[severity] = 1
    return dict(metadata=dict(vulnerabilities=counts), vulnerabilities=dict(vite=dict(dict(
        via=[dict(url=URL, severity=severity)], fixAvailable=dict(name='vite', version='8.4.6')), **entry)))


class NpmAudit(unittest.TestCase):
    def test_a_serious_fault_fails_and_names_its_fix(self):
        for severity in ('high', 'critical'):
            found = {'apps/web': npm_audit.advisories(report(severity))}
            self.assertEqual(npm_audit.problems(found, {}, '2026-12-28'), [f'apps/web: vite has {NAME} ({severity}); fixed by vite 8.4.6'])
        self.assertEqual(npm_audit.advisories(report('moderate')), {})

    def test_an_accepted_fault_passes_until_its_day_and_must_leave_the_list_afterwards(self):
        found, accepted = {'apps/web': npm_audit.advisories(report())}, {NAME: dict(reason='x', until='2026-12-28')}
        self.assertEqual(npm_audit.problems(found, accepted, '2026-12-28'), [])
        self.assertIn('was accepted until', npm_audit.problems(found, accepted, '2026-12-29')[0])
        self.assertIn('no longer reported', npm_audit.problems({'apps/web': {}}, accepted, '2026-12-28')[0])

    def test_no_answer_is_never_a_pass(self):
        for answer in ({}, dict(message='request to registry failed'), dict(vulnerabilities={})):
            with self.assertRaises(ValueError):
                npm_audit.advisories(answer)
        with self.assertRaisesRegex(ValueError, 'names none'):  # another package is named as the cause, and it is not listed
            npm_audit.advisories(report(via=['rolldown']))

    def test_every_lock_file_is_checked_and_the_accepted_list_is_well_formed(self):
        tracked = {p.parent.relative_to(ROOT).as_posix() for folder in ('apps', 'tools', 'tests') for p in (ROOT/folder).glob('*/package-lock.json')}
        self.assertEqual(set(npm_audit.FOLDERS), tracked)
        npm_audit.read_accepted()
        for entry in (dict(reason='x'), dict(reason=' ', until='2027-01-01'), dict(reason='x', until='soon'), dict(reason='x', until='20270101')):
            with tempfile.NamedTemporaryFile('w', suffix='.json') as file:
                file.write(json.dumps({NAME: entry}))
                file.flush()
                with self.assertRaises(ValueError):
                    npm_audit.read_accepted(file.name)


if __name__ == '__main__':
    unittest.main()

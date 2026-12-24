"""A reviewed check is recorded only from a review that passed, on files that are still the ones it read."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('ux_record_reviewed', ROOT/'execution/maps-priority/ux-out-of-date/record_reviewed.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)


class RecordReviewed(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        for name in ('page.ts', 'raw.json'):
            (self.root/name).write_text(name)
        self.report = {'status': 'passed', 'errors': [], 'scenario_ids': ['A']}
        self.proof = {'status': 'passed', 'errors': [], 'scenario_id': 'A', 'inputs_sha256': {'page.ts': record.sha(self.root/'page.ts')},
                      'artifacts': [{'path': 'raw.json', 'sha256': record.sha(self.root/'raw.json')}]}

    def judge(self):
        (self.root/'report.json').write_text(json.dumps(self.report))
        (self.root/'A.json').write_text(json.dumps(self.proof))
        return record.judge(self.root, 'A', self.root)

    def test_a_review_that_passed_on_the_present_files_holds(self):
        self.assertEqual(self.judge(), [])

    def test_a_changed_or_missing_file_refuses(self):
        (self.root/'page.ts').write_text('other')
        self.assertEqual(self.judge(), ['changed since: page.ts'])
        (self.root/'raw.json').unlink()
        self.assertEqual(self.judge(), ['changed since: page.ts', 'changed since: raw.json'])

    def test_a_failed_review_or_proof_refuses(self):
        self.report['errors'] = ['x']
        self.assertEqual(self.judge(), ['the review did not pass'])
        self.report['errors'], self.proof['status'] = [], 'failed'
        self.assertEqual(self.judge(), ['the proof did not pass'])


if __name__ == '__main__':
    unittest.main()

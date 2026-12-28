"""Which passed checks name a file (scripts/testing/receipts_of.py), on made-up receipts."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('receipts_of', ROOT/'scripts/testing/receipts_of.py')
receipts_of = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receipts_of)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class ReceiptsOf(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.put('a.go', 'one')
        self.put('b.go', 'two')

    def put(self, name, text):
        path = self.root/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)

    def receipt(self, name, check, inputs, finished='2026-01-01T00:00:00Z', status='passed'):
        self.put(f'evidence/{name}/manifest.json', json.dumps(dict(id=check, status=status, finished_at_utc=finished, inputs_sha256=inputs)))

    def of(self, *files):
        return {file: [row[:3] for row in rows] for file, rows in receipts_of.of(self.root, files).items()}

    def test_a_live_input_and_a_kept_copy_are_told_apart(self):
        self.put('evidence/copy/inputs/a.go.snapshot', 'older')
        self.receipt('live', 'P01-T001', {'a.go': sha('one'), 'b.go': sha('two')})
        self.receipt('copy', 'P01-T002', {'evidence/copy/inputs/a.go.snapshot': sha('older')})
        self.assertEqual(self.of('a.go', 'b.go', 'c.go'), {'a.go': [('P01-T001', 'live', True), ('P01-T002', 'copy', True)],
                                                          'b.go': [('P01-T001', 'live', True)], 'c.go': []})

    def test_any_changed_or_missing_input_puts_a_receipt_out_of_date(self):
        self.receipt('changed', 'P01-T001', {'a.go': sha('one'), 'b.go': sha('before')})
        self.receipt('missing', 'P01-T002', {'a.go': sha('one'), 'gone.go': sha('x')})
        self.assertEqual(self.of('a.go')['a.go'], [('P01-T001', 'live', False), ('P01-T002', 'live', False)])

    def test_the_receipt_of_the_ledger_counts_then_the_newest_passed_one(self):
        self.receipt('old', 'P01-T001', {'a.go': sha('one')})
        self.receipt('new', 'P01-T001', {'b.go': sha('two')}, finished='2026-02-01T00:00:00Z')
        self.receipt('failed', 'P01-T001', {'a.go': sha('one')}, finished='2026-03-01T00:00:00Z', status='failed')
        self.assertEqual((self.of('a.go')['a.go'], self.of('b.go')['b.go']), ([], [('P01-T001', 'live', True)]))
        self.put(receipts_of.LEDGER, json.dumps(dict(rows=[dict(scenario_id='P01-T001', verified_receipt='evidence/old/manifest.json')])))
        self.assertEqual((self.of('a.go')['a.go'], self.of('b.go')['b.go']), ([('P01-T001', 'live', True)], []))


if __name__ == '__main__':
    unittest.main()

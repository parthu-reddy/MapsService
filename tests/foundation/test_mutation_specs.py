"""Every committed planted-defect spec still applies. One snippet that matches nowhere, or twice, makes
scripts/testing/mutate.py refuse the run, so the defect is never planted; on 22 December 2026, 18 entries had gone
stale that way. Kept out of test_mutate.py, which mutate.json's defects run: this test fails on any file under mutation."""
import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def specs():
    found = {p for top in ('tests', 'internal', 'proxy') for pattern in ('mutations/*.json', '*_mutations.json')
             for p in (ROOT/top).rglob(pattern) if 'node_modules' not in p.parts}
    return sorted(found)


class MutationSpecs(unittest.TestCase):
    def test_every_old_text_occurs_exactly_once_in_its_file(self):
        self.assertGreater(len(specs()), 30, 'the specs were not found')
        texts, stale = {}, []
        for spec in specs():
            for entry in json.loads(spec.read_text()):
                path = ROOT/entry['file']
                if path not in texts:
                    texts[path] = path.read_text() if path.is_file() else ''
                count = texts[path].count(entry['old'])
                if count != 1:
                    stale.append(f"{spec.relative_to(ROOT)}: {entry['name']} matches {count} times in {entry['file']}")
        self.assertEqual(stale, [], '\n' + '\n'.join(stale))

    def test_every_planted_python_file_still_parses(self):
        """A file that does not parse fails every test that reads it, whatever the defect was meant to show. Matching part
        of a line that was indented later did that to deploy_skips_boot_check, and the syntax error counted as a catch."""
        broken, planted = [], 0
        for spec in specs():
            for entry in json.loads(spec.read_text()):
                path = ROOT/entry['file']
                text = path.read_text() if path.suffix == '.py' and path.is_file() else ''
                if text.count(entry['old']) != 1:
                    continue
                planted += 1
                try:
                    ast.parse(text.replace(entry['old'], entry['new']))
                except SyntaxError as error:
                    broken.append(f"{spec.relative_to(ROOT)}: {entry['name']}: {error.msg}, line {error.lineno}")
        self.assertGreater(planted, 100, 'the planted Python defects were not found')
        self.assertEqual(broken, [], '\n' + '\n'.join(broken))


if __name__ == '__main__':
    unittest.main()

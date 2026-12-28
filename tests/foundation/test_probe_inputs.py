from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
NAMED = re.compile(r"ROOT\s*/\s*'((?:cmd|internal|proxy|scripts|deploy|config)/[\w./-]+\.\w+)'")


class ProbeInputs(unittest.TestCase):
    def test_every_file_that_a_database_probe_hashes_exists(self):
        # They run by hand and hash their inputs first, so a moved file stops them long after the change that moved it.
        probes = [p for p in (ROOT/'scripts').rglob('*.py') if p.name.startswith('probe') or p.name == 'registry.py']
        named = {(str(p.relative_to(ROOT)), name) for p in probes for name in NAMED.findall(p.read_text())}
        self.assertGreater(len(named), 100)
        self.assertEqual(sorted(pair for pair in named if not (ROOT/pair[1]).exists()), [])


if __name__ == '__main__':
    unittest.main()

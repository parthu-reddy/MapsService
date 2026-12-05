"""The national search engine image, its built index and the release service's readiness check name one Nominatim
version. On 5 December 2026 the floating mediagis/nominatim:5.3 base moved to 5.3.3 while the index and the check were
5.3.2, and the release service refused to start on staging (search_engine_unavailable after 600 s)."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Base digests whose software_version was observed, with where it was observed.
OBSERVED = {
    'sha256:71ffe5c57d253a00a1f28dc7cd5397f5e352802f9ed56366d065a20f1b43eb3a': '5.3.2',  # live /status, 4 Dec 2026; USER_AGENT
}


class NationalSearchEngine(unittest.TestCase):
    def test_base_digest_config_and_release_check_agree(self):
        base = [line for line in (ROOT/'deploy/Dockerfile.search').read_text().splitlines() if line.startswith('FROM ')]
        self.assertEqual(len(base), 1)
        match = re.fullmatch(r'FROM docker\.io/mediagis/nominatim:[0-9.]+@(sha256:[0-9a-f]{64})', base[0])
        self.assertIsNotNone(match, 'the base is pinned by digest only, never a floating tag')
        self.assertIn(match.group(1), OBSERVED)
        version = OBSERVED[match.group(1)]
        config = json.loads((ROOT/'config/deploy/national-search.json').read_text())
        self.assertEqual(config['engine_version'], version)
        go = (ROOT/'internal/nationalrelease/geocoder.go').read_text()
        self.assertIn(f'const EngineVersion = "{version}"', go)


if __name__ == '__main__':
    unittest.main()

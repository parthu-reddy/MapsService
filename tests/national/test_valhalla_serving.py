"""Valhalla serving derivation: the Python writer and the Go release service (internal/countryrouting DeriveServing)
must produce the same document. Both are pinned by internal/countryrouting/testdata/valhalla-{native,serving}.json."""
import copy
import hashlib
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/national'))
import valhalla_serving  # noqa: E402

FIXTURES = ROOT/'internal/countryrouting/testdata'


class Derivation(unittest.TestCase):
    def setUp(self):
        self.native = json.loads((FIXTURES/'valhalla-native.json').read_text())

    def test_derivation_equals_the_fixture_the_go_service_is_tested_against(self):
        self.assertEqual(valhalla_serving.derive(self.native), json.loads((FIXTURES/'valhalla-serving.json').read_text()))

    def test_only_the_serving_overrides_differ_from_the_build_recipe(self):
        serving = valhalla_serving.derive(self.native)
        self.assertEqual(serving['mjolnir']['max_cache_size'], 1 << 28)
        self.assertIs(serving['mjolnir']['global_synchronized_cache'], False, 'a synchronized cache crashed 3.9.3 under concurrency')
        self.assertEqual(self.native['mjolnir']['max_cache_size'], 64 << 20)  # the build recipe keeps its cap
        stripped = copy.deepcopy(serving)
        for section, key in (('mjolnir', 'max_cache_size'), ('thor', 'clear_reserved_memory'),
                             *[('thor', f) for f in valhalla_serving.LABEL_FIELDS]):
            stripped[section][key] = self.native[section][key]
        stripped['service_limits']['status']['allow_verbose'] = self.native['service_limits']['status']['allow_verbose']
        self.assertEqual(serving['httpd']['service']['timeout_seconds'], 60, 'without a timeout the engine keeps every request it ever answered')
        stripped['httpd']['service']['timeout_seconds'] = self.native['httpd']['service']['timeout_seconds']
        self.assertEqual(stripped, self.native)

    def test_python_and_go_cache_constants_agree(self):
        go = (ROOT/'internal/countryrouting/country.go').read_text()
        match = re.search(r'^const ServingCacheBytes = 1 << (\d+)$', go, re.M)
        self.assertIsNotNone(match)
        self.assertEqual(1 << int(match.group(1)), valhalla_serving.SERVING_CACHE_BYTES)

    def test_python_and_go_timeout_constants_agree(self):
        go = (ROOT/'internal/countryrouting/country.go').read_text()
        match = re.search(r'^const ServingTimeoutSeconds = (\d+)$', go, re.M)
        self.assertIsNotNone(match)
        self.assertEqual(int(match.group(1)), valhalla_serving.SERVING_TIMEOUT_SECONDS)

    def test_a_recipe_the_release_service_would_refuse_is_refused(self):
        for mutate in (lambda d: d['mjolnir'].__setitem__('global_synchronized_cache', True),
                       lambda d: d['mjolnir'].pop('max_cache_size'),
                       lambda d: d.pop('mjolnir'),
                       lambda d: d.pop('httpd'),
                       lambda d: d['httpd']['service'].__setitem__('timeout_seconds', 5),
                       lambda d: d['thor'].__setitem__('clear_reserved_memory', True),
                       lambda d: d['thor'].pop('max_reserved_labels_count_astar')):
            doc = copy.deepcopy(self.native)
            mutate(doc)
            with self.assertRaises(valhalla_serving.ServingError):
                valhalla_serving.derive(doc)

    def test_write_is_idempotent_and_returns_the_written_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            graph, out = Path(folder)/'graph', Path(folder)/'runtime/valhalla-serving.json'
            graph.mkdir()
            (graph/'valhalla.json').write_text(json.dumps(self.native))
            digest = valhalla_serving.write(graph, out)
            self.assertEqual(digest, hashlib.sha256(out.read_bytes()).hexdigest())
            mtime = out.stat().st_mtime_ns
            self.assertEqual(valhalla_serving.write(graph, out), digest)
            self.assertEqual(out.stat().st_mtime_ns, mtime)


class PinnedServingFile(unittest.TestCase):
    def test_write_keeps_the_file_it_replaces_for_a_rollback(self):
        with tempfile.TemporaryDirectory() as folder:
            graph, out = Path(folder)/'graph', Path(folder)/'valhalla-serving.json'
            graph.mkdir()
            (graph/'valhalla.json').write_bytes((FIXTURES/'valhalla-native.json').read_bytes())
            out.write_text('earlier')
            valhalla_serving.write(graph, out)
            sha = hashlib.sha256(b'earlier').hexdigest()
            self.assertEqual(valhalla_serving.kept(sha, out).read_text(), 'earlier')

    def test_the_shipped_serving_file_is_the_derivation_of_the_pinned_graph(self):
        config = json.loads((ROOT/'config/deploy/national-services.json').read_text())['routing']
        graph, serving = ROOT/config['graph_directory'], ROOT/config['serving_file']
        if not (graph/'valhalla.json').exists() or not serving.exists():
            self.skipTest('the retained national graph is not on this machine')
        self.assertEqual(json.loads(serving.read_text()), valhalla_serving.derive(json.loads((graph/'valhalla.json').read_text())))
        self.assertEqual(hashlib.sha256(serving.read_bytes()).hexdigest(), config['serving_sha256'])


if __name__ == '__main__':
    unittest.main()

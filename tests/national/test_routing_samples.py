"""Source sample oracles use original OSM, independently of any graph or tile."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('routing_samples', ROOT/'scripts/national/routing_samples.py')
samples = importlib.util.module_from_spec(spec)
spec.loader.exec_module(samples)


class SourceSamples(unittest.TestCase):
    def fixture(self, private=False):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        text = '<osm version="0.6">'
        # Authored coordinates and source IDs are independent of REGIONS.
        centres = [(77.2, 28.62), (72.87, 19.07), (88.36, 22.57), (80.27, 13.08)]
        for i, (lon, lat) in enumerate(centres):
            text += f'<node id="{i*2+1}" lon="{lon}" lat="{lat}"><tag k="name" v="Authored cafe {i}"/><tag k="amenity" v="cafe"/></node><node id="{i*2+2}" lon="{lon+.002}" lat="{lat}"/>'
        for i in range(4):
            tags = '<tag k="highway" v="residential"/><tag k="name" v="Authored source road"/>'
            if private and i == 0:
                tags += '<tag k="access" v="private"/>'
            text += f'<way id="{9001+i}"><nd ref="{i*2+1}"/><nd ref="{i*2+2}"/>{tags}</way>'
        text += '</osm>'
        p = root/'source.osm'
        p.write_text(text)
        return p

    def test_original_ids_and_geometry_define_all_sixteen_oracles(self):
        source = self.fixture()
        handler = samples.Samples()
        with self.assertRaises(samples.SamplesReady):
            handler.apply_file(str(source), locations=False)
        corpus = handler.corpus(hashlib.sha256(source.read_bytes()).hexdigest())
        self.assertEqual(handler.node_count, 8)
        self.assertEqual(handler.way_count, 4)
        self.assertEqual(len(corpus['cases']), 16)
        self.assertEqual({row['osm_id'] for row in handler.search_canaries.values()}, {'1', '3', '5', '7'})
        self.assertEqual(handler.search_canaries['delhi']['query'], 'Authored cafe 0')
        self.assertEqual(handler.search_canaries['delhi']['lon'], 77.2)
        expected = {'delhi': '9001', 'mumbai': '9002', 'kolkata': '9003', 'chennai': '9004'}
        for region, way in expected.items():
            actual = [r for r in corpus['cases'] if r['id'].startswith(region+'_')]
            self.assertEqual({r['profile'] for r in actual}, {'auto', 'truck', 'bicycle', 'pedestrian'})
            self.assertTrue(all(r['expected_way_ids'] == [way] for r in actual))
            self.assertTrue(all(100 < r['min_metres'] < r['max_metres'] < 140 for r in actual))
        point = next(r for r in corpus['cases'] if r['id'] == 'delhi_auto')['locations'][0]
        self.assertAlmostEqual(point['lon'], 77.2004, places=9)
        self.assertEqual(point['lat'], 28.62)
        # The original-source success contract also owns CLI progress/early
        # termination receipts; no extra native import or country scan needed.
        out=source.parent/'cli-proof'
        command=[sys.executable,str(ROOT/'scripts/national/routing_samples.py'),
                 '--source',str(source),'--source-sha256',hashlib.sha256(source.read_bytes()).hexdigest(),
                 '--evidence',str(out)]
        completed=subprocess.run(command,text=True,capture_output=True,timeout=10)
        self.assertEqual(completed.returncode,0,completed.stdout+completed.stderr)
        proof=json.loads((out/'report.json').read_text())
        self.assertEqual(proof['cases'],16)
        self.assertFalse(proof['source_scan_complete'])
        self.assertEqual(proof['scan_stop_reason'],'all_public_sample_windows_satisfied')
        self.assertEqual(set(proof['selected_road_windows']),{'delhi','mumbai','kolkata','chennai'})
        self.assertTrue((out/'progress.json').is_file())
        self.assertFalse((out/'progress.tmp').exists())
        self.assertTrue(json.loads((out/'search-canaries.json').read_text())['complete_windows'])

    def test_missing_or_private_road_does_not_create_expected_success(self):
        handler = samples.Samples()
        with self.assertRaisesRegex(samples.Refusal, 'SOURCE_SAMPLES_MISSING'):
            handler.corpus('a'*64)
        handler.apply_file(str(self.fixture(private=True)), locations=False)
        self.assertEqual(set(handler.selected), {'mumbai', 'kolkata', 'chennai'})
        with self.assertRaisesRegex(samples.Refusal, 'SOURCE_SAMPLES_MISSING'):
            handler.corpus('a'*64)

    def test_window_node_budget_refuses_before_unbounded_retention(self):
        handler = samples.Samples()
        handler.nodes = dict.fromkeys(range(samples.MAX_NODES))
        class Location:
            lon, lat = 77.2, 28.62
            def valid(self): return True
        class Node:
            id, location = 900001, Location()
        with self.assertRaisesRegex(samples.Refusal, 'SAMPLE_NODE_LIMIT'):
            handler.node(Node())
        self.assertEqual(len(handler.nodes), 250000)


if __name__ == '__main__':
    unittest.main()

"""Native ID filtering retrieves original geometry independently of display."""
import copy
import importlib.util
from pathlib import Path
import unittest
import test_routing_samples as shared

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('indexed_samples',ROOT/'scripts/national/routing_samples_indexed.py')
indexed=importlib.util.module_from_spec(spec);spec.loader.exec_module(indexed)


class IndexedSamples(unittest.TestCase):
    def candidates(self):
        # Candidate IDs supply no coordinates/tags/route geometry. Independent
        # XML shared fixture owns the exact expected original nodes and names.
        return {'source_sha256':'a'*64,'regions':[
            {'region':name,'centre':list(indexed.REGIONS[name]),'way_ids':[str(9001+i)]}
            for i,name in enumerate(['delhi','mumbai','kolkata','chennai'])]}

    def test_native_id_filters_use_original_ways_nodes_and_metric_oracles(self):
        source=shared.SourceSamples.fixture(self)
        corpus,excerpts,ways,nodes=indexed.original_samples(source,self.candidates())
        self.assertEqual((ways,nodes,len(corpus['cases'])),(4,8,16))
        self.assertEqual(excerpts['delhi']['source_segment'],[[77.2,28.62],[77.202,28.62]])
        self.assertEqual(excerpts['chennai']['osm_way_id'],'9004')
        self.assertTrue(all(row['min_metres']>100 and row['max_metres']<140 for row in corpus['cases']))

    def test_missing_original_wrong_window_and_private_source_refuse(self):
        source=shared.SourceSamples.fixture(self)
        candidates=self.candidates();candidates['regions'][0]['way_ids']=['9999']
        with self.assertRaisesRegex(indexed.Refusal,'ORIGINAL_WAY_MISSING'):
            indexed.original_samples(source,candidates)
        candidates=self.candidates();candidates['regions'][0]['centre']=[0,0]
        with self.assertRaisesRegex(indexed.Refusal,'INVALID_CANDIDATE'):
            indexed.original_samples(source,candidates)
        source=shared.SourceSamples.fixture(self,private=True)
        with self.assertRaisesRegex(indexed.Refusal,'SOURCE_SAMPLES_MISSING'):
            indexed.original_samples(source,self.candidates())


if __name__=='__main__':unittest.main()

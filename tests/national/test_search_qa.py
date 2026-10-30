"""Original expectations remain distinct from native geocoder observations."""
import copy,importlib.util,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('search_qa',ROOT/'scripts/national/verify_search.py')
qa=importlib.util.module_from_spec(spec);spec.loader.exec_module(qa)

class SearchQA(unittest.TestCase):
    def corpus(self):
        return {'schema_version':1,'source_sha256':'a'*64,'cases':[{'osm_type':'node','osm_id':'9007199254740993','query':'Independent public place','lon':77.5,'lat':12.9}]}

    def test_exact_source_identity_name_and_point_reject_native_substitution(self):
        case=qa.corpus_cases(self.corpus())[0]
        row={'osm_type':'node','osm_id':9007199254740993,'name':case['query'],'lon':'77.5','lat':'12.9'}
        self.assertTrue(qa.matches(row,case))
        for key,value in [('osm_id',9007199254740992),('osm_id','9007199254740993'),('osm_type','relation'),('name','Other place'),('lon','77.5001'),('lat','NaN')]:
            bad=dict(row);bad[key]=value;self.assertFalse(qa.matches(bad,case))

    def test_duplicate_sources_malformed_points_and_geometryless_expectations_refuse(self):
        for change in [lambda d:d['cases'].append(copy.deepcopy(d['cases'][0])),lambda d:d['cases'][0].update(osm_id='01'),lambda d:d['cases'][0].update(osm_id='9223372036854775808'),lambda d:d['cases'][0].update(lon=float('nan')),lambda d:d['cases'][0].update(lat=91),lambda d:d['cases'][0].update(query='\x00private'),lambda d:d['cases'][0].update(osm_type='way'),lambda d:d.update(source_sha256='bad')]:
            doc=self.corpus();change(doc)
            with self.assertRaises(qa.Refusal):qa.corpus_cases(doc)

if __name__=='__main__':unittest.main()

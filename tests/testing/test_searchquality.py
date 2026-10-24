from pathlib import Path
import copy
import importlib.util
import json
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('search_quality', ROOT/'scripts/searchquality/evaluate.py')
quality = importlib.util.module_from_spec(spec)
spec.loader.exec_module(quality)


class SearchQualityTests(unittest.TestCase):
    def test_native_osm_fixture_order_and_corpus_source_hash(self):
        raw=(ROOT/'tests/fixtures/discovery/quality.osm').read_bytes()
        keys=[({'node':0,'way':1,'relation':2}[e.tag],int(e.attrib['id'])) for e in ET.fromstring(raw)]
        self.assertEqual(keys,sorted(keys))
        self.assertEqual(len(keys),len(set(keys)))
        self.assertEqual(quality.digest(raw),self.corpus['source_sha256'])

    def setUp(self):
        self.corpus = json.loads((ROOT/'tests/fixtures/discovery/english-corpus.json').read_bytes())

    def observation(self, corpus=None):
        corpus = corpus or self.corpus
        rows = []
        for c in corpus['cases']:
            e = c['expected']
            if c['kind'] in ['name', 'address', 'typo']:
                body = dict(features=[dict(id=x) for x in e['relevant_ids']])
            elif c['kind'] == 'pin':
                body = dict(kind='pin', postal=dict(postal_code=e['postal_code'], state=e['state']))
            elif c['kind'] == 'coordinate':
                body = dict(kind='coordinate', location=e['location'])
            else:
                body = dict(error=dict(code=e['error'])) if 'error' in e else dict(features=[])
            rows.append(dict(id=c['id'], status=e.get('status', 200), body=body))
        raw = json.dumps(corpus).encode()
        return raw, dict(corpus_sha256=quality.digest(raw), source_sha256=corpus['source_sha256'], index_release='sha256:'+'a'*64, variants=dict(native=copy.deepcopy(rows), english=copy.deepcopy(rows)))

    def test_fixture_pass_never_admits_sources_or_review(self):
        raw, observed = self.observation()
        report = quality.evaluate(raw, json.dumps(observed).encode())
        self.assertEqual(report['quality_status'], 'passed')
        self.assertEqual(report['full_acceptance']['status'], 'blocked')
        self.assertEqual(report['full_acceptance']['independent_judgments_declared'], 0)

    def test_hand_computed_rank_and_set_recall_at_five(self):
        c = next(c for c in self.corpus['cases'] if c['id'] == 'south-ambiguous')
        r = quality.score(c, dict(id=c['id'], status=200, body=dict(features=[dict(id='osm:node:9'), dict(id='osm:node:601')]+[dict(id='osm:node:'+str(i)) for i in [10,11,12,602]])))
        self.assertEqual(r['reciprocal_rank'], .5)
        self.assertEqual(r['recall'], .5)  # second relevant identity is rank six

    def test_weak_geography_cannot_hide_in_aggregate(self):
        raw, observed = self.observation()
        row = next(r for r in observed['variants']['english'] if r['id'] == 'north-delete')
        row['body']['features'] = []
        report = quality.evaluate(raw, json.dumps(observed).encode())
        north = report['variants']['english']['splits']['acceptance']['northern-fixture/en']
        self.assertEqual(north['metrics']['typo_recall_at_5']['value'], .5)
        self.assertEqual(north['status'], 'failed')
        self.assertEqual(report['quality_status'], 'failed')

    def test_missing_declared_stratum_is_blocked(self):
        self.corpus['required_strata'].append(dict(geography='missing-fixture', language='en'))
        raw, observed = self.observation()
        r = quality.evaluate(raw, json.dumps(observed).encode())
        self.assertEqual(r['variants']['english']['splits']['acceptance']['missing-fixture/en']['status'], 'blocked')
        self.assertEqual(r['quality_status'], 'failed')

    def test_dispatch_checks_canonical_location_and_pin_state(self):
        for id in ['south-coord', 'south-pin']:
            c = next(c for c in self.corpus['cases'] if c['id'] == id)
            body = dict(kind=c['kind'], location=dict(lon=12.98, lat=77.6), postal=dict(postal_code='12345', state='GEOMETRY_UNAVAILABLE'))
            self.assertFalse(quality.score(c, dict(id=id, status=200, body=body))['exact'])

    def test_outage_is_operational_failure_not_successful_empty_result(self):
        raw, observed = self.observation()
        row = next(r for r in observed['variants']['english'] if r['id'] == 'south-unknown')
        row.update(status=503, body=dict(error=dict(code='SEARCH_UNAVAILABLE')))
        r = quality.evaluate(raw, json.dumps(observed).encode())
        self.assertEqual(r['variants']['english']['splits']['acceptance']['southern-fixture/en']['operational_failures'], 1)
        self.assertEqual(r['quality_status'], 'failed')

    def test_query_padding_splits_and_invalid_typo_rejected(self):
        for mutate in [lambda d: d['cases'].append({**d['cases'][0], 'id':'padding', 'split':'development'}), lambda d: next(c for c in d['cases'] if c['kind']=='typo').update(canonical_query='unrelated')]:
            corpus = copy.deepcopy(self.corpus); mutate(corpus)
            with self.assertRaises(ValueError): quality.validate(corpus)

    def test_observation_identity_and_context_drift_rejected(self):
        raw, observed = self.observation()
        for mutate in [lambda d:d.update(source_sha256='b'*64), lambda d:d.update(corpus_sha256='b'*64), lambda d:d['variants']['english'].pop(), lambda d:d['variants']['english'].append(d['variants']['english'][0])]:
            broken=copy.deepcopy(observed); mutate(broken)
            with self.assertRaises(ValueError): quality.evaluate(raw,json.dumps(broken).encode())

    def test_duplicate_result_ids_do_not_inflate_recall(self):
        c=next(c for c in self.corpus['cases'] if c['kind']=='name')
        row=dict(id=c['id'],status=200,body=dict(features=[dict(id=c['expected']['relevant_ids'][0])]*2))
        with self.assertRaises(ValueError):quality.score(c,row)

    def test_independent_edit_oracle_and_reviewer_checks(self):
        self.assertEqual(quality.distance('library','libary'),1)
        self.assertEqual(quality.distance('library','librayr'),2)
        c=self.corpus['cases'][0]
        c['review']=dict(status='independently_judged',author='same',reviewer='same',judgment_sha256='a'*64)
        with self.assertRaises(ValueError):quality.validate(self.corpus)

    def test_non_english_relevance_remains_parked(self):
        self.corpus['languages'].append('hi')
        with self.assertRaises(ValueError):quality.validate(self.corpus)

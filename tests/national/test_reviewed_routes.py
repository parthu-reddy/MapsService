"""Reviewed-corpus refusal contracts; generated data is never India acceptance."""
from pathlib import Path
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'scripts/national'), str(ROOT/'tests/contract')]
import reviewed_routes as qa
import test_source_intake as source_tests


class ReviewedRoutes(unittest.TestCase):
    def setUp(self):
        # Existing source-intake helper provides deliberately authored contract
        # bytes/reviews in a disposable root, not an actual approved publisher.
        self.source_helper = source_tests.SourceIntakeTests('test_02_missing_required_provenance_blocks_by_field')
        self.source_helper.setUp()
        self.addCleanup(self.source_helper.tearDown)
        self.root = self.source_helper.root.resolve()
        self.manifest = self.source_helper.reviewed()
        self.source = self.manifest['sha256']; self.graph = 'b' * 64
        self.source_path = self.root/'source-manifest.json'
        self.write(self.source_path, self.manifest)
        self.reference = self.root/'source-expectations.json'
        self.write(self.reference, {'scope': 'Authored unit-test oracles, not actual-source evidence'})
        cases = []
        strata = sorted(qa.STRATA); profiles = sorted(qa.legacy.PROFILES)
        workloads = sorted(qa.WORKLOADS)
        for i in range(200):
            workload = workloads[(i // 4) % 4]
            unreachable = workload == 'unreachable'
            cases.append({'id': 'authored_'+str(i), 'profile': profiles[i % 4],
                          'stratum': strata[(i // 16) % 6], 'workload': workload,
                          'locations': [{'lon': 77+i/10000, 'lat': 13},
                                        {'lon': 77+i/10000, 'lat': 13.001}],
                          'expected_no_route': unreachable,
                          'expected_way_ids': [] if unreachable else ['9001'],
                          'min_metres': None if unreachable else 100,
                          'max_metres': None if unreachable else 120,
                          'reference': self.ref(self.reference)})
        self.data = {'schema_version': 1, 'scope': 'independently_reviewed_india_routes',
                     'synthetic': False, 'source_sha256': self.source,
                     'graph_manifest_sha256': self.graph, 'source_manifest': self.ref(self.source_path),
                     'review': {}, 'budgets': {'max_case_ms': 1000, 'p95_route_ms': 500,
                                              'max_memory_bytes': 536870912, 'max_run_seconds': 60},
                     'cases': cases}
        self.review = {'status': 'approved_independent_expectations', 'source_sha256': self.source,
                       'graph_manifest_sha256': self.graph, 'case_set_sha256': qa.commitment(cases),
                       'reviewer': 'Authored contract reviewer, no real source approval',
                       'method': 'independent_source_reference_review',
                       'expectations_fixed_before_candidate_run': True,
                       'reviewed_at_utc': '2026-01-01T00:00:00Z', 'adopted_budgets': self.data['budgets']}
        self.review_path = self.root/'independent-review.json'; self.refresh_review()
        self.path = self.root/'corpus.json'

    def write(self, path, value):
        path.write_text(json.dumps(value))

    def ref(self, path):
        return {'path': str(path.relative_to(self.root)), 'sha256': qa.legacy.sha(path)}

    def refresh_review(self):
        self.write(self.review_path, self.review)
        self.data['review'] = self.ref(self.review_path)

    def load(self, data=None):
        self.write(self.path, data or self.data)
        return qa.load_reviewed(self.root, self.path, qa.legacy.sha(self.path), self.source, self.graph)

    def test_200_case_contract_pins_source_terms_review_and_case_references(self):
        data, closure = self.load()
        self.assertEqual(len(data['cases']), 200)
        self.assertEqual(set(c['stratum'] for c in data['cases']), qa.STRATA)
        self.assertIn(str(self.root/self.manifest['original_object_uri']), closure)
        self.assertIn(str(self.root/self.manifest['licence_original_object_uri']), closure)
        self.assertIn(str(self.root/'review.json'), closure)
        self.assertFalse(any(self.root.glob('report.json')))

    def test_old_canaries_counts_duplicates_and_missing_strata_cannot_pass(self):
        mutations = [lambda d: d.update(scope='public_source_samples'),
                     lambda d: d.update(synthetic=True),
                     lambda d: d.update(cases=d['cases'][:199]),
                     lambda d: d.update(cases=d['cases']+[copy.deepcopy(d['cases'][0])]),
                     lambda d: [c.update(stratum='metro') for c in d['cases']],
                     lambda d: [c.update(profile='auto') for c in d['cases']],
                     lambda d: d['cases'][1].update(locations=d['cases'][0]['locations'], profile=d['cases'][0]['profile'])]
        for mutate in mutations:
            data = copy.deepcopy(self.data); mutate(data)
            with self.assertRaises(qa.legacy.Refusal): self.load(data)

    def test_candidate_derived_changed_and_missing_review_is_rejected(self):
        for change in [{'method': 'candidate_output'}, {'reviewer': ''},
                       {'expectations_fixed_before_candidate_run': False},
                       {'reviewed_at_utc': '2099-01-01T00:00:00Z'},
                       {'case_set_sha256': 'f'*64}, {'adopted_budgets': {}}]:
            old = copy.deepcopy(self.review); self.review.update(change); self.refresh_review()
            with self.assertRaises(qa.legacy.Refusal): self.load()
            self.review = old; self.refresh_review()
        self.reference.write_text('changed source reference')
        with self.assertRaisesRegex(qa.legacy.Refusal, 'REFERENCE_CHANGED'): self.load()

    def test_unadmitted_source_or_graph_and_changed_permissions_fail_closed(self):
        data = copy.deepcopy(self.data); data['graph_manifest_sha256'] = 'e'*64
        with self.assertRaisesRegex(qa.legacy.Refusal, 'REVIEWED_SOURCE_OR_GRAPH_MISMATCH'): self.load(data)
        self.manifest['permission_gate'] = 'pending'; self.write(self.source_path, self.manifest)
        self.data['source_manifest'] = self.ref(self.source_path)
        with self.assertRaisesRegex(qa.legacy.Refusal, 'ACTUAL_SOURCE_ADMISSION_REQUIRED'): self.load()

    def test_no_route_is_only_http400_integer442_and_metrics_include_all_latencies(self):
        self.assertEqual(qa.classify(400, {'error_code': 442}), 'no_route')
        for status, body in [(500, {'error_code': 442}), (400, {'error_code': 443}),
                             (400, {'error_code': '442'}), (400, {}), (200, {'error_code': 442})]:
            self.assertEqual(qa.classify(status, body), 'engine_error')
        self.assertEqual(qa.classify(200, {'trip': {}}), 'route')
        self.assertEqual(qa.percentiles([100, 1, 2, 3]), {'50': 2, '95': 100, '99': 100})
        self.assertEqual(qa.percentiles([]), {'50': None, '95': None, '99': None})
        compile(qa.NATIVE, 'reviewed_native_client', 'exec')

    def test_original_limits_and_safe_reference_paths_are_preserved(self):
        data = copy.deepcopy(self.data); data['budgets']['max_memory_bytes'] += 1
        with self.assertRaisesRegex(qa.legacy.Refusal, 'INVALID_OR_UNBOUNDED_BUDGET'): self.load(data)
        data = copy.deepcopy(self.data); data['cases'][0]['reference']['path'] = '../outside'
        with self.assertRaisesRegex(qa.legacy.Refusal, 'UNSAFE_REFERENCE'): self.load(data)
        data = copy.deepcopy(self.data); data['cases'][0]['locations'][0]['lat'] = True
        with self.assertRaisesRegex(qa.legacy.Refusal, 'INVALID_CASE_POINTS'): self.load(data)

    def source_reference_fixture(self):
        cases = [{key:value for key,value in row.items() if key in
                  {'id','profile','locations','expected_way_ids','min_metres','max_metres'}}
                 for row in self.data['cases']]
        for row in cases:
            row.update(expected_way_ids=['9001'],min_metres=100,max_metres=120)
        excerpts = {}
        for i,row in enumerate(cases):
            way = str(9001+i); row['expected_way_ids'] = [way]
            excerpts[way] = dict(region=sorted(qa.STRATA)[i%6],node_ids=[str(2*i+1),str(2*i+2)],
                                 segment=[[p['lon'],p['lat']] for p in row['locations']])
        self.write(self.root/'source-excerpts.json',excerpts)
        shards=[]
        for i in range(0,len(cases),16):
            path=self.root/('shard-'+str(i)+'.json')
            self.write(path,dict(schema_version=1,scope='public_source_samples',
                source_sha256=self.source,cases=cases[i:i+16]))
            shards.append(self.ref(path))
        expectations=dict(status='source_expectations_fixed_before_native_run',
            source_sha256=self.source,source_admitted=False,current_road_law_certified=False,
            full_workload_coverage=False,reviewed_at_utc='2026-01-01T00:00:00Z',
            cases=[dict(case=case,stratum=sorted(qa.STRATA)[i%6],source_way_id=case['expected_way_ids'][0],
                        source_node_ids=excerpts[case['expected_way_ids'][0]]['node_ids'],
                        segment_fractions=[0,1],expected_source_direction='forward')
                   for i,case in enumerate(cases)])
        self.write(self.root/'source-expectations.json',expectations)
        report=dict(status='passed_stratified_source_reference_preparation',
            source_sha256=self.source,source_admitted=False,original_P09_T030_complete=False,
            inputs_sha256={str(self.source_path.relative_to(self.root)):qa.legacy.sha(self.source_path)},
            artifacts_sha256={p.name:qa.legacy.sha(p) for p in [
                self.root/'source-expectations.json',self.root/'source-excerpts.json',
                *[self.root/r['path'] for r in shards]]})
        self.write(self.root/'preparation.json',report)
        path=self.root/'source-index.json'
        self.write(path,dict(schema_version=1,scope='stratified_source_reference_engineering',
            source_sha256=self.source,source_admitted=False,original_P09_T030_complete=False,
            shards=shards,preparation_report='preparation.json'))
        return path

    def test_source_reference_intake_cannot_become_reviewed_acceptance(self):
        path=self.source_reference_fixture()
        data,closure=qa.load_source_references(self.root,path,qa.legacy.sha(path),self.source)
        self.assertEqual(len(data['cases']),200)
        self.assertEqual(data['scope'],'stratified_source_reference_engineering')
        self.assertIn(str(self.root/'source-expectations.json'),closure)
        with self.assertRaises(qa.legacy.Refusal):
            qa.load_reviewed(self.root,path,qa.legacy.sha(path),self.source,self.graph)

    def test_source_reference_intake_rejects_relabelled_and_changed_evidence(self):
        path=self.source_reference_fixture()
        index=json.loads(path.read_text());index['original_P09_T030_complete']=True
        self.write(path,index)
        with self.assertRaisesRegex(qa.legacy.Refusal,'INVALID_SOURCE_REFERENCE_INDEX'):
            qa.load_source_references(self.root,path,qa.legacy.sha(path),self.source)
        path=self.source_reference_fixture()
        (self.root/'source-expectations.json').write_text('candidate answers changed')
        with self.assertRaisesRegex(qa.legacy.Refusal,'REFERENCE_CHANGED'):
            qa.load_source_references(self.root,path,qa.legacy.sha(path),self.source)

    def test_source_segment_checks_interior_direction_and_finite_geometry(self):
        # Equatorial coordinates give an independent, easily checked metre scale.
        segment = [[0, 0], [.01, 0]]
        points = [{'lon': .002, 'lat': 0}, {'lon': .008, 'lat': 0}]
        for geometry, requested in [([ [.002, 0], [.005, 0], [.008, 0] ], points),
                                    ([ [.008, 0], [.005, 0], [.002, 0] ], points[::-1])]:
            result = qa.source_alignment(geometry, segment, requested)
            self.assertLess(result['max_source_error_m'], .000001)
            self.assertLess(result['max_backtrack_m'], .000001)
        # The endpoints and way IDs can be right while the interior is wrong.
        for geometry in [[[.002, 0], [.005, .0001], [.008, 0]],
                         [[.002, 0], [.007, 0], [.003, 0], [.008, 0]],
                         [[.002, 0], [.001, 0], [.008, 0]],
                         [[.0021, 0], [.008, 0]]]:
            with self.assertRaisesRegex(RuntimeError, 'SOURCE_PATH_MISMATCH'):
                qa.source_alignment(geometry, segment, points)
        for geometry in [[[.002, 0], [float('nan'), 0], [.008, 0]],
                         [[.002, 0], [False, 0], [.008, 0]],
                         [[.002, 0]], [[.002, 0], [.008]]]:
            with self.assertRaisesRegex(RuntimeError, 'SOURCE_PATH_INVALID'):
                qa.source_alignment(geometry, segment, points)
        with self.assertRaisesRegex(RuntimeError, 'SOURCE_PATH_INVALID'):
            qa.source_alignment([[0, 0], [.001, 0]], [[0, 0], [0, 0]], points)

    def test_source_reference_alignment_pins_original_segments_before_execution(self):
        path = self.source_reference_fixture()
        data, closure = qa.load_source_references(self.root,path,qa.legacy.sha(path),self.source)
        self.assertEqual(len(data['source_segments']), 200)
        self.assertEqual(data['source_segments'][data['cases'][0]['id']],
                         [[77, 13], [77, 13.001]])
        self.assertIn(str(self.root/'source-excerpts.json'), closure)
        report_path = self.root/'preparation.json'
        report = json.loads(report_path.read_text())
        del report['artifacts_sha256']['source-excerpts.json']
        self.write(report_path, report)
        with self.assertRaisesRegex(qa.legacy.Refusal, 'SOURCE_EXPECTATIONS_REQUIRED'):
            qa.load_source_references(self.root,path,qa.legacy.sha(path),self.source)
        path = self.source_reference_fixture()
        excerpts = json.loads((self.root/'source-excerpts.json').read_text())
        excerpts['9001']['segment'][1][0] += .001
        self.write(self.root/'source-excerpts.json', excerpts)
        report = json.loads(report_path.read_text())
        report['artifacts_sha256']['source-excerpts.json'] = qa.legacy.sha(self.root/'source-excerpts.json')
        self.write(report_path, report)
        with self.assertRaisesRegex(qa.legacy.Refusal, 'SOURCE_EXPECTATIONS_REQUIRED'):
            qa.load_source_references(self.root,path,qa.legacy.sha(path),self.source)

    def test_parent_requires_bounded_native_source_alignment_evidence(self):
        metric = dict(max_source_error_m=.25,max_backtrack_m=0,max_endpoint_error_m=.1)
        self.assertEqual(qa.alignment_summary([dict(source_alignment=metric)]),
                         dict(cases_checked=1,**metric))
        for metrics in [None, {}, dict(metric, max_source_error_m=float('nan')),
                        dict(metric, max_source_error_m=True), dict(metric, max_backtrack_m=-1),
                        dict(metric, max_endpoint_error_m=2.01), dict(metric, unknown=0)]:
            with self.assertRaisesRegex(qa.legacy.Refusal, 'SOURCE_PATH_EVIDENCE_REQUIRED'):
                qa.alignment_summary([dict(source_alignment=metric), dict(source_alignment=metrics)])
        with self.assertRaisesRegex(qa.legacy.Refusal, 'SOURCE_PATH_EVIDENCE_REQUIRED'):
            qa.alignment_summary([])

    def test_cleanup_requires_current_owner_or_proven_absence_and_never_hides_daemon_failure(self):
        name = 'maps-routing-qa-authored'
        def execute(replies):
            calls = []
            def call(argv, **kwargs):
                calls.append(argv)
                code, output = replies.pop(0)
                return SimpleNamespace(returncode=code, stdout=output)
            return call, calls
        call, calls = execute([(0, name), (0, '')])
        self.assertEqual(qa.cleanup_owned(name, call), 'removed_or_absent')
        self.assertEqual(calls[-1], ['docker', 'rm', '--force', name])
        call, calls = execute([(0, 'different-owner')])
        with self.assertRaisesRegex(qa.legacy.Refusal, 'OWNERSHIP_CHANGED'):
            qa.cleanup_owned(name, call)
        self.assertEqual(len(calls), 1)
        for replies, accepted in [([(1, ''), (0, '')], True),
                                  ([(1, ''), (1, '')], False),
                                  ([(1, ''), (0, name)], False)]:
            call, calls = execute(replies)
            if accepted:
                self.assertEqual(qa.cleanup_owned(name, call), 'removed_or_absent')
            else:
                with self.assertRaisesRegex(qa.legacy.Refusal, 'OWNED_CLEANUP_UNVERIFIED'):
                    qa.cleanup_owned(name, call)
            self.assertFalse(any(argv[1] == 'rm' for argv in calls))


if __name__ == '__main__':
    unittest.main()

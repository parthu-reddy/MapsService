from __future__ import annotations
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import (ContractError, classify_relation, coverage_decision,
    eligible_routing_control, evidence_errors, graph_errors, lessons_allowed,
    limit_error, load_contracts, permission_decision, resume_checkpoint,
    source_gate, validate_bundle, validate_metadata)


class Phase0Contracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.bundle=load_contracts(ROOT)

    def test_P00_T001_traceability_and_injected_omission(self):
        self.assertEqual(validate_bundle(ROOT,self.bundle),[])
        broken=copy.deepcopy(self.bundle)
        broken['requirements']['requested_features']=[r for r in broken['requirements']['requested_features'] if r['id']!='U51']
        errors=validate_bundle(ROOT,broken)
        self.assertTrue(any('U01–U52' in error for error in errors))
        self.assertTrue(any('U51' in error for error in errors))
        self.assertIn('U52',{r['id'] for r in self.bundle['requirements']['requested_features']})
        self._assert_explicit_physical_exclusion_preserves_active_procedure_guard()

    def _assert_explicit_physical_exclusion_preserves_active_procedure_guard(self):
        import importlib.util
        spec=importlib.util.spec_from_file_location('main_plan_validation',ROOT/'phased-plan/tools/validate_plan.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        cases={c['id']:c for name in tracker['scenario_catalogues'] for c in json.loads((ROOT/'docs/implementation-plan'/name).read_text())['cases']}
        text=(ROOT/'phased-plan/06_IntegrationAndAcceptance/OG28_PerformanceAndCapacity/validation.md').read_text()
        physical=cases['P14-T015'];active=cases['P14-T001']
        self.assertTrue(module.primary_procedure_matches(physical,text,tracker))
        self.assertTrue(module.primary_procedure_matches(active,text,tracker))
        for marker in ['excluded from active plan and acceptance','no pass claimed','../../../docs/testing/PHYSICAL-DEVICE-FINAL-CHECKLIST.md']:
            self.assertFalse(module.primary_procedure_matches(physical,text.replace(marker,''),tracker))
        unapproved=copy.deepcopy(tracker);unapproved['acceptance_scope_overrides']['excluded_scenarios']['P14-T001']='unapproved skip'
        self.assertFalse(module.primary_procedure_matches(active,text,unapproved))
        self.assertFalse(module.primary_procedure_matches(active,text.replace(active['expected'][0],''),tracker))
        absent=copy.deepcopy(tracker);absent.pop('acceptance_scope_overrides')
        self.assertFalse(module.primary_procedure_matches(physical,text,absent))

    def test_P00_T002_permission_actor_operation_matrix(self):
        private={'owner_id':'a','visibility':'private','publication':'draft','grants':{}}
        public={**private,'visibility':'public','publication':'published'}
        actors={
            'anonymous':{},'viewer':{'id':'v','verified':True,'role':'viewer'},
            'unapproved':{'id':'u','verified':True,'role':'unapproved'},
            'editor_owner':{'id':'a','verified':True,'role':'editor','approved':True},
            'editor_other':{'id':'b','verified':True,'role':'editor','approved':True},
            'publisher_other':{'id':'p','verified':True,'role':'publisher','approved':True},
            'publisher_owner':{'id':'a','verified':True,'role':'publisher','approved':True},
            'operator':{'id':'o','verified':True,'role':'operator'},
            'revoked':{'id':'a','verified':True,'role':'publisher','approved':True,'revoked':True},
        }
        # Independent expected rows: read public, create, read private, edit,
        # export private, publish, grant, revoke. Every operation is reviewed.
        expected={
            'anonymous':[1,0,0,0,0,0,0,0], 'viewer':[1,0,0,0,0,0,0,0],
            'unapproved':[1,0,0,0,0,0,0,0], 'editor_owner':[1,1,1,1,1,0,1,1],
            'editor_other':[1,1,0,0,0,0,0,0], 'publisher_other':[1,1,0,0,0,0,0,0],
            'publisher_owner':[1,1,1,1,1,1,1,1], 'operator':[1,0,0,0,0,0,0,0],
            'revoked':[0,0,0,0,0,0,0,0],
        }
        operations=['read','create','read','edit','export','publish','grant','revoke']
        for name,actor in actors.items():
            with self.subTest(actor=name):
                actual=[permission_decision(actor,op,public if i==0 else private) for i,op in enumerate(operations)]
                self.assertEqual(actual,[bool(x) for x in expected[name]])
        shared={**private,'grants':{'b':['read','edit','export'],'p':['read','publish']}}
        self.assertTrue(permission_decision(actors['editor_other'],'edit',shared))
        self.assertFalse(permission_decision(actors['editor_other'],'publish',shared))
        self.assertTrue(permission_decision(actors['publisher_other'],'publish',shared))
        self.assertFalse(permission_decision(actors['publisher_other'],'grant',shared))
        self.assertTrue(permission_decision(actors['operator'],'approve_editor'))
        self.assertFalse(permission_decision({'id':'a','verified':False,'role':'editor','approved':True},'create'))
        self.assertFalse(permission_decision({'id':'a','verified':True,'role':'editor','approved':'true'},'create'))

    @staticmethod
    def record(attributes,kind='road_section'):
        return json.dumps({'subject_kind':kind,'subject_id':'subject-1','subject_revision':'rev-1','attributes':attributes},ensure_ascii=False,separators=(',',':'))

    def test_P00_T003_generic_metadata_and_subject_scopes(self):
        records=[{'inspection':{'condition':'needs review'}},{'wheelchair_accessible':True},
                 {'local_name':'ಬೆಂಗಳೂರು','nested':{'values':[None,False,0,'']}},
                 {'arbitrary_field':'ordinary value','__proto__':'inert data'}]
        for kind in ['road_section','saved_route','custom_area']:
            for attributes in records:
                with self.subTest(kind=kind,fields=list(attributes)):
                    parsed=validate_metadata(self.record(attributes,kind),self.bundle)
                    self.assertEqual(parsed['attributes'],attributes)
                    self.assertNotIn('contractor',parsed['attributes'])
        with self.assertRaises(ContractError):validate_metadata('{"attributes":{}}',self.bundle)

    def test_P00_T004_descriptive_metadata_is_not_engine_control(self):
        descriptive={'avoid_road':True,'cost_factor':0,'record_type':'routing_control','kind':'road_preference'}
        validate_metadata(self.record(descriptive),self.bundle)
        self.assertFalse(eligible_routing_control({'record_type':'metadata','attributes':descriptive},authorised=True,compatible=True,effective=True,bundle=self.bundle))
        typed={'record_type':'routing_control','kind':'road_preference','approval':'approved'}
        self.assertTrue(eligible_routing_control(typed,authorised=True,compatible=True,effective=True,bundle=self.bundle))
        for denied in ['authorised','compatible','effective']:
            values={'authorised':True,'compatible':True,'effective':True};values[denied]=False
            self.assertFalse(eligible_routing_control(typed,bundle=self.bundle,**values))
        self.assertFalse(eligible_routing_control({**typed,'kind':'arbitrary_script'},authorised=True,compatible=True,effective=True,bundle=self.bundle))
        self.assertFalse(eligible_routing_control({**typed,'approval':'pending'},authorised=True,compatible=True,effective=True,bundle=self.bundle))

    def test_P00_T005_edge_corner_and_exact_positive_gap(self):
        fixtures=json.loads((ROOT/'tests/fixtures/contracts/geospatial-decisions.json').read_text())['cases']
        for fixture in fixtures[:3]:
            with self.subTest(fixture=fixture['id']):
                self.assertEqual(classify_relation(fixture['facts']),fixture['expected'])
        base={'common_line_m':0,'gap_m':0.00000001,'point_contact':False,'interior_overlap':False}
        self.assertEqual(classify_relation(base),'PROXIMITY_DIAGNOSTIC')
        self.assertEqual(classify_relation({**base,'gap_m':3.000001}),'DISJOINT')
        self.assertEqual(classify_relation({**base,'gap_m':0,'common_line_m':0.000000001}),'EDGE_NEIGHBOUR')
        policy=self.bundle['geospatial']
        self.assertFalse(policy['corner_is_default_neighbour']);self.assertFalse(policy['positive_gap_is_default_neighbour'])
        self.assertFalse(policy['canonical_geometry_may_be_simplified_for_adjacency'])

    def test_P00_T006_overlap_containment_identical_precede_touch(self):
        fixtures=json.loads((ROOT/'tests/fixtures/contracts/geospatial-decisions.json').read_text())['cases']
        for fixture in fixtures[3:]:
            with self.subTest(fixture=fixture['id']):
                self.assertEqual(classify_relation(fixture['facts']),fixture['expected'])
                self.assertNotEqual(classify_relation(fixture['facts']),'EDGE_NEIGHBOUR')
        self.assertFalse(self.bundle['geospatial']['silent_repair'])

    def test_P00_T007_covers_ambiguity_hole_and_partial_area(self):
        # covered=True represents independently supplied covers predicates;
        # P07 will compute them with actual canonical PostGIS geometry.
        self.assertEqual(self.bundle['geospatial']['coverage_point_predicate'],'covers')
        boundary=coverage_decision(covered=True,matches=['560001','560002','560001'])
        self.assertEqual(boundary,{'code':'AMBIGUOUS_MATCH','clip':False,'matches':['560001','560002']})
        self.assertEqual(coverage_decision(covered=False,matches=[])['code'],'OUT_OF_COVERAGE')
        partial=coverage_decision(covered=True,matches=['560001'],whole_area_covered=False)
        self.assertEqual(partial['code'],'OUT_OF_COVERAGE');self.assertFalse(partial['clip'])

    def test_P00_T008_measurement_operands_and_source_stretch(self):
        targets={r['id']:r for r in self.bundle['workloads']['latency_targets']}
        self.assertEqual({k:targets[k]['source_stretch_ms'] for k in ['immutable_tile_hit','dynamic_public_mvt','postal_neighbours','short_route']},
                         {'immutable_tile_hit':10,'dynamic_public_mvt':50,'postal_neighbours':5,'short_route':100})
        broken=copy.deepcopy(self.bundle);broken['workloads']['latency_targets'][0].pop('measurement_boundary')
        self.assertTrue(any('measurement operands' in e for e in validate_bundle(ROOT,broken)))
        self.assertEqual(sum(self.bundle['workloads']['source_smoke_rps'].values()),500)
        self.assertEqual(sum(self.bundle['workloads']['dynamic_mix_percent'].values()),100)
        self.assertEqual(self.bundle['workloads']['capacity_status'],'not_rated')

    def test_P00_T009_future_activation_cannot_pass_as_core(self):
        future=self.bundle['requirements']['future_capabilities']
        for name in ['country_expansion','satellite_hybrid','advanced_3d','traffic_transit','advanced_autocomplete']:
            self.assertEqual(future[name]['state'],'not_activated')
            broken=copy.deepcopy(self.bundle);broken['requirements']['future_capabilities'][name]['state']='delivered'
            self.assertTrue(any(name in e for e in validate_bundle(ROOT,broken)))
        tasks=copy.deepcopy(self.bundle['task-graph']['tasks'])
        tasks[0]['dependencies']=['P16-W01']
        self.assertTrue(any('core depends on future' in e for e in graph_errors(tasks)))

    def test_P00_T010_unknown_source_blocks_only_actual_admission(self):
        for missing in ['acquired','permission','quality','provenance']:
            with self.subTest(missing=missing):
                state={key:True for key in ['acquired','permission','quality','provenance']};state[missing]=False
                result=source_gate(**state)
                self.assertFalse(result['production_admitted']);self.assertTrue(result['local_synthetic_allowed'])
        self.assertTrue(source_gate(acquired=True,permission=True,quality=True,provenance=True)['production_admitted'])
        blocks={b['id']:b for b in self.bundle['blockers']['blockers']}
        self.assertEqual(blocks['G-POSTAL-SOURCE']['status'],'open')
        self.assertIn('P01-W02',blocks['G-POSTAL-SOURCE']['affected_work_packages'])

    def test_P00_T011_graph_cycle_unknown_dependency_and_ready_order(self):
        tasks=copy.deepcopy(self.bundle['task-graph']['tasks'])
        self.assertEqual(graph_errors(tasks),[])
        missing=copy.deepcopy(tasks);missing[0]['dependencies']=['P99-W99']
        self.assertTrue(any('P99-W99' in e and 'missing' in e for e in graph_errors(missing)))
        cyclic=copy.deepcopy(tasks);cyclic[0]['dependencies']=['P00-W02']
        self.assertTrue(any('cycle:' in e and 'P00-W01' in e and 'P00-W02' in e for e in graph_errors(cyclic)))
        p14=next(w for w in tasks if w['id']=='P14-W03')
        self.assertIn('P14-W04',p14['dependencies'])

    def test_P00_T012_evidence_free_stale_tampered_and_escaped_proof(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'input.json').write_text('{}');(root/'result.json').write_text('{"observed":"pass"}')
            digest=lambda p:hashlib.sha256((root/p).read_bytes()).hexdigest()
            inputs={'input.json':digest('input.json')}
            manifest={'schema_version':1,'id':'P00-W01','status':'passed','scope':'contract fixture only','command':['actual-test-command'],
                      'started_at_utc':'2026-10-19T01:00:00Z','finished_at_utc':'2026-10-19T01:00:01Z',
                      'inputs_sha256':inputs,'artifacts':[{'path':'result.json','sha256':digest('result.json')}],'limitations':['No application proof.']}
            self.assertEqual(evidence_errors(root,manifest,inputs),[])
            from validate_execution import ObservedFiles
            observed=ObservedFiles(root)
            cached=lambda path:observed.sha(str(path.relative_to(observed.root)))
            with mock.patch.object(hashlib,'file_digest',wraps=hashlib.file_digest) as hashing:
                for _ in range(2):
                    self.assertEqual(evidence_errors(root,manifest,inputs,digest_file=cached),[])
                self.assertEqual(hashing.call_count,2,'Shared bytes must be hashed once per unchanged file version')
            for invalid in [
                {**manifest,'artifacts':[]},
                {**manifest,'inputs_sha256':{'input.json':'0'*64}},
                {**manifest,'artifacts':[{'path':'../secret','sha256':'0'*64}]},
                {**manifest,'finished_at_utc':'2026-10-19T00:00:00Z'},
                {**manifest,'command':'unrecorded invocation'},
                {**manifest,'schema_version':True},
            ]:
                self.assertEqual(evidence_errors(root,invalid,inputs),evidence_errors(root,invalid,inputs,digest_file=cached))
            self.assertTrue(evidence_errors(root,{**manifest,'artifacts':[]},inputs))
            self.assertTrue(evidence_errors(root,{**manifest,'inputs_sha256':{'input.json':'0'*64}},inputs))
            self.assertTrue(evidence_errors(root,{**manifest,'artifacts':[{'path':'../secret','sha256':'0'*64}]},inputs))
            self.assertTrue(evidence_errors(root,{**manifest,'finished_at_utc':'2026-10-19T00:00:00Z'},inputs))
            self.assertTrue(evidence_errors(root,{**manifest,'command':'unrecorded invocation'},inputs))
            self.assertTrue(evidence_errors(root,{**manifest,'schema_version':True},inputs))
            (root/'result.json').write_text('changed')
            self.assertTrue(evidence_errors(root,manifest,inputs))
            self.assertTrue(evidence_errors(root,manifest,inputs,digest_file=cached))
            self.assertTrue(observed.stable_errors(),'A changed shared file must fail final stability verification')
            (root/'input.json').write_text('changed')
            self.assertTrue(any('changed actual input' in e for e in evidence_errors(root,manifest,inputs)))
            from validate_execution import validate
            (root/'docs/implementation-plan').mkdir(parents=True);(root/'execution').mkdir()
            tracker={'work_packages':[{'id':'P00-W01','status':'locally_verified','dependencies':[],'external_gates':[],'evidence_target':'missing-proof.json'}],
                     'implementation_units':[]}
            (root/'docs/implementation-plan/PLAN-TRACKER.json').write_text(json.dumps(tracker))
            state={'work_packages':{},'scenarios':{},'human_responsibilities':[],'application_service_tests_executed':0}
            (root/'execution/STATE.json').write_text(json.dumps(state))
            self.assertIn('P00-W01: accepted work has no execution record',validate(root)['errors'])
            state['work_packages']['P00-W01']={'status':'locally_verified','evidence_path':'missing-proof.json'}
            (root/'execution/STATE.json').write_text(json.dumps(state))
            self.assertFalse(validate(root)['passed'])

    def test_P00_T013_lessons_lifecycle_examples(self):
        for status,complete,accepted,expected in [
            ('planned',None,False,False),('in_progress',None,True,False),
            ('implementation_complete',None,True,False),('implementation_complete','2026-10-19T01:00:00Z',False,False),
            ('implementation_complete','not-a-timestamp',True,False),
            ('implementation_complete','2026-10-19T01:00:00Z',True,True)]:
            with self.subTest(status=status,complete=complete,accepted=accepted):
                self.assertEqual(lessons_allowed(status,complete,accepted),expected)
        self.assertIn('observed events',self.bundle['task-graph']['lessons_rule'])
        import importlib.util
        spec=importlib.util.spec_from_file_location('lesson_plan_validation',ROOT/'phased-plan/tools/validate_plan.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        tracker=json.loads((ROOT/'docs/implementation-plan/PLAN-TRACKER.json').read_text())
        completed=next(u for u in tracker['implementation_units'] if u['id']=='OG01')
        planned=next(u for u in tracker['implementation_units'] if u['id']=='OG28')
        proof_path=ROOT/'evidence/P00/P00-W01/manifest.json'
        proof=json.loads(proof_path.read_text())
        self.assertEqual(proof['status'],'passed');self.assertTrue(completed['implementation_completed_at_utc'])
        actual_lesson=ROOT/completed['mistakes_file_path'];planned_lesson=ROOT/planned['mistakes_file_path']
        before=actual_lesson.read_bytes();self.assertFalse(planned_lesson.exists())
        with tempfile.TemporaryDirectory(prefix='maps-lessons-guard-') as folder:
            copy_root=Path(folder)
            for name,phase in [('completed',completed),('planned',planned)]:
                (copy_root/(name+'.json')).write_text(json.dumps(phase))
            (copy_root/'completed-proof.json').write_bytes(proof_path.read_bytes())
            fake=copy_root/'premature-mistakes.md';fake.write_text('# Disposable test copy only\n')
            missing=copy_root/'completed-mistakes.md'
            observations={'premature':module.lesson_lifecycle_issue(json.loads((copy_root/'planned.json').read_text()),fake.exists()),'missing_after_completion':module.lesson_lifecycle_issue(json.loads((copy_root/'completed.json').read_text()),missing.exists())}
            self.assertEqual(observations,{'premature':'premature','missing_after_completion':'missing_after_completion'})
            fake.unlink();missing.write_bytes(before)
            self.assertIsNone(module.lesson_lifecycle_issue(planned,fake.exists()))
            self.assertIsNone(module.lesson_lifecycle_issue(completed,missing.exists()))
        self.assertEqual(actual_lesson.read_bytes(),before);self.assertFalse(planned_lesson.exists())
        self.__class__.planning_guard_observations={**observations,'repaired_controls':'passed','completed_owner':'OG01','planned_owner':'OG28','completed_proof':str(proof_path.relative_to(ROOT)),'completed_proof_sha256':hashlib.sha256(proof_path.read_bytes()).hexdigest(),'real_lesson_files_unchanged':True,'temporary_fixture_removed':not copy_root.exists()}


    def test_P00_T014_resume_preserves_failures_and_active_release(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);sentinel=root/'active-release';sentinel.write_bytes(b'previous-authorised-release')
            checkpoint={'schema_version':1,'current_task_id':'P01-W02','failed_checks':['source unavailable'],'external_blockers':['G-POSTAL-SOURCE'],
                        'active_release':'release-sentinel','next_safe_action':'Retry metadata acquisition; retain originals and failures.'}
            path=root/'checkpoint.json';path.write_text(json.dumps(checkpoint));before=path.read_bytes()
            resumed=resume_checkpoint(path)
            self.assertEqual(resumed,checkpoint);self.assertEqual(path.read_bytes(),before)
            self.assertEqual(sentinel.read_bytes(),b'previous-authorised-release')
            self.assertFalse(self.bundle['task-graph']['destructive_reset_on_resume'])

    def test_P00_T015_requirement_origin_is_not_relabelled(self):
        by_id={r['id']:r for r in self.bundle['requirements']['requirements']}
        for rid in ['R28','R33','R34','R35','R36']:
            self.assertEqual(by_id[rid]['origin'],'hosting_recommendation')
        self.assertEqual(by_id['R20']['origin'],'user_clarification')
        self.assertEqual(by_id['R37']['origin'],'original_brief')
        broken=copy.deepcopy(self.bundle)
        next(r for r in broken['requirements']['requirements'] if r['id']=='R33')['origin']='user_clarification'
        self.assertTrue(any('R33' in e and 'misattributed' in e for e in validate_bundle(ROOT,broken)))

    def test_P00_T016_inclusive_limits_and_actual_metadata_boundaries(self):
        limits=self.bundle['limits']
        # Independent API oracle: request bodies use 413; parsed per-field and
        # geometry complexity use 422, even when a field is measured in bytes.
        expected_status={'area_request_compressed_bytes':413,'area_request_uncompressed_bytes':413,
                         'metadata_record_bytes':413,'geometry_vertices':422,'geometry_parts':422,
                         'geometry_holes':422,'metadata_top_level_fields':422,'metadata_nesting_depth':422,
                         'metadata_string_utf8_bytes':422,'metadata_array_items':422}
        self.assertEqual(set(expected_status),set(limits['limits']))
        for name,maximum in limits['limits'].items():
            for offset in [-1,0,1]:
                with self.subTest(limit=name,offset=offset):
                    error=limit_error(limits,name,maximum+offset)
                    if offset<=0:self.assertIsNone(error)
                    else:
                        self.assertEqual(error['http_status'],expected_status[name])
                        self.assertEqual(error['code'],'PAYLOAD_TOO_LARGE' if expected_status[name]==413 else 'TOO_COMPLEX')
        for size in [16383,16384,16385]:
            value='é'*(size//2)+'x'*(size%2)
            self.assertEqual(len(value.encode('utf-8')),size)
            for attributes in [{'value':value},{value:False}]:
                if size<=16384:validate_metadata(self.record(attributes),self.bundle)
                else:
                    with self.assertRaises(ContractError) as caught:validate_metadata(self.record(attributes),self.bundle)
                    self.assertEqual((caught.exception.status,caught.exception.code),(422,'TOO_COMPLEX'))
        for count in [1023,1024,1025]:
            text=self.record({'items':[None]*count})
            if count<=1024:validate_metadata(text,self.bundle)
            else:
                with self.assertRaises(ContractError) as caught:validate_metadata(text,self.bundle)
                self.assertEqual((caught.exception.status,caught.exception.code),(422,'TOO_COMPLEX'))
        for count in [63,64,65]:
            text=self.record({str(i):None for i in range(count)})
            if count<=64:validate_metadata(text,self.bundle)
            else:
                with self.assertRaisesRegex(ContractError,'TOO_COMPLEX'):validate_metadata(text,self.bundle)
        for depth in [7,8,9]:
            value='leaf'
            for _ in range(depth):value={'k':value}
            if depth<=8:validate_metadata(self.record({'nested':value}),self.bundle)
            else:
                with self.assertRaisesRegex(ContractError,'TOO_COMPLEX'):validate_metadata(self.record({'nested':value}),self.bundle)
        for wanted in [65535,65536,65537]:
            attrs={'a':'x'*16384,'b':'x'*16384,'c':'x'*16384,'d':''}
            attrs['d']='x'*(wanted-len(self.record(attrs).encode()))
            text=self.record(attrs);self.assertEqual(len(text.encode()),wanted)
            if wanted<=65536:validate_metadata(text,self.bundle)
            else:
                with self.assertRaisesRegex(ContractError,'PAYLOAD_TOO_LARGE'):validate_metadata(text,self.bundle)
        for number in ['NaN','Infinity','1e309','9007199254740993','9.007199254740993e15','9007199254740993.0']:
            text=self.record({'n':0}).replace('"n":0','"n":'+number)
            with self.subTest(number=number),self.assertRaises(ContractError):validate_metadata(text,self.bundle)
        duplicate=self.record({'n':1}).replace('"n":1','"n":1,"n":2')
        with self.assertRaisesRegex(ContractError,'duplicate'):validate_metadata(duplicate,self.bundle)


if __name__=='__main__':unittest.main(verbosity=2)

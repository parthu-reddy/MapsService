from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
import copy
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.client import IncompleteRead
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import ContractError, load_contracts, validate_metadata
from source_intake import (admission_errors,count_postal_sample,feasibility_findings,
    ingest,inspect_osm_xml,safe_url,sha)


class SourceIntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.spec={'source_id':'fixture-postal','publisher':'Generated test publisher','resource_id':'fixture-v1',
                   'origin_url':'https://example.test/latest','source_effective_at':'2026-10-18T00:00:00Z',
                   'country_iso':'IN','data_roles':['postal_boundary'],'crs_declared':'EPSG:4326',
                   'source_label':'synthetic','synthetic':True,'intended_use':'development_fixture'}
    def tearDown(self):self.temp.cleanup()
    def ingest(self,payload=b'{"type":"FeatureCollection","features":[]}',terms=b'Test-only generated fixture terms',spec=None,**options):
        return ingest(self.root,spec or self.spec,io.BytesIO(payload),terms=io.BytesIO(terms) if terms else None,**options)

    def reviewed(self):
        # Temporary decision fixture only, never an actual publisher/admission.
        spec={**self.spec,'synthetic':False,'source_label':'fixture_publisher','intended_use':'public_basemap'}
        manifest,_=self.ingest(spec=spec)
        proof=self.root/'review.json';proof.write_text('{"scope":"test fixture review"}')
        for gate in ['authority_gate','permission_gate','technical_quality_gate']:
            manifest[gate]='passed'
            manifest['reviews'][gate]={'reviewer':'fixture-reviewer','source_sha256':manifest['sha256'],
                'licence_sha256':manifest['licence_evidence_sha256'],'artifact':{'path':'review.json','sha256':sha(proof)},
                'allowed_uses':['runtime_redistribution','derivatives']}
        return manifest

    def test_01_original_and_derived_are_distinct_immutable_objects(self):
        original,path=self.ingest();before=path.read_bytes()
        self.assertEqual(sha(self.root/original['original_object_uri']),original['sha256'])
        self.assertEqual((self.root/original['original_object_uri']).stat().st_size,original['bytes'])
        derived,_=self.ingest(b'normalised transformed fixture',kind='derived',parent_sha256=original['sha256'])
        self.assertNotEqual(derived['sha256'],original['sha256']);self.assertIsNone(derived['original_object_uri'])
        self.assertEqual(derived['parent_sha256'],original['sha256']);self.assertEqual(path.read_bytes(),before)
        self.assertFalse(original['production_admitted'])

    def test_02_missing_required_provenance_blocks_by_field(self):
        good=self.reviewed();self.assertEqual(admission_errors(self.root,good),[])
        for field in ['publisher','sha256','source_effective_at']:
            candidate=copy.deepcopy(good);candidate.pop(field)
            self.assertIn('missing '+field,admission_errors(self.root,candidate))
        with self.assertRaisesRegex(ContractError,'EMPTY_SOURCE'):self.ingest(b'',terms=None)
        date_only=copy.deepcopy(good);date_only['source_effective_at']='2026-10-18'
        self.assertEqual(admission_errors(self.root,date_only),[])

    def test_03_actual_failed_stream_is_recorded_without_fake_original(self):
        class FailedStream:
            def read(self,_):raise PermissionError('fixture login required')
        with self.assertRaises(PermissionError):ingest(self.root,self.spec,FailedStream())
        jobs=list((self.root/'evidence/P01/intake-jobs').glob('*.json'))
        self.assertEqual(len(jobs),1);record=json.loads(jobs[0].read_text())
        self.assertEqual(record['status'],'failed');self.assertEqual(record['code'],'PermissionError')
        self.assertFalse(list((self.root/'data/manifests/sources').glob('**/*.json')))

    def test_04_community_mirror_cannot_be_relabelled_official(self):
        candidate=self.reviewed();candidate.update(source_label='community',intended_use='official_canonical')
        self.assertIn('community mirror does not inherit official authority',admission_errors(self.root,candidate))
        candidate['intended_use']='comparison';self.assertEqual(admission_errors(self.root,candidate),[])

    def test_05_download_without_specific_derivative_rights_remains_blocked(self):
        candidate=self.reviewed();candidate['reviews']['permission_gate']['allowed_uses']=['download']
        self.assertTrue(any('redistribution' in e for e in admission_errors(self.root,candidate)))
        candidate['permission_gate']='pending'
        self.assertIn('unresolved permission_gate',admission_errors(self.root,candidate))

    def test_06_changed_terms_keep_old_proof_and_require_new_review(self):
        first,path=self.ingest(terms=b'old fixture terms');before=path.read_bytes()
        second,_=self.ingest(terms=b'new fixture terms')
        self.assertEqual(first['sha256'],second['sha256'])
        self.assertNotEqual(first['licence_evidence_sha256'],second['licence_evidence_sha256'])
        self.assertEqual(path.read_bytes(),before)
        reviewed=self.reviewed();reviewed['licence_evidence_sha256']=second['licence_evidence_sha256']
        self.assertTrue(any('current-scope review' in e for e in admission_errors(self.root,reviewed)))

    def test_07_latest_url_new_bytes_creates_new_identity(self):
        first,path=self.ingest(b'first object');before=(self.root/first['original_object_uri']).read_bytes()
        second,_=self.ingest(b'second object')
        self.assertEqual(first['origin_url'],second['origin_url'])
        self.assertNotEqual(first['sha256'],second['sha256'])
        self.assertEqual((self.root/first['original_object_uri']).read_bytes(),before)

    def test_08_real_local_http_truncation_and_size_hash_limits(self):
        complete,_=self.ingest(b'previous complete object');before=(self.root/complete['original_object_uri']).read_bytes()
        class Truncated(BaseHTTPRequestHandler):
            def log_message(self,*_):pass
            def do_GET(self):
                self.send_response(200);self.send_header('Content-Length','100');self.end_headers()
                self.wfile.write(b'partial');self.wfile.flush();self.close_connection=True
        server=ThreadingHTTPServer(('127.0.0.1',0),Truncated)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with urlopen(f'http://127.0.0.1:{server.server_port}/truncated',timeout=3) as response:
                with self.assertRaises((ContractError,IncompleteRead)):ingest(self.root,self.spec,response,expected_bytes=100)
        finally:server.shutdown();server.server_close();thread.join(timeout=3)
        self.assertEqual((self.root/complete['original_object_uri']).read_bytes(),before)
        self.assertTrue(list((self.root/'data/originals/.incoming').glob('*.part')))
        with self.assertRaisesRegex(ContractError,'PAYLOAD_TOO_LARGE'):self.ingest(b'123456',terms=None,max_bytes=5)
        with self.assertRaisesRegex(ContractError,'HASH_MISMATCH'):
            self.ingest(b'wrong hash',spec={**self.spec,'expected_sha256':'0'*64})

    def test_09_concurrent_same_bytes_one_verified_identity_two_jobs(self):
        def acquire(_):return self.ingest(b'identical concurrent data',terms=None)
        with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(acquire,[1,2]))
        first,second=[r[0] for r in results]
        self.assertEqual(first['sha256'],second['sha256'])
        self.assertNotEqual(first['job_id'],second['job_id'])
        self.assertEqual(len(list((self.root/'data/originals/sha256').glob('**/original'))),1)
        self.assertEqual(len(list((self.root/'evidence/P01/intake-jobs').glob('*.json'))),2)
        self.assertFalse(list((self.root/'data/originals/.incoming').glob('*.part')))

    def test_10_url_credentials_headers_queries_and_fragments_are_not_persisted(self):
        candidate={**self.spec,'origin_url':'https://name:password@public.test/source?api_key=secret-token#private',
                   'resolved_download_url':'https://public.test/download?Signature=other-secret',
                   'headers':{'Authorization':'Bearer hidden-token'}}
        manifest,path=self.ingest(spec=candidate)
        texts=path.read_text()+''.join(p.read_text() for p in (self.root/'evidence').rglob('*.json'))
        for secret in ['password','secret-token','other-secret','hidden-token','Authorization']:
            self.assertNotIn(secret,texts)
        self.assertEqual(manifest['origin_url'],'https://public.test/source')
        self.assertEqual(manifest['resolved_download_url'],'https://public.test/download')

    def test_11_offices_codes_features_and_parts_count_independently(self):
        features=[{'properties':{'pin':'560001'},'geometry':{'type':'MultiPolygon','coordinates':[[[]],[[]]]}},
                  {'properties':{'pin':'560002'},'geometry':None}]
        offices=[{'pin':'560001'},{'pin':'560001'},{'pin':'560002'}]
        self.assertEqual(count_postal_sample(features,offices),{'raw_features':2,'unique_codes':2,'offices':3,'codes_with_geometry':1,'geometry_parts':2,'codes_without_geometry':['560002']})

    def test_12_mixed_crs_and_obvious_reversed_coordinate_are_findings(self):
        findings=feasibility_findings(declared_crs=['EPSG:4326','EPSG:3857'],coordinates=[[26.0,95.0]],coverage_roles=['political_display','supported_coverage'])
        self.assertIn('CRS_AMBIGUOUS_OR_TRANSFORM_REQUIRED',findings)
        self.assertIn('COORDINATE_ORDER_OR_RANGE_INVALID',findings)

    def test_13_political_coverage_completeness_and_reachability_are_distinct(self):
        roles=['political_display','supported_coverage','dataset_completeness','network_reachability']
        self.assertEqual(feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[[77,13]],coverage_roles=roles),[])
        self.assertIn('COVERAGE_ROLES_CONFLATED',feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[],coverage_roles=['same-mask','same-mask']))

    def test_14_osm_references_and_required_auxiliary_are_actually_inspected(self):
        xml=b'<osm><node id="1"/><way id="2"><nd ref="1"/><nd ref="9"/></way><relation id="3"><member type="way" ref="4"/></relation></osm>'
        result=inspect_osm_xml(xml)
        self.assertEqual(result['missing_references'],['node:9','way:4']);self.assertFalse(result['reference_complete'])
        findings=feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[],coverage_roles=[],missing_references=result['missing_references'],required_auxiliary=['coastline'],available_auxiliary=[])
        self.assertIn('MISSING_AUXILIARY:coastline',findings)

    def test_15_dem_unknowns_cannot_be_satisfied_by_colour_theme(self):
        findings=feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[],coverage_roles=[],dem={'theme':'green'})
        self.assertIn('DEM_UNRESOLVED:vertical_datum',findings);self.assertIn('DEM_UNRESOLVED:nodata_value',findings)
        self.assertIn('DEM_UNRESOLVED:derivative_rights',findings)

    def test_16_optional_external_sources_do_not_constrain_editor_fields(self):
        bundle=load_contracts(ROOT)
        record={'subject_kind':'road_section','subject_id':'r','subject_revision':'1','attributes':{'inspection_note':'unsourced editor observation','custom_accessibility':True}}
        parsed=validate_metadata(json.dumps(record),bundle)
        self.assertEqual(parsed['attributes'],record['attributes']);self.assertNotIn('contractor',parsed['attributes'])

    def test_17_unsampled_geography_and_unknown_costs_stay_explicit(self):
        findings=feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[],coverage_roles=[],claimed_strata=['metro','rural','mountain','coast','island'],sampled_strata=['metro','rural','mountain','coast'])
        self.assertIn('UNSAMPLED_STRATUM:island',findings)
        manifest,_=self.ingest(spec={**self.spec,'source_effective_at':None})
        self.assertIn('missing source_effective_at',admission_errors(self.root,manifest))

    def test_18_each_of_four_gates_and_synthetic_labels_blocks_production(self):
        accepted=self.reviewed();self.assertEqual(admission_errors(self.root,accepted),[])
        for gate in ['availability_gate','authority_gate','permission_gate','technical_quality_gate']:
            rejected=copy.deepcopy(accepted);rejected[gate]='pending'
            self.assertIn('unresolved '+gate,admission_errors(self.root,rejected))
        accepted['synthetic']=True
        self.assertTrue(any('synthetic' in e for e in admission_errors(self.root,accepted)))
        # Caller-supplied passed gates are deliberately ignored by acquisition.
        forged,_=self.ingest(spec={**self.spec,'authority_gate':'passed','permission_gate':'passed'})
        self.assertEqual(forged['authority_gate'],'pending');self.assertEqual(forged['permission_gate'],'pending')


if __name__=='__main__':unittest.main(verbosity=2)

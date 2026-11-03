from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
import copy
import datetime as dt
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
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from phase0_contracts import ContractError, load_contracts, validate_metadata
from source_intake import (admission_errors,count_postal_sample,feasibility_findings,
    ingest,inspect_osm_xml,safe_url,sha)


class SourceIntakeTests(unittest.TestCase):
    evidence_root=None
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.spec={'source_id':'fixture-postal','publisher':'Generated test publisher','resource_id':'fixture-v1',
                   'origin_url':'https://example.test/latest','source_effective_at':'2026-10-18T00:00:00Z',
                   'country_iso':'IN','data_roles':['postal_boundary'],'crs_declared':'EPSG:4326',
                   'source_label':'synthetic','synthetic':True,'intended_use':'development_fixture'}
    def tearDown(self):self.temp.cleanup()
    def observe(self,scenario,details,files=()):
        """Retain only explicitly selected generated fixtures, never credential canaries."""
        if self.evidence_root is None:return
        folder=self.evidence_root/scenario;folder.mkdir(parents=True,exist_ok=False)
        artifacts={}
        for name,payload in files:
            (folder/name).write_bytes(payload);artifacts[name]=hashlib.sha256(payload).hexdigest()
        (folder/'observations.json').write_text(json.dumps({
            'scenario_id':scenario,'method':self._testMethodName,'synthetic':True,
            'actual_source_admission':False,'details':details,'fixtures_sha256':artifacts},indent=2)+'\n')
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
        for field in ['publisher','resource_id','origin_url','source_effective_at','country_iso','data_roles','crs_declared']:
            self.assertEqual(original[field],self.spec[field]);self.assertEqual(derived[field],self.spec[field])
        self.assertIsNotNone(dt.datetime.fromisoformat(original['acquired_at_utc']).utcoffset())
        terms=(self.root/original['licence_original_object_uri']).read_bytes()
        self.assertEqual(hashlib.sha256(terms).hexdigest(),original['licence_evidence_sha256'])
        self.assertEqual(terms,b'Test-only generated fixture terms')
        self.observe('P01-T001',{'original':original,'derived':derived,'publisher_and_terms':'Generated in this test; permitted engineering fixtures only.'},
                     [('original.bin',(self.root/original['original_object_uri']).read_bytes()),('terms.txt',terms),('derived.bin',(self.root/derived['derived_object_uri']).read_bytes())])

    def test_02_missing_required_provenance_blocks_by_field(self):
        good=self.reviewed();self.assertEqual(admission_errors(self.root,good),[])
        denials={}
        for field in ['publisher','sha256','source_effective_at']:
            candidate=copy.deepcopy(good);candidate.pop(field)
            denials[field]=admission_errors(self.root,candidate)
            self.assertIn('missing '+field,denials[field])
        with self.assertRaisesRegex(ContractError,'EMPTY_SOURCE'):self.ingest(b'',terms=None)
        date_only=copy.deepcopy(good);date_only['source_effective_at']='2026-10-18'
        self.assertEqual(admission_errors(self.root,date_only),[])
        self.observe('P01-T002',{'missing_field_denials':denials,'reviewer_fixture_only':True,'production_promotions':0})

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
        self.assertEqual((self.root/first['licence_original_object_uri']).read_bytes(),b'old fixture terms')
        self.assertEqual((self.root/second['licence_original_object_uri']).read_bytes(),b'new fixture terms')
        self.observe('P01-T006',{'first':first,'second':second,'new_review_required':admission_errors(self.root,reviewed)},[('old-terms.txt',b'old fixture terms'),('new-terms.txt',b'new fixture terms')])

    def test_07_latest_url_new_bytes_creates_new_identity(self):
        payloads=[b'first generated object',b'second generated object'];requests=[]
        class Latest(BaseHTTPRequestHandler):
            def log_message(self,*_):pass
            def do_GET(self):
                requests.append(self.path);payload=payloads[len(requests)-1]
                self.send_response(200);self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
        server=ThreadingHTTPServer(('127.0.0.1',0),Latest)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        url=f'http://127.0.0.1:{server.server_port}/latest';spec={**self.spec,'origin_url':url}
        try:
            with urlopen(url,timeout=3) as response:first,path=ingest(self.root,spec,response,expected_bytes=len(payloads[0]))
            before=(self.root/first['original_object_uri']).read_bytes()
            with urlopen(url,timeout=3) as response:second,_=ingest(self.root,spec,response,expected_bytes=len(payloads[1]))
        finally:server.shutdown();server.server_close();thread.join(timeout=3)
        self.assertFalse(thread.is_alive());self.assertEqual(requests,['/latest','/latest'])
        self.assertEqual(first['origin_url'],second['origin_url'])
        self.assertNotEqual(first['sha256'],second['sha256'])
        self.assertEqual((self.root/first['original_object_uri']).read_bytes(),before)
        for manifest,payload in zip([first,second],payloads):
            self.assertEqual(manifest['sha256'],hashlib.sha256(payload).hexdigest())
            self.assertEqual((self.root/manifest['original_object_uri']).read_bytes(),payload)
        self.observe('P01-T007',{'requests':requests,'manifests':[first,second],'server_stopped':True},[('first.bin',before),('second.bin',payloads[1])])

    def test_08_real_local_http_truncation_and_size_hash_limits(self):
        complete,_=self.ingest(b'previous complete object');before=(self.root/complete['original_object_uri']).read_bytes()
        recovery=b'complete reacquired generated fixture';requests=[]
        class Truncated(BaseHTTPRequestHandler):
            def log_message(self,*_):pass
            def do_GET(self):
                requests.append(self.path);payload=b'partial' if len(requests)==1 else recovery
                self.send_response(200);self.send_header('Content-Length',str(100 if len(requests)==1 else len(payload)));self.end_headers()
                self.wfile.write(payload);self.wfile.flush();self.close_connection=True
        server=ThreadingHTTPServer(('127.0.0.1',0),Truncated)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            url=f'http://127.0.0.1:{server.server_port}/truncated';spec={**self.spec,'origin_url':url}
            with urlopen(url,timeout=3) as response:
                with self.assertRaises((ContractError,IncompleteRead)):ingest(self.root,spec,response,expected_bytes=100)
            failed=[json.loads(p.read_text()) for p in (self.root/'evidence/P01/intake-jobs').glob('*.json') if json.loads(p.read_text())['status']=='failed']
            self.assertEqual(len(failed),1)
            self.assertEqual(len(list((self.root/'data/manifests/sources').glob('**/*.json'))),1)
            spec['expected_sha256']=hashlib.sha256(recovery).hexdigest()
            with urlopen(url,timeout=3) as response:reacquired,_=ingest(self.root,spec,response,expected_bytes=len(recovery))
        finally:server.shutdown();server.server_close();thread.join(timeout=3)
        self.assertFalse(thread.is_alive());self.assertEqual(requests,['/truncated','/truncated'])
        self.assertEqual((self.root/complete['original_object_uri']).read_bytes(),before)
        self.assertTrue(list((self.root/'data/originals/.incoming').glob('*.part')))
        self.assertEqual((self.root/reacquired['original_object_uri']).read_bytes(),recovery)
        self.assertEqual(reacquired['sha256'],hashlib.sha256(recovery).hexdigest())
        self.assertEqual(reacquired['bytes'],len(recovery));self.assertFalse(reacquired['production_admitted'])
        self.observe('P01-T008',{'policy':'Reacquire the full response into a new attempt; never promote or append to an unverified partial.','failed_jobs':failed,'reacquired':reacquired,'prior':complete,'server_stopped':True},[('prior.bin',before),('reacquired.bin',recovery)])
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
        self.observe('P01-T009',{'workers':2,'manifests':[first,second],'original_objects':1,'partial_objects':0,'production_promotions':0})

    def test_10_url_credentials_headers_queries_and_fragments_are_not_persisted(self):
        candidate={**self.spec,'origin_url':'https://name:password@public.test/source?api_key=secret-token#private',
                   'resolved_download_url':'https://public.test/download?Signature=other-secret',
                   'headers':{'Authorization':'Bearer hidden-token'}}
        requests=[]
        class Redirect(BaseHTTPRequestHandler):
            def log_message(self,*_):pass
            def do_GET(self):
                requests.append((self.path,self.headers.get('Authorization')))
                if self.path.startswith('/redirect'):
                    self.send_response(302);self.send_header('Location','/download?Signature=other-secret');self.end_headers()
                else:
                    self.send_response(200);self.send_header('Content-Length','7');self.end_headers();self.wfile.write(b'fixture')
        server=ThreadingHTTPServer(('127.0.0.1',0),Redirect)
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        try:
            with urlopen(Request(f'http://127.0.0.1:{server.server_port}/redirect?api_key=secret-token',headers={'Authorization':'Bearer hidden-token'}),timeout=3) as response:
                candidate['resolved_download_url']=response.url
                manifest,path=ingest(self.root,candidate,response)
        finally:server.shutdown();server.server_close();thread.join(timeout=3)
        self.assertFalse(thread.is_alive());self.assertEqual(len(requests),2)
        self.assertEqual(requests[0][1],'Bearer hidden-token')
        texts=path.read_text()+''.join(p.read_text() for p in (self.root/'evidence').rglob('*.json'))
        for secret in ['password','secret-token','other-secret','hidden-token','Authorization']:
            self.assertNotIn(secret,texts)
        self.assertEqual(manifest['origin_url'],'https://public.test/source')
        self.assertEqual(manifest['resolved_download_url'],f'http://127.0.0.1:{server.server_port}/download')
        self.observe('P01-T010',{'redirect_hops':1,'header_present_on_initial_request':True,'manifest':manifest,'credential_canaries_absent_from_persistence':True,'server_stopped':True})

    def test_11_offices_codes_features_and_parts_count_independently(self):
        features=[{'properties':{'pin':'560001'},'geometry':{'type':'MultiPolygon','coordinates':[[[]],[[]]]}},
                  {'properties':{'pin':'560002'},'geometry':None}]
        offices=[{'pin':'560001'},{'pin':'560001'},{'pin':'560002'}]
        counts=count_postal_sample(features,offices)
        self.assertEqual(counts,{'raw_features':2,'unique_codes':2,'offices':3,'codes_with_geometry':1,'geometry_parts':2,'codes_without_geometry':['560002']})
        self.observe('P01-T011',{'features':features,'offices':offices,'counts':counts})

    def test_12_mixed_crs_and_obvious_reversed_coordinate_are_findings(self):
        inputs=dict(declared_crs=['EPSG:4326','EPSG:3857'],coordinates=[[26.0,95.0]],coverage_roles=['political_display','supported_coverage'])
        before=copy.deepcopy(inputs);findings=feasibility_findings(**inputs)
        self.assertIn('CRS_AMBIGUOUS_OR_TRANSFORM_REQUIRED',findings)
        self.assertIn('COORDINATE_ORDER_OR_RANGE_INVALID',findings)
        self.assertEqual(inputs,before)
        self.observe('P01-T012',{'before':before,'after':inputs,'findings':findings,'silent_repair':False})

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
        self.observe('P01-T014',{'extract':result,'profile_required_auxiliary':['coastline'],'available_auxiliary':[],
                     'findings':findings,'attribution_inventory':{'extract':'Generated test publisher; synthetic XML, not OSM data.','coastline':'Missing; attribution/terms unresolved until that input is supplied.'},'build_accepted':False},[('incomplete.osm',xml)])

    def test_15_dem_unknowns_cannot_be_satisfied_by_colour_theme(self):
        findings=feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[],coverage_roles=[],dem={'theme':'green'})
        self.assertIn('DEM_UNRESOLVED:vertical_datum',findings);self.assertIn('DEM_UNRESOLVED:nodata_value',findings)
        self.assertIn('DEM_UNRESOLVED:derivative_rights',findings)
        # Complete, independently documented engineering fixture. No actual
        # source/admission is manufactured by describing its seven fields.
        dem={'vertical_datum':'owned arbitrary metre reference; not EGM2008',
             'resolution_m':30,'nodata_value':-32768,
             'coverage':{'bounds':[77,12.75,77.25,13],
                         'uncovered_point':[77.3,13],
                         'north_first_grid':[[0,-32768],[300,500]]},
             'derivative_rights':'owned generated fixture, development only',
             'encoding':'north-first little-endian Float32 point samples',
             'cost':{'licence':0,'storage_bytes':16,'production_cost':'unrated'}}
        check=lambda candidate:feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[],coverage_roles=[],dem=candidate)
        self.assertEqual(check(dem),[])
        missing={}
        for field in dem:
            candidate=copy.deepcopy(dem);candidate[field]=None
            missing[field]=check(candidate)
            self.assertEqual(missing[field],['DEM_UNRESOLVED:'+field])
        self.assertEqual(check({'theme':'green'}),sorted('DEM_UNRESOLVED:'+field for field in dem))
        self.observe('P01-T015',{'documented_dem':dem,'missing_each_required_field':missing,
                     'palette_only_findings':findings,'terrain_available_from_palette':False,
                     'source_admission':'none; documented engineering fixture only'})

    def test_16_optional_external_sources_do_not_constrain_editor_fields(self):
        bundle=load_contracts(ROOT)
        record={'subject_kind':'road_section','subject_id':'r','subject_revision':'1','attributes':{'inspection_note':'unsourced editor observation','source_status':'unsourced','custom_accessibility':True}}
        parsed=validate_metadata(json.dumps(record),bundle)
        self.assertEqual(parsed['attributes'],record['attributes']);self.assertNotIn('contractor',parsed['attributes'])
        source,path=self.ingest(b'Generated road note fixture')
        sourced=copy.deepcopy(record);sourced['attributes']={'road_note':'Generated source-backed road note','source_manifest':str(path.relative_to(self.root.resolve())),'source_status':'synthetic_source_backed'}
        parsed_source=validate_metadata(json.dumps(sourced),bundle)
        self.assertEqual(parsed_source['attributes'],sourced['attributes'])
        self.assertEqual(sha(self.root/source['original_object_uri']),source['sha256'])
        self.observe('P01-T016',{'record':record,'parsed':parsed,'source_backed':parsed_source,'source':source,'external_source_required_for_unsourced':False})

    def test_17_unsampled_geography_and_unknown_costs_stay_explicit(self):
        findings=feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[],coverage_roles=[],claimed_strata=['metro','rural','mountain','coast','island'],sampled_strata=['metro','rural','mountain','coast'])
        self.assertIn('UNSAMPLED_STRATUM:island',findings)
        # A second omitted stratum proves the five-stratum contract is not
        # hard-coded to the original island-negative fixture.
        actual_selection=['metro','mountain','coast','island']
        omitted=feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[],coverage_roles=[],claimed_strata=['metro','rural','mountain','coast','island'],sampled_strata=actual_selection)
        self.assertEqual(omitted,['UNSAMPLED_STRATUM:rural'])
        self.assertEqual(feasibility_findings(declared_crs=['EPSG:4326'],coordinates=[],coverage_roles=[],claimed_strata=['metro','rural','mountain','coast','island'],sampled_strata=actual_selection+['rural']),[])
        self.observe('P01-T017',{'claimed_strata':['metro','rural','mountain','coast','island'],'sampled_strata':actual_selection,'omitted_stratum_findings':omitted,'national_completeness_from_fixture':False})
        manifest,_=self.ingest(spec={**self.spec,'source_effective_at':None})
        self.assertIn('missing source_effective_at',admission_errors(self.root,manifest))

    def test_18_each_of_four_gates_and_synthetic_labels_blocks_production(self):
        accepted=self.reviewed();self.assertEqual(admission_errors(self.root,accepted),[])
        denials={}
        for gate in ['availability_gate','authority_gate','permission_gate','technical_quality_gate']:
            rejected=copy.deepcopy(accepted);rejected[gate]='pending'
            self.assertIn('unresolved '+gate,admission_errors(self.root,rejected))
            denials[gate]={'dataset':rejected['source_id'],'errors':admission_errors(self.root,rejected),'development_fixture_allowed':True,'production_allowed':False}
        accepted['synthetic']=True
        self.assertTrue(any('synthetic' in e for e in admission_errors(self.root,accepted)))
        # Caller-supplied passed gates are deliberately ignored by acquisition.
        forged,_=self.ingest(spec={**self.spec,'authority_gate':'passed','permission_gate':'passed'})
        self.assertEqual(forged['authority_gate'],'pending');self.assertEqual(forged['permission_gate'],'pending')
        self.observe('P01-T018',{'single_gate_denials':denials,'reviewer_fixture_only':True,'synthetic_denied':True,'production_promotions':0})


if __name__=='__main__':unittest.main(verbosity=2)

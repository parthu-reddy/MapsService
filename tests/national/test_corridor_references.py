"""Independent directed graph/access and full-path geometry reference contracts."""
from pathlib import Path
import copy
import hashlib
import json
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/national'))
import corridor_references as source
import corridor_qa as native


class CorridorReferences(unittest.TestCase):
    def records(self):
        return dict(nodes={str(i):dict(coordinates=[i*.25,0],tags={})for i in range(1,9)},
                    ways={'10':dict(tags={'highway':'trunk','oneway':'yes'},refs=[2,3,4,5]),
                          '11':dict(tags={'highway':'trunk','oneway':'yes'},refs=[1,1]),
                          '12':dict(tags={'highway':'trunk','oneway':'yes'},refs=[8,8])},restrictions=[])

    def test_profile_access_precedence_oneway_and_unreviewed_inputs(self):
        tags={'highway':'trunk','oneway':'-1'}
        self.assertEqual(source.access_direction(tags,'auto'),(-1,None))
        self.assertEqual(source.access_direction(tags,'pedestrian'),(0,None))
        self.assertEqual(source.access_direction(dict(tags,access='no',foot='yes'),'pedestrian'),(0,None))
        for tags,profile in [(dict(tags,hgv='no'),'truck'),(dict(tags,access='private'),'auto'),
                             (dict(tags,**{'access:conditional':'no @ (Mo-Fr)'}),'auto'),
                             (dict(tags,maxheight='3'),'truck'),(dict(tags,oneway='reversible'),'auto'),
                             ({'highway':'motorway'},'bicycle')]:
            with self.subTest(tags=tags,profile=profile):self.assertIsNotNone(source.access_direction(tags,profile)[1])

    def test_directed_witness_is_frozen_from_source_not_native_answers(self):
        records=self.records();before=copy.deepcopy(records);graph,_,_=source.make_graph(records,'auto')
        witness=source.path_witness(graph,records['nodes'],'2',55000)
        self.assertEqual([r['way_id']for r in witness['edges']],['10','10'])
        self.assertGreater(witness['direct_metres'],55000)
        self.assertIsNone(source.path_witness(graph,records['nodes'],'5',55000))
        self.assertEqual(records,before)
        cases,_=source.prepare(records)
        self.assertEqual({c['profile']for c in cases},{'auto','truck','bicycle','pedestrian'})
        self.assertTrue(all(c['source_connectivity_witness']['direct_metres']>=55000 for c in cases))

    def test_barriers_and_turn_restrictions_are_not_silently_legalized(self):
        for mutation in ['barrier','restriction']:
            records=self.records()
            if mutation=='barrier':records['nodes']['3']['tags']['barrier']='gate'
            else:records['restrictions']=[dict(members=[dict(type='w',ref=10)])]
            with self.subTest(mutation=mutation):
                graph,reasons,_=source.make_graph(records,'auto')
                self.assertFalse(graph);self.assertEqual(sum(reasons.values()),1)

    def test_whole_segment_detour_direction_and_incomplete_edge_evidence_refuse(self):
        records=dict(nodes={'1':dict(coordinates=[0,0],tags={}),
                            '2':dict(coordinates=[.01,0],tags={})},
                     ways={'10':dict(tags={'highway':'trunk','oneway':'yes'},refs=[1,2])},restrictions=[])
        row=dict(status='observed',geometry=[[0,0],[.005,0],[.01,0]],trace_geometry=[[0,0],[.005,0],[.01,0]],
                 edges=[dict(way_id=10,begin_shape_index=0,end_shape_index=2)])
        case=dict(profile='auto')
        self.assertEqual(native.alignment(row,case,records)['status'],'passed_source_path_alignment')
        for fault in ['detour','reverse','gap','changedtrace']:
            bad=copy.deepcopy(row)
            if fault=='detour':bad['geometry'][1][1]=.001;bad['trace_geometry'][1][1]=.001
            elif fault=='reverse':bad['geometry'].reverse();bad['trace_geometry'].reverse()
            elif fault=='gap':bad['edges'][0]['begin_shape_index']=1
            else:bad['trace_geometry'][1][1]=.001
            with self.subTest(fault=fault),self.assertRaises(source.Refusal):native.alignment(bad,case,records)
        bad=copy.deepcopy(row);bad['edges'][0]['way_id']=99
        self.assertEqual(native.alignment(bad,case,records),dict(status='source_reference_incomplete',unknown_way_ids=['99']))

    def test_observation_reuse_requires_identical_request_graph_code_and_raw_bytes(self):
        with tempfile.TemporaryDirectory()as name:
            root=Path(name).resolve();parent=root/'prior';parent.mkdir()
            corpus=dict(source_sha256='a'*64,cases=[dict(id='fixed',locations=[dict(lon=1,lat=1),dict(lon=2,lat=2)])])
            (parent/'corpus.json').write_text(json.dumps(corpus));(parent/'native.py').write_text(native.NATIVE)
            (parent/'native.stdout').write_text('{}\n')
            sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
            report=dict(native_exit_code=0,errors=[],inputs_sha256={'build/build.json':'b'*64,'policy.json':'c'*64,
                       'prior/corpus.json':sha(parent/'corpus.json')},artifacts_sha256={n:sha(parent/n)for n in ['native.py','native.stdout']})
            path=parent/'report.json';path.write_text(json.dumps(report));expected=sha(path)
            args=(root,path,expected,corpus,'build/build.json','b'*64,'policy.json','c'*64)
            self.assertEqual(native.reuse_observations(*args)[0],'{}\n')
            changed=copy.deepcopy(corpus);changed['cases'][0]['locations'][0]['lon']=3
            with self.assertRaisesRegex(source.Refusal,'OBSERVATION_REQUESTS_CHANGED'):
                native.reuse_observations(root,path,expected,changed,'build/build.json','b'*64,'policy.json','c'*64)
            with self.assertRaisesRegex(source.Refusal,'OBSERVATION_GRAPH_CHANGED'):
                native.reuse_observations(root,path,expected,corpus,'build/build.json','d'*64,'policy.json','c'*64)
            for filename in ['native.py','native.stdout']:
                before=(parent/filename).read_bytes();(parent/filename).write_bytes(b'corruption')
                with self.subTest(filename=filename),self.assertRaises(source.Refusal):native.reuse_observations(*args)
                (parent/filename).write_bytes(before)

    def test_closed_oneway_source_wrap_is_forward_but_reverse_is_refused(self):
        points=[[0,0],[.01,0],[.01,.01],[0,.01]]
        records=dict(nodes={str(i):dict(coordinates=p,tags={})for i,p in enumerate(points)},
                     ways={'10':dict(tags={'highway':'tertiary','oneway':'yes'},refs=[0,1,2,3,0])},restrictions=[])
        points=[[0,.001],[0,0],[.001,0]]
        row=dict(status='observed',geometry=points,trace_geometry=points,
                 edges=[dict(way_id=10,begin_shape_index=0,end_shape_index=2)])
        self.assertEqual(native.alignment(row,dict(profile='auto'),records)['status'],'passed_source_path_alignment')
        reverse=copy.deepcopy(row);reverse['geometry'].reverse();reverse['trace_geometry']=copy.deepcopy(reverse['geometry'])
        with self.assertRaisesRegex(source.Refusal,'SOURCE_ONEWAY_MISMATCH'):
            native.alignment(reverse,dict(profile='auto'),records)

    def test_dense_source_threshold_and_pedestrian_crossing_policy(self):
        from dense_references import density_sites
        nodes={str(y*4+x+1):dict(coordinates=[77+x*.001,28+y*.001],tags={})for y in range(4)for x in range(4)}
        ways={};identity=10
        for y in range(4):
            for x in range(4):
                for dx,dy in [(1,0),(0,1)]:
                    if x+dx<4 and y+dy<4:
                        ways[str(identity)]=dict(tags={'highway':'residential'},refs=[y*4+x+1,(y+dy)*4+x+dx+1]);identity+=1
        records=dict(nodes=nodes,ways=ways,restrictions=[]);graph,_,_=source.make_graph(records,'auto')
        sites=density_sites(records,graph)
        self.assertTrue(sites);self.assertTrue(all(s['observed_source_ways_within_500m']>=10 and s['observed_degree3_junctions_within_500m']>=3 for s in sites))
        sparse=copy.deepcopy(records);sparse['ways']={key:ways[key]for key in list(ways)[:3]}
        graph,_,_=source.make_graph(sparse,'auto');self.assertFalse(density_sites(sparse,graph))
        self.assertEqual(source.access_direction({'highway':'footway'},'pedestrian'),(0,None))
        self.assertIsNotNone(source.access_direction({'highway':'footway'},'auto')[1])
        self.assertIsNotNone(source.access_direction({'highway':'footway','foot':'no'},'pedestrian')[1])
        self.assertIsNotNone(source.access_direction({'highway':'path'},'pedestrian')[1])

    def test_negative_source_proof_and_endpoint_controls_fail_closed(self):
        import disconnected_references as negative
        with tempfile.TemporaryDirectory()as name:
            root=Path(name).resolve()
            road=dict(way_id='10',source_node_ids=[1,2],coordinates=[[93,10],[93.001,10]],routing_tags={'highway':'residential'})
            other=copy.deepcopy(road);other.update(way_id='11',source_node_ids=[3,4],coordinates=[[93,10.1],[93.001,10.1]])
            proof=dict(status='passed_complete_region_component_review',source_sha256='a'*64,original_ways_scanned=30101478,
                       source_nodes_processed=261587745,review_window_wgs84=[92,6,94,14],closed_road_components=[
                           dict(root_node_id=1,roads=[road]),dict(root_node_id=3,roads=[other])])
            records=dict(source_sha256='a'*64,nodes={'5':dict(coordinates=[77,28]),'6':dict(coordinates=[77.001,28])},
                         ways={'12':dict(refs=[5,6],tags={'highway':'residential'})})
            (root/'proof.json').write_text(json.dumps(proof));(root/'records.json').write_text(json.dumps(records))
            ref=lambda n:dict(path=n,sha256=hashlib.sha256((root/n).read_bytes()).hexdigest())
            corpus=negative.prepare(root,ref('proof.json'),ref('records.json'));self.assertEqual(len(corpus['cases']),8)
            close=negative.prepare_close_components(root,ref('proof.json'),ref('records.json'),['bicycle','pedestrian'])
            self.assertEqual(len(close['cases']),4)
            self.assertTrue(all(c['direct_metres']<=25000 for c in close['cases']))
            same=copy.deepcopy(close);same['cases'][0]['target_component_root_node_id']=same['cases'][0]['component_root_node_id']
            with self.assertRaisesRegex(source.Refusal,'DISTINCT_COMPONENTS_REQUIRED'):negative.validate_corpus(root,same)
            for fault in ['changed_endpoint','missing_component','inside_target','admitted']:
                bad=copy.deepcopy(corpus)
                if fault=='changed_endpoint':bad['cases'][0]['controls'][0]['locations'][0]['lon']+=.001
                elif fault=='missing_component':bad['cases'][0]['component_root_node_id']=999
                elif fault=='inside_target':bad['cases'][0]['controls'][1]['locations'][0]['lon']=93
                else:bad['source_admitted']=True
                with self.subTest(fault=fault),self.assertRaises(source.Refusal):negative.validate_corpus(root,bad)
            proof['original_ways_scanned']-=1;(root/'proof.json').write_text(json.dumps(proof));corpus['component_review']=ref('proof.json')
            with self.assertRaisesRegex(source.Refusal,'COMPLETE_COMPONENT_REVIEW_REQUIRED'):negative.validate_corpus(root,corpus)
        metrics=dict(max_source_error_m=0,max_backtrack_m=0,max_endpoint_error_m=0)
        row=dict(status='observed',response_class='no_route',http_status=400,engine_code=442,
                 controls=[dict(status='passed_source_segment_control',source_alignment=metrics)]*2)
        self.assertEqual(negative.check_row(row,{})['status'],'passed_source_disconnected')
        for fault in ['engine_error','missing_control','geometry_error']:
            bad=copy.deepcopy(row)
            if fault=='engine_error':bad['engine_code']=171
            elif fault=='missing_control':bad['controls'].pop()
            else:bad['controls'][0]['source_alignment']['max_source_error_m']=3
            with self.subTest(fault=fault),self.assertRaises(source.Refusal):negative.check_row(bad,{})


if __name__=='__main__':unittest.main()

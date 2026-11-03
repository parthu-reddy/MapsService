#!/usr/bin/env python3
"""Source-complete conservative no-path references, never source admission.

Every original way is overapproximated as bidirectional, including non-roads.
A component that touches any node outside the review window is excluded. Local
positive source-segment controls prevent unavailable endpoints becoming no-route.
"""
from pathlib import Path
import inspect
import json
import math
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/national'))
import verify_routing as legacy
from reviewed_routes import artifact, classify, source_alignment
from corridor_references import access_direction
from geographiclib.geodesic import Geodesic


def segment_control(way_id,refs,coordinates,tags,profile):
    direction,reason=access_direction(tags,profile)
    if reason:return None
    for left,right,a,b in zip(refs,refs[1:],coordinates,coordinates[1:]):
        distance=Geodesic.WGS84.Inverse(a[1],a[0],b[1],b[0])['s12']
        if not 40<=distance<=1000:continue
        fractions=[.3,.7] if direction!=-1 else [.7,.3]
        return dict(way_id=str(way_id),source_node_ids=[left,right],source_segment=[a,b],
                    locations=[dict(lon=a[0]+(b[0]-a[0])*f,lat=a[1]+(b[1]-a[1])*f)for f in fractions])
    return None


def prepare(root,component_reference,records_reference):
    proof=json.loads(artifact(root,component_reference).read_text())
    records=json.loads(artifact(root,records_reference).read_text());cases=[]
    for profile in ['auto','truck','bicycle','pedestrian']:
        mainland=None
        for key,way in sorted(records['ways'].items(),key=lambda x:int(x[0])):
            points=[records['nodes'][str(n)]['coordinates']for n in way['refs']]
            mainland=segment_control(key,way['refs'],points,way['tags'],profile)
            if mainland is not None:break
        legacy.require(mainland is not None,'MAINLAND_CONTROL_REQUIRED')
        selected=0
        for component in proof['closed_road_components']:
            for road in sorted(component['roads'],key=lambda r:int(r['way_id'])):
                control=segment_control(road['way_id'],road['source_node_ids'],road['coordinates'],road['routing_tags'],profile)
                if control is None:continue
                selected+=1
                cases.append(dict(id='source_disconnected_'+profile+'_'+str(selected),profile=profile,
                    workload='unreachable',expected_no_route=True,component_root_node_id=component['root_node_id'],
                    locations=[control['locations'][0],mainland['locations'][0]],controls=[control,mainland]))
                break
            if selected==2:break
        legacy.require(selected==2,'INSUFFICIENT_CLOSED_SOURCE_COMPONENTS')
    corpus=dict(schema_version=1,scope='source_closed_component_negative_references',source_admitted=False,
                production_ready=False,original_P09_T030_complete=False,source_sha256=proof['source_sha256'],
                component_review=component_reference,records=records_reference,cases=cases,
                limits=dict(radius_metres=1,search_cutoff_metres=1,minimum_reachability=0),
                expectation_scope='Conservative complete-way source-relative disconnection, with independently source-aligned positive controls at both endpoints; no current road-law/source-admission claim.')
    validate_corpus(root,corpus)
    return corpus


def prepare_close_components(root,component_reference,records_reference,profiles):
    proof=json.loads(artifact(root,component_reference).read_text());cases=[]
    for profile in profiles:
        choices=[]
        for component in proof['closed_road_components']:
            for road in sorted(component['roads'],key=lambda r:int(r['way_id'])):
                control=segment_control(road['way_id'],road['source_node_ids'],road['coordinates'],road['routing_tags'],profile)
                if control is not None:choices.append((component['root_node_id'],control));break
        pairs=[]
        for i,(left,a)in enumerate(choices):
            for right,b in choices[i+1:]:
                x,y=a['locations'][0],b['locations'][0]
                distance=Geodesic.WGS84.Inverse(x['lat'],x['lon'],y['lat'],y['lon'])['s12']
                if distance<=25000:pairs.append((distance,left,right,a,b))
        legacy.require(pairs,'NEARBY_CLOSED_COMPONENTS_REQUIRED')
        distance,left,right,a,b=min(pairs,key=lambda p:p[:3])
        for index,(start,end,origin,target)in enumerate([(left,right,a,b),(right,left,b,a)],1):
            cases.append(dict(id='source_nearby_disconnected_'+profile+'_'+str(index),profile=profile,workload='unreachable',
                expected_no_route=True,component_root_node_id=start,target_component_root_node_id=end,
                locations=[origin['locations'][0],target['locations'][0]],controls=[origin,target],direct_metres=distance))
    corpus=dict(schema_version=1,scope='source_closed_component_negative_references',source_admitted=False,
        production_ready=False,original_P09_T030_complete=False,source_sha256=proof['source_sha256'],
        component_review=component_reference,records=records_reference,cases=cases,expected_profiles=profiles,
        selection='Closest independently closed source components within25km; engine output never determines disconnection.',
        limits=dict(radius_metres=1,search_cutoff_metres=1,minimum_reachability=0))
    validate_corpus(root,corpus);return corpus


def validate_corpus(root,corpus):
    legacy.require(corpus.get('scope')=='source_closed_component_negative_references'
                   and corpus.get('source_admitted')is False,'INVALID_NEGATIVE_SCOPE')
    proof=json.loads(artifact(root,corpus['component_review']).read_text())
    legacy.require(proof.get('status')=='passed_complete_region_component_review'
                   and proof.get('source_sha256')==corpus['source_sha256']
                   and proof.get('original_ways_scanned')==30101478
                   and proof.get('source_nodes_processed')==261587745
                   and proof.get('review_window_wgs84')==[92,6,94,14], 'COMPLETE_COMPONENT_REVIEW_REQUIRED')
    records=json.loads(artifact(root,corpus['records']).read_text())
    legacy.require(records['source_sha256']==corpus['source_sha256'],'SOURCE_CHANGED')
    ids=set();requests=set()
    for case in corpus['cases']:
        legacy.require(case['id']not in ids and case['profile']in legacy.PROFILES,'INVALID_NEGATIVE_CASE');ids.add(case['id'])
        components=[c for c in proof['closed_road_components']if c['root_node_id']==case['component_root_node_id']]
        legacy.require(len(components)==1,'CLOSED_SOURCE_COMPONENT_REQUIRED')
        road=[w for w in components[0]['roads']if w['way_id']==case['controls'][0]['way_id']]
        legacy.require(len(road)==1,'SOURCE_COMPONENT_ROAD_REQUIRED');road=road[0]
        expected=segment_control(road['way_id'],road['source_node_ids'],road['coordinates'],road['routing_tags'],case['profile'])
        legacy.require(expected is not None and case['controls'][0]==expected,'SOURCE_ENDPOINT_CHANGED')
        target=case['controls'][1]
        if 'target_component_root_node_id'in case:
            legacy.require(case['target_component_root_node_id']!=case['component_root_node_id'],'DISTINCT_COMPONENTS_REQUIRED')
            components=[c for c in proof['closed_road_components']if c['root_node_id']==case['target_component_root_node_id']]
            legacy.require(len(components)==1,'CLOSED_TARGET_COMPONENT_REQUIRED')
            roads=[w for w in components[0]['roads']if w['way_id']==target['way_id']]
            legacy.require(len(roads)==1,'SOURCE_TARGET_ROAD_REQUIRED');way=roads[0]
            expected=segment_control(way['way_id'],way['source_node_ids'],way['coordinates'],way['routing_tags'],case['profile'])
        else:
            way=records['ways'][target['way_id']]
            points=[records['nodes'][str(n)]['coordinates']for n in way['refs']]
            expected=segment_control(target['way_id'],way['refs'],points,way['tags'],case['profile'])
            point=target['locations'][0]
            legacy.require(not(92<=point['lon']<=94 and 6<=point['lat']<=14),'TARGET_MUST_BE_OUTSIDE_CLOSED_WINDOW')
        legacy.require(expected is not None and target==expected,'SOURCE_TARGET_CHANGED')
        locations=[c['locations'][0]for c in case['controls']]
        legacy.require(case['locations']==locations and case['expected_no_route']is True,'NEGATIVE_EXPECTATION_CHANGED')
        identity=json.dumps([case['profile'],locations],sort_keys=True)
        legacy.require(identity not in requests,'DUPLICATE_CASE_REQUEST');requests.add(identity)
    profiles=set(corpus.get('expected_profiles',sorted(legacy.PROFILES)))
    legacy.require(profiles and profiles<=legacy.PROFILES and 4<=len(ids)<=16
                   and {c['profile']for c in corpus['cases']}==profiles,'NEGATIVE_PROFILES_REQUIRED')


def check_row(row,case):
    legacy.require(row.get('status')=='observed'and row.get('response_class')=='no_route'
                   and row.get('http_status')==400 and row.get('engine_code')==442,'DISCONNECTED_ROUTE_NOT_OBSERVED')
    controls=row.get('controls',[])
    legacy.require(len(controls)==2 and all(c.get('status')=='passed_source_segment_control'for c in controls),'ENDPOINT_CONTROLS_REQUIRED')
    for control in controls:
        legacy.require(set(control['source_alignment'])=={'max_source_error_m','max_backtrack_m','max_endpoint_error_m'}
                       and all(type(v)in(int,float)and math.isfinite(v)and 0<=v<=2 for v in control['source_alignment'].values()),'INVALID_SOURCE_CONTROL')
    return dict(status='passed_source_disconnected',http_status=400,engine_code=442,controls=controls)


# Preserve the exact existing bounded HTTP, geometry and error classifiers.
NATIVE=(legacy.NATIVE.split('engine=subprocess.Popen',1)[0]+'\n'+inspect.getsource(classify)+'\n'+inspect.getsource(source_alignment))+r'''
import os,urllib.error
RUN=os.environ['MAPS_QA_RUN_ID']
def response(body):
 request=urllib.request.Request('http://127.0.0.1:8002/route',data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
 try:
  with opener.open(request,timeout=10)as r:status=r.status;raw=r.read(2097153)
 except urllib.error.HTTPError as r:status=r.code;raw=r.read(2097153)
 if len(raw)>2097152:raise RuntimeError('RESPONSE_LIMIT')
 return status,json.loads(raw)
def request(locations,profile):
 return {'locations':[dict(p,minimum_reachability=0,radius=1,search_cutoff=1)for p in locations],
         'costing':profile,'units':'kilometers','alternates':0}
engine=subprocess.Popen(['valhalla_service','/output/valhalla.json','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
started=time.monotonic()
try:
 for attempt in range(100):
  try:fetch('status');break
  except OSError:time.sleep(.1)
 else:raise RuntimeError('NATIVE_NOT_READY')
 for case in json.load(open('/qa/corpus.json'))['cases']:
  at=time.monotonic();row=dict(operation='source_corridor_native',stage='endpoint_controls',run_id=RUN,case_id=case['id'],profile=case['profile'],controls=[])
  try:
   for control in case['controls']:
    control_at=time.monotonic();body=fetch('route',request(control['locations'],case['profile']))
    trip=body['trip']
    if trip.get('units')!='kilometers'or len(trip['legs'])!=1:raise RuntimeError('INVALID_ROUTE')
    encoded=trip['legs'][0]['shape'];geometry=shape(encoded)
    metrics=source_alignment(geometry,control['source_segment'],control['locations'])
    attrs=fetch('trace_attributes',{'encoded_polyline':encoded,'shape_match':'edge_walk','costing':case['profile'],'filters':{'action':'include','attributes':['edge.way_id']}})
    if not attrs.get('edges')or {str(e['way_id'])for e in attrs['edges']}!={control['way_id']}:raise RuntimeError('CONTROL_WAY_MISMATCH')
    row['controls'].append(dict(status='passed_source_segment_control',way_id=control['way_id'],source_alignment=metrics,elapsed_ms=(time.monotonic()-control_at)*1000))
   row['stage']='disconnected';route_at=time.monotonic()
   status,body=response(request(case['locations'],case['profile']))
   row.update(status='observed',error_kind='none',http_status=status,response_class=classify(status,body),
              engine_code=body.get('error_code')if isinstance(body,dict)and type(body.get('error_code'))is int else None,route_ms=(time.monotonic()-route_at)*1000)
  except Exception as error:
   known={'INVALID_ROUTE','SOURCE_PATH_INVALID','SOURCE_PATH_MISMATCH','CONTROL_WAY_MISMATCH','INVALID_SHAPE','SHAPE_LIMIT','RESPONSE_LIMIT','REDIRECT_REFUSED'}
   row.update(status='failed',error_kind=str(error)if isinstance(error,RuntimeError)and str(error)in known else'ENDPOINT_OR_NATIVE_UNAVAILABLE')
  row['elapsed_ms']=(time.monotonic()-at)*1000;print(json.dumps(row),flush=True)
 print(json.dumps(dict(operation='source_corridor_summary',run_id=RUN,stage='complete',memory_peak_bytes=int(open('/sys/fs/cgroup/memory.peak').read()),cpu_stat=open('/sys/fs/cgroup/cpu.stat').read(),elapsed_seconds=time.monotonic()-started,engine_queue_depth=None,client_queue_depth=0)),flush=True)
finally:
 engine.terminate()
 try:engine.wait(timeout=3)
 except subprocess.TimeoutExpired:engine.kill();engine.wait(timeout=3)
'''

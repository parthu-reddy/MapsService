#!/usr/bin/env python3
"""Bounded native observations and independent original-way geometry review.

This is source-consistency engineering, not reviewed India acceptance. The source
corridor witnesses and tag policy must be pinned before the native invocation.
"""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import math
import secrets
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/national'),str(ROOT/'scripts/dev')]
import verify_routing as legacy
from reviewed_routes import cleanup_owned, percentiles
from corridor_references import access_direction
from owned_process import run, install_cancellation


NATIVE=legacy.NATIVE.split('engine=subprocess.Popen',1)[0]+r'''
import os
RUN=os.environ['MAPS_QA_RUN_ID']
engine=subprocess.Popen(['valhalla_service','/output/valhalla.json','1'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
started=time.monotonic()
try:
 for attempt in range(100):
  try:fetch('status');break
  except OSError:time.sleep(.1)
 else:raise RuntimeError('NATIVE_NOT_READY')
 for case in json.load(open('/qa/corpus.json'))['cases']:
  at=time.monotonic();row=dict(operation='source_corridor_native',stage='observe',run_id=RUN,case_id=case['id'],profile=case['profile'])
  try:
   locations=[dict(p,minimum_reachability=0)for p in case['locations']]
   body=fetch('route',{'locations':locations,'costing':case['profile'],'units':'kilometers','alternates':0})
   row['route_ms']=(time.monotonic()-at)*1000
   trip=body['trip']
   if trip['units']!='kilometers' or len(trip['legs'])!=1:raise RuntimeError('INVALID_ROUTE')
   encoded=trip['legs'][0]['shape'];geometry=shape(encoded)
   attributes=fetch('trace_attributes',{'encoded_polyline':encoded,'shape_match':'edge_walk','costing':case['profile'],
      'filters':{'action':'include','attributes':['shape','edge.way_id','edge.begin_shape_index','edge.end_shape_index']}})
   row.update(status='observed',error_kind='none',metres=trip['summary']['length']*1000,
      geometry=geometry,trace_geometry=shape(attributes['shape']),edges=attributes['edges'])
  except Exception as error:
   code=str(error) if isinstance(error,RuntimeError) and str(error) in {'INVALID_ROUTE','INVALID_SHAPE','SHAPE_LIMIT','RESPONSE_LIMIT','REDIRECT_REFUSED'}else 'NATIVE_RESPONSE_UNAVAILABLE'
   row.update(status='failed',error_kind=code)
  row['elapsed_ms']=(time.monotonic()-at)*1000;print(json.dumps(row),flush=True)
 print(json.dumps(dict(operation='source_corridor_summary',run_id=RUN,stage='complete',
     memory_peak_bytes=int(open('/sys/fs/cgroup/memory.peak').read()),cpu_stat=open('/sys/fs/cgroup/cpu.stat').read(),
     elapsed_seconds=time.monotonic()-started,engine_queue_depth=None,client_queue_depth=0)),flush=True)
finally:
 engine.terminate()
 try:engine.wait(timeout=3)
 except subprocess.TimeoutExpired:engine.kill();engine.wait(timeout=3)
'''


def alignment(row, case, records):
    from shapely.geometry import LineString, Point
    from shapely.ops import unary_union
    legacy.require(row.get('status')=='observed','NATIVE_CASE_UNAVAILABLE')
    geometry,trace=row['geometry'],row['trace_geometry'];edges=row['edges']
    legacy.require(len(geometry)>=2 and len(trace)>=2 and bool(edges),'PATH_EVIDENCE_REQUIRED')
    legacy.require(all(isinstance(p,list) and len(p)==2 and all(type(v)in(int,float)and math.isfinite(v)for v in p)
                       and abs(p[0])<=180 and abs(p[1])<=85 for p in geometry+trace),'INVALID_GEOMETRY')
    latitude=sum(p[1]for p in geometry)/len(geometry);scale=math.cos(math.radians(latitude))
    project=lambda p:(p[0]*111319.49079327358*scale,p[1]*111319.49079327358)
    route=LineString([project(p)for p in geometry]);walk=LineString([project(p)for p in trace])
    legacy.require(route.hausdorff_distance(walk)<=2,'TRACE_GEOMETRY_CHANGED')
    unknown=sorted({str(e.get('way_id'))for e in edges}-{*records['ways']},key=int)
    if unknown:return dict(status='source_reference_incomplete',unknown_way_ids=unknown)
    lines=[];maximum=0;backtrack=0;last_end=0
    for edge in edges:
        key=str(edge['way_id']);way=records['ways'][key]
        begin,end=edge.get('begin_shape_index'),edge.get('end_shape_index')
        legacy.require(type(begin)is int and type(end)is int and 0<=begin<end<len(trace)
                       and begin==last_end,'INCOMPLETE_EDGE_GEOMETRY')
        last_end=end
        direction,reason=access_direction(way['tags'],case['profile'])
        if reason:return dict(status='source_access_unreviewed',way_id=key,reason=reason)
        if any(records['nodes'][str(n)]['tags'].get('barrier')not in[None,'no']for n in way['refs']):
            return dict(status='source_access_unreviewed',way_id=key,reason='barrier_unreviewed')
        restriction={str(m['ref'])for r in records.get('restrictions',[])for m in r['members']if m['type']=='w'}
        if key in restriction:return dict(status='source_access_unreviewed',way_id=key,reason='turn_restriction_unreviewed')
        line=LineString([project(records['nodes'][str(n)]['coordinates'])for n in way['refs']]);lines.append(line)
        segment=LineString([project(p)for p in trace[begin:end+1]])
        error=segment.difference(line.buffer(2))
        legacy.require(error.is_empty,'SOURCE_INTERIOR_MISMATCH')
        maximum=max(maximum,max(line.distance(Point(project(p)))for p in trace[begin:end+1]))
        progress=[line.project(Point(project(p)))for p in trace[begin:end+1]]
        if direction:
            changes=[(b-a)*direction for a,b in zip(progress,progress[1:])]
            if way['refs'][0]==way['refs'][-1]:
                # A closed way's source origin is arbitrary. Crossing that
                # origin in the allowed direction is not a reversal.
                changes=[change+line.length if change < -line.length/2 else change for change in changes]
            backtrack=max(backtrack,max([0]+[-change for change in changes if change<0]))
            legacy.require(backtrack<=2,'SOURCE_ONEWAY_MISMATCH')
    legacy.require(last_end==len(trace)-1,'INCOMPLETE_EDGE_GEOMETRY')
    legacy.require(route.difference(unary_union(lines).buffer(2)).is_empty,'SOURCE_INTERIOR_MISMATCH')
    return dict(status='passed_source_path_alignment',source_ways=len({str(e['way_id'])for e in edges}),
                edges=len(edges),max_source_error_m=maximum,max_backtrack_m=backtrack)


def reuse_observations(root, path, expected, corpus, build_name, build_sha, policy_name, policy_sha):
    """Reuse actual observations only for identical requests, graph and native code."""
    legacy.require(path.absolute().is_relative_to(root.resolve()),'UNSAFE_OBSERVATION_REFERENCE')
    parent=legacy.document(path.absolute(),2<<20,expected)
    legacy.require(parent.get('native_exit_code')==0 and parent.get('errors')==[], 'FAILED_NATIVE_OBSERVATIONS')
    inputs=parent['inputs_sha256']
    legacy.require(inputs.get(build_name)==build_sha and inputs.get(policy_name)==policy_sha,
                   'OBSERVATION_GRAPH_CHANGED')
    old=[name for name in inputs if name.endswith('/corpus.json')]
    legacy.require(len(old)==1 and not Path(old[0]).is_absolute() and '..' not in Path(old[0]).parts,
                   'OBSERVATION_CORPUS_REQUIRED')
    old_corpus=legacy.document(root/old[0],8<<20,inputs[old[0]])
    legacy.require(old_corpus['cases']==corpus['cases'] and old_corpus['source_sha256']==corpus['source_sha256'],
                   'OBSERVATION_REQUESTS_CHANGED')
    native_path=path.parent/'native.py';stdout=path.parent/'native.stdout'
    legacy.regular(native_path.absolute());legacy.regular(stdout.absolute())
    legacy.require(legacy.sha(native_path)==parent['artifacts_sha256']['native.py']==hashlib.sha256(NATIVE.encode()).hexdigest(),
                   'NATIVE_OBSERVATION_CODE_CHANGED')
    legacy.require(stdout.stat().st_size<=64<<20 and legacy.sha(stdout)==parent['artifacts_sha256']['native.stdout'],
                   'NATIVE_OBSERVATIONS_CHANGED')
    return stdout.read_text(),parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ['build','policy','corpus','output']:parser.add_argument('--'+key,type=Path,required=True)
    for key in ['build','policy','corpus']:parser.add_argument('--'+key+'-sha256',required=True)
    parser.add_argument('--observations',type=Path,help='Exact prior native report: reuse responses, never copy them into source expectations')
    parser.add_argument('--observations-sha256')
    parser.add_argument('--disconnected',action='store_true',help='Complete original-source component negative references, with positive endpoint controls')
    a=parser.parse_args();install_cancellation();at=time.monotonic();rid=secrets.token_hex(8)
    out=a.output.absolute();legacy.require(out==out.resolve()and out.is_relative_to(ROOT/'evidence')and not out.exists(),'UNSAFE_OUTPUT');out.mkdir(parents=True)
    report=dict(status='failed',operation='source_corridor_native_review',stage='preflight',run_id=rid,
                errors=[],source_admitted=False,production_ready=False,original_P09_T030_complete=False)
    name='maps-routing-qa-'+rid;owned=False
    try:
        corpus=legacy.document(a.corpus.absolute(),8<<20,a.corpus_sha256)
        native_code=NATIVE
        if a.disconnected:
            from disconnected_references import NATIVE as native_code, validate_corpus, check_row
            legacy.require(not a.observations,'NEGATIVE_OBSERVATION_REUSE_UNSUPPORTED')
            validate_corpus(ROOT,corpus)
        legacy.require(corpus.get('scope')==('source_closed_component_negative_references'if a.disconnected else'source_corridor_witnesses_before_native_run')
                       and corpus.get('source_admitted')is False and 1<=len(corpus['cases'])<=16,'INVALID_CORPUS')
        ref=corpus['records'];records_path=ROOT/ref['path'];records=legacy.document(records_path,64<<20,ref['sha256'])
        legacy.require(records['source_sha256']==corpus['source_sha256'],'SOURCE_CHANGED')
        graph=legacy.verify_graph(a.build.absolute(),a.build_sha256,a.policy.absolute(),a.policy_sha256)
        legacy.require(graph['source_sha256']==corpus['source_sha256'],'SOURCE_CHANGED')
        (out/'corpus.json').write_bytes(a.corpus.read_bytes());(out/'native.py').write_text(native_code)
        argv=['docker','run','--name',name,'--label','mapsservice.routing.qa='+name,'--platform','linux/arm64',
              '--pull','never','--network','none','--read-only','--memory','512m','--memory-swap','512m',
              '--cpus','1','--pids-limit','128','--cap-drop','ALL','--security-opt','no-new-privileges:true',
              '--tmpfs','/tmp:rw,size=16m','--mount','type=bind,src='+str(a.build.absolute())+',dst=/output,readonly',
              '--mount','type=bind,src='+str(out)+',dst=/qa,readonly','--env','MAPS_QA_RUN_ID='+rid,
              '--entrypoint','python3',legacy.IMAGE,'/qa/native.py']
        if a.observations:
            legacy.require(bool(a.observations_sha256),'OBSERVATION_DIGEST_REQUIRED')
            stdout,parent=reuse_observations(ROOT,a.observations,a.observations_sha256,corpus,
                str((a.build.absolute()/'build.json').relative_to(ROOT)),a.build_sha256,
                str(a.policy.absolute().relative_to(ROOT)),a.policy_sha256)
            code=0;stderr='';report['native_reuse']=dict(path=str(a.observations),sha256=a.observations_sha256,
                identical_requests=True,identical_graph_and_native_code=True,fresh_native_execution=False)
        else:
            owned=True;native=run(argv,cwd=ROOT,timeout=180,grace=3);stdout,stderr,code=native.stdout,native.stderr,native.returncode
        (out/'native.stdout').write_text(stdout);(out/'native.stderr').write_text(stderr)
        report.update(native_argv=argv if not a.observations else parent['native_argv'],native_exit_code=code,inputs_sha256={str(p.relative_to(ROOT)):legacy.sha(p)
            for p in [Path(__file__).resolve(),ROOT/'scripts/national/corridor_references.py',*([ROOT/'scripts/national/disconnected_references.py']if a.disconnected else[]),ROOT/'scripts/national/verify_routing.py',
                      ROOT/'scripts/national/reviewed_routes.py',ROOT/'scripts/dev/owned_process.py',a.corpus.absolute(),
                      a.policy.absolute(),a.build.absolute()/'build.json',records_path]})
        if a.observations:report['inputs_sha256'][str(a.observations.absolute().relative_to(ROOT))]=a.observations_sha256
        legacy.require(code==0,'NATIVE_EXECUTION_FAILED')
        observed=[json.loads(line)for line in stdout.splitlines()if line.startswith('{')]
        rows=[r for r in observed if r.get('operation')=='source_corridor_native']
        summary=[r for r in observed if r.get('operation')=='source_corridor_summary']
        observed_run=parent['run_id'] if a.observations else rid
        legacy.require(len(summary)==1 and [r['case_id']for r in rows]==[c['id']for c in corpus['cases']]
                       and all(r['run_id']==observed_run for r in rows),'CASE_INVENTORY_CHANGED')
        checks=[]
        for row,case in zip(rows,corpus['cases']):
            check=dict(case_id=case['id'],profile=case['profile'],route_ms=row.get('route_ms'),elapsed_ms=row.get('elapsed_ms'))
            try:
                if a.disconnected:
                    check.update(check_row(row,case));checks.append(check);continue
                metrics=alignment(row,case,records)
                legacy.require(type(row['metres'])in(int,float)and math.isfinite(row['metres'])
                               and case['source_connectivity_witness']['direct_metres']*.99<=row['metres']<=
                               case['source_connectivity_witness']['source_path_metres']*1.5+500,'DISTANCE_ENVELOPE')
                # Independent geographic endpoints; native output never supplies expected answers.
                endpoint_errors=[]
                for point,target in zip([row['geometry'][0],row['geometry'][-1]],case['locations']):
                    from geographiclib.geodesic import Geodesic
                    endpoint_errors.append(Geodesic.WGS84.Inverse(point[1],point[0],target['lat'],target['lon'])['s12'])
                legacy.require(max(endpoint_errors)<=50,'ENDPOINT_MISMATCH')
                check.update(metrics,metres=row['metres'],endpoint_errors_m=endpoint_errors)
            except legacy.Refusal as error:check.update(status='failed',error_kind=str(error))
            checks.append(check)
        if not a.observations:legacy.verify_graph(a.build.absolute(),a.build_sha256,a.policy.absolute(),a.policy_sha256)
        legacy.require(legacy.sha(a.corpus)==a.corpus_sha256 and legacy.sha(records_path)==ref['sha256'],'REFERENCE_CHANGED')
        report.update(cases=checks,native_summary=summary[0],route_ms_percentiles=percentiles([r['route_ms']for r in rows if 'route_ms'in r]),
                      unknown_source_way_ids=sorted({w for c in checks for w in c.get('unknown_way_ids',[])},key=int),
                      graph_manifest_sha256=graph['graph_manifest_sha256'],stage='complete')
        passing=all(c['status']==('passed_source_disconnected'if a.disconnected else'passed_source_path_alignment')for c in checks)
        report['status']='passed_source_corridor_native_review'if passing else 'completed_with_reference_or_product_findings'
        legacy.require(summary[0]['memory_peak_bytes']<=512<<20,'NATIVE_MEMORY_BUDGET')
    except Exception as error:
        report['status']='failed'
        report['errors'].append(str(error)if isinstance(error,legacy.Refusal)else'NATIVE_REVIEW_UNAVAILABLE')
    finally:
        if owned:
            try:report['owned_cleanup']=cleanup_owned(name)
            except legacy.Refusal as error:
                report['status']='failed';report['errors'].append(str(error))
    report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    report['artifacts_sha256']={p.name:legacy.sha(p)for p in out.iterdir()if p.is_file()}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in ['status','operation','stage','run_id','errors','elapsed_seconds']}))
    return report['status']!='passed_source_corridor_native_review'


if __name__=='__main__':
    try:raise SystemExit(main())
    except legacy.Refusal as error:
        print(json.dumps(dict(status='failed',operation='source_corridor_native_review',stage='preflight',error_kind=str(error))))
        raise SystemExit(1)

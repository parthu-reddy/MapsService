#!/usr/bin/env python3
"""Independent source-path witnesses for bounded longer routing checks.

The graph contains original relation-member roads only. Its paths demonstrate
dated-source connectivity under a conservative explicit tag interpretation;
they do not assert the globally fastest route or admit real-world road law.
"""
from collections import Counter, defaultdict
from pathlib import Path
import argparse
import heapq
import json
import math
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'scripts/national'),str(ROOT/'.tools/postal-math/lib/python3.12/site-packages')]
from verify_routing import document, require, Refusal, sha
from geographiclib.geodesic import Geodesic


def access_direction(tags, profile):
    require(profile in {'auto','truck','bicycle','pedestrian'}, 'INVALID_PROFILE')
    if any(k.endswith(':conditional') for k in tags):return None, 'conditional_unreviewed'
    if tags.get('highway') not in {'motorway','motorway_link','trunk','trunk_link','primary','primary_link',
                                'secondary','secondary_link','tertiary','tertiary_link','residential','service','unclassified',
                                *({'footway','pedestrian','steps'}if profile=='pedestrian'else set())}:
        return None, 'road_class_unreviewed'
    keys=['access']
    if profile in {'auto','truck'}:keys+=['vehicle','motor_vehicle','motorcar']
    if profile=='truck':keys+=['hgv']
    if profile=='bicycle':keys+=['vehicle','bicycle']
    if profile=='pedestrian':keys+=['foot']
    value='yes'
    for key in keys:
        if key in tags:value=tags[key]
    if value not in {'yes','designated','permissive'}:return None, 'access_prohibited_or_unreviewed'
    if profile in {'bicycle','pedestrian'} and tags['highway'].startswith('motorway'):
        explicit='bicycle' if profile=='bicycle' else 'foot'
        if tags.get(explicit) not in {'yes','designated','permissive'}:return None,'motorway_access_unreviewed'
    if profile=='truck' and any(k in tags for k in ['maxheight','maxweight','maxaxleload','maxwidth','maxlength']):
        return None,'vehicle_dimensions_unreviewed'
    if profile=='pedestrian':return 0,None
    value=tags.get('oneway','yes' if tags.get('junction')=='roundabout' else 'no')
    if profile=='bicycle':value=tags.get('oneway:bicycle',value)
    if value in {'yes','1','true'}:return 1,None
    if value=='-1':return -1,None
    if value in {'no','0','false'}:return 0,None
    return None,'oneway_unreviewed'


def make_graph(records, profile, distances=None):
    graph=defaultdict(list); excluded=Counter(); distances={} if distances is None else distances
    restricted={str(m['ref']) for r in records.get('restrictions',[]) for m in r['members'] if m['type']=='w'}
    for way_id,way in records['ways'].items():
        if way_id in restricted:excluded['turn_restriction_unreviewed']+=1;continue
        direction,reason=access_direction(way['tags'],profile)
        if reason:excluded[reason]+=1;continue
        refs=[str(n) for n in way['refs']]
        if any(records['nodes'][n]['tags'].get('barrier') not in [None,'no'] for n in refs):
            excluded['barrier_unreviewed']+=1;continue
        for left,right in zip(refs,refs[1:]):
            if left==right:continue
            a,b=[records['nodes'][n]['coordinates'] for n in [left,right]]
            key=tuple(sorted([left,right]))
            if key not in distances:distances[key]=Geodesic.WGS84.Inverse(a[1],a[0],b[1],b[0])['s12']
            distance=distances[key]
            require(math.isfinite(distance) and distance>0,'INVALID_SOURCE_EDGE')
            if direction>=0:graph[left].append((right,way_id,distance))
            if direction<=0:graph[right].append((left,way_id,distance))
    return dict(graph),dict(excluded),distances


def path_witness(graph,nodes,start,min_direct_metres=55000):
    heap=[(0,start)];best={start:0};previous={};a=nodes[start]['coordinates']
    while heap:
        distance,node=heapq.heappop(heap)
        if distance!=best[node]:continue
        b=nodes[node]['coordinates']
        direct=Geodesic.WGS84.Inverse(a[1],a[0],b[1],b[0])['s12']
        if direct>=min_direct_metres:
            path=[];cursor=node
            while cursor!=start:
                left,way_id,length=previous[cursor];path.append(dict(from_node=left,to_node=cursor,way_id=way_id,metres=length));cursor=left
            path.reverse()
            return dict(start_node=start,end_node=node,direct_metres=direct,source_path_metres=distance,edges=path)
        for target,way_id,length in graph.get(node,[]):
            candidate=distance+length
            if candidate<best.get(target,float('inf')):
                best[target]=candidate;previous[target]=(node,way_id,length);heapq.heappush(heap,(candidate,target))
    return None


def components(graph):
    """Select connected source corridors, rather than unrelated geographic extremes."""
    undirected=defaultdict(set)
    for node,edges in graph.items():
        for target,_,_ in edges:undirected[node].add(target);undirected[target].add(node)
    remaining=set(undirected);result=[]
    while remaining:
        root=min(remaining,key=int);remaining.remove(root);seen={root};pending=[root]
        while pending:
            for target in undirected[pending.pop()]:
                if target in remaining:remaining.remove(target);seen.add(target);pending.append(target)
        result.append(seen)
    return sorted(result,key=lambda c:(-len(c),min(map(int,c))))


def prepare(records):
    cases=[];judgments={};distances={}
    require(1<=len(records['ways'])<=25000 and 1<=len(records['nodes'])<=500000,'REFERENCE_BUDGET')
    for profile in ['auto','truck','bicycle','pedestrian']:
        graph,excluded,distances=make_graph(records,profile,distances)
        require(bool(graph),'EMPTY_PROFILE_GRAPH')
        attempts=[]
        for group in components(graph)[:3]:
            ordered=sorted((n for n in group if n in graph),key=lambda n:tuple(records['nodes'][n]['coordinates'][::-1]))
            for index in range(0,len(ordered),max(1,len(ordered)//8)):
                start=ordered[index]
                if start not in attempts:attempts.append(start)
        selected=[]
        for start in attempts:
            witness=path_witness(graph,records['nodes'],start)
            if witness is None:continue
            key='source_long_'+profile+'_'+str(len(selected)+1)
            locations=[dict(lon=records['nodes'][n]['coordinates'][0],lat=records['nodes'][n]['coordinates'][1])
                       for n in [witness['start_node'],witness['end_node']]]
            cases.append(dict(id=key,profile=profile,locations=locations,workload='long',
                              source_connectivity_witness=witness,expectation='A dated-source corridor path exists; native route must be independently source-checked. Witness is not a claim of global optimality.'))
            selected.append(key)
            if len(selected)==2:break
        judgments[profile]=dict(graph_nodes=len(graph),directed_edges=sum(map(len,graph.values())),
                               excluded_ways=excluded,long_cases=selected)
    require(bool(cases),'NO_SOURCE_LONG_PATH')
    return cases,judgments


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--records',type=Path,required=True);parser.add_argument('--records-sha256',required=True)
    parser.add_argument('--output',type=Path,required=True);a=parser.parse_args();at=time.monotonic()
    out=a.output.absolute();require(out==out.resolve() and out.is_relative_to(ROOT/'evidence') and not out.exists(),'UNSAFE_OUTPUT');out.mkdir(parents=True)
    report=dict(status='failed',operation='source_corridor_reference',stage='prepare',run_id=out.name,
                errors=[],source_admitted=False,production_ready=False,original_P09_T030_complete=False)
    try:
        records=document(a.records.absolute(),64<<20,a.records_sha256);cases,judgments=prepare(records)
        corpus=dict(schema_version=1,scope='source_corridor_witnesses_before_native_run',source_sha256=records['source_sha256'],
                    records=dict(path=str(a.records.absolute().relative_to(ROOT)),sha256=a.records_sha256),cases=cases,
                    tag_policy='Specific profile tags override general access; ambiguous/conditional, vehicle-dimension, barrier and turn-restriction ways are excluded. Missing tags exercise declared default-source interpretation, not certified current law.',
                    source_admitted=False,production_ready=False)
        path=out/'corpus.json';path.write_text(json.dumps(corpus,separators=(',',':'))+'\n')
        report.update(status='passed_source_long_connectivity_preparation',cases=len(cases),profiles=judgments,
                      min_direct_metres=min(c['source_connectivity_witness']['direct_metres'] for c in cases),
                      inputs_sha256={str(a.records.absolute().relative_to(ROOT)):a.records_sha256,
                                     str(Path(__file__).relative_to(ROOT)):sha(Path(__file__))},
                      artifacts_sha256={path.name:sha(path)},
                      limitations=['Corridor subset cannot prove global no-route or globally fastest path.',
                                   'Current-law/source-use/coverage admission remain separate.',
                                   'Native results and full workload resource acceptance are not supplied by this preparation.'])
    except Exception as error:report['errors'].append(str(error) if isinstance(error,Refusal) else 'SOURCE_REFERENCE_UNAVAILABLE')
    report['elapsed_seconds']=time.monotonic()-at;(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in ['status','operation','stage','run_id','errors','elapsed_seconds']}))
    return report['status']!='passed_source_long_connectivity_preparation'


if __name__=='__main__':
    try:raise SystemExit(main())
    except Refusal as error:
        print(json.dumps(dict(status='failed',operation='source_corridor_reference',stage='preflight',error_kind=str(error))))
        raise SystemExit(1)

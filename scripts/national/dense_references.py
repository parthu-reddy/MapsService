#!/usr/bin/env python3
"""Prepare dense-source routing probes from retained original city records."""
from collections import defaultdict
from pathlib import Path
import argparse
import json
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/national'))
from corridor_references import make_graph,path_witness
from verify_routing import document,require,Refusal,sha
from geographiclib.geodesic import Geodesic


def metres(a,b):
    return Geodesic.WGS84.Inverse(a[1],a[0],b[1],b[0])['s12']


def density_sites(records,graph):
    adjacency=defaultdict(set)
    for node,edges in graph.items():
        for target,_,_ in edges:adjacency[node].add(target);adjacency[target].add(node)
    junctions=[n for n,v in adjacency.items()if len(v)>=3]
    sites=[]
    for node in junctions:
        centre=records['nodes'][node]['coordinates']
        roads=[key for key,way in records['ways'].items()
               if any(metres(centre,records['nodes'][str(n)]['coordinates'])<=500 for n in way['refs'])]
        observed=sum(metres(centre,records['nodes'][n]['coordinates'])<=500 for n in junctions)
        if len(roads)>=10 and observed>=3 and node in graph:
            sites.append(dict(node=node,observed_source_ways_within_500m=len(roads),
                              observed_degree3_junctions_within_500m=observed))
    return sorted(sites,key=lambda s:(-s['observed_degree3_junctions_within_500m'],-s['observed_source_ways_within_500m'],int(s['node'])))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--records',type=Path,required=True);parser.add_argument('--records-sha256',required=True)
    parser.add_argument('--output',type=Path,required=True);a=parser.parse_args();at=time.monotonic()
    out=a.output.absolute();require(out==out.resolve()and out.is_relative_to(ROOT/'evidence')and not out.exists(),'UNSAFE_OUTPUT');out.mkdir(parents=True)
    report=dict(status='failed',operation='dense_source_references',stage='prepare',run_id=out.name,errors=[],
                source_admitted=False,production_ready=False,original_P09_T030_complete=False)
    try:
        records=document(a.records.absolute(),64<<20,a.records_sha256);cases=[];statistics={};distances={}
        for profile in ['auto','truck','bicycle','pedestrian']:
            graph,excluded,distances=make_graph(records,profile,distances);sites=density_sites(records,graph)
            statistics[profile]=dict(qualified_sites=len(sites),excluded_ways=excluded)
            selected=[]
            for site in sites:
                node=site['node'];centre=records['nodes'][node]['coordinates']
                if any(metres(centre,records['nodes'][old]['coordinates'])<100 for old in selected):continue
                witness=path_witness(graph,records['nodes'],node,300)
                if witness is None:continue
                locations=[dict(lon=records['nodes'][n]['coordinates'][0],lat=records['nodes'][n]['coordinates'][1])
                           for n in [witness['start_node'],witness['end_node']]]
                cases.append(dict(id='source_dense_'+profile+'_'+str(len(selected)+1),profile=profile,
                    locations=locations,workload='dense',source_density=site,source_connectivity_witness=witness,
                    expectation='Observe a route in a source-dense city network, then independently check every native edge against original ways.'))
                selected.append(node)
                if len(selected)==2:break
            require(len(selected)==2,'INSUFFICIENT_DENSE_REFERENCE_'+profile.upper())
        corpus=dict(schema_version=1,scope='source_corridor_witnesses_before_native_run',source_sha256=records['source_sha256'],
                    records=dict(path=str(a.records.absolute().relative_to(ROOT)),sha256=a.records_sha256),cases=cases,
                    source_admitted=False,production_ready=False,
                    density_definition='Observed lower bound: at least10originalways and3sourcejunctions of degree>=3 within500m; path endpoints>=300m apart. Not national completeness or a surveyed traffic-density claim.')
        path=out/'corpus.json';path.write_text(json.dumps(corpus,separators=(',',':'))+'\n')
        report.update(status='passed_dense_source_preparation',cases=len(cases),profile_statistics=statistics,
                      inputs_sha256={str(p.relative_to(ROOT)):sha(p)for p in [Path(__file__).resolve(),ROOT/'scripts/national/corridor_references.py',a.records.absolute()]},
                      artifacts_sha256={path.name:sha(path)})
    except Exception as error:report['errors'].append(str(error)if isinstance(error,Refusal)else'DENSE_REFERENCE_UNAVAILABLE')
    report['elapsed_seconds']=time.monotonic()-at;(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in ['status','operation','stage','run_id','errors','elapsed_seconds']}))
    return report['status']!='passed_dense_source_preparation'


if __name__=='__main__':
    try:raise SystemExit(main())
    except Refusal as error:
        print(json.dumps(dict(status='failed',operation='dense_source_references',stage='preflight',error_kind=str(error))))
        raise SystemExit(1)

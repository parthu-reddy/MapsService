#!/usr/bin/env python3
"""Independent original OSM oracles for bounded candidate IDs, native-filtered."""
import argparse
import datetime as dt
import importlib.metadata
import json
import os
from pathlib import Path
import resource
import secrets
import sys
import time

os.environ['OSMIUM_POOL_THREADS']='1'
import osmium
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/national'))
from verify_routing import require,Refusal,sha,regular,document
from routing_samples import Samples,metres,REGIONS
from owned_process import install_cancellation


class OriginalWays(osmium.SimpleHandler):
    def __init__(self,ids):
        super().__init__();self.ids=ids;self.rows={};self.refs=set()
    def way(self,way):
        require(way.id in self.ids,'NATIVE_FILTER_MISMATCH')
        refs=[node.ref for node in way.nodes]
        require(len(refs)<=2048,'SOURCE_REFERENCE_LIMIT')
        self.refs.update(refs);require(len(self.refs)<=10000,'SOURCE_REFERENCE_LIMIT')
        self.rows[way.id]={'tags':dict(way.tags),'refs':refs}


class OriginalNodes(osmium.SimpleHandler):
    def __init__(self,ids):
        super().__init__();self.ids=ids;self.rows={}
    def node(self,node):
        require(node.id in self.ids and node.location.valid(),'NATIVE_FILTER_MISMATCH')
        self.rows[node.id]=[node.location.lon,node.location.lat]


def original_samples(source,candidates):
    ids={int(identity) for region in candidates['regions'] for identity in region['way_ids']}
    require(1<=len(ids)<=96,'CANDIDATE_LIMIT')
    ways=OriginalWays(ids)
    ways.apply_file(str(source),locations=False,filters=[osmium.filter.IdFilter(ids)])
    require(set(ways.rows)==ids,'ORIGINAL_WAY_MISSING')
    nodes=OriginalNodes(ways.refs)
    nodes.apply_file(str(source),locations=False,filters=[osmium.filter.IdFilter(ways.refs)])
    require(set(nodes.rows)==ways.refs,'ORIGINAL_NODE_MISSING')
    sampler=Samples()
    for region in candidates['regions']:
        require(set(region)=={'region','centre','way_ids'} and region['region'] in ['delhi','mumbai','kolkata','chennai'],'INVALID_CANDIDATE')
        require(region['centre']==list(REGIONS[region['region']]),'INVALID_CANDIDATE')
        for identity in region['way_ids']:
            row=ways.rows[int(identity)];tags=row['tags']
            if tags.get('highway')!='residential' or not tags.get('name'):continue
            if any(tags.get(key,'yes') not in ('yes','designated','permissive') for key in ['access','vehicle','motor_vehicle','motorcar','hgv','bicycle','foot']):continue
            if tags.get('oneway','no')!='no' or tags.get('junction') or any(key.endswith(':conditional') for key in tags):continue
            if any(key in tags for key in ['maxheight','maxweight','maxaxleload','maxwidth','maxlength','ford','bridge','tunnel']) or tags.get('layer','0')!='0':continue
            for left,right in zip(row['refs'],row['refs'][1:]):
                a,b=nodes.rows[left],nodes.rows[right]
                centre=region['centre']
                if any(abs(point[i]-centre[i])>.03 for point in [a,b] for i in [0,1]):continue
                if not 60<=metres(a,b)<=250:continue
                start=[a[i]+.2*(b[i]-a[i]) for i in (0,1)];end=[a[i]+.8*(b[i]-a[i]) for i in (0,1)]
                sampler.selected[region['region']]={'osm_way_id':identity,'name':tags['name'],'source_node_ids':[str(left),str(right)],'source_segment':[a,b],'sample_points':[start,end],'direct_metres':metres(start,end),'tags':tags}
                break
            if region['region'] in sampler.selected:break
    return sampler.corpus(candidates['source_sha256']),sampler.selected,len(ways.rows),len(nodes.rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['source','candidates','evidence']:parser.add_argument('--'+name,type=Path,required=True)
    for name in ['source','candidates']:parser.add_argument('--'+name+'-sha256',required=True)
    args=parser.parse_args();at=time.monotonic();rid=secrets.token_hex(8)
    source,out=args.source.absolute(),args.evidence.absolute()
    require(not out.exists() and out.parent.resolve()==out.parent,'UNSAFE_EVIDENCE_OUTPUT');out.mkdir()
    install_cancellation()
    report={'status':'running','operation':'original_osm_indexed_route_samples','run_id':rid,'scope':'Independent original way/node samples; display is a candidate selector only, with selection bias and no completeness/legality admission','production_ready':False}
    stage='source_identity'
    try:
        require(importlib.metadata.version('osmium')=='4.3.2','PINNED_PARSER_REQUIRED');regular(source)
        require(source.stat().st_size<=2<<30 and sha(source)==args.source_sha256,'INPUT_IDENTITY_CHANGED');before=source.stat()
        candidates=document(args.candidates.absolute(),65536,args.candidates_sha256)
        require(candidates.get('schema_version')==1 and candidates.get('scope')=='display_candidate_ids_only_original_source_required' and candidates.get('source_sha256')==args.source_sha256 and len(candidates.get('regions',[]))==4,'INVALID_CANDIDATE')
        stage='native_filtered_originals';corpus,excerpts,ways,nodes=original_samples(source,candidates)
        after=source.stat();require((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns) and sha(source)==args.source_sha256,'INPUT_IDENTITY_CHANGED')
        (out/'corpus.json').write_text(json.dumps(corpus,indent=2)+'\n');(out/'source-excerpts.json').write_text(json.dumps(excerpts,indent=2)+'\n')
        report.update(status='passed_sample_oracles_only',selected_original_ways=ways,selected_original_nodes=nodes,cases=len(corpus['cases']),source_sha256=args.source_sha256,max_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024),inputs_sha256={str(source):args.source_sha256,str(args.candidates.absolute()):args.candidates_sha256,**{name:sha(ROOT/name) for name in ['scripts/national/routing_samples_indexed.py','scripts/national/routing_samples.py','scripts/national/verify_routing.py','experiments/P02/requirements-tools-darwin-arm64.lock']}},artifacts_sha256={name:sha(out/name) for name in ['corpus.json','source-excerpts.json']})
    except BaseException as error:report.update(status='failed',stage=stage,cause=str(error) if isinstance(error,Refusal) else 'SOURCE_INSPECTION_UNAVAILABLE')
    finally:
        report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat());(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['status','operation','run_id','stage','cause','elapsed_seconds'] if k in report}));return 0 if report['status']=='passed_sample_oracles_only' else 1


if __name__=='__main__':
    at,correlation=time.monotonic(),secrets.token_hex(8)
    try:raise SystemExit(main())
    except Refusal as error:
        print(json.dumps({'status':'failed','operation':'original_osm_indexed_route_samples','stage':'evidence_preflight','run_id':correlation,'elapsed_seconds':time.monotonic()-at,'cause':str(error)}));raise SystemExit(1)

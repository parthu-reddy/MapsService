#!/usr/bin/env python3
"""Bounded, read-only source connectivity references, independent of engines.

Extract road-route relation members from the retained original. A relation is a
candidate corridor, not proof that the road is connected, legally accessible or
complete. Original node/way/restriction records are retained before judgments.
"""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import resource
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'scripts/national'))
from verify_routing import document, regular, require, Refusal, sha

MAX_WAYS = 25000
MAX_NODES = 500000
MAX_SECONDS = 90


def road_reference(tags):
    if tags.get('route') != 'road':
        return False
    refs = {re.sub('[^A-Z0-9]', '', value.upper()) for value in tags.get('ref','').split(';')}
    return bool(refs & {'NH48','48','NH44','44'})


def selected_relations(relations):
    ways = set()
    for row in relations:
        require(road_reference(row['tags']), 'SOURCE_RELATION_MISMATCH')
        ways.update(member['ref'] for member in row['members'] if member['type'] == 'w')
    require(1 <= len(ways) <= MAX_WAYS, 'SOURCE_WAY_BUDGET')
    return ways


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--source-sha256', required=True)
    parser.add_argument('--stage', choices=['relations','ways','referenced-ways','nodes'], required=True)
    parser.add_argument('--previous', type=Path)
    parser.add_argument('--previous-sha256')
    parser.add_argument('--output', type=Path, required=True)
    args=parser.parse_args();at=time.monotonic();out=args.output.absolute()
    require(out == out.resolve() and out.is_relative_to(ROOT/'evidence') and not out.exists(), 'UNSAFE_OUTPUT')
    out.mkdir(parents=True)
    report=dict(status='failed',operation='independent_source_corridor',stage=args.stage,
                run_id=out.name,errors=[],source_admitted=False,production_ready=False,
                original_P09_T030_complete=False)
    try:
        os.environ['OSMIUM_POOL_THREADS']='1'
        # Bound libosmium's native producer/consumer buffers as well as Python
        # records. A single parser worker alone does not bound queued blobs.
        os.environ['OSMIUM_MAX_INPUT_QUEUE_SIZE']='2'
        os.environ['OSMIUM_MAX_OUTPUT_QUEUE_SIZE']='2'
        os.environ['OSMIUM_MAX_WORK_QUEUE_SIZE']='2'
        os.environ['OSMIUM_USE_POOL_THREADS_FOR_PBF_PARSING']='no'
        import osmium
        import importlib.metadata
        require(importlib.metadata.version('osmium') == '4.3.2', 'PINNED_PARSER_REQUIRED')
        source=args.source.absolute();regular(source)
        require(source.stat().st_size <= 2<<30 and sha(source) == args.source_sha256, 'SOURCE_CHANGED')
        before=source.stat();previous=None;inputs={str(source.relative_to(ROOT)):args.source_sha256}
        if args.stage != 'relations':
            require(args.previous is not None and args.previous_sha256 is not None, 'PREVIOUS_REQUIRED')
            previous=document(args.previous.absolute(),64<<20,args.previous_sha256)
            require(previous['source_sha256'] == args.source_sha256, 'SOURCE_CHANGED')
            inputs[str(args.previous.absolute().relative_to(ROOT))]=args.previous_sha256
        def checkpoint():
            require(time.monotonic()-at <= MAX_SECONDS, 'SOURCE_TIME_BUDGET')
            rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
            require(rss <= 1<<30, 'SOURCE_MEMORY_BUDGET')
        if args.stage == 'relations':
            class Relations(osmium.SimpleHandler):
                def __init__(self):super().__init__();self.rows=[]
                def relation(self, relation):
                    checkpoint();tags=dict(relation.tags)
                    if not road_reference(tags):return
                    members=[dict(type=m.type,ref=m.ref,role=m.role) for m in relation.members]
                    require(len(members)<=MAX_WAYS and len(self.rows)<128, 'SOURCE_RELATION_BUDGET')
                    self.rows.append(dict(id=relation.id,tags=tags,members=members))
            handler=Relations()
            handler.apply_file(osmium.io.File(str(source),'pbf'),locations=False,filters=[osmium.filter.TagFilter(('route','road'))])
            ids=selected_relations(handler.rows)
            data=dict(source_sha256=args.source_sha256,relations=handler.rows,way_ids=sorted(ids),
                      scope='original_relation_candidates_only_no_connectivity_or_legal_claim')
            report.update(relations=len(handler.rows),selected_ways=len(ids))
        elif args.stage in {'ways','referenced-ways'}:
            if args.stage == 'ways':ids=selected_relations(previous['relations'])
            else:
                require(previous.get('scope')=='native_observed_ids_original_source_review_only', 'INVALID_OBSERVED_SELECTION')
                ids=set(previous['way_ids']);require(1<=len(ids)<=2048 and all(type(i)is int and i>0 for i in ids),'SOURCE_WAY_BUDGET')
            rows={};refs=set()
            class Ways(osmium.SimpleHandler):
                def way(self, way):
                    checkpoint();require(way.id in ids,'SOURCE_WAY_FILTER_MISMATCH')
                    nodes=[n.ref for n in way.nodes];require(2<=len(nodes)<=4096,'SOURCE_WAY_NODE_BUDGET')
                    refs.update(nodes);require(len(refs)<=MAX_NODES,'SOURCE_NODE_BUDGET')
                    rows[str(way.id)]=dict(tags=dict(way.tags),refs=nodes)
            Ways().apply_file(osmium.io.File(str(source),'pbf'),locations=False,filters=[osmium.filter.IdFilter(ids)])
            require({int(i) for i in rows} == ids,'SOURCE_WAY_MISSING')
            data=dict(source_sha256=args.source_sha256,relations=previous.get('relations',[]),ways=rows,node_ids=sorted(refs),
                      scope='original_way_records_from_'+args.stage,
                      selection_scope='Native outputs select IDs only; all geometry/access facts are original-source observations, not copied native expectations.' if args.stage=='referenced-ways' else 'Original route-relation member selection.')
            report.update(ways=len(rows),selected_nodes=len(refs))
        else:
            ids=set(previous['node_ids']);require(1<=len(ids)<=MAX_NODES,'SOURCE_NODE_BUDGET');nodes={}
            class Nodes(osmium.SimpleHandler):
                def node(self, node):
                    checkpoint();require(node.id in ids and node.location.valid(),'SOURCE_NODE_FILTER_MISMATCH')
                    nodes[str(node.id)]=dict(coordinates=[node.location.lon,node.location.lat],tags=dict(node.tags))
            Nodes().apply_file(osmium.io.File(str(source),'pbf'),locations=False,filters=[osmium.filter.IdFilter(ids)])
            require({int(i) for i in nodes} == ids,'SOURCE_NODE_MISSING')
            wayids={int(i) for i in previous['ways']};restrictions=[]
            class Restrictions(osmium.SimpleHandler):
                def relation(self, relation):
                    checkpoint()
                    members=[dict(type=m.type,ref=m.ref,role=m.role) for m in relation.members]
                    if not any(m['type']=='w' and m['ref'] in wayids for m in members):return
                    require(len(restrictions)<50000,'SOURCE_RESTRICTION_BUDGET')
                    restrictions.append(dict(id=relation.id,tags=dict(relation.tags),members=members))
            Restrictions().apply_file(osmium.io.File(str(source),'pbf'),locations=False,filters=[osmium.filter.TagFilter(('type','restriction'))])
            data=dict(source_sha256=args.source_sha256,relations=previous['relations'],ways=previous['ways'],
                      nodes=nodes,restrictions=restrictions,scope='original_corridor_records_before_engine_execution')
            report.update(ways=len(previous['ways']),nodes=len(nodes),restrictions=len(restrictions))
        checkpoint();after=source.stat()
        require((before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==
                (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns) and sha(source)==args.source_sha256,
                'SOURCE_CHANGED')
        path=out/'records.json';path.write_text(json.dumps(data,separators=(',',':'))+'\n')
        inputs[str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__))
        report.update(status='passed_source_extraction',inputs_sha256=inputs,
                      artifacts_sha256={path.name:sha(path)},
                      parser_buffers={key:os.environ[key] for key in [
                          'OSMIUM_POOL_THREADS','OSMIUM_MAX_INPUT_QUEUE_SIZE','OSMIUM_MAX_OUTPUT_QUEUE_SIZE',
                          'OSMIUM_MAX_WORK_QUEUE_SIZE','OSMIUM_USE_POOL_THREADS_FOR_PBF_PARSING']},
                      peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024),
                      scope='Read-only source corridor extraction. Route relations need connectivity, direction/access/restriction and coverage review; not an accepted route, import, build or release.')
    except Exception as error:
        report['errors'].append(str(error) if isinstance(error,Refusal) else 'SOURCE_EXTRACTION_UNAVAILABLE')
        report['failure_kind'] = type(error).__name__ if type(error).__name__ in {
            'Refusal','TypeError','ValueError','RuntimeError','OSError','MemoryError'} else 'unexpected'
    report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    report['peak_rss_bytes'] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['status','operation','stage','run_id','errors','elapsed_seconds']}))
    return report['status'] != 'passed_source_extraction'


if __name__=='__main__':
    try:raise SystemExit(main())
    except Refusal as error:
        print(json.dumps(dict(status='failed',operation='independent_source_corridor',stage='preflight',error_kind=str(error))))
        raise SystemExit(1)

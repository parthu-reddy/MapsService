#!/usr/bin/env python3
"""Prepare short source-road references across six India observation windows.

Only candidate IDs come from display tiles. Original PBF way/node coordinates
and tags determine every expectation before native execution. These are dated
source consistency cases, not source admission/current road-law certification.
"""
from pathlib import Path
import argparse
import datetime as dt
import importlib.metadata
import json
import os
import resource
import sys
import time

os.environ['OSMIUM_POOL_THREADS']='1'
import osmium

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/national'))
from routing_samples_indexed import OriginalWays, OriginalNodes
from verify_routing import sha, require, document, Refusal, PROFILES
from owned_process import install_cancellation
# GeographicLib is pure Python. Reuse its already pinned local installation;
# pyosmium uses its own current Python interpreter and native extension.
sys.path.insert(0,str(ROOT/'.tools/postal-math/lib/python3.12/site-packages'))
import geographiclib
from geographiclib.geodesic import Geodesic

WINDOWS={'metro':[77.20,28.62],'rural':[75.225,26.625],
         'mountain':[77.19,32.24],'coast':[76.25,9.965],
         'island':[92.739,11.667],'border':[74.61,31.60]}


def prepare(rows, nodes, candidates):
    references=[]; excerpts={}; cases=[]
    for window in candidates['regions']:
        region=window['region']; require(window['centre']==WINDOWS[region],'WINDOW_CHANGED')
        selected=[]
        for identity in window['way_ids']:
            way=rows[int(identity)]; tags=way['tags']
            if tags.get('highway') not in {'residential','unclassified','service','tertiary','secondary'}:
                continue
            if tags.get('oneway','no')!='no' or tags.get('junction') or tags.get('layer','0')!='0':
                continue
            if any(k.endswith(':conditional') for k in tags):
                continue
            if any(tags.get(k,'yes') not in {'yes','designated','permissive'} for k in
                   ['access','vehicle','motor_vehicle','motorcar','hgv','bicycle','foot']):
                continue
            if any(k in tags for k in ['maxheight','maxweight','maxaxleload','maxwidth','maxlength',
                                      'ford','bridge','tunnel','construction','proposed']):
                continue
            eligible=[]
            for left,right in zip(way['refs'],way['refs'][1:]):
                a,b=nodes[left],nodes[right]
                if any(abs(point[i]-window['centre'][i])>.05 for point in [a,b] for i in [0,1]):
                    continue
                metres=Geodesic.WGS84.Inverse(a[1],a[0],b[1],b[0])['s12']
                if 30<=metres<=1500:
                    eligible.append((metres,left,right,a,b))
            if not eligible:
                continue
            _,left,right,a,b=max(eligible,key=lambda v:(v[0],-v[1],-v[2]))
            start,end=[[a[i]+t*(b[i]-a[i]) for i in [0,1]] for t in [.2,.8]]
            metres=Geodesic.WGS84.Inverse(start[1],start[0],end[1],end[0])['s12']
            excerpts[identity]=dict(region=region,tags=tags,node_ids=[str(left),str(right)],segment=[a,b])
            for profile in sorted(PROFILES):
                key=region+'_'+identity+'_'+profile
                case=dict(id=key,profile=profile,locations=[dict(lon=p[0],lat=p[1]) for p in [start,end]],
                          min_metres=max(1,metres*.97-2),max_metres=metres*1.03+2,
                          expected_way_ids=[identity])
                cases.append(case)
                references.append(dict(case=case,stratum=region,workload='short',
                    source_way_id=identity,source_node_ids=[str(left),str(right)],
                    expected_source_direction='forward',segment_fractions=[.2,.8],
                    independent_wgs84_metres=metres,
                    access_judgment='No explicit prohibitive or conditional tag in the original way. Dated source/default-profile consistency only; current road law not independently certified.'))
            selected.append(identity)
            if len(selected)==9:
                break
        require(len(selected)==9,'INSUFFICIENT_SOURCE_ROADS_'+region.upper())
    require(len(cases)==216 and len({c['id'] for c in cases})==216,'CASE_INVENTORY')
    return cases, references, excerpts


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ['source','candidates','output']:
        ap.add_argument('--'+name,type=Path,required=True)
    for name in ['source','candidates']:
        ap.add_argument('--'+name+'-sha256',required=True)
    a=ap.parse_args(); install_cancellation(); at=time.monotonic()
    out=a.output.resolve(); out.relative_to(ROOT/'evidence'); out.mkdir(parents=True,exist_ok=False)
    report=dict(status='failed',operation='stratified_source_references',stage='source_identity',
                run_id=out.name,errors=[],source_admitted=False,production_ready=False,
                original_P09_T030_complete=False)
    try:
        require(importlib.metadata.version('osmium')=='4.3.2' and geographiclib.__version__=='2.1','PINNED_REFERENCE_TOOLS_REQUIRED')
        source=a.source.resolve(); require(sha(source)==a.source_sha256,'SOURCE_CHANGED'); before=source.stat()
        candidates=document(a.candidates.resolve(),128<<10,a.candidates_sha256)
        require(candidates['scope']=='stratified_candidate_ids_only_original_source_required'
            and candidates['source_sha256']==a.source_sha256
            and {r['region'] for r in candidates['regions']}==set(WINDOWS),'INVALID_CANDIDATES')
        ids={int(i) for region in candidates['regions'] for i in region['way_ids']}
        require(1<=len(ids)<=384,'CANDIDATE_BUDGET')
        report['stage']='original_native_id_filters'
        ways=OriginalWays(ids)
        ways.apply_file(str(source),locations=False,filters=[osmium.filter.IdFilter(ids)])
        require(set(ways.rows)==ids,'ORIGINAL_WAY_MISSING')
        nodes=OriginalNodes(ways.refs)
        nodes.apply_file(str(source),locations=False,filters=[osmium.filter.IdFilter(ways.refs)])
        require(set(nodes.rows)==ways.refs,'ORIGINAL_NODE_MISSING')
        # Retain the bounded original records even if later selection fails;
        # a changed reference selection must not force the same PBF parse again.
        (out/'filtered-original-records.json').write_text(json.dumps(dict(
            source_sha256=a.source_sha256,candidates_sha256=a.candidates_sha256,
            ways=ways.rows,nodes=nodes.rows),separators=(',',':'))+'\n')
        cases,references,excerpts=prepare(ways.rows,nodes.rows,candidates)
        (out/'source-excerpts.json').write_text(json.dumps(excerpts,indent=2)+'\n')
        (out/'source-expectations.json').write_text(json.dumps(dict(status='source_expectations_fixed_before_native_run',
            source_sha256=a.source_sha256,reviewer='Codex independent original-source reference preparation',
            method='Original PBF node/way/tag review and WGS84 inverse; no engine answers used',
            reviewed_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),cases=references,
            source_admitted=False,current_road_law_certified=False,full_workload_coverage=False),indent=2)+'\n')
        shards=[]
        for i in range(0,len(cases),16):
            path=out/('corpus-'+str(i//16+1).zfill(2)+'.json')
            path.write_text(json.dumps(dict(schema_version=1,scope='public_source_samples',
                source_sha256=a.source_sha256,cases=cases[i:i+16]),indent=2)+'\n')
            shards.append(dict(path=str(path.relative_to(ROOT)),sha256=sha(path)))
        (out/'source-reference-index.json').write_text(json.dumps(dict(schema_version=1,
            scope='stratified_source_reference_engineering',source_sha256=a.source_sha256,
            source_admitted=False,original_P09_T030_complete=False,shards=shards,
            preparation_report=str((out/'report.json').relative_to(ROOT))),indent=2)+'\n')
        after=source.stat()
        require((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns)
            and sha(source)==a.source_sha256,'SOURCE_CHANGED')
        report.update(status='passed_stratified_source_reference_preparation',stage='complete',cases=len(cases),
            original_ways_read=len(ways.rows),original_nodes_read=len(nodes.rows),selected_roads=len(excerpts),
            strata=sorted(WINDOWS),profiles=sorted(PROFILES),workloads=['short'],
            source_sha256=a.source_sha256,source_effective_at='2026-10-18T20:25:06Z',
            max_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__).resolve(),source,a.candidates.resolve(),
                ROOT/'scripts/national/routing_samples_indexed.py',ROOT/'scripts/national/routing_samples.py',
                ROOT/'scripts/national/verify_routing.py',ROOT/'experiments/P02/topology/requirements-postal-math.lock',
                ROOT/'experiments/P02/requirements-tools-darwin-arm64.lock']},
            limitations=['54 distinct source roads, four profiles each; all216short source cases are independent of engine answers',
                'Six bounded reference windows do not establish national coverage or official geographical completeness',
                'Admitted source, actual current-law review, long/dense/unreachable workloads and original resource acceptance remain required'])
    except Exception as error:
        report['errors'].append(str(error) if isinstance(error,Refusal) else type(error).__name__)
    report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    report['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file() and p.name!='report.json'}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['status','cases','selected_roads','errors','elapsed_seconds'] if k in report}))
    return report['status']!='passed_stratified_source_reference_preparation'


if __name__=='__main__':
    raise SystemExit(main())

#!/usr/bin/env python3
"""Find and prove closed source components without inferring global no-route.

Candidate loops are only selectors. The incidence stage scans EVERY original
way, over-approximating road connectivity; any external incidence disqualifies
the loop. Native expectations also need original nodes and bounded snapping.
"""
from pathlib import Path
import argparse
import importlib.metadata
import json
import os
import resource
import sys
import time

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'scripts/national'))
from verify_routing import require,Refusal,document,regular,sha
from corridor_references import access_direction


def closed_candidates(rows, include_open=False):
    result={}
    for key,row in rows.items():
        refs=row['refs']
        if include_open:
            if not 2<=len(refs)<=128 or refs[0]==refs[-1] or row['tags'].get('highway')!='unclassified':continue
        elif not 5<=len(refs)<=128 or refs[0]!=refs[-1]:continue
        if row['tags'].get('highway')not in {'service','residential','unclassified'}:continue
        if any(access_direction(row['tags'],p)[1]is not None for p in ['auto','truck','bicycle','pedestrian']):continue
        result[key]=row
    return result


def isolated_ids(candidates,incidence):
    require(set(incidence)==set(candidates),'INCOMPLETE_INCIDENCE_INVENTORY')
    result=[]
    for key,seen in incidence.items():
        require(isinstance(seen,list)and seen==sorted(set(seen),key=int) and key in seen,'SOURCE_SEED_MISSING')
        if seen==[key]:result.append(key)
    return sorted(result,key=int)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True);parser.add_argument('--source-sha256',required=True)
    parser.add_argument('--stage',choices=['candidates','incidence','incidence-go'],required=True)
    parser.add_argument('--candidates',type=Path);parser.add_argument('--candidates-sha256')
    parser.add_argument('--scanner',type=Path);parser.add_argument('--scanner-sha256')
    parser.add_argument('--open-roads',action='store_true',help='Select open unclassified roads instead of already connected urban loops')
    parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();at=time.monotonic();out=a.output.absolute()
    require(out==out.resolve()and out.is_relative_to(ROOT/'evidence')and not out.exists(),'UNSAFE_OUTPUT');out.mkdir(parents=True)
    report=dict(status='failed',operation='original_source_isolation',stage=a.stage,run_id=out.name,
                errors=[],source_admitted=False,production_ready=False,original_P09_T030_complete=False)
    try:
        os.environ.update(OSMIUM_POOL_THREADS='1',OSMIUM_MAX_INPUT_QUEUE_SIZE='2',OSMIUM_MAX_OUTPUT_QUEUE_SIZE='2',
                          OSMIUM_MAX_WORK_QUEUE_SIZE='2',OSMIUM_USE_POOL_THREADS_FOR_PBF_PARSING='no')
        import osmium
        require(importlib.metadata.version('osmium')=='4.3.2','PINNED_PARSER_REQUIRED')
        source=a.source.absolute();regular(source);require(source.stat().st_size<=2<<30 and sha(source)==a.source_sha256,'SOURCE_CHANGED')
        before=source.stat();inputs={str(source.relative_to(ROOT)):a.source_sha256};candidates={}
        def checkpoint():
            require(time.monotonic()-at<=90,'SOURCE_TIME_BUDGET')
            require(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)<=1<<30,'SOURCE_MEMORY_BUDGET')
        if a.stage=='candidates':
            class SelectedEnough(Exception):pass
            class Selector(osmium.SimpleHandler):
                def way(self,w):
                    checkpoint()
                    if w.tags.get('highway')not in ({'unclassified'}if a.open_roads else {'service','residential','unclassified'}):return
                    refs=[n.ref for n in w.nodes]
                    row=dict(tags=dict(w.tags),refs=refs)
                    if not closed_candidates({str(w.id):row},a.open_roads):return
                    candidates[str(w.id)]=row
                    if len(candidates)==128:raise SelectedEnough()
            try:Selector().apply_file(osmium.io.File(str(source),'pbf'),locations=False,filters=[osmium.filter.KeyFilter('highway')])
            except SelectedEnough:pass
            require(bool(candidates),'NO_CLOSED_ROAD_CANDIDATES')
            data=dict(source_sha256=a.source_sha256,scope='source_way_isolation_candidates_only',ways=candidates,
                      include_open_roads=a.open_roads)
            report.update(candidate_count=len(candidates),selection_is_not_disconnection_proof=True)
        else:
            require(a.candidates is not None and a.candidates_sha256 is not None,'CANDIDATES_REQUIRED')
            previous=document(a.candidates.absolute(),2<<20,a.candidates_sha256)
            require(previous.get('scope')in{'closed_source_way_candidates_only','source_way_isolation_candidates_only'} and previous['source_sha256']==a.source_sha256,'INVALID_CANDIDATE_REFERENCE')
            candidates=closed_candidates(previous['ways'],previous.get('include_open_roads',False));require(candidates==previous['ways'] and 1<=len(candidates)<=128,'INVALID_CANDIDATES')
            inputs[str(a.candidates.absolute().relative_to(ROOT))]=a.candidates_sha256
            anchors={};incidence={k:set()for k in candidates};seen=0
            for key,row in candidates.items():
                for node in row['refs']:anchors.setdefault(node,set()).add(key)
            class Incidence(osmium.SimpleHandler):
                def way(self,w):
                    nonlocal seen
                    seen+=1
                    if seen%4096==0:checkpoint()
                    matched=set()
                    for node in w.nodes:
                        if node.ref in anchors:matched.update(anchors[node.ref])
                    for key in matched:
                        incidence[key].add(str(w.id));require(len(incidence[key])<=4096,'INCIDENCE_BUDGET')
                        if str(w.id)==key:require(dict(w.tags)==candidates[key]['tags']and[n.ref for n in w.nodes]==candidates[key]['refs'],'SOURCE_SEED_CHANGED')
            if a.stage=='incidence-go':
                require(a.scanner is not None and a.scanner_sha256 is not None,'PINNED_SCANNER_REQUIRED')
                scanner=a.scanner.absolute();regular(scanner);require(sha(scanner)==a.scanner_sha256,'SCANNER_CHANGED')
                path=out/'anchors.json';path.write_text(json.dumps({str(k):sorted(v,key=int)for k,v in anchors.items()},separators=(',',':'))+'\n')
                from owned_process import run
                argv=[str(scanner),'--source',str(source),'--source-sha256',a.source_sha256,'--anchors',str(path)]
                child=run(argv,cwd=ROOT,env=dict(os.environ,GOMAXPROCS='2',GOMEMLIMIT='512MiB'),timeout=95,grace=2)
                (out/'scanner.stdout').write_text(child.stdout);(out/'scanner.stderr').write_text(child.stderr)
                require(child.returncode==0,'SCANNER_FAILED')
                observed=json.loads(child.stdout);require(observed['status']=='passed_complete_original_way_incidence','SCANNER_INCOMPLETE')
                result=observed['result'];count_path=ROOT/'.tools/national/india-routing/source-access-v2/index.report.json'
                expected=json.loads(count_path.read_text())
                require(expected['status']=='passed' and expected['source_sha256']==a.source_sha256
                        and result['source_sha256']==a.source_sha256 and result['original_ways_scanned']==expected['records'],
                        'COMPLETE_SOURCE_WAY_COUNT_REQUIRED')
                report.update(scanner_argv=argv,scanner_elapsed_seconds=observed['elapsed_seconds'],
                              scanner_peak_rss_bytes=observed['peak_rss_bytes'])
                parent_peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
                require(observed['peak_rss_bytes']+parent_peak<=1<<30,'SOURCE_MEMORY_BUDGET')
                inputs[str(scanner.relative_to(ROOT))]=a.scanner_sha256;inputs[str(count_path.relative_to(ROOT))]=sha(count_path)
                serialized={k:sorted(v,key=int)for k,v in result['incidence'].items()};seen=result['original_ways_scanned']
            else:
                # No tag predicate: even a non-road way is treated as a possible
                # connection. This makes a negative incidence claim conservative.
                Incidence().apply_file(osmium.io.File(str(source),'pbf'),locations=False)
                serialized={k:sorted(v,key=int)for k,v in incidence.items()}
            isolated=isolated_ids(candidates,serialized)
            data=dict(source_sha256=a.source_sha256,scope='complete_original_way_incidence_overapproximation',
                      ways=candidates,incident_way_ids=serialized,isolated_way_ids=isolated,
                      original_ways_scanned=seen,full_way_scan_complete=True)
            report.update(candidate_count=len(candidates),original_ways_scanned=seen,full_way_scan_complete=True,isolated_way_ids=isolated)
        checkpoint();after=source.stat()
        require((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns)
                and sha(source)==a.source_sha256,'SOURCE_CHANGED')
        path=out/'records.json';path.write_text(json.dumps(data,separators=(',',':'))+'\n')
        inputs[str(Path(__file__).relative_to(ROOT))]=sha(Path(__file__));inputs['scripts/national/corridor_references.py']=sha(ROOT/'scripts/national/corridor_references.py')
        report.update(status='passed_source_isolation_stage',inputs_sha256=inputs,artifacts_sha256={path.name:sha(path)})
    except Exception as error:
        report['errors'].append(str(error)if isinstance(error,Refusal)else'SOURCE_ISOLATION_UNAVAILABLE')
        report['failure_kind']=type(error).__name__ if type(error).__name__ in {'RuntimeError','ValueError','TypeError','Refusal'} else 'unexpected'
    report.update(elapsed_seconds=time.monotonic()-at,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024))
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k]for k in['status','operation','stage','run_id','errors','elapsed_seconds']}))
    return report['status']!='passed_source_isolation_stage'


if __name__=='__main__':
    try:raise SystemExit(main())
    except Refusal as error:
        print(json.dumps(dict(status='failed',operation='original_source_isolation',stage='preflight',error_kind=str(error))))
        raise SystemExit(1)

#!/usr/bin/env python3
"""Freeze new route examples from original source excerpts before native tests.

Reference lengths and endpoints never come from the routing engine. These eight
short, actual-source examples are engineering cases, not the 200-case India
legality/coverage corpus or proof of current legal access.
"""
from pathlib import Path
import argparse
import datetime as dt
import hashlib
import json
import time
from geographiclib.geodesic import Geodesic
import geographiclib

ROOT=Path(__file__).resolve().parents[2]
SOURCE_REPORT=ROOT/'evidence/P04/national-routing/20261029T003143.088100Z/indexed-source-samples/native-id-filter-first/report.json'


def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    out=args.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False);at=time.monotonic()
    report={'status':'failed','operation':'source_derived_route_examples','stage':'source_identity',
            'run_id':out.name,'errors':[],'production_ready':False,'original_P09_T030_complete':False}
    try:
        assert geographiclib.__version__=='2.1','PINNED_GEODESIC_REQUIRED'
        original=json.loads(SOURCE_REPORT.read_text());assert original['status']=='passed_sample_oracles_only'
        excerpt=SOURCE_REPORT.parent/'source-excerpts.json';assert sha(excerpt)==original['artifacts_sha256']['source-excerpts.json']
        source=ROOT/'data/originals/sha256/ac/ac4a79b54db8f4b1e8fe61ba04b5f176d4067f6ef648fea4bed17121f09b6c06/original'
        assert sha(source)==original['source_sha256']
        rows=json.loads(excerpt.read_text());cases=[];references=[]
        for region,profile in [('chennai','auto'),('delhi','truck'),('kolkata','bicycle'),('mumbai','pedestrian')]:
            row=rows[region];tags=row['tags'];a,b=row['source_segment']
            assert tags['highway']=='residential' and tags.get('oneway','no')=='no'
            assert not any(k.endswith(':conditional') for k in tags)
            assert all(tags.get(k,'yes') not in ['private','no','destination'] for k in ['access','vehicle','motor_vehicle','motorcar','hgv','bicycle','foot'])
            for label,start,end in [('reverse',.8,.2),('short-interior',.35,.65)]:
                points=[[a[i]+t*(b[i]-a[i]) for i in [0,1]] for t in [start,end]]
                metres=Geodesic.WGS84.Inverse(points[0][1],points[0][0],points[1][1],points[1][0])['s12']
                key=region+'_'+profile+'_'+label.replace('-','_')
                cases.append(dict(id=key,profile=profile,locations=[dict(lon=p[0],lat=p[1]) for p in points],
                                  min_metres=max(1,metres*.97-2),max_metres=metres*1.03+2,
                                  expected_way_ids=[row['osm_way_id']]))
                references.append(dict(id=key,region=region,profile=profile,name=row['name'],
                    source_way_id=row['osm_way_id'],source_node_ids=row['source_node_ids'],
                    source_segment=row['source_segment'],source_tags=tags,segment_fractions=[start,end],
                    expected_geodesic_metres=metres,max_checked_endpoint_error_m=2,
                    expected_source_direction='reverse' if start>end else 'forward',
                    basis='Source-segment interpolation and WGS84 geodesic inverse, frozen before native execution; exact same source way expected.',
                    access_scope='No prohibitive access/oneway/conditional tag in retained excerpt. Default profile behaviour is tested; absence of a tag is not independently certified real-world legal access.'))
        corpus={'schema_version':1,'scope':'public_source_samples','source_sha256':original['source_sha256'],'cases':cases}
        (out/'corpus.json').write_text(json.dumps(corpus,indent=2)+'\n')
        (out/'source-expectations.json').write_text(json.dumps(dict(schema_version=1,status='source_derived_expectations_fixed_before_run',
            reviewer='Codex source-reference preparation',reviewed_at_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
            source_sha256=original['source_sha256'],source_effective_at='2026-10-18T20:25:06Z',cases=references,
            actual_cases=8,national_strata_complete=False,current_legal_access_certified=False,source_admitted=False,production_ready=False),indent=2)+'\n')
        report.update(status='passed_source_reference_preparation',stage='complete',cases=8,
            corpus_sha256=sha(out/'corpus.json'),source_sha256=original['source_sha256'],
            inputs_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__).resolve(),SOURCE_REPORT,excerpt,source,ROOT/'experiments/P02/topology/requirements-postal-math.lock']},
            scope='Eight new actual-source engineering examples; all4profiles, reverse and shorter interior routes over4metro source corridors. No engine outputs used as expected answers; no200case, all-strata, current-law, coverage or capacity acceptance.')
    except Exception as error:report['errors'].append(str(error) if isinstance(error,AssertionError) else type(error).__name__)
    report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    report['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file()}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:report[k] for k in ['status','cases','errors','elapsed_seconds'] if k in report}))
    return report['status']!='passed_source_reference_preparation'


if __name__=='__main__':raise SystemExit(main())

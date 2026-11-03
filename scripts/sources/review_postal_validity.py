#!/usr/bin/env python3
"""Read indexed original polygon ranges once for validity; never repair/admit.

This is source review, not an import/build or a replacement national parser.
The original byte-range index and selected source must retain their exact hashes.
"""
from pathlib import Path
from collections import Counter
import argparse
import datetime as dt
import hashlib
import json
import math
import re
import resource
import sys
import time

import shapely
from shapely.geometry import shape
from shapely.strtree import STRtree
from shapely.validation import explain_validity
from postal_pair_oracles import ROOT, INDEX, INDEX_SHA, Refusal, require, sha


def inspect_geometry(geometry):
    """Return finite classifications; never publish raw GEOS text/coordinates."""
    if not isinstance(geometry, dict) or geometry.get('type') not in {'Polygon','MultiPolygon'}:
        return 'POLYGON_REQUIRED',None
    polygons = [geometry.get('coordinates')] if geometry['type']=='Polygon' else geometry.get('coordinates')
    if not isinstance(polygons, list) or not polygons:
        return 'EMPTY_OR_MALFORMED_GEOMETRY',None
    for polygon in polygons:
        if not isinstance(polygon, list) or not polygon:
            return 'EMPTY_OR_MALFORMED_GEOMETRY',None
        for ring in polygon:
            if not isinstance(ring, list) or len(ring)<4 or ring[0]!=ring[-1]:
                return 'UNCLOSED_OR_SHORT_RING',None
            for point in ring:
                if (not isinstance(point, list) or len(point)!=2
                        or not all(type(v) in (int,float) and math.isfinite(v) for v in point)
                        or abs(point[0])>180 or abs(point[1])>90):
                    return 'INVALID_COORDINATE',None
    try:
        candidate = shape(geometry)
        if candidate.is_empty:return 'EMPTY_OR_MALFORMED_GEOMETRY',None
        if candidate.is_valid:return 'VALID',candidate
        reason = explain_validity(candidate).split('[',1)[0].strip()
        return {'Self-intersection':'SELF_INTERSECTION',
                'Ring Self-intersection':'RING_SELF_INTERSECTION',
                'Hole lies outside shell':'HOLE_OUTSIDE_SHELL',
                'Holes are nested':'NESTED_HOLES',
                'Nested shells':'NESTED_SHELLS',
                'Interior is disconnected':'DISCONNECTED_INTERIOR',
                'Too few points in geometry component':'TOO_FEW_POINTS'}.get(reason,'OTHER_INVALID_GEOMETRY'),None
    except (ValueError, TypeError, shapely.errors.GEOSException):
        return 'MALFORMED_GEOMETRY',None


def geometry_result(geometry):
    return inspect_geometry(geometry)[0]


def check_cross_features(geometries, rows, checkpoint=lambda:None):
    """An edge/point contact is not an area-overlap defect. No tolerance/repair."""
    require(len(geometries)==len(rows) and all(g.is_valid and not g.is_empty for g in geometries),
            'VALID_GEOMETRIES_REQUIRED')
    tree=STRtree(geometries);pairs=0;overlaps=[]
    for i,geometry in enumerate(geometries):
        checkpoint()
        for j in tree.query(geometry,predicate='intersects'):
            j=int(j)
            if j<=i:continue
            pairs+=1;require(pairs<=2000000,'CROSS_FEATURE_PAIR_BUDGET')
            if pairs%256==0:checkpoint()
            other=geometries[j]
            if not geometry.relate_pattern(other,'T********'):continue
            relation=('IDENTICAL_GEOMETRY' if geometry.equals(other) else
                      'CONTAINMENT' if geometry.covers(other) or other.covers(geometry) else 'AREA_OVERLAP')
            area=geometry.intersection(other).area
            require(math.isfinite(area) and area>0,'INTERSECTION_MEASUREMENT_INVALID')
            overlaps.append(dict(left=rows[i]['postal_code'],right=rows[j]['postal_code'],relation=relation,
                intersection_coordinate_area_degrees2=area,
                source_feature_sha256=[rows[i]['feature_sha256'],rows[j]['feature_sha256']]))
    return dict(intersecting_pairs_checked=pairs,interior_overlap_pairs=len(overlaps),overlaps=overlaps,
                method='GEOSinterior-intersection withSTRtree; coordinates not rounded/snapped/repaired. Areas are coordinate degrees squared, not ground/survey square metres.')


def review_index(source, index, max_seconds=90, cross_features=False):
    require(source.is_file() and not source.is_symlink(), 'REGULAR_SOURCE_REQUIRED')
    require(index.get('version')==1 and index.get('scope')=='unadmitted_original_postal_feature_ranges'
            and index.get('production_admitted') is False, 'UNADMITTED_INDEX_REQUIRED')
    before=source.stat()
    require(before.st_size==index['source_bytes'] and before.st_size<=128<<20
            and sha(source)==index['source_sha256'], 'SOURCE_CHANGED')
    rows=index['rows'];require(isinstance(rows,list) and 1<=len(rows)<=25000, 'INDEX_ROW_BUDGET')
    rows=sorted(rows,key=lambda r:r['offset'])
    counts=Counter();findings=[];codes=set();total=0;at=time.monotonic();geometries=[]
    def checkpoint():
        require(time.monotonic()-at<=max_seconds, 'REVIEW_DEADLINE_EXCEEDED')
        peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
        require(peak<=512<<20, 'REVIEW_MEMORY_EXCEEDED')
    with source.open('rb') as stream:
        prefix=stream.read(rows[0]['offset'])
        require(prefix.rstrip().endswith(b'['), 'INDEX_PREFIX_INVALID')
        header=json.loads(prefix.decode().rsplit('"features"',1)[0].rstrip().rstrip(',')+'}')
        require(header.get('type')=='FeatureCollection' and header.get('crs',{}).get('properties',{}).get('name')
                =='urn:ogc:def:crs:OGC:1.3:CRS84', 'SOURCE_CRS_UNRESOLVED')
        previous=rows[0]['offset']
        for i,row in enumerate(rows):
            checkpoint()
            code=row['postal_code'];offset=row['offset'];size=row['bytes']
            require(isinstance(code,str) and re.fullmatch(r'[1-9][0-9]{5}',code) and code not in codes,
                    'INDEX_CODE_INVALID')
            require(type(offset)is int and type(size)is int and 1<=size<=2<<20
                    and previous<=offset and offset+size<=before.st_size, 'INDEX_RANGE_INVALID')
            codes.add(code)
            stream.seek(previous);gap=stream.read(offset-previous)
            require((not gap) if i==0 else gap.strip()==b',', 'INDEX_INCOMPLETE_OR_OVERLAPPING')
            raw=stream.read(size)
            require(len(raw)==size and hashlib.sha256(raw).hexdigest()==row['feature_sha256'], 'FEATURE_CHANGED')
            feature=json.loads(raw)
            require(feature.get('type')=='Feature' and str(feature.get('properties',{}).get('Pincode'))==code,
                    'FEATURE_ID_MISMATCH')
            result,geometry=inspect_geometry(feature.get('geometry'));counts[result]+=1
            if cross_features:geometries.append(geometry)
            if result!='VALID':findings.append(dict(postal_code=code,error_kind=result,
                                                    feature_sha256=row['feature_sha256']))
            total+=size;previous=offset+size
        tail=stream.read()
        require(re.sub(rb'\s+',b'',tail)==b']}', 'INDEX_INCOMPLETE_OR_OVERLAPPING')
    cross=(check_cross_features(geometries,rows,checkpoint) if cross_features and not findings else
           dict(status='not_checked_invalid_geometry' if findings else 'not_requested'))
    after=source.stat()
    require((before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_ino,after.st_size,after.st_mtime_ns)
            and sha(source)==index['source_sha256'], 'SOURCE_CHANGED')
    return dict(features_checked=len(rows),feature_bytes_checked=total,geometry_counts=dict(counts),
                invalid_features=findings,cross_features=cross,geometry_repaired=False,index_ranges_complete=True,
                elapsed_seconds=time.monotonic()-at,
                peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--cross-features',action='store_true',help='Bounded full-source area-overlap review; no official coverage/gap inference')
    args=ap.parse_args();out=args.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False)
    at=time.monotonic();report=dict(status='failed',operation='postal_indexed_validity_review',stage='source_preflight',
        run_id=out.name,errors=[],source_admitted=False,production_ready=False,original_P07_T030_complete=False)
    try:
        require(shapely.__version__=='2.1.2', 'PINNED_GEOMETRY_RUNTIME_REQUIRED')
        require(sha(INDEX)==INDEX_SHA, 'INDEX_CHANGED')
        selection_path=ROOT/'config/data-source-selection.json';selection=json.loads(selection_path.read_text())
        chosen=next(s for s in selection['sources']if s['id']==selection['default_by_role']['postal_polygon_candidate'])
        require(chosen['id']=='postal-boundary-kaggle-geojson' and chosen['use_for_new_polygon_parse'] is True,
                'SOURCE_SELECTION_CHANGED')
        source_row=chosen['files'][0];source=ROOT/source_row['path'];require(source.resolve()==source,'REGULAR_SOURCE_REQUIRED')
        index=json.loads(INDEX.read_text())
        require(index['source_sha256']==source_row['sha256'] and index['source_bytes']==source_row['bytes'],
                'INDEX_SOURCE_MISMATCH')
        report['stage']='full_indexed_validity'
        result=review_index(source,index,cross_features=args.cross_features)
        report.update(result)
        (out/'findings.json').write_text(json.dumps(result['invalid_features'],indent=2)+'\n')
        overlaps=result['cross_features'].pop('overlaps',[])
        (out/'overlaps.json').write_text(json.dumps(overlaps,indent=2)+'\n')
        report.pop('invalid_features')
        report.update(status='completed_with_quality_findings' if result['invalid_features'] or overlaps else 'completed_no_validity_findings',
            stage='complete',invalid_count=len(result['invalid_features']),
            technical_quality_gate=('failed_geometry_validity' if result['invalid_features'] else
                'failed_cross_pin_interior_overlap' if overlaps else 'pending_other_quality_checks'),
            versions=dict(python=sys.version.split()[0],shapely=shapely.__version__,geos=shapely.geos_version_string),
            inputs_sha256={str(p.relative_to(ROOT)):sha(p)for p in [Path(__file__).resolve(),ROOT/'scripts/sources/postal_pair_oracles.py',
                selection_path,INDEX,source,ROOT/'experiments/P02/topology/requirements-postal-math.lock']},
            scope='All selected indexed original polygons checked without repair or index regeneration; optional cross-feature interior-overlap review. Not official footprint/gap analysis, surveyed accuracy, official lineage/rights/currency, source admission or release/India acceptance.')
    except Exception as e:
        report['errors'].append(str(e) if isinstance(e,Refusal)else 'REVIEW_INPUT_OR_RUNTIME_UNAVAILABLE')
    report.update(total_elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    report['artifacts_sha256']={p.name:sha(p)for p in out.iterdir()if p.is_file()}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in ['status','features_checked','geometry_counts','invalid_count','errors','total_elapsed_seconds']if k in report}))
    return 1 if report['errors'] else 2 if report.get('technical_quality_gate','').startswith('failed_')else 0


if __name__=='__main__':raise SystemExit(main())

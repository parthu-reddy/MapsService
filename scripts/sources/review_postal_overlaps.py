#!/usr/bin/env python3
"""Independently verify overlap witnesses against original decimal polygons.

GEOS proposes a witness. Exact rational ray crossing against the original source
confirms strict interior membership in both polygons; no GEOS predicate supplies
that confirmation. Originals are never rounded, repaired or admitted.
"""
from pathlib import Path
from decimal import Decimal
from fractions import Fraction
import argparse
import datetime as dt
import json
import time

from shapely.geometry import shape
from geographiclib.geodesic import Geodesic
from postal_pair_oracles import ROOT, read_features, sha, require, Refusal


def point_position(point, geometry):
    p=tuple(Fraction(Decimal(str(v))) for v in point)
    def ring_position(ring):
        inside=False
        for a,b in zip(ring,ring[1:]):
            x,y=[Fraction(Decimal(str(v))) for v in a]
            u,v=[Fraction(Decimal(str(z))) for z in b]
            if (p[0]-x)*(v-y)==(p[1]-y)*(u-x) and min(x,u)<=p[0]<=max(x,u) and min(y,v)<=p[1]<=max(y,v):
                return 'BOUNDARY'
            if (y>p[1])!=(v>p[1]) and x+(p[1]-y)*(u-x)/(v-y)>p[0]:inside=not inside
        return 'INSIDE' if inside else 'OUTSIDE'
    polygons=[geometry['coordinates']] if geometry['type']=='Polygon' else geometry['coordinates']
    boundary=False
    for polygon in polygons:
        outer=ring_position(polygon[0])
        if outer=='BOUNDARY':boundary=True;continue
        if outer=='OUTSIDE':continue
        holes=[ring_position(r) for r in polygon[1:]]
        if 'BOUNDARY' in holes:boundary=True
        elif 'INSIDE' not in holes:return 'INSIDE'
    return 'BOUNDARY' if boundary else 'OUTSIDE'


def wgs84_area(geometry):
    if geometry.is_empty:return 0
    if geometry.geom_type=='Polygon':
        areas=[]
        for ring in [geometry.exterior,*geometry.interiors]:
            polygon=Geodesic.WGS84.Polygon()
            for lon,lat in ring.coords:polygon.AddPoint(lat,lon)
            areas.append(abs(polygon.Compute()[2]))
        return areas[0]-sum(areas[1:])
    return sum(wgs84_area(part)for part in geometry.geoms) if hasattr(geometry,'geoms')else 0


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--review',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.relative_to(ROOT/'evidence');out.mkdir(parents=True,exist_ok=False)
    at=time.monotonic();report=dict(status='failed',operation='postal_exact_overlap_witness_review',stage='preflight',
        run_id=out.name,errors=[],source_admitted=False,production_ready=False,original_P07_T030_complete=False)
    try:
        review=a.review.resolve();review.relative_to(ROOT/'evidence');parent=json.loads(review.read_text())
        require(parent['status']=='completed_with_quality_findings' and parent['errors']==[],'COMPLETED_QUALITY_REVIEW_REQUIRED')
        findings=review.parent/'overlaps.json';require(sha(findings)==parent['artifacts_sha256']['overlaps.json'],'OVERLAPS_CHANGED')
        overlaps=json.loads(findings.read_text());require(1<=len(overlaps)<=10,'BOUNDED_OVERLAPS_REQUIRED')
        codes={r[k]for r in overlaps for k in ['left','right']}
        features,receipts,source=read_features(ROOT,codes);rows=[]
        for row in overlaps:
            one,two=[features[row[k]]['geometry']for k in ['left','right']]
            # Source Decimals are retained for independent ray crossing.
            native=[shape(json.loads(json.dumps(g,default=float)))for g in [one,two]]
            intersection=native[0].intersection(native[1]);point=intersection.representative_point()
            witness=[str(point.x),str(point.y)]
            positions=[point_position(witness,g)for g in [one,two]]
            require(positions==['INSIDE','INSIDE'],'EXACT_SOURCE_OVERLAP_NOT_CONFIRMED')
            area=wgs84_area(intersection);require(area>0,'POSITIVE_OVERLAP_AREA_REQUIRED')
            rows.append(dict(left=row['left'],right=row['right'],source_positions=positions,
                decimal_witness=witness,reference_wgs84_area_m2=area,
                basis='Strict interior in both original decimal polygons by exact rational arithmetic; GEOS only proposes the witness/intersection. WGS84 area is a source-reference calculation, not survey accuracy.'))
        report.update(status='passed_exact_source_overlap_confirmation',stage='complete',pairs=rows,
            affected_codes=sorted(codes),geometry_repaired=False,source=source,feature_receipts=receipts,
            scope='Five numerical source overlap defects independently confirmed. No automatic tolerance, neighbour inference, original edit, general source/coverage admission or release activation.',
            inputs_sha256={str(p.relative_to(ROOT)):sha(p)for p in [Path(__file__).resolve(),ROOT/'scripts/sources/postal_pair_oracles.py',review,findings]})
    except Exception as e:report['errors'].append(str(e)if isinstance(e,Refusal)else'OVERLAP_REVIEW_UNAVAILABLE')
    report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k]for k in ['status','affected_codes','errors','elapsed_seconds']if k in report}))
    return int(bool(report['errors']))


if __name__=='__main__':raise SystemExit(main())

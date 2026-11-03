#!/usr/bin/env python3
"""Compute bounded source-polygon references without running the postal product.

GEOS topology is checked against exact decimal-grid boundary intersections and
independent WGS84 GeographicLib lengths. This proves relations in the retained
file, not surveyed boundaries, official lineage or production admission.
"""
from pathlib import Path
import argparse
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import math
import sys
import time
import datetime as dt

import geographiclib
from geographiclib.geodesic import Geodesic
import shapely
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[2]
INDEX_SHA = 'c23b24c6eb70905ef6b444aac3c72e6ad14713b2063a96ec49c20475c2df7f69'
INDEX = ROOT/'.tools/national/postal-geometry/20261029T111556.295407Z/index.json'
MAX_FEATURES = 20
MAX_BYTES = 2 << 20
MAX_SEGMENT_PAIRS = 2_000_000


class Refusal(ValueError):
    pass


def require(condition, code):
    if not condition:
        raise Refusal(code)


def sha(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def rings(geometry):
    if geometry['type'] == 'Polygon':
        return geometry['coordinates']
    require(geometry['type'] == 'MultiPolygon', 'POLYGON_REQUIRED')
    return [ring for polygon in geometry['coordinates'] for ring in polygon]


def grid_segments(geometry, precision):
    scale = 10 ** precision
    out = []
    for ring in rings(geometry):
        require(len(ring) >= 4 and ring[0] == ring[-1], 'UNCLOSED_RING')
        points = []
        for point in ring:
            require(len(point) == 2, 'TWO_COORDINATES_REQUIRED')
            values = [Decimal(str(v)) for v in point]
            require(all(v.is_finite() for v in values)
                    and -180 <= values[0] <= 180 and -90 <= values[1] <= 90, 'INVALID_COORDINATE')
            scaled = [v * scale for v in values]
            require(all(v == int(v) for v in scaled), 'INEXACT_GRID')
            points.append(tuple(int(v) for v in scaled))
        out.extend((a,b) for a,b in zip(points,points[1:]) if a != b)
    return out


def cross(a, b):
    return a[0]*b[1]-a[1]*b[0]


def raw_intersections(a, b, precision):
    """Exact original-decimal segment intersections, with no snapping/repair."""
    left, right = grid_segments(a, precision), grid_segments(b, precision)
    require(len(left)*len(right) <= MAX_SEGMENT_PAIRS, 'SEGMENT_PAIR_BUDGET')
    lines, points = set(), set()
    for p, q in left:
        r = (q[0]-p[0], q[1]-p[1])
        for u, v in right:
            if any(max(p[i],q[i]) < min(u[i],v[i]) or max(u[i],v[i]) < min(p[i],q[i]) for i in [0,1]):
                continue
            s = (v[0]-u[0], v[1]-u[1]); delta = (u[0]-p[0],u[1]-p[1]); den = cross(r,s)
            if den:
                t, w = Fraction(cross(delta,s),den), Fraction(cross(delta,r),den)
                if 0 <= t <= 1 and 0 <= w <= 1:
                    points.add((Fraction(p[0])+t*r[0],Fraction(p[1])+t*r[1]))
            elif cross(delta,r) == 0:
                axis = 0 if abs(r[0]) >= abs(r[1]) else 1
                start, end = sorted([Fraction(u[axis]-p[axis],r[axis]),Fraction(v[axis]-p[axis],r[axis])])
                lo, hi = max(Fraction(0),start), min(Fraction(1),end)
                if lo <= hi:
                    one = (Fraction(p[0])+lo*r[0],Fraction(p[1])+lo*r[1])
                    two = (Fraction(p[0])+hi*r[0],Fraction(p[1])+hi*r[1])
                    if lo < hi:lines.add(tuple(sorted((one,two))))
                    else:points.add(one)
    scale = 10 ** precision
    decoded = [[[float(x/scale),float(y/scale)] for x,y in line] for line in sorted(lines)]
    return decoded, len(points)


def line_parts(geometry):
    if geometry.is_empty:
        return []
    if geometry.geom_type in {'LineString', 'LinearRing'}:
        return [list(geometry.coords)]
    if geometry.geom_type in {'MultiLineString', 'GeometryCollection'}:
        return [line for part in geometry.geoms for line in line_parts(part)]
    return []


def length(parts):
    return math.fsum(Geodesic.WGS84.Inverse(a[1],a[0],b[1],b[0])['s12']
                     for line in parts for a,b in zip(line,line[1:]))


def compare(a, b):
    # GEOS operates on IEEE doubles; keep the original Decimals separately for
    # the independent rational-grid comparison rather than silently rounding it.
    one, two = [shape(json.loads(json.dumps(g,default=float))) for g in [a,b]]
    if not one.is_valid or not two.is_valid or one.is_empty or two.is_empty:
        return {'relation': 'INVALID_GEOMETRY', 'default_neighbour': False,
                'geometry_repaired': False, 'shared_boundary_m': None}
    coordinates = [Decimal(str(v)) for geometry in [a,b] for ring in rings(geometry) for p in ring for v in p]
    precision = max(0, max(-v.as_tuple().exponent for v in coordinates))
    require(precision <= 18, 'DECIMAL_PRECISION_BUDGET')
    common = one.boundary.intersection(two.boundary)
    geos_lines = line_parts(common)
    raw_lines, raw_point_count = raw_intersections(a,b,precision)
    geos_m, raw_m = length(geos_lines), length(raw_lines)
    require(abs(geos_m-raw_m) <= max(.00001,geos_m*1e-10), 'INDEPENDENT_BOUNDARY_LENGTH_MISMATCH')
    require(bool(geos_lines) == bool(raw_lines), 'INDEPENDENT_BOUNDARY_DIMENSION_MISMATCH')
    if one.equals(two):relation = 'IDENTICAL'
    elif one.covers(two):relation = 'CONTAINS'
    elif two.covers(one):relation = 'WITHIN'
    elif one.relate_pattern(two,'T********'):relation = 'OVERLAP_DEFECT'
    elif geos_lines:relation = 'EDGE_NEIGHBOUR'
    elif one.touches(two):
        require(raw_point_count > 0, 'INDEPENDENT_POINT_CONTACT_MISMATCH')
        relation = 'POINT_CONTACT'
    else:
        require(not raw_point_count, 'INDEPENDENT_DISJOINT_MISMATCH')
        relation = 'DISJOINT'
    return {'relation': relation, 'default_neighbour': relation == 'EDGE_NEIGHBOUR',
            'shared_boundary_m': geos_m if relation == 'EDGE_NEIGHBOUR' else 0,
            'boundary_intersection_m': geos_m, 'independent_decimal_boundary_m': raw_m,
            'difference_m': abs(geos_m-raw_m), 'raw_shared_pieces': len(raw_lines),
            'raw_point_intersections': raw_point_count, 'decimal_places': precision,
            'de9im': one.relate(two), 'valid_geometries': True, 'geometry_repaired': False,
            'shared_lines': geos_lines}


def read_features(root, codes):
    selection_path = root/'config/data-source-selection.json'
    selection = json.loads(selection_path.read_text())
    selected = next(s for s in selection['sources'] if s['id'] == selection['default_by_role']['postal_polygon_candidate'])
    require(selected['id'] == 'postal-boundary-kaggle-geojson', 'SOURCE_SELECTION_CHANGED')
    source_row = selected['files'][0]; source = root/source_row['path']
    require(source.stat().st_size == source_row['bytes'] and sha(source) == source_row['sha256'], 'SOURCE_CHANGED')
    require(sha(INDEX) == INDEX_SHA, 'INDEX_CHANGED')
    index = json.loads(INDEX.read_text()); require(index['source_sha256'] == source_row['sha256'], 'INDEX_SOURCE_MISMATCH')
    rows = {r['postal_code']:r for r in index['rows']}; require(len(codes) <= MAX_FEATURES, 'FEATURE_BUDGET')
    require(all(c in rows for c in codes), 'POSTCODE_NOT_IN_SOURCE')
    require(sum(rows[c]['bytes'] for c in codes) <= MAX_BYTES, 'SOURCE_SLICE_BUDGET')
    before = source.stat(); features = {}; receipts = []
    with source.open('rb') as stream:
        prefix = stream.read(min(r['offset'] for r in rows.values())).decode()
        header = json.loads(prefix.rsplit('"features"',1)[0].rstrip().rstrip(',')+'}')
        require(header.get('crs',{}).get('properties',{}).get('name') == 'urn:ogc:def:crs:OGC:1.3:CRS84',
                'SOURCE_CRS_UNRESOLVED')
        for code in sorted(codes):
            row = rows[code]; stream.seek(row['offset']); raw = stream.read(row['bytes'])
            require(len(raw) == row['bytes'] and hashlib.sha256(raw).hexdigest() == row['feature_sha256'], 'FEATURE_CHANGED')
            feature = json.loads(raw,parse_float=Decimal)
            require(str(feature['properties']['Pincode']) == code, 'SOURCE_ID_MISMATCH')
            features[code] = feature
            receipts.append({'postal_code':code, 'offset':row['offset'], 'bytes':row['bytes'],
                             'feature_sha256':row['feature_sha256'], 'bounds':row['bounds']})
    after = source.stat()
    require((before.st_ino,before.st_size,before.st_mtime_ns) == (after.st_ino,after.st_size,after.st_mtime_ns)
            and sha(source) == source_row['sha256'], 'SOURCE_CHANGED')
    return features, receipts, {'source':source_row,'index':str(INDEX.relative_to(root)),
                                'index_sha256':INDEX_SHA,'selection_sha256':sha(selection_path),
                                'original_header':header,'full_polygon_reparse':False}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pairs',type=Path,required=True); ap.add_argument('--output',type=Path,required=True)
    args = ap.parse_args(); out = args.output.resolve(); out.relative_to(ROOT/'evidence'); out.mkdir(parents=True,exist_ok=False)
    at = time.monotonic(); report = {'status':'failed','operation':'postal_source_pair_mathematics',
        'stage':'source_integrity','run_id':out.name,'errors':[],'source_admitted':False,'production_ready':False}
    try:
        require(shapely.__version__ == '2.1.2' and geographiclib.__version__ == '2.1','PINNED_ORACLE_REQUIRED')
        pairs = json.loads(args.pairs.read_text()); require(1 <= len(pairs) <= 10,'PAIR_BUDGET')
        require(all(isinstance(p,dict) and set(p)=={'id','region','stratum','left','right'} and p['left']!=p['right'] for p in pairs),'INVALID_PAIR')
        features, receipts, source = read_features(ROOT,{p[k] for p in pairs for k in ['left','right']})
        results = []
        for pair in pairs:
            report['stage'] = 'pair_math'; a = features[pair['left']]['geometry']; b = features[pair['right']]['geometry']
            forward, reverse = compare(a,b), compare(b,a)
            require(forward['relation'] == reverse['relation'],'ASYMMETRIC_REFERENCE')
            if forward['shared_boundary_m'] is not None:
                require(abs(forward['shared_boundary_m']-reverse['shared_boundary_m']) < .00001,'ASYMMETRIC_REFERENCE')
            results.append(dict(pair,**forward))
        report.update(status='passed_source_mathematics',stage='complete',pairs=results,
                      source=source,feature_receipts=receipts,agent_reference_review=True,
                      method='GEOS DE9IM/source polygons; separate exact decimal-grid segment intersections and GeographicLib WGS84 geodesic sums; symmetry checked before any product comparison',
                      versions={'python':sys.version.split()[0],'shapely':shapely.__version__,
                                'geos':shapely.geos_version_string,'geographiclib':geographiclib.__version__},
                      scope='Exact relations in the selected supplied polygons, local bounded reference study only. Shared GEOS ancestry with PostGIS is explicit; independent exact-decimal boundary check does not call GEOS. Not official lineage, survey accuracy, complete India/source admission or P07-T030 acceptance.')
        (out/'selected-source-features.geojson').write_text(json.dumps({'type':'FeatureCollection','features':list(features.values())},default=float,indent=2)+'\n')
        report['inputs_sha256'] = {str(p.relative_to(ROOT)):sha(p) for p in
            [Path(__file__).resolve(),args.pairs.resolve(),ROOT/'config/data-source-selection.json',INDEX,
             ROOT/source['source']['path'],ROOT/'experiments/P02/topology/requirements-postal-math.lock']}
    except Exception as error:
        report['errors'].append(str(error) if isinstance(error,Refusal) else type(error).__name__)
    report.update(elapsed_seconds=time.monotonic()-at,finished_at_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    report['artifacts_sha256']={p.name:sha(p) for p in out.iterdir() if p.is_file()}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ['status','errors','stage','elapsed_seconds']}))
    return 0 if report['status']=='passed_source_mathematics' else 1


if __name__ == '__main__':
    raise SystemExit(main())
